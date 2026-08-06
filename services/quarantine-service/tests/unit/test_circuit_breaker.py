import pybreaker
import pytest


def _flaky_breaker() -> pybreaker.CircuitBreaker:
    return pybreaker.CircuitBreaker(fail_max=3, reset_timeout=60)


def test_breaker_opens_after_fail_max_failures():
    breaker = _flaky_breaker()

    @breaker
    def flaky():
        raise RuntimeError("boom")

    # As duas primeiras falhas propagam o erro original; a 3ª (fail_max)
    # já encontra o breaker aberto e o pybreaker levanta CircuitBreakerError.
    for _ in range(2):
        with pytest.raises(RuntimeError):
            flaky()
    with pytest.raises(pybreaker.CircuitBreakerError):
        flaky()

    assert breaker.current_state == "open"

    with pytest.raises(pybreaker.CircuitBreakerError):
        flaky()


def test_breaker_stays_closed_under_threshold():
    breaker = _flaky_breaker()

    @breaker
    def flaky():
        raise RuntimeError("boom")

    for _ in range(2):
        with pytest.raises(RuntimeError):
            flaky()

    assert breaker.current_state == "closed"
