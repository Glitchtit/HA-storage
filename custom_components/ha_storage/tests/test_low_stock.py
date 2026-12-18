"""The Low Stock count matches the Dashboard and the minimum-stock shopping sync.

/api/stock leaves out products with no stock (HAVING total_amount > 0), so a
product you had run out of was never counted, and `<=` counted a product
sitting exactly at its minimum. The count now goes over the active products
with a minimum: amount < minimum, a missing stock row is 0, and a concept
counts what its products hold (subtree_amount).
Needs the `homeassistant` and `httpx` packages (skipped in a bare pytest
environment).
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import httpx
import pytest

pytest.importorskip("homeassistant")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_coordinator_errors import _build  # noqa: E402


def _product(pid, name, min_amt, kind="sku", active=True, **extra):
    return {"id": pid, "name": name, "active": active, "kind": kind,
            "min_stock_amount": min_amt, **extra}


def _stock(product, amount):
    return {"product_id": product["id"], "product_name": product["name"],
            "amount": amount, "amount_opened": 0,
            "min_stock_amount": product["min_stock_amount"], "product": product}


def _low_stock_count(products, stock):
    def handler(request):
        path = request.url.path
        if path == "/api/products":
            return httpx.Response(200, json=products)
        if path == "/api/stock":
            return httpx.Response(200, json=stock)
        if path == "/api/health":
            return httpx.Response(200, json={"status": "ok"})
        if path == "/api/ai/optimize":
            return httpx.Response(200, json={"status": "idle", "task_id": None})
        return httpx.Response(200, json=[])

    c, monkey = _build(handler)
    try:
        return asyncio.run(c._async_update_data())["low_stock_count"]
    finally:
        monkey.undo()


def test_out_of_stock_product_is_low():
    milk = _product(1, "Maito", 2)
    assert _low_stock_count([milk], []) == 1


def test_product_at_its_minimum_is_not_low():
    coffee = _product(2, "Kahvi", 2)
    assert _low_stock_count([coffee], [_stock(coffee, 2)]) == 0


def test_product_below_its_minimum_is_low():
    coffee = _product(2, "Kahvi", 2)
    assert _low_stock_count([coffee], [_stock(coffee, 1)]) == 1


def test_no_minimum_and_inactive_products_are_not_counted():
    no_min = _product(3, "Suola", 0)
    inactive = _product(4, "Vanha", 2, active=False)
    assert _low_stock_count([no_min, inactive], []) == 0


def test_concept_counts_its_subtree_amount():
    # A concept holds no stock of its own: its products' stock decides.
    stocked = _product(5, "Maito", 2, kind="concept", subtree_amount=3)
    short = _product(6, "Leipä", 2, kind="concept", subtree_amount=1)
    assert _low_stock_count([stocked, short], []) == 1
