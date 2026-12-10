"""Circuit breaker."""


class CircuitBreaker:
    """TODO(phase-2): per-provider circuit breaker with retries and backoff.

    Intended behaviour: the circuit opens after 3 consecutive failures and the provider is
    skipped; after 60 s it becomes half-open and allows one trial call, closing on success
    and re-opening on failure. Transient errors are retried with exponential backoff before
    counting as a failure. Today the circuit is always closed.
    """

    def allows(self, provider: str) -> bool:
        return True

    def record_success(self, provider: str) -> None:
        return None

    def record_failure(self, provider: str) -> None:
        return None
