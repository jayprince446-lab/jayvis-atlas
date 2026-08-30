"""Atlas v1.3-alpha acceptance tests: isolated worker queue + signed packages.

Maps 1:1 to SPEC_V1.3.md Module 3 acceptance groups (G1..G10).

  G1  crash isolation        G6  tampered code -> hash mismatch rejection
  G2  hard timeout           G7  unknown signer key rejection
  G3  memory cap             G8  revoked key rejection
  G4  protocol parity        G9  happy path: sign -> install -> catalog -> event
  G5  unsigned package       G10 queue backend env switch + suite regression

Worker tests spawn real child processes (spawn context). Job callables live
in tests/v13_jobs.py (module-level, stdlib-only imports) so children can
import them by reference. Timing-sensitive assertions use generous margins.
"""
import base64
import io
import json
import os
import tarfile
import time
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from app.main import app
from app.services import package_signer
from app.services.event_store import event_store
from app.services.job_queue import InProcessJobQueue
from app.services.worker_queue import WorkerJobQueue
from tests import v13_jobs

client = TestClient(app)


# ══════════════════════════════════════════════════════════════════════
# Module 1 — WorkerJobQueue
# ══════════════════════════════════════════════════════════════════════

# ── G1: crash isolation ──

def test_g1_crash_isolation_job_to_dlq_parent_survives():
    q = WorkerJobQueue()
    jid = q.submit(v13_jobs.crash_exit, 1, max_retries=3)  # retries must not apply to crashes
    q.run_until_idle(timeout_seconds=30)
    job = q.get(jid)
    assert job["status"] == "dead"
    assert job["attempts"] == 1  # crash goes straight to the DLQ, never retried
    dls = [d for d in q.dead_letters() if d["job_id"] == jid]
    assert len(dls) == 1 and "crash" in dls[0]["reason"]
    # the parent process (and the API) is unharmed by the child crash
    assert client.get("/ready").status_code == 200


# ── G2: hard timeout ──

def test_g2_hard_timeout_terminates_child():
    q = WorkerJobQueue(job_timeout_seconds=2.0)
    start = time.monotonic()
    jid = q.submit(v13_jobs.sleep_long, 60.0, max_retries=0)
    q.run_until_idle(timeout_seconds=30)
    elapsed = time.monotonic() - start
    assert elapsed < 6.0, f"hard timeout failed to contain the child ({elapsed:.1f}s wall)"
    assert q.get(jid)["status"] == "dead"
    dls = [d for d in q.dead_letters() if d["job_id"] == jid]
    assert len(dls) == 1 and "timeout" in dls[0]["reason"]
    assert client.get("/ready").status_code == 200


# ── G3: memory cap ──

def test_g3_memory_cap_contained_to_child():
    # 128MB sandbox vs a 400MB allocation: the child must fail, the parent must not.
    q = WorkerJobQueue(memory_limit_bytes=128 * 1024 * 1024)
    jid = q.submit(v13_jobs.allocate_memory, 400, max_retries=0)
    q.run_until_idle(timeout_seconds=30)
    job = q.get(jid)
    assert job["status"] == "dead"
    dls = [d for d in q.dead_letters() if d["job_id"] == jid]
    assert len(dls) == 1
    # deterministic containment: MemoryError reported as a job error (DLQ via
    # retry exhaustion with max_retries=0) or an outright child crash — both
    # land in the DLQ with the parent intact
    assert (job.get("error_type") == "MemoryError"
            or "crash" in dls[0]["reason"]
            or "retries exhausted" in dls[0]["reason"])
    assert client.get("/ready").status_code == 200
    assert q.stats()["total"] == 1


# ── G4: protocol parity with InProcessJobQueue ──

