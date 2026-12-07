import { useState, useEffect, useCallback } from 'react';
import {
  getProducts,
  getStock,
  getStockEntries,
  getRecipes,
  getShoppingList,
  getBarcodeQueue,
  getTopConsumed,
  getHistory,
} from '../api';
import { formatDateTime } from '../datetime';
import { fmtQty } from '../quantity.js';

function StatCard({ icon, label, value, accent = 'blue' }) {
  const colors = {
    blue: 'text-emerald-400 bg-emerald-500/20',
    green: 'text-green-400 bg-green-500/20',
    purple: 'text-purple-400 bg-purple-500/20',
    orange: 'text-orange-400 bg-orange-500/20',
  };
  return (
    <div className="bg-gray-800 rounded-lg shadow p-4 flex items-center gap-4">
      <div className={`text-2xl w-12 h-12 rounded-lg flex items-center justify-center ${colors[accent] ?? colors.blue}`}>
        {icon}
      </div>
      <div>
        <p className="text-sm text-gray-400">{label}</p>
        <p className="text-2xl font-bold text-gray-100">{value ?? '—'}</p>
      </div>
    </div>
  );
}

function daysUntil(dateStr) {
  if (!dateStr || dateStr === '2999-12-31') return Infinity;
  const target = new Date(dateStr + 'T00:00:00');
  const now = new Date();
  now.setHours(0, 0, 0, 0);
  return Math.ceil((target - now) / 86_400_000);
}

function daysSince(iso) {
  if (!iso) return null;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return null;
  return Math.floor((Date.now() - d.getTime()) / 86400000);
}

