'use client';

import { FormEvent, useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowLeft, PackagePlus, Pencil, RefreshCw, X } from 'lucide-react';
import { AppHeader } from '@/components/AppHeader';
import { SignIn } from '@/components/SignIn';
import { API_URL, useSession } from '@/lib/session';

type InventoryItem = { id: number; name: string; aliases: string[]; unit: string; price_paise: number; gst_percent: string; min_stock: string; available_qty: string; total_qty: string; is_low_stock: boolean };
type ExpiringBatch = { id: number; product_id: number; product_name: string; batch_no: string; qty: string; purchase_date: string; expiry_date: string | null };
type Movement = { id: number; product_id: number; product_name: string; delta: string; reason: string; ref_type: string | null; ref_id: string | null; created_at: string };

const money = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 });
const formatMoney = (paise: number) => money.format(paise / 100);

export default function InventoryPage() {
  const { token, user, ready } = useSession();
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [expiring, setExpiring] = useState<ExpiringBatch[]>([]);
  const [movements, setMovements] = useState<Movement[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [editor, setEditor] = useState<InventoryItem | null | false>(false);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState('');
  const [stockEditor, setStockEditor] = useState(false);
  const [stockSaving, setStockSaving] = useState(false);
  const [stockError, setStockError] = useState('');

  const load = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError('');
    try {
      const headers = { Authorization: `Bearer ${token}` };
      const [inventoryResponse, expiryResponse, movementResponse] = await Promise.all([
        fetch(`${API_URL}/inventory`, { headers, cache: 'no-store' }),
        fetch(`${API_URL}/inventory/expiring?days=7`, { headers, cache: 'no-store' }),
        fetch(`${API_URL}/inventory/movements?limit=20`, { headers, cache: 'no-store' }),
      ]);
      if ([inventoryResponse, expiryResponse, movementResponse].some((response) => !response.ok)) throw new Error('Could not load inventory. Check the API and your account permissions.');
      setItems(await inventoryResponse.json());
      setExpiring(await expiryResponse.json());
      setMovements(await movementResponse.json());
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not load inventory'); }
    finally { setLoading(false); }
  }, [token]);

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  async function saveProduct(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setSaving(true);
    setSaveError('');
    const form = new FormData(event.currentTarget);
    const body = {
      name: String(form.get('name')).trim(),
      aliases: String(form.get('aliases')).split(',').map((item) => item.trim()).filter(Boolean),
      unit: String(form.get('unit')).trim(),
      price_paise: Math.round(Number(form.get('price')) * 100),
      gst_percent: Number(form.get('gst')),
      min_stock: Number(form.get('min_stock')),
    };
    try {
      const response = await fetch(`${API_URL}/products${editor ? `/${editor.id}` : ''}`, { method: editor ? 'PATCH' : 'POST', headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail ?? 'Could not save product');
      setEditor(false);
      await load();
    } catch (reason) { setSaveError(reason instanceof Error ? reason.message : 'Could not save product'); }
    finally { setSaving(false); }
  }

  async function receiveStock(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setStockSaving(true); setStockError('');
    const form = new FormData(event.currentTarget);
    const expiry = String(form.get('expiry_date') ?? '');
    const body = { product_id: Number(form.get('product_id')), batch_no: String(form.get('batch_no')).trim(), quantity: String(form.get('quantity')), purchase_date: String(form.get('purchase_date')), expiry_date: expiry || null };
    try {
      const response = await fetch(`${API_URL}/inventory/receipts`, { method: 'POST', headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail ?? 'Could not receive stock');
      setStockEditor(false); await load();
    } catch (reason) { setStockError(reason instanceof Error ? reason.message : 'Could not receive stock'); }
    finally { setStockSaving(false); }
  }

  if (!ready) return <main className="grid min-h-screen place-items-center bg-canvas text-sm text-gray-500">Restoring your session…</main>;
  if (!token) return <SignIn/>;
  const owner = user?.role === 'OWNER';

  return <main className="min-h-screen bg-canvas px-4 py-5 text-[#17211c] sm:px-8"><div className="mx-auto max-w-content">
    <AppHeader/>
    <section className="mt-8 flex flex-col justify-between gap-5 sm:flex-row sm:items-end"><div><Link href="/" className="inline-flex items-center gap-2 text-sm text-gray-500 hover:text-black"><ArrowLeft size={15}/> Dashboard</Link><h1 className="mt-3 text-3xl font-medium tracking-[-0.04em] sm:text-4xl">Inventory</h1><p className="mt-2 text-gray-600">Enter products and received stock batches. Sales are deducted only after owner approval.</p></div><div className="flex flex-wrap gap-2"><button onClick={() => void load()} disabled={loading} className="inline-flex items-center gap-2 rounded-full border border-gray-200 bg-white px-4 py-3 text-sm hover:bg-gray-50 disabled:opacity-50"><RefreshCw size={15}/> Refresh</button>{owner && <><button onClick={() => { setSaveError(''); setEditor(null); }} className="inline-flex items-center gap-2 rounded-full border border-gray-200 bg-white px-4 py-3 text-sm"><PackagePlus size={16}/> Add product</button><button onClick={() => { setStockError(''); setStockEditor(value => !value); }} className="inline-flex items-center gap-2 rounded-full bg-forest px-5 py-3 text-sm text-white hover:bg-gray-800">Receive stock</button></>}</div></section>
    {error && <div role="alert" className="mt-5 rounded-2xl border border-red-100 bg-white p-4 text-sm text-red-700">{error} <button onClick={() => void load()} className="ml-2 font-medium underline">Retry</button></div>}
    {stockEditor && <section className="mt-5 rounded-2xl bg-white p-5 shadow-sm sm:p-6"><div className="flex items-center justify-between"><div><h2 className="text-lg font-medium">Receive a stock batch</h2><p className="mt-1 text-sm text-gray-500">Adds inventory with a batch number and optional expiry date.</p></div><button onClick={() => setStockEditor(false)} aria-label="Close stock receipt" className="rounded-full p-2 hover:bg-gray-100"><X size={18}/></button></div><form onSubmit={receiveStock} className="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-3"><label className="text-sm font-medium">Product<select name="product_id" required className="mt-2 w-full rounded-xl border bg-white px-3 py-2.5 font-normal"><option value="">Select product</option>{items.map(item => <option key={item.id} value={item.id}>{item.name} ({item.unit})</option>)}</select></label><label className="text-sm font-medium">Batch number<input name="batch_no" required maxLength={80} className="mt-2 w-full rounded-xl border px-3 py-2.5 font-normal"/></label><label className="text-sm font-medium">Quantity<input name="quantity" type="number" min="0.001" step="0.001" required className="mt-2 w-full rounded-xl border px-3 py-2.5 font-normal"/></label><label className="text-sm font-medium">Purchase date<input name="purchase_date" type="date" required defaultValue={new Date().toISOString().slice(0, 10)} className="mt-2 w-full rounded-xl border px-3 py-2.5 font-normal"/></label><label className="text-sm font-medium">Expiry date (optional)<input name="expiry_date" type="date" className="mt-2 w-full rounded-xl border px-3 py-2.5 font-normal"/></label><div className="flex items-end"><button disabled={stockSaving || items.length === 0} className="rounded-full bg-forest px-5 py-3 text-sm text-white disabled:opacity-50">{stockSaving ? 'Receiving…' : 'Save stock batch'}</button></div></form>{stockError && <p role="alert" className="mt-4 text-sm text-red-700">{stockError}</p>}</section>}
    {editor !== false && <section className="mt-5 rounded-2xl bg-white p-5 shadow-sm sm:p-6"><div className="flex items-center justify-between"><div><h2 className="text-lg font-medium">{editor ? 'Edit product' : 'Add product'}</h2><p className="mt-1 text-sm text-gray-500">Product setup does not adjust stock.</p></div><button onClick={() => setEditor(false)} aria-label="Close product editor" className="rounded-full p-2 hover:bg-gray-100"><X size={18}/></button></div>
      <form onSubmit={saveProduct} className="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{[["name","Name",editor?.name ?? "","text"],["aliases","Aliases (comma separated)",editor?.aliases.join(', ') ?? "","text"],["unit","Unit",editor?.unit ?? "kg","text"],["price","Retail price (INR)",editor ? String(editor.price_paise / 100) : "","number"],["gst","GST (%)",editor?.gst_percent ?? "5","number"],["min_stock","Minimum stock",editor?.min_stock ?? "0","number"]].map(([name,label,value,type]) => <label key={name} className="text-sm font-medium">{label}<input name={name} type={type} step={type === 'number' ? '0.01' : undefined} min={type === 'number' ? '0' : undefined} required={name !== 'aliases'} defaultValue={value} className="mt-2 w-full rounded-xl border border-gray-200 px-3 py-2.5 font-normal outline-none focus:border-saffron"/></label>)}
        <div className="sm:col-span-2 xl:col-span-3">{saveError && <p role="alert" className="mb-3 text-sm text-red-700">{saveError}</p>}<button disabled={saving} className="rounded-full bg-forest px-5 py-3 text-sm text-white disabled:opacity-50">{saving ? 'Saving…' : 'Save product'}</button></div>
      </form></section>}
    <section className="mt-5 rounded-2xl bg-white p-5 shadow-sm sm:p-6"><div className="flex items-center justify-between"><div><h2 className="text-lg font-medium tracking-[-0.03em]">Products and stock</h2><p className="mt-1 text-sm text-gray-500">{items.length} products · {items.filter((item) => item.is_low_stock).length} below minimum</p></div></div>
      {loading && items.length === 0 ? <p className="mt-5 text-sm text-gray-500">Loading inventory…</p> : items.length === 0 ? <p className="mt-5 rounded-xl bg-[#fafafa] p-5 text-sm text-gray-500">No products in this store yet.</p> : <div className="mt-5 overflow-x-auto"><table className="w-full min-w-[760px] text-left text-sm"><thead className="border-b border-gray-100 text-xs text-gray-500"><tr><th className="pb-3 font-medium">Product</th><th className="pb-3 font-medium">Available</th><th className="pb-3 font-medium">Total on hand</th><th className="pb-3 font-medium">Minimum</th><th className="pb-3 font-medium">Price</th><th className="pb-3 font-medium">Status</th>{owner && <th className="pb-3 font-medium">Edit</th>}</tr></thead><tbody className="divide-y divide-gray-100">{items.map((item) => <tr key={item.id}><td className="py-3 pr-4"><p className="font-medium">{item.name}</p><p className="mt-0.5 text-xs text-gray-500">{item.aliases.join(', ') || 'No aliases'} · GST {item.gst_percent}%</p></td><td className="py-3">{item.available_qty} {item.unit}</td><td className="py-3">{item.total_qty} {item.unit}</td><td className="py-3">{item.min_stock} {item.unit}</td><td className="py-3">{formatMoney(item.price_paise)}</td><td className="py-3"><span className={`rounded-full px-2.5 py-1 text-xs ${item.is_low_stock ? 'bg-[#fff1e2] text-[#8c4b0b]' : 'bg-green-50 text-green-700'}`}>{item.is_low_stock ? 'Low stock' : 'In stock'}</span></td>{owner && <td className="py-3"><button onClick={() => { setSaveError(''); setEditor(item); }} aria-label={`Edit ${item.name}`} className="rounded-full p-2 text-gray-500 hover:bg-gray-100 hover:text-black"><Pencil size={16}/></button></td>}</tr>)}</tbody></table></div>}
    </section>
    <section className="mt-5 grid gap-5 lg:grid-cols-2"><article className="rounded-2xl bg-white p-5 shadow-sm sm:p-6"><h2 className="text-lg font-medium">Expiring within 7 days</h2><p className="mt-1 text-sm text-gray-500">FEFO batches approaching expiry.</p>{expiring.length === 0 ? <p className="mt-4 text-sm text-gray-500">No batches expiring soon.</p> : <ul className="mt-4 divide-y divide-gray-100">{expiring.map((batch) => <li key={batch.id} className="flex justify-between gap-3 py-3 text-sm"><span><strong className="font-medium">{batch.product_name}</strong><span className="mt-1 block text-xs text-gray-500">Batch {batch.batch_no} · {batch.qty} units</span></span><span className="shrink-0 rounded-full bg-red-50 px-2.5 py-1 text-xs text-red-700">{batch.expiry_date}</span></li>)}</ul>}</article>
      <article className="rounded-2xl bg-white p-5 shadow-sm sm:p-6"><h2 className="text-lg font-medium">Stock movements</h2><p className="mt-1 text-sm text-gray-500">Recorded inventory changes.</p>{movements.length === 0 ? <p className="mt-4 text-sm text-gray-500">No stock movements recorded.</p> : <ul className="mt-4 divide-y divide-gray-100">{movements.map((movement) => <li key={movement.id} className="flex justify-between gap-3 py-3 text-sm"><span><strong className="font-medium">{movement.product_name}</strong><span className="mt-1 block text-xs text-gray-500">{movement.reason} · {new Date(movement.created_at).toLocaleString('en-IN')}</span></span><span className="shrink-0 font-medium">{movement.delta}</span></li>)}</ul>}</article></section>
    <footer className="px-1 py-8 text-xs text-gray-500">Inventory changes remain gated by owner approval workflows.</footer>
  </div></main>;
}