def test_g4a_priority_ordering_parity():
    inproc = InProcessJobQueue()
    in_order = []
    inproc.submit(lambda: in_order.append("p5"), priority=5)
    inproc.submit(lambda: in_order.append("p1"), priority=1)
    inproc.submit(lambda: in_order.append("p3"), priority=3)
    inproc.run_until_idle()

    worker = WorkerJobQueue()
    ids = {}
    for marker, prio in (("p5", 5), ("p1", 1), ("p3", 3)):
        ids[marker] = worker.submit(v13_jobs.return_marker, marker, priority=prio)
    worker.run_until_idle(timeout_seconds=30)

    worker_order = [m for m, jid in sorted(
        ids.items(), key=lambda kv: worker.get(kv[1])["exec_order"])]
    assert worker_order == in_order == ["p1", "p3", "p5"]
    for marker, jid in ids.items():
        job = worker.get(jid)
        assert job["status"] == "completed" and job["result"] == marker


def test_g4b_idempotency_dedupe_parity():
    for q in (InProcessJobQueue(), WorkerJobQueue()):
        a = q.submit(v13_jobs.return_marker, "x", idempotency_key="k-dup-v13")
        b = q.submit(v13_jobs.return_marker, "x", idempotency_key="k-dup-v13")
        assert a == b  # duplicate submit returns existing job, no double execution
        q.run_until_idle(timeout_seconds=30)
        assert q.stats()["total"] == 1
        assert q.get(a)["status"] == "completed"


def test_g4c_backoff_retry_exhaustion_dlq_parity():
    reasons = []
    for q in (InProcessJobQueue(), WorkerJobQueue()):
        jid = q.submit(v13_jobs.always_fails, max_retries=2)
        q.run_until_idle(timeout_seconds=30)
        assert q.get(jid)["status"] == "dead"
        assert q.get(jid)["attempts"] == 3  # 1 initial + 2 retries
        dls = [d for d in q.dead_letters() if d["job_id"] == jid]
        assert len(dls) == 1 and dls[0]["attempts"] == 3
        reasons.append(dls[0]["reason"])
    # identical reason string on both backends
    assert reasons[0] == reasons[1] == "retries exhausted: boom"


def test_g4d_deadline_to_dlq_parity():
    for q in (InProcessJobQueue(), WorkerJobQueue()):
        jid = q.submit(v13_jobs.return_marker, "never-runs", deadline_seconds=-1)
        q.run_until_idle(timeout_seconds=15)
        dls = [d for d in q.dead_letters() if d["job_id"] == jid]
        assert len(dls) == 1 and dls[0]["reason"] == "deadline exceeded"


# ══════════════════════════════════════════════════════════════════════
# Module 2 — signed packages (.atp, Ed25519)
# ══════════════════════════════════════════════════════════════════════

def _manifest(name: str = "atlas.v13_demo", key_id: str = None) -> dict:
    m = {
        "name": name,
        "version": "0.1.0",
        "permissions": ["read"],
        "cost_class": "low",
        "timeout_ms": 1000,
        "retry_policy": {"max_retries": 0},
        "description": "v1.3 acceptance-test package",
        "input_schema": {"type": "object", "properties": {}},
        "output_schema": {"type": "object",
                          "properties": {"ok": {"type": "boolean"}}},
    }
    if key_id:
        m["signer_key_id"] = key_id
    return m


def _ephemeral_keypair():
    """Ephemeral Ed25519 keypair — generated per test, never persisted."""
    priv = Ed25519PrivateKey.generate()
    return priv, package_signer.public_key_b64(priv)


def _tar_add(tf, name, data):
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mtime = 0
    tf.addfile(info, io.BytesIO(data))


def _tar_blob(manifest_bytes: bytes, sig_b64: str = None,
              code_files: dict = None) -> bytes:
    """Hand-assemble a .atp tar (lets tests omit/forge individual members)."""
    code_files = code_files if code_files is not None else {"main.py": b"print('v13')\n"}
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        _tar_add(tf, "manifest.json", manifest_bytes)
        if sig_b64 is not None:
            _tar_add(tf, "signature.sig", sig_b64.encode("ascii"))
        for path, data in sorted(code_files.items()):
            _tar_add(tf, path if path.startswith("code/") else f"code/{path}", data)
    return buf.getvalue()


