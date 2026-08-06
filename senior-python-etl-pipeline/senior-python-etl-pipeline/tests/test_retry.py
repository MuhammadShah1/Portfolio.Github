from __future__ import annotations

import pytest

from etl_pipeline.retry import retry


def test_retry_succeeds_after_transient_failures() -> None:
    calls = {"count": 0}
    sleeps: list[float] = []

    @retry(max_attempts=3, base_delay=0.01, exceptions=(ValueError,), sleep=sleeps.append)
    def flaky() -> str:
        calls["count"] += 1
        if calls["count"] < 3:
            raise ValueError("transient")
        return "ok"

    assert flaky() == "ok"
    assert calls["count"] == 3
    assert len(sleeps) == 2


def test_retry_raises_after_exhausting_attempts() -> None:
    calls = {"count": 0}

    @retry(max_attempts=2, base_delay=0.01, exceptions=(ValueError,), sleep=lambda _: None)
    def always_fails() -> None:
        calls["count"] += 1
        raise ValueError("nope")

    with pytest.raises(ValueError, match="nope"):
        always_fails()
    assert calls["count"] == 2


def test_retry_does_not_catch_unlisted_exceptions() -> None:
    @retry(max_attempts=3, base_delay=0.01, exceptions=(ValueError,), sleep=lambda _: None)
    def raises_type_error() -> None:
        raise TypeError("wrong type entirely")

    with pytest.raises(TypeError):
        raises_type_error()


def test_retry_succeeds_on_first_attempt_without_sleeping() -> None:
    sleeps: list[float] = []

    @retry(max_attempts=3, sleep=sleeps.append)
    def always_ok() -> str:
        return "fine"

    assert always_ok() == "fine"
    assert sleeps == []


def test_retry_rejects_invalid_max_attempts() -> None:
    with pytest.raises(ValueError):
        retry(max_attempts=0)
