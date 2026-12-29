import { useState, useEffect, useCallback, useRef } from 'react';
import {
  getProducts,
  getProduct,
  getProductHistory,
  createProduct,
  updateProduct,
  deleteProduct,
  createBarcode,
  deleteBarcode,
  getProductGroups,
  getLocations,
  getUnits,
  productImageUrl,
  uploadProductImage,
  deleteProductImage,
  getLinkProposals,
  acceptLinkProposal,
  rejectLinkProposal,
  getStores,
  addProductStore,
  removeProductStore,
  mergeProduct,
  getAliases,
  addAlias,
  deleteAlias,
} from '../api';
import { mergeConfirmMessage } from '../mergeConfirm';
import { deleteConfirmMessage } from '../deleteConfirm';
import { formatDateTime } from '../datetime';
import { fmtQty } from '../quantity.js';
import { visibleProducts } from '../visibleProducts.js';
import { errorText } from '../errorText.js';

/* ── helpers ────────────────────────────────────────────────────────────── */

const EMPTY_FORM = {
  name: '',
  description: '',
  parent_id: null,
  location_id: null,
  product_group_id: null,
  unit_id: null,
  default_best_before_days: '',
  min_stock_amount: 0,
  unit_price: null,
  picture_filename: null,
  pictureFile: null,
  staple: false,
  kind: 'sku',
  content_amount: null,
  content_unit_id: null,
  pack_count: null,
  density_g_ml: null,
  piece_weight_g: null,
};

// Numbers in the form: '' means "not set" and is sent as null.
const numOrNull = (v) => (v === '' || v == null ? null : Number(v));

const lookup = (list, id) => list.find((i) => i.id === id);

const PIC_EXT_BY_TYPE = {
  'image/jpeg': 'jpg',
  'image/png': 'png',
  'image/webp': 'webp',
  'image/gif': 'gif',
};
const MAX_PICTURE_BYTES = 5 * 1024 * 1024; // 5 MB

// crypto.randomUUID needs a secure context (https/localhost); HA is often reached
// over plain http on the LAN, where it is undefined. getRandomValues works there.
function randomToken() {
  const c = globalThis.crypto;
  if (c?.getRandomValues) {
    const bytes = new Uint8Array(4);
    c.getRandomValues(bytes);
    return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
  }
  return Math.random().toString(16).slice(2, 10);
}

function makePictureFilename(file) {
  const allowed = Object.values(PIC_EXT_BY_TYPE); // jpg/png/webp/gif
  const fromName = file.name.split('.').pop()?.toLowerCase();
  const ext =
    PIC_EXT_BY_TYPE[file.type] ||
    (allowed.includes(fromName) ? fromName : 'jpg');
  return `product_${randomToken()}.${ext}`;
}

// Resolve a product's picture_filename for save. Uploads a pending file (if any)
// and returns { picture_filename, uploaded }, where `uploaded` is the freshly
// written filename (or null). The caller deletes the *old* file only after the
// product write succeeds, and deletes `uploaded` if that write fails — so a failed
// save never orphans an upload nor strands the row pointing at a deleted image.
async function resolvePictureForSave(form) {
  if (form.pictureFile) {
    const fname = makePictureFilename(form.pictureFile);
    await uploadProductImage(fname, form.pictureFile);
    return { picture_filename: fname, uploaded: fname };
  }
  return { picture_filename: form.picture_filename ?? null, uploaded: null };
}

/* ── Modal shell ────────────────────────────────────────────────────────── */

function Modal({ children, onClose }) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60"
      onClick={onClose}
    >
      <div
        className="bg-gray-800 rounded-2xl shadow-2xl w-full max-w-lg mx-4 max-h-[90vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        {children}
      </div>
    </div>
  );
}

/* ── Confirm dialog ─────────────────────────────────────────────────────── */

function Confirm({ message, onYes, onNo, yesLabel = 'Delete' }) {
  return (
    <Modal onClose={onNo}>
      <div className="p-6">
        <p className="mb-6 text-gray-400">{message}</p>
        <div className="flex justify-end gap-3">
          <button
            onClick={onNo}
            className="px-4 py-2 text-sm rounded-lg border border-gray-600 text-gray-400 hover:text-gray-200 hover:bg-gray-700"
          >
            Cancel
          </button>
          <button
            onClick={onYes}
            className="px-4 py-2 text-sm rounded-lg bg-red-600 text-white hover:bg-red-700"
          >
            {yesLabel}
          </button>
        </div>
      </div>
    </Modal>
  );
}

/* ── Picture field (shared by create + edit forms) ──────────────────────── */

function PictureField({ form, setForm }) {
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);
  const [preview, setPreview] = useState(null);
  const [picError, setPicError] = useState('');

  // Preview priority: pending file (object URL) → existing filename → none.
  useEffect(() => {
    if (form.pictureFile) {
      const url = URL.createObjectURL(form.pictureFile);
      setPreview(url);
      return () => URL.revokeObjectURL(url);
    }
    setPreview(form.picture_filename ? productImageUrl(form.picture_filename) : null);
    return undefined;
  }, [form.pictureFile, form.picture_filename]);

  const onPick = (e) => {
    const file = e.target.files?.[0];
    e.target.value = ''; // allow re-selecting the same file
    if (!file) return;
    if (!file.type.startsWith('image/')) {
      setPicError('Please choose an image file.');
      return;
    }
    if (file.size > MAX_PICTURE_BYTES) {
      setPicError('Image is larger than 5 MB.');
      return;
    }
    if (file.size === 0) {
      setPicError('That file is empty.');
      return;
    }
    setPicError('');
    setForm((f) => ({ ...f, pictureFile: file }));
  };

  const onRemove = () => {
    setPicError('');
    setForm((f) => ({ ...f, pictureFile: null, picture_filename: null }));
  };

  const hasPreview = Boolean(preview);

  return (
    <div className="sm:col-span-2">
      <label className="block text-sm font-medium text-gray-400 mb-1">Picture</label>
      <div className="flex items-center gap-4">
        {hasPreview ? (
          <img
            src={preview}
            alt=""
            className="w-16 h-16 rounded-lg object-cover border border-gray-700"
          />
        ) : (
          <div className="w-16 h-16 rounded-lg bg-gray-700 flex items-center justify-center text-2xl">
            📦
          </div>
        )}
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="px-3 py-1.5 text-sm rounded-lg border border-gray-600 text-gray-300 hover:text-gray-100 hover:bg-gray-700"
          >
            🖼 Choose file
          </button>
          <button
            type="button"
            onClick={() => cameraInputRef.current?.click()}
            className="px-3 py-1.5 text-sm rounded-lg border border-gray-600 text-gray-300 hover:text-gray-100 hover:bg-gray-700"
          >
            📷 Take photo
          </button>
          {hasPreview && (
            <button
              type="button"
              onClick={onRemove}
              className="px-3 py-1.5 text-sm rounded-lg border border-gray-600 text-red-400 hover:text-red-300 hover:bg-gray-700"
            >
              ✕ Remove
            </button>
          )}
        </div>
      </div>
      {picError && <p className="text-xs text-red-400 mt-1">{picError}</p>}
      <input
        ref={fileInputRef}
        type="file"
        accept="image/*"
        className="hidden"
        onChange={onPick}
      />
      <input
        ref={cameraInputRef}
        type="file"
        accept="image/*"
        capture="environment"
        className="hidden"
        onChange={onPick}
      />
    </div>
  );
}

