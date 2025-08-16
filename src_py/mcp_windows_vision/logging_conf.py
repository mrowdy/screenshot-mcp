"""Logging configuration for MCP Windows Vision."""

import logging
import sys

from .config import get_log_level


def setup_logging(logger_name: str | None = None) -> logging.Logger:
    """Set up logging configuration."""
    log_level = getattr(logging, get_log_level(), logging.INFO)

    # Create logger
    logger = logging.getLogger(logger_name or __package__)
    logger.setLevel(log_level)

    # Remove existing handlers to avoid duplicates
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Create console handler
    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(log_level)

    # Create formatter
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)

    # Add handler to logger
    logger.addHandler(handler)

    return logger
