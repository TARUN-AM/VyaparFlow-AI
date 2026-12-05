'use client';

import { FormEvent, useState } from 'react';
import Link from 'next/link';
import { useSession } from '@/lib/session';

export function SignIn() {
  const { login } = useSession();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setBusy(true);
    const data = new FormData(event.currentTarget);
    try { await login(String(data.get('email')), String(data.get('password'))); }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Sign in failed'); }
    finally { setBusy(false); }
  }
  return <main className="grid min-h-screen place-items-center bg-canvas px-4 py-8 text-[#17211c]"><section className="w-full max-w-md rounded-2xl bg-white p-7 shadow-sm sm:p-9">
    <div className="text-sm font-medium text-saffron">VYAPARFLOW AI</div><h1 className="mt-3 text-3xl font-medium tracking-[-0.04em]">Sign in to your store</h1><p className="mt-2 text-sm leading-6 text-gray-600">Your dashboard uses live API data. Sign in with an owner or staff account.</p>
    <form className="mt-7 space-y-4" onSubmit={submit}><label className="block text-sm font-medium">Email<input name="email" type="email" required autoComplete="username" className="mt-2 w-full rounded-xl border border-gray-200 px-4 py-3 font-normal outline-none focus:border-saffron"/></label><label className="block text-sm font-medium">Password<input name="password" type="password" required autoComplete="current-password" className="mt-2 w-full rounded-xl border border-gray-200 px-4 py-3 font-normal outline-none focus:border-saffron"/></label>
      {error && <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}<button disabled={busy} className="w-full rounded-full bg-forest px-5 py-3 text-sm font-medium text-white transition-colors hover:bg-gray-800 disabled:opacity-60">{busy ? 'Signing in…' : 'Sign in'}</button></form>
    <p className="mt-5 text-center text-sm text-gray-600">Setting up your store? <Link href="/register" className="font-medium text-forest underline">Create a shop account</Link></p><p className="mt-4 text-xs leading-5 text-gray-500">Local demo owner account: owner@vyaparflow.local. See README for its local-only password.</p>
  </section></main>;
}
