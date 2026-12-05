'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowLeft, CircleCheck, Clock3, XCircle } from 'lucide-react';
import { useParams } from 'next/navigation';
import { API_URL } from '@/lib/session';

type OrderStatus = { store_name: string; store_slug: string; customer_name: string; status: string; execution_status: string; failure_reason?: string | null; quote_no: string; order_id?: number | null; invoice_number?: string | null; total_paise: number; items: { product_name: string; quantity: string; unit: string; total_paise: number }[]; payment_status: string };
const money = (paise: number) => `₹${(paise / 100).toFixed(2)}`;

export default function CustomerOrderStatusPage() {
  const { token } = useParams<{ token: string }>();
  const [data, setData] = useState<OrderStatus | null>(null);
  const [error, setError] = useState('');
  const load = useCallback(async () => {
    const response = await fetch(`${API_URL}/public/orders/${encodeURIComponent(token)}`, { cache: 'no-store' });
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail ?? 'Could not load order status');
    setData(body); setError('');
  }, [token]);

  useEffect(() => {
    let active = true;
    const run = async () => { try { if (active) await load(); } catch (reason) { if (active) setError(reason instanceof Error ? reason.message : 'Could not load order'); } };
    void run();
    const timer = window.setInterval(() => { void run(); }, 5000);
    return () => { active = false; window.clearInterval(timer); };
  }, [load]);

  if (error && !data) return <main className="min-h-screen bg-canvas p-8"><p className="text-red-700">{error}</p><Link className="mt-4 inline-block underline" href="/">Back to VyaparFlow</Link></main>;
  if (!data) return <main className="min-h-screen bg-canvas p-8 text-sm text-gray-500">Loading your order…</main>;
  const complete = data.execution_status === 'EXECUTED';
  const rejected = data.status === 'REJECTED';
  return <main className="min-h-screen bg-canvas px-4 py-10"><section className="mx-auto max-w-2xl rounded-3xl bg-white p-6 shadow-sm sm:p-9"><Link href={`/shop/${encodeURIComponent(data.store_slug)}`} className="inline-flex items-center gap-2 text-sm text-gray-500"><ArrowLeft size={15}/> Shop</Link><div className={`mt-6 grid h-12 w-12 place-items-center rounded-2xl ${complete ? 'bg-green-50 text-green-700' : rejected ? 'bg-red-50 text-red-700' : 'bg-[#fff1e2] text-[#8c4b0b]'}`}>{complete ? <CircleCheck/> : rejected ? <XCircle/> : <Clock3/>}</div><p className="mt-5 text-sm text-gray-500">{data.store_name}</p><h1 className="mt-1 text-3xl font-medium">{complete ? 'Order confirmed' : rejected ? 'Order not approved' : 'Waiting for shop approval'}</h1><p className="mt-3 text-sm leading-6 text-gray-600">{complete ? `Your order VF-ORD-${String(data.order_id).padStart(6, '0')} is confirmed.` : rejected ? 'The shop could not approve this request. Please contact the shop directly.' : 'The owner is reviewing your quotation. This page will update automatically.'}</p>{data.failure_reason && <p className="mt-3 rounded-xl bg-red-50 p-3 text-sm text-red-700">{data.failure_reason}</p>}<div className="mt-6 divide-y border-y">{data.items.map((item, index) => <div key={`${item.product_name}-${index}`} className="flex justify-between gap-4 py-3 text-sm"><span>{item.product_name} · {item.quantity} {item.unit}</span><span>{money(item.total_paise)}</span></div>)}</div><div className="flex justify-between py-4 font-medium"><span>Total including GST</span><span>{money(data.total_paise)}</span></div><div className="flex flex-wrap gap-3">{!rejected && <a className="rounded-full border px-5 py-3 text-sm" href={`${API_URL}/public/orders/${encodeURIComponent(token)}/quotation.pdf`}>Quotation PDF</a>}{complete && <a className="rounded-full bg-forest px-5 py-3 text-sm text-white" href={`${API_URL}/public/orders/${encodeURIComponent(token)}/bill.pdf`}>Download bill</a>}</div>{complete && <p className="mt-4 text-xs text-gray-500">Payment status: {data.payment_status}</p>}<p className="mt-5 text-xs text-gray-400">Keep this private tracking link to check your order later.</p></section></main>;
}
