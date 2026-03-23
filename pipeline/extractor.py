"""
Extractor Module
Extracts raw text from PDF and image files.
Uses pdfplumber for PDFs. For images / scanned PDFs uses Tesseract OCR
when available, otherwise falls back to EasyOCR (pure-Python, no system
dependency).
"""

import logging
import os
from pathlib import Path

import pdfplumber
from PIL import Image, ImageFilter

from config import SUPPORTED_IMAGE_EXTENSIONS, SUPPORTED_PDF_EXTENSIONS

logger = logging.getLogger("pipeline.extractor")

# ---------------------------------------------------------------------------
# Detect which OCR backend is available
# ---------------------------------------------------------------------------
_OCR_BACKEND = None  # will be set to "tesseract" or "easyocr"


def _tesseract_available() -> bool:
    """Return True if the tesseract binary is reachable."""
    try:
        import pytesseract

        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


if _tesseract_available():
    _OCR_BACKEND = "tesseract"
    logger.info("OCR backend: Tesseract")
else:
    try:
        import easyocr  # noqa: F401

        _OCR_BACKEND = "easyocr"
        logger.info("OCR backend: EasyOCR (Tesseract not found, using fallback)")
    except ImportError:
        _OCR_BACKEND = None
        logger.warning(
            "No OCR backend available. Install Tesseract (brew install tesseract) "
            "or pip install easyocr to enable image extraction."
        )

# Lazy-initialised EasyOCR reader (heavy on first load)
_easyocr_reader = None


def _get_easyocr_reader():
    global _easyocr_reader
    if _easyocr_reader is None:
        import easyocr

        _easyocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
    return _easyocr_reader


# ---------------------------------------------------------------------------
# Image pre-processing
# ---------------------------------------------------------------------------


def preprocess_image(image: Image.Image) -> Image.Image:
    """Pre-process an image for better OCR accuracy."""
    gray = image.convert("L")
    sharpened = gray.filter(ImageFilter.SHARPEN)
    threshold = 150
    binary = sharpened.point(lambda x: 255 if x > threshold else 0, "1")
    return binary


# ---------------------------------------------------------------------------
# OCR helpers
# ---------------------------------------------------------------------------


def _ocr_image(image: Image.Image) -> str:
    """Run OCR on a PIL Image using whichever backend is available."""
    if _OCR_BACKEND == "tesseract":
        import pytesseract

        processed = preprocess_image(image)
        return pytesseract.image_to_string(processed).strip()

    if _OCR_BACKEND == "easyocr":
        import numpy as np

        # EasyOCR expects a numpy array or file path
        gray = image.convert("L")
        img_array = np.array(gray)
        reader = _get_easyocr_reader()
        results = reader.readtext(img_array, detail=0)
        return "\n".join(results).strip()

    raise RuntimeError(
        "No OCR engine available. "
        "Install Tesseract (brew install tesseract) or run: pip install easyocr"
    )


def _ocr_file(file_path: str) -> str:
    """Run OCR on an image file."""
    image = Image.open(file_path)
    return _ocr_image(image)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def extract_text_from_image(file_path: str) -> str:
    """Extract text from an image file using the best available OCR engine."""
    return _ocr_file(file_path)


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from a PDF file.
    Uses pdfplumber for text-based PDFs.
    Falls back to OCR for scanned / image-based pages.
    """
    text_parts = []

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text and page_text.strip():
                text_parts.append(page_text.strip())
            else:
                # Scanned page – try OCR
                try:
                    page_image = page.to_image(resolution=300)
                    pil_image = page_image.original
                    ocr_text = _ocr_image(pil_image)
                    if ocr_text:
                        text_parts.append(ocr_text)
                except Exception as e:
                    logger.warning(f"OCR failed for a PDF page: {e}")

    return "\n".join(text_parts)


def extract_text(file_path: str) -> str:
    """
    Main extraction function. Detects file type and delegates
    to the appropriate extraction method.

    Args:
        file_path: Path to the document (PDF or image).

    Returns:
        Extracted raw text string.

    Raises:
        ValueError: If the file type is not supported.
        FileNotFoundError: If the file does not exist.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = path.suffix.lower()

    if ext in SUPPORTED_PDF_EXTENSIONS:
        return extract_text_from_pdf(file_path)
    elif ext in SUPPORTED_IMAGE_EXTENSIONS:
        return extract_text_from_image(file_path)
    else:
        raise ValueError(
            f"Unsupported file type: {ext}. "
            f"Supported: {SUPPORTED_PDF_EXTENSIONS | SUPPORTED_IMAGE_EXTENSIONS}"
        )
