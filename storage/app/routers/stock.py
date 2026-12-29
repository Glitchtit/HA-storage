"""Stock operation endpoints."""

from __future__ import annotations

import json
import logging
import sqlite3
from contextlib import contextmanager

from fastapi import APIRouter, HTTPException

from models import (
    StockAdd,
    StockAddResult,
    StockConsume,
    StockUndoConsume,
    StockUndoAdd,
    StockCorrectPurchase,
    StockEntry,
    StockEntryUpdate,
    StockEntryWithProduct,
    StockOpen,
    StockSpoilLot,
    StockSummary,
    StockTransfer,
)
from availability import EPS
from cook_recipe import opened_after_use
from database import fallback_location_id
from facts import Catalog
from quantity import PACKAGE
from list_clearing import restore_cleared
from routers.history import log_event
from routers.shopping import sync_auto_shopping, consume_shopping_for_purchase

router = APIRouter(tags=["stock"])
log = logging.getLogger(__name__)

# Canonical FIFO order: dated lots before undated, then oldest expiry first,
# then oldest purchase date, then lowest id as final tiebreaker.
_FIFO_ORDER_SQL = (
    " ORDER BY "
    " CASE WHEN best_before_date IS NULL THEN 1 ELSE 0 END, "
    " best_before_date ASC, "
    " purchased_date ASC, "
    " id ASC"
)


def _get_db():
    from main import get_connection
    return get_connection()


@contextmanager
def _write_lock(conn: sqlite3.Connection):
    """Hold the database's write lock from reading the lots to the commit, so
    two requests on the same lots never both start from the same amounts and
    overwrite each other's change. Whatever is not committed when the block
    ends (an error, an early return) is rolled back."""
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    finally:
        if conn.in_transaction:
            conn.rollback()


@router.get("/stock", response_model=list[StockSummary])
def list_stock():
    """Aggregated stock per product."""
    conn = _get_db()
    rows = conn.execute("""
        SELECT p.*, COALESCE(SUM(s.amount), 0) as total_amount,
               COALESCE(SUM(s.amount_opened), 0) as total_opened
        FROM products p
        LEFT JOIN stock s ON s.product_id = p.id
        WHERE p.active = 1
        GROUP BY p.id
        HAVING total_amount > 0
        ORDER BY p.name
    """).fetchall()

    result = []
    for r in rows:
        product = {k: v for k, v in r.items() if k not in ("total_amount", "total_opened")}
        result.append(StockSummary(
            product_id=r["id"],
            product_name=r["name"],
            amount=r["total_amount"],
            amount_opened=r["total_opened"],
            min_stock_amount=r["min_stock_amount"],
            product=product,
        ))
    return result


@router.get("/stock/entries", response_model=list[StockEntryWithProduct])
def list_stock_entries(expiring_within_days: int | None = None, expired: bool | None = None):
    """All stock entries joined with product name. Supports expiry filters.

    - expiring_within_days=N → entries with best_before_date on or before today+N.
      Includes already-expired entries (no lower bound) since they are more urgent
      than soon-to-expire ones.
    - expired=true → entries whose best_before_date is strictly before today.
    """
    conn = _get_db()
    where = ["s.amount > 0"]
    params: list = []
    if expired:
        where.append("s.best_before_date IS NOT NULL AND s.best_before_date < date('now', 'localtime')")
    elif expiring_within_days is not None:
        where.append(
            "s.best_before_date IS NOT NULL "
            "AND s.best_before_date <= date('now', 'localtime', '+' || ? || ' days')"
        )
        params.append(expiring_within_days)
    sql = (
        "SELECT s.*, p.name AS product_name FROM stock s "
        "JOIN products p ON p.id = s.product_id "
        "WHERE " + " AND ".join(where)
        # Mirror of _FIFO_ORDER_SQL with s. prefix for the join.
        + " ORDER BY "
        + " CASE WHEN s.best_before_date IS NULL THEN 1 ELSE 0 END, "
        + " s.best_before_date ASC, "
        + " s.purchased_date ASC, "
        + " s.id ASC"
    )
    return conn.execute(sql, params).fetchall()


