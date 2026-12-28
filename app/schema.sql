CREATE TABLE IF NOT EXISTS documents (
  id             TEXT PRIMARY KEY,
  filename       TEXT NOT NULL,
  sha256         TEXT NOT NULL UNIQUE,   -- same file uploaded twice = same document
  content        BYTEA NOT NULL,
  text_content   TEXT NOT NULL DEFAULT '',
  status         TEXT NOT NULL CHECK (status IN
                 ('received', 'extracted', 'needs_review', 'approved', 'written', 'rejected')),
  extracted      JSONB,                  -- what the model said (never changed)
  final          JSONB,                  -- what was approved
  reasons        JSONB NOT NULL DEFAULT '[]',
  extractor      TEXT,
  auto_approved  BOOLEAN NOT NULL DEFAULT false,
  review_seconds INTEGER,
  invoice_key    TEXT,                   -- vendor|number, to catch the same invoice twice
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- Two different files of one invoice can never both be approved.
CREATE UNIQUE INDEX IF NOT EXISTS one_approval_per_invoice
  ON documents (invoice_key) WHERE status IN ('approved', 'written');

CREATE TABLE IF NOT EXISTS edits (
  id          BIGSERIAL PRIMARY KEY,
  document_id TEXT NOT NULL REFERENCES documents(id),
  field       TEXT NOT NULL,
  old_value   JSONB,
  new_value   JSONB,
  edited_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
