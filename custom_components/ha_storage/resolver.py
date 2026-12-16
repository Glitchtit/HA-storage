"""Pure, deterministic name resolution for the by-name shopping and stock services.

No Home Assistant imports live here so the resolver is unit-testable in a bare
pytest environment. The handler in services.py supplies the product list.
"""

from __future__ import annotations


def resolve_product_by_name(name: str | None, products: list[dict]) -> tuple[str, dict | list[dict] | None]:
    """Resolve a free-text product name against existing Storage products.

    Strategy (deterministic, casefold for Finnish names):
      1. Case-insensitive EXACT match on `name` -> ("added", {id, name}); a
         concept wins over a SKU of the same name, so "maito" adds the
         generic and the shopping list shows the usual SKU as its buy hint.
      2. Else collect substring candidates (the query appears anywhere in the
         product name, casefolded). A partial hit is never added on its own,
         even when it is the only one: "butter" names a word inside "Sundlings
         butter popcorn", a different product -> ("ambiguous", [it]), so the
         agent judges it and can retry in Finnish ("voi").
      3. Multiple candidates -> ("ambiguous", [{id, name}, ...]), concepts first.
      4. Zero candidates -> ("not_found", None).

    `products` is the list of Storage product dicts (each has at least `id` and
    `name`, and `kind` from Storage 0.25.0). The returned match/candidate dicts
    are trimmed to `{id, name}`. Callers ask Storage's alias lookup first.
    """
    query = (name or "").strip()
    if not query:
        return ("not_found", None)
    needle = query.casefold()

    exact: list[tuple[dict, dict]] = []
    candidates: list[tuple[dict, dict]] = []
    for product in products:
        pname = product.get("name") or ""
        folded = pname.casefold()
        slim = {"id": product["id"], "name": pname}
        if folded == needle:
            exact.append((product, slim))
        elif needle in folded:
            candidates.append((product, slim))

    if exact:
        # Exact short-circuits any substring logic; a concept beats a SKU.
        return ("added", next((slim for p, slim in exact if p.get("kind") == "concept"), exact[0][1]))
    candidates.sort(key=lambda c: c[0].get("kind") != "concept")  # stable: concepts first
    slims = [slim for _, slim in candidates]
    if slims:
        return ("ambiguous", slims)
    return ("not_found", None)


def describe_add_failure(
    name: str,
    status: str,
    candidates: list[dict] | None,
    history: list[dict],
    limit: int = 60,
) -> str:
    """Build the error text an agent sees when a by-name add can't resolve.

    `history` is /api/stats/top-purchased rows ({product_id, product_name,
    event_count, ...}). It is re-sorted by how often each product is bought
    (event_count) so an agent can map a generic word like "milk" to the
    product this household usually buys, then retry with its exact name.
    """
    counts = {h["product_id"]: h.get("event_count", 0) for h in history}

    def _bought(pid: int) -> str:
        n = counts.get(pid, 0)
        return f"bought {n}×" if n else "never bought"

    if status == "ambiguous" and candidates:
        ranked = sorted(candidates, key=lambda c: counts.get(c["id"], 0), reverse=True)
        listed = "; ".join(f"{c['name']} ({_bought(c['id'])})" for c in ranked[:8])
        if len(candidates) == 1:
            msg = (
                f"'{name}' only partly matches one Storage product: {listed}. Add it"
                " (by repeating the add with its full name) only if it really is the"
                " item asked for, not a different product that merely contains the"
                " word (e.g. butter popcorn is not butter)."
            )
        else:
            msg = f"'{name}' did not pick out one Storage product. Possible matches: {listed}."
            bought = [c for c in candidates if counts.get(c["id"])]
            if len(bought) == 1:
                msg += (
                    f" The household usually buys {bought[0]['name']}; if that is"
                    " the item asked for, add it by repeating the add with that full"
                    " name, without asking, and say which product you added."
                )
            else:
                msg += (
                    " Use best judgement and pick one yourself, without asking: prefer"
                    " a product bought before, otherwise the plain everyday version of"
                    " the item over flavoured, processed or mixed products (e.g. plain"
                    " tomatoes over tomato salsa). Add it by repeating the add with its"
                    " full name, then briefly say which product you picked."
                )
        msg += (
            " If none of these is actually the item, retry the add once with the"
            " Finnish word for it, singular basic form (e.g. butter = voi, milk ="
            " maito, eggs = kananmuna); ask the user only if that fails too."
        )
    else:
        msg = (
            f"No Storage product name contains '{name}'. Product names are Finnish:"
            " retry the add once with the Finnish word for the item, singular basic"
            " form (e.g. eggs = kananmuna, milk = maito, tomatoes = tomaatti,"
            " bread = leipä)."
        )

    usual = sorted(history, key=lambda h: h.get("event_count", 0), reverse=True)[:limit]
    if usual:
        listed = "; ".join(f"{h['product_name']} ({h.get('event_count', 0)}×)" for h in usual)
        msg += (
            f" Products this household usually buys, most frequent first: {listed}."
            " If one of these is clearly what was meant, prefer it: add it by its"
            " full name without asking, and say which product you added."
        )
    return msg


