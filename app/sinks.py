"""Where approved rows go. Writing the same document twice never makes two rows."""

import csv
import os
import threading
from pathlib import Path

COLUMNS = [
    "document_id", "vendor_name", "invoice_number", "invoice_date",
    "due_date", "tax", "total",
]


def to_row(document_id: str, data: dict) -> list[str]:
    return [document_id] + [str(data.get(c) if data.get(c) is not None else "") for c in COLUMNS[1:]]


def safe_cell(value: str) -> str:
    """A vendor name like '=HYPERLINK(...)' must not run as a spreadsheet formula."""
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


class CsvSink:
    def __init__(self, path: str):
        self.path = Path(path)
        self.lock = threading.Lock()

    def write(self, document_id: str, data: dict) -> None:
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            rows = []
            if self.path.exists():
                with self.path.open(newline="", encoding="utf-8") as f:
                    rows = list(csv.reader(f))
            if any(r and r[0] == document_id for r in rows):
                return
            with self.path.open("a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not rows:
                    writer.writerow(COLUMNS)
                writer.writerow([safe_cell(v) for v in to_row(document_id, data)])


class SheetsSink:
    def __init__(self, worksheet):
        self.sheet = worksheet
        self.lock = threading.Lock()

    def write(self, document_id: str, data: dict) -> None:
        with self.lock:
            existing = self.sheet.col_values(1)
            if document_id in existing:
                return
            if not existing:
                self.sheet.append_row(COLUMNS, value_input_option="RAW")
            # RAW: values are stored as text, never evaluated as formulas
            self.sheet.append_row(to_row(document_id, data), value_input_option="RAW")


def make_sink():
    sheet_id = os.getenv("GOOGLE_SHEET_ID")
    if not sheet_id:
        return CsvSink(os.getenv("CSV_PATH", "output/invoices.csv"))
    import gspread

    client = gspread.service_account(filename=os.environ["GOOGLE_CREDENTIALS_FILE"])
    return SheetsSink(client.open_by_key(sheet_id).sheet1)
