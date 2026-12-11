# Questions & Assumptions — Invoice Guard

## Key Assumptions
1. **Approval & Threshold Rules:** Invoices above GBP 5,000.00 require human review (`HIGH_VALUE_INVOICE`), and missing/empty PO references are flagged (`MISSING_PO`) rather than auto-approved.
2. **Duplicate Detection Scope:** Exact duplicates match normalized vendor name and normalized invoice number; near-duplicates flag same vendor and matching total amount across different invoice numbers to catch scan/OCR lookalikes (such as `1` vs `I`).
3. **Math Tolerance:** A `0.02` currency tolerance is used when comparing line-item sums, subtotals, and tax + total calculations to allow for minor rounding differences.
4. **Human Accountability:** AI extraction assists clerks by structuring fields, while deterministic rules and explicit clerk decisions (`APPROVED`, `NEEDS_REVIEW`, `REJECTED`) govern final sign-off.

## Open Questions for Council / Stakeholders
1. Should invoices with `MISSING_PO` or `FUTURE_INVOICE_DATE` be hard-blocked from payment or routed to a specific manager queue?
2. What is the authoritative Purchase Order (PO) and vendor master source (e.g., ERP export or CSV) for validating PO numbers and line items against approved budgets?
3. How long should audit records and uploaded invoice PDFs be retained in storage for council compliance?