def _post_package(blob: bytes, key_id: str = None):
    return client.post("/api/prime/packages",
                       json={"blob": base64.b64encode(blob).decode(),
                             "key_id": key_id})


@pytest.fixture
def trust_env(monkeypatch, tmp_path):
    """Ephemeral trust store + package registry wired into the service module."""
    priv, pub_b64 = _ephemeral_keypair()
    key_id = "v13-test-key"
    store_path = tmp_path / "trusted_keys.json"
    store_path.write_text(json.dumps({"keys": {key_id: pub_b64}, "revoked": []}))
    monkeypatch.setattr(package_signer, "trust_store",
                        package_signer.TrustStore(str(store_path)))
    monkeypatch.setattr(package_signer, "package_registry",
                        package_signer.PackageRegistry(str(tmp_path / "packages.json")))
    return SimpleNamespace(priv=priv, pub_b64=pub_b64, key_id=key_id,
                           store_path=store_path)


# ── G5: unsigned package ──

def test_g5_unsigned_package_rejected():
    blob = _tar_blob(json.dumps(_manifest()).encode(), sig_b64=None)  # no signature.sig
    r = _post_package(blob, key_id="dev-local")
    assert r.status_code == 400
    assert "signature" in r.json()["detail"]["reason"]
    evs = client.get("/api/events",
                     params={"event_type": "tool.package.rejected", "limit": 1000}).json()
    assert any("signature" in e["payload"]["reason"] for e in evs)


def test_g5b_not_a_tar_rejected():
    r = _post_package(b"definitely not a tar archive", key_id="dev-local")
    assert r.status_code == 400
    assert "tar" in r.json()["detail"]["reason"]
    res = package_signer.verify_package(b"definitely not a tar archive")
    assert res["ok"] is False and "tar" in res["reason"]


# ── G6: valid signature, then flip one byte of code ──

def test_g6_tampered_code_hash_mismatch(trust_env):
    good = package_signer.build_package(
        _manifest(key_id=trust_env.key_id),
        {"main.py": b"print('v13')\n"}, trust_env.priv, key_id=trust_env.key_id)
    # extract the original manifest bytes + signature, rebuild with 1 byte flipped
    with tarfile.open(fileobj=io.BytesIO(good), mode="r:gz") as tf:
        manifest_bytes = tf.extractfile("manifest.json").read()
        sig_b64 = tf.extractfile("signature.sig").read().decode()
    tampered = _tar_blob(manifest_bytes, sig_b64=sig_b64,
                         code_files={"main.py": b"print('v14')\n"})  # one byte flipped
    r = _post_package(tampered, key_id=trust_env.key_id)
    assert r.status_code == 400
    detail = r.json()["detail"]
    assert "signature" in detail["reason"] or "hash" in detail["reason"]
    rejected = [e for e in event_store.query(event_type="tool.package.rejected")
                if e["payload"].get("package_hash") == detail["package_hash"]]
    assert rejected, "tampered package must emit tool.package.rejected"
    # sanity: the untampered package verifies under the same trust store
    assert package_signer.verify_package(good, key_id=trust_env.key_id)["ok"] is True


# ── G7: unknown signer key ──

def test_g7_unknown_signer_key_rejected():
    priv, _pub = _ephemeral_keypair()  # key never added to any trust store
    blob = package_signer.build_package(_manifest(), {"main.py": b"x"}, priv)
    r = _post_package(blob, key_id="v13-unknown-key")
    assert r.status_code == 400
    assert "unknown signer key" in r.json()["detail"]["reason"]


# ── G8: revoked key ──

