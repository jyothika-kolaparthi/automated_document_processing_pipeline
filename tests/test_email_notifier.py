"""Tests for the Email Notifier module."""

import os
import sys
import smtplib
import pytest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.email_notifier import send_invalid_invoice_email, _build_invalid_invoice_email, is_email_configured


class TestBuildEmail:
    """Tests for email construction."""

    def test_email_has_correct_subject(self):
        msg = _build_invalid_invoice_email(
            "invoice.pdf",
            {"name": "John", "amount": 100, "date": "01/01/2025", "id": "INV-1"},
            ["Amount too low"],
        )
        assert "invoice.pdf" in msg["Subject"]
        assert "Invalid Invoice" in msg["Subject"]

    def test_email_has_recipient(self):
        msg = _build_invalid_invoice_email(
            "test.pdf", {"name": None}, ["Missing name"],
            recipient="test@example.com"
        )
        assert msg["To"] == "test@example.com"

    def test_email_has_multipart(self):
        msg = _build_invalid_invoice_email(
            "test.pdf", {"name": "A", "amount": 1, "date": "d", "id": "i"}, ["err"]
        )
        payloads = msg.get_payload()
        assert len(payloads) == 2  # plain + html
        assert payloads[0].get_content_type() == "text/plain"
        assert payloads[1].get_content_type() == "text/html"

    def test_email_body_contains_errors(self):
        msg = _build_invalid_invoice_email(
            "test.pdf",
            {"name": None, "amount": None, "date": None, "id": None},
            ["Name is required", "Amount is required"],
        )
        # Get plain text part and decode it
        plain_part = msg.get_payload()[0]
        plain = plain_part.get_payload(decode=True).decode("utf-8")
        assert "Name is required" in plain
        assert "Amount is required" in plain


class TestIsEmailConfigured:
    """Tests for email configuration check."""

    @patch("pipeline.email_notifier.SENDER_EMAIL", "me@gmail.com")
    @patch("pipeline.email_notifier.SENDER_PASSWORD", "myapppassword")
    def test_returns_true_when_configured(self):
        assert is_email_configured() is True

    @patch("pipeline.email_notifier.SENDER_EMAIL", "your_email@gmail.com")
    @patch("pipeline.email_notifier.SENDER_PASSWORD", "your_app_password")
    def test_returns_false_when_defaults(self):
        assert is_email_configured() is False

    @patch("pipeline.email_notifier.SENDER_EMAIL", "me@gmail.com")
    @patch("pipeline.email_notifier.SENDER_PASSWORD", "your_app_password")
    def test_returns_false_when_password_is_default(self):
        assert is_email_configured() is False


class TestSendEmail:
    """Tests for email sending."""

    @patch("pipeline.email_notifier.SENDER_EMAIL", "your_email@gmail.com")
    @patch("pipeline.email_notifier.SENDER_PASSWORD", "your_app_password")
    def test_not_configured_when_defaults(self):
        """Should return not_configured when credentials are placeholders."""
        result = send_invalid_invoice_email("test.pdf", {"name": "A"}, ["error"])
        assert result["status"] == "not_configured"
        assert "not set" in result["error"]

    @patch("pipeline.email_notifier.smtplib.SMTP")
    @patch("pipeline.email_notifier.SENDER_PASSWORD", "myapppassword")
    @patch("pipeline.email_notifier.SENDER_EMAIL", "me@gmail.com")
    def test_sends_when_configured(self, mock_smtp):
        """Should send email when real credentials are set."""
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__ = MagicMock(return_value=mock_server)
        mock_smtp.return_value.__exit__ = MagicMock(return_value=False)

        result = send_invalid_invoice_email("test.pdf", {"name": "A"}, ["error"])
        assert result["status"] == "sent"
        assert result["sender"] == "me@gmail.com"
        mock_server.starttls.assert_called_once()
        mock_server.login.assert_called_once_with("me@gmail.com", "myapppassword")
        mock_server.send_message.assert_called_once()

    @patch("pipeline.email_notifier.smtplib.SMTP")
    @patch("pipeline.email_notifier.SENDER_PASSWORD", "wrongpass")
    @patch("pipeline.email_notifier.SENDER_EMAIL", "me@gmail.com")
    def test_auth_failure(self, mock_smtp):
        """Should return auth_failed on bad credentials."""
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__ = MagicMock(return_value=mock_server)
        mock_smtp.return_value.__exit__ = MagicMock(return_value=False)
        mock_server.login.side_effect = smtplib.SMTPAuthenticationError(535, b"Bad credentials")

        result = send_invalid_invoice_email("test.pdf", {"name": "A"}, ["error"])
        assert result["status"] == "auth_failed"
        assert "App Password" in result["error"]

    @patch("pipeline.email_notifier.smtplib.SMTP")
    @patch("pipeline.email_notifier.SENDER_PASSWORD", "pass")
    @patch("pipeline.email_notifier.SENDER_EMAIL", "me@gmail.com")
    def test_connection_error(self, mock_smtp):
        """Should return failed on connection error."""
        mock_smtp.side_effect = Exception("Connection refused")

        result = send_invalid_invoice_email("test.pdf", {"name": "A"}, ["error"])
        assert result["status"] == "failed"
        assert "Connection refused" in result["error"]

    def test_custom_recipient(self):
        result = send_invalid_invoice_email(
            "test.pdf", {"name": "A"}, ["error"],
            recipient="custom@example.com"
        )
        assert result["recipient"] == "custom@example.com"
