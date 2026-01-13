"""
Logging configuration for auction-based allocation simulator.

Provides consistent, deterministic logging setup.
"""

import logging
import sys
from typing import Optional

from .config import config


def setup_logger(
    name: str,
    level: Optional[str] = None,
    log_file: Optional[str] = None,
) -> logging.Logger:
    """
    Set up logger with consistent format.

    Args:
        name: Logger name (typically __name__)
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
               Defaults to config.log_level.
        log_file: Optional file path for logging to file.

    Returns:
        Configured logger instance.
    """
    logger = logging.getLogger(name)

    # Set level
    log_level = level or config.log_level
    logger.setLevel(getattr(logging, log_level.upper()))

    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)

    # Formatter (fixed format for determinism)
    formatter = logging.Formatter(config.log_format, datefmt="%Y-%m-%d %H:%M:%S")
    console_handler.setFormatter(formatter)

    logger.addHandler(console_handler)

    # Optional file handler
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding=config.encoding)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


# Default logger for module
logger = setup_logger(__name__)

