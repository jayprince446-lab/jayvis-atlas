"""Module-level job callables for WorkerJobQueue acceptance tests (v1.3).

WorkerJobQueue runs every job in a spawned child process, so job callables
must be importable by reference (module-level, in a module the child can
import). This module intentionally imports only the standard library so
spawn children start fast and stay well under the default RLIMIT_AS cap.
"""
import os
import time


def crash_exit(code: int = 1) -> None:
    """Simulate an unrecoverable job crash (kills the child process outright)."""
    os._exit(code)


def sleep_long(seconds: float = 60.0) -> str:
    time.sleep(seconds)
    return f"slept {seconds}"


def allocate_memory(megabytes: int) -> int:
    """Allocate + touch `megabytes` MiB; raises MemoryError under RLIMIT_AS caps."""
    buf = bytearray(megabytes * 1024 * 1024)
    for i in range(0, len(buf), 4096):
        buf[i] = 1
    return len(buf)


def return_marker(marker: str) -> str:
    return marker


def always_fails() -> None:
    raise RuntimeError("boom")
