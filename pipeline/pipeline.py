"""
Pipeline Orchestrator
Chains together extraction, parsing, validation, and actions into a single pipeline.
Supports dynamic validation rules.
"""

import json
import os
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from pipeline.extractor import extract_text
from pipeline.parser import parse_fields
from pipeline.validator import validate
from pipeline.actions import trigger_actions
from config import OUTPUT_DIR

logger = logging.getLogger("pipeline")


def process_document(
    file_path: str,
    output_dir: str = None,
    validation_rules: Optional[dict] = None,
    recipient_email: Optional[str] = None,
) -> dict:
    """
    Run the full document processing pipeline on a single file.

    Args:
        file_path: Path to the input document.
        output_dir: Directory to write JSON output. Uses config default if None.
        validation_rules: Optional custom validation rules to override defaults.
        recipient_email: Optional email to receive invalid invoice alerts.

    Returns:
        Result dictionary with full pipeline output.
    """
    if output_dir is None:
        output_dir = OUTPUT_DIR

    start_time = time.time()
    logger.info(f"Processing document: {file_path}")

    # Stage 1: Extract text
    logger.info("Stage 1: Extracting text...")
    try:
        raw_text = extract_text(file_path)
        extraction_status = "success"
        extraction_error = None
    except Exception as e:
        raw_text = ""
        extraction_status = "failed"
        extraction_error = str(e)
        logger.error(f"Extraction failed: {e}")

    # Stage 2: Parse fields
    logger.info("Stage 2: Parsing fields...")
    parsed_fields = parse_fields(raw_text)

    # Stage 3: Validate (with optional custom rules)
    logger.info("Stage 3: Validating data...")
    is_valid, validation_errors = validate(parsed_fields, custom_rules=validation_rules)

    # Stage 4: Trigger actions
    logger.info("Stage 4: Triggering actions...")
    source_file = os.path.basename(file_path)
    actions = trigger_actions(
        parsed_fields,
        is_valid,
        validation_errors,
        source_file=source_file,
        recipient_email=recipient_email,
    )

    duration = time.time() - start_time

    # Stage 5: Build output
    result = {
        "source_file": source_file,
        "source_path": str(file_path),
        "extraction": {
            "status": extraction_status,
            "error": extraction_error,
        },
        "extracted_fields": {
            "name": parsed_fields.get("name"),
            "amount": parsed_fields.get("amount"),
            "date": parsed_fields.get("date"),
            "id": parsed_fields.get("id"),
        },
        "validation": {
            "is_valid": is_valid,
            "errors": validation_errors,
            "custom_rules_applied": validation_rules is not None,
        },
        "actions_triggered": actions,
        "processing_time_seconds": round(duration, 3),
        "processed_at": datetime.now().isoformat(),
    }

    # Write output JSON
    os.makedirs(output_dir, exist_ok=True)
    stem = Path(file_path).stem
    output_path = os.path.join(output_dir, f"{stem}_output.json")
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, default=str)

    logger.info(f"Output written to: {output_path} ({duration:.3f}s)")
    return result


def process_directory(
    dir_path: str,
    output_dir: str = None,
    validation_rules: Optional[dict] = None,
) -> list:
    """
    Process all supported documents in a directory.

    Args:
        dir_path: Path to directory containing documents.
        output_dir: Directory to write JSON outputs.
        validation_rules: Optional custom validation rules.

    Returns:
        List of result dictionaries.
    """
    from config import SUPPORTED_IMAGE_EXTENSIONS, SUPPORTED_PDF_EXTENSIONS

    supported = SUPPORTED_IMAGE_EXTENSIONS | SUPPORTED_PDF_EXTENSIONS
    results = []

    for filename in sorted(os.listdir(dir_path)):
        ext = Path(filename).suffix.lower()
        if ext in supported:
            file_path = os.path.join(dir_path, filename)
            try:
                result = process_document(file_path, output_dir, validation_rules)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to process {filename}: {e}")
                results.append({
                    "source_file": filename,
                    "error": str(e),
                    "processed_at": datetime.now().isoformat(),
                })

    return results