def match_location(location: str | None, locations: list[dict]) -> dict | None:
    """The Storage location named `location`: exact name first, else the first
    whose name or description ("Freezer" / "Pakastin") contains it."""
    needle = (location or "").strip().casefold()
    if not needle:
        return None
    for loc in locations:
        if (loc.get("name") or "").casefold() == needle:
            return loc
    for loc in locations:
        if needle in f"{loc.get('name') or ''} {loc.get('description') or ''}".casefold():
            return loc
    return None


def find_stock(
    entries: list[dict],
    locations: list[dict],
    units: list[dict],
    name: str | None = None,
    location: str | None = None,
    expiring_by: str | None = None,
) -> dict:
    """What is in stock, one row per product, location and unit, for an agent to read.

    `entries` are /api/stock/entries rows and `locations` /api/locations rows.
    A row's `best_before` is the earliest date among its lots. `expiring_by`
    (an ISO date) keeps only rows that expire on or before it, soonest first.
    A name that matches nothing still returns every row (of the location, when
    given): product names are Finnish, so "fries" finds no "ranskalaiset" and
    the agent has to pick the product from the list itself. Each row's `unit`
    is its unit's abbreviation (None when unknown) and its `amount` is the sum
    of the lots in that unit, rounded to 3 decimals.
    """
    loc_names = {loc["id"]: loc["name"] for loc in locations}
    unit_abbrevs = {unit["id"]: unit.get("abbreviation") for unit in units}
    loc = match_location(location, locations)
    if loc is None and (location or "").strip():
        return {"error": f"Unknown location '{location}'. Locations: {', '.join(loc_names.values())}."}

    totals: dict[tuple, dict] = {}
    for entry in entries:
        if loc is not None and entry.get("location_id") != loc["id"]:
            continue
        unit_id = entry.get("unit_id")
        row = totals.setdefault(
            (entry["product_id"], entry.get("location_id"), unit_id),
            {
                "product_id": entry["product_id"],
                "name": entry["product_name"],
                "location": loc_names.get(entry.get("location_id"), "unknown"),
                "unit": unit_abbrevs.get(unit_id),
                "amount": 0,
            },
        )
        row["amount"] += entry["amount"]
        best_before = entry.get("best_before_date")
        if best_before and best_before < row.get("best_before", "9999"):
            row["best_before"] = best_before
    for row in totals.values():
        row["amount"] = round(row["amount"], 3)
    rows = sorted(totals.values(), key=lambda r: r["name"].casefold())
    if expiring_by:
        rows = sorted(
            (r for r in rows if r.get("best_before", "9999") <= expiring_by),
            key=lambda r: r["best_before"],
        )

    needle = (name or "").strip().casefold()
    if not needle:
        return {"stock": rows}
    hits = [r for r in rows if needle in r["name"].casefold()]
    if hits:
        return {
            "stock": hits,
            "note": "Product names are Finnish. If none of these is the item asked"
            " for, search again with the Finnish word for it.",
        }
    where = f" in {loc['name']}" if loc is not None else ""
    return {
        "stock": rows,
        "note": f"No product name contains '{name}' (names are Finnish), so this is"
        f" everything in stock{where}. Pick the product that is the item asked"
        " for yourself; if none is, say it is not in stock.",
    }
