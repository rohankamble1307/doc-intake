"""received -> extracted -> needs_review | approved -> written"""

import hashlib
import logging
import uuid
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .extract import pdf_text
from .models import invoice_key, parse, rule_failures

SCHEMA = (Path(__file__).parent / "schema.sql").read_text()
log = logging.getLogger("intake")


class Conflict(Exception):
    pass


class Pipeline:
    def __init__(self, database_url: str, extractor, sink, vendors_file: str):
        self.database_url = database_url
        self.extractor = extractor
        self.sink = sink
        self.vendors_file = Path(vendors_file)
        with self.db() as db:
            db.execute(SCHEMA)

    def db(self):
        # one short connection per step: simple, and plenty for a small office
        return psycopg.connect(self.database_url, row_factory=dict_row, autocommit=True)

    def known_vendors(self) -> set[str]:
        lines = self.vendors_file.read_text(encoding="utf-8").splitlines()
        return {line.strip().casefold() for line in lines if line.strip()}

    def get(self, document_id: str) -> dict | None:
        with self.db() as db:
            return db.execute("SELECT * FROM documents WHERE id = %s", [document_id]).fetchone()

    def ingest(self, filename: str, content: bytes) -> dict:
        digest = hashlib.sha256(content).hexdigest()
        with self.db() as db:
            new = db.execute(
                """INSERT INTO documents (id, filename, sha256, content, status)
                   VALUES (%s, %s, %s, %s, 'received') ON CONFLICT (sha256) DO NOTHING
                   RETURNING id""",
                [uuid.uuid4().hex, filename, digest, content],
            ).fetchone()
            if not new:
                old = db.execute("SELECT * FROM documents WHERE sha256 = %s", [digest]).fetchone()
                if old["status"] not in ("received", "extracted"):
                    return old
                new = old  # an earlier run stopped half way: process it again
        return self.process(new["id"])

    def process(self, document_id: str) -> dict:
        doc = self.get(document_id)
        content = bytes(doc["content"])
        text, data, reasons = "", {}, []
        try:
            text = pdf_text(doc["filename"], content)
            data = self.extractor.extract(content, text)
        except Exception as error:  # any failure goes to a human; nothing gets lost
            log.exception("extraction failed for %s", document_id)
            reasons = [f"extraction failed ({type(error).__name__})"]

        unsure = data.pop("unsure_fields", [])
        if data.get("tax") is None:
            data.pop("tax", None)
        inv = None
        if data:
            inv, problems = parse(data)
            reasons += problems
        if inv:
            reasons += rule_failures(inv, self.known_vendors())
            data = inv.model_dump(mode="json")
        reasons += [f"model is unsure about {field}" for field in unsure]
        key = invoice_key(inv) if inv else None

        with self.db() as db:
            db.execute(
                """UPDATE documents SET text_content = %s, extracted = %s, extractor = %s,
                   invoice_key = %s, status = 'extracted' WHERE id = %s""",
                [text, Jsonb(data), self.extractor.name, key, document_id],
            )
            if key and db.execute(
                "SELECT 1 FROM documents WHERE invoice_key = %s AND id <> %s "
                "AND status <> 'rejected'",
                [key, document_id],
            ).fetchone():
                reasons.append("possible duplicate invoice")

        if not reasons:
            try:
                return self._approve(document_id, data, key, auto=True, seconds=None)
            except Conflict:
                reasons = ["possible duplicate invoice"]
        with self.db() as db:
            db.execute(
                "UPDATE documents SET status = 'needs_review', reasons = %s WHERE id = %s",
                [Jsonb(reasons), document_id],
            )
        return self.get(document_id)

    def approve(self, document_id: str, data: dict, seconds: int | None) -> dict:
        """A human approves. Totals or vendor may still 'fail': the human decides."""
        inv, problems = parse(data)
        if not inv:
            raise ValueError("; ".join(problems))
        return self._approve(
            document_id, inv.model_dump(mode="json"), invoice_key(inv), False, seconds
        )

    def _approve(self, document_id, data, key, auto, seconds) -> dict:
        from_status = "extracted" if auto else "needs_review"
        try:
            with self.db() as db, db.transaction():
                row = db.execute(
                    """UPDATE documents SET status = 'approved', final = %s, invoice_key = %s,
                       auto_approved = %s, review_seconds = %s
                       WHERE id = %s AND status = %s RETURNING extracted""",
                    [Jsonb(data), key, auto, seconds, document_id, from_status],
                ).fetchone()
                if not row:
                    raise Conflict("document is not waiting for approval")
                before = row["extracted"] or {}
                for field, value in data.items():
                    if not auto and before.get(field) != value:
                        db.execute(
                            """INSERT INTO edits (document_id, field, old_value, new_value)
                               VALUES (%s, %s, %s, %s)""",
                            [document_id, field, Jsonb(before.get(field)), Jsonb(value)],
                        )
        except psycopg.errors.UniqueViolation as error:
            raise Conflict("this vendor and invoice number is already approved") from error
        return self.write(document_id)

    def reject(self, document_id: str) -> dict:
        with self.db() as db:
            row = db.execute(
                "UPDATE documents SET status = 'rejected' "
                "WHERE id = %s AND status = 'needs_review' RETURNING id",
                [document_id],
            ).fetchone()
        if not row:
            raise Conflict("document is not waiting for review")
        return self.get(document_id)

    def write(self, document_id: str) -> dict:
        """Safe to repeat. If the sheet is down the document stays 'approved'."""
        doc = self.get(document_id)
        if doc["status"] == "approved":
            try:
                self.sink.write(document_id, doc["final"])
            except Exception:
                log.exception("write failed for %s; retry later", document_id)
                return doc
            with self.db() as db:
                db.execute("UPDATE documents SET status = 'written' WHERE id = %s", [document_id])
        return self.get(document_id)

    def report(self) -> dict:
        """Numbers for the before/after write-up, from logged data only."""
        with self.db() as db:
            return db.execute(
                """SELECT
                     count(*)::int AS documents,
                     count(*) FILTER (WHERE auto_approved)::int AS straight_through,
                     count(*) FILTER (WHERE status = 'needs_review')::int AS waiting_for_review,
                     count(*) FILTER (WHERE final IS NOT NULL AND NOT auto_approved)::int
                       AS human_approved,
                     (SELECT count(*)::int FROM edits) AS fields_corrected,
                     percentile_cont(0.5) WITHIN GROUP (ORDER BY review_seconds)
                       AS median_review_seconds
                   FROM documents"""
            ).fetchone()