@router.get("/stock/product/{product_id}", response_model=list[StockEntry])
def get_product_stock(product_id: int):
    conn = _get_db()
    if not conn.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone():
        raise HTTPException(404, f"Product {product_id} not found")
    return conn.execute(
        "SELECT * FROM stock WHERE product_id = ?" + _FIFO_ORDER_SQL,
        (product_id,),
    ).fetchall()


@router.post("/stock/add", response_model=StockAddResult, status_code=201)
def add_stock(body: StockAdd):
    conn = _get_db()
    product = conn.execute("SELECT * FROM products WHERE id = ?", (body.product_id,)).fetchone()
    if not product:
        raise HTTPException(404, f"Product {body.product_id} not found")

    unit_id = body.unit_id or product["unit_id"]
    location_id = body.location_id or product["location_id"]
    if not location_id:
        location_id = fallback_location_id(conn)
    if not location_id:
        raise HTTPException(400, "No location specified and no default location exists")

    # Anchor date: explicit override, else today.
    purchased_date = body.purchased_date
    if not purchased_date:
        row = conn.execute("SELECT date('now', 'localtime') as d").fetchone()
        purchased_date = row["d"]

    # best_before_days is authoritative. If the user supplied a best_before_date,
    # convert it into a per-lot bb_days value (which may be 0 or negative — those
    # are still valid: "expires today" or "already expired on import") and store
    # the override date as-is. Otherwise snapshot the product's default and derive
    # the date from (purchased_date, bb_days). The displayed expiry always equals
    # purchased_date + best_before_days.
    if body.best_before_date:
        diff = conn.execute(
            "SELECT CAST(julianday(?) - julianday(?) AS INTEGER) AS d",
            (body.best_before_date, purchased_date),
        ).fetchone()
        bb_days = int(diff["d"])
        best_before = body.best_before_date
    else:
        bb_days = int(product["default_best_before_days"] or 0)
        if bb_days > 0:
            row = conn.execute(
                "SELECT date(?, '+' || ? || ' days') as d",
                (purchased_date, bb_days),
            ).fetchone()
            best_before = row["d"]
        else:
            best_before = None

    # Snapshot the paid price onto the lot. Explicit override wins; otherwise
    # fall back to the product's current default. NULL means "price unknown".
    price_paid = body.price_paid
    if price_paid is None:
        price_paid = product.get("unit_price")

    cur = conn.execute(
        """INSERT INTO stock
              (product_id, location_id, amount, unit_id,
               best_before_date, best_before_days, purchased_date, price_paid)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (body.product_id, location_id, body.amount, unit_id,
         best_before, bb_days, purchased_date, price_paid),
    )
    log_event(
        conn,
        product_id=body.product_id,
        event_type="purchase",
        amount=body.amount,
        unit_id=unit_id,
        location_id=location_id,
        stock_id=cur.lastrowid,
        note=body.note,
        unit_price=price_paid,
    )
    conn.commit()
    log.info("Added %.1f to stock for product %d (purchased=%s, bb_days=%d).",
             body.amount, body.product_id, purchased_date, bb_days)
    # Best-effort: a purchase is a fresh signal that a product still loose in
    # the tree wants a place, and anything the AI missed gets another try.
    import enrich
    enrich.requeue_loose(conn, [body.product_id])
    entry = conn.execute("SELECT * FROM stock WHERE id = ?", (cur.lastrowid,)).fetchone()
    try:
        cleared = consume_shopping_for_purchase(conn, body.product_id, body.amount, unit_id, cur.lastrowid)
    except Exception as exc:  # noqa: BLE001 — the purchase is saved; a list side effect never fails it
        conn.rollback()
        log.warning("Clearing the shopping list for product %d failed: %s", body.product_id, exc)
        cleared = []
    try:
        sync_auto_shopping(conn)
    except Exception as exc:  # noqa: BLE001 — same rule for the minimum-stock rows
        conn.rollback()
        log.warning("Minimum-stock sync after buying product %d failed: %s", body.product_id, exc)
    return {**entry, "cleared_rows": cleared}


def _counted_in_packs(cat: Catalog, lot) -> bool:
    """Whether a lot counts retail packs (the test cook_recipe uses)."""
    unit = cat.unit(lot["unit_id"])
    return unit is not None and cat.stock_dim(lot["product_id"], unit) == PACKAGE


@router.post("/stock/consume", status_code=200)
def consume_stock(body: StockConsume):
    """Consume from oldest stock entries (FIFO by best_before_date)."""
    conn = _get_db()
    with _write_lock(conn):
        where, params = "product_id = ? AND amount > 0", [body.product_id]
        if body.location_id is not None:
            where += " AND location_id = ?"
            params.append(body.location_id)
        entries = conn.execute(
            f"SELECT * FROM stock WHERE {where}" + _FIFO_ORDER_SQL, params
        ).fetchall()

        # A pack left partly used counts as opened, as when cooking (WRE-1251).
        # Spoiling keeps the opened share as it was.
        cat = None if body.spoiled else Catalog(conn)
        remaining = body.amount
        consumed = 0.0
        taken = []  # each lot as it was before, so undo_consume can put it back
        for entry in entries:
            if remaining <= EPS:
                break
            take = min(remaining, entry["amount"])
            taken.append({"row": dict(entry), "take": take})
            new_amount = entry["amount"] - take
            if new_amount <= EPS:
                conn.execute("DELETE FROM stock WHERE id = ?", (entry["id"],))
            else:
                # The opened item is the one used first.
                opened = max((entry["amount_opened"] or 0) - take, 0)
                package = cat is not None and _counted_in_packs(cat, entry)
                opened = opened_after_use(opened, new_amount, package=package)
                conn.execute("UPDATE stock SET amount = ?, amount_opened = ? WHERE id = ?",
                             (new_amount, opened, entry["id"]))
            remaining -= take
            consumed += take

        conn.commit()
    if consumed == 0:
        raise HTTPException(400, f"No stock available for product {body.product_id}")

    # Aggregate consume/spoil event (single row per request, matching request intent).
    # For spoil events without a specific lot context, value the waste at the lots' own
    # prices (price_paid, or the product's unit_price when the lot has none) and record
    # the take-weighted average across the taken lots.
    event_price = None
    if body.spoiled:
        prod_row = conn.execute(
            "SELECT unit_price FROM products WHERE id = ?", (body.product_id,)
        ).fetchone()
        prod_price = prod_row.get("unit_price") if prod_row else None
        weighted = 0.0
        total = 0.0
        for lot in taken:
            price = lot["row"].get("price_paid") or prod_price
            if price is None:
                continue
            take = lot["take"]
            weighted += take * price
            total += take
        if total > 0:
            event_price = weighted / total
    # The event's location/unit is only meaningful when every taken lot agrees on it;
    # a consume that spans lots from several places is recorded as "no location".
    event_location_id = taken[0]["row"].get("location_id")
    if any(lot["row"].get("location_id") != event_location_id for lot in taken):
        event_location_id = None
    event_unit_id = taken[0]["row"].get("unit_id")
    if any(lot["row"].get("unit_id") != event_unit_id for lot in taken):
        event_unit_id = None
    log_event(
        conn,
        product_id=body.product_id,
        event_type="spoil" if body.spoiled else "consume",
        amount=consumed,
        note=body.note,
        unit_id=event_unit_id,
        location_id=event_location_id,
        unit_price=event_price,
        undo=json.dumps(taken),
    )
    conn.commit()

    log.info("Consumed %.1f from product %d (%.1f remaining to consume).",
             consumed, body.product_id, remaining)
    try:
        sync_auto_shopping(conn)
    except Exception as exc:  # noqa: BLE001 — the consume is saved; a list side effect never fails it
        conn.rollback()
        log.warning("Minimum-stock sync after consuming product %d failed: %s", body.product_id, exc)
    return {"consumed": consumed, "remaining_to_consume": remaining}


@router.post("/stock/consume/undo", status_code=200)
def undo_consume(body: StockUndoConsume):
    """Put back the latest consume (or spoil) of the last `within_minutes`, as if it
    never happened: its lots return as they were and its history row goes."""
    conn = _get_db()
    where = "h.event_type IN ('consume', 'spoil') AND h.undo IS NOT NULL AND h.created_at >= datetime('now', ?)"
    params: list = [f"-{body.within_minutes} minutes"]
    if body.product_id is not None:
        where += " AND h.product_id = ?"
        params.append(body.product_id)
    event = conn.execute(
        "SELECT h.*, p.name AS product_name FROM stock_history h"
        f" JOIN products p ON p.id = h.product_id WHERE {where} ORDER BY h.id DESC LIMIT 1",
        params,
    ).fetchone()
    if not event:
        raise HTTPException(404, f"Nothing was consumed in the last {body.within_minutes} minutes")
    try:
        for lot in json.loads(event["undo"]):
            row, take = lot["row"], lot["take"]
            now = conn.execute("SELECT amount FROM stock WHERE id = ?", (row["id"],)).fetchone()
            if now:
                conn.execute(
                    "UPDATE stock SET amount = amount + ?, amount_opened = ? WHERE id = ?",
                    (take, min(row["amount_opened"] or 0, now["amount"] + take), row["id"]),
                )
            else:  # the consume used the lot up; ids are never reused, so it comes back as itself
                vals = {**row, "amount": take, "amount_opened": min(row["amount_opened"] or 0, take)}
                conn.execute(
                    f"INSERT INTO stock ({', '.join(vals)}) VALUES ({', '.join('?' * len(vals))})",
                    list(vals.values()),
                )
        conn.execute("DELETE FROM stock_history WHERE id = ?", (event["id"],))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    log.info("Undid %s of %.1f from product %d.", event["event_type"], event["amount"], event["product_id"])
    try:
        sync_auto_shopping(conn)
    except Exception as exc:  # noqa: BLE001 — the undo is saved; a list side effect never fails it
        conn.rollback()
        log.warning("Minimum-stock sync after undoing the consume of product %d failed: %s",
                    event["product_id"], exc)
    return {
        "product_id": event["product_id"],
        "product": event["product_name"],
        "restored": event["amount"],
        "was_spoiled": event["event_type"] == "spoil",
    }


@router.post("/stock/{stock_id}/undo-add", status_code=200)
def undo_add(stock_id: int, body: StockUndoAdd):
    """Take a lot added in the last `within_minutes` back out as if it was never
    bought: the lot and its purchase row go, and the shopping rows the purchase
    took are put back (`restored_rows`). Refused once some of it was used."""
    conn = _get_db()
    lot = conn.execute(
        "SELECT s.*, p.name AS product_name FROM stock s JOIN products p ON p.id = s.product_id WHERE s.id = ?",
        (stock_id,),
    ).fetchone()
    if not lot:
        raise HTTPException(404, f"Stock entry {stock_id} not found")
    bought = conn.execute(
        "SELECT *, created_at >= datetime('now', ?) AS recent FROM stock_history"
        " WHERE stock_id = ? AND event_type = 'purchase' ORDER BY id DESC LIMIT 1",
        (f"-{body.within_minutes} minutes", stock_id),
    ).fetchone()
    if not bought or not bought["recent"]:
        raise HTTPException(400, f"Stock entry {stock_id} was not added in the last {body.within_minutes} minutes")
    if lot["amount"] < bought["amount"] - EPS:
        raise HTTPException(409, f"Some of stock entry {stock_id} was already used")
    try:
        restored = restore_cleared(conn, stock_id, bought["amount"])
        conn.execute("DELETE FROM stock WHERE id = ?", (stock_id,))
        conn.execute("DELETE FROM stock_history WHERE id = ?", (bought["id"],))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    log.info("Undid the add of %.1f to product %d (lot %d).", lot["amount"], lot["product_id"], stock_id)
    try:
        sync_auto_shopping(conn)
    except Exception as exc:  # noqa: BLE001 — the undo is saved; a list side effect never fails it
        conn.rollback()
        log.warning("Minimum-stock sync after undoing lot %d failed: %s", stock_id, exc)
    return {"removed": lot["product_name"], "amount": lot["amount"], "restored_rows": restored}


@router.post("/stock/correct-purchase", status_code=200)
def correct_purchase(body: StockCorrectPurchase):
    """Undo an over-scan from the current shopping session.

    Unlike /stock/consume (FIFO + logs a 'consume' event), a correction targets
    what was *just added*: it removes stock LIFO (newest lots first) and reduces
    the matching recent 'purchase' history events instead of recording a
    consumption. The net result reads as a clean purchase with no phantom
    consume row. The shopping rows those purchases took are put back
    (`restored_rows`). Used by HA-stock's shopping-mode swipe-down on recents.
    """
    conn = _get_db()

    # 1. Reverse stock, newest lots first — the inverse of the scan's add.
    entries = conn.execute(
        "SELECT * FROM stock WHERE product_id = ? AND amount > 0 ORDER BY id DESC",
        (body.product_id,),
    ).fetchall()
    plan, left = [], body.amount
    for entry in entries:
        if left <= 0:
            break
        plan.append((entry, min(left, entry["amount"])))
        left -= plan[-1][1]

    # Put back what those purchases took off the shopping list. A list side
    # effect never fails the correction itself.
    restored: list[dict] = []
    try:
        for entry, take in plan:
            restored.extend(restore_cleared(conn, entry["id"], take))
        conn.commit()
    except Exception as exc:  # noqa: BLE001
        conn.rollback()
        log.warning("Restoring shopping rows for product %d failed: %s", body.product_id, exc)
        restored = []

    remaining = body.amount
    corrected = 0.0
    for entry, take in plan:
        new_amount = entry["amount"] - take
        if new_amount <= 0:
            conn.execute("DELETE FROM stock WHERE id = ?", (entry["id"],))
        else:
            conn.execute("UPDATE stock SET amount = ? WHERE id = ?", (new_amount, entry["id"]))
        remaining -= take
        corrected += take

    if corrected == 0:
        conn.commit()
        raise HTTPException(400, f"No stock available for product {body.product_id}")

    # 2. Reduce recent 'purchase' history events by the corrected amount, newest
    #    first; delete any event that reaches zero. No consume event is written.
    to_reverse = corrected
    purchases = conn.execute(
        "SELECT id, amount FROM stock_history "
        "WHERE product_id = ? AND event_type = 'purchase' "
        "ORDER BY created_at DESC, id DESC",
        (body.product_id,),
    ).fetchall()
    for p in purchases:
        if to_reverse <= 0:
            break
        take = min(to_reverse, p["amount"])
        new_amount = p["amount"] - take
        if new_amount <= 0:
            conn.execute("DELETE FROM stock_history WHERE id = ?", (p["id"],))
        else:
            conn.execute("UPDATE stock_history SET amount = ? WHERE id = ?", (new_amount, p["id"]))
        to_reverse -= take

    # 3. Defensive: if purchase events ran out (should not happen mid-session),
    #    log the unreversed remainder as a normal consume so the books balance.
    if to_reverse > 0:
        log_event(
            conn,
            product_id=body.product_id,
            event_type="consume",
            amount=to_reverse,
            note=body.note or "correction (no matching purchase)",
        )

    conn.commit()
    log.info("Corrected %.1f purchase units for product %d.", corrected, body.product_id)
    try:
        sync_auto_shopping(conn)
    except Exception as exc:  # noqa: BLE001 — a list side effect never fails the correction
        conn.rollback()
        log.warning("Minimum-stock sync after a correction of product %d failed: %s", body.product_id, exc)
    return {"corrected": corrected, "remaining": remaining, "restored_rows": restored}


@router.post("/stock/open", status_code=200)
def open_stock(body: StockOpen):
    """Mark units as opened (FIFO)."""
    conn = _get_db()
    with _write_lock(conn):
        entries = conn.execute(
            "SELECT * FROM stock WHERE product_id = ? AND (amount - amount_opened) > 0"
            + _FIFO_ORDER_SQL,
            (body.product_id,),
        ).fetchall()

        remaining = body.amount
        opened = 0.0
        for entry in entries:
            if remaining <= 0:
                break
            unopened = entry["amount"] - entry["amount_opened"]
            take = min(remaining, unopened)
            conn.execute(
                "UPDATE stock SET amount_opened = amount_opened + ? WHERE id = ?",
                (take, entry["id"]),
            )
            remaining -= take
            opened += take

        if opened > 0:
            log_event(
                conn,
                product_id=body.product_id,
                event_type="open",
                amount=opened,
                note=body.note,
            )
        conn.commit()
    return {"opened": opened}


@router.post("/stock/transfer", status_code=200)
def transfer_stock(body: StockTransfer):
    """Move stock between locations."""
    if body.from_location_id == body.to_location_id:
        raise HTTPException(400, "From and to are the same location")
    conn = _get_db()
    with _write_lock(conn):
        entries = conn.execute(
            "SELECT * FROM stock WHERE product_id = ? AND location_id = ? AND amount > 0"
            + _FIFO_ORDER_SQL,
            (body.product_id, body.from_location_id),
        ).fetchall()

        remaining = body.amount
        transferred = 0.0
        for entry in entries:
            if remaining <= EPS:
                break
            take = min(remaining, entry["amount"])
            new_amount = entry["amount"] - take
            opened = entry["amount_opened"] or 0
            moved_opened = min(opened, take)
            if new_amount <= EPS:
                conn.execute("DELETE FROM stock WHERE id = ?", (entry["id"],))
            else:
                conn.execute("UPDATE stock SET amount = ?, amount_opened = ? WHERE id = ?",
                             (new_amount, min(opened - moved_opened, new_amount), entry["id"]))

            # Create new entry at destination — carry the audit snapshot and the opened share along.
            conn.execute(
                """INSERT INTO stock (product_id, location_id, amount, amount_opened, unit_id,
                   best_before_date, best_before_days, purchased_date, price_paid)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (body.product_id, body.to_location_id, take, moved_opened, entry["unit_id"],
                 entry["best_before_date"], entry["best_before_days"], entry["purchased_date"],
                 entry.get("price_paid")),
            )
            remaining -= take
            transferred += take

        if transferred > 0:
            log_event(
                conn,
                product_id=body.product_id,
                event_type="transfer",
                amount=transferred,
                location_id=body.to_location_id,
                from_location_id=body.from_location_id,
                note=body.note,
            )
        conn.commit()
    return {"transferred": transferred}