def test_g8_revoked_key_rejected(monkeypatch, tmp_path):
    priv, pub_b64 = _ephemeral_keypair()
    key_id = "v13-revoked-key"
    store_path = tmp_path / "trusted_keys.json"
    store_path.write_text(json.dumps({"keys": {key_id: pub_b64}, "revoked": [key_id]}))
    monkeypatch.setattr(package_signer, "trust_store",
                        package_signer.TrustStore(str(store_path)))
    monkeypatch.setattr(package_signer, "package_registry",
                        package_signer.PackageRegistry(str(tmp_path / "packages.json")))
    blob = package_signer.build_package(_manifest(), {"main.py": b"x"}, priv, key_id=key_id)
    r = _post_package(blob, key_id=key_id)
    assert r.status_code == 400
    assert "revoked" in r.json()["detail"]["reason"]
    evs = event_store.query(event_type="tool.package.rejected")
    assert any("revoked" in e["payload"]["reason"] for e in evs)


# ── G9: happy path — ephemeral keypair -> sign -> install -> 201 -> catalog ──

def test_g9_signed_package_installs_and_lists(trust_env):
    manifest = _manifest(name="atlas.v13_happy", key_id=trust_env.key_id)
    blob = package_signer.build_package(
        manifest, {"main.py": b"def run():\n    return {'ok': True}\n"},
        trust_env.priv, key_id=trust_env.key_id)

    r = _post_package(blob, key_id=trust_env.key_id)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "installed"
    assert body["tool_name"] == "atlas.v13_happy"
    assert body["version"] == "0.1.0"
    assert body["signer_key_id"] == trust_env.key_id
    assert len(body["package_hash"]) == 64

    # accepted manifest appears in the GET /api/prime/tools catalog
    tools = client.get("/api/prime/tools").json()
    installed = [t for t in tools if t["name"] == "atlas.v13_happy"]
    assert installed and installed[0]["permissions"] == ["read"]
    assert installed[0]["input_schema"] == manifest["input_schema"]

    # installed event carries package_hash + signer_key_id (+ tool_name, version)
    evs = [e for e in event_store.query(event_type="tool.package.installed")
           if e["payload"].get("package_hash") == body["package_hash"]]
    assert evs, "tool.package.installed event missing"
    payload = evs[-1]["payload"]
    assert payload["signer_key_id"] == trust_env.key_id
    assert payload["tool_name"] == "atlas.v13_happy"
    assert payload["version"] == "0.1.0"

    # revocation is re-checked on catalog listing: revoke -> tool disappears
    trust_env.store_path.write_text(json.dumps(
        {"keys": {trust_env.key_id: trust_env.pub_b64}, "revoked": [trust_env.key_id]}))
    tools_after = client.get("/api/prime/tools").json()
    assert not any(t["name"] == "atlas.v13_happy" for t in tools_after)
    # built-in tools are unaffected
    assert any(t["name"] == "atlas.procurement_search" for t in tools_after)


# ── G10: queue backend env switch + regression anchors ──

def test_g10_queue_backend_env_switch():
    import app.main as main_mod
    backend = os.environ.get("ATLAS_QUEUE_BACKEND", "inprocess").strip().lower()
    if backend == "worker":
        assert isinstance(main_mod.job_queue, WorkerJobQueue)
    else:
        assert backend == "inprocess"
        assert isinstance(main_mod.job_queue, InProcessJobQueue)
    # whichever backend is selected, the jobs endpoints speak the same protocol
    assert client.get("/api/system/jobs").status_code == 200
    assert client.get("/api/system/jobs/dead-letters").status_code == 200


def test_g10_worker_backend_end_to_end_via_api():
    """Smoke subset for ATLAS_QUEUE_BACKEND=worker runs: submit through the
    selected backend and confirm terminal-state bookkeeping + API visibility."""
    import app.main as main_mod
    jid = main_mod.job_queue.submit(v13_jobs.return_marker, "via-api", priority=10)
    if hasattr(main_mod.job_queue, "run_until_idle"):
        main_mod.job_queue.run_until_idle(timeout_seconds=30)
    job = main_mod.job_queue.get(jid)
    assert job["status"] == "completed" and job["result"] == "via-api"
    stats = client.get("/api/system/jobs").json()
    assert stats["total"] >= 1
