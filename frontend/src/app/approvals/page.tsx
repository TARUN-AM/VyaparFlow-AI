'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowLeft, Check, CircleAlert, FileDown, LoaderCircle, UserRound, X } from 'lucide-react';
import { AppHeader } from '@/components/AppHeader';
import { SignIn } from '@/components/SignIn';
import { API_URL, useSession } from '@/lib/session';
import { downloadPdf } from '@/lib/download';

type Approval = {
  id: number; type: string; status: string; execution_status: string;
  order_id?: number | null; quote_no?: string | null; failure_reason?: string | null;
  customer: { name?: string | null; phone?: string | null; source?: string | null };
  payload: { items: { product_name: string; quantity: string; unit: string; total_paise: number }[]; total_paise: number };
  created_at: string;
};

export default function ApprovalsPage() {
  const { token, ready } = useSession();
  const [rows, setRows] = useState<Approval[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(0);
  const load = useCallback(async () => {
    if (!token) return;
    const response = await fetch(`${API_URL}/approvals`, { headers: { Authorization: `Bearer ${token}` }, cache: 'no-store' });
    if (!response.ok) throw new Error('Could not load approvals');
    setRows(await response.json());
  }, [token]);
  useEffect(() => { const timer = window.setTimeout(() => { load().catch(e => setError(e.message)); }, 0); return () => window.clearTimeout(timer); }, [load]);

  async function decide(id: number, action: 'approve' | 'reject') {
    if (!token) return;
    setBusy(id); setError('');
    try {
      const response = await fetch(`${API_URL}/approvals/${id}/${action}`, { method: 'POST', headers: { Authorization: `Bearer ${token}` } });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? 'Approval action failed');
      await load();
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Approval action failed'); await load().catch(() => {}); }
    finally { setBusy(0); }
  }

  if (!ready) return <main className="min-h-screen bg-canvas p-10 text-sm">Restoring session…</main>;
  if (!token) return <SignIn/>;
  return <main className="min-h-screen bg-canvas px-4 py-5 text-[#17211c] sm:px-8"><div className="mx-auto max-w-5xl"><AppHeader/><div className="mt-8"><Link href="/app" className="inline-flex items-center gap-2 text-sm text-gray-500"><ArrowLeft size={15}/> Dashboard</Link><h1 className="mt-5 text-3xl font-medium tracking-[-0.04em]">Approval centre</h1><p className="mt-2 text-sm text-gray-500">Review customer quotations before the order is confirmed. Only an owner can approve.</p></div>
    {error && <p role="alert" className="mt-5 flex gap-2 rounded-xl bg-red-50 p-4 text-sm text-red-700"><CircleAlert size={16}/>{error}</p>}
    <div className="mt-6 space-y-4">{rows.length === 0 ? <div className="rounded-2xl bg-white p-8 text-sm text-gray-500">No approval requests yet. Customer shop orders will appear here.</div> : rows.map(row => <article key={row.id} className="rounded-2xl bg-white p-5 shadow-sm sm:p-7"><div className="flex flex-wrap items-start justify-between gap-3"><div><p className="text-xs uppercase tracking-wide text-gray-500">{row.type} · Request #{row.id}{row.customer?.source === 'customer_shop' && ' · CUSTOMER SHOP'}</p><h2 className="mt-1 text-lg font-medium">{row.status} {row.execution_status === 'FAILED' && '· Execution failed'}</h2></div><span className="rounded-full bg-[#fff1e2] px-3 py-1.5 text-xs">₹{(row.payload.total_paise / 100).toFixed(2)}</span></div>
      {row.customer?.name && <p className="mt-4 flex items-center gap-2 rounded-xl bg-[#f7f8f6] p-3 text-sm"><UserRound size={15}/><span><strong className="font-medium">{row.customer.name}</strong>{row.customer.phone && <span className="ml-2 text-gray-500">{row.customer.phone}</span>}</span></p>}
      <ul className="mt-4 divide-y divide-gray-100">{row.payload.items.map((item, index) => <li key={`${item.product_name}-${index}`} className="flex justify-between py-2 text-sm"><span>{item.product_name} · {item.quantity} {item.unit}</span><span>₹{(item.total_paise / 100).toFixed(2)}</span></li>)}</ul>{row.failure_reason && <p className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">{row.failure_reason}</p>}
      <div className="mt-4 flex flex-wrap gap-2">{row.type === 'ORDER' && row.quote_no && <button onClick={() => downloadPdf(token, `/quotations/${row.quote_no}/pdf`, `${row.quote_no}.pdf`).catch(e => setError(e.message))} className="inline-flex items-center gap-2 rounded-full border px-4 py-2 text-sm"><FileDown size={15}/> Quotation PDF</button>}{row.execution_status === 'EXECUTED' && row.order_id && <button onClick={() => downloadPdf(token, `/orders/${row.order_id}/bill/pdf`, `VF-INV-${String(row.order_id).padStart(6, '0')}.pdf`).catch(e => setError(e.message))} className="inline-flex items-center gap-2 rounded-full bg-forest px-4 py-2 text-sm text-white"><FileDown size={15}/> Download bill PDF</button>}{row.execution_status === 'EXECUTED' && row.order_id && <span className="self-center text-xs text-gray-500">Order VF-ORD-{String(row.order_id).padStart(6, '0')} completed</span>}{row.status === 'PENDING' && <><button disabled={busy === row.id} onClick={() => decide(row.id, 'approve')} className="inline-flex items-center gap-2 rounded-full bg-forest px-4 py-2 text-sm text-white disabled:opacity-50">{busy === row.id ? <LoaderCircle size={15} className="animate-spin"/> : <Check size={15}/>} {row.type === 'PURCHASE_ORDER' ? 'Approve purchase order draft' : 'Approve and execute order'}</button><button disabled={busy === row.id} onClick={() => decide(row.id, 'reject')} className="inline-flex items-center gap-2 rounded-full border px-4 py-2 text-sm disabled:opacity-50"><X size={15}/> Reject</button></>}</div></article>)}</div>
  </div></main>;
}
