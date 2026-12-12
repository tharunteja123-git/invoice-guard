Invoice That Almost Got Paid: Tarun
->The problem, in my words
Accounts payable clerks at a local council receive incoming invoices as PDFs—some are clean digital PDFs and others are noisy, tilted, or low-resolution scans. Clerks need a clear triage workspace that extracts the key invoice details (vendor, invoice number, dates, line items, and totals), flags risks such as math errors, missing purchase orders, future invoice dates, high-value amounts, or duplicate/near-duplicate submissions, and lets a clerk record an explicit review decision (APPROVED, NEEDS_REVIEW, or REJECTED) with a note before payment goes out.

->Questions I asked (and the answers), and questions I'd still ask
Because this was built against a take-home specification rather than a live council stakeholder session, no council answers were provided upfront, so I defined the council questions I would ask and documented working assumptions instead.

->Questions I would ask the council:

Escalation & blocking policy: When an invoice has MISSING_PO, a future invoice date, or a high total, should it route to human review (NEEDS_HUMAN_REVIEW) or hard-block payment until a specific approver signs off?

Authoritative business data: What system or export holds the council's approved purchase orders, active vendor master records, and agreed tax/rate rules for cross-checking against extracted invoice fields?

Audit & retention rules: How long must uploaded PDFs, extracted payloads, verification flags, and clerk decisions be retained, and what role/audit trail is required for council compliance?

->Assumptions I made
High-value & PO rules: Invoices with a total greater than 5000.0 are flagged as HIGH_VALUE_INVOICE, and missing, blank, or placeholder PO values (N/A, NONE, -) are flagged as MISSING_PO for human review.

Duplicate & near-duplicate detection: Exact duplicate detection checks normalized vendor name and normalized invoice number against prior stored records (BLOCKED_DUPLICATE). Near-duplicate detection checks normalized vendor name and invoice total (within a 0.02 difference) when the invoice number differs, helping catch OCR lookalike characters (such as 1 vs. I or 0 vs. O).

Financial math & currency defaults: Line totals, subtotals, tax, and invoice totals are checked deterministically in Python with a 0.02 rounding tolerance, defaulting currency to GBP when not explicitly stated on the invoice.

Persistence & clerk control: Local SQLite (invoice_guard.db) and local uploads/ storage are used for simplicity, and automated checks recommend or block rather than auto-approving payment without a clerk's explicit action.

->What I built and how to run it
I built Invoice Guard, a FastAPI web application with a Jinja2 clerk review UI and SQLite persistence:

Hybrid extraction (app/extractor.py): Extracts text via pdfplumber for digital PDFs with sufficient text, and falls back to rendering pages with PyMuPDF (fitz) and multimodal vision extraction via google-genai (gemini-3.5-flash-lite) with structured Pydantic output.

Deterministic verification (app/verifier.py, app/db.py): Computes line/subtotal/tax/total math checks, date and PO checks, high-value checks, and exact/near-duplicate lookups against SQLite, then records clerk decisions (APPROVED, NEEDS_REVIEW, REJECTED) and optional notes.

Clerk UI (app/main.py, app/templates/index.html): Lets clerks upload PDFs, browse processed invoices, inspect verification flags and extracted line items with a clean source label (Digital PDF vs. Scanned PDF (Vision)), and save review decisions.

->How to run it locally
PowerShell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
Add your GEMINI_API_KEY to .env, then start the app:

PowerShell
uvicorn app.main:app --reload
Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. 

Free hosting note
Deployed as a Render Web Service (Free tier) using pip install -r requirements.txt as the build command and uvicorn app.main:app --host 0.0.0.0 --port $PORT as the start command with GEMINI_API_KEY configured in Render environment variables. Note that free-tier instances sleep after inactivity and use ephemeral local storage, so local SQLite rows and uploaded files can reset across restarts or redeploys.

->How I checked it works
I tested all six generated sample PDFs through the web UI and verified both extraction and rule behavior (full details in docs/VERIFICATION_LOG.md):

01_clean_invoice.pdf: Verified clean digital extraction and passed math, PO, and date checks (SAFE_TO_APPROVE).

02_duplicate_invoice.pdf: Verified exact duplicate detection against record #1 (BLOCKED_DUPLICATE).

03_math_error_invoice.pdf: Verified total mismatch detection where stated total (1780.0) differed from calculated total (1680.0) (NEEDS_HUMAN_REVIEW).

04_messy_scan_invoice.pdf: Verified vision fallback extraction on a noisy/tilted scan (TVE-9082, 1200.0).

05_high_value_no_po.pdf: Verified multi-flag human review handling for missing PO, high value, and future invoice date (NEEDS_HUMAN_REVIEW).

06_near_duplicate_scan.pdf: Tested a tilted scan generated with lookalike INV-2026-10I (1020.0). Vision extraction resolved the final character to 1 (INV-2026-101), triggering [EXACT_DUPLICATE] (BLOCKED_DUPLICATE) against record #3 and showing that vision disambiguation and near-duplicate fallback rules work together.

Also verified clerk decision buttons (Approve, Hold for Review, Reject) and clerk notes persist across page reloads.

->How I used AI tools
Used AI assistance during project scaffolding, Pydantic schema and verification rule drafting, Jinja2 UI template setup, debugging template/model issues (removing Pydantic schema defaults unsupported by the Gemini response schema and updating the model to gemini-3.5-flash-lite), and generating the 6 sample invoice PDFs.

Kept financial calculations, duplicate/near-duplicate lookups, threshold rules, and clerk decision state transitions deterministic in Python and SQLite rather than relying on the model to decide approval status.

->What I'd do next with more time
Connect to external or mock council purchase-order and vendor-master datasets so PO numbers, approved vendors, and contracted prices are validated against authoritative records.                                                                

Move persistence from local SQLite + ephemeral disk uploads to managed PostgreSQL and durable object storage (such as AWS S3 or Cloudflare R2) for multi-restart reliability.

Add user authentication, clerk role permissions, and an immutable audit log of every upload, extraction, and decision change.

Add automated unit and integration tests (pytest) for math tolerances, duplicate/near-duplicate edge cases, and upload/decision routes.

->Demo video: [https://www.loom.com/share/b842ffc2fd5a44b2b960a08d8927587f]
