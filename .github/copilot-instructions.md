# Copilot Instructions for HA-Storage

## Overview

Central SQLite-backed data store for the HA-apps ecosystem. Provides a REST API and web UI for database management.

- **Add-on name**: Storage
- **Slug**: `ha_storage`
- **Startup**: `system` — starts before other app addons

## Architecture

Two s6-overlay services:

1. **storage** (nginx on port 8099) — serves React SPA and proxies API requests
2. **storage-api** (FastAPI/Python on port 8100) — REST API, SQLite database

nginx proxy routes:
- `/api/*` → FastAPI (localhost:8100)
- Everything else → React SPA (`/var/www/html`)
- Ingress path injected into `<meta>` tag via `sub_filter`

The nginx `run` script waits for the API health check before starting.

Dockerfile: multi-stage build — Node 20 builds React SPA → Alpine runtime with Python + nginx.

SQLite database at `/data/storage.db`.

## Config Options

```json
{
  "gemini_api_key": "",           // Centralized AI key for all apps
  "gemini_model": "gemini-3.6-flash",
  "debug": false
}
```

## Build, Test, Lint

```bash
# API tests (742 tests)
cd storage
python -m pytest app/tests/ -v

# Single test
python -m pytest app/tests/test_api.py::TestProducts -v

# Integration tests (needs homeassistant + pytest-asyncio)
cd custom_components/ha_storage/tests
python -m pytest -q

# Frontend
cd storage/frontend
npm install
npm run dev      # dev server
npm run build    # production build to dist/
```

No linter or formatter configured.

## API Structure

FastAPI app in `app/main.py`. Database in `app/database.py`. Models in `app/models.py`. 19 routers in `app/routers/`:

| Router | Endpoints |
|---|---|
| `products.py` | CRUD products, product detail with children/barcodes/stock |
| `stock.py` | Stock summary, add/consume/open/transfer, FIFO |
| `barcodes.py` | CRUD barcodes, pack sizes |
| `units.py` | CRUD units, BFS-based unit conversion resolver |
| `locations.py` | CRUD locations |
| `recipes.py` | CRUD recipes + ingredients, recipe-to-shopping |
| `shopping.py` | CRUD shopping list, clear done |
| `config.py` | Key-value config, AI key endpoint |
| `files.py` | Product/recipe image upload/download |
| `migrate.py` | One-shot Grocy → Storage import path (for users coming from a Grocy install) |
| `ai.py` | AI optimize endpoints: start/poll background jobs, fix-expiry, product-group categories |
| `bundles.py` | Quick-add shopping bundles — push a named set of products to the shopping list in one tap |
| `groups.py` | CRUD product groups |
| `history.py` | Stock history — append-only audit log of stock movements |
| `ingredients.py` | Ingredient resolver (/ingredients/resolve) and concept maintenance (sweep, repair-units) |
| `links.py` | Linker: reconcile sweep and link-proposal review queue |
| `receipts.py` | Receipt OCR: parse a receipt image with vision AI, commit confirmed lines to stock |
| `stats.py` | Statistics endpoints derived from stock_history |
| `stores.py` | Store registry (K-group IDs) and per-store product availability |

## Database Schema

23 tables: _meta, units, locations, product_groups, products, barcodes, stock, unit_conversions, recipes, recipe_ingredients, product_aliases, sku_searches, recipe_ingredients_backup, shopping_list, barcode_queue, config, stock_history, stores, product_availability, link_proposals, bundles, bundle_items, purchase_clearings

Key design decisions:
- Single `unit_id` per product (simpler than the multi-unit upstream models we used to follow)
- Pack sizes stored on barcode records
- CASCADE deletes throughout
- Seeded data: 9 Finnish units (g, kg, ml, dl, l, tl, rkl, kpl, rs), 12 conversions, 3 locations (Fridge, Pantry, Freezer)

## Quantity model (0.25.0)