@router.put("/stock/{entry_id}", response_model=StockEntry)
def update_stock_entry(entry_id: int, body: StockEntryUpdate):
    """Correct a lot: move it to the right product, fix its amount, unit,
    location or best-before date. A correction is not a purchase or a consumption, so
    nothing is logged and the shopping list is left alone."""
    conn = _get_db()
    entry = conn.execute("SELECT * FROM stock WHERE id = ?", (entry_id,)).fetchone()
    if not entry:
        raise HTTPException(404, f"Stock entry {entry_id} not found")
    sent = body.model_fields_set
    updates: dict = {}
    for field, table in (("product_id", "products"), ("unit_id", "units"), ("location_id", "locations")):
        value = getattr(body, field)
        if field in sent and value is not None:
            if not conn.execute(f"SELECT 1 FROM {table} WHERE id = ?", (value,)).fetchone():
                raise HTTPException(404, f"{field} {value} not found")
            updates[field] = value
    if body.amount is not None:
        updates["amount"] = body.amount
        updates["amount_opened"] = min(float(entry["amount_opened"] or 0), body.amount)
    if "best_before_date" in sent:
        updates["best_before_date"] = body.best_before_date
        if body.best_before_date and entry["purchased_date"]:
            updates["best_before_days"] = conn.execute(
                "SELECT CAST(julianday(?) - julianday(?) AS INTEGER) AS d",
                (body.best_before_date, entry["purchased_date"]),
            ).fetchone()["d"]
        else:
            updates["best_before_days"] = None
    if updates:
        conn.execute(
            f"UPDATE stock SET {', '.join(f'{k} = ?' for k in updates)} WHERE id = ?",
            [*updates.values(), entry_id],
        )
        conn.commit()
    return conn.execute("SELECT * FROM stock WHERE id = ?", (entry_id,)).fetchone()


