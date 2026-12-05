'use client';

import { FormEvent, useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { AppHeader } from '@/components/AppHeader';
import { SignIn } from '@/components/SignIn';
import { API_URL, useSession } from '@/lib/session';

type StoreSettings = { name: string; slug: string | null; whatsapp_phone_number_id: string | null; whatsapp_business_phone: string | null; whatsapp_owner_phone: string | null };
type WhatsAppStatus = { configured: boolean; phone_number_id: string | null; owner_phone: string | null; webhook_url: string | null; verify_token_ready: boolean; app_secret_ready: boolean; access_token_ready: boolean };
type WhatsAppMessage = { id: number; sender_phone: string; body: string; status: string; error: string | null; approval_id: number | null; created_at: string };
type Result = { isolated: boolean; double_approve_idempotent: boolean; changed_stock_rejected: boolean; no_partial_order: boolean; passed: boolean; message: string };

export default function SettingsPage() {
  const { token, ready } = useSession();
  const [store, setStore] = useState<StoreSettings | null>(null);
  const [whatsapp, setWhatsApp] = useState<WhatsAppStatus | null>(null);
  const [whatsappMessages, setWhatsAppMessages] = useState<WhatsAppMessage[]>([]);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const loadStore = useCallback(async () => {
    if (!token) return;
    const response = await fetch(`${API_URL}/settings/store`, { headers: { Authorization: `Bearer ${token}` }, cache: 'no-store' });
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail ?? 'Could not load store profile');
    setStore(body);
    const [statusResponse, messagesResponse] = await Promise.all([
      fetch(`${API_URL}/settings/whatsapp`, { headers: { Authorization: `Bearer ${token}` }, cache: 'no-store' }),
      fetch(`${API_URL}/settings/whatsapp/messages`, { headers: { Authorization: `Bearer ${token}` }, cache: 'no-store' }),
    ]);
    if (statusResponse.ok) setWhatsApp(await statusResponse.json());
    if (messagesResponse.ok) setWhatsAppMessages(await messagesResponse.json());
  }, [token]);
  useEffect(() => { const timer = window.setTimeout(() => { loadStore().catch(e => setError(e.message)); }, 0); return () => window.clearTimeout(timer); }, [loadStore]);

  async function saveStore(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setSaving(true); setError(''); setNotice('');
    const form = new FormData(event.currentTarget);
    try {
      const response = await fetch(`${API_URL}/settings/store`, { method: 'PATCH', headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }, body: JSON.stringify({ name: String(form.get('name')).trim(), whatsapp_phone_number_id: String(form.get('whatsapp_phone_number_id') ?? '').trim() || null, whatsapp_business_phone: String(form.get('whatsapp_business_phone') ?? '').trim() || null, whatsapp_owner_phone: String(form.get('whatsapp_owner_phone') ?? '').trim() || null }) });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? 'Could not save store name');
    setStore(body); setNotice('Store profile saved.'); await loadStore();
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not save store profile'); }
    finally { setSaving(false); }
  }

  async function runSimulation() {
    if (!token) return;
    setBusy(true); setError('');
    try {
      const response = await fetch(`${API_URL}/settings/torture-test`, { method: 'POST', headers: { Authorization: `Bearer ${token}` } });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? 'Safety simulation failed');
      setResult(body);
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Safety simulation failed'); }
    finally { setBusy(false); }
  }

  if (!ready) return <main className="p-10">Loading…</main>;
  if (!token) return <SignIn/>;
  return <main className="min-h-screen bg-canvas px-4 py-5 sm:px-8"><div className="mx-auto max-w-5xl"><AppHeader/><Link href="/app" className="mt-8 inline-block text-sm text-gray-500">← Dashboard</Link><h1 className="mt-4 text-3xl font-medium">Store setup and settings</h1>{error && <p role="alert" className="mt-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
    <section className="mt-6 rounded-2xl bg-white p-6"><h2 className="font-medium">Business profile and WhatsApp</h2><p className="mt-2 text-sm text-gray-600">Set the customer-facing shop name and connect your WhatsApp Business phone number ID.</p>{store && <form onSubmit={saveStore} className="mt-5 grid gap-4 sm:grid-cols-2"><label className="text-sm font-medium sm:col-span-2">Shop name<input name="name" required maxLength={160} defaultValue={store.name} key={store.name} className="mt-2 w-full rounded-xl border px-3 py-3 font-normal"/></label><label className="text-sm font-medium">WhatsApp phone number ID<input name="whatsapp_phone_number_id" defaultValue={store.whatsapp_phone_number_id ?? ''} key={`${store.whatsapp_phone_number_id}-id`} placeholder="From Meta WhatsApp API setup" className="mt-2 w-full rounded-xl border px-3 py-3 font-normal"/><span className="mt-1 block text-xs font-normal text-gray-500">This is the Cloud API ID, not the public phone number.</span></label><label className="text-sm font-medium">Public WhatsApp business number<input name="whatsapp_business_phone" defaultValue={store.whatsapp_business_phone ?? ''} key={`${store.whatsapp_business_phone}-business`} placeholder="Country code + number, digits only" className="mt-2 w-full rounded-xl border px-3 py-3 font-normal"/><span className="mt-1 block text-xs font-normal text-gray-500">Used by the customer shop Send order on WhatsApp button.</span></label><label className="text-sm font-medium">Shop owner WhatsApp number<input name="whatsapp_owner_phone" defaultValue={store.whatsapp_owner_phone ?? ''} key={`${store.whatsapp_owner_phone}-phone`} placeholder="Country code + number, digits only" className="mt-2 w-full rounded-xl border px-3 py-3 font-normal"/><span className="mt-1 block text-xs font-normal text-gray-500">Receives new-order alerts, for example 919876543210.</span></label><div className="sm:col-span-2"><button disabled={saving} className="rounded-full bg-forest px-5 py-3 text-sm text-white disabled:opacity-50">{saving ? 'Saving…' : 'Save settings'}</button></div></form>}{notice && <p role="status" className="mt-3 text-sm text-green-700">{notice}</p>}{store?.slug && <div className="mt-5 rounded-xl bg-[#f7f8f6] p-4"><p className="text-xs uppercase tracking-wide text-gray-500">Customer ordering link</p><div className="mt-2 flex flex-wrap items-center justify-between gap-3"><code className="break-all text-sm">http://localhost:3001/shop/{store.slug}</code><Link href={`/shop/${store.slug}`} target="_blank" className="rounded-full border bg-white px-4 py-2 text-sm">Preview shop</Link></div><p className="mt-2 text-xs text-gray-500">This local link works on the computer running VyaparFlow. Hosting is needed to share it outside your network.</p></div>}</section>
    <section className="mt-5 rounded-2xl bg-white p-6"><div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="font-medium">WhatsApp Cloud API</h2><p className="mt-1 text-sm text-gray-600">Incoming customer text messages go through the same language extraction, product matching, and stock checks. Available orders create quotations for owner approval; customers receive stock suggestions or an order tracking link by WhatsApp.</p></div><span className={`rounded-full px-3 py-1.5 text-xs ${whatsapp?.configured ? 'bg-green-50 text-green-700' : 'bg-[#fff1e2] text-[#8c4b0b]'}`}>{whatsapp?.configured ? 'Connected' : 'Setup required'}</span></div><ol className="mt-5 list-decimal space-y-2 pl-5 text-sm leading-6 text-gray-600"><li>Create a WhatsApp Business Cloud API app and configure its inbound <code>messages</code> webhook.</li><li>Put the access token, app secret, verify token, API version, and public HTTPS app URL in <code>backend/.env</code>. Never put these secrets in the browser.</li><li>Set the phone number ID above and the callback URL below in Meta. Localhost is not reachable by Meta; use a deployed HTTPS URL or secure tunnel.</li></ol><div className="mt-4 rounded-xl bg-[#f7f8f6] p-4 text-sm"><p><strong className="font-medium">Webhook URL:</strong> <code className="break-all">{whatsapp?.webhook_url ?? 'Set PUBLIC_BASE_URL to a public HTTPS URL in backend/.env'}</code></p><p className="mt-2 text-xs text-gray-500">Secrets: access token {whatsapp?.access_token_ready ? 'configured' : 'missing'} · app secret {whatsapp?.app_secret_ready ? 'configured' : 'missing'} · verify token {whatsapp?.verify_token_ready ? 'configured' : 'missing'}.</p></div><h3 className="mt-6 text-sm font-medium">Recent incoming messages</h3>{whatsappMessages.length === 0 ? <p className="mt-2 text-sm text-gray-500">No WhatsApp messages received yet.</p> : <ul className="mt-3 divide-y">{whatsappMessages.map(message => <li key={message.id} className="py-3"><div className="flex flex-wrap justify-between gap-2 text-xs text-gray-500"><span>{message.sender_phone} · {message.status}{message.approval_id ? ` · Approval #${message.approval_id}` : ''}</span><time>{new Date(message.created_at).toLocaleString()}</time></div><p className="mt-1 whitespace-pre-wrap text-sm">{message.body}</p>{message.error && <p className="mt-1 text-xs text-red-700">{message.error}</p>}</li>)}</ul>}</section>
    <section className="mt-5 rounded-2xl bg-white p-6"><h2 className="font-medium">Safety simulation</h2><p className="mt-2 max-w-2xl text-sm leading-6 text-gray-600">Runs an isolated database simulation of repeat approvals and stale stock. It does not change your shop data.</p><button disabled={busy} onClick={runSimulation} className="mt-5 rounded-full bg-forest px-5 py-3 text-sm text-white disabled:opacity-50">{busy ? 'Running…' : 'Run safety simulation'}</button>{result && <div className="mt-5 rounded-xl bg-[#f5f5f5] p-4"><p className={`font-medium ${result.passed ? 'text-green-700' : 'text-red-700'}`}>{result.passed ? 'All safety checks passed' : 'Safety check failed'}</p><ul className="mt-3 space-y-2 text-sm"><li>{result.double_approve_idempotent ? '✓' : '×'} Repeated approval returns one order</li><li>{result.changed_stock_rejected ? '✓' : '×'} Changed stock is rejected</li><li>{result.no_partial_order ? '✓' : '×'} No partial order is committed</li></ul><p className="mt-3 text-xs text-gray-500">{result.message}</p></div>}</section>
    <section className="mt-5 rounded-2xl bg-white p-6"><h2 className="font-medium">Language model</h2><p className="mt-2 text-sm text-gray-600">Provider credentials are read from backend environment variables. Without a key, the order assistant uses the labelled offline parser.</p><Link href="/assistant" className="mt-3 inline-block text-sm underline">Open order assistant</Link></section>
  </div></main>;
}