function formatDate(dateStr) {
  if (!dateStr || dateStr === '2999-12-31') return '—';
  const d = new Date(dateStr + 'T00:00:00');
  return d.toLocaleDateString('fi-FI');
}

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [lowStock, setLowStock] = useState([]);
  const [expiring, setExpiring] = useState([]);
  const [pendingBarcodes, setPendingBarcodes] = useState(0);
  const [topConsumed, setTopConsumed] = useState([]);
  const [recentPurchases, setRecentPurchases] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const [productsRes, stockRes, expiringRes, recipesRes, shoppingRes, barcodeRes,
             topConsumedRes, recentPurchasesRes] =
        await Promise.all([
          getProducts(),
          getStock(),
          getStockEntries({ expiring_within_days: 7 }).catch(() => ({ data: [] })),
          getRecipes(),
          getShoppingList(),
          getBarcodeQueue({ status: 'pending' }),
          getTopConsumed({ days: 30, limit: 5 }).catch(() => ({ data: [] })),
          getHistory({ event_type: 'purchase', limit: 5 }).catch(() => ({ data: [] })),
        ]);

      const products = productsRes.data;
      const stock = stockRes.data;
      const recipes = recipesRes.data;
      const shopping = shoppingRes.data;
      const barcodes = barcodeRes.data;

      // Stats
      const inStockCount = Array.isArray(stock)
        ? stock.filter((s) => s.amount > 0).length
        : 0;
      const pendingShoppingCount = Array.isArray(shopping)
        ? shopping.filter((s) => !s.done).length
        : 0;

      setStats({
        products: Array.isArray(products) ? products.length : 0,
        inStock: inStockCount,
        recipes: Array.isArray(recipes) ? recipes.length : 0,
        shopping: pendingShoppingCount,
      });

      // Low stock: amount < min_stock_amount where min_stock_amount > 0.
      // Note: /stock drops products with total_amount = 0 via HAVING, so we
      // join products against the stock map ourselves — otherwise completely
      // out-of-stock items (the worst case) would never appear here. A
      // concept's stock is what its products hold (subtree_amount, in the
      // concept's own unit), the same measure the shopping-list sync uses.
      const stockByProduct = new Map();
      if (Array.isArray(stock)) {
        for (const s of stock) stockByProduct.set(s.product_id, s);
      }
      if (Array.isArray(products)) {
        const low = products
          .filter((p) => p.active && p.min_stock_amount > 0)
          .map((p) => {
            const s = stockByProduct.get(p.id);
            return {
              product_id: p.id,
              product_name: p.name,
              amount: p.kind === 'concept' && p.subtree_amount != null
                ? p.subtree_amount
                : (s ? s.amount : 0),
              min_stock_amount: p.min_stock_amount,
            };
          })
          .filter((row) => row.amount < row.min_stock_amount)
          .sort((a, b) => a.amount / a.min_stock_amount - b.amount / b.min_stock_amount);
        setLowStock(low);
      }

      // Expiring soon: per-lot entries whose best_before_date is on or before
      // today+7. Backend filter already includes already-expired lots since they
      // are more urgent than upcoming ones.
      const expiringEntries = Array.isArray(expiringRes.data) ? expiringRes.data : [];
      const soon = expiringEntries
        .map((e) => ({ ...e, _bbd: e.best_before_date, _days: daysUntil(e.best_before_date) }))
        .sort((a, b) => a._days - b._days);
      setExpiring(soon);

      setPendingBarcodes(Array.isArray(barcodes) ? barcodes.length : 0);
      setTopConsumed(Array.isArray(topConsumedRes.data) ? topConsumedRes.data : []);
      setRecentPurchases(Array.isArray(recentPurchasesRes.data) ? recentPurchasesRes.data : []);
    } catch (err) {
      console.error('Dashboard fetch error:', err);
      setError('Failed to load data.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="text-center">
          <div className="animate-spin h-8 w-8 border-4 border-emerald-500 border-t-transparent rounded-full mx-auto mb-3" />
          <p className="text-gray-500">Loading...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-gray-800 border border-red-500/30 rounded-lg p-4 text-red-400 text-center">
        <p>{error}</p>
        <button
          onClick={fetchData}
          className="mt-2 px-4 py-1.5 bg-red-600 text-white rounded hover:bg-red-700 text-sm"
        >
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Stats cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon="📦" label="Products" value={stats?.products} accent="blue" />
        <StatCard icon="🏪" label="In Stock" value={stats?.inStock} accent="green" />
        <StatCard icon="🍽️" label="Recipes" value={stats?.recipes} accent="purple" />
        <StatCard
          icon="🛒"
          label="Shopping List"
          value={stats?.shopping}
          accent="orange"
        />
      </div>

      {/* Pending barcodes badge */}
      {pendingBarcodes > 0 && (
        <div className="bg-emerald-500/20 border border-emerald-500/30 rounded-lg p-4 flex items-center gap-3">
          <span className="text-xl">📱</span>
          <div className="flex-1">
            <p className="font-medium text-emerald-400">Pending Barcodes</p>
            <p className="text-sm text-emerald-400/70">
              {pendingBarcodes} barcodes awaiting identification
            </p>
          </div>
          <span className="bg-emerald-600 text-white text-sm font-bold px-2.5 py-0.5 rounded-full">
            {pendingBarcodes}
          </span>
        </div>
      )}

      {/* Low stock alerts */}
      <section>
        <h2 className="text-lg font-semibold text-gray-100 mb-3">
          ⚠️ Low Stock Alerts
        </h2>
        {lowStock.length === 0 ? (
          <div className="bg-emerald-500/20 border border-emerald-500/30 rounded-lg p-4 text-emerald-400 text-sm">
            All products are sufficiently stocked 👍
          </div>
        ) : (
          <div className="bg-gray-800 rounded-lg shadow overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-800/50 text-gray-400 text-xs uppercase">
                <tr>
                  <th className="text-left px-4 py-2 font-medium">Product</th>
                  <th className="text-right px-4 py-2 font-medium">Amount</th>
                  <th className="text-right px-4 py-2 font-medium">Minimum</th>
                  <th className="text-right px-4 py-2 font-medium">Deficit</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-700">
                {lowStock.map((item) => {
                  const deficit = item.min_stock_amount - item.amount;
                  const critical = item.amount === 0;
                  return (
                    <tr
                      key={item.product_id}
                      className={critical ? 'bg-red-500/10' : 'bg-orange-500/10'}
                    >
                      <td className="px-4 py-2 font-medium text-gray-100">
                        {item.product_name ?? `#${item.product_id}`}
                      </td>
                      <td className={`px-4 py-2 text-right font-bold ${critical ? 'text-red-400' : 'text-orange-400'}`}>
                        {fmtQty(item.amount)}
                      </td>
                      <td className="px-4 py-2 text-right text-gray-400">
                        {item.min_stock_amount}
                      </td>
                      <td className="px-4 py-2 text-right">
                        <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-bold ${critical ? 'bg-red-500/20 text-red-400' : 'bg-orange-500/20 text-orange-400'}`}>
                          −{fmtQty(deficit)}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Expiring soon */}
      <section>
        <h2 className="text-lg font-semibold text-gray-100 mb-3">
          🕐 Expiring or expired
        </h2>
        {expiring.length === 0 ? (
          <div className="bg-emerald-500/20 border border-emerald-500/30 rounded-lg p-4 text-emerald-400 text-sm">
            Nothing expired or expiring within the next 7 days 👍
          </div>
        ) : (
          <div className="bg-gray-800 rounded-lg shadow overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-800/50 text-gray-400 text-xs uppercase">
                <tr>
                  <th className="text-left px-4 py-2 font-medium">Product</th>
                  <th className="text-right px-4 py-2 font-medium">Best Before</th>
                  <th className="text-right px-4 py-2 font-medium">Days Left</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-700">
                {expiring.map((item) => {
                  const expired = item._days < 0;
                  return (
                    <tr
                      key={`${item.product_id}-${item._bbd}`}
                      className={expired ? 'bg-red-500/10' : 'bg-yellow-500/10'}
                    >
                      <td className="px-4 py-2 font-medium text-gray-100">
                        <div>{item.product_name ?? `#${item.product_id}`}</div>
                        {(() => {
                          const ago = daysSince(item.purchased_date);
                          return ago !== null && ago > 0
                            ? <div className="text-xs text-gray-500">scanned {ago}d ago</div>
                            : null;
                        })()}
                      </td>
                      <td className="px-4 py-2 text-right text-gray-400">
                        {formatDate(item._bbd)}
                      </td>
                      <td className="px-4 py-2 text-right">
                        <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-bold ${expired ? 'bg-red-500/20 text-red-400' : 'bg-yellow-500/20 text-yellow-400'}`}>
                          {expired ? `Expired ${Math.abs(item._days)}d ago` : item._days === 0 ? 'Today' : `${item._days}d`}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Top consumed (30d) */}
      <section>
        <h2 className="text-lg font-semibold text-gray-100 mb-3">
          🍴 Top Consumed (30d)
        </h2>
        {topConsumed.length === 0 ? (
          <div className="bg-gray-800 rounded-lg p-4 text-gray-500 text-sm">
            No consume events in the last 30 days.
          </div>
        ) : (
          <div className="bg-gray-800 rounded-lg shadow overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-800/50 text-gray-400 text-xs uppercase">
                <tr>
                  <th className="text-left px-4 py-2 font-medium">Product</th>
                  <th className="text-right px-4 py-2 font-medium">Amount</th>
                  <th className="text-right px-4 py-2 font-medium">Events</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-700">
                {topConsumed.map((item) => {
                  const max = topConsumed[0]?.total_amount || 1;
                  const pct = Math.max(4, Math.round((item.total_amount / max) * 100));
                  return (
                    <tr key={item.product_id}>
                      <td className="px-4 py-2 text-gray-100">
                        <div className="font-medium">{item.product_name}</div>
                        <div className="mt-1 h-1.5 rounded-full bg-gray-700 overflow-hidden">
                          <div
                            className="h-full bg-blue-500"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </td>
                      <td className="px-4 py-2 text-right text-gray-100 font-mono">
                        {item.total_amount}
                      </td>
                      <td className="px-4 py-2 text-right text-gray-400">
                        {item.event_count}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Recent purchases */}
      <section>
        <h2 className="text-lg font-semibold text-gray-100 mb-3">
          🛒 Recent Purchases
        </h2>
        {recentPurchases.length === 0 ? (
          <div className="bg-gray-800 rounded-lg p-4 text-gray-500 text-sm">
            No purchases recorded yet.
          </div>
        ) : (
          <div className="bg-gray-800 rounded-lg shadow overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-gray-800/50 text-gray-400 text-xs uppercase">
                <tr>
                  <th className="text-left px-4 py-2 font-medium">When</th>
                  <th className="text-left px-4 py-2 font-medium">Product</th>
                  <th className="text-right px-4 py-2 font-medium">Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-700">
                {recentPurchases.map((e) => (
                  <tr key={e.id}>
                    <td className="px-4 py-2 text-gray-400 whitespace-nowrap">
                      {formatDateTime(e.created_at)}
                    </td>
                    <td className="px-4 py-2 text-gray-100">{e.product_name}</td>
                    <td className="px-4 py-2 text-right text-gray-100 font-mono">{e.amount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
