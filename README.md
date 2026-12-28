# Document intake: invoices in, checked rows out

**Status: a working prototype on made-up invoices. No real business uses it yet.**

## The problem
Small offices re-type vendor, invoice number, dates and amounts from PDFs into a sheet.

## What I built
```mermaid
flowchart TD
  U[upload PDF] --> T[text layer] --> C[Claude: strict tool schema] --> V{rules pass?}
  V -->|yes| W[CSV or Google Sheet]
  V -->|no| R[review page] -->|approve| W
  C -.every step and edit.-> P[(Postgres)]
```
A document goes to a human if: a field is missing, items + tax do not equal the total, the vendor
is not in `vendors.txt`, dates look wrong, the invoice may be a duplicate, the model is unsure,
or extraction fails. Scans without a text layer are sent to Claude as a PDF.

## Run it
```bash
cp .env.example .env && docker compose up --build
```
Open http://localhost:8000 and upload the PDFs in `samples/`.
Without `ANTHROPIC_API_KEY` it runs in **demo mode**, which only reads those samples.

| sample | expected |
|---|---|
| 01_clean | written straight to `output/invoices.csv` |
| 02_wrong_total | review: total does not add up |
| 03_new_vendor | review: unknown vendor |
| 04_duplicate | review: duplicate; approving it is refused |

## Real use
1. Put `ANTHROPIC_API_KEY` in `.env` (API calls cost money).
2. List the client's vendors in `vendors.txt`.
3. For Google Sheets: create a service account, save its key as `output/credentials.json`,
   share the sheet with the account's email, set `GOOGLE_SHEET_ID`.
4. Read [docs/client-kit.md](docs/client-kit.md) before touching real documents.

## Results
Not measured yet. Fill this in with a real client:

| metric | before | after |
|---|---|---|
| minutes per document | | |
| share straight through | n/a | |
| field accuracy | | |

`GET /report` gives counts, corrections and median review time from logged data.

## Decisions and tradeoffs
- Own review page instead of Retool: no account needed, but I maintain it.
- Rules decide what is safe, not only model confidence.
- `tool_choice: auto` with a strict schema, because newer models reject a forced tool.
- A human can approve totals that fail a rule; duplicates cannot be approved.
- Files are stored in Postgres: one thing to back up, not suited to large volumes.
- CSV/Sheets writes are safe to retry for one running app, not several copies.

## Limits
No login (localhost only), no email inbox, not tested yet against the real Claude API or a real
Google Sheet.

## Test it
```bash
pip install -r requirements-dev.txt && ruff check . && pytest -q   # wipes the intake_test database
```
