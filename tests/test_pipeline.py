"""Integration tests for the full Pipeline orchestrator."""

import os
import sys
import json
import pytest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.pipeline import process_document, process_directory


class TestProcessDocument:
    """Integration tests for single document processing."""

    @patch("pipeline.pipeline.extract_text")
    def test_full_pipeline_valid_document(self, mock_extract, tmp_path):
        """Full pipeline should produce correct JSON for a valid document."""
        mock_extract.return_value = (
            "INVOICE\n"
            "Invoice No: INV-2025-001\n"
            "Date: 01/15/2025\n"
            "Bill To: John Smith\n"
            "Total: $1,500.00\n"
        )

        # Create a dummy file so path validation passes
        dummy = tmp_path / "test.pdf"
        dummy.write_bytes(b"fake")

        output_dir = str(tmp_path / "output")
        result = process_document(str(dummy), output_dir)

        # Check structure
        assert "source_file" in result
        assert "extracted_fields" in result
        assert "validation" in result
        assert "actions_triggered" in result
        assert "processed_at" in result

        # Check extracted fields
        fields = result["extracted_fields"]
        assert fields["name"] == "John Smith"
        assert fields["amount"] == 1500.0
        assert fields["date"] == "01/15/2025"
        assert fields["id"] == "INV-2025-001"

        # Check validation
        assert result["validation"]["is_valid"] is True
        assert result["validation"]["errors"] == []

        # Check JSON file was written
        output_file = os.path.join(output_dir, "test_output.json")
        assert os.path.exists(output_file)
        with open(output_file) as f:
            saved = json.load(f)
        assert saved["extracted_fields"]["name"] == "John Smith"

    @patch("pipeline.pipeline.extract_text")
    def test_pipeline_with_missing_fields(self, mock_extract, tmp_path):
        """Pipeline should flag missing fields and trigger review action."""
        mock_extract.return_value = "Total: $500.00\n"

        dummy = tmp_path / "incomplete.pdf"
        dummy.write_bytes(b"fake")

        output_dir = str(tmp_path / "output")
        result = process_document(str(dummy), output_dir)

        # Missing name, date, id
        assert result["validation"]["is_valid"] is False
        assert len(result["validation"]["errors"]) >= 3

        action_types = [a["type"] for a in result["actions_triggered"]]
        assert "missing_fields_alert" in action_types
        assert "manual_review_flag" in action_types

    @patch("pipeline.pipeline.extract_text")
    def test_pipeline_high_amount_alert(self, mock_extract, tmp_path):
        """Pipeline should trigger high-amount alert and fail validation for large invoices."""
        mock_extract.return_value = (
            "Invoice No: INV-100\n"
            "Date: 01/15/2025\n"
            "Name: Test Corp\n"
            "Total: $50,000.00\n"
        )

        dummy = tmp_path / "big.pdf"
        dummy.write_bytes(b"fake")

        output_dir = str(tmp_path / "output")
        result = process_document(str(dummy), output_dir)

        # High amount should trigger alert action
        action_types = [a["type"] for a in result["actions_triggered"]]
        assert "high_amount_alert" in action_types

        # High amount should also fail validation
        assert result["validation"]["is_valid"] is False
        assert any("exceeds" in e.lower() for e in result["validation"]["errors"])

    @patch("pipeline.pipeline.extract_text")
    def test_pipeline_extraction_failure(self, mock_extract, tmp_path):
        """Pipeline should handle extraction errors gracefully."""
        mock_extract.side_effect = Exception("OCR engine not found")

        dummy = tmp_path / "broken.pdf"
        dummy.write_bytes(b"fake")

        output_dir = str(tmp_path / "output")
        result = process_document(str(dummy), output_dir)

        assert result["extraction"]["status"] == "failed"
        assert "OCR engine not found" in result["extraction"]["error"]

    @patch("pipeline.pipeline.extract_text")
    def test_output_json_schema_conformance(self, mock_extract, tmp_path):
        """Output JSON should contain all required top-level keys."""
        mock_extract.return_value = "Name: Alice\nTotal: $100.00\nDate: 01/01/2025\nInvoice No: X1"

        dummy = tmp_path / "schema_test.pdf"
        dummy.write_bytes(b"fake")

        output_dir = str(tmp_path / "output")
        result = process_document(str(dummy), output_dir)

        required_keys = [
            "source_file", "source_path", "extraction",
            "extracted_fields", "validation", "actions_triggered", "processed_at"
        ]
        for key in required_keys:
            assert key in result, f"Missing required key: {key}"

        # Check extraction sub-keys
        assert "status" in result["extraction"]

        # Check extracted_fields sub-keys
        for field in ["name", "amount", "date", "id"]:
            assert field in result["extracted_fields"]

        # Check validation sub-keys
        assert "is_valid" in result["validation"]
        assert "errors" in result["validation"]
        assert "custom_rules_applied" in result["validation"]

        # Check new output fields
        assert "processing_time_seconds" in result


class TestCustomValidationRules:
    """Tests for custom validation rules passed through the pipeline."""

    @patch("pipeline.pipeline.extract_text")
    def test_custom_rules_passed_to_validator(self, mock_extract, tmp_path):
        """Custom rules should change validation outcome."""
        mock_extract.return_value = "Name: Test\nTotal: $500.00\nDate: 01/15/2025\nInvoice No: X1"

        dummy = tmp_path / "custom.pdf"
        dummy.write_bytes(b"fake")

        output_dir = str(tmp_path / "output")

        # With default rules: amount 500 is valid (max 1M)
        result = process_document(str(dummy), output_dir)
        assert result["validation"]["is_valid"] is True
        assert result["validation"]["custom_rules_applied"] is False

        # With custom rules: max amount 100 → invalid
        custom_rules = {"amount": {"max_value": 100.00}}
        result = process_document(str(dummy), output_dir, validation_rules=custom_rules)
        assert result["validation"]["is_valid"] is False
        assert result["validation"]["custom_rules_applied"] is True

    @patch("pipeline.pipeline.extract_text")
    def test_email_action_on_invalid(self, mock_extract, tmp_path):
        """Invalid documents should trigger email notification action."""
        mock_extract.return_value = "Total: $500.00\n"

        dummy = tmp_path / "invalid.pdf"
        dummy.write_bytes(b"fake")

        output_dir = str(tmp_path / "output")
        result = process_document(str(dummy), output_dir)

        action_types = [a["type"] for a in result["actions_triggered"]]
        assert "email_notification" in action_types


class TestProcessDirectory:
    """Integration tests for batch directory processing."""

    @patch("pipeline.pipeline.extract_text")
    def test_batch_processing(self, mock_extract, tmp_path):
        """Should process all supported files in a directory."""
        mock_extract.return_value = "Name: Test\nTotal: $100.00\nDate: 01/01/2025\nInvoice No: B1"

        # Create dummy files
        (tmp_path / "doc1.pdf").write_bytes(b"fake")
        (tmp_path / "doc2.pdf").write_bytes(b"fake")
        (tmp_path / "ignore.txt").write_text("not processed")

        output_dir = str(tmp_path / "output")
        results = process_directory(str(tmp_path), output_dir)

        # Should process 2 PDFs, ignore .txt
        assert len(results) == 2
        for r in results:
            assert "source_file" in r

