"""
Logging configuration using structlog for structured JSON logging.
"""
import logging
import sys
from typing import Any
import structlog
from app.core.config import settings


def setup_logging() -> None:
    """
    Configure structured logging with structlog.
    Outputs JSON logs for easy parsing and filtering.
    """

    # Determine log level
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            (
                structlog.dev.ConsoleRenderer()
                if settings.LOG_FORMAT == "text"
                else structlog.processors.JSONRenderer()
            ),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> Any:
    """
    Get a structured logger instance.

    Args:
        name: Logger name (usually __name__)

    Returns:
        Structured logger instance
    """
    return structlog.get_logger(name)


# Convenience function to add correlation ID to logs
def add_correlation_id(correlation_id: str) -> None:
    """
    Add correlation ID to structlog context for request tracing.

    Args:
        correlation_id: Unique identifier for request/task
    """
    structlog.contextvars.bind_contextvars(correlation_id=correlation_id)


def clear_correlation_id() -> None:
    """Clear correlation ID from structlog context."""
    structlog.contextvars.unbind_contextvars("correlation_id")
