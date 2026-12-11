import os
import random
from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFilter

os.makedirs("sample_invoices", exist_ok=True)


def make_pdf(filename,vendor,invoice_number,invoice_date,due_date,po_no,items,stated_subtotal, stated_tax, stated_total, notes=""):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, vendor, ln=True)

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, "Supplier to: Oakridge City Council - Accounts Payable", ln=True)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(95, 7, f"Invoice Number: {invoice_number}")
    pdf.cell(95, 7, f"Invoice Date: {invoice_date}", ln=True)
    pdf.cell(95, 7, f"PO Reference: {po_no if po_no else 'N/A'}")
    pdf.cell(95, 7, f"Due Date: {due_date}", ln=True)
    pdf.ln(6)

    pdf.set_fill_color(230, 230, 230)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(95, 8, "Description", border=1, fill=True)
    pdf.cell(25, 8, "Qty", border=1, align="R", fill=True)
    pdf.cell(35, 8, "Unit Price", border=1, align="R", fill=True)
    pdf.cell(35, 8, "Line Total", border=1, align="R", fill=True, ln=True)

    pdf.set_font("Helvetica", "", 10)
    for desc, qty, price, line_total in items:
        pdf.cell(95, 8, desc, border=1)
        pdf.cell(25, 8, str(qty), border=1, align="R")
        pdf.cell(35, 8, f"GBP {price:,.2f}", border=1, align="R")
        pdf.cell(35, 8, f"GBP {line_total:,.2f}", border=1, align="R", ln=True)

    pdf.ln(4)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(155, 7, "Subtotal:", align="R")
    pdf.cell(35, 7, f"GBP {stated_subtotal:,.2f}", align="R", ln=True)
    pdf.cell(155, 7, "VAT (20%):", align="R")
    pdf.cell(35, 7, f"GBP {stated_tax:,.2f}", align="R", ln=True)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(155, 8, "TOTAL DUE:", align="R")
    pdf.cell(35, 8, f"GBP {stated_total:,.2f}", align="R", ln=True)

    if notes:
        pdf.ln(6)
        pdf.set_font("Helvetica", "I", 9)
        pdf.multi_cell(0, 5, f"Notes: {notes}")

    path = os.path.join("sample_invoices", filename)
    pdf.output(path)
    print(f"Created: {path}")


def make_messy_scan_pdf(filename, lines, tilt_angle=2.4):
    width, height = 1240, 1754
    img = Image.new("L", (width, height), color=242)
    draw = ImageDraw.Draw(img)

    y = 110
    for line in lines:
        draw.text((100, y), line, fill=35)
        y += 48

    random.seed(42)
    for _ in range(1800):
        x = random.randint(0, width - 1)
        yy = random.randint(0, height - 1)
        draw.point((x, yy), fill=random.randint(150, 215))

    img = img.rotate(tilt_angle, resample=Image.BICUBIC, expand=False, fillcolor=235)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))

    temp_png = os.path.join("sample_invoices", "_temp_scan.png")
    img.save(temp_png)

    pdf = FPDF()
    pdf.add_page()
    pdf.image(temp_png, x=0, y=0, w=210, h=297)
    path = os.path.join("sample_invoices", filename)
    pdf.output(path)
    os.remove(temp_png)
    print(f"Created messy scan: {path}")


if __name__ == "__main__":
    make_pdf(
        "01_clean_invoice.pdf",
        vendor="Apex Roadworks & Maintenance Ltd",
        invoice_number="INV-2026-101",
        invoice_date="2026-12-01",
        due_date="2026-12-31",
        po_no="PO-8841",
        items=[
            ("Cold-lay asphalt patching (25kg bags)", 20, 25.00, 500.00),
            ("Traffic cone deployment & site safety", 1, 350.00, 350.00),
        ],
        stated_subtotal=850.00,
        stated_tax=170.00,
        stated_total=1020.00,
        notes="Completed High Street pothole repairs."
    )

    make_pdf(
        "02_duplicate_invoice.pdf",
        vendor="Apex Roadworks & Maintenance Ltd",
        invoice_number="INV-2026-101",
        invoice_date="2026-12-01",
        due_date="2026-12-31",
        po_no="PO-8841",
        items=[
            ("Cold-lay asphalt patching (25kg bags)", 20, 25.00, 500.00),
            ("Traffic cone deployment & site safety", 1, 350.00, 350.00),
        ],
        stated_subtotal=850.00,
        stated_tax=170.00,
        stated_total=1020.00,
        notes="Re-submitted copy."
    )

    make_pdf(
        "03_math_error_invoice.pdf",
        vendor="GreenPark Groundskeeping Services",
        invoice_number="GP-2026-449",
        invoice_date="2026-12-04",
        due_date="2027-01-03",
        po_no="PO-8890",
        items=[
            ("Winter tree pruning - Memorial Park", 4, 250.00, 1000.00),
            ("Green waste haulage & disposal", 2, 200.00, 400.00),
        ],
        stated_subtotal=1400.00,
        stated_tax=280.00,
        stated_total=1780.00,
        notes="Please remit within 30 days."
    )

    make_messy_scan_pdf(
        "04_messy_scan_invoice.pdf",
        lines=[
            "THAMES VALLEY ELECTRICAL & LIGHTING",
            "Bill To: Oakridge City Council",
            "Invoice No: TVE-9082   |   Date: 2026-12-05   |   Due: 2027-01-04",
            "PO Number: PO-8912",
            "------------------------------------------------------------------",
            "1. LED Streetlamp Replacement Units    Qty: 6   @ GBP 120.00 = GBP 720.00",
            "2. Cherry Picker Hire (Half Day)       Qty: 1   @ GBP 280.00 = GBP 280.00",
            "------------------------------------------------------------------",
            "Subtotal: GBP 1,000.00",
            "VAT (20%): GBP 200.00",
            "TOTAL PAYABLE: GBP 1,200.00",
        ],
        tilt_angle=2.6
    )

    make_pdf(
        "05_high_value_no_po.pdf",
        vendor="CivicIT Cloud & Network Solutions",
        invoice_number="CIV-2026-771",
        invoice_date="2026-12-20",
        due_date="2027-01-19",
        po_no="",
        items=[
            ("Annual municipal firewall licensing", 1, 4800.00, 4800.00),
            ("On-site rack migration engineering", 2, 700.00, 1400.00),
        ],
        stated_subtotal=6200.00,
        stated_tax=1240.00,
        stated_total=7440.00,
        notes="Urgent payment requested."
    )

    make_messy_scan_pdf(
        "06_near_duplicate_scan.pdf",
        lines=[
            "Apex Roadworks & Maintenance Ltd",
            "Supplier to: Oakridge City Council - Accounts Payable",
            "Invoice Number: INV-2026-10I   |   Invoice Date: 2026-12-02",
            "PO Reference: PO-8841   |   Due Date: 2026-12-31",
            "1. Cold-lay asphalt patching (25kg bags)  Qty: 20  Unit: GBP 25.00  Total: GBP 500.00",
            "2. Traffic cone deployment & site safety  Qty: 1   Unit: GBP 350.00 Total: GBP 350.00",
            "Subtotal: GBP 850.00  |  VAT (20%): GBP 170.00  |  TOTAL DUE: GBP 1,020.00",
        ],
        tilt_angle=-2.1
    )