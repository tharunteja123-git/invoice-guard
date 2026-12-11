import json
import os
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

DB_PATH = os.getenv("INVOICE_GUARD_DB", "invoice_guard.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                vendor TEXT,
                normalized_vendor TEXT,
                invoice_number TEXT,
                normalized_invoice_number TEXT,
                invoice_date TEXT,
                due_date TEXT,
                po_number TEXT,
                currency TEXT DEFAULT 'GBP',
                subtotal REAL,
                tax REAL,
                total REAL,
                status TEXT NOT NULL,
                clerk_decision TEXT DEFAULT 'PENDING',
                clerk_note TEXT,
                extracted_json TEXT NOT NULL,
                verification_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def normalize_text(value: Optional[str]) -> str:
    if not value:
        return ""
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in value)
    return " ".join(cleaned.split())


def find_exact_duplicate(vendor: Optional[str], invoice_number: Optional[str]) -> Optional[Dict[str, Any]]:
    norm_vendor = normalize_text(vendor)
    norm_inv = normalize_text(invoice_number).replace(" ", "")
    if not norm_vendor or not norm_inv:
        return None

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, filename, vendor, invoice_number, total, created_at
            FROM invoices
            WHERE normalized_vendor = ? AND REPLACE(normalized_invoice_number, ' ', '') = ?
            ORDER BY id DESC LIMIT 1
            """,
            (norm_vendor, norm_inv),
        ).fetchone()
        return dict(row) if row else None


def find_near_duplicates(vendor: Optional[str], total: Optional[float], invoice_number: Optional[str]) -> List[Dict[str, Any]]:
    norm_vendor = normalize_text(vendor)
    norm_inv = normalize_text(invoice_number).replace(" ", "")
    if not norm_vendor or total is None:
        return []

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, filename, vendor, invoice_number, invoice_date, total, created_at
            FROM invoices
            WHERE normalized_vendor = ? AND ABS(COALESCE(total, 0) - ?) <= 0.02
            ORDER BY id DESC
            """,
            (norm_vendor, total),
        ).fetchall()

    matches = []
    for r in rows:
        existing_inv = normalize_text(r["invoice_number"]).replace(" ", "")
        if existing_inv != norm_inv:
            matches.append(dict(r))
    return matches


def save_invoice_record(
    filename: str,
    extracted: Dict[str, Any],
    verification: Dict[str, Any],
) -> int:
    now_iso = datetime.now(timezone.utc).isoformat()
    vendor = extracted.get("vendor")
    inv_no = extracted.get("invoice_number")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO invoices (
                filename, vendor, normalized_vendor, invoice_number, normalized_invoice_number,
                invoice_date, due_date, po_number, currency, subtotal, tax, total,
                status, extracted_json, verification_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                filename,
                vendor,
                normalize_text(vendor),
                inv_no,
                normalize_text(inv_no),
                extracted.get("invoice_date"),
                extracted.get("due_date"),
                extracted.get("po_number"),
                extracted.get("currency", "GBP"),
                extracted.get("subtotal"),
                extracted.get("tax"),
                extracted.get("total"),
                verification["status"],
                json.dumps(extracted),
                json.dumps(verification),
                now_iso,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_invoices() -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, filename, vendor, invoice_number, invoice_date, total, currency,
                   status, clerk_decision, clerk_note, created_at
            FROM invoices
            ORDER BY id DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


def update_clerk_decision(invoice_id: int, decision: str, note: Optional[str] = None) -> bool:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE invoices
            SET clerk_decision = ?, clerk_note = ?
            WHERE id = ?
            """,
            (decision, note, invoice_id),
        )
        conn.commit()
        return cursor.rowcount > 0
