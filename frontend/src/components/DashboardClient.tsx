'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { AlertTriangle, ArrowRight, Boxes, CalendarClock, IndianRupee, PackageCheck, RefreshCw } from 'lucide-react';
import { AppHeader } from '@/components/AppHeader';
import { SignIn } from '@/components/SignIn';
import { API_URL, useSession } from '@/lib/session';

type DashboardData = {
  summary: { sales_today_paise: number; active_products: number; low_stock_count: number; expiring_soon_count: number; inventory_value_paise: number; sales_7d_paise: number };
  weekly_sales: { date: string; total_paise: number }[];
  attention: { kind: 'low_stock' | 'expiring'; product_id: number; product_name: string; qty: string; unit: string; detail: string }[];
  recent_sales: { id: number; reference: string; product_name: string; qty: string; total_paise: number; sold_at: string }[];
  llm_status: string;
};

const money = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 });
const formatMoney = (paise: number) => money.format(paise / 100);

export function DashboardClient() {
  const { token, ready, user } = useSession();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [demoNotice, setDemoNotice] = useState('');
  const [resettingDemo, setResettingDemo] = useState(false);
  const load = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError('');
    try {
      const response = await fetch(`${API_URL}/dashboard`, { headers: { Authorization: `Bearer ${token}` }, cache: 'no-store' });
      if (!response.ok) throw new Error(response.status === 401 ? 'Your session expired. Sign in again.' : 'Could not load dashboard data. Check that the API and database are running.');
      setData(await response.json());
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not load dashboard data'); }
    finally { setLoading(false); }
  }, [token]);

  const copyCustomerLink = useCallback(async () => {
    if (!user?.store_slug) return;
    const link = `${window.location.origin}/shop/${user.store_slug}`;
    try {
      await navigator.clipboard.writeText(link);
      setDemoNotice('Customer shop link copied. Open it in a private window for the customer view.');
    } catch {
      setDemoNotice(`Customer shop link: ${link}`);
    }
  }, [user?.store_slug]);

  const resetDemo = useCallback(async () => {
    if (!token || !window.confirm('Restore the judge demo? This clears demo orders, approvals, sales, custom products, and inventory, then reloads the sample catalog and stock. Your owner account and sign-in stay unchanged.')) return;
    setResettingDemo(true);
    setDemoNotice('');
    setError('');
    try {
      const response = await fetch(`${API_URL}/demo/reset`, { method: 'POST', headers: { Authorization: `Bearer ${token}` } });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? 'Could not reset demo data');
      setDemoNotice(body.message ?? 'Demo data restored.');
      await load();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not reset demo data');
    } finally {
      setResettingDemo(false);
    }
  }, [token, load]);

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);
  if (!ready) return <LoadingScreen label="Restoring your sessionâ€¦"/>;
  if (!token) return <SignIn/>;

  const metrics = data ? [
    { label: 'Sales today', value: formatMoney(data.summary.sales_today_paise), note: 'Live sales records', icon: IndianRupee },
    { label: 'Inventory value', value: formatMoney(data.summary.inventory_value_paise), note: 'At current retail prices', icon: Boxes },
    { label: 'Low stock', value: String(data.summary.low_stock_count), note: 'At or below minimum', icon: AlertTriangle },
    { label: 'Expiring soon', value: String(data.summary.expiring_soon_count), note: 'Within 7 days', icon: CalendarClock },
  ] : [];

  return <main className="min-h-screen bg-canvas px-4 py-5 text-[#17211c] sm:px-8"><div className="mx-auto max-w-content">
    <AppHeader/>
    <section className="mt-8 flex flex-col justify-between gap-5 sm:flex-row sm:items-end"><div><p className="text-sm text-gray-500">{new Intl.DateTimeFormat('en-IN', { dateStyle: 'full' }).format(new Date())}</p><h1 className="mt-2 text-3xl font-medium tracking-[-0.04em] sm:text-4xl">Store dashboard</h1><p className="mt-2 text-gray-600">Current sales, inventory, and attention items from your store.</p></div><div className="flex gap-2"><button onClick={() => void load()} disabled={loading} className="inline-flex items-center gap-2 rounded-full border border-gray-200 bg-white px-4 py-3 text-sm transition-colors hover:bg-gray-50 disabled:opacity-50"><RefreshCw size={15} className={loading ? 'animate-spin' : ''}/> Refresh</button><Link href="/inventory" className="inline-flex items-center gap-2 rounded-full bg-forest px-5 py-3 text-sm text-white transition-colors hover:bg-gray-800">Open inventory <ArrowRight size={15}/></Link></div></section>
    {user?.store_slug === 'vyaparflow-demo' && <section className="mt-5 rounded-2xl border border-[#f2d6b9] bg-[#fff8f0] p-5 sm:flex sm:items-center sm:justify-between sm:gap-5"><div><div className="flex items-center gap-2"><span className="rounded-full bg-[#ffe8cf] px-3 py-1 text-xs font-semibold uppercase tracking-wide text-[#8c4b0b]">Judge demo mode</span><span className="text-xs text-[#8c4b0b]">Sample products and stock</span></div><h2 className="mt-3 text-lg font-medium">Ready to present VyaparFlow?</h2><p className="mt-1 max-w-2xl text-sm leading-6 text-gray-600">Open the customer shop in a private window, place a sample order, then review and approve it here. Restore the sample scenario before the next walkthrough.</p>{demoNotice && <p role="status" className="mt-3 break-all text-sm font-medium text-green-800">{demoNotice}</p>}</div><div className="mt-4 flex shrink-0 flex-wrap gap-2 sm:mt-0"><Link href={`/shop/${user.store_slug}`} target="_blank" className="rounded-full bg-forest px-4 py-3 text-sm font-medium text-white">Open customer shop</Link><button onClick={() => void copyCustomerLink()} className="rounded-full border border-gray-300 bg-white px-4 py-3 text-sm font-medium">Copy customer link</button><button onClick={() => void resetDemo()} disabled={resettingDemo} className="rounded-full border border-[#d7a16d] bg-white px-4 py-3 text-sm font-medium text-[#75400f] disabled:opacity-50">{resettingDemo ? 'Restoring…' : 'Restore demo data'}</button></div></section>}
    {data && <p className="mt-4 inline-flex rounded-full bg-[#fff1e2] px-3 py-1.5 text-xs font-medium text-[#8c4b0b]">{data.llm_status}</p>}
    {error && <div role="alert" className="mt-5 flex items-start justify-between gap-4 rounded-2xl border border-red-100 bg-white p-4 text-sm text-red-700"><span>{error}</span><button onClick={() => void load()} className="font-medium underline">Retry</button></div>}
    {loading && !data ? <div className="mt-6"><LoadingScreen label="Loading live store dataâ€¦"/></div> : data && <>
      <section className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{metrics.map(({ label, value, note, icon: Icon }) => <article key={label} className="rounded-2xl bg-white p-5 shadow-sm"><div className="flex items-center justify-between"><p className="text-sm text-gray-500">{label}</p><Icon size={18} className="text-gray-400"/></div><p className="mt-5 text-3xl font-medium tracking-[-0.04em]">{value}</p><p className="mt-2 text-xs text-gray-500">{note}</p></article>)}</section>
      <section className="mt-5 grid gap-5 lg:grid-cols-[1.35fr_0.65fr]">
        <article className="rounded-2xl bg-white p-6 shadow-sm"><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-lg font-medium tracking-[-0.03em]">Sales Â· last 7 days</h2><p className="mt-1 text-sm text-gray-500">{formatMoney(data.summary.sales_7d_paise)} recorded</p></div><span className="text-xs text-gray-500">Daily totals</span></div>
          {data.weekly_sales.every((item) => item.total_paise === 0) ? <p className="mt-8 rounded-xl bg-[#fafafa] p-5 text-sm text-gray-500">No sales recorded in the last 7 days.</p> : <div className="mt-5 h-64 w-full"><ResponsiveContainer width="100%" height="100%"><BarChart data={data.weekly_sales} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}><CartesianGrid stroke="#eeeeee" vertical={false}/><XAxis dataKey="date" tickFormatter={(value: string) => new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short' }).format(new Date(`${value}T00:00:00`))} tickLine={false} axisLine={false} fontSize={12}/><YAxis tickFormatter={(value: number) => `${Math.round(value / 100000)}`} tickLine={false} axisLine={false} fontSize={12}/><Tooltip formatter={(value) => formatMoney(Number(value))} labelFormatter={(value) => new Date(`${value}T00:00:00`).toLocaleDateString('en-IN')}/><Bar dataKey="total_paise" name="Sales" fill="#FF8A1F" radius={[7, 7, 0, 0]} isAnimationActive={false}/></BarChart></ResponsiveContainer></div>}
        </article>
        <article className="rounded-2xl bg-forest p-6 text-white"><p className="text-sm text-white/60">Inventory snapshot</p><h2 className="mt-2 text-2xl font-medium tracking-[-0.04em]">{data.summary.active_products} products</h2><p className="mt-3 text-sm leading-6 text-white/70">Stock alerts use unexpired batches. Expired batches are excluded from available quantities.</p><Link href="/inventory" className="mt-6 inline-flex items-center gap-2 rounded-full bg-white px-4 py-2.5 text-sm font-medium text-forest transition-colors hover:bg-gray-100">Review inventory <ArrowRight size={15}/></Link></article>
      </section>
      <section className="mt-5 grid gap-5 lg:grid-cols-2">
        <article className="rounded-2xl bg-white p-6 shadow-sm"><div className="flex items-center justify-between"><div><h2 className="text-lg font-medium tracking-[-0.03em]">Needs attention</h2><p className="mt-1 text-sm text-gray-500">Low stock and expiry alerts from current batches.</p></div><span className="rounded-full bg-[#f5f5f5] px-3 py-1 text-xs">{data.attention.length}</span></div>
          {data.attention.length === 0 ? <p className="mt-5 rounded-xl bg-[#fafafa] p-4 text-sm text-gray-500">Nothing needs attention right now.</p> : <div className="mt-4 divide-y divide-gray-100">{data.attention.map((item) => <div key={`${item.kind}-${item.product_id}-${item.detail}`} className="flex items-center justify-between gap-4 py-3"><div className="flex items-center gap-3"><span className="grid h-9 w-9 place-items-center rounded-xl bg-[#f6f6f6]"><PackageCheck size={17} className="text-gray-600"/></span><div><p className="text-sm font-medium">{item.product_name}</p><p className="mt-0.5 text-xs text-gray-500">{item.detail}</p></div></div><span className={`shrink-0 rounded-full px-2.5 py-1 text-xs ${item.kind === 'expiring' ? 'bg-red-50 text-red-700' : 'bg-[#fff1e2] text-[#8c4b0b]'}`}>{item.kind === 'expiring' ? 'Expiring' : `${item.qty} ${item.unit} left`}</span></div>)}</div>}
        </article>
        <article className="rounded-2xl bg-white p-6 shadow-sm"><div className="flex items-center justify-between"><div><h2 className="text-lg font-medium tracking-[-0.03em]">Recent sales</h2><p className="mt-1 text-sm text-gray-500">Latest recorded sale entries.</p></div><span className="text-xs text-gray-500">{data.recent_sales.length} shown</span></div>
          {data.recent_sales.length === 0 ? <p className="mt-5 rounded-xl bg-[#fafafa] p-4 text-sm text-gray-500">No recent sales yet.</p> : <div className="mt-4 divide-y divide-gray-100">{data.recent_sales.map((sale) => <div key={sale.id} className="flex items-center justify-between gap-4 py-3"><div><p className="text-sm font-medium">{sale.product_name} Â· {sale.qty}</p><p className="mt-0.5 text-xs text-gray-500">{sale.reference} Â· {new Date(sale.sold_at).toLocaleString('en-IN')}</p></div><span className="shrink-0 text-sm font-medium">{formatMoney(sale.total_paise)}</span></div>)}</div>}
        </article>
      </section>
      <footer className="px-1 py-8 text-xs text-gray-500">VyaparFlow AI Â· Understand. Validate. Suggest. Complete.</footer>
    </>}
  </div></main>;
}

function LoadingScreen({ label }: { label: string }) { return <main className="grid min-h-[50vh] place-items-center bg-canvas text-sm text-gray-500"><span>{label}</span></main>; }