@router.delete("/stock/{entry_id}", status_code=204)
def delete_stock_entry(entry_id: int, reason: str | None = None):
    """Delete a stock entry. If reason is supplied (e.g., 'spoiled'), log a
    spoil history event with the deleted amount."""
    conn = _get_db()
    entry = conn.execute("SELECT * FROM stock WHERE id = ?", (entry_id,)).fetchone()
    if not entry:
        raise HTTPException(404, f"Stock entry {entry_id} not found")
    conn.execute("DELETE FROM stock WHERE id = ?", (entry_id,))
    if reason:
        prod_row = conn.execute(
            "SELECT unit_price FROM products WHERE id = ?", (entry["product_id"],)
        ).fetchone()
        snap_price = entry.get("price_paid") or (prod_row.get("unit_price") if prod_row else None)
        log_event(
            conn,
            product_id=entry["product_id"],
            event_type="spoil",
            amount=entry["amount"],
            unit_id=entry["unit_id"],
            location_id=entry["location_id"],
            stock_id=entry_id,
            note=reason,
            unit_price=snap_price,
        )
    conn.commit()
    try:
        sync_auto_shopping(conn)
    except Exception as exc:  # noqa: BLE001 — the deletion is saved; a list side effect never fails it
        conn.rollback()
        log.warning("Minimum-stock sync after deleting lot %d failed: %s", entry_id, exc)


