import json
import os
from typing import List
import fitz
import pdfplumber
from dotenv import load_dotenv
from google import genai
from google.genai import types
from app.schemas import ExtractedInvoice

load_dotenv()

EXTRACTION_PROMPT = """
You are an accounts payable document parser for a city council.
Extract structured invoice fields accurately from the provided invoice text or scanned image.
Rules:
- Do not guess missing values; use null if a field is not present.
- Normalize dates to YYYY-MM-DD when clear.
- For line_items, extract description, quantity, unit_price, and line_total as numbers.
- Add field names (such as "invoice_number", "total", "vendor", "invoice_date") to low_confidence_fields
  if the scan is blurry, tilted, speckled, or has ambiguous characters (like 0 vs O or 1 vs I).
"""


def extract_text_with_pdfplumber(pdf_path: str) -> str:
    pages_text: List[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for idx, page in enumerate(pdf.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages_text.append(f"--- Page {idx} ---\n{text}")
    return "\n\n".join(pages_text).strip()


def render_pdf_pages_to_png_bytes(pdf_path: str, dpi: int = 180) -> List[bytes]:
    images: List[bytes] = []
    doc = fitz.open(pdf_path)
    try:
        for page in doc:
            pix = page.get_pixmap(dpi=dpi)
            images.append(pix.tobytes("png"))
    finally:
        doc.close()
    return images


def _normalize_extracted(data: dict, method_label: str) -> ExtractedInvoice:
    raw_items = data.get("line_items") or []
    clean_items = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        clean_items.append(
            {
                "description": item.get("description") or "",
                "quantity": float(item["quantity"]) if item.get("quantity") is not None else 0.0,
                "unit_price": float(item["unit_price"]) if item.get("unit_price") is not None else 0.0,
                "line_total": float(item["line_total"]) if item.get("line_total") is not None else 0.0,
            }
        )

    data["currency"] = data.get("currency") or "GBP"
    data["line_items"] = clean_items
    data["low_confidence_fields"] = list(data.get("low_confidence_fields") or [])
    data["extraction_method"] = method_label
    return ExtractedInvoice.model_validate(data)


def extract_with_gemini(text_content: str, image_bytes_list: List[bytes], method_label: str) -> ExtractedInvoice:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "paste_your_gemini_api_key_here":
        return _normalize_extracted(
            {
                "low_confidence_fields": ["vendor", "invoice_number", "total"],
                "raw_notes": "Set GEMINI_API_KEY in .env to enable Gemini extraction.",
            },
            method_label=f"{method_label} (no GEMINI_API_KEY set)",
        )

    client = genai.Client(api_key=api_key)
    contents: List[object] = [EXTRACTION_PROMPT]

    if text_content:
        contents.append(f"Extracted PDF Text:\n{text_content}")

    for img_bytes in image_bytes_list:
        contents.append(types.Part.from_bytes(data=img_bytes, mime_type="image/png"))

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExtractedInvoice,
            temperature=0.0,
        ),
    )

    data = json.loads(response.text)
    return _normalize_extracted(data, method_label=method_label)


def extract_invoice(pdf_path: str) -> ExtractedInvoice:
    digital_text = extract_text_with_pdfplumber(pdf_path)

    if len(digital_text) >= 40:
        return extract_with_gemini(
            text_content=digital_text,
            image_bytes_list=[],
            method_label="pdfplumber + gemini-3.5-flash-lite",
        )

    page_images = render_pdf_pages_to_png_bytes(pdf_path)
    return extract_with_gemini(
        text_content=digital_text,
        image_bytes_list=page_images,
        method_label="pymupdf-vision + gemini-3.5-flash-lite",
    )

