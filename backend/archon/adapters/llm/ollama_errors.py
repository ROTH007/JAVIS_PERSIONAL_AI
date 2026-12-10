"""Translate client and transport failures into the ProviderError hierarchy."""

from collections.abc import Iterator
from contextlib import contextmanager

import httpx
import ollama

from archon.core.contracts.errors import (
    AuthError,
    ContextTooLong,
    ProviderError,
    ProviderTimeout,
    ProviderUnavailable,
    RateLimited,
)


def _from_response(exc: ollama.ResponseError) -> ProviderError:
    status, message = exc.status_code, exc.error
    lowered = message.lower()
    if "context" in lowered and ("exceed" in lowered or "too long" in lowered):
        return ContextTooLong(message)
    if status in (401, 403):
        return AuthError(message)
    if status == 429:
        return RateLimited(message)
    # 404: model not pulled. 5xx or -1 (mid-stream): runner crashed, out of memory, ...
    if status in (404, -1) or status >= 500:
        return ProviderUnavailable(message)
    return ProviderError(message)


@contextmanager
def translated_errors() -> Iterator[None]:
    try:
        yield
    except ollama.ResponseError as exc:
        raise _from_response(exc) from exc
    except httpx.TimeoutException as exc:
        raise ProviderTimeout("the local model server did not answer in time") from exc
    except (ConnectionError, httpx.HTTPError) as exc:
        raise ProviderUnavailable("cannot reach the local model server") from exc
