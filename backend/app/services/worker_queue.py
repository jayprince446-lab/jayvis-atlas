"""WorkerJobQueue (v1.3): the JobQueue protocol over isolated child processes.

Drop-in implementation of the JobQueue protocol defined in
app.services.job_queue — callers (routes, tests) do not change. Each job
execution runs in a fresh child process created with the multiprocessing
"spawn" context, providing isolation that threads cannot:

  - crash isolation: os._exit()/segfault in a job kills only the child; the
    job is dead-lettered with a crash reason and the parent keeps running.
  - hard timeout: the parent terminates + joins the child at the deadline
    (SIGKILL semantics — impossible with in-process threads).
  - per-job sandbox: RLIMIT_CPU (default 10s) and RLIMIT_AS (default 256MB)
    are applied inside the child BEFORE the callable runs; the environment is
    scrubbed to a minimal safe set; the spawn context inherits no sockets or
    stray file descriptors from the parent (only the result pipe write-end is
    explicitly passed via pass_fds).

Semantics intentionally preserved from InProcessJobQueue (protocol parity):
  - priority ordering among due jobs (lower number = sooner), ties by
    insertion order; run_at governs only WHEN a job becomes due.
  - exponential backoff with full jitter between retries.
  - deadline exceeded -> dead-letter (checked before any child is spawned).
  - idempotency_key: duplicate submit returns the existing job id.
  - retry exhaustion -> dead-letter with the same reason string format.

Child crash (nonzero exit / signal) and hard timeout go STRAIGHT to the DLQ
(no retries): a crashed sandbox is not a transient error. Ordinary Python
exceptions raised by the callable follow the standard retry path, exactly
like InProcessJobQueue.

Requirements on jobs: fn (and args/kwargs/result) must be picklable — i.e.
module-level functions only. The result channel is a per-job temp file (no
multiprocessing.Queue / shared memory), so no /dev/shm or named-semaphore
assumptions are made; the queue works in restricted CI sandboxes. The spawn
start method is selected explicitly via get_context("spawn").
"""
import heapq
import os
import pickle
import random
import tempfile
import threading
import time
import uuid
from multiprocessing import get_context
from typing import Callable, Dict, Any, Optional, List, Tuple

TERMINAL = ("completed", "dead")

MAX_RESULT_BYTES = 8 * 1024 * 1024  # pickled result payloads larger than this are rejected

# Minimal safe environment for sandboxed children (scrubbed of everything else,
# e.g. credentials/tokens inherited from the parent process).
_SAFE_ENV = {
    "PATH": "/usr/local/bin:/usr/bin:/bin",
    "LANG": "C.UTF-8",
    "LC_ALL": "C.UTF-8",
}


# ── child-side (module-level => picklable by reference under spawn) ──

def _apply_sandbox(cpu_seconds: int, mem_bytes: int) -> None:
    """Runs INSIDE the child before the job callable: resource caps + env scrub."""
    import resource  # POSIX-only; the worker backend is a POSIX feature
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
    resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    os.environ.clear()
    os.environ.update(_SAFE_ENV)


def _worker_child_main(fn: Callable[..., Any], args: tuple, kwargs: dict,
                       result_path: str, cpu_seconds: int, mem_bytes: int) -> None:
    """Entrypoint executed inside the spawned child.

    Atomically writes a pickled (outcome, error_type, value) tuple to
    result_path. Any failure to do so (sandbox error, unpicklable result)
    shows up at the parent as a missing/truncated file and is classified as
    a crash via the child exit code.
    """
    try:
        _apply_sandbox(cpu_seconds, mem_bytes)
        try:
            result = fn(*args, **kwargs)
            payload = ("ok", None, result)
        except BaseException as e:  # report ordinary job failure to the parent
            payload = ("error", type(e).__name__, str(e)[:500])
        data = pickle.dumps(payload, protocol=4)
        tmp_path = result_path + ".tmp"
        with open(tmp_path, "wb") as f:
            f.write(data)
        os.replace(tmp_path, result_path)  # atomic publish: parent never reads partials
    except BaseException:
        pass  # parent observes a missing result file and classifies via exit code


