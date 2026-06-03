"""Structured JSON logging configuration."""

import logging
import sys
from datetime import datetime, timezone

from pythonjsonlogger import jsonlogger

from app.core.config import settings


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter adding standard fields to every log entry."""

    def add_fields(
        self,
        log_record: dict,
        record: logging.LogRecord,
        message_dict: dict,
    ) -> None:
        """Add custom fields to the JSON log record."""
        super().add_fields(log_record, record, message_dict)
        log_record["timestamp"] = datetime.now(timezone.utc).isoformat()
        log_record["level"] = record.levelname
        log_record["service"] = settings.APP_NAME
        log_record["logger"] = record.name


def setup_logging() -> logging.Logger:
    """Configure and return the application root logger with JSON formatting."""
    logger = logging.getLogger("bgverify")
    logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = CustomJsonFormatter(
            fmt="%(timestamp)s %(level)s %(name)s %(message)s",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


logger = setup_logging()


def log_event(
    event: str,
    request_id: str | None = None,
    agent_name: str | None = None,
    **kwargs,
) -> None:
    """Log a structured verification event.

    Supported events:
        - Workflow Started / Completed
        - Agent Started / Completed / Failed
        - Report Generated
        - Feedback Received
        - Reexecution Started
    """
    extra = {"event": event}
    if request_id:
        extra["request_id"] = request_id
    if agent_name:
        extra["agent_name"] = agent_name
    extra.update(kwargs)
    logger.info(event, extra=extra)