@router.post("/stock/spoil/{lot_id}", status_code=200)
def spoil_lot(lot_id: int, body: StockSpoilLot):
    """Spoil a specific stock lot (not FIFO). If amount is null, spoil the whole lot.
    Larger-than-lot amounts are clamped to the lot's remaining amount."""
    conn = _get_db()
    with _write_lock(conn):
        entry = conn.execute("SELECT * FROM stock WHERE id = ?", (lot_id,)).fetchone()
        if not entry:
            raise HTTPException(404, f"Stock entry {lot_id} not found")

        requested = entry["amount"] if body.amount is None else float(body.amount)
        spoiled = min(requested, entry["amount"])
        if spoiled <= 0:
            return {"spoiled": 0}

        new_amount = entry["amount"] - spoiled
        if new_amount <= 0:
            conn.execute("DELETE FROM stock WHERE id = ?", (lot_id,))
        else:
            conn.execute("UPDATE stock SET amount = ? WHERE id = ?", (new_amount, lot_id))

        note = body.note
        if entry["best_before_date"]:
            suffix = f"lot bb={entry['best_before_date']}"
            note = f"{note} ({suffix})" if note else suffix

        prod_row = conn.execute(
            "SELECT unit_price FROM products WHERE id = ?", (entry["product_id"],)
        ).fetchone()
        snap_price = entry.get("price_paid") or (prod_row.get("unit_price") if prod_row else None)
        log_event(
            conn,
            product_id=entry["product_id"],
            event_type="spoil",
            amount=spoiled,
            unit_id=entry["unit_id"],
            location_id=entry["location_id"],
            stock_id=lot_id,
            note=note,
            unit_price=snap_price,
        )
        conn.commit()
    try:
        sync_auto_shopping(conn)
    except Exception as exc:  # noqa: BLE001 — the spoil is saved; a list side effect never fails it
        conn.rollback()
        log.warning("Minimum-stock sync after spoiling lot %d failed: %s", lot_id, exc)
    log.info("Spoiled %.1f from lot %d (product %d).", spoiled, lot_id, entry["product_id"])
    return {"spoiled": spoiled}
