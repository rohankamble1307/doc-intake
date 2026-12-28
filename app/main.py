import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from .extract import make_extractor
from .pipeline import Conflict, Pipeline
from .sinks import make_sink

MAX_BYTES = 10 * 1024 * 1024
STATIC = Path(__file__).parent.parent / "static"


class Approval(BaseModel):
    data: dict
    seconds: int | None = None


def public(doc: dict) -> dict:
    hidden = {"content", "text_content", "sha256"}
    return {k: v for k, v in doc.items() if k not in hidden}


def create_app(pipeline: Pipeline) -> FastAPI:
    app = FastAPI(title="Document intake")

    def find(document_id: str) -> dict:
        doc = pipeline.get(document_id)
        if not doc:
            raise HTTPException(404, "document not found")
        return doc

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(STATIC / "index.html")

    @app.post("/documents")
    def upload(file: UploadFile):
        name = Path(file.filename or "").name
        if not name.lower().endswith((".pdf", ".txt")):
            raise HTTPException(415, "only .pdf and .txt files")
        content = file.file.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            raise HTTPException(413, "file is larger than 10 MB")
        return public(pipeline.ingest(name, content))

    @app.get("/documents")
    def documents():
        with pipeline.db() as db:
            return db.execute(
                "SELECT id, filename, status, reasons, auto_approved FROM documents "
                "ORDER BY created_at DESC LIMIT 200"
            ).fetchall()

    @app.get("/documents/{document_id}")
    def document(document_id: str):
        return public(find(document_id))

    @app.get("/documents/{document_id}/file")
    def original(document_id: str):
        doc = find(document_id)
        is_pdf = doc["filename"].lower().endswith(".pdf")
        kind = "application/pdf" if is_pdf else "text/plain; charset=utf-8"
        return Response(
            bytes(doc["content"]), media_type=kind, headers={"X-Content-Type-Options": "nosniff"}
        )

    @app.post("/documents/{document_id}/approve")
    def approve(document_id: str, body: Approval):
        find(document_id)
        try:
            return public(pipeline.approve(document_id, body.data, body.seconds))
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        except Conflict as error:
            raise HTTPException(409, str(error)) from error

    @app.post("/documents/{document_id}/reject")
    def reject(document_id: str):
        find(document_id)
        try:
            return public(pipeline.reject(document_id))
        except Conflict as error:
            raise HTTPException(409, str(error)) from error

    @app.post("/documents/{document_id}/retry-write")
    def retry(document_id: str):
        find(document_id)
        return public(pipeline.write(document_id))

    @app.get("/report")
    def report():
        return pipeline.report() | {"extractor": pipeline.extractor.name}

    return app


def app_factory() -> FastAPI:
    return create_app(
        Pipeline(
            os.getenv("DATABASE_URL", "postgresql://app:app@localhost:5432/intake"),
            make_extractor(),
            make_sink(),
            os.getenv("VENDORS_FILE", "vendors.txt"),
        )
    )
