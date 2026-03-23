"""
Email Notifier Module
Sends email notifications for invalid invoices using personal Gmail account.

Uses hardcoded credentials — update sender/password below with your own.
"""

import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Optional

logger = logging.getLogger("pipeline.email")

# ============================================================
# ▼▼▼ YOUR PERSONAL EMAIL CREDENTIALS ▼▼▼
# ============================================================
SENDER_EMAIL = "jyothikakolaparthi@gmail.com"
SENDER_PASSWORD = "your app pass word"        # Gmail App Password
RECEIVER_EMAIL = "jyothikakolaparthi@gamil.com"
# ============================================================


def _build_invalid_invoice_email(
    source_file: str,
    parsed_data: dict,
    errors: List[str],
    recipient: Optional[str] = None,
) -> MIMEMultipart:
    """Build a formatted email for an invalid invoice."""
    recipient = recipient or RECEIVER_EMAIL

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"[PIPELINE ALERT] Invalid Invoice Detected — {source_file}"
    msg["From"] = SENDER_EMAIL
    msg["To"] = recipient

    # Plain text body
    error_list = "\n".join(f"  • {e}" for e in errors)
    text_body = f"""
Document Processing Pipeline — Invalid Invoice Alert
=====================================================

File: {source_file}

Extracted Fields:
  Name:   {parsed_data.get('name', 'N/A')}
  Amount: {parsed_data.get('amount', 'N/A')}
  Date:   {parsed_data.get('date', 'N/A')}
  ID:     {parsed_data.get('id', 'N/A')}

Validation Errors:
{error_list}

Action Required: Please review this invoice manually.

-----------------------------------------------------
This is an automated message from the Document Processing Pipeline.
"""

    # HTML body
    error_rows = "".join(f"<li style='color:#c0392b;'>{e}</li>" for e in errors)
    html_body = f"""
<html>
<body style="font-family: Arial, sans-serif; color: #333;">
  <div style="max-width: 600px; margin: 0 auto; border: 1px solid #ddd; border-radius: 8px; overflow: hidden;">
    <div style="background: #e74c3c; color: white; padding: 16px 24px;">
      <h2 style="margin: 0;">⚠ Invalid Invoice Detected</h2>
    </div>
    <div style="padding: 24px;">
      <p><strong>File:</strong> {source_file}</p>
      <h3 style="margin-top: 20px;">Extracted Fields</h3>
      <table style="width: 100%; border-collapse: collapse;">
        <tr><td style="padding: 6px; border-bottom: 1px solid #eee;"><strong>Name</strong></td>
            <td style="padding: 6px; border-bottom: 1px solid #eee;">{parsed_data.get('name', '<em>Not found</em>')}</td></tr>
        <tr><td style="padding: 6px; border-bottom: 1px solid #eee;"><strong>Amount</strong></td>
            <td style="padding: 6px; border-bottom: 1px solid #eee;">{parsed_data.get('amount', '<em>Not found</em>')}</td></tr>
        <tr><td style="padding: 6px; border-bottom: 1px solid #eee;"><strong>Date</strong></td>
            <td style="padding: 6px; border-bottom: 1px solid #eee;">{parsed_data.get('date', '<em>Not found</em>')}</td></tr>
        <tr><td style="padding: 6px; border-bottom: 1px solid #eee;"><strong>ID</strong></td>
            <td style="padding: 6px; border-bottom: 1px solid #eee;">{parsed_data.get('id', '<em>Not found</em>')}</td></tr>
      </table>
      <h3 style="margin-top: 20px; color: #e74c3c;">Validation Errors</h3>
      <ul>{error_rows}</ul>
      <p style="margin-top: 20px; padding: 12px; background: #ffeaa7; border-radius: 4px;">
        <strong>Action Required:</strong> Please review this invoice manually.
      </p>
    </div>
    <div style="background: #f8f9fa; padding: 12px 24px; font-size: 12px; color: #888;">
      Automated message from the Document Processing Pipeline
    </div>
  </div>
</body>
</html>
"""

    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))
    return msg


def is_email_configured() -> bool:
    """Check if personal email credentials are set."""
    return (
        SENDER_EMAIL != "your_email@gmail.com"
        and SENDER_PASSWORD != "your_app_password"
        and bool(SENDER_EMAIL)
        and bool(SENDER_PASSWORD)
    )


def send_invalid_invoice_email(
    source_file: str,
    parsed_data: dict,
    errors: List[str],
    recipient: Optional[str] = None,
) -> dict:
    """
    Send an email notification for an invalid invoice.

    Uses the hardcoded SENDER_EMAIL / SENDER_PASSWORD at the top of this file.
    Sends to RECEIVER_EMAIL (jyothikakolaparthi@gmail.com) by default.

    Args:
        source_file: Name of the source document.
        parsed_data: Extracted field data.
        errors: List of validation errors.
        recipient: Override recipient email.

    Returns:
        Dict with send status and details.
    """
    recipient = recipient or RECEIVER_EMAIL

    if not is_email_configured():
        logger.error(
            "Email not configured. Edit pipeline/email_notifier.py and set "
            "SENDER_EMAIL and SENDER_PASSWORD at the top of the file."
        )
        return {
            "status": "not_configured",
            "recipient": recipient,
            "error": (
                "Email credentials not set. "
                "Edit pipeline/email_notifier.py → set SENDER_EMAIL and SENDER_PASSWORD."
            ),
        }

    try:
        msg = _build_invalid_invoice_email(source_file, parsed_data, errors, recipient)

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)

        logger.info(f"Email sent from {SENDER_EMAIL} to {recipient} for {source_file}")
        return {
            "status": "sent",
            "recipient": recipient,
            "sender": SENDER_EMAIL,
            "subject": msg["Subject"],
        }

    except smtplib.SMTPAuthenticationError:
        logger.error("Email authentication failed — check your credentials")
        return {
            "status": "auth_failed",
            "recipient": recipient,
            "error": (
                "Authentication failed. For Gmail, use an App Password "
                "(https://myaccount.google.com/apppasswords), not your regular password."
            ),
        }

    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return {
            "status": "failed",
            "recipient": recipient,
            "error": str(e),
        }
