"""
Validator Module
Validates extracted fields against defined rules.
Supports dynamic validation rules provided at runtime (e.g. via UI).
"""

import re
import copy
from datetime import datetime, timedelta
from typing import Tuple, List, Optional

from config import VALIDATION_RULES


def _parse_date_string(date_str: str) -> datetime:
    """Attempt to parse a date string in multiple formats."""
    formats = [
        "%m/%d/%Y",
        "%m-%d-%Y",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%m/%d/%y",
        "%m-%d-%y",
        "%d %B %Y",
        "%d %b %Y",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unable to parse date: {date_str}")


def validate_name(name, rules: dict) -> List[str]:
    """Validate the Name field."""
    errors = []

    if name is None:
        if rules.get("required", False):
            errors.append("Name is required but was not found.")
        return errors

    if len(name) < rules.get("min_length", 2):
        errors.append(f"Name is too short (min {rules['min_length']} characters).")

    if len(name) > rules.get("max_length", 100):
        errors.append(f"Name is too long (max {rules['max_length']} characters).")

    pattern = rules.get("pattern")
    if pattern and not pattern.match(name):
        errors.append("Name contains invalid characters (only letters, spaces, and periods allowed).")

    return errors


def validate_amount(amount, rules: dict) -> List[str]:
    """Validate the Amount field."""
    errors = []

    if amount is None:
        if rules.get("required", False):
            errors.append("Amount is required but was not found.")
        return errors

    if not isinstance(amount, (int, float)):
        errors.append("Amount must be a number.")
        return errors

    if amount < rules.get("min_value", 0.01):
        errors.append(f"Amount must be at least ${rules['min_value']:.2f}.")

    if amount > rules.get("max_value", 1_000_000):
        errors.append(f"Amount exceeds maximum allowed (${rules['max_value']:,.2f}).")

    return errors


def validate_date(date_str, rules: dict) -> List[str]:
    """Validate the Date field."""
    errors = []

    if date_str is None:
        if rules.get("required", False):
            errors.append("Date is required but was not found.")
        return errors

    try:
        parsed_date = _parse_date_string(date_str)
    except ValueError:
        errors.append(f"Date format is invalid: '{date_str}'.")
        return errors

    now = datetime.now()

    if not rules.get("allow_future", False) and parsed_date > now:
        errors.append("Date cannot be in the future.")

    max_age_years = rules.get("max_age_years", 10)
    oldest_allowed = now - timedelta(days=max_age_years * 365)
    if parsed_date < oldest_allowed:
        errors.append(f"Date is too old (max {max_age_years} years ago).")

    return errors


def validate_id(doc_id, rules: dict) -> List[str]:
    """Validate the ID field."""
    errors = []

    if doc_id is None:
        if rules.get("required", False):
            errors.append("ID is required but was not found.")
        return errors

    if len(doc_id) < rules.get("min_length", 1):
        errors.append(f"ID is too short (min {rules['min_length']} characters).")

    if len(doc_id) > rules.get("max_length", 50):
        errors.append(f"ID is too long (max {rules['max_length']} characters).")

    pattern = rules.get("pattern")
    if pattern and not pattern.match(doc_id):
        errors.append("ID contains invalid characters (only alphanumeric and hyphens allowed).")

    return errors


def _merge_rules(custom_rules: Optional[dict] = None) -> dict:
    """
    Merge custom validation rules with defaults.
    Custom rules override default values for matching keys.
    """
    if not custom_rules:
        return VALIDATION_RULES

    merged = copy.deepcopy(VALIDATION_RULES)
    for field, overrides in custom_rules.items():
        if field in merged and isinstance(overrides, dict):
            for key, value in overrides.items():
                # Convert pattern strings back to compiled regex
                if key == "pattern" and isinstance(value, str):
                    value = re.compile(value)
                merged[field][key] = value
    return merged


def validate(parsed_data: dict, custom_rules: Optional[dict] = None) -> Tuple[bool, List[str]]:
    """
    Validate all parsed fields against configured rules.

    Args:
        parsed_data: Dictionary with keys: name, amount, date, id.
        custom_rules: Optional dict to override default validation rules.
                      e.g. {"amount": {"max_value": 5000, "required": True}}

    Returns:
        Tuple of (is_valid: bool, errors: list[str]).
    """
    rules = _merge_rules(custom_rules)
    all_errors = []

    all_errors.extend(validate_name(parsed_data.get("name"), rules["name"]))
    all_errors.extend(validate_amount(parsed_data.get("amount"), rules["amount"]))
    all_errors.extend(validate_date(parsed_data.get("date"), rules["date"]))
    all_errors.extend(validate_id(parsed_data.get("id"), rules["id"]))

    is_valid = len(all_errors) == 0
    return is_valid, all_errors

