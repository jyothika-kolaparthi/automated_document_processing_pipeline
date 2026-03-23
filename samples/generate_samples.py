"""
Sample Document Generator
Creates test PDFs and images with known invoice-like content for testing the pipeline.
"""

import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from PIL import Image, ImageDraw, ImageFont


SAMPLES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated")


def create_sample_invoice_pdf(filename: str, data: dict):
    """Create a sample invoice PDF."""
    os.makedirs(SAMPLES_DIR, exist_ok=True)
    filepath = os.path.join(SAMPLES_DIR, filename)

    c = canvas.Canvas(filepath, pagesize=letter)
    width, height = letter

    # Header
    c.setFont("Helvetica-Bold", 24)
    c.drawString(1 * inch, height - 1 * inch, "INVOICE")

    # Invoice details
    c.setFont("Helvetica", 12)
    y = height - 1.8 * inch

    if data.get("id"):
        c.drawString(1 * inch, y, f"Invoice No: {data['id']}")
        y -= 0.3 * inch

    if data.get("date"):
        c.drawString(1 * inch, y, f"Date: {data['date']}")
        y -= 0.3 * inch

    y -= 0.3 * inch

    if data.get("name"):
        c.drawString(1 * inch, y, f"Bill To: {data['name']}")
        y -= 0.3 * inch

    y -= 0.5 * inch

    # Line items
    c.setFont("Helvetica-Bold", 12)
    c.drawString(1 * inch, y, "Description")
    c.drawString(4.5 * inch, y, "Amount")
    y -= 0.1 * inch
    c.line(1 * inch, y, 6.5 * inch, y)
    y -= 0.3 * inch

    c.setFont("Helvetica", 11)
    items = data.get("items", [{"desc": "Professional Services", "amount": data.get("amount", 0)}])
    for item in items:
        c.drawString(1 * inch, y, item["desc"])
        c.drawString(4.5 * inch, y, f"${item['amount']:,.2f}")
        y -= 0.25 * inch

    y -= 0.2 * inch
    c.line(1 * inch, y, 6.5 * inch, y)
    y -= 0.3 * inch

    # Total
    c.setFont("Helvetica-Bold", 14)
    if data.get("amount") is not None:
        c.drawString(3.5 * inch, y, f"Total: ${data['amount']:,.2f}")

    c.save()
    print(f"Created: {filepath}")
    return filepath


def create_sample_invoice_image(filename: str, data: dict):
    """Create a sample invoice as an image (PNG)."""
    os.makedirs(SAMPLES_DIR, exist_ok=True)
    filepath = os.path.join(SAMPLES_DIR, filename)

    img = Image.new("RGB", (800, 600), "white")
    draw = ImageDraw.Draw(img)

    # Use default font
    try:
        font_large = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
        font_medium = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 18)
        font_small = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
    except (OSError, IOError):
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()

    y = 30
    draw.text((50, y), "INVOICE", fill="black", font=font_large)
    y += 50

    if data.get("id"):
        draw.text((50, y), f"Invoice No: {data['id']}", fill="black", font=font_medium)
        y += 30

    if data.get("date"):
        draw.text((50, y), f"Date: {data['date']}", fill="black", font=font_medium)
        y += 30

    y += 20

    if data.get("name"):
        draw.text((50, y), f"Bill To: {data['name']}", fill="black", font=font_medium)
        y += 30

    y += 30
    draw.line([(50, y), (750, y)], fill="black", width=2)
    y += 20

    if data.get("amount") is not None:
        draw.text((50, y), "Professional Services", fill="black", font=font_small)
        draw.text((500, y), f"${data['amount']:,.2f}", fill="black", font=font_small)
        y += 30

    y += 10
    draw.line([(50, y), (750, y)], fill="black", width=2)
    y += 20

    if data.get("amount") is not None:
        draw.text((400, y), f"Total: ${data['amount']:,.2f}", fill="black", font=font_medium)

    img.save(filepath)
    print(f"Created: {filepath}")
    return filepath


def generate_all_samples():
    """Generate all sample documents for testing."""
    print("Generating sample documents...")
    print(f"Output directory: {SAMPLES_DIR}")
    print("-" * 40)

    # Sample 1: Standard invoice PDF
    create_sample_invoice_pdf("invoice_standard.pdf", {
        "name": "John Smith",
        "amount": 1500.00,
        "date": "01/15/2025",
        "id": "INV-2025-001",
        "items": [
            {"desc": "Web Development", "amount": 1000.00},
            {"desc": "Design Services", "amount": 500.00},
        ],
    })

    # Sample 2: High-amount invoice PDF
    create_sample_invoice_pdf("invoice_high_amount.pdf", {
        "name": "Acme Corporation",
        "amount": 25000.00,
        "date": "03/10/2025",
        "id": "INV-2025-002",
        "items": [
            {"desc": "Enterprise License", "amount": 20000.00},
            {"desc": "Support Package", "amount": 5000.00},
        ],
    })

    # Sample 3: Invoice with missing name (edge case)
    create_sample_invoice_pdf("invoice_missing_name.pdf", {
        "amount": 750.50,
        "date": "02/28/2025",
        "id": "INV-2025-003",
    })

    # Sample 4: Standard invoice image
    create_sample_invoice_image("invoice_standard.png", {
        "name": "Jane Doe",
        "amount": 3200.00,
        "date": "12/01/2024",
        "id": "INV-2024-100",
    })

    # Sample 5: Image with high amount
    create_sample_invoice_image("invoice_high_amount.png", {
        "name": "Global Tech Inc",
        "amount": 50000.00,
        "date": "06/15/2025",
        "id": "INV-2025-050",
    })

    # Sample 6: Minimal content image (edge case)
    create_sample_invoice_image("invoice_minimal.png", {
        "amount": 100.00,
        "date": "01/01/2025",
        "id": "INV-MIN",
    })

    print("-" * 40)
    print("Sample generation complete!")


if __name__ == "__main__":
    generate_all_samples()

