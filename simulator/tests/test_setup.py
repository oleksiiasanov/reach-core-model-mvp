"""
Smoke tests for project setup.

Validates that basic project infrastructure is working correctly.
"""

import sys
import pytest

from src import (
    SimulationError,
    ValidationError,
    SupplyConservationError,
    BudgetConstraintError,
)
from src.config import Config, config
from src.logger import setup_logger


class TestProjectSetup:
    """Test suite for project setup and infrastructure."""

    def test_python_version(self):
        """Test Python version meets minimum requirement (>= 3.10)."""
        version = sys.version_info[:2]
        assert version >= (3, 10), f"Python 3.10+ required, got {version[0]}.{version[1]}"

    def test_imports_work(self):
        """Test that all core modules can be imported without errors."""
        # If we got here, imports in this file already succeeded
        assert SimulationError is not None
        assert ValidationError is not None
        assert SupplyConservationError is not None
        assert BudgetConstraintError is not None
        assert Config is not None
        assert config is not None
        assert setup_logger is not None

    def test_exception_hierarchy(self):
        """Test exception class hierarchy is correct."""
        assert issubclass(ValidationError, SimulationError)
        assert issubclass(SupplyConservationError, SimulationError)
        assert issubclass(BudgetConstraintError, SimulationError)
        assert issubclass(SimulationError, Exception)

    def test_exception_can_be_raised(self):
        """Test that custom exceptions can be raised and caught."""
        with pytest.raises(ValidationError):
            raise ValidationError("Test validation error")

        with pytest.raises(SupplyConservationError):
            raise SupplyConservationError("Test supply conservation error")

        with pytest.raises(BudgetConstraintError):
            raise BudgetConstraintError("Test budget constraint error")

        with pytest.raises(SimulationError):
            raise SimulationError("Test generic simulation error")

    def test_exception_messages(self):
        """Test that exception messages are preserved."""
        message = "Test error message with context"
        try:
            raise ValidationError(message)
        except ValidationError as e:
            assert str(e) == message

    def test_config_exists(self):
        """Test that global config instance exists and is initialized."""
        assert config is not None
        assert hasattr(config, "python_version_required")
        assert hasattr(config, "encoding")
        assert hasattr(config, "log_level")
        assert hasattr(config, "log_format")

    def test_config_python_version_validation(self):
        """Test that config validates Python version correctly."""
        # Should not raise (we're running on Python 3.10+)
        config.validate_python_version()

    def test_config_encoding_utf8(self):
        """Test that config uses UTF-8 encoding."""
        assert config.encoding == "utf-8"

    def test_logger_setup(self):
        """Test that logger can be set up without errors."""
        logger = setup_logger("test_logger", level="INFO")
        assert logger is not None
        assert logger.name == "test_logger"
        assert logger.level == 20  # INFO level = 20

    def test_logger_deterministic_format(self):
        """Test that logger uses fixed format (for determinism)."""
        assert config.log_format is not None
        assert "%(asctime)s" in config.log_format
        assert "%(levelname)s" in config.log_format
        assert "%(message)s" in config.log_format


class TestExceptionMessages:
    """Test that exception classes support clear error messages."""

    def test_validation_error_with_context(self):
        """Test ValidationError with detailed context."""
        try:
            raise ValidationError(
                "Invalid input file 'factual_paid_impressions.csv': "
                "Missing required column 'user_id'"
            )
        except ValidationError as e:
            msg = str(e)
            assert "factual_paid_impressions.csv" in msg
            assert "user_id" in msg
            assert "Missing required column" in msg

    def test_supply_conservation_error_with_context(self):
        """Test SupplyConservationError with detailed context."""
        try:
            raise SupplyConservationError(
                "Supply conservation violated for time_bucket='2025-01-06T10:00:00Z', "
                "category='transport.used_cars.bmw': "
                "factual=5000, simulated=5010, delta=10"
            )
        except SupplyConservationError as e:
            msg = str(e)
            assert "2025-01-06T10:00:00Z" in msg
            assert "transport.used_cars.bmw" in msg
            assert "delta=10" in msg

    def test_budget_constraint_error_with_context(self):
        """Test BudgetConstraintError with detailed context."""
        try:
            raise BudgetConstraintError(
                "Budget constraint violated for user_id='user_12345': "
                "budget_planned=5000.00, simulated_spend=5100.00, "
                "overspend=100.00"
            )
        except BudgetConstraintError as e:
            msg = str(e)
            assert "user_12345" in msg
            assert "budget_planned=5000.00" in msg
            assert "overspend=100.00" in msg

