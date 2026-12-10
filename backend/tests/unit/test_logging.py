import logging

from archon.logging import REDACTED, JsonFormatter, SecretRedactionFilter


def _render(message: str, *args: object, secrets: tuple[str, ...] = ()) -> str:
    record = logging.LogRecord("t", logging.INFO, __file__, 1, message, args, None)
    SecretRedactionFilter(lambda: secrets).filter(record)
    return JsonFormatter().format(record)


def test_known_and_patterned_secrets_are_redacted() -> None:
    out = _render(
        "key %s url %s %s",
        "sk-abcdefgh12345678",
        "postgresql://u:hunter2@127.0.0.1/db",
        "opaque-value",
        secrets=("opaque-value",),
    )
    assert REDACTED in out
    for secret in ("sk-abcdefgh", "hunter2", "opaque-value"):
        assert secret not in out


def test_exception_text_is_redacted() -> None:
    try:
        raise ValueError("api_key=abc123secret")
    except ValueError:
        import sys

        record = logging.LogRecord("t", logging.ERROR, __file__, 1, "failed", (), sys.exc_info())
    SecretRedactionFilter().filter(record)
    assert "abc123secret" not in JsonFormatter().format(record)
