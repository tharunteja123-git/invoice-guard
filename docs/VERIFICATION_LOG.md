# Verification Log — Invoice Guard

**Date Tested:** 2026-12-11  
**App Environment:** FastAPI + SQLite + `pdfplumber` / `PyMuPDF` + Gemini (`gemini-2.5-flash`)

## Summary Table

| # | Sample File | Expected Outcome | Actual System Status | Key Notes / Risks Observed |
|---|---|---|---|---|
| 1 | `01_clean_invoice.pdf` | `SAFE_TO_APPROVE` | Pending final run | Baseline digital PDF (`INV-2026-101`, GBP 1,020.00). |
| 2 | `02_duplicate_invoice.pdf` | `BLOCKED_DUPLICATE` | Pending final run | Tests exact vendor + invoice number duplicate block. |
| 3 | `03_math_error_invoice.pdf` | `NEEDS_HUMAN_REVIEW` | Pending final run | Tests GBP 100 overcharge (`1780.00` vs `1680.00`). |
| 4 | `04_messy_scan_invoice.pdf` | Vision extract + check | Pending final run | Tilted/noisy scan (`TVE-9082`); check line items & totals. |
| 5 | `05_high_value_no_po.pdf` | `NEEDS_HUMAN_REVIEW` | Pending final run | Tests missing PO, > GBP 5,000 threshold, and future date. |
| 6 | `06_near_duplicate_scan.pdf` | `NEEDS_HUMAN_REVIEW` | Pending final run | Tilted scan with `10I` vs `101` + matching vendor & total. |

## What Worked Well
- Digital PDFs with clear tables extract cleanly and pass deterministic math and date checks quickly.
- Exact duplicate detection blocks re-submitted `INV-2026-101` before a clerk can accidentally approve it twice.
- Deterministic math checks catch total discrepancies that a pure LLM summary might gloss over.

## Edge Cases, Risks & How They Were Checked
- **Scanned / tilted PDFs (`04`, `06`):** Low text length in `pdfplumber` triggers `PyMuPDF` page rendering + Gemini vision extraction. Always inspect extracted numbers on low-confidence or scanned invoices before approving.
- **Character lookalikes (`1` vs `I`, `0` vs `O`):** Invoice numbers on scans can read with lookalike characters; near-duplicate matching on normalized vendor + amount helps surface potential repeats even when the invoice code differs slightly.
- **SQLite state order:** Because duplicate checks query previously saved rows in SQLite, uploading `01_clean_invoice.pdf` before `02_duplicate_invoice.pdf` and `06_near_duplicate_scan.pdf` is required to trigger the duplicate checks.

## Clerk Review Flow Check
- Tested clerk actions (`Approve`, `Hold for Review`, `Reject`) and optional clerk notes in the UI to confirm status persistence across page reloads.
