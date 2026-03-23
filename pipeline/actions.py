"""
Actions Module
Triggers automated actions based on extracted and validated data.
Includes: email notification, duplicate detection, CSV export,
high-amount alert, missing fields alert, manual review flag, success log.
"""

import csv
import hashlib
import json
import logging
import os
from datetime import datetime
from typing import List, Dict, Optional

from config import ACTION_RULES, OUTPUT_DIR, CSV_OUTPUT_PATH, DUPLICATE_STORE_PATH

logger = logging.getLogger("pipeline.actions")


# =============================================================================
# ORIGINAL ACTIONS
# =============================================================================

def _high_amount_alert(parsed_data: dict) -> Optional[Dict]:
    """Check if the amount exceeds the high-amount threshold."""
    threshold = ACTION_RULES.get("high_amount_threshold", 10_000)
    amount = parsed_data.get("amount")

    if amount is not None and amount > threshold:
        msg = f"HIGH AMOUNT ALERT: ${amount:,.2f} exceeds threshold of ${threshold:,.2f}"
        logger.warning(msg)
        return {
            "type": "high_amount_alert",
            "status": "triggered",
            "message": msg,
        }
    return None


def _flag_for_review(is_valid: bool, errors: List[str]) -> Optional[Dict]:
    """Flag document for manual review if validation failed."""
    if not is_valid and ACTION_RULES.get("flag_on_validation_failure", True):
        msg = f"FLAGGED FOR REVIEW: {len(errors)} validation error(s) found"
        logger.warning(msg)
        return {
            "type": "manual_review_flag",
            "status": "triggered",
            "message": msg,
            "errors": errors,
        }
    return None


def _log_success(parsed_data: dict, is_valid: bool) -> Optional[Dict]:
    """Log successful extraction and validation."""
    if is_valid and ACTION_RULES.get("log_successful_extraction", True):
        doc_id = parsed_data.get("id", "UNKNOWN")
        msg = f"SUCCESS: Document {doc_id} processed and validated successfully"
        logger.info(msg)
        return {
            "type": "success_log",
            "status": "triggered",
            "message": msg,
        }
    return None


def _missing_fields_alert(parsed_data: dict) -> Optional[Dict]:
    """Alert if any required fields are missing."""
    missing = [field for field in ["name", "amount", "date", "id"]
               if parsed_data.get(field) is None]

    if missing:
        msg = f"MISSING FIELDS: {', '.join(missing)}"
        logger.warning(msg)
        return {
            "type": "missing_fields_alert",
            "status": "triggered",
            "message": msg,
            "missing_fields": missing,
        }
    return None


# =============================================================================
# NEW ACTIONS
# =============================================================================

def _email_on_invalid(
    source_file: str, parsed_data: dict, is_valid: bool, errors: List[str],
    recipient_email: str = None,
) -> Optional[Dict]:
    """Send email notification when invoice is invalid."""
    if is_valid or not ACTION_RULES.get("email_on_invalid", True):
        return None

    try:
        from pipeline.email_notifier import send_invalid_invoice_email
        email_result = send_invalid_invoice_email(source_file, parsed_data, errors, recipient=recipient_email)
        status = email_result["status"]

        if status == "sent":
            msg = f"📧 Email sent from {email_result.get('sender', '?')} to {email_result.get('recipient', '?')}"
        elif status == "not_configured":
            msg = "📧 Email NOT sent — personal email not configured in .env file"
        elif status == "auth_failed":
            msg = "📧 Email FAILED — authentication error (check credentials in .env)"
        else:
            msg = f"📧 Email FAILED — {email_result.get('error', 'unknown error')}"

        logger.info(msg)


        return {
            "type": "email_notification",
            "status": "triggered" if status == "sent" else status,
            "message": msg,
            "email_result": email_result,
        }
    except Exception as e:
        logger.error(f"Email action failed: {e}")
        return {
            "type": "email_notification",
            "status": "failed",
            "message": f"Email action failed: {e}",
        }


