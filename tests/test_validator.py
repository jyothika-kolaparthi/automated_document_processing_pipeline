"""Tests for the Validator module."""

import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.validator import validate, validate_name, validate_amount, validate_date, validate_id
from config import VALIDATION_RULES


class TestValidateName:
    """Tests for name validation."""

    def test_valid_name(self):
        errors = validate_name("John Smith", VALIDATION_RULES["name"])
        assert errors == []

    def test_none_required(self):
        errors = validate_name(None, VALIDATION_RULES["name"])
        assert len(errors) == 1
        assert "required" in errors[0].lower()

    def test_too_short(self):
        errors = validate_name("J", VALIDATION_RULES["name"])
        assert any("short" in e.lower() for e in errors)

    def test_too_long(self):
        long_name = "A" * 101
        errors = validate_name(long_name, VALIDATION_RULES["name"])
        assert any("long" in e.lower() for e in errors)

    def test_invalid_characters(self):
        errors = validate_name("John123", VALIDATION_RULES["name"])
        assert any("invalid characters" in e.lower() for e in errors)

    def test_name_with_period(self):
        errors = validate_name("Dr. Smith", VALIDATION_RULES["name"])
        assert errors == []


class TestValidateAmount:
    """Tests for amount validation."""

    def test_valid_amount(self):
        errors = validate_amount(1500.00, VALIDATION_RULES["amount"])
        assert errors == []

    def test_none_required(self):
        errors = validate_amount(None, VALIDATION_RULES["amount"])
        assert len(errors) == 1
        assert "required" in errors[0].lower()

    def test_zero_amount(self):
        errors = validate_amount(0.0, VALIDATION_RULES["amount"])
        assert any("at least" in e.lower() for e in errors)

    def test_negative_amount(self):
        errors = validate_amount(-100.0, VALIDATION_RULES["amount"])
        assert any("at least" in e.lower() for e in errors)

    def test_exceeds_max(self):
        errors = validate_amount(15_000.00, VALIDATION_RULES["amount"])
        assert any("exceeds" in e.lower() for e in errors)

    def test_boundary_max(self):
        errors = validate_amount(10_000.00, VALIDATION_RULES["amount"])
        assert errors == []

    def test_boundary_min(self):
        errors = validate_amount(0.01, VALIDATION_RULES["amount"])
        assert errors == []


class TestValidateDate:
    """Tests for date validation."""

    def test_valid_date(self):
        errors = validate_date("01/15/2025", VALIDATION_RULES["date"])
        assert errors == []

    def test_none_required(self):
        errors = validate_date(None, VALIDATION_RULES["date"])
        assert len(errors) == 1
        assert "required" in errors[0].lower()

    def test_invalid_format(self):
        errors = validate_date("not-a-date", VALIDATION_RULES["date"])
        assert any("invalid" in e.lower() for e in errors)

    def test_future_date(self):
        errors = validate_date("12/31/2030", VALIDATION_RULES["date"])
        assert any("future" in e.lower() for e in errors)

    def test_very_old_date(self):
        errors = validate_date("01/01/2000", VALIDATION_RULES["date"])
        assert any("old" in e.lower() for e in errors)

    def test_yyyy_mm_dd_format(self):
        errors = validate_date("2025-01-15", VALIDATION_RULES["date"])
        assert errors == []


class TestValidateId:
    """Tests for ID validation."""

    def test_valid_id(self):
        errors = validate_id("INV-2025-001", VALIDATION_RULES["id"])
        assert errors == []

    def test_none_required(self):
        errors = validate_id(None, VALIDATION_RULES["id"])
        assert len(errors) == 1
        assert "required" in errors[0].lower()

    def test_too_long(self):
        long_id = "A" * 51
        errors = validate_id(long_id, VALIDATION_RULES["id"])
        assert any("long" in e.lower() for e in errors)

    def test_invalid_characters(self):
        errors = validate_id("INV@#$", VALIDATION_RULES["id"])
        assert any("invalid characters" in e.lower() for e in errors)

    def test_alphanumeric_id(self):
        errors = validate_id("ABC123", VALIDATION_RULES["id"])
        assert errors == []


class TestValidate:
    """Tests for the full validate function."""

    def test_all_valid(self):
        data = {
            "name": "John Smith",
            "amount": 1500.00,
            "date": "01/15/2025",
            "id": "INV-2025-001",
        }
        is_valid, errors = validate(data)
        assert is_valid is True
        assert errors == []

    def test_all_missing(self):
        data = {"name": None, "amount": None, "date": None, "id": None}
        is_valid, errors = validate(data)
        assert is_valid is False
        assert len(errors) == 4  # All four fields missing

    def test_partial_valid(self):
        data = {
            "name": "John Smith",
            "amount": 1500.00,
            "date": None,
            "id": "INV-001",
        }
        is_valid, errors = validate(data)
        assert is_valid is False
        assert len(errors) == 1  # Only date missing


class TestDynamicValidation:
    """Tests for dynamic/custom validation rules."""

    def test_custom_rules_override_max_amount(self):
        """Custom max_value should override default."""
        data = {"name": "Test", "amount": 500.00, "date": "01/15/2025", "id": "INV-001"}
        custom = {"amount": {"max_value": 100.00}}
        is_valid, errors = validate(data, custom_rules=custom)
        assert is_valid is False
        assert any("exceeds" in e.lower() for e in errors)

    def test_custom_rules_make_field_optional(self):
        """Custom rules can make a required field optional."""
        data = {"name": None, "amount": 100.00, "date": "01/15/2025", "id": "INV-001"}
        # Default: name is required → invalid
        is_valid, errors = validate(data)
        assert is_valid is False
        # Custom: name not required → valid
        custom = {"name": {"required": False}}
        is_valid, errors = validate(data, custom_rules=custom)
        assert is_valid is True

    def test_custom_rules_change_min_length(self):
        """Custom min_length for name."""
        data = {"name": "AB", "amount": 100.00, "date": "01/15/2025", "id": "INV-001"}
        # Default min_length=2 → valid
        is_valid, _ = validate(data)
        assert is_valid is True
        # Custom min_length=5 → invalid
        custom = {"name": {"min_length": 5}}
        is_valid, errors = validate(data, custom_rules=custom)
        assert is_valid is False

    def test_none_custom_rules_uses_defaults(self):
        """Passing None uses default rules."""
        data = {"name": "John", "amount": 100.00, "date": "01/15/2025", "id": "INV-001"}
        is_valid, errors = validate(data, custom_rules=None)
        assert is_valid is True

    def test_custom_allow_future_date(self):
        """Custom rules can allow future dates."""
        data = {"name": "Test", "amount": 100.00, "date": "12/31/2030", "id": "INV-001"}
        # Default: future not allowed → invalid
        is_valid, _ = validate(data)
        assert is_valid is False
        # Custom: allow future
        custom = {"date": {"allow_future": True}}
        is_valid, _ = validate(data, custom_rules=custom)
        assert is_valid is True


