"""
Parser Module
Extracts structured fields (Name, Amount, Date, ID) from raw text using regex patterns.
"""

import re
from typing import Optional

from config import NAME_PATTERNS, AMOUNT_PATTERNS, DATE_PATTERNS, ID_PATTERNS


def _find_first_match(text: str, patterns: list) -> Optional[str]:
    """Try each pattern in order and return the first match's captured group."""
    for pattern in patterns:
        match = pattern.search(text)
        if match:
            return match.group(1).strip()
    return None


def parse_name(text: str) -> Optional[str]:
    """Extract the Name field from raw text."""
    name = _find_first_match(text, NAME_PATTERNS)
    if name:
        # Clean up: remove trailing whitespace/newlines, take only first line
        name = name.split("\n")[0].strip()
        # Remove trailing punctuation
        name = re.sub(r"[,;:]+$", "", name).strip()
    return name


def parse_amount(text: str) -> Optional[float]:
    """Extract the Amount field from raw text and return as float."""
    amount_str = _find_first_match(text, AMOUNT_PATTERNS)
    if amount_str:
        # Remove commas and convert to float
        cleaned = amount_str.replace(",", "")
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def parse_date(text: str) -> Optional[str]:
    """Extract the Date field from raw text."""
    date_str = _find_first_match(text, DATE_PATTERNS)
    if date_str:
        return date_str.strip()
    return None


def parse_id(text: str) -> Optional[str]:
    """Extract the ID field from raw text."""
    doc_id = _find_first_match(text, ID_PATTERNS)
    if doc_id:
        return doc_id.strip()
    return None


def parse_fields(raw_text: str) -> dict:
    """
    Parse all structured fields from raw text.

    Args:
        raw_text: The raw text extracted from a document.

    Returns:
        Dictionary with keys: name, amount, date, id.
        Values are None if not found.
    """
    return {
        "name": parse_name(raw_text),
        "amount": parse_amount(raw_text),
        "date": parse_date(raw_text),
        "id": parse_id(raw_text),
    }

