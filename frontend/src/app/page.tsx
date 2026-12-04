import { ArrowRight, Boxes, ClipboardCheck, IndianRupee, PackageCheck, ShoppingBag, Sparkles } from 'lucide-react';

const metrics = [
  { label: 'Today’s sales', value: '₹11,240', note: 'Demo data', icon: IndianRupee },
  { label: 'Orders today', value: '28', note: 'Demo data', icon: ShoppingBag },
  { label: 'Pending approvals', value: '3', note: 'Needs your review', icon: ClipboardCheck },
  { label: 'Low stock items', value: '4', note: 'Review inventory', icon: Boxes },
];

export default function Home() {
  return <main className="min-h-screen bg-canvas px-4 py-5 text-[#17211c] sm:px-8">
    <div className="mx-auto max-w-content">
      <header className="flex items-center justify-between rounded-2xl bg-white px-5 py-4 shadow-sm">
        <a href="#" className="flex items-center gap-3 font-medium tracking-[-0.035em] text-xl"><LogoIcon /><span>VyaparFlow <span className="text-saffron">AI</span></span></a>
        <div className="flex items-center gap-3"><span className="hidden rounded-full bg-[#fff1e2] px-3 py-1.5 text-xs font-medium text-[#8c4b0b] sm:inline">Offline parser (no LLM key)</span><button className="rounded-full bg-forest px-4 py-2 text-sm text-white">Demo Owner</button></div>
      </header>
      <section className="mt-8 flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
        <div><p className="text-sm text-gray-500">Thursday, 4 December 2026</p><h1 className="mt-2 text-3xl font-medium tracking-[-0.04em] sm:text-4xl">Good morning, Owner.</h1><p className="mt-2 text-gray-600">Here’s what’s happening at your store today.</p></div>
        <a href="/app/assistant" className="inline-flex items-center justify-center gap-2 rounded-full bg-forest px-5 py-3 text-sm text-white transition-colors duration-200 hover:bg-gray-800"><Sparkles size={16}/> Start an order <ArrowRight size={16}/></a>
      </section>
      <section className="mt-7 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{metrics.map(({ label, value, note, icon: Icon }) => <article key={label} className="rounded-2xl bg-white p-5 shadow-sm"><div className="flex items-center justify-between"><p className="text-sm text-gray-500">{label}</p><Icon size={18} className="text-gray-400"/></div><p className="mt-5 text-3xl font-medium tracking-[-0.04em]">{value}</p><p className="mt-2 text-xs text-gray-500">{note}</p></article>)}</section>
      <section className="mt-5 grid gap-5 lg:grid-cols-[1.35fr_0.65fr]">
        <article className="rounded-2xl bg-white p-6 shadow-sm"><div className="flex items-start justify-between"><div><h2 className="text-lg font-medium tracking-[-0.03em]">Needs your attention</h2><p className="mt-1 text-sm text-gray-500">Review suggestions before anything is executed.</p></div><span className="rounded-full bg-[#fff1e2] px-3 py-1 text-xs text-[#8c4b0b]">3 pending</span></div>
          <div className="mt-6 divide-y divide-gray-100">{[['Order approval', 'Ravi Stores · 10 kg rice, 3 L oil', '₹5,345'], ['Purchase order draft', 'Toor Dal · stock below minimum', 'Review'], ['Order approval', 'Lakshmi Mart · 4 kg sugar', '₹189']].map(([type, description, amount]) => <div key={description} className="flex flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between"><div className="flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-xl bg-[#f6f6f6]"><PackageCheck size={18} className="text-gray-600"/></span><div><p className="text-sm font-medium">{type}</p><p className="mt-1 text-sm text-gray-500">{description}</p></div></div><span className="text-sm font-medium">{amount}</span></div>)}</div>
        </article>
        <article className="rounded-2xl bg-forest p-6 text-white"><p className="text-sm text-white/60">Store workflow</p><h2 className="mt-2 text-2xl font-medium tracking-[-0.04em]">AI suggests.<br/>You decide.</h2><p className="mt-3 max-w-sm text-sm leading-6 text-white/70">Orders and purchase drafts wait for owner approval. Stock is rechecked before the backend executes.</p><div className="mt-7 flex items-center gap-2 text-xs text-white/60"><span className="h-2 w-2 rounded-full bg-saffron"/> Approval required for every action</div></article>
      </section>
      <footer className="px-1 py-8 text-xs text-gray-500">VyaparFlow AI · Understand. Validate. Suggest. Complete. <span className="ml-2">Dashboard preview uses Demo data.</span></footer>
    </div>
  </main>;
}

function LogoIcon() { return <svg viewBox="0 0 256 256" className="h-9 w-9 text-forest" fill="none" aria-hidden="true"><rect x="28" y="34" width="76" height="76" rx="22" stroke="currentColor" strokeWidth="16"/><rect x="152" y="146" width="76" height="76" rx="22" stroke="currentColor" strokeWidth="16"/><path d="M89 99 168 165" stroke="currentColor" strokeWidth="18" strokeLinecap="round"/><path d="m145 91 24 4-4 24" stroke="currentColor" strokeWidth="12" strokeLinecap="round" strokeLinejoin="round"/></svg>; }
