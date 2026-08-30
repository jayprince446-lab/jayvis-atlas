# CHANGELOG v1.3-alpha — Isolated Workers + Signed Packages (Phase 2)

Milestone: job execution moves behind a process-isolation boundary, and the
Jayvis Prime tool surface gains an Ed25519 signature trust gate for
third-party tool packages. Both are strictly additive against the frozen
built-frontend contract (`bundle_contract.md`, 13 call sites): no renames,
removals, type changes, or status-code changes on any existing path;
`check_contract_drift.sh` passes (typed client byte-identical).

## Module 1 — WorkerJobQueue (`backend/app/services/worker_queue.py`)

`WorkerJobQueue` implements the existing `JobQueue` protocol from
`job_queue.py` (submit / get / stats / dead_letters, plus
run_once / run_until_idle). No caller changes.

- Each job executes in a fresh child process created with the
  multiprocessing **spawn** context (start method set explicitly via
  `get_context("spawn")`; all child entrypoints are module-level picklable).
- Per-job sandbox inside the child, applied before the callable runs:
  `RLIMIT_CPU` (default 10s), `RLIMIT_AS` (default 256MB), environment
  scrubbed to a minimal safe set (`PATH`/`LANG`/`LC_ALL`); the spawn context
  inherits no sockets or stray file descriptors from the parent.
- Hard timeout: the parent terminates + joins the child at the deadline
  (`terminate` → escalate to `kill`; SIGKILL semantics impossible with
  threads). Crash (nonzero exit/signal) and timeout go **straight to the
  DLQ** with a reason; the parent process is never affected.
- Semantics preserved from `InProcessJobQueue` (protocol parity, covered by
  tests): priority ordering among due jobs (lower = sooner, ties by
  insertion order), exponential backoff with full jitter, deadline → DLQ
  (checked before any child is spawned), idempotency-key dedupe,
  retry-exhaustion → DLQ with identical reason strings.
- Result channel is a per-job temp file published atomically
  (`os.replace`) — no `multiprocessing.Queue`, no `/dev/shm` or
  named-semaphore assumptions; safe in restricted CI sandboxes.
- Selection: env `ATLAS_QUEUE_BACKEND=inprocess|worker` (default
  `inprocess`), wired in `main.py` at startup. Unknown values fail fast.

## Module 2 — Signed packages (`backend/app/services/package_signer.py`)

`.atp` = tar.gz containing `manifest.json` (same JSON-Schema shape as
`prime_adapter.TOOL_MANIFESTS` entries, plus required `name` and optional
`signer_key_id`), `signature.sig` (base64 Ed25519 over
`sha256(manifest.json bytes + all code/ file bytes in sorted-path order)`),
and a `code/` directory.

- Trust store: `backend/app/data/trusted_keys.json` →
  `{"keys": {key_id: b64_pubkey}, "revoked": [key_id]}`, re-read on every
  lookup so revocation takes effect without restart. Seeded with one dev
  **public** key (`dev-local`); the dev private key was discarded at
  generation time and is never committed — tests generate ephemeral
  keypairs.
- `verify_package(blob, key_id=None, store=None)` →
  `{ok, reason, package_hash, signer_key_id, manifest}`, rejecting:
  not-a-tar, missing manifest/signature, malformed manifest (schema
  validated), bad signature (content hash mismatch), unknown key,
  revoked key. Includes tar-bomb guards (blob/member size and count caps).
- New endpoint (additive): `POST /api/prime/packages`
  (body `{"blob": base64, "key_id": optional}`):
  - any rejection → `400` + `tool.package.rejected` fabric event
  - accept → `201` + `tool.package.installed` fabric event
    (payload: `package_hash`, `signer_key_id`, `tool_name`, `version`)
  - accepted manifest appears in `GET /api/prime/tools` output; installed
    packages are kept in memory and persisted to
    `backend/app/data/packages.json` (deduped by `package_hash`)
  - revocation is enforced at install **and** re-checked on every catalog
    listing (packages whose signer was revoked or removed are withheld)
  - the route is `include_in_schema=False` by design: it keeps the frozen
    OpenAPI/typed-client contract byte-identical until frontend types are
    regenerated as a separate frontend task; the endpoint is fully
    functional regardless.