- `quantity.py` — pure engine: unit dimensions (mass, volume, count, package, vague), unit-text normalization (`GET /api/units/resolve?text=`), `convert()`, `format_qty()`.
- `facts.py` — `Catalog(conn)`: per-request snapshot of units, products, tree and lots; effective facts (content and pack count per SKU; density and piece weight inherited down the tree; legacy product conversion rows folded in).
- `availability.py` — `have()` / `need_status()` / `own_unit_have()`: the only stock-versus-need computation (recipe detail and availability, to-shopping, cook, min-stock sync, bundles, product subtree totals).
- `recipe_rows.py` — writes recipe needs onto the shopping list (merges, idempotent per recipe).
- `migrate_quantity.py` — idempotent startup migration (`_meta` flags `qty_*_v1`; backup table `unit_conversions_backup_qty1`).
- `merge.py` — `POST /api/products/{id}/merge`; `DELETE /api/products/{id}` answers 409 while recipes or bundles use the product.
- Products have `kind` (`concept` | `sku`). Parents are concepts. A `kpl` attached to a SKU (its lots, shopping rows, own unit) means retail packages; a recipe need in `kpl` means natural pieces.

## Concept identity (0.26.0)

- `concepts.py` — `norm()` (alias normalization), aliases in `product_aliases` (first mapping wins; a manual alias from `POST /api/products/{id}/aliases` takes the word over), `concept_index()` / `find_concept()`, `create_concept()`, `dedup_concepts()` (run by `POST /api/products/reconcile`).
- `ingredient_resolver.py` — `POST /api/ingredients/resolve`: unit text to a catalog unit (an unknown word becomes `kpl` with `needs_review`), alias or exact-name match, one AI match outside the lock, then concept creation under the lock. It never creates SKUs, changes a unit or deletes anything.
- `concept_jobs.py` — background AI follow-ups: `place` (merge into a twin, or move under the broader concept), `adopt` (SKUs that are the concept), `assign_groups`, `estimate_facts`. `run_sweep` covers the whole catalog once after an upgrade (`_meta` `concepts_sweep_v1`) and on `POST /api/concepts/sweep` (status: `GET /api/concepts/sweep`).
- `migrate_concepts.py` — idempotent startup steps (`_meta` `concepts_*_v1`): demote mislabelled packs, make concepts visible (retires "Group master"), seed aliases, merge twins. `POST /api/concepts/repair-units` re-derives concept display units from recipe usage.
- `locks.CATALOG_LOCK` — one process-wide RLock around catalog writes (resolve, product create/update, link, adopt, merge). Never hold it across an AI call.
- Recipe ingredients carry `raw_text` and `needs_review`. `PUT /api/recipes/{id}/ingredients` replaces them in one transaction and copies the old rows to `recipe_ingredients_backup`.

## Web UI

React 18 + Vite + Tailwind. English UI. Dark mode (bg-gray-900, bg-gray-800, emerald accents).

10 tabs: Dashboard, Products, Stock, Recipes, Shopping List, Units, Locations, Groups, Barcode Queue, Settings.

Frontend source in `storage/frontend/src/`:
- `App.jsx` — Tab navigation shell
- `api.js` — Centralized API client
- `components/` — 10 component files (Dashboard, Products, Stock, etc.)

## Key Conventions

- **Ingress-aware**: Uses `<meta name="ingress-path">` for URL prefixing
- **Dark mode**: Consistent with Stock and Recipe apps
- **Health endpoint**: `GET /health` returns `{status, version, db_tables}`
- **Pydantic models**: 30+ models in `models.py` for request/response validation
- **Product names in Finnish**: Seeded units/locations have Finnish names

## HA Add-on Structure

- Add-on in `storage/`, matching slug in `config.json`
- `config.json`: metadata, options schema, ingress settings
- `build.json`: architecture → base image mapping

## Versioning

Bump the add-on version and changelog on user-facing changes; bump the integration manifest when `custom_components/` changes.

| File | Field |
|---|---|
| `storage/config.json` | `"version": "X.Y.Z"` |
| `storage/CHANGELOG.md` | New `## X.Y.Z` section |
| `custom_components/ha_storage/manifest.json` | `"version": "X.Y.Z"` (integration version, bumped separately when the integration changes) |

CHANGELOG format: plain `## x.y.z` headers, flat bullet list, no dates, no categories. Newest first.
