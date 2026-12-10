"""Structured (JSON lines) logging with secret redaction."""

import json
import logging
import re
import sys
from collections.abc import Callable, Iterable
from datetime import UTC, datetime

REDACTED = "[REDACTED]"
_API_KEY = re.compile(r"sk-[A-Za-z0-9_\-]{8,}")
# password inside a connection URL
_URL_PASSWORD = re.compile(r"(://[^/\s:@]+:)[^/\s@]+(?=@)")
_ASSIGNMENT = re.compile(
    r"(?i)((?:api[_-]?key|authorization|password|secret|token)[\"']?\s*[=:]\s*[\"']?)"
    r"(?:bearer\s+)?[^\s\"',}]+"
)


class SecretRedactionFilter(logging.Filter):
    def __init__(self, known_secrets: Callable[[], Iterable[str]] = lambda: ()) -> None:
        super().__init__()
        self._known_secrets = known_secrets

    def redact(self, text: str) -> str:
        for secret in self._known_secrets():
            if secret:
                text = text.replace(secret, REDACTED)
        text = _API_KEY.sub(REDACTED, text)
        text = _URL_PASSWORD.sub(lambda m: m.group(1) + REDACTED, text)
        return _ASSIGNMENT.sub(lambda m: m.group(1) + REDACTED, text)

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = self.redact(record.getMessage())
        record.args = None
        if record.exc_info:
            record.exc_text = self.redact(logging.Formatter().formatException(record.exc_info))
            record.exc_info = None
        elif record.exc_text:
            record.exc_text = self.redact(record.exc_text)
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_text:
            payload["exception"] = record.exc_text
        return json.dumps(payload, ensure_ascii=False)


class _ArchonHandler(logging.StreamHandler):  # type: ignore[type-arg]
    """Marker so repeated app creation does not stack handlers."""


def configure_logging(
    known_secrets: Callable[[], Iterable[str]] = lambda: (), level: int = logging.INFO
) -> None:
    handler = _ArchonHandler(sys.stderr)
    handler.setFormatter(JsonFormatter())
    handler.addFilter(SecretRedactionFilter(known_secrets))
    root = logging.getLogger()
    root.handlers = [h for h in root.handlers if not isinstance(h, _ArchonHandler)]
    root.addHandler(handler)
    root.setLevel(level)
