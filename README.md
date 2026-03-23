# 📄 Automated Document Processing Pipeline

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![Flask](https://img.shields.io/badge/Flask-Web%20UI-green)
![OCR](https://img.shields.io/badge/OCR-Tesseract-orange)
![Status](https://img.shields.io/badge/Status-Active-success)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

A modular Python-based pipeline to **extract, validate, and process structured data** from documents (PDFs & images), with automated actions like alerts, deduplication, and exports — exposed via a lightweight Flask UI.

---

## 🚀 Overview

This system enables:

- 📤 Upload documents via a web UI
- 🔍 Extract data using PDF parsing or OCR (Tesseract)
- 🧠 Parse structured fields (Name, Amount, Date, ID)
- ✅ Validate against configurable rules (default + per-upload overrides)
- ⚙️ Trigger actions (email alerts, CSV export, duplicate detection, etc.)
- 📊 View results instantly in the UI

Designed to be **simple, extensible, and production-ready**.

---

## ✨ Core Features

- Web UI (Flask)
- Smart Extraction (PDF + OCR)
- Flexible Parsing (Regex-based)
- Dynamic Validation (config + UI overrides)
- Automated Actions (alerts, CSV, dedup)
- Structured Outputs (JSON + CSV)
- Test Coverage

---

## ⚡ Quick Start

### Requirements

- Python 3.9+
- Tesseract OCR

### Setup

```
brew install tesseract
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

### Run

```
python app.py
```

Open: http://127.0.0.1:5000

---

## 🔄 Processing Flow

```
Upload → Extraction → Parsing → Validation → Actions → Output
```

---
## 📊 Detailed Pipeline Flow

For a complete step-by-step breakdown of the pipeline, including all stages, actions, and internal components:

👉 [View Full Pipeline Flow Diagram](docs/pipeline_flow.md)

---

## 📁 Project Structure

```
automated_document_processing_pipeline/
├─ app.py
├─ config.py
├─ pipeline/
│  ├─ extractor.py
│  ├─ parser.py
│  ├─ validator.py
│  ├─ actions.py
│  ├─ email_notifier.py
│  └─ pipeline.py
├─ templates/
├─ tests/
└─ output/
```

---

## 📤 Outputs

### JSON
```
output/{document}_output.json
```

### CSV
```
output/processed_invoices.csv
```

---

## 🧪 Testing

```
pytest tests/ -v
```

---

## 🔮 Future Scope

Planned enhancements to evolve the pipeline into a more scalable and intelligent system:

### 📊 Analytics & Monitoring
- Real-time dashboard for processing metrics and system health
- Insights into validation failures and processing trends

### 🤖 Intelligent Data Extraction
- Integrate AI/LLM-based extraction to replace regex heuristics
- Improve accuracy for unstructured and complex documents

### 🧾 Batch & Bulk Processing
- Support for multi-file uploads and ZIP ingestion
- Queue-based execution for large workloads

### 🔗 Integrations & Extensibility
- Cloud storage integration (S3, Azure)
- Event-driven pipelines using Kafka / webhooks
- API integrations with external systems (ERP, finance tools)

### 🧩 Dynamic Schema & Custom Fields
- Allow users to define custom fields at upload time
- Dynamic validation rules for user-defined schemas
- Configurable field mappings for different document types


---

