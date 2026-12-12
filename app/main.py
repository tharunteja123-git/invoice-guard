import json
import shutil
from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.db import get_connection, init_db, list_invoices, save_invoice_record, update_clerk_decision
from app.extractor import extract_invoice
from app.verifier import verify_invoice
from typing import Any, Dict, Optional

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Invoice Guard — Council AP Triage")
templates = Jinja2Templates(directory="app/templates")

def format_extraction_label(raw_method: Optional[str]) -> str:
    method = (raw_method or "").lower()
    if "pymupdf-vision" in method or "vision" in method:
        return "Scanned PDF (Vision)"
    if "pdfplumber" in method:
        return "Digital PDF"
    return "Standard Extraction"

def _enrich_invoice_row(row_data: Dict[str, Any]) -> Dict[str, Any]:
    item = dict(row_data)
    extracted = item.get("extracted")
    if isinstance(extracted, str):
        extracted = json.loads(extracted)
    if not isinstance(extracted, dict):
        extracted = {}

    raw_method = extracted.get("extraction_method") or item.get("extraction_method")
    extracted["display_method"] = format_extraction_label(raw_method)
    item["extracted"] = extracted
    item["display_method"] = extracted["display_method"]
    return item
@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/", response_class=HTMLResponse)
def index(request: Request, selected_id: Optional[int] = None):
    records = list_invoices()
    selected = None

    target_id = selected_id or (records[0]["id"] if records else None)
    if target_id is not None:
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM invoices WHERE id = ?", (target_id,)).fetchone()
            if row:
                selected = dict(row)
                selected["extracted"] = json.loads(selected["extracted_json"])
                selected["verification"] = json.loads(selected["verification_json"])

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "invoices": records,
            "selected": selected,
        },
    )


@app.post("/upload", response_class=HTMLResponse)
async def upload_invoice(request: Request, file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF invoice.")

    safe_name = Path(file.filename).name
    dest_path = UPLOAD_DIR / safe_name
    with dest_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    extracted = extract_invoice(str(dest_path))
    verification = verify_invoice(extracted)

    new_id = save_invoice_record(
        filename=safe_name,
        extracted=extracted.model_dump(),
        verification=verification.model_dump(),
    )
    return index(request=request, selected_id=new_id)


@app.post("/invoices/{invoice_id}/decision", response_class=HTMLResponse)
def decide_invoice(
    request: Request,
    invoice_id: int,
    decision: str = Form(...),
    note: str = Form(""),
):
    allowed = {"APPROVED", "NEEDS_REVIEW", "REJECTED"}
    clean_decision = decision.strip().upper()
    if clean_decision not in allowed:
        raise HTTPException(status_code=400, detail="Invalid clerk decision.")

    updated = update_clerk_decision(invoice_id=invoice_id, decision=clean_decision, note=note.strip() or None)
    if not updated:
        raise HTTPException(status_code=404, detail="Invoice not found.")

    return index(request=request, selected_id=invoice_id)
