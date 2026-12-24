"""Receipt OCR endpoints — parse a grocery receipt image with vision AI and
batch-add the confirmed line items to stock.

Flow:
  1. Client POSTs base64-encoded image to ``/api/receipts/parse``.
  2. Server returns parsed lines with product suggestions and confidences.
  3. Client shows confirmation sheet; user edits and confirms.
  4. Client POSTs the confirmed lines to ``/api/receipts/commit``.
  5. Server creates stock entries via the same path ``/stock/add`` uses.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from ai_client import AiSetupError
from models import (
    ReceiptCommitRequest,
    ReceiptCommitResponse,
    ReceiptParseRequest,
    ReceiptParseResponse,
)
from database import fallback_location_id
from facts import Catalog
from list_clearing import apply_purchase
from receipt_parser import match_lines_to_products, parse_receipt
from routers.history import log_event
from routers.shopping import sync_auto_shopping

router = APIRouter(tags=["receipts"])
log = logging.getLogger(__name__)


def _get_db():
    from main import get_connection
    return get_connection()


@router.post("/receipts/parse", response_model=ReceiptParseResponse)
def parse_receipt_endpoint(body: ReceiptParseRequest):
    """Send the image to vision AI and return parsed+matched lines.

    Returns 503 when AI is not set up for receipts (provider not claude, no
    claude_api_key, or the key refused), 400 on bad input, 502 when the vision
    call fails otherwise.
    """
    if not body.image_b64:
        raise HTTPException(400, "image_b64 is required")
    if not body.mime_type.startswith("image/"):
        raise HTTPException(400, f"mime_type must be image/*, got {body.mime_type!r}")

    conn = _get_db()
    try:
        parsed = parse_receipt(body.image_b64, body.mime_type, conn)
    except AiSetupError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(502, str(exc)) from exc

    enriched = match_lines_to_products(parsed.get("lines", []), conn)
    return {
        "store": parsed.get("store", "unknown"),
        "date": parsed.get("date"),
        "lines": enriched,
    }


@router.post("/receipts/commit", response_model=ReceiptCommitResponse)
def commit_receipt_endpoint(body: ReceiptCommitRequest):
    """Batch-add confirmed receipt lines to stock.

    Each line creates a new stock row (no auto-FIFO merging — matches the
    existing /stock/add semantics). Continues past per-line failures so a
    single bad product_id doesn't kill the whole receipt; errors are
    aggregated in the response.
    """
    conn = _get_db()
    added = 0
    errors: list[str] = []
    purchases: list[tuple[int, float, int, int]] = []
    for idx, line in enumerate(body.lines):
        try:
            if line.amount <= 0:
                errors.append(f"Line {idx}: amount must be more than 0")
                continue
            product = conn.execute(
                "SELECT id, unit_id, location_id, default_best_before_days, unit_price "
                "FROM products WHERE id = ?",
                (line.product_id,),
            ).fetchone()
            if not product:
                errors.append(f"Line {idx}: product {line.product_id} not found")
                continue

            location_id = line.location_id or product["location_id"]
            if location_id is None:
                location_id = fallback_location_id(conn)
                if location_id is None:
                    errors.append(f"Line {idx}: no locations defined")
                    continue

            unit_id = line.unit_id or product["unit_id"]
            # Dated like /stock/add without an explicit date: local purchase
            # date plus a best_before_days snapshot, so a later shelf-life
            # change by the AI rebases this lot too.
            purchased_date = conn.execute(
                "SELECT date('now', 'localtime') AS d"
            ).fetchone()["d"]
            bb_days = int(product["default_best_before_days"] or 0)
            best_before = None
            if bb_days > 0:
                row = conn.execute(
                    "SELECT date(?, '+' || ? || ' days') AS d",
                    (purchased_date, bb_days),
                ).fetchone()
                best_before = row["d"]

            # Receipt lines may include a per-line total price. Convert to per-unit
            # for the lot snapshot. Fall back to the product's default unit_price.
            price_paid = None
            if line.price_paid is not None and line.amount > 0:
                price_paid = float(line.price_paid) / float(line.amount)
            if price_paid is None:
                price_paid = product.get("unit_price")

            cur = conn.execute(
                "INSERT INTO stock (product_id, location_id, amount, unit_id, "
                "best_before_date, best_before_days, purchased_date, price_paid) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (line.product_id, location_id, line.amount, unit_id,
                 best_before, bb_days, purchased_date, price_paid),
            )
            log_event(
                conn,
                product_id=line.product_id,
                event_type="purchase",
                amount=line.amount,
                unit_id=unit_id,
                location_id=location_id,
                stock_id=cur.lastrowid,
                note=line.note or "receipt",
                unit_price=price_paid,
            )
            added += 1
            purchases.append((line.product_id, line.amount, unit_id, cur.lastrowid))
        except Exception as exc:
            errors.append(f"Line {idx}: {exc}")

    conn.commit()
    log.info("Receipt commit: added=%d, failed=%d", added, len(errors))

    # A receipt is a purchase like /stock/add: clear the shopping rows it
    # covers and bring minimum-stock rows up to date. Never fails the receipt.
    cleared: list[dict] = []
    if purchases:
        try:
            cat = Catalog(conn)
            for product_id, amount, unit_id, stock_id in purchases:
                cleared.extend(apply_purchase(conn, cat, product_id, amount, unit_id, stock_id))
            conn.commit()
        except Exception as exc:  # noqa: BLE001
            conn.rollback()
            log.warning("Receipt commit: shopping list update failed: %s", exc)
            cleared = []
        try:
            sync_auto_shopping(conn)
        except Exception as exc:  # noqa: BLE001
            conn.rollback()
            log.warning("Receipt commit: minimum-stock sync failed: %s", exc)

    # Best-effort, same trigger /stock/add uses.
    import enrich
    enrich.requeue_loose(conn, [line.product_id for line in body.lines if line.product_id])

    return {"added": added, "failed": len(errors), "errors": errors, "cleared_rows": cleared}
