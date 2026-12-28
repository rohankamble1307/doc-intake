# AI-Powered Document Intake & Duplicate Invoice Detection System

### An Intelligent Document Processing System for Invoice Extraction, Duplicate Detection, Data Validation and Automated Document Management.

![Python](https://img.shields.io/badge/Python-Backend-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi)
![AI](https://img.shields.io/badge/AI-Document%20Processing-purple)
![OCR](https://img.shields.io/badge/OCR-Text%20Extraction-orange)
![Database](https://img.shields.io/badge/Database-Integration-blue)

## Overview

The AI-Powered Document Intake & Duplicate Invoice Detection System is designed to automate the process of receiving, processing, validating and managing business documents such as invoices, bills and PDF files.

In many organizations, financial documents are uploaded and processed manually. This can result in duplicate entries, incorrect information, unnecessary paperwork and time-consuming verification.

This project aims to simplify that process by introducing automated document processing and duplicate detection mechanisms.

The system accepts uploaded documents, checks whether a document or invoice already exists, extracts important invoice information and validates the extracted data before it is stored.

It also helps identify potentially duplicated invoices, reducing the chances of processing the same bill multiple times.

## Key Features

- **Document Upload:** Supports uploading invoices, bills and PDF documents.
- **Duplicate File Detection:** Identifies previously uploaded identical files using file hashing.
- **Duplicate Invoice Detection:** Checks invoice information to identify potentially repeated invoices.
- **Invoice Data Extraction:** Extracts important details such as invoice number, vendor name, date and total amount.
- **Document Processing:** Processes uploaded documents and organizes extracted information.
- **Data Validation:** Checks extracted information for missing or inconsistent fields.
- **Human Review:** Allows uncertain or potentially duplicated documents to be reviewed before approval.
- **Document Management:** Maintains document processing records and their statuses.
- **Database Integration:** Stores document information and processing results.

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[Document Upload]
    B --> C[Document Intake Pipeline]

    C --> D[File Hash Generation]
    D --> E{Duplicate File?}

    E -->|Yes| F[Duplicate Alert]
    E -->|No| G[Text Extraction / OCR]

    G --> H[Invoice Data Extraction]
    H --> I[Invoice Validation]

    I --> J{Duplicate Invoice?}
    J -->|Yes| K[Review Queue]
    J -->|No| L{Validation Passed?}

    L -->|No| K
    L -->|Yes| M[Database Storage]

    K --> N[Human Review]
    N --> M
```

## How It Works

### 1. Document Upload

Users upload business documents such as:

- PDF invoices
- Scanned bills
- Digital invoices
- Financial documents

The system receives the uploaded document and initiates the processing workflow.

### 2. Duplicate File Detection

The system generates a SHA-256 hash for each uploaded file.

The generated hash is compared against previously stored file hashes.

If the hash already exists, the system identifies the file as an exact duplicate and prevents unnecessary reprocessing.

### 3. Document Text Extraction

After the initial duplicate check, the system extracts text from the uploaded document.

For scanned documents, OCR can be used to recognize text from document images.

### 4. Invoice Information Extraction

The system identifies important invoice information, including:

| Field | Description |
|---|---|
| Vendor Name | Name of the supplier |
| Invoice Number | Unique invoice identifier |
| Invoice Date | Date of invoice generation |
| Due Date | Payment due date, if available |
| Total Amount | Total invoice amount |
| Line Items | Individual products or services |
| GST Details | Tax-related information, if available |

### 5. Duplicate Invoice Detection

File-level duplicate detection alone is not sufficient because the same invoice can be uploaded with a different filename or as a rescanned PDF.

Therefore, invoice-level checks can compare:

- Invoice number
- Vendor name
- Invoice date
- Total amount
- Previously processed invoice records

This helps identify potential duplicate invoices even when their file formats or filenames differ.

### 6. Data Validation

Extracted information is checked for completeness and consistency.

Examples include:

- Checking whether mandatory invoice fields are present.
- Validating invoice dates.
- Checking whether line-item totals match the invoice total.
- Identifying unknown vendors.
- Flagging incomplete or inconsistent information.

### 7. Human Review

Documents with uncertain extraction results, validation failures or potential duplicates are sent for manual review.

This ensures that questionable records are not automatically treated as verified invoices.

### 8. Database Storage

After successful validation and approval, the extracted invoice information and associated document records are stored in the database.

## Duplicate Detection Methods

The system uses two different levels of duplicate identification.

| Detection Method | Purpose |
|---|---|
| SHA-256 Hashing | Identifies identical file contents |
| Invoice Number Matching | Identifies repeated invoice identifiers |
| Vendor Matching | Helps identify invoices from the same supplier |
| Amount and Date Matching | Helps identify potentially duplicated invoice records |

**Important:** Matching invoice details can indicate a potential duplicate, but should not automatically reject legitimate invoices without appropriate verification.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development and document processing |
| FastAPI | API development |
| SHA-256 | File-level duplicate detection |
| OCR | Text extraction from scanned documents |
| PDF Processing | Reading digital PDF documents |
| AI / NLP | Structured invoice information extraction |
| Pydantic | Data validation |
| PostgreSQL | Document and invoice data storage |

*Adjust this table to match the libraries and services actually used in your implementation.*

## Installation and Setup

### Prerequisites

- Python 3.x
- Git
- Required project dependencies
- Database service, if configured

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd YOUR_PROJECT_FOLDER
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment.

**Windows:**

```bash
venv\Scripts\activate
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file and configure the required application and database settings.

```env
DATABASE_URL=your_database_connection
```

Add other required configuration values according to the actual implementation.

### 5. Run the Application

If the project uses FastAPI:

```bash
uvicorn main:app --reload
```

Open the API documentation:

http://localhost:8000/docs

*Replace the entry-point module and command if your project uses a different structure.*

## Example Use Case

Consider a company receiving multiple vendor invoices.

An employee uploads an invoice with the following details:

| Field | Value |
|---|---|
| Vendor | ABC Enterprises |
| Invoice Number | INV-1025 |
| Invoice Date | 20 December 2026 |
| Total Amount | ₹25,000 |

If the same invoice is uploaded again, the system checks its file hash and invoice information.

If an identical file is detected, it can be flagged immediately.

If the file is different but the invoice details match an existing record, the system can flag it as a potential duplicate for further verification.

## Benefits

- Reduces repetitive manual document processing.
- Helps prevent duplicate invoice entries.
- Improves invoice data organization.
- Makes document verification more efficient.
- Reduces the risk of incorrect financial records.
- Provides a structured document processing workflow.
- Supports human verification for uncertain cases.

## Future Improvements

- Advanced OCR for complex scanned invoices.
- Improved AI-based invoice extraction.
- Support for additional document formats.
- Automated email-based document intake.
- Advanced duplicate detection using document similarity.
- Role-based access control.
- Real-time document processing dashboard.
- Integration with accounting and ERP systems.
- Automated reporting and analytics.

## Learning Outcomes

Through this project, I explored concepts related to:

- Intelligent Document Processing (IDP).
- Document intake automation.
- File hashing and duplicate detection.
- PDF processing and OCR.
- Structured information extraction.
- Invoice validation.
- Database management.
- Backend API development.
- Human-in-the-loop workflows.
- Financial document automation.

## Author

**Rohan Kamble**

GitHub: https://github.com/rohankamble1307

---

*Built to explore intelligent document processing, invoice automation and duplicate detection for business workflows.*
