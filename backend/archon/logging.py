"""Structured logging with a filter that redacts secrets before anything is written."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

_SECRET_PATTERNS = [
    re.compile(r"sk-ant-[A-Za-z0-9_\-]+"),  # cloud provider API keys
    re.compile(r"(?i)(api[_-]?key|authorization|password|secret)([\"'\s:=]+)([^\s\"',]+)"),
]
REDACTED = "***redacted***"


def redact(text: str, extra_secrets: list[str] | None = None) -> str:
    for secret in extra_secrets or []:
        if secret:
            text = text.replace(secret, REDACTED)
    text = _SECRET_PATTERNS[0].sub(REDACTED, text)
    return _SECRET_PATTERNS[1].sub(lambda m: f"{m.group(1)}{m.group(2)}{REDACTED}", text)


class RedactingFilter(logging.Filter):
    def __init__(self, extra_secrets: list[str] | None = None) -> None:
        super().__init__()
        self.extra_secrets = extra_secrets or []

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact(record.getMessage(), self.extra_secrets)
        record.args = None
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging(extra_secrets: list[str] | None = None, level: int = logging.INFO) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    handler.addFilter(RedactingFilter(extra_secrets))
    root = logging.getLogger("archon")
    root.handlers = [handler]
    root.setLevel(level)
    root.propagate = False
