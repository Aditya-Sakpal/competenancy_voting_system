"""Structured logging configuration.

Emits single-line records that play well with container log collectors while
remaining readable in a local terminal. Call sites may pass structured context
as keyword arguments — ``logger.info("Saved", user_id=..., section=...)`` — and
the adapter routes them safely (avoiding collisions with reserved
``LogRecord`` attributes such as ``name`` or ``module``).
"""

from __future__ import annotations

import logging
import sys
from typing import Any

from app.core.config import settings


class _KeyValueFormatter(logging.Formatter):
    """Formatter that appends structured fields as ``key=value`` pairs."""

    def format(self, record: logging.LogRecord) -> str:
        base = f"{self.formatTime(record)} | {record.levelname:<8} | {record.name} | {record.getMessage()}"
        fields: dict[str, Any] | None = getattr(record, "fields", None)
        if fields:
            rendered = " ".join(f"{key}={value!r}" for key, value in fields.items())
            base = f"{base} | {rendered}"
        if record.exc_info:
            base = f"{base}\n{self.formatException(record.exc_info)}"
        return base


class _StructuredAdapter(logging.LoggerAdapter):
    """Logger adapter that accepts structured ``key=value`` keyword arguments.

    Standard library loggers only accept a fixed set of keyword arguments
    (``exc_info``, ``stack_info``, ``stacklevel``, ``extra``). This adapter
    collects any other keywords into a single ``fields`` mapping under ``extra``
    — namespacing them so they never collide with reserved ``LogRecord``
    attributes — which :class:`_KeyValueFormatter` then renders.
    """

    _PASSTHROUGH = {"exc_info", "stack_info", "stacklevel", "extra"}

    def process(self, msg: str, kwargs: dict) -> tuple[str, dict]:
        existing_extra = dict(kwargs.get("extra") or {})
        fields: dict[str, Any] = dict(existing_extra.pop("fields", {}) or {})
        for key in [k for k in kwargs if k not in self._PASSTHROUGH]:
            fields[key] = kwargs.pop(key)
        if fields or existing_extra:
            kwargs["extra"] = {**existing_extra, "fields": fields}
        return msg, kwargs


def configure_logging() -> None:
    """Configure the root logger once at application startup."""
    level = logging.DEBUG if settings.debug else logging.INFO
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_KeyValueFormatter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    # Quiet down noisy third-party loggers in development.
    for noisy in ("httpx", "httpcore", "asyncio"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.LoggerAdapter:
    """Return a module-scoped, structured-logging-capable logger."""
    return _StructuredAdapter(logging.getLogger(name), {})
