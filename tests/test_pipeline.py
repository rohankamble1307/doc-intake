import csv
import os
from pathlib import Path
from types import SimpleNamespace

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.extract import ClaudeExtractor, DemoExtractor
from app.main import create_app
from app.pipeline import Pipeline
from app.sinks import CsvSink, SheetsSink

URL = os.getenv("TEST_DATABASE_URL", "postgresql://app:app@localhost:5432/intake_test")
SAMPLES = Path(__file__).parent.parent / "samples"
VENDORS = Path(__file__).parent.parent / "vendors.txt"


@pytest.fixture
def setup(tmp_path):
    with psycopg.connect(URL, autocommit=True) as db:  # wipes the TEST database
        db.execute("DROP TABLE IF EXISTS edits, documents")
    out = tmp_path / "out.csv"
    pipeline = Pipeline(URL, DemoExtractor(), CsvSink(str(out)), str(VENDORS))
    return pipeline, TestClient(create_app(pipeline)), out


def upload(client, name):
    files = {"file": (name, (SAMPLES / name).read_bytes(), "application/pdf")}
    return client.post("/documents", files=files).json()


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def test_clean_invoice_goes_straight_through(setup):
    _, client, out = setup
    doc = upload(client, "01_clean.pdf")
    assert doc["status"] == "written" and doc["auto_approved"]
    assert rows(out)[0]["total"] == "5074.00"


@pytest.mark.parametrize(
    "name,reason",
    [("02_wrong_total.pdf", "do not add up"), ("03_new_vendor.pdf", "unknown vendor")],
)
def test_failed_rules_go_to_review(setup, name, reason):
    _, client, out = setup
    doc = upload(client, name)
    assert doc["status"] == "needs_review"
    assert any(reason in r for r in doc["reasons"])
    assert not out.exists()


def test_same_file_twice_is_one_document_and_one_row(setup):
    _, client, out = setup
    assert upload(client, "01_clean.pdf")["id"] == upload(client, "01_clean.pdf")["id"]
    assert len(rows(out)) == 1


def test_same_invoice_in_another_file_cannot_be_paid_twice(setup):
    _, client, out = setup
    upload(client, "01_clean.pdf")
    dup = upload(client, "04_duplicate.pdf")
    assert "possible duplicate invoice" in dup["reasons"]
    res = client.post(f"/documents/{dup['id']}/approve", json={"data": dup["extracted"]})
    assert res.status_code == 409
    assert len(rows(out)) == 1


def test_human_fix_is_logged_and_written(setup):
    pipeline, client, out = setup
    doc = upload(client, "02_wrong_total.pdf")
    fixed = doc["extracted"] | {"total": "5310.00"}
    res = client.post(f"/documents/{doc['id']}/approve", json={"data": fixed, "seconds": 40})
    assert res.json()["status"] == "written"
    assert rows(out)[0]["total"] == "5310.00"
    with pipeline.db() as db:
        edits = db.execute("SELECT field, old_value, new_value FROM edits").fetchall()
    assert edits == [{"field": "total", "old_value": "5810.00", "new_value": "5310.00"}]
    again = client.post(f"/documents/{doc['id']}/approve", json={"data": fixed})
    assert again.status_code == 409


def test_sheet_down_keeps_document_approved_until_retry(setup):
    pipeline, client, out = setup
    good = pipeline.sink

    class Down:
        def write(self, *_):
            raise OSError("sheet unreachable")

    pipeline.sink = Down()
    doc = upload(client, "01_clean.pdf")
    assert doc["status"] == "approved"
    pipeline.sink = good
    assert client.post(f"/documents/{doc['id']}/retry-write").json()["status"] == "written"
    assert len(rows(out)) == 1


def test_unreadable_pdf_goes_to_review(setup):
    _, client, _ = setup
    res = client.post("/documents", files={"file": ("bad.pdf", b"not a pdf", "application/pdf")})
    assert res.json()["status"] == "needs_review"


def test_other_file_types_are_rejected(setup):
    _, client, _ = setup
    res = client.post("/documents", files={"file": ("x.html", b"<b>", "text/html")})
    assert res.status_code == 415


def test_formula_cells_are_neutralised(tmp_path):
    CsvSink(str(tmp_path / "a.csv")).write("1", {"vendor_name": "=HYPERLINK('x')"})
    assert rows(tmp_path / "a.csv")[0]["vendor_name"].startswith("'=")


def test_sheets_write_is_idempotent():
    class Sheet:
        def __init__(self):
            self.data = []

        def col_values(self, _):
            return [r[0] for r in self.data]

        def append_row(self, row, value_input_option):
            assert value_input_option == "RAW"
            self.data.append(row)

    sheet = Sheet()
    sink = SheetsSink(sheet)
    sink.write("1", {"total": "5"})
    sink.write("1", {"total": "5"})
    assert len(sheet.data) == 2  # header + one row


class FakeClient:
    def __init__(self, blocks, stop="tool_use"):
        self.sent = None
        self.response = SimpleNamespace(content=blocks, stop_reason=stop)
        self.messages = self

    def create(self, **kwargs):
        self.sent = kwargs
        return self.response


def test_claude_request_and_response_handling():
    block = SimpleNamespace(type="tool_use", name="record_invoice", input={"total": "1"})
    client = FakeClient([block])
    assert ClaudeExtractor(client, "m").extract(b"", "hello") == {"total": "1"}
    assert client.sent["tool_choice"] == {"type": "auto"}
    ClaudeExtractor(client, "m").extract(b"%PDF", "")  # a scan is sent as a PDF
    assert client.sent["messages"][0]["content"][0]["type"] == "document"
    with pytest.raises(ValueError):
        ClaudeExtractor(FakeClient([], "end_turn"), "m").extract(b"", "x")
