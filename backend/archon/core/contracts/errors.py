"""Errors that providers raise. Adapters translate vendor exceptions into these."""


class ProviderError(Exception):
    """Base class for provider failures."""


class ProviderUnavailable(ProviderError):
    """The provider cannot be reached or is not usable. Eligible for fallback."""


class ProviderTimeout(ProviderError):
    """The provider did not answer in time. Eligible for fallback."""


class RateLimited(ProviderError):
    """The provider refused the call because of rate limits."""


class ContextTooLong(ProviderError):
    """The request does not fit in the model's context window."""


class InvalidOutput(ProviderError):
    """The model's output did not match what was requested."""


class AuthError(ProviderError):
    """Credentials are missing or rejected."""


class ConversationNotFound(Exception):
    """No conversation has that id."""


class StorageUnavailable(Exception):
    """The database cannot be used."""


class WeatherUnavailable(Exception):
    """The weather service could not be read."""


class SpeechUnavailable(Exception):
    """A speech model is missing or cannot run."""


class InvalidAudio(Exception):
    """The recording cannot be used."""