/* ── Product form (shared by create & edit) ─────────────────────────────── */

function ProductForm({ form, setForm, groups, locations, units, products }) {
  const field = (key, val) => setForm((f) => ({ ...f, [key]: val }));

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
      {/* Picture */}
      <PictureField form={form} setForm={setForm} />

      {/* Name */}
      <div className="sm:col-span-2">
        <label className="block text-sm font-medium text-gray-400 mb-1">Name *</label>
        <input
          className="w-full bg-gray-700 border border-gray-600 text-gray-100 placeholder-gray-500 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
          value={form.name}
          onChange={(e) => field('name', e.target.value)}
          placeholder="Product name"
        />
      </div>

      {/* Description */}
      <div className="sm:col-span-2">
        <label className="block text-sm font-medium text-gray-400 mb-1">Description</label>
        <textarea
          className="w-full bg-gray-700 border border-gray-600 text-gray-100 placeholder-gray-500 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
          rows={2}
          value={form.description ?? ''}
          onChange={(e) => field('description', e.target.value)}
          placeholder="Optional description"
        />
      </div>

      {/* Kind */}
      <div>
        <label className="block text-sm font-medium text-gray-400 mb-1">Kind</label>
        <select
          className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
          value={form.kind ?? 'sku'}
          onChange={(e) => field('kind', e.target.value)}
        >
          <option value="sku">Product you buy (SKU)</option>
          <option value="concept">Concept / category (e.g. Vehnäjauho)</option>
        </select>
      </div>

      {/* Parent product — only concepts can have sub-products */}
      <div>
        <label className="block text-sm font-medium text-gray-400 mb-1">Parent concept</label>
        <select
          className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
          value={form.parent_id ?? ''}
          onChange={(e) => field('parent_id', e.target.value ? Number(e.target.value) : null)}
        >
          <option value="">— no parent —</option>
          {products
            .filter((p) => p.kind === 'concept' || p.id === form.parent_id)
            .map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
        </select>
      </div>

      {/* Group */}
      <div>
        <label className="block text-sm font-medium text-gray-400 mb-1">Group</label>
        <select
          className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
          value={form.product_group_id ?? ''}
          onChange={(e) => field('product_group_id', e.target.value ? Number(e.target.value) : null)}
        >
          <option value="">— no group —</option>
          {groups.map((g) => (
            <option key={g.id} value={g.id}>{g.name}</option>
          ))}
        </select>
      </div>

      {/* Location */}
      <div>
        <label className="block text-sm font-medium text-gray-400 mb-1">Location</label>
        <select
          className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
          value={form.location_id ?? ''}
          onChange={(e) => field('location_id', e.target.value ? Number(e.target.value) : null)}
        >
          <option value="">— no location —</option>
          {locations.map((l) => (
            <option key={l.id} value={l.id}>{l.name}</option>
          ))}
        </select>
      </div>

      {/* Unit */}
      <div>
        <label className="block text-sm font-medium text-gray-400 mb-1">Unit</label>
        <select
          className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
          value={form.unit_id ?? ''}
          onChange={(e) => field('unit_id', e.target.value ? Number(e.target.value) : null)}
        >
          <option value="">— no unit —</option>
          {units.map((u) => (
            <option key={u.id} value={u.id}>
              {u.name}{u.abbreviation ? ` (${u.abbreviation})` : ''}
            </option>
          ))}
        </select>
      </div>

      {/* Best before days */}
      <div>
        <label className="block text-sm font-medium text-gray-400 mb-1">Best Before (days)</label>
        <input
          type="number"
          min={0}
          className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
          value={form.default_best_before_days ?? ''}
          placeholder="Filled in by AI"
          onChange={(e) => field('default_best_before_days', e.target.value === '' ? '' : Number(e.target.value))}
        />
      </div>

      {/* Min stock */}
      <div>
        <label className="block text-sm font-medium text-gray-400 mb-1">Min Stock</label>
        <input
          type="number"
          min={0}
          step="any"
          className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
          value={form.min_stock_amount ?? 0}
          onChange={(e) => field('min_stock_amount', Number(e.target.value))}
        />
      </div>

      {/* Unit price (EUR) — used for monetary waste tracking */}
      <div>
        <label className="block text-sm font-medium text-gray-400 mb-1">Unit price (€)</label>
        <input
          type="number"
          min={0}
          step="0.01"
          placeholder="Optional — per-unit price in euros"
          className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-brand-orange focus:outline-none"
          value={form.unit_price ?? ''}
          onChange={(e) => field('unit_price', e.target.value === '' ? null : Number(e.target.value))}
        />
      </div>

      {/* Active flag — only present when editing an existing product */}
      {'active' in form && (
        <div className="flex items-end pb-2">
          <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={form.active}
              onChange={(e) => field('active', e.target.checked)}
              className="rounded border-gray-600 text-emerald-600 focus:ring-emerald-500 bg-gray-700"
            />
            Active
          </label>
        </div>
      )}

      <div className="flex items-end pb-2">
        <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={Boolean(form.staple)}
            onChange={(e) => field('staple', e.target.checked)}
            className="rounded border-gray-600 text-emerald-600 focus:ring-emerald-500 bg-gray-700"
          />
          Perustarvike (aina saatavilla)
        </label>
      </div>

      {/* Quantity facts — what makes "3,5 dl" comparable with "1 × 2 kg bag" */}
      <div className="sm:col-span-2 border-t border-gray-700 pt-3">
        <p className="text-xs text-gray-500 mb-2">
          Quantity facts. Leave empty to let Storage fill them from the name or the parent concept.
        </p>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {form.kind !== 'concept' && (
            <>
              <div>
                <label className="block text-xs font-medium text-gray-400 mb-1">Content per package</label>
                <input
                  type="number" min={0} step="any"
                  className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
                  value={form.content_amount ?? ''}
                  onChange={(e) => field('content_amount', numOrNull(e.target.value))}
                  placeholder="e.g. 2"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-400 mb-1">Content unit</label>
                <select
                  className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
                  value={form.content_unit_id ?? ''}
                  onChange={(e) => field('content_unit_id', e.target.value ? Number(e.target.value) : null)}
                >
                  <option value="">—</option>
                  {units
                    .filter((u) => ['mass', 'volume', 'count'].includes(u.dimension))
                    .map((u) => (
                      <option key={u.id} value={u.id}>{u.abbreviation}</option>
                    ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-400 mb-1">Pieces per package</label>
                <input
                  type="number" min={0} step="any"
                  className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
                  value={form.pack_count ?? ''}
                  onChange={(e) => field('pack_count', numOrNull(e.target.value))}
                  placeholder="e.g. 10 eggs"
                />
              </div>
            </>
          )}
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Density (g/ml)</label>
            <input
              type="number" min={0} step="any"
              className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
              value={form.density_g_ml ?? ''}
              onChange={(e) => field('density_g_ml', numOrNull(e.target.value))}
              placeholder="flour 0.6"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1">Piece weight (g)</label>
            <input
              type="number" min={0} step="any"
              className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
              value={form.piece_weight_g ?? ''}
              onChange={(e) => field('piece_weight_g', numOrNull(e.target.value))}
              placeholder="egg 60"
            />
          </div>
        </div>
      </div>
    </div>
  );
}

/* ── Create modal ───────────────────────────────────────────────────────── */

function CreateModal({ onClose, onCreated, groups, locations, units, products }) {
  const [form, setForm] = useState({ ...EMPTY_FORM });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const handleSave = async () => {
    if (!form.name.trim()) return;
    setSaving(true);
    setError('');
    let uploaded = null;
    try {
      const { picture_filename, uploaded: up } = await resolvePictureForSave(form);
      uploaded = up;
      const { pictureFile, ...payload } = form;
      // Left empty: Storage's placeholder, which the AI then fills in.
      if (payload.default_best_before_days === '') delete payload.default_best_before_days;
      await createProduct({ ...payload, picture_filename });
      onCreated();
      onClose();
    } catch (err) {
      console.error('Create product failed', err);
      if (uploaded) deleteProductImage(uploaded).catch(() => {});
      setError(errorText(err, 'Could not save the product. Please try again.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal onClose={onClose}>
      <div className="p-6">
        <h2 className="text-lg font-semibold text-gray-100 mb-4">➕ New Product</h2>
        <ProductForm
          form={form}
          setForm={setForm}
          groups={groups}
          locations={locations}
          units={units}
          products={products}
        />
        {error && <p className="text-sm text-red-400 mt-4">{error}</p>}
        <div className="flex justify-end gap-3 mt-6">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm rounded-lg border border-gray-600 text-gray-400 hover:text-gray-200 hover:bg-gray-700"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={saving || !form.name.trim()}
            className="px-4 py-2 text-sm rounded-xl bg-emerald-600 text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            {saving ? 'Saving…' : 'Create Product'}
          </button>
        </div>
      </div>
    </Modal>
  );
}

/* ── Barcode section inside detail panel ────────────────────────────────── */

function BarcodeSection({ barcodes, productId, units, onChanged }) {
  const [newBarcode, setNewBarcode] = useState('');
  const [packSize, setPackSize] = useState(1);
  const [packUnitId, setPackUnitId] = useState('');
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState('');

  const handleAdd = async () => {
    if (!newBarcode.trim()) return;
    setError('');
    setAdding(true);
    try {
      await createBarcode({
        barcode: newBarcode.trim(),
        product_id: productId,
        pack_size: packSize,
        pack_unit_id: packUnitId ? Number(packUnitId) : null,
      });
      setNewBarcode('');
      setPackSize(1);
      setPackUnitId('');
      onChanged();
    } catch (err) {
      console.error('Add barcode failed', err);
      setError(err?.response?.data?.detail || err.message || 'Add barcode failed');
    } finally {
      setAdding(false);
    }
  };

  const handleDelete = async (id) => {
    setError('');
    try {
      await deleteBarcode(id);
      onChanged();
    } catch (err) {
      console.error('Delete barcode failed', err);
      setError(err?.response?.data?.detail || err.message || 'Delete barcode failed');
    }
  };

  return (
    <div>
      <h4 className="text-sm font-semibold text-gray-400 mb-2">Barcodes</h4>
      {barcodes.length > 0 ? (
        <ul className="space-y-1 mb-3">
          {barcodes.map((bc) => {
            const packUnit = bc.pack_unit_id ? lookup(units, bc.pack_unit_id) : null;
            return (
              <li key={bc.id} className="flex items-center justify-between bg-gray-700/50 rounded px-3 py-1.5 text-sm">
                <span className="font-mono text-gray-100">{bc.barcode}</span>
                <span className="text-gray-500 text-xs mx-2">
                  {bc.pack_size > 1 && `${bc.pack_size}×`}
                  {packUnit ? packUnit.abbreviation || packUnit.name : ''}
                </span>
                <button
                  onClick={() => handleDelete(bc.id)}
                  className="text-red-400 hover:text-red-600 text-xs"
                  title="Delete"
                >
                  🗑️
                </button>
              </li>
            );
          })}
        </ul>
      ) : (
        <p className="text-xs text-gray-400 mb-3">No barcodes</p>
      )}

      {error && <p className="text-red-400 text-xs mb-2">{error}</p>}

      {/* Add form */}
      <div className="flex gap-2 items-end flex-wrap">
        <div className="flex-1 min-w-[140px]">
          <label className="block text-xs text-gray-500 mb-0.5">Barcode</label>
          <input
            className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded px-2 py-1 text-sm"
            value={newBarcode}
            onChange={(e) => setNewBarcode(e.target.value)}
            placeholder="Barcode"
          />
        </div>
        <div className="w-20">
          <label className="block text-xs text-gray-500 mb-0.5">Pack Size</label>
          <input
            type="number"
            min={1}
            className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded px-2 py-1 text-sm"
            value={packSize}
            onChange={(e) => setPackSize(Number(e.target.value))}
          />
        </div>
        <div className="w-28">
          <label className="block text-xs text-gray-500 mb-0.5">Unit</label>
          <select
            className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded px-2 py-1 text-sm"
            value={packUnitId}
            onChange={(e) => setPackUnitId(e.target.value)}
          >
            <option value="">—</option>
            {units.map((u) => (
              <option key={u.id} value={u.id}>
                {u.abbreviation || u.name}
              </option>
            ))}
          </select>
        </div>
        <button
          onClick={handleAdd}
          disabled={adding || !newBarcode.trim()}
          className="px-3 py-1 text-sm rounded bg-emerald-600 text-white hover:bg-emerald-700 disabled:opacity-50"
        >
          Add
        </button>
      </div>
    </div>
  );
}

/* ── Stores section inside detail panel ─────────────────────────────────── */

function StoresSection({ stores, productId, onChanged }) {
  const [registry, setRegistry] = useState([]);
  const [selectedId, setSelectedId] = useState('');
  const [newName, setNewName] = useState('');
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    getStores()
      .then(({ data }) => setRegistry(data))
      .catch((err) => console.error('Load stores failed', err));
  }, []);

  const mappedIds = new Set(stores.map((s) => s.store_id));
  const unmapped = registry.filter((s) => !mappedIds.has(s.id));

  const handleAdd = async () => {
    const name = newName.trim();
    if (!name && !selectedId) return;
    setAdding(true);
    setError('');
    try {
      await addProductStore(productId, name ? { name } : { store_id: selectedId });
      setSelectedId('');
      setNewName('');
      onChanged();
    } catch (err) {
      console.error('Add store failed', err);
      setError(err.response?.data?.detail ?? 'Add store failed');
    } finally {
      setAdding(false);
    }
  };

  const handleRemove = async (storeId) => {
    try {
      await removeProductStore(productId, storeId);
      onChanged();
    } catch (err) {
      console.error('Remove store failed', err);
    }
  };

  const handleToggle = async (s) => {
    try {
      await addProductStore(productId, {
        store_id: s.store_id,
        available: !s.available,
      });
      onChanged();
    } catch (err) {
      console.error('Toggle store availability failed', err);
    }
  };

  return (
    <div>
      <h4 className="text-sm font-semibold text-gray-400 mb-2">Stores</h4>
      {stores.length > 0 ? (
        <ul className="space-y-1 mb-3">
          {stores.map((s) => (
            <li
              key={s.store_id}
              className="flex items-center gap-2 bg-gray-700/50 rounded px-3 py-1.5 text-sm"
            >
              <button
                onClick={() => handleToggle(s)}
                className={`px-1.5 rounded text-xs cursor-pointer ${
                  s.available
                    ? 'bg-emerald-900/40 text-emerald-300 hover:bg-emerald-900/70'
                    : 'bg-gray-800 text-gray-500 hover:bg-gray-600 hover:text-gray-300'
                }`}
                title={s.available
                  ? 'Carries — click to mark not carried'
                  : 'Not carried — click to mark as carried'}
              >
                {s.available ? '✓' : '✕'}
              </button>
              <span className="text-gray-100 flex-1 truncate">{s.name}</span>
              {s.price != null && (
                <span className="text-gray-300 text-xs">
                  {s.price.toFixed(2)} {s.price_currency === 'EUR' ? '€' : s.price_currency}
                </span>
              )}
              <span className="text-gray-500 text-xs">{s.checked_at?.slice(0, 10)}</span>
              {s.source === 'manual' && (
                <>
                  <span className="px-1.5 rounded text-xs bg-gray-700 text-gray-300">
                    manual
                  </span>
                  <button
                    onClick={() => handleRemove(s.store_id)}
                    className="text-red-400 hover:text-red-600 text-xs"
                    title="Remove"
                  >
                    🗑️
                  </button>
                </>
              )}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-xs text-gray-400 mb-3">No store data yet</p>
      )}

      {/* Add form: pick a known store, or type a new one (text wins) */}
      <div className="flex gap-2 items-end flex-wrap">
        <div className="flex-1 min-w-[140px]">
          <label className="block text-xs text-gray-500 mb-0.5">Known store</label>
          <select
            className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded px-2 py-1 text-sm"
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            disabled={!!newName.trim()}
          >
            <option value="">Select store…</option>
            {unmapped.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>
        <div className="flex-1 min-w-[140px]">
          <label className="block text-xs text-gray-500 mb-0.5">or new store name</label>
          <input
            className="w-full bg-gray-700 border border-gray-600 text-gray-100 rounded px-2 py-1 text-sm"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="e.g. Lidl Kivistö"
          />
        </div>
        <button
          onClick={handleAdd}
          disabled={adding || (!selectedId && !newName.trim())}
          className="px-3 py-1 text-sm rounded bg-emerald-600 text-white hover:bg-emerald-700 disabled:opacity-50"
        >
          Add
        </button>
      </div>
      {error && <p className="text-xs text-red-400 mt-2">{error}</p>}
    </div>
  );
}

/* ── Detail / edit panel ────────────────────────────────────────────────── */

function ProductHistorySection({ productId }) {
  const META = {
    purchase: { label: 'Purchase', emoji: '🛒', cls: 'text-emerald-400' },
    consume: { label: 'Consume', emoji: '🍴', cls: 'text-blue-400' },
    open: { label: 'Open', emoji: '📂', cls: 'text-purple-400' },
    transfer: { label: 'Transfer', emoji: '🔀', cls: 'text-yellow-400' },
    spoil: { label: 'Spoil', emoji: '🗑️', cls: 'text-red-400' },
  };
  const [events, setEvents] = useState(null);
  useEffect(() => {
    let cancelled = false;
    getProductHistory(productId, { limit: 25 })
      .then(({ data }) => { if (!cancelled) setEvents(data); })
      .catch(() => { if (!cancelled) setEvents([]); });
    return () => { cancelled = true; };
  }, [productId]);

  return (
    <div>
      <h4 className="text-sm font-semibold text-gray-400 mb-2">📜 Recent History</h4>
      {events === null ? (
        <p className="text-xs text-gray-500">Loading…</p>
      ) : events.length === 0 ? (
        <p className="text-xs text-gray-500">No history yet for this product.</p>
      ) : (
        <ul className="text-sm divide-y divide-gray-700">
          {events.map((e) => {
            const m = META[e.event_type] ?? { label: e.event_type, emoji: '•', cls: 'text-gray-400' };
            return (
              <li key={e.id} className="py-1.5 flex items-center gap-2">
                <span className={`text-xs font-medium ${m.cls}`}>
                  {m.emoji} {m.label}
                </span>
                <span className="text-gray-100 font-mono text-xs">{fmtQty(e.amount)}</span>
                <span className="text-gray-500 text-xs ml-auto">
                  {formatDateTime(e.created_at)}
                </span>
                {e.note && (
                  <span className="text-gray-500 text-xs italic">— {e.note}</span>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

function DetailPanel({ product, groups, locations, units, products, onClose, onSaved }) {
  const [detail, setDetail] = useState(null);
  const [form, setForm] = useState(null);
  const [loadedForm, setLoadedForm] = useState(null);
  const [saving, setSaving] = useState(false);
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    try {
      const { data } = await getProduct(product.id);
      setDetail(data);
      const loaded = {
        name: data.name,
        description: data.description ?? '',
        parent_id: data.parent_id,
        location_id: data.location_id,
        product_group_id: data.product_group_id,
        unit_id: data.unit_id,
        default_best_before_days: data.default_best_before_days ?? 0,
        min_stock_amount: data.min_stock_amount ?? 0,
        unit_price: data.unit_price ?? null,
        picture_filename: data.picture_filename ?? null,
        pictureFile: null,
        active: Boolean(data.active),
        staple: Boolean(data.staple),
        kind: data.kind ?? 'sku',
        content_amount: data.content_amount ?? null,
        content_unit_id: data.content_unit_id ?? null,
        pack_count: data.pack_count ?? null,
        density_g_ml: data.density_g_ml ?? null,
        piece_weight_g: data.piece_weight_g ?? null,
      };
      setForm(loaded);
      setLoadedForm(loaded);
    } catch (err) {
      console.error('Load product failed', err);
    }
  }, [product.id]);

  useEffect(() => { load(); }, [load]);

  const handleSave = async () => {
    setSaving(true);
    setError('');
    let uploaded = null;
    try {
      const { picture_filename, uploaded: up } = await resolvePictureForSave(form);
      uploaded = up;
      const { pictureFile, ...rest } = form;
      // Only what the person changed: an unchanged field sent back would
      // undo a value set meanwhile and mark the stale one as set by hand.
      const changes = Object.fromEntries(
        Object.entries(rest).filter(([k, v]) => JSON.stringify(v) !== JSON.stringify(loadedForm?.[k])),
      );
      if (changes.default_best_before_days === '') changes.default_best_before_days = null;
      if (picture_filename !== (detail.picture_filename ?? null)) changes.picture_filename = picture_filename;
      if (Object.keys(changes).length) await updateProduct(product.id, changes);
      // Product write succeeded — now safe to drop the replaced/removed old file.
      const original = detail.picture_filename;
      if (original && original !== picture_filename) {
        deleteProductImage(original).catch(() => {});
      }
      setEditing(false);
      onSaved();
      load();
    } catch (err) {
      console.error('Update product failed', err);
      if (uploaded) deleteProductImage(uploaded).catch(() => {});
      setError(errorText(err, 'Could not save changes. Please try again.'));
    } finally {
      setSaving(false);
    }
  };

  if (!detail || !form) {
    return (
      <tr>
        <td colSpan={8} className="px-4 py-6 text-center text-gray-400 text-sm">
          Loading…
        </td>
      </tr>
    );
  }

  const group = detail.product_group_id ? lookup(groups, detail.product_group_id) : null;
  const loc = detail.location_id ? lookup(locations, detail.location_id) : null;
  const unit = detail.unit_id ? lookup(units, detail.unit_id) : null;
  const parentProductOptions = products.filter((p) => p.id !== product.id);

  return (
    <tr>
      <td colSpan={8} className="px-0 py-0">
        <div className="bg-gray-700/30 border-t border-b border-gray-700 px-6 py-5">
          <div className="flex items-start justify-between mb-4">
            <div className="flex items-center gap-4">
              {detail.picture_filename ? (
                <img
                  src={productImageUrl(detail.picture_filename)}
                  alt={detail.name}
                  className="w-16 h-16 rounded-lg object-cover border border-gray-700"
                />
              ) : (
                <div className="w-16 h-16 rounded-lg bg-gray-700 flex items-center justify-center text-2xl">
                  📦
                </div>
              )}
              <div>
                <h3 className="font-semibold text-lg text-gray-100">
                  {detail.name}
                  {detail.kind === 'concept' && (
                    <span className="ml-2 align-middle text-xs font-medium px-2 py-0.5 rounded-lg bg-gray-700 text-gray-300">
                      Concept
                    </span>
                  )}
                  {!detail.active && (
                    <span className="ml-2 align-middle text-xs font-medium px-2 py-0.5 rounded-lg bg-amber-900/40 text-amber-300">
                      Inactive
                    </span>
                  )}
                </h3>
                {detail.description && (
                  <p className="text-sm text-gray-400">{detail.description}</p>
                )}
                <div className="flex gap-4 mt-1 text-xs text-gray-400">
                  {group && <span>Group: {group.name}</span>}
                  {loc && <span>Location: {loc.name}</span>}
                  {unit && <span>Unit: {unit.abbreviation || unit.name}</span>}
                </div>
              </div>
            </div>
            <button onClick={onClose} className="text-gray-400 hover:text-gray-200 text-xl">✕</button>
          </div>

          {/* Stock info */}
          <div className="flex gap-6 mb-4 text-sm text-gray-300">
            <span>
              In stock: <strong>{fmtQty(detail.stock_amount ?? 0)}</strong>
              {unit && ` ${unit.abbreviation || unit.name}`}
            </span>
            {detail.subtree_amount != null && (
              <span title="Stock of everything under this product, converted into its unit">
                Under this: <strong>{detail.subtree_approx ? '~' : ''}{fmtQty(detail.subtree_amount)}</strong>
                {unit && ` ${unit.abbreviation || unit.name}`}
              </span>
            )}
            {(detail.stock_opened ?? 0) > 0 && (
              <span>Opened: <strong>{detail.stock_opened}</strong></span>
            )}
            <span>Best before: <strong>{detail.default_best_before_days ?? 0}</strong> days</span>
            <span>Min: <strong>{detail.min_stock_amount ?? 0}</strong></span>
          </div>

          {/* Edit form */}
          {editing ? (
            <div className="bg-gray-800 rounded-lg p-4 mb-4 border border-gray-600">
              <ProductForm
                form={form}
                setForm={setForm}
                groups={groups}
                locations={locations}
                units={units}
                products={parentProductOptions}
              />
              {error && <p className="text-sm text-red-400 mt-3">{error}</p>}
              <div className="flex justify-end gap-3 mt-4">
                <button
                  onClick={() => { setError(''); setEditing(false); load(); }}
                  className="px-4 py-2 text-sm rounded-lg border border-gray-600 text-gray-400 hover:text-gray-200 hover:bg-gray-700"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSave}
                  disabled={saving || !form.name.trim()}
                  className="px-4 py-2 text-sm rounded-xl bg-emerald-600 text-white hover:bg-emerald-700 disabled:opacity-50"
                >
                  {saving ? 'Saving…' : 'Save'}
                </button>
              </div>
            </div>
          ) : (
            <button
              onClick={() => { setError(''); setEditing(true); }}
              className="text-sm text-emerald-400 hover:text-emerald-300 mb-4 inline-block"
            >
              ✏️ Edit details
            </button>
          )}

          {/* Barcodes */}
          <div className="bg-gray-800 rounded-lg p-4 mb-4 border border-gray-600">
            <BarcodeSection
              barcodes={detail.barcodes ?? []}
              productId={product.id}
              units={units}
              onChanged={load}
            />
          </div>

          {/* Stores */}
          <div className="bg-gray-800 rounded-lg p-4 mb-4 border border-gray-600">
            <StoresSection
              stores={detail.stores ?? []}
              productId={product.id}
              onChanged={load}
            />
          </div>

          {/* Aliases (concepts only) */}
          {detail.kind === 'concept' && <AliasesSection productId={product.id} />}

          {/* Merge */}
          <MergeSection product={detail} products={products} onMerged={() => { onSaved(); onClose(); }} />

          {/* History */}
          <div className="bg-gray-800 rounded-lg p-4 mb-4 border border-gray-600">
            <ProductHistorySection productId={product.id} />
          </div>

          {/* Children */}
          {detail.children && detail.children.length > 0 && (
            <div className="bg-gray-800 rounded-lg p-4 border border-gray-600">
              <h4 className="text-sm font-semibold text-gray-400 mb-2">
                Sub-products ({detail.children.length})
              </h4>
              <ul className="space-y-1">
                {detail.children.map((c) => (
                  <li key={c.id} className="flex items-center gap-2 text-sm text-gray-300 py-1">
                    <span className="text-gray-500">└</span>
                    {c.picture_filename ? (
                      <img
                        src={productImageUrl(c.picture_filename)}
                        alt={c.name}
                        className="w-6 h-6 rounded object-cover"
                      />
                    ) : (
                      <span className="text-base">📦</span>
                    )}
                    <span>{c.name}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </td>
    </tr>
  );
}

/* ── Aliases: spellings that bind to this concept ──────────────────────── */

function AliasesSection({ productId }) {
  const [aliases, setAliases] = useState([]);
  const [text, setText] = useState('');
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    try {
      const { data } = await getAliases(productId);
      setAliases(data);
    } catch (err) {
      console.error('Load aliases failed', err);
    }
  }, [productId]);

  useEffect(() => { load(); }, [load]);

  const handleAdd = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    setError('');
    try {
      await addAlias(productId, text.trim());
      setText('');
      load();
    } catch (err) {
      setError(err.response?.data?.detail || 'Adding the alias failed');
    }
  };

  const handleDelete = async (alias) => {
    const previous = aliases;
    setAliases(aliases.filter((a) => a.alias !== alias));
    try {
      await deleteAlias(productId, alias);
    } catch (err) {
      setAliases(previous);
      setError(err.response?.data?.detail || 'Removing the alias failed');
    }
  };

  return (
    <div className="bg-gray-800 rounded-lg p-4 mb-4 border border-gray-600">
      <h4 className="text-sm font-semibold text-gray-400 mb-1">Aliases</h4>
      <p className="text-xs text-gray-500 mb-2">
        Recipe imports and voice adds that use one of these words bind to this concept.
      </p>
      <div className="flex flex-wrap gap-2 mb-2">
        {aliases.length === 0 && <span className="text-xs text-gray-500">No aliases yet.</span>}
        {aliases.map((a) => (
          <span
            key={a.alias}
            title={`Source: ${a.source}`}
            className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-lg bg-gray-700 text-gray-200"
          >
            {a.alias}
            <button
              onClick={() => handleDelete(a.alias)}
              className="text-gray-400 hover:text-red-400"
              aria-label={`Remove ${a.alias}`}
            >
              ✕
            </button>
          </span>
        ))}
      </div>
      <form onSubmit={handleAdd} className="flex gap-2">
        <input
          className="flex-1 bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
          placeholder="Add a spelling, e.g. vetemjöl"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <button
          type="submit"
          disabled={!text.trim()}
          className="px-4 py-2 text-sm rounded-xl bg-brand-cobalt text-white hover:bg-brand-cobalt-400 disabled:opacity-50"
        >
          Add
        </button>
      </form>
      {error && <p className="text-sm text-red-400 mt-2">{error}</p>}
    </div>
  );
}

/* ── Merge into another product ─────────────────────────────────────────── */

function MergeSection({ product, products, onMerged }) {
  const [targetId, setTargetId] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [confirming, setConfirming] = useState(false);
  const candidates = products
    .filter((p) => p.id !== product.id && p.kind === product.kind)
    .sort((a, b) => a.name.localeCompare(b.name));

  const handleMerge = async () => {
    setConfirming(false);
    if (!targetId) return;
    setBusy(true);
    setError('');
    try {
      await mergeProduct(product.id, Number(targetId));
      onMerged();
    } catch (err) {
      setError(err.response?.data?.detail || 'Merge failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="bg-gray-800 rounded-lg p-4 mb-4 border border-gray-600">
      <h4 className="text-sm font-semibold text-gray-400 mb-1">Merge into another product</h4>
      <p className="text-xs text-gray-500 mb-2">
        Moves recipes, shopping rows, sub-products, stock and barcodes to the chosen product, then removes this one.
      </p>
      <div className="flex gap-2">
        <select
          className="flex-1 bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
          value={targetId}
          onChange={(e) => setTargetId(e.target.value)}
        >
          <option value="">— choose —</option>
          {candidates.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>
        <button
          onClick={() => setConfirming(true)}
          disabled={busy || !targetId}
          className="px-4 py-2 text-sm rounded-xl bg-brand-cobalt text-white hover:bg-brand-cobalt-400 disabled:opacity-50"
        >
          {busy ? 'Merging…' : 'Merge'}
        </button>
      </div>
      {error && <p className="text-sm text-red-400 mt-2">{error}</p>}
      {confirming && (
        <Confirm
          message={mergeConfirmMessage(product.name, candidates.find((p) => String(p.id) === targetId)?.name ?? '')}
          yesLabel="Merge"
          onYes={handleMerge}
          onNo={() => setConfirming(false)}
        />
      )}
    </div>
  );
}

/* ── Product image thumbnail ────────────────────────────────────────────── */

function Thumb({ filename }) {
  if (!filename) {
    return (
      <div className="w-10 h-10 rounded bg-gray-700 flex items-center justify-center text-lg shrink-0 text-gray-500">
        📦
      </div>
    );
  }
  return (
    <img
      src={productImageUrl(filename)}
      alt=""
      className="w-10 h-10 rounded object-cover shrink-0 border border-gray-700"
      loading="lazy"
    />
  );
}

/* ── Link proposal review queue ─────────────────────────────────────────── */

function LinkProposals({ onApplied }) {
  const [proposals, setProposals] = useState([]);
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    try {
      const { data } = await getLinkProposals();
      setProposals(data);
    } catch (err) {
      console.error('Load link proposals failed', err);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const act = async (id, fn) => {
    setBusy(id);
    setError(null);
    try {
      await fn(id);
      await load();
      onApplied?.();
    } catch (err) {
      console.error('Link proposal action failed', err);
      setError('Could not process the link. Please try again.');
    } finally {
      setBusy(null);
    }
  };

  if (proposals.length === 0) return null;
  return (
    <div className="bg-gray-800 rounded-xl p-4 mb-4">
      <h3 className="text-sm font-bold text-gray-300 mb-2">
        🔗 Suggested links
      </h3>
      {error && <p className="text-sm text-red-400 mb-2">{error}</p>}
      <ul className="space-y-2">
        {proposals.map((p) => (
          <li key={p.id} className="flex items-center gap-3 text-sm">
            <span className="flex-1 min-w-0 truncate text-gray-100">
              {p.product_name}
              <span className="text-gray-500"> → </span>
              <span className="text-gray-300">{p.proposed_parent_name}</span>
              {p.confidence !== 'high' && (
                <span className="ml-2 text-[10px] uppercase tracking-wide text-amber-300/80">
                  uncertain
                </span>
              )}
            </span>
            <button
              disabled={busy === p.id}
              onClick={() => act(p.id, acceptLinkProposal)}
              className="px-3 py-1 rounded-xl text-white text-xs font-semibold bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50"
            >
              Accept
            </button>
            <button
              disabled={busy === p.id}
              onClick={() => act(p.id, rejectLinkProposal)}
              className="px-3 py-1 rounded-xl text-gray-300 text-xs font-semibold bg-gray-700 hover:bg-gray-600 disabled:opacity-50"
            >
              Reject
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

/* ── Main component ─────────────────────────────────────────────────────── */

export default function Products() {
  /* ─ state ─ */
  const [products, setProducts] = useState([]);
  const [groups, setGroups] = useState([]);
  const [locations, setLocations] = useState([]);
  const [units, setUnits] = useState([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState('');
  const [filterGroup, setFilterGroup] = useState('');
  const [filterLocation, setFilterLocation] = useState('');
  const [topOnly, setTopOnly] = useState(false);
  const [showInactive, setShowInactive] = useState(false);
  const [filterKind, setFilterKind] = useState('');

  const [expandedId, setExpandedId] = useState(null);
  const [showCreate, setShowCreate] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(null);
  const [error, setError] = useState(null);

  /* ─ data loading ─ */
  const [allProducts, setAllProducts] = useState([]);

  const loadRef = useCallback(async () => {
    try {
      const [g, l, u, all] = await Promise.all([
        getProductGroups(),
        getLocations(),
        getUnits(),
        getProducts({ active_only: false }),
      ]);
      setGroups(g.data);
      setLocations(l.data);
      setUnits(u.data);
      setAllProducts(all.data);
    } catch (err) {
      console.error('Load reference data failed', err);
    }
  }, []);

  const loadProducts = useCallback(async () => {
    try {
      const params = {};
      if (filterGroup) params.group_id = filterGroup;
      if (showInactive) params.active_only = false;
      const { data } = await getProducts(params);
      setProducts(data);
      // Also refresh all-products for parent dropdown
      const all = await getProducts({ active_only: false });
      setAllProducts(all.data);
    } catch (err) {
      console.error('Load products failed', err);
    } finally {
      setLoading(false);
    }
  }, [filterGroup, showInactive]);

  useEffect(() => { loadRef(); }, [loadRef]);
  useEffect(() => { loadProducts(); }, [loadProducts]);

  /* ─ derived data ─ */
  const filtered = visibleProducts(products, { topOnly }).filter((p) => {
    if (search) {
      const q = search.toLowerCase();
      if (!p.name.toLowerCase().includes(q)) return false;
    }
    if (filterLocation && p.location_id !== Number(filterLocation)) return false;
    if (filterKind && (p.kind || 'sku') !== filterKind) return false;
    return true;
  });

  // Build parent → children map for tree display
  const childrenMap = {};
  for (const p of filtered) {
    if (p.parent_id) {
      (childrenMap[p.parent_id] ||= []).push(p);
    }
  }

  const topLevel = filtered.filter((p) => !p.parent_id);

  // Flatten into display rows, depth first: concept, variant, product…
  const displayRows = [];
  const shownIds = new Set();
  const walk = (p, depth) => {
    if (shownIds.has(p.id)) return; // also stops legacy parent cycles
    shownIds.add(p.id);
    displayRows.push({ ...p, indent: depth });
    for (const c of childrenMap[p.id] || []) walk(c, depth + 1);
  };
  for (const p of topLevel) walk(p, 0);
  // Products whose parent is filtered out still show, with their subtree
  for (const p of filtered) walk(p, 1);

  /* ─ handlers ─ */
  const handleDelete = async () => {
    if (!confirmDelete) return;
    try {
      await deleteProduct(confirmDelete.id);
      setConfirmDelete(null);
      setExpandedId(null);
      loadProducts();
    } catch (err) {
      console.error('Delete product failed', err);
      setConfirmDelete(null);
      setError(err.response?.data?.detail || 'Failed to delete product');
    }
  };

  const groupName = (id) => lookup(groups, id)?.name ?? '';
  const locName = (id) => lookup(locations, id)?.name ?? '';
  const unitAbbr = (id) => {
    const u = lookup(units, id);
    return u ? (u.abbreviation || u.name) : '';
  };

  /* ─ render ─ */
  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="animate-spin h-8 w-8 border-4 border-emerald-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Header bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <h2 className="text-xl font-bold text-gray-100">📦 Products</h2>
        <div className="flex items-center gap-3">
          <input
            type="text"
            placeholder="🔍 Search products…"
            className="bg-gray-800 border border-gray-700 text-gray-100 placeholder-gray-500 rounded-lg px-3 py-2 text-sm w-56 focus:ring-2 focus:ring-emerald-500 focus:outline-none"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button
            onClick={() => setShowCreate(true)}
            className="px-4 py-2 text-sm rounded-xl bg-brand-cobalt text-white hover:bg-brand-cobalt-600 whitespace-nowrap"
          >
            ➕ Add Product
          </button>
        </div>
      </div>

      {/* Filter row */}
      <div className="flex flex-wrap items-center gap-3">
        <select
          className="bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
          value={filterGroup}
          onChange={(e) => setFilterGroup(e.target.value)}
        >
          <option value="">All groups</option>
          {groups.map((g) => (
            <option key={g.id} value={g.id}>{g.name}</option>
          ))}
        </select>

        <select
          className="bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
          value={filterLocation}
          onChange={(e) => setFilterLocation(e.target.value)}
        >
          <option value="">All locations</option>
          {locations.map((l) => (
            <option key={l.id} value={l.id}>{l.name}</option>
          ))}
        </select>

        <select
          className="bg-gray-700 border border-gray-600 text-gray-100 rounded-lg px-3 py-2 text-sm"
          value={filterKind}
          onChange={(e) => setFilterKind(e.target.value)}
        >
          <option value="">Concepts and products</option>
          <option value="concept">Concepts only</option>
          <option value="sku">Products only</option>
        </select>

        <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={topOnly}
            onChange={(e) => setTopOnly(e.target.checked)}
            className="rounded border-gray-600 text-emerald-600 focus:ring-emerald-500 bg-gray-700"
          />
          Top-level only
        </label>

        <label className="flex items-center gap-2 text-sm text-gray-300 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={showInactive}
            onChange={(e) => setShowInactive(e.target.checked)}
            className="rounded border-gray-600 text-emerald-600 focus:ring-emerald-500 bg-gray-700"
          />
          Include inactive
        </label>

        <span className="text-xs text-gray-400 ml-auto">
          {filtered.length} products
        </span>
      </div>

      {/* Link proposal review queue */}
      <LinkProposals onApplied={loadProducts} />

      {/* Products table */}
      <div className="bg-gray-800 rounded-xl shadow overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-700/50 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">
                <th className="px-4 py-3 w-14">Image</th>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3 hidden md:table-cell">Group</th>
                <th className="px-4 py-3 hidden md:table-cell">Location</th>
                <th className="px-4 py-3 hidden sm:table-cell">Unit</th>
                <th className="px-4 py-3 text-right">Stock</th>
                <th className="px-4 py-3 text-right hidden lg:table-cell">Best Before</th>
                <th className="px-4 py-3 w-24 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-700">
              {displayRows.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-4 py-12 text-center text-gray-400">
                    No products
                  </td>
                </tr>
              )}
              {displayRows.map((p, idx) => (
                <ProductRow
                  key={p.id}
                  product={p}
                  idx={idx}
                  expandedId={expandedId}
                  setExpandedId={setExpandedId}
                  setConfirmDelete={setConfirmDelete}
                  groupName={groupName}
                  locName={locName}
                  unitAbbr={unitAbbr}
                  groups={groups}
                  locations={locations}
                  units={units}
                  products={allProducts}
                  onSaved={loadProducts}
                />
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create modal */}
      {showCreate && (
        <CreateModal
          onClose={() => setShowCreate(false)}
          onCreated={loadProducts}
          groups={groups}
          locations={locations}
          units={units}
          products={allProducts}
        />
      )}

      {/* Confirm delete */}
      {confirmDelete && (
        <Confirm
          message={deleteConfirmMessage(confirmDelete.name)}
          onYes={handleDelete}
          onNo={() => setConfirmDelete(null)}
        />
      )}

      {/* Error toast */}
      {error && (
        <div className="fixed bottom-4 right-4 z-50 bg-red-900/90 text-red-100 px-4 py-3 rounded-lg shadow-lg flex items-center gap-3 max-w-md">
          <span className="text-sm">{error}</span>
          <button onClick={() => setError(null)} className="text-red-300 hover:text-white font-bold">✕</button>
        </div>
      )}
    </div>
  );
}

/* ── Product table row (+ expandable detail) ────────────────────────────── */

function ProductRow({
  product: p,
  idx,
  expandedId,
  setExpandedId,
  setConfirmDelete,
  groupName,
  locName,
  unitAbbr,
  groups,
  locations,
  units,
  products,
  onSaved,
}) {
  const isExpanded = expandedId === p.id;
  const bgClass = idx % 2 === 0 ? 'bg-gray-800' : 'bg-gray-800/50';

  return (
    <>
      <tr
        className={`${bgClass} hover:bg-gray-700/50 transition-colors ${
          isExpanded ? 'bg-gray-700/30' : ''
        }`}
      >
        {/* Image */}
        <td className="px-4 py-2">
          <div style={{ paddingLeft: (p.indent || 0) * 24 }}>
            <Thumb filename={p.picture_filename} />
          </div>
        </td>

        {/* Name */}
        <td className="px-4 py-2">
          <button
            onClick={() => setExpandedId(isExpanded ? null : p.id)}
            className="text-left font-medium text-gray-100 hover:text-emerald-400 transition-colors"
          >
            {p.indent > 0 && <span className="text-gray-500 mr-1">└</span>}
            {p.name}
            {p.kind === 'concept' && (
              <span className="ml-2 align-middle text-xs font-medium px-1.5 py-0.5 rounded-lg bg-gray-700 text-gray-300">
                Concept
              </span>
            )}
          </button>
        </td>

        {/* Group */}
        <td className="px-4 py-2 text-gray-400 hidden md:table-cell">
          {groupName(p.product_group_id)}
        </td>

        {/* Location */}
        <td className="px-4 py-2 text-gray-400 hidden md:table-cell">
          {locName(p.location_id)}
        </td>

        {/* Unit */}
        <td className="px-4 py-2 text-gray-400 hidden sm:table-cell">
          {unitAbbr(p.unit_id)}
        </td>

        {/* Stock — total (own + children) for parents, so a category like
            "Punasipuli" surfaces stock held against its SKU children rather
            than showing '–' just because the parent row itself has no
            stock entries. Pure-leaf rows render their own stock as before. */}
        <td className="px-4 py-2 text-right font-medium text-gray-100">
          {(() => {
            if (p.subtree_amount != null) {
              if (!p.subtree_amount) return '–';
              return (
                <span title="Everything under this concept, converted into its unit">
                  {p.subtree_approx ? '~' : ''}{fmtQty(p.subtree_amount)} {unitAbbr(p.subtree_unit_id)}
                  <span className="text-gray-500 ml-0.5">↓</span>
                </span>
              );
            }
            const own = p.stock_amount ?? 0;
            return own === 0 ? '–' : fmtQty(own);
          })()}
        </td>

        {/* Best before (days) */}
        <td className="px-4 py-2 text-right text-gray-400 hidden lg:table-cell">
          {p.default_best_before_days ? `${p.default_best_before_days} days` : '–'}
        </td>

        {/* Actions */}
        <td className="px-4 py-2 text-right">
          <div className="flex items-center justify-end gap-1">
            <button
              onClick={() => setExpandedId(isExpanded ? null : p.id)}
              className="p-1.5 rounded hover:bg-emerald-500/20 text-emerald-400"
              title="Edit"
            >
              ✏️
            </button>
            <button
              onClick={(e) => { e.stopPropagation(); setConfirmDelete(p); }}
              className="p-1.5 rounded hover:bg-red-500/20 text-red-400"
              title="Delete"
            >
              🗑️
            </button>
          </div>
        </td>
      </tr>

      {/* Detail panel */}
      {isExpanded && (
        <DetailPanel
          product={p}
          groups={groups}
          locations={locations}
          units={units}
          products={products}
          onClose={() => setExpandedId(null)}
          onSaved={onSaved}
        />
      )}
    </>
  );
}
