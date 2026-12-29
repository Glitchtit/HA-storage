"""Write recipe needs onto the shopping list (shared by to-shopping and cook).

A need lands on the ingredient's own bound product — the variant for strict
ingredients, the concept itself for loose ones, never its parent — in the
ingredient's unit. Two exceptions keep rows buyable:
- a count need bound directly to a SKU ("1 kpl" of a 1 kg potato bag) is
  converted to whole retail packages (unit NULL);
- a need is merged into an existing open recipe row of the same product when
  the units convert, and the row's note lists every recipe ("From recipe: A, B").
Which recipes a row carries is kept by id in recipe_ids: the note is for
people, and a recipe name may itself contain ", ". Each recipe's share of the
amount is kept in recipe_shares, so a later push of the same recipe for more
servings raises only its own share. Manual rows are never touched.
"""
from __future__ import annotations

import json
import math
import sqlite3

from facts import Catalog
from quantity import COUNT, PACKAGE, Unit, convert

NOTE_PREFIX = "From recipe: "
# Rows written before the English UI carry the Finnish prefix; they are still
# recipe notes, and a merge rewrites them to NOTE_PREFIX.
LEGACY_NOTE_PREFIXES = ("Reseptistä: ",)


def recipe_note_names(note: str | None) -> list[str] | None:
    """Recipe names listed in a recipe note ("From recipe: A, B", or the
    legacy "Reseptistä: A, B"); None when the note is not a recipe note."""
    note = note or ""
    for prefix in (NOTE_PREFIX, *LEGACY_NOTE_PREFIXES):
        if note.startswith(prefix):
            return [n.strip() for n in note[len(prefix):].split(",") if n.strip()]
    return None


def _name_in_note_names(recipe_name: str, names: list[str]) -> bool:
    if recipe_name in names:
        return True
    # A name with a comma was split by recipe_note_names; match it whole.
    return "," in recipe_name and f", {recipe_name}, " in f", {", ".join(names)}, "


def row_unit(cat: Catalog, product_id: int, unit_id: int | None) -> tuple[Unit, str] | None:
    """(unit, dimension) of a shopping quantity; NULL means retail packages."""
    if unit_id is None:
        kpl = cat.unit_by_abbr("kpl")
        return (kpl, PACKAGE) if kpl else None
    unit = cat.unit(unit_id)
    if unit is None:
        return None
    return unit, cat.stock_dim(product_id, unit)


def _merged_note(note: str | None, recipe_name: str) -> str:
    """The note with one more recipe appended; names already in it stay as
    written."""
    note = note or ""
    for prefix in (NOTE_PREFIX, *LEGACY_NOTE_PREFIXES):
        if note.startswith(prefix):
            rest = note[len(prefix):].strip()
            return NOTE_PREFIX + (f"{rest}, {recipe_name}" if rest else recipe_name)
    return note


def _row_recipe_ids(conn: sqlite3.Connection, row: sqlite3.Row) -> list[int]:
    """Ids of the recipes an open recipe row carries. A row written before
    recipe_ids existed has only recipe_id and its note; the recipes named in
    the note are looked up by name."""
    if row["recipe_ids"]:
        return json.loads(row["recipe_ids"])
    ids = [row["recipe_id"]]
    names = recipe_note_names(row["note"]) or []
    for r in conn.execute("SELECT id, name FROM recipes").fetchall():
        if r["id"] not in ids and _name_in_note_names(r["name"], names):
            ids.append(r["id"])
    return ids


def recipe_already_listed(conn: sqlite3.Connection, product_id: int, recipe_id: int) -> bool:
    """True when an open recipe row for this product already carries this
    recipe — pressing "add to list" twice must not double the amounts."""
    return any(
        recipe_id in _row_recipe_ids(conn, row)
        for row in conn.execute(
            "SELECT recipe_id, recipe_ids, note FROM shopping_list "
            "WHERE product_id = ? AND done = 0 AND recipe_id IS NOT NULL",
            (product_id,),
        ).fetchall()
    )


def _row_shares(row: sqlite3.Row, ids: list[int]) -> dict[str, float]:
    """Each recipe's share of the row's amount, by recipe id (as a string).
    A recipe without a recorded share (rows written before recipe_shares,
    restored rows) gets the rest of the amount when it is the only one; with
    two or more unknown, they stay out."""
    shares = json.loads(row["recipe_shares"] or "{}")
    unknown = [str(i) for i in ids if str(i) not in shares]
    if len(unknown) == 1:
        shares[unknown[0]] = max(0.0, float(row["amount"]) - sum(shares.values()))
    return shares


def needs_in_unit(cat: Catalog, product_id: int, unit: Unit, needs: list[tuple[float, Unit]]) -> float:
    """Sum earlier recipe needs of the same product, converted into `unit`.
    Needs that cannot be converted are left out."""
    total = 0.0
    for amount, need_unit in needs:
        conv = convert(amount, need_unit, unit, cat.facts(product_id))
        if conv is not None:
            total += conv.amount
    return total


