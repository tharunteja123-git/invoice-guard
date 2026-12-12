->Invoice Guard — Council Accounts Payable Triage

An accounts payable clerk triage tool built with FastAPI, Pydantic, SQLite, `pdfplumber`, `PyMuPDF`, and Gemini (`gemini-2.5-flash`) to extract invoice fields and apply deterministic verification checks before approval.

-> Features
- **Hybrid PDF Extraction:** Uses `pdfplumber` for digital PDFs and falls back to `PyMuPDF` (`fitz`) page rendering + Gemini vision/structured output for scanned or tilted PDFs.
- **Deterministic Guardrails:** Checks exact duplicates, near-duplicates (same vendor + total), line-item/subtotal/total math, missing PO references, high-value thresholds, future/invalid dates, and low-confidence extracted fields.
- **Clerk Review UI & SQLite Audit Trail:** Lets clerks inspect flags, record `APPROVED`, `NEEDS_REVIEW`, or `REJECTED` decisions with notes, and persist history in SQLite.

-> Setup & Run Locally
1. Create and activate a virtual environment, then install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Create a `.env` file (see `.env.example`) and set `GEMINI_API_KEY`.
3. Generate the 6 sample invoices:
   ```bash
   python generate_samples.py
   ```
4. Start the web app:
   ```bash
   uvicorn app.main:app --reload
   ```
   Open `http://127.0.0.1:8000`.

->Notes on AI Tool Usage
- Used AI assistance during scaffolding, schema/rule drafting, UI template setup, debugging template response arguments, and generating the 6 sample invoice PDFs, while keeping all financial math, duplicate checks, and clerk decision states deterministic in Python and SQLite.
