import Link from 'next/link';
import { ArrowLeft, Languages, Send, Sparkles } from 'lucide-react';

export default function AssistantPage() {
  return <main className="min-h-screen bg-canvas px-4 py-5 text-[#17211c] sm:px-8"><div className="mx-auto max-w-4xl">
    <Link href="/" className="inline-flex items-center gap-2 text-sm text-gray-600 hover:text-black"><ArrowLeft size={16}/> Dashboard</Link>
    <header className="mt-6 rounded-2xl bg-forest p-6 text-white sm:p-8"><div className="flex items-center gap-2 text-sm text-white/70"><Sparkles size={16} className="text-saffron"/> Customer order</div><h1 className="mt-3 text-3xl font-medium tracking-[-0.04em]">Understand the order.<br/>Check the real stock.</h1><p className="mt-3 max-w-xl text-sm leading-6 text-white/70">The assistant will extract items from your message. Backend validation and owner approval are required before any order is placed.</p></header>
    <section className="mt-5 rounded-2xl bg-white p-5 shadow-sm sm:p-7"><div className="flex items-center justify-between"><h2 className="font-medium">New customer message</h2><span className="inline-flex items-center gap-1.5 rounded-full bg-[#fff1e2] px-3 py-1.5 text-xs text-[#8c4b0b]"><Languages size={14}/> Offline parser (no LLM key)</span></div>
      <div className="mt-5 rounded-xl border border-gray-200 bg-[#fafafa] p-4 text-sm text-gray-700">10 kg rice mattu 5 litre oil kodi.</div>
      <button disabled className="mt-4 inline-flex items-center gap-2 rounded-full bg-gray-300 px-5 py-3 text-sm text-white" title="Order workflow will be connected in Phase 3"><Send size={15}/> Start order <span className="text-xs">Coming in Phase 3</span></button>
      <p className="mt-3 text-xs text-gray-500">This starter screen does not submit or simulate an order.</p>
    </section>
  </div></main>;
}