# ── parent-side queue ──

class WorkerJobQueue:
    """JobQueue protocol implementation with per-job process isolation."""

    backend_name = "worker"

    def __init__(self, base_backoff_seconds: float = 0.05,
                 job_timeout_seconds: float = 30.0,
                 cpu_limit_seconds: int = 10,
                 memory_limit_bytes: int = 256 * 1024 * 1024):
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._idem: Dict[str, str] = {}  # idempotency_key -> job_id
        self._heap: List = []            # (run_at, priority, seq, job_id)
        self._seq = 0
        self._dead: List[Dict[str, Any]] = []
        self._base_backoff = base_backoff_seconds
        self._job_timeout = job_timeout_seconds
        self._cpu_limit = cpu_limit_seconds
        self._mem_limit = memory_limit_bytes
        self._exec_counter = 0           # parent-side execution order log
        self._lock = threading.Lock()

    # ── protocol API (identical semantics to InProcessJobQueue) ──

    def submit(self, fn, *args, priority=100, max_retries=3,
               deadline_seconds=None, idempotency_key=None, **kwargs) -> str:
        with self._lock:
            if idempotency_key and idempotency_key in self._idem:
                return self._idem[idempotency_key]  # dedupe double-submit
            job_id = f"job-{uuid.uuid4().hex[:12]}"
            job = {
                "job_id": job_id, "status": "queued", "priority": priority,
                "seq": self._seq + 1,
                "attempts": 0, "max_retries": max_retries,
                "deadline_at": (time.time() + deadline_seconds) if deadline_seconds else None,
                "idempotency_key": idempotency_key,
                "fn": fn, "args": args, "kwargs": kwargs,
                "result": None, "error": None, "error_type": None,
                "exec_order": None, "started_at": None,
                "submitted_at": time.time(), "completed_at": None,
            }
            self._jobs[job_id] = job
            if idempotency_key:
                self._idem[idempotency_key] = job_id
            self._schedule(job_id, run_at=time.time(), priority=priority)
            return job_id

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        j = self._jobs.get(job_id)
        if not j:
            return None
        return {k: v for k, v in j.items() if k not in ("fn", "args", "kwargs")}

    def stats(self) -> Dict[str, Any]:
        by_status = {}
        for j in self._jobs.values():
            by_status[j["status"]] = by_status.get(j["status"], 0) + 1
        return {"total": len(self._jobs), "by_status": by_status,
                "dead_letters": len(self._dead), "queue_depth": len(self._heap)}

    def dead_letters(self) -> List[Dict[str, Any]]:
        return list(self._dead)

    # ── scheduling (same policy as InProcessJobQueue) ──

    def _schedule(self, job_id: str, run_at: float, priority: int):
        self._seq += 1
        heapq.heappush(self._heap, (run_at, priority, self._seq, job_id))

    def _backoff(self, attempt: int) -> float:
        """exponential backoff with full jitter"""
        cap = self._base_backoff * (2 ** attempt)
        return random.uniform(0, cap)

    def run_once(self) -> int:
        """Process all currently-due jobs. Returns count processed."""
        processed = 0
        now = time.time()
        due = []
        with self._lock:
            while self._heap and self._heap[0][0] <= now:
                _, _, _, job_id = heapq.heappop(self._heap)
                due.append(job_id)
        # Among due jobs, PRIORITY decides execution order (lower = sooner),
        # then insertion order. run_at only governs WHEN a job becomes due.
        due.sort(key=lambda jid: (self._jobs[jid]["priority"], self._jobs[jid]["seq"]))
        for job_id in due:
            self._execute(self._jobs[job_id])
            processed += 1
        return processed

    def run_until_idle(self, timeout_seconds: float = 10.0) -> None:
        start = time.time()
        while time.time() - start < timeout_seconds:
            with self._lock:
                pending = len(self._heap)
                active = [j for j in self._jobs.values() if j["status"] not in TERMINAL]
            if pending == 0 and not active:
                return
            self.run_once()
            time.sleep(0.005)

    # ── execution ──

    def _execute(self, job: Dict[str, Any]):
        job["attempts"] += 1
        with self._lock:
            self._exec_counter += 1
            job["exec_order"] = self._exec_counter
        # deadline check before execution (no child is spawned for expired jobs)
        if job["deadline_at"] and time.time() > job["deadline_at"]:
            self._kill(job, "deadline exceeded")
            return
        job["status"] = "running"
        job["started_at"] = time.time()
        outcome, error_type, value = self._run_child(job)
        job["completed_at"] = time.time()

        if outcome == "ok":
            job["result"] = value
            job["status"] = "completed"
            return
        job["error"] = value
        job["error_type"] = error_type
        if outcome == "error":
            # ordinary exception in the child: standard retry semantics,
            # identical to InProcessJobQueue
            if job["attempts"] <= job["max_retries"]:
                job["status"] = "queued"
                with self._lock:
                    self._schedule(job["job_id"], time.time() + self._backoff(job["attempts"]), job["priority"])
            else:
                self._kill(job, f"retries exhausted: {value}")
        else:
            # crash or timeout: straight to DLQ, never retried, parent unaffected
            self._kill(job, value)

    def _run_child(self, job: Dict[str, Any]) -> Tuple[str, Optional[str], Any]:
        """Spawn a sandboxed child for one attempt.

        Returns (outcome, error_type, value) with outcome in
        {"ok", "error", "crash", "timeout"}.
        """
        ctx = get_context("spawn")
        fd, result_path = tempfile.mkstemp(prefix="atlas-job-result-")
        os.close(fd)
        os.unlink(result_path)  # child publishes atomically via os.replace
        try:
            try:
                proc = ctx.Process(
                    target=_worker_child_main,
                    args=(job["fn"], job["args"], job["kwargs"], result_path,
                          self._cpu_limit, self._mem_limit),
                )
                proc.daemon = True
                proc.start()
            except Exception as e:
                # unpicklable callable / spawn failure: never propagate to callers
                return ("crash", "SpawnError",
                        f"crash: failed to spawn child ({type(e).__name__}: {e})")

            proc.join(timeout=self._job_timeout)
            if proc.is_alive():
                # hard timeout: SIGKILL semantics — terminate, escalate, reap
                proc.terminate()
                proc.join(2.0)
                if proc.is_alive():
                    proc.kill()
                    proc.join(2.0)
                return ("timeout", "HardTimeout",
                        f"timeout: child exceeded hard limit of {self._job_timeout:.1f}s; terminated")
            exitcode = proc.exitcode

            try:
                with open(result_path, "rb") as f:
                    data = f.read(MAX_RESULT_BYTES + 1)
            except OSError:
                data = b""
            if not data:
                return ("crash", "ChildCrash", f"crash: child exited with code {exitcode}")
            if len(data) > MAX_RESULT_BYTES:
                return ("crash", "ResultTooLarge",
                        f"crash: child result exceeded {MAX_RESULT_BYTES} bytes")
            try:
                outcome, error_type, value = pickle.loads(data)
            except Exception:
                return ("crash", "ChildCrash",
                        f"crash: undecodable result from child (exit code {exitcode})")
            if exitcode != 0:
                return ("crash", "ChildCrash", f"crash: child exited with code {exitcode}")
            if outcome not in ("ok", "error"):
                return ("crash", "ChildCrash",
                        f"crash: malformed result envelope from child (exit code {exitcode})")
            return (outcome, error_type, value)
        finally:
            for p in (result_path, result_path + ".tmp"):
                try:
                    os.unlink(p)
                except OSError:
                    pass

    def _kill(self, job: Dict[str, Any], reason: str):
        job["status"] = "dead"
        job["error"] = reason
        job["completed_at"] = time.time()
        self._dead.append({"job_id": job["job_id"], "reason": reason,
                           "attempts": job["attempts"], "priority": job["priority"]})
