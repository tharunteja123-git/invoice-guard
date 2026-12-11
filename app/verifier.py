from datetime import date, datetime
from typing import Optional
from app.db import find_exact_duplicate, find_near_duplicates
from app.schemas import ExtractedInvoice, VerificationIssue, VerificationResult

HIGH_VALUE_THRESHOLD = 5000.0
MATH_TOLERANCE = 0.02


def _parse_iso_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def verify_invoice(invoice: ExtractedInvoice) -> VerificationResult:
    issues = []

    # 1. Required fields check
    if not invoice.vendor or not invoice.vendor.strip():
        issues.append(
            VerificationIssue(
                code="MISSING_VENDOR",
                severity="REVIEW",
                message="Vendor name is missing or unclear.",
            )
        )
    if not invoice.invoice_number or not invoice.invoice_number.strip():
        issues.append(
            VerificationIssue(
                code="MISSING_INVOICE_NUMBER",
                severity="REVIEW",
                message="Invoice number is missing or unclear.",
            )
        )
    if invoice.total is None:
        issues.append(
            VerificationIssue(
                code="MISSING_TOTAL",
                severity="REVIEW",
                message="Invoice total amount could not be determined.",
            )
        )

    # 2. Exact & near-duplicate checks against previously processed invoices
    dup = find_exact_duplicate(invoice.vendor, invoice.invoice_number)
    if dup:
        issues.append(
            VerificationIssue(
                code="EXACT_DUPLICATE",
                severity="BLOCK",
                message=(
                    f"Exact duplicate detected: matches record #{dup['id']} "
                    f"({dup['invoice_number']} from {dup['vendor']} for {dup['total']})."
                ),
            )
        )

    near_dups = find_near_duplicates(invoice.vendor, invoice.total, invoice.invoice_number)
    if near_dups:
        sample = near_dups[0]
        issues.append(
            VerificationIssue(
                code="NEAR_DUPLICATE",
                severity="REVIEW",
                message=(
                    f"Possible near-duplicate: same vendor and amount ({invoice.total}) "
                    f"as invoice '{sample['invoice_number']}' (record #{sample['id']})."
                ),
            )
        )

    # 3. Line-item & tax math check
    calc_subtotal = round(sum(item.line_total for item in invoice.line_items), 2)
    tax_val = round(invoice.tax or 0.0, 2)
    calc_total_with_tax = round(calc_subtotal + tax_val, 2)

    if invoice.line_items and invoice.subtotal is not None:
        if abs(calc_subtotal - round(invoice.subtotal, 2)) > MATH_TOLERANCE:
            issues.append(
                VerificationIssue(
                    code="SUBTOTAL_MISMATCH",
                    severity="REVIEW",
                    message=(
                        f"Line items sum to {calc_subtotal:.2f}, but stated subtotal is "
                        f"{invoice.subtotal:.2f}."
                    ),
                )
            )

    if invoice.total is not None and invoice.line_items:
        base_for_total = round(invoice.subtotal, 2) if invoice.subtotal is not None else calc_subtotal
        expected_total = round(base_for_total + tax_val, 2)
        if abs(expected_total - round(invoice.total, 2)) > MATH_TOLERANCE:
            issues.append(
                VerificationIssue(
                    code="TOTAL_MATH_MISMATCH",
                    severity="REVIEW",
                    message=(
                        f"Expected total {expected_total:.2f} (base {base_for_total:.2f} + "
                        f"tax {tax_val:.2f}), but invoice states {invoice.total:.2f}."
                    ),
                )
            )

    # 4. Policy checks: missing PO & high-value threshold
    if not invoice.po_number or invoice.po_number.strip().upper() in {"N/A", "NONE", "-"}:
        issues.append(
            VerificationIssue(
                code="MISSING_PO",
                severity="REVIEW",
                message="Purchase Order (PO) reference is missing.",
            )
        )

    if invoice.total is not None and invoice.total > HIGH_VALUE_THRESHOLD:
        issues.append(
            VerificationIssue(
                code="HIGH_VALUE_INVOICE",
                severity="REVIEW",
                message=(
                    f"Invoice total ({invoice.total:.2f}) exceeds the {HIGH_VALUE_THRESHOLD:.2f} "
                    "standard approval threshold."
                ),
            )
        )

    # 5. Date sanity checks
    inv_dt = _parse_iso_date(invoice.invoice_date)
    due_dt = _parse_iso_date(invoice.due_date)
    today = date.today()

    if inv_dt and inv_dt > today:
        issues.append(
            VerificationIssue(
                code="FUTURE_INVOICE_DATE",
                severity="REVIEW",
                message=f"Invoice date ({inv_dt.isoformat()}) is in the future relative to {today.isoformat()}.",
            )
        )

    if inv_dt and due_dt and due_dt < inv_dt:
        issues.append(
            VerificationIssue(
                code="DUE_BEFORE_INVOICE_DATE",
                severity="REVIEW",
                message=f"Due date ({due_dt.isoformat()}) is earlier than invoice date ({inv_dt.isoformat()}).",
            )
        )

    # 6. Low-confidence vision/OCR fields
    if invoice.low_confidence_fields:
        fields_str = ", ".join(invoice.low_confidence_fields)
        issues.append(
            VerificationIssue(
                code="LOW_CONFIDENCE_EXTRACTION",
                severity="REVIEW",
                message=f"Low extraction confidence on: {fields_str}. Verify against original scan.",
            )
        )

    # Determine final status
    if any(i.severity == "BLOCK" for i in issues):
        status = "BLOCKED_DUPLICATE"
    elif any(i.severity == "REVIEW" for i in issues):
        status = "NEEDS_HUMAN_REVIEW"
    else:
        status = "SAFE_TO_APPROVE"

    return VerificationResult(
        status=status,
        issues=issues,
        calculated_subtotal=calc_subtotal,
        calculated_total_with_tax=calc_total_with_tax,
    )
