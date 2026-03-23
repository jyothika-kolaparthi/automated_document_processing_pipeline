"""Tests for the Extractor module."""

import os
import sys
import pytest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.extractor import extract_text, preprocess_image


class TestExtractText:
    """Tests for extract_text function."""

    def test_file_not_found_raises(self):
        """Should raise FileNotFoundError for missing files."""
        with pytest.raises(FileNotFoundError):
            extract_text("/nonexistent/file.pdf")

    def test_unsupported_extension_raises(self, tmp_path):
        """Should raise ValueError for unsupported file types."""
        test_file = tmp_path / "test.xyz"
        test_file.write_text("content")
        with pytest.raises(ValueError, match="Unsupported file type"):
            extract_text(str(test_file))

    @patch("pipeline.extractor.extract_text_from_pdf")
    def test_pdf_dispatches_correctly(self, mock_pdf, tmp_path):
        """PDF files should be routed to the PDF extractor."""
        test_file = tmp_path / "test.pdf"
        test_file.write_bytes(b"fake pdf")
        mock_pdf.return_value = "extracted text"

        result = extract_text(str(test_file))
        mock_pdf.assert_called_once_with(str(test_file))
        assert result == "extracted text"

    @patch("pipeline.extractor.extract_text_from_image")
    def test_image_dispatches_correctly(self, mock_img, tmp_path):
        """Image files should be routed to the image extractor."""
        for ext in [".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp"]:
            test_file = tmp_path / f"test{ext}"
            test_file.write_bytes(b"fake image")
            mock_img.return_value = "ocr text"

            result = extract_text(str(test_file))
            assert result == "ocr text"


class TestPreprocessImage:
    """Tests for image preprocessing."""

    def test_preprocess_returns_image(self):
        """Preprocessing should return a PIL Image."""
        from PIL import Image
        img = Image.new("RGB", (100, 100), "white")
        result = preprocess_image(img)
        assert result is not None
        assert hasattr(result, "size")

