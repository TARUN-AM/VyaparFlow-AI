'use client';

import { FormEvent, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { API_URL, useSession } from '@/lib/session';

export default function RegisterPage() {
  const { login } = useSession();
  const router = useRouter();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(''); setBusy(true);
    const form = new FormData(event.currentTarget);
    const businessName = String(form.get('store_name')).trim();
    const email = String(form.get('email')).trim().toLowerCase();
    const password = String(form.get('password'));
    try {
      const response = await fetch(`${API_URL}/auth/register`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ store_name: businessName, full_name: String(form.get('full_name')).trim(), email, password }) });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? 'Could not create your store account');
      await login(email, password);
      router.push('/app');
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not create your store account'); }
    finally { setBusy(false); }
  }

  return <main className="grid min-h-screen place-items-center bg-canvas px-4 py-8 text-[#17211c]"><section className="w-full max-w-xl rounded-2xl bg-white p-7 shadow-sm sm:p-9"><Link href="/" className="text-sm font-medium text-saffron">VYAPARFLOW AI</Link><h1 className="mt-3 text-3xl font-medium tracking-[-0.04em]">Set up your store</h1><p className="mt-2 text-sm leading-6 text-gray-600">Create an owner account, then add your products and stock. We’ll give your shop its own customer ordering link.</p><form onSubmit={submit} className="mt-7 grid gap-4 sm:grid-cols-2"><label className="text-sm font-medium sm:col-span-2">Business name<input name="store_name" required maxLength={160} autoComplete="organization" className="mt-2 w-full rounded-xl border px-4 py-3 font-normal outline-none focus:border-saffron"/></label><label className="text-sm font-medium sm:col-span-2">Owner name<input name="full_name" required maxLength={160} autoComplete="name" className="mt-2 w-full rounded-xl border px-4 py-3 font-normal outline-none focus:border-saffron"/></label><label className="text-sm font-medium sm:col-span-2">Email<input name="email" type="email" required maxLength={320} autoComplete="email" className="mt-2 w-full rounded-xl border px-4 py-3 font-normal outline-none focus:border-saffron"/></label><label className="text-sm font-medium sm:col-span-2">Password<input name="password" type="password" minLength={12} maxLength={128} required autoComplete="new-password" className="mt-2 w-full rounded-xl border px-4 py-3 font-normal outline-none focus:border-saffron"/><span className="mt-1 block text-xs font-normal text-gray-500">Use at least 12 characters.</span></label>{error && <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700 sm:col-span-2">{error}</p>}<button disabled={busy} className="rounded-full bg-forest px-5 py-3 text-sm text-white disabled:opacity-50 sm:col-span-2">{busy ? 'Creating your store…' : 'Create store and continue'}</button></form><p className="mt-5 text-center text-sm text-gray-600">Already have a shop account? <Link href="/app" className="font-medium text-forest underline">Sign in</Link></p></section></main>;
}
