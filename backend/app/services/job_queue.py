"""Job queue: interface-first.

JobQueue protocol is the contract; InProcessJobQueue is the v1.2 implementation.
v1.3 swaps in Redis/Dramatiq behind the same protocol without caller changes.

Semantics:
  - priority: lower number = sooner (0 highest)
  - retries: exponential backoff with jitter, max_retries then dead-letter
  - deadline: jobs not completed by deadline -> dead-letter
  - idempotency_key: duplicate submit returns existing job, no double execution
"""
import heapq
import random
import threading
import time
import uuid
from typing import Callable, Dict, Any, Optional, List, Protocol

TERMINAL = ("completed", "dead")

class JobQueue(Protocol):
    def submit(self, fn: Callable[..., Any], *args: Any,
               priority: int = 100, max_retries: int = 3,
               deadline_seconds: Optional[float] = None,
               idempotency_key: Optional[str] = None, **kwargs: Any) -> str: ...
    def get(self, job_id: str) -> Optional[Dict[str, Any]]: ...
    def stats(self) -> Dict[str, Any]: ...
    def dead_letters(self) -> List[Dict[str, Any]]: ...

class InProcessJobQueue:
    def __init__(self, base_backoff_seconds: float = 0.05):
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._idem: Dict[str, str] = {}  # idempotency_key -> job_id
        self._heap: List = []            # (run_at, priority, seq, job_id)
        self._seq = 0
        self._dead: List[Dict[str, Any]] = []
        self._base_backoff = base_backoff_seconds
        self._lock = threading.Lock()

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
                "result": None, "error": None,
                "submitted_at": time.time(), "completed_at": None,
            }
            self._jobs[job_id] = job
            if idempotency_key:
                self._idem[idempotency_key] = job_id
            self._schedule(job_id, run_at=time.time(), priority=priority)
            return job_id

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

    def _execute(self, job: Dict[str, Any]):
        job["attempts"] += 1
        # deadline check before execution
        if job["deadline_at"] and time.time() > job["deadline_at"]:
            self._kill(job, "deadline exceeded")
            return
        job["status"] = "running"
        try:
            job["result"] = job["fn"](*job["args"], **job["kwargs"])
            job["status"] = "completed"
            job["completed_at"] = time.time()
        except Exception as e:
            job["error"] = str(e)[:500]
            if job["attempts"] <= job["max_retries"]:
                job["status"] = "queued"
                with self._lock:
                    self._schedule(job["job_id"], time.time() + self._backoff(job["attempts"]), job["priority"])
            else:
                self._kill(job, f"retries exhausted: {job['error']}")

    def _kill(self, job: Dict[str, Any], reason: str):
        job["status"] = "dead"
        job["error"] = reason
        job["completed_at"] = time.time()
        self._dead.append({"job_id": job["job_id"], "reason": reason,
                           "attempts": job["attempts"], "priority": job["priority"]})

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        j = self._jobs.get(job_id)
        if not j:
            return None
        return {k: v for k, v in j.items() if k not in ("fn", "args", "kwargs")}

    def dead_letters(self) -> List[Dict[str, Any]]:
        return list(self._dead)

    def stats(self) -> Dict[str, Any]:
        by_status = {}
        for j in self._jobs.values():
            by_status[j["status"]] = by_status.get(j["status"], 0) + 1
        return {"total": len(self._jobs), "by_status": by_status,
                "dead_letters": len(self._dead), "queue_depth": len(self._heap)}

job_queue = InProcessJobQueue()
