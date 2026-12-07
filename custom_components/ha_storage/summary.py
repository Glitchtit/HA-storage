"""Todo summaries for Storage shopping rows — pure, no Home Assistant imports."""

from __future__ import annotations

# Storage's placeholder product for hand-typed shopping rows; the row's note is the real text.
NOTE_SENTINEL_NAME = "Muistilappu"


def _amount_text(amount: float) -> str:
    text = f"{float(amount):.2f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def todo_summary(item: dict, product_names: dict[int, str]) -> str:
    """'Kerma 3,5 dl' for a recipe need, 'Maito ×2' for packages, 'Maito' for one.

    Uses the row's display block from Storage (qty_text, unit_dimension); rows
    from a Storage without one show a plain package count. A generic row
    ("Crème fraîche") is named by the product Storage picked to buy.
    """
    display = item.get("display") or {}
    buy_id = display.get("buy_product_id")
    picked = display.get("buy_product_name") if buy_id is not None and buy_id != item["product_id"] else None
    name = picked or product_names.get(item["product_id"]) or item.get("ha_item_name") or "Unknown"
    if name == NOTE_SENTINEL_NAME and (item.get("note") or "").strip():
        name = item["note"].strip()
    if display.get("qty_text") and display.get("unit_dimension") not in (None, "package"):
        return f"{name} {display['qty_text']}"
    amount = item.get("amount") or 1
    return name if float(amount) == 1 else f"{name} ×{_amount_text(amount)}"


def shopping_groups(items: list[dict], products: list[dict], group_names: dict[int, str]) -> dict[str, int]:
    """Open shopping rows per product group, {"Maitotuotteet": 3, ...}, most rows first.

    A row takes its product's group. A generic row whose product has none takes the
    group of the product Storage picked to buy. Rows with no group at all count under
    "Other", so the counts always add up to the open rows.
    """
    group_of = {p["id"]: p.get("product_group_id") for p in products}
    counts: dict[str, int] = {}
    for it in items:
        if it.get("done"):
            continue
        gid = group_of.get(it["product_id"])
        if gid is None:
            gid = group_of.get((it.get("display") or {}).get("buy_product_id"))
        name = group_names.get(gid, "Other") if gid is not None else "Other"
        counts[name] = counts.get(name, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: -kv[1]))
