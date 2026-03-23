"""Tests for the Parser module."""

import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.parser import parse_fields, parse_name, parse_amount, parse_date, parse_id


class TestParseName:
    """Tests for name extraction."""

    def test_name_with_label(self):
        assert parse_name("Name: John Smith") == "John Smith"

    def test_bill_to_format(self):
        assert parse_name("Bill To: Jane Doe") == "Jane Doe"

    def test_customer_format(self):
        assert parse_name("Customer: Acme Corp") == "Acme Corp"

    def test_client_format(self):
        assert parse_name("Client: Bob Johnson") == "Bob Johnson"

    def test_no_name_returns_none(self):
        assert parse_name("Random text with nothing useful here") is None

    def test_name_with_trailing_newline(self):
        result = parse_name("Name: John Smith\nAddress: 123 Main St")
        assert result == "John Smith"


class TestParseAmount:
    """Tests for amount extraction."""

    def test_total_with_dollar(self):
        assert parse_amount("Total: $1,500.00") == 1500.00

    def test_amount_due(self):
        assert parse_amount("Amount Due: $750.50") == 750.50

    def test_grand_total(self):
        assert parse_amount("Grand Total: $25,000.00") == 25000.00

    def test_bare_dollar(self):
        assert parse_amount("Service fee: $100.00") == 100.00

    def test_no_amount_returns_none(self):
        assert parse_amount("No amount here") is None

    def test_large_amount(self):
        assert parse_amount("Total: $1,000,000.00") == 1000000.00

    def test_amount_without_dollar(self):
        assert parse_amount("Amount: 500.00") == 500.00


class TestParseDate:
    """Tests for date extraction."""

    def test_mm_dd_yyyy(self):
        assert parse_date("Date: 01/15/2025") == "01/15/2025"

    def test_mm_dd_yyyy_dash(self):
        assert parse_date("Date: 03-10-2025") == "03-10-2025"

    def test_yyyy_mm_dd(self):
        assert parse_date("Invoice Date: 2025-01-15") == "2025-01-15"

    def test_date_with_month_name(self):
        assert parse_date("Date: 15 January 2025") == "15 January 2025"

    def test_date_with_abbreviated_month(self):
        assert parse_date("Date: 15 Jan 2025") == "15 Jan 2025"

    def test_no_date_returns_none(self):
        assert parse_date("No date in this text") is None

    def test_due_date(self):
        assert parse_date("Due Date: 02/28/2025") == "02/28/2025"


class TestParseId:
    """Tests for ID extraction."""

    def test_invoice_no(self):
        assert parse_id("Invoice No: INV-2025-001") == "INV-2025-001"

    def test_invoice_hash(self):
        assert parse_id("Invoice #: INV001") == "INV001"

    def test_receipt_number(self):
        assert parse_id("Receipt Number: REC-123") == "REC-123"

    def test_reference_id(self):
        assert parse_id("Reference ID: REF456") == "REF456"

    def test_no_id_returns_none(self):
        assert parse_id("Nothing useful in this text at all") is None


class TestParseFields:
    """Tests for the full parse_fields function."""

    def test_complete_invoice_text(self):
        text = """
        INVOICE
        Invoice No: INV-2025-001
        Date: 01/15/2025
        Bill To: John Smith

        Description          Amount
        Web Development      $1,000.00
        Design Services      $500.00

        Total: $1,500.00
        """
        result = parse_fields(text)
        assert result["name"] == "John Smith"
        assert result["amount"] == 1500.00
        assert result["date"] == "01/15/2025"
        assert result["id"] == "INV-2025-001"

    def test_empty_text(self):
        result = parse_fields("")
        assert result["name"] is None
        assert result["amount"] is None
        assert result["date"] is None
        assert result["id"] is None

    def test_partial_data(self):
        text = "Invoice No: INV-100\nTotal: $500.00"
        result = parse_fields(text)
        assert result["id"] == "INV-100"
        assert result["amount"] == 500.00
        assert result["name"] is None
        assert result["date"] is None

