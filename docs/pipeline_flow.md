# 📊 Automated Document Processing Pipeline — Flow Overview

---

## 📌 Overview

This document describes the end-to-end processing flow implemented in the current codebase.

- Email notifications are handled via `pipeline/email_notifier.py`
- Recipient email can be provided per upload through the UI.

---

## 🚀 High-Level Flow

```
[User / Web UI]
        │
        │ Upload (file + optional validation rules + recipient email)
        ▼
[File Stored → uploads/ (timestamped)]
        │
        ▼
process_document(file_path, output_dir, validation_rules, recipient_email)
```

---

## 🔄 Pipeline Stages

### 🧩 Stage 1: Extraction (`pipeline.extractor`)
- PDF/Text Documents → Parsed using PDF text extraction
- Scanned/Image Files → OCR via Tesseract (pytesseract)
![upload page image](upload.png)
**Output:** Raw extracted text

---

### 🧠 Stage 2: Parsing (`pipeline.parser`)
Extract structured fields using regex + heuristics:

- name
- amount (numeric + currency normalized)
- date (multi-format support)
- id (invoice/receipt identifier)

**Output:** Structured data object

---

### ✅ Stage 3: Validation (`pipeline.validator`)
- Default rules → defined in `config.py`
- UI-provided rules → override defaults per upload

---

### ⚙️ Stage 4: Actions (`pipeline.actions.trigger_actions`)
Actions triggered based on parsed + validation results:

- `high_amount_alert` → logs warning for large values
- `missing_fields_alert` → logs missing required fields
- `manual_review_flag` → marks invalid documents
- `success_log` → logs successful processing
- `email_notification` → sends alert email on failure
- `duplicate_detected` → hash(ID|amount|date) based detection
- `csv_export` → append row to processed CSV

---

### 💾 Stage 5: Output & Persistence

- JSON Output  
  `output/{filename}_output.json`

- CSV Aggregation  
  `output/processed_invoices.csv`

- Duplicate Tracking  
  `output/.seen_hashes.json`

---

## 📊 Final Output

Includes:
- Extracted raw text
- Parsed structured fields
- Validation status + errors
- Triggered actions list

![result page image](result.png)
![result list page image](history.png)

---

## 📁 Implementation Map

- `app.py` → Flask routes + upload handling
- `pipeline/pipeline.py` → Orchestrator (Extraction → Parsing → Validation → Actions → Output)
- `pipeline/extractor.py` → PDF parsing + OCR
- `pipeline/parser.py` → Field extraction logic
- `pipeline/validator.py` → Validation rules + overrides
- `pipeline/actions.py` → Action execution
- `pipeline/email_notifier.py` → SMTP email notifications
- `config.py` → Default rules & feature flags

---

## ⚙️ Operational Notes

### 📧 Email Notifications
- Uses SMTP (Gmail App Password recommended)
- Sender config → `email_notifier.py`
- Recipient → provided via UI per upload

### 💰 Amount Threshold
- Default `max_value = 10,000`
- Exceeding → validation failure → triggers alert/email

### 🔁 Duplicate Detection
- Based on hash(ID | amount | date)
- Stored in: `output/.seen_hashes.json`

### 📄 Output Schema
- Refer: `schemas/output_schema.json`

---

## 🛠️ Troubleshooting

### ❌ OCR Issues
Ensure Tesseract is installed and available in PATH

### ❌ Email Failures
- Verify SMTP credentials in `email_notifier.py`
- Check network/firewall egress rules

---