def add_recipe_need(
    conn: sqlite3.Connection,
    cat: Catalog,
    *,
    product_id: int,
    amount: float,
    unit_id: int | None,
    recipe_id: int,
    recipe_name: str,
) -> tuple[int, bool]:
    """Put `amount` of `unit_id` for `product_id` on the list. Returns
    (row_id, merged). Does not commit."""
    amount, unit_id = _buyable(cat, product_id, amount, unit_id)
    for row, add in _convertible_rows(conn, cat, product_id, amount, unit_id):
        ids, note = _row_recipe_ids(conn, row), row["note"]
        shares = _row_shares(row, ids)
        if recipe_id not in ids:
            ids, note = [*ids, recipe_id], _merged_note(note, recipe_name)
        key = str(recipe_id)
        shares[key] = round(shares.get(key, 0.0) + add, 3)
        conn.execute(
            "UPDATE shopping_list SET amount = ?, note = ?, recipe_ids = ?, recipe_shares = ? WHERE id = ?",
            (round(float(row["amount"]) + add, 3), note, json.dumps(ids), json.dumps(shares), row["id"]),
        )
        return row["id"], True

    product = cat.product(product_id) or {}
    cur = conn.execute(
        "INSERT INTO shopping_list (product_id, amount, unit_id, note, recipe_id, recipe_ids, "
        "recipe_shares, ha_item_name) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (product_id, round(amount, 3), unit_id, NOTE_PREFIX + recipe_name, recipe_id,
         json.dumps([recipe_id]), json.dumps({str(recipe_id): round(amount, 3)}), product.get("name")),
    )
    return cur.lastrowid, False


def top_up_recipe_need(
    conn: sqlite3.Connection,
    cat: Catalog,
    *,
    product_id: int,
    amount: float,
    unit_id: int | None,
    recipe_id: int,
    pushed: dict[int, list[float]],
) -> bool:
    """A repeat push of a recipe already on the list: raise the recipe's share
    of its row to what this push needs, never lower it and never add it twice.
    `pushed` is kept by the caller for one push ({row id: [share before the
    push, this push's need so far]}), so two ingredients of one product add
    up. Rows whose share is unknown, or in a unit that does not convert, are
    left alone. A row of retail packages grows to whole packages. Returns
    True when the row grew. Does not commit."""
    amount, unit_id = _buyable(cat, product_id, amount, unit_id)
    key = str(recipe_id)
    for row, add in _convertible_rows(conn, cat, product_id, amount, unit_id):
        ids = _row_recipe_ids(conn, row)
        shares = _row_shares(row, ids)
        if recipe_id not in ids or key not in shares:
            continue
        before, need = pushed.setdefault(row["id"], [shares[key], 0.0])
        need += add
        pushed[row["id"]][1] = need
        share = max(before, need)
        if share <= shares[key] + 1e-9:
            return False
        others = max(0.0, float(row["amount"]) - shares[key])
        if row["unit_id"] is None:  # retail packages: buy whole ones
            share = math.ceil(others + share - 1e-9) - others
        shares[key] = round(share, 3)
        conn.execute(
            "UPDATE shopping_list SET amount = ?, recipe_shares = ? WHERE id = ?",
            (round(others + share, 3), json.dumps(shares), row["id"]),
        )
        return True
    return False


def _buyable(cat: Catalog, product_id: int, amount: float, unit_id: int | None) -> tuple[float, int | None]:
    """A count need bound directly to a SKU becomes whole retail packages
    (unit NULL); anything else stays as it is."""
    unit = cat.unit(unit_id)
    if unit is not None and unit.dimension == COUNT and cat.is_sku(product_id):
        kpl = cat.unit_by_abbr("kpl")
        conv = convert(amount, unit, kpl, cat.facts(product_id), from_dim=COUNT, to_dim=PACKAGE)
        return float(math.ceil((conv.amount if conv else amount) - 1e-9)), None
    return amount, unit_id


def _convertible_rows(conn: sqlite3.Connection, cat: Catalog, product_id: int, amount: float,
                      unit_id: int | None):
    """Open recipe rows of the product, oldest first, whose unit `amount` of
    `unit_id` converts into, with the converted amount."""
    new_side = row_unit(cat, product_id, unit_id)
    if new_side is None:
        return
    for row in conn.execute(
        "SELECT id, amount, unit_id, note, recipe_id, recipe_ids, recipe_shares FROM shopping_list "
        "WHERE product_id = ? AND done = 0 AND recipe_id IS NOT NULL AND auto_added = 0 "
        "ORDER BY created_at, id",
        (product_id,),
    ).fetchall():
        row_side = row_unit(cat, product_id, row["unit_id"])
        if row_side is None:
            continue
        conv = convert(
            amount, new_side[0], row_side[0], cat.facts(product_id),
            from_dim=new_side[1], to_dim=row_side[1],
        )
        if conv is not None:
            yield row, conv.amount
