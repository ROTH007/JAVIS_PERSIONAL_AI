"""The one error vocabulary every provider adapter maps its failures to."""


class ProviderError(Exception):
    """Base class for provider failures."""


class ProviderUnavailable(ProviderError):
    """Provider is down, unreachable, disabled, or its circuit is open. Triggers fallback."""


class ProviderTimeout(ProviderError):
    """Request took too long. Retried with backoff, then falls back."""


class RateLimited(ProviderError):
    """Provider rejected the request for rate reasons. Retried with backoff."""


class ContextTooLong(ProviderError):
    """Input exceeds the model's context window."""


class InvalidOutput(ProviderError):
    """Model output did not match the requested schema."""


class AuthError(ProviderError):
    """Missing or invalid credentials (e.g. a missing cloud API key)."""