def _duplicate_detection(parsed_data: dict) -> Optional[Dict]:
    """Detect duplicate documents based on ID + Amount + Date hash."""
    if not ACTION_RULES.get("duplicate_detection", True):
        return None

    doc_id = parsed_data.get("id")
    amount = parsed_data.get("amount")
    date = parsed_data.get("date")

    if not any([doc_id, amount, date]):
        return None

    # Create a hash from key fields
    hash_input = f"{doc_id}|{amount}|{date}"
    doc_hash = hashlib.sha256(hash_input.encode()).hexdigest()[:16]

    # Load existing hashes
    os.makedirs(os.path.dirname(DUPLICATE_STORE_PATH) or ".", exist_ok=True)
    seen_hashes = {}
    if os.path.exists(DUPLICATE_STORE_PATH):
        try:
            with open(DUPLICATE_STORE_PATH, "r") as f:
                seen_hashes = json.load(f)
        except (json.JSONDecodeError, IOError):
            seen_hashes = {}

    if doc_hash in seen_hashes:
        msg = f"DUPLICATE DETECTED: Document matches previously processed entry (hash: {doc_hash})"
        logger.warning(msg)


        return {
            "type": "duplicate_detected",
            "status": "triggered",
            "message": msg,
            "hash": doc_hash,
            "original_file": seen_hashes[doc_hash].get("source_file", "unknown"),
        }
    else:
        # Store the new hash
        seen_hashes[doc_hash] = {
            "source_file": parsed_data.get("_source_file", "unknown"),
            "processed_at": datetime.now().isoformat(),
        }
        try:
            with open(DUPLICATE_STORE_PATH, "w") as f:
                json.dump(seen_hashes, f, indent=2)
        except IOError as e:
            logger.error(f"Failed to save duplicate store: {e}")

    return None


def _export_to_csv(source_file: str, parsed_data: dict, is_valid: bool) -> Optional[Dict]:
    """Append processed document data to a CSV file."""
    if not ACTION_RULES.get("export_to_csv", True):
        return None

    try:
        os.makedirs(os.path.dirname(CSV_OUTPUT_PATH) or ".", exist_ok=True)
        file_exists = os.path.exists(CSV_OUTPUT_PATH)

        with open(CSV_OUTPUT_PATH, "a", newline="") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow([
                    "source_file", "name", "amount", "date", "id",
                    "is_valid", "processed_at"
                ])
            writer.writerow([
                source_file,
                parsed_data.get("name", ""),
                parsed_data.get("amount", ""),
                parsed_data.get("date", ""),
                parsed_data.get("id", ""),
                is_valid,
                datetime.now().isoformat(),
            ])

        msg = f"CSV EXPORT: Data appended to {CSV_OUTPUT_PATH}"
        logger.info(msg)
        return {
            "type": "csv_export",
            "status": "triggered",
            "message": msg,
        }
    except Exception as e:
        logger.error(f"CSV export failed: {e}")
        return {
            "type": "csv_export",
            "status": "failed",
            "message": f"CSV export failed: {e}",
        }



# =============================================================================
# MAIN TRIGGER FUNCTION
# =============================================================================

def trigger_actions(
    parsed_data: dict,
    is_valid: bool,
    errors: List[str],
    source_file: str = "",
    recipient_email: str = None,
) -> List[Dict]:
    """
    Evaluate all action rules and trigger applicable actions.

    Args:
        parsed_data: Dictionary of extracted fields.
        is_valid: Whether the data passed validation.
        errors: List of validation error messages.
        source_file: Filename of the source document.
        recipient_email: Optional email to receive invalid invoice alerts.

    Returns:
        List of action result dictionaries.
    """
    actions = []

    # Inject source file into parsed_data for duplicate tracking
    parsed_data_with_meta = {**parsed_data, "_source_file": source_file}

    # --- Original actions ---
    result = _missing_fields_alert(parsed_data)
    if result:
        actions.append(result)

    result = _high_amount_alert(parsed_data)
    if result:
        actions.append(result)

    result = _flag_for_review(is_valid, errors)
    if result:
        actions.append(result)

    result = _log_success(parsed_data, is_valid)
    if result:
        actions.append(result)

    # --- New actions ---
    result = _email_on_invalid(source_file, parsed_data, is_valid, errors, recipient_email=recipient_email)
    if result:
        actions.append(result)

    result = _duplicate_detection(parsed_data_with_meta)
    if result:
        actions.append(result)

    result = _export_to_csv(source_file, parsed_data, is_valid)
    if result:
        actions.append(result)


    if not actions:
        actions.append({
            "type": "no_action",
            "status": "ok",
            "message": "No actions triggered.",
        })

    return actions

