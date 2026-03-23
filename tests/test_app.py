"""Tests for the Flask web application."""

import io
import os
import sys
import json
import pytest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app


@pytest.fixture
def client():
    """Flask test client."""
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


class TestRoutes:
    """Tests for all Flask routes."""

    def test_index_page(self, client):
        """Upload page should render."""
        response = client.get("/")
        assert response.status_code == 200
        assert b"Upload" in response.data

    def test_results_page(self, client):
        """Results page should render."""
        response = client.get("/results")
        assert response.status_code == 200
        assert b"Processed Documents" in response.data



class TestUpload:
    """Tests for file upload functionality."""

    def test_upload_no_file(self, client):
        """Upload with no file should redirect."""
        response = client.post("/upload", data={}, follow_redirects=True)
        assert response.status_code == 200
        assert b"No file selected" in response.data

    def test_upload_empty_filename(self, client):
        """Upload with empty filename should redirect."""
        data = {"file": (io.BytesIO(b""), "")}
        response = client.post("/upload", data=data, content_type="multipart/form-data", follow_redirects=True)
        assert response.status_code == 200
        assert b"No file selected" in response.data

    def test_upload_unsupported_type(self, client):
        """Upload with unsupported file type should redirect with error."""
        data = {"file": (io.BytesIO(b"content"), "test.xyz")}
        response = client.post("/upload", data=data, content_type="multipart/form-data", follow_redirects=True)
        assert response.status_code == 200
        assert b"Unsupported file type" in response.data

    @patch("app.process_document")
    def test_upload_valid_pdf(self, mock_process, client):
        """Upload a valid PDF should process and show result."""
        mock_process.return_value = {
            "source_file": "test.pdf",
            "source_path": "/tmp/test.pdf",
            "extraction": {"status": "success", "error": None},
            "extracted_fields": {"name": "John", "amount": 100.0, "date": "01/01/2025", "id": "INV-1"},
            "validation": {"is_valid": True, "errors": [], "custom_rules_applied": False},
            "actions_triggered": [{"type": "success_log", "status": "triggered", "message": "ok"}],
            "processing_time_seconds": 0.1,
            "processed_at": "2025-01-01T00:00:00",
        }

        data = {"file": (io.BytesIO(b"%PDF-1.4 fake"), "invoice.pdf")}
        response = client.post("/upload", data=data, content_type="multipart/form-data", follow_redirects=True)
        assert response.status_code == 200
        assert b"John" in response.data
        mock_process.assert_called_once()

    @patch("app.process_document")
    def test_upload_with_custom_rules(self, mock_process, client):
        """Upload with custom validation rules should pass them to the pipeline."""
        mock_process.return_value = {
            "source_file": "test.pdf",
            "source_path": "/tmp/test.pdf",
            "extraction": {"status": "success", "error": None},
            "extracted_fields": {"name": "A", "amount": 50.0, "date": "01/01/2025", "id": "X1"},
            "validation": {"is_valid": False, "errors": ["Amount exceeds max"], "custom_rules_applied": True},
            "actions_triggered": [{"type": "manual_review_flag", "status": "triggered", "message": "flagged"}],
            "processing_time_seconds": 0.05,
            "processed_at": "2025-01-01T00:00:00",
        }

        data = {
            "file": (io.BytesIO(b"%PDF-1.4 fake"), "invoice.pdf"),
            "use_custom_validation": "on",
            "amount_max_value": "10",
            "amount_required": "on",
        }
        response = client.post("/upload", data=data, content_type="multipart/form-data", follow_redirects=True)
        assert response.status_code == 200
        # Verify process_document was called with custom validation rules
        mock_process.assert_called_once()
        _, kwargs = mock_process.call_args
        validation_rules = kwargs.get("validation_rules")
        assert validation_rules is not None
        assert "amount" in validation_rules
        assert validation_rules["amount"]["max_value"] == 10.0

