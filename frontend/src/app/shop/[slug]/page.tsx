'use client';

import { FormEvent, useCallback, useEffect, useMemo, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import { ArrowRight, ShoppingBag, Store } from 'lucide-react';
import { API_URL } from '@/lib/session';

type Product = { id: number; name: string; unit: string; price_paise: number; gst_percent: string; available_qty: string };
type Catalog = { store: { name: string; slug: string; whatsapp_business_phone: string | null }; products: Product[] };
type Cart = Record<number, number>;
const money = (paise: number) => `₹${(paise / 100).toFixed(2)}`;

export default function CustomerShopPage() {
  const { slug } = useParams<{ slug: string }>();
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [cart, setCart] = useState<Cart>({});
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [language, setLanguage] = useState('en');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [submitted, setSubmitted] = useState<{ token: string; quote: string; total: number } | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const response = await fetch(`${API_URL}/public/stores/${encodeURIComponent(slug)}`, { cache: 'no-store' });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? 'Could not load this shop');
      setCatalog(body);
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not load this shop'); }
    finally { setLoading(false); }
  }, [slug]);

  useEffect(() => { const timer = window.setTimeout(() => { void load(); }, 0); return () => window.clearTimeout(timer); }, [load]);
  const subtotal = useMemo(() => (catalog?.products ?? []).reduce((sum, product) => sum + (cart[product.id] ?? 0) * product.price_paise, 0), [cart, catalog]);
  const whatsappItems = (catalog?.products ?? []).filter(product => (cart[product.id] ?? 0) > 0);
  const whatsappText = [
    `Hello ${catalog?.store.name ?? 'shop'}, I would like to order:`,
    ...whatsappItems.map(product => `${cart[product.id]} ${product.unit} ${product.name}`),
    `Customer: ${name || '[your name]'}`,
    `Phone: ${phone || '[your phone]'}`,
    'Please check stock and send me a quotation.',
  ].join('\n');
  const whatsappLink = catalog?.store.whatsapp_business_phone
    ? `https://wa.me/${catalog.store.whatsapp_business_phone}?text=${encodeURIComponent(whatsappText)}`
    : '';

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!catalog || busy) return;
    setBusy(true); setError('');
    try {
      const response = await fetch(`${API_URL}/public/stores/${encodeURIComponent(slug)}/orders`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ customer_name: name, phone, preferred_language: language, items: Object.entries(cart).filter(([, quantity]) => quantity > 0).map(([product_id, quantity]) => ({ product_id: Number(product_id), quantity: String(quantity) })) }),
      });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? 'Could not submit your order');
      setSubmitted({ token: body.request_token, quote: body.quote_no, total: body.total_paise });
      setCart({});
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not submit your order'); }
    finally { setBusy(false); }
  }

  if (loading) return <main className="min-h-screen bg-canvas p-8 text-sm text-gray-500">Loading shop…</main>;
  if (!catalog) return <main className="min-h-screen bg-canvas p-8"><p className="text-red-700">{error || 'Shop not found'}</p><Link className="mt-4 inline-block underline" href="/">Back to VyaparFlow</Link></main>;
  if (submitted) return <main className="min-h-screen bg-canvas px-4 py-10"><section className="mx-auto max-w-xl rounded-3xl bg-white p-7 shadow-sm sm:p-10"><div className="grid h-12 w-12 place-items-center rounded-2xl bg-green-50 text-green-700"><ShoppingBag/></div><p className="mt-6 text-sm text-gray-500">Order request sent to {catalog.store.name}</p><h1 className="mt-2 text-3xl font-medium">Thank you, {name}.</h1><p className="mt-3 text-sm leading-6 text-gray-600">Your quotation {submitted.quote} is {money(submitted.total)} including GST. The shop owner will review your request before it is confirmed.</p><div className="mt-6 flex flex-wrap gap-3"><Link className="inline-flex items-center gap-2 rounded-full bg-forest px-5 py-3 text-sm text-white" href={`/customer-order/${encodeURIComponent(submitted.token)}`}>Track order <ArrowRight size={15}/></Link><a className="rounded-full border px-5 py-3 text-sm" href={`${API_URL}/public/orders/${encodeURIComponent(submitted.token)}/quotation.pdf`}>Download quotation</a></div><p className="mt-5 break-all text-xs text-gray-400">Save this tracking link to return later.</p></section></main>;

  return <main className="min-h-screen bg-canvas px-4 py-5 text-[#17211c] sm:px-8"><div className="mx-auto max-w-6xl"><header className="flex items-center justify-between rounded-2xl bg-white px-5 py-4 shadow-sm"><Link href="/" className="font-medium text-xl tracking-tight">VyaparFlow <span className="text-saffron">AI</span></Link><span className="inline-flex items-center gap-2 rounded-full bg-[#f5f5f5] px-3 py-2 text-xs text-gray-600"><Store size={14}/>{catalog.store.name}</span></header><section className="mt-7 grid gap-6 lg:grid-cols-[1fr_360px]"><div><div className="rounded-3xl bg-forest p-7 text-white sm:p-9"><p className="text-sm text-white/65">CUSTOMER SHOP</p><h1 className="mt-3 text-3xl font-medium sm:text-4xl">Order from {catalog.store.name}</h1><p className="mt-3 max-w-xl text-sm leading-6 text-white/70">Choose available products and quantities. We’ll prepare a quotation for the shop owner to confirm.</p></div><h2 className="mt-7 text-xl font-medium">Available products</h2>{error && <p role="alert" className="mt-3 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}<div className="mt-4 grid gap-3 sm:grid-cols-2">{catalog.products.filter(p => Number(p.available_qty) > 0).map(product => <article key={product.id} className="rounded-2xl bg-white p-5"><div className="flex items-start justify-between gap-3"><div><h3 className="font-medium">{product.name}</h3><p className="mt-1 text-xs text-gray-500">{Number(product.available_qty)} {product.unit} available</p></div><strong className="text-sm">{money(product.price_paise)} / {product.unit}</strong></div><div className="mt-5 flex items-center justify-between"><span className="text-xs text-gray-500">GST {product.gst_percent}%</span><div className="flex items-center gap-3"><button aria-label={`Remove one ${product.name}`} onClick={() => setCart(c => ({ ...c, [product.id]: Math.max(0, (c[product.id] ?? 0) - 1) }))} className="grid h-9 w-9 place-items-center rounded-full border text-lg">−</button><span className="min-w-5 text-center text-sm">{cart[product.id] ?? 0}</span><button aria-label={`Add one ${product.name}`} onClick={() => setCart(c => ({ ...c, [product.id]: Math.min(Math.floor(Number(product.available_qty)), (c[product.id] ?? 0) + 1) }))} className="grid h-9 w-9 place-items-center rounded-full bg-forest text-lg text-white">+</button></div></div></article>)}</div>{catalog.products.every(p => Number(p.available_qty) <= 0) && <p className="mt-4 rounded-2xl bg-white p-5 text-sm text-gray-500">No products are currently available.</p>}</div>
      <aside className="h-fit rounded-2xl bg-white p-5 shadow-sm"><h2 className="text-lg font-medium">Your order</h2><p className="mt-1 text-sm text-gray-500">Enter your details to request the quotation.</p><div className="mt-4 space-y-2 border-y py-4">{catalog.products.filter(p => (cart[p.id] ?? 0) > 0).map(p => <div key={p.id} className="flex justify-between gap-3 text-sm"><span>{p.name} × {cart[p.id]} {p.unit}</span><span>{money(p.price_paise * cart[p.id])}</span></div>)}{Object.values(cart).every(x => x === 0) && <p className="text-sm text-gray-400">Your cart is empty</p>}<div className="flex justify-between pt-2 text-sm font-medium"><span>Estimated subtotal</span><span>{money(subtotal)}</span></div><p className="text-xs text-gray-400">Final quotation includes applicable GST.</p></div><form onSubmit={submit} className="mt-4 space-y-3"><label className="block text-xs font-medium">Your name<input required maxLength={160} value={name} onChange={e => setName(e.target.value)} className="mt-1.5 w-full rounded-xl border px-3 py-2.5 text-sm font-normal"/></label><label className="block text-xs font-medium">Phone number<input required minLength={7} maxLength={32} type="tel" value={phone} onChange={e => setPhone(e.target.value)} className="mt-1.5 w-full rounded-xl border px-3 py-2.5 text-sm font-normal"/></label><label className="block text-xs font-medium">Preferred language<select value={language} onChange={e => setLanguage(e.target.value)} className="mt-1.5 w-full rounded-xl border bg-white px-3 py-2.5 text-sm font-normal"><option value="en">English</option><option value="hi">Hindi</option><option value="kn">Kannada</option></select></label><button disabled={busy || subtotal <= 0} className="w-full rounded-full bg-forest px-4 py-3 text-sm text-white disabled:opacity-50">{busy ? 'Preparing quotation…' : 'Request quotation'}</button></form>{whatsappLink && <a aria-disabled={!name.trim() || !phone.trim() || !whatsappItems.length} href={name.trim() && phone.trim() && whatsappItems.length ? whatsappLink : undefined} target="_blank" rel="noreferrer" className={`mt-3 block w-full rounded-full border border-[#25D366] px-4 py-3 text-center text-sm font-medium text-[#128C4A] ${!name.trim() || !phone.trim() || !whatsappItems.length ? 'pointer-events-none opacity-40' : 'hover:bg-green-50'}`}>Send order on WhatsApp</a>}{!catalog.store.whatsapp_business_phone && <p className="mt-3 text-center text-xs text-gray-400">The shop has not connected its WhatsApp number yet.</p>}<p className="mt-3 text-center text-[11px] leading-5 text-gray-400">WhatsApp opens with your order filled in; tap Send in WhatsApp. Your order is confirmed only after owner approval. No payment is collected here.</p></aside></section></div></main>;
}
