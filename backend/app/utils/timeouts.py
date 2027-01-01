from __future__ import annotations

import multiprocessing as mp
import os
import pickle
from typing import Any, Callable


def _spawn_timeouts_disabled() -> bool:
    return os.getenv("DISABLE_SPAWN_TIMEOUTS", "").strip().lower() in {"1", "true", "yes"}


def _worker_entry(
    queue: mp.Queue,
    func: Callable[..., Any],
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> None:
    try:
        result = func(*args, **kwargs)
        queue.put(("ok", result))
    except Exception as exc:  # pragma: no cover - surfaced in parent
        queue.put(("err", f"{type(exc).__name__}: {exc}"))


def run_with_timeout(
    func: Callable[..., Any],
    args: tuple[Any, ...] = (),
    kwargs: dict[str, Any] | None = None,
    seconds: float = 30.0,
) -> Any:
    """Run a picklable callable in a spawned process and hard-kill on timeout."""
    call_kwargs = kwargs or {}
    if _spawn_timeouts_disabled():
        return func(*args, **call_kwargs)

    ctx = mp.get_context("spawn")
    queue: mp.Queue = ctx.Queue(maxsize=1)
    proc = ctx.Process(
        target=_worker_entry,
        args=(queue, func, args, call_kwargs),
    )
    try:
        proc.start()
    except (pickle.PicklingError, AttributeError, TypeError):
        return func(*args, **call_kwargs)

    proc.join(timeout=seconds)

    if proc.is_alive():
        proc.terminate()
        proc.join(timeout=2.0)
        if proc.is_alive():
            proc.kill()
            proc.join(timeout=2.0)
        raise TimeoutError(f"Operation timed out after {seconds}s")

    if proc.exitcode not in (0, None) and queue.empty():
        raise RuntimeError(f"Worker exited with code {proc.exitcode}")

    if queue.empty():
        raise RuntimeError("Worker returned no result")

    status, payload = queue.get_nowait()
    if status == "err":
        raise RuntimeError(payload)
    return payload