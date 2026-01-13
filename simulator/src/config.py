"""
Configuration management for auction-based allocation simulator.

Provides centralized configuration loading and validation.
"""

import sys
from pathlib import Path
from typing import Any


def validate_python_version() -> None:
    """
    Validate Python version meets minimum requirement (>= 3.10).

    Raises:
        RuntimeError: If Python version is below required minimum.
    """
    python_version_required = (3, 10)
    current_version = sys.version_info[:2]
    if current_version < python_version_required:
        raise RuntimeError(
            f"Python {python_version_required[0]}.{python_version_required[1]}+ "
            f"required, but {current_version[0]}.{current_version[1]} found"
        )


class Config:
    """Configuration container for simulator."""

    def __init__(self):
        """Initialize configuration with defaults."""
        self.python_version_required = (3, 10)
        self.encoding = "utf-8"
        self.log_level = "INFO"
        self.log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        
        # Validate Python version on initialization
        validate_python_version()

    @staticmethod
    def ensure_directory_exists(path: Path) -> None:
        """
        Ensure directory exists, create if it doesn't.

        Args:
            path: Directory path to ensure exists.
        """
        path.mkdir(parents=True, exist_ok=True)


# Global configuration instance
config = Config()

