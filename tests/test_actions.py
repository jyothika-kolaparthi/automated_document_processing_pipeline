"""Tests for the Actions module."""

import csv
import json
import os
import sys
import pytest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.actions import (
    trigger_actions, _high_amount_alert, _flag_for_review,
    _log_success, _missing_fields_alert, _email_on_invalid,
    _duplicate_detection, _export_to_csv,
)


class TestOriginalActions:
    """Tests for original action functions."""

    def test_high_amount_triggers_alert(self):
        data = {"name": "Test", "amount": 50000.00, "date": "01/01/2025", "id": "INV-001"}
        actions = trigger_actions(data, True, [])
        action_types = [a["type"] for a in actions]
        assert "high_amount_alert" in action_types

    def test_normal_amount_no_alert(self):
        result = _high_amount_alert({"amount": 500.00})
        assert result is None

    def test_validation_failure_flags_review(self):
        errors = ["Name is required", "Amount is required"]
        result = _flag_for_review(False, errors)
        assert result is not None
        assert result["type"] == "manual_review_flag"

    def test_valid_not_flagged(self):
        result = _flag_for_review(True, [])
        assert result is None

    def test_success_logs(self):
        result = _log_success({"id": "INV-001"}, True)
        assert result is not None
        assert result["type"] == "success_log"

    def test_missing_fields_alert(self):
        data = {"name": None, "amount": 500.00, "date": "01/01/2025", "id": None}
        result = _missing_fields_alert(data)
        assert result is not None
        assert "name" in result["missing_fields"]
        assert "id" in result["missing_fields"]

    def test_all_actions_have_required_keys(self):
        data = {"name": "Test", "amount": 50000.00, "date": "01/01/2025", "id": "INV-001"}
        actions = trigger_actions(data, True, [])
        for action in actions:
            assert "type" in action
            assert "status" in action
            assert "message" in action

    def test_success_path_includes_success_log(self):
        """Valid data should include success_log action."""
        data = {"name": "Test", "amount": 500.00, "date": "01/01/2025", "id": "INV-001"}
        actions = trigger_actions(data, True, [])
        action_types = [a["type"] for a in actions]
        assert "success_log" in action_types


class TestEmailAction:
    """Tests for email notification action."""

    @patch("pipeline.actions._email_on_invalid")
    def test_email_triggered_on_invalid(self, mock_email):
        mock_email.return_value = {
            "type": "email_notification", "status": "triggered",
            "message": "sent"
        }
        data = {"name": None, "amount": None, "date": None, "id": None}
        actions = trigger_actions(data, False, ["error1"])
        # mock replaces the function so check mock was called
        mock_email.assert_called_once()

    def test_email_not_triggered_on_valid(self):
        result = _email_on_invalid("test.pdf", {"id": "X"}, True, [])
        assert result is None


class TestDuplicateDetection:
    """Tests for duplicate detection action."""

    def test_first_occurrence_returns_none(self, tmp_path):
        """First time a document is seen, no duplicate should be flagged."""
        store_path = str(tmp_path / "hashes.json")
        with patch("pipeline.actions.DUPLICATE_STORE_PATH", store_path):
            result = _duplicate_detection({"id": "UNIQUE-1", "amount": 100, "date": "01/01/2025", "_source_file": "a.pdf"})
        assert result is None

    def test_second_occurrence_detected(self, tmp_path):
        """Second time same doc hash is seen, duplicate should be detected."""
        store_path = str(tmp_path / "hashes.json")
        with patch("pipeline.actions.DUPLICATE_STORE_PATH", store_path):
            _duplicate_detection({"id": "DUP-1", "amount": 200, "date": "02/01/2025", "_source_file": "a.pdf"})
            result = _duplicate_detection({"id": "DUP-1", "amount": 200, "date": "02/01/2025", "_source_file": "b.pdf"})
        assert result is not None
        assert result["type"] == "duplicate_detected"

    def test_no_fields_returns_none(self):
        result = _duplicate_detection({"id": None, "amount": None, "date": None})
        assert result is None


class TestCsvExport:
    """Tests for CSV export action."""

    def test_csv_created(self, tmp_path):
        csv_path = str(tmp_path / "test.csv")
        with patch("pipeline.actions.CSV_OUTPUT_PATH", csv_path):
            result = _export_to_csv("test.pdf", {"name": "A", "amount": 100, "date": "01/01/2025", "id": "X"}, True)
        assert result is not None
        assert result["type"] == "csv_export"
        assert os.path.exists(csv_path)

        with open(csv_path) as f:
            reader = csv.reader(f)
            rows = list(reader)
        assert len(rows) == 2  # header + 1 data row
        assert rows[0][0] == "source_file"

    def test_csv_appends(self, tmp_path):
        csv_path = str(tmp_path / "test.csv")
        with patch("pipeline.actions.CSV_OUTPUT_PATH", csv_path):
            _export_to_csv("a.pdf", {"name": "A", "amount": 1, "date": "01/01/2025", "id": "1"}, True)
            _export_to_csv("b.pdf", {"name": "B", "amount": 2, "date": "02/01/2025", "id": "2"}, True)

        with open(csv_path) as f:
            rows = list(csv.reader(f))
        assert len(rows) == 3  # header + 2 data rows


