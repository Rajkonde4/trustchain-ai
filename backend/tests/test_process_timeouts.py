import time
import pytest

from app.utils.timeouts import run_with_timeout


def _sleep_and_return(delay: float) -> str:
    time.sleep(delay)
    return "done"


def test_run_with_timeout_completes_within_budget():
    assert run_with_timeout(_sleep_and_return, args=(0.05,), seconds=2.0) == "done"


def test_run_with_timeout_kills_hung_worker(monkeypatch):
    monkeypatch.delenv("DISABLE_SPAWN_TIMEOUTS", raising=False)
    start = time.monotonic()
    with pytest.raises(TimeoutError):
        run_with_timeout(_sleep_and_return, args=(10.0,), seconds=0.3)
    elapsed = time.monotonic() - start
    assert elapsed < 4.0