## Acceptance criteria → tests (`backend/tests/test_v13.py`, 15 tests)

| # | Criterion | Test(s) |
|---|---|---|
| G1 | crash isolation: `os._exit(1)` → DLQ crash reason; `/ready` still 200 | `test_g1_crash_isolation_job_to_dlq_parent_survives` |
| G2 | timeout: 60s sleeper, 2s limit → wall clock < 6s, DLQ timeout reason | `test_g2_hard_timeout_terminates_child` |
| G3 | memory cap: 400MB alloc, RLIMIT_AS=128MB → contained, DLQ, parent fine | `test_g3_memory_cap_contained_to_child` |
| G4 | protocol parity: priority order, idempotency dedupe, backoff-retry→DLQ, deadline→DLQ identical to in-process | `test_g4a` … `test_g4d` |
| G5 | unsigned package → 400 + `tool.package.rejected` in `/api/events` | `test_g5_unsigned_package_rejected`, `test_g5b_not_a_tar_rejected` |
| G6 | valid signature, flip one byte of code → 400 (hash mismatch) + rejected event | `test_g6_tampered_code_hash_mismatch` |
| G7 | unknown signer key → 400 | `test_g7_unknown_signer_key_rejected` |
| G8 | revoked key → 400 | `test_g8_revoked_key_rejected` |
| G9 | happy path: ephemeral keypair → sign → install → 201; catalog contains tool; installed event has `package_hash` + `signer_key_id`; revocation re-checked on listing | `test_g9_signed_package_installs_and_lists` |
| G10 | regression: full suite green with `ATLAS_QUEUE_BACKEND=inprocess` AND with `=worker` | `test_g10_queue_backend_env_switch`, `test_g10_worker_backend_end_to_end_via_api` + two full-suite runs (see below) |

Job callables used by the worker tests live in `backend/tests/v13_jobs.py`
(module-level, stdlib-only imports) so spawn children can import them by
reference. Timing-sensitive assertions use generous margins (e.g. 2s timeout
vs 6s wall-clock bound), and the deadline path is exercised without spawning
a child at all.

## Verification

- `cd backend && PYTHONPATH=. python3 -m pytest tests/ -q` → **73 passed**
  (58 v1.2 baseline + 15 new), `ATLAS_QUEUE_BACKEND=inprocess` (default)
- `ATLAS_QUEUE_BACKEND=worker PYTHONPATH=. python3 -m pytest tests/ -q` →
  **73 passed**
- `bash check_contract_drift.sh` → OK (typed client matches live OpenAPI)

## What is NOT done (explicit non-goals for v1.3-alpha)

- **Hot execution of package code.** Install = verify + register + catalog
  listing only. Executing `.atp` payloads is Phase 3/WASM.
- **Container-tier isolation.** The worker sandbox is rlimit + process
  isolation, not namespaces/seccomp; a container runtime tier is future work.
- **WASM runtime.** Not started.
- Queue background draining: the API exposes queue state, but job pumping
  (`run_until_idle`) remains caller-driven, same as v1.2.
- Frontend regeneration of typed client / `openapi.json` for the new
  endpoint (separate frontend task; endpoint is schema-hidden until then).

## Files

Added: `backend/app/services/worker_queue.py`,
`backend/app/services/package_signer.py`,
`backend/app/data/trusted_keys.json`, `backend/tests/v13_jobs.py`,
`backend/tests/test_v13.py`, `CHANGELOG_V1.3.md`.

Modified (allowed set only): `backend/app/main.py` (queue-backend env switch
+ `POST /api/prime/packages` + additive catalog merge; no route signatures
changed), `backend/requirements.txt` (+`cryptography>=44`).
