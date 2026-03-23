"""
Configuration for the Document Processing Pipeline.
Contains regex patterns, validation thresholds, and action rules.
"""

import os
import re

from dotenv import load_dotenv

load_dotenv()

# =============================================================================
# REGEX PATTERNS FOR FIELD EXTRACTION
# =============================================================================

NAME_PATTERNS = [
    re.compile(r"(?:Name|Bill\s*To|Customer|Client|Vendor)\s*[:=-]?\s*([A-Za-z][A-Za-z\s.]{1,99})", re.IGNORECASE),
    re.compile(r"(?:Attn|Attention)\s*[:=-]?\s*([A-Za-z][A-Za-z\s.]{1,99})", re.IGNORECASE),
]

AMOUNT_PATTERNS = [
    re.compile(r"(?:Total|Amount|Grand\s*Total|Balance\s*Due|Amount\s*Due)\s*[:=-]?\s*\$?\s*([\d,]+\.?\d*)", re.IGNORECASE),
    re.compile(r"\$\s*([\d,]+\.\d{2})"),
]

DATE_PATTERNS = [
    re.compile(r"(?:Date|Invoice\s*Date|Due\s*Date)\s*[:=-]?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})", re.IGNORECASE),
    re.compile(r"(?:Date|Invoice\s*Date|Due\s*Date)\s*[:=-]?\s*(\d{4}[/\-]\d{1,2}[/\-]\d{1,2})", re.IGNORECASE),
    re.compile(r"(?:Date|Invoice\s*Date|Due\s*Date)\s*[:=-]?\s*(\d{1,2}\s+\w+\s+\d{4})", re.IGNORECASE),
]

ID_PATTERNS = [
    re.compile(r"(?:Invoice|Inv|Receipt|Order|Ref|Reference|Document)\s*(?:#|No\.?|Number|ID)\s*[:=-]?\s*([A-Za-z0-9-]+)", re.IGNORECASE),
    re.compile(r"(?:Invoice#|Document\s*ID|Doc\s*ID)\s*[:=-]?\s*([A-Za-z0-9-]+)", re.IGNORECASE),
    re.compile(r"ID\s*[:-]\s*([A-Za-z0-9-]+)", re.IGNORECASE),
]

# =============================================================================
# VALIDATION RULES (defaults — can be overridden via UI)
# =============================================================================

VALIDATION_RULES = {
    "name": {
        "min_length": 2,
        "max_length": 100,
        "pattern": re.compile(r"^[A-Za-z\s\.]+$"),
        "required": True,
    },
    "amount": {
        "min_value": 0.01,
        "max_value": 10_000.00,
        "required": True,
    },
    "date": {
        "max_age_years": 10,
        "allow_future": False,
        "required": True,
    },
    "id": {
        "min_length": 1,
        "max_length": 50,
        "pattern": re.compile(r"^[A-Za-z0-9\-]+$"),
        "required": True,
    },
}

# =============================================================================
# ACTION RULES
# =============================================================================

ACTION_RULES = {
    "high_amount_threshold": 10_000.00,
    "flag_on_validation_failure": True,
    "log_successful_extraction": True,
    "email_on_invalid": True,
    "export_to_csv": True,
    "duplicate_detection": True,
}


# =============================================================================
# FILE SETTINGS
# =============================================================================

SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp"}
SUPPORTED_PDF_EXTENSIONS = {".pdf"}
OUTPUT_DIR = "output"
CSV_OUTPUT_PATH = os.path.join(OUTPUT_DIR, "processed_invoices.csv")
DUPLICATE_STORE_PATH = os.path.join(OUTPUT_DIR, ".seen_hashes.json")
UPLOAD_DIR = "uploads"

