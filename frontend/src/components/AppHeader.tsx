'use client';

import Link from 'next/link';
import { useSession } from '@/lib/session';

export function AppHeader() {
  const { user, logout } = useSession();
  return <header className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-white px-5 py-4 shadow-sm">
    <Link href="/" className="flex items-center gap-3 text-xl font-medium tracking-[-0.035em]"><LogoIcon/><span>VyaparFlow <span className="text-saffron">AI</span></span></Link>
    <nav className="flex flex-wrap items-center gap-1 text-xs sm:text-sm">
      <Link href="/app" className="rounded-full px-3 py-2 text-gray-600 hover:bg-gray-100 hover:text-black">Dashboard</Link>
      <Link href="/demo" className="rounded-full bg-[#fff8f0] px-3 py-2 text-[#8c4b0b]">Judge guide</Link>
      <Link href="/inventory" className="rounded-full px-3 py-2 text-gray-600 hover:bg-gray-100 hover:text-black">Inventory</Link>
      <Link href="/assistant" className="rounded-full px-3 py-2 text-gray-600 hover:bg-gray-100 hover:text-black">Assistant</Link>
      <Link href="/approvals" className="rounded-full px-3 py-2 text-gray-600 hover:bg-gray-100 hover:text-black">Approvals</Link>
      <Link href="/orders" className="rounded-full px-3 py-2 text-gray-600 hover:bg-gray-100">Orders</Link>
      <Link href={`/shop/${user?.store_slug ?? 'vyaparflow-demo'}`} className="rounded-full px-3 py-2 text-saffron hover:bg-gray-100">Customer shop</Link>
      <Link href="/suppliers" className="rounded-full px-3 py-2 text-gray-600 hover:bg-gray-100">Suppliers</Link>
      <Link href="/analytics" className="rounded-full px-3 py-2 text-gray-600 hover:bg-gray-100">Analytics</Link>
      <Link href="/finance" className="rounded-full px-3 py-2 text-gray-600 hover:bg-gray-100">Finance</Link>
      <Link href="/agents" className="rounded-full px-3 py-2 text-gray-600 hover:bg-gray-100">Agents</Link>
      <Link href="/settings" className="rounded-full px-3 py-2 text-gray-600 hover:bg-gray-100">Settings</Link>
    </nav>
    <div className="flex items-center gap-3"><span className="hidden rounded-full bg-[#fff1e2] px-3 py-1.5 text-xs font-medium text-[#8c4b0b] sm:inline">{user?.full_name} · {user?.role}</span><button onClick={logout} className="rounded-full bg-forest px-4 py-2 text-sm text-white transition-colors hover:bg-gray-800">Sign out</button></div>
  </header>;
}

function LogoIcon() { return <svg viewBox="0 0 256 256" className="h-9 w-9 text-forest" fill="none" aria-hidden="true"><rect x="28" y="34" width="76" height="76" rx="22" stroke="currentColor" strokeWidth="16"/><rect x="152" y="146" width="76" height="76" rx="22" stroke="currentColor" strokeWidth="16"/><path d="M89 99 168 165" stroke="currentColor" strokeWidth="18" strokeLinecap="round"/><path d="m145 91 24 4-4 24" stroke="currentColor" strokeWidth="12" strokeLinecap="round" strokeLinejoin="round"/></svg>; }
