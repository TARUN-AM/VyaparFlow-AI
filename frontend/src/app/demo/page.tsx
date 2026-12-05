import Link from 'next/link';
import { ArrowRight, Bot, Check, ClipboardList, FileCheck2, Languages, PackageCheck, RefreshCw, ShieldCheck, ShoppingBasket, Store, Workflow } from 'lucide-react';

const customerSteps = [
  { n: '01', title: 'Customer places a request', body: 'The customer opens the public shop, chooses products and quantities, and enters their name, phone, and preferred language.', result: 'The customer sees a quotation request confirmation and a private tracking link.', icon: ShoppingBasket },
  { n: '02', title: 'VyaparFlow checks the catalogue', body: 'The API loads the current product, price, GST, and available inventory records. It validates the request and creates a quotation plus a pending approval.', result: 'No stock is deducted at this point.', icon: PackageCheck },
  { n: '03', title: 'Owner reviews the quotation', body: 'The owner opens Approval Centre, checks the customer and line items, and can download the quotation PDF.', result: 'The request stays pending until the owner decides.', icon: ClipboardList },
  { n: '04', title: 'Approval executes the order', body: 'When the owner approves, the backend checks stock again inside the transaction, creates the order, updates inventory, and records the action in the audit trail.', result: 'Repeated approval does not create a duplicate order.', icon: ShieldCheck },
  { n: '05', title: 'Customer gets the final bill', body: 'The tracking page changes to Order confirmed. The customer can download the bill PDF with the invoice number and GST breakdown.', result: 'The PDF states that payment is not recorded; this demo does not collect payment.', icon: FileCheck2 },
];

const aiSteps = [
  { title: 'Understand', body: 'The Order Agent extracts product names, quantities, and language from a typed message, including mixed Kannada, Hindi, and English.' },
  { title: 'Validate', body: 'Product matching and inventory services compare the request with the shop catalogue and unexpired stock.' },
  { title: 'Suggest', body: 'For a shortage, VyaparFlow shows partial fulfilment or an in-stock alternative. The owner chooses what to quote.' },
  { title: 'Ask the owner', body: 'The assistant can prepare a quotation for approval. It cannot approve the request or change inventory itself.' },
];

export default function DemoGuidePage() {
  return <main className="min-h-screen bg-canvas px-4 py-5 text-[#17211c] sm:px-8">
    <div className="mx-auto max-w-6xl">
      <header className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-white px-5 py-4 shadow-sm">
        <Link href="/" className="flex items-center gap-2 text-xl font-medium tracking-tight"><span className="grid h-9 w-9 place-items-center rounded-xl bg-forest text-white">V</span>VyaparFlow <span className="-ml-2 text-saffron">AI</span></Link>
        <nav className="flex flex-wrap gap-2 text-sm"><Link href="/shop/vyaparflow-demo" className="rounded-full border px-4 py-2.5">Customer shop</Link><Link href="/app" className="rounded-full bg-forest px-4 py-2.5 text-white">Owner dashboard</Link></nav>
      </header>

      <section className="mt-7 overflow-hidden rounded-3xl bg-forest p-6 text-white sm:p-10">
        <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1.5 text-xs"><Workflow size={14} className="text-saffron"/> JUDGE WALKTHROUGH</span>
        <h1 className="mt-5 max-w-3xl text-4xl font-medium tracking-[-0.05em] sm:text-5xl">From customer request to owner-approved order.</h1>
        <p className="mt-4 max-w-3xl text-base leading-7 text-white/75">Customers can use the catalogue or send a natural-language request to the assistant. VyaparFlow checks live shop data, prepares a quotation, and waits for the owner before committing an order.</p>
        <div className="mt-7 flex flex-wrap gap-3"><Link href="/shop/vyaparflow-demo" className="inline-flex items-center gap-2 rounded-full bg-white px-5 py-3 text-sm font-medium text-forest">Start as customer <ArrowRight size={15}/></Link><Link href="/assistant" className="inline-flex items-center gap-2 rounded-full border border-white/30 px-5 py-3 text-sm">Show message understanding <Bot size={15}/></Link></div>
      </section>

      <section className="mt-8 grid gap-5 lg:grid-cols-[1.4fr_0.6fr]">
        <div>
          <div className="flex items-end justify-between gap-4"><div><p className="text-xs font-medium uppercase tracking-widest text-gray-500">Main customer-to-owner flow</p><h2 className="mt-2 text-2xl font-medium tracking-tight">Five steps, one approval gate</h2></div><Store className="mb-1 text-forest"/></div>
          <ol className="mt-5 space-y-3">{customerSteps.map(({ n, title, body, result, icon: Icon }) => <li key={n} className="flex gap-4 rounded-2xl bg-white p-5 shadow-sm sm:p-6"><span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-[#f1f5f2] text-forest"><Icon size={19}/></span><div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><span className="text-xs font-semibold text-saffron">{n}</span><h3 className="font-medium">{title}</h3></div><p className="mt-2 text-sm leading-6 text-gray-600">{body}</p><p className="mt-2 flex items-start gap-2 text-xs leading-5 text-green-800"><Check size={14} className="mt-0.5 shrink-0"/>{result}</p></div></li>)}</ol>
        </div>

        <aside className="space-y-5">
          <article className="rounded-2xl bg-white p-5 shadow-sm sm:p-6"><div className="flex items-center gap-2"><Languages size={18} className="text-saffron"/><h2 className="font-medium">AI message pathway</h2></div><p className="mt-2 text-sm leading-6 text-gray-600">Use this to demonstrate the flowchart’s multilingual order-understanding and stock-recovery steps.</p><p className="mt-3 rounded-xl bg-[#f7f8f6] p-3 text-xs leading-5 text-gray-700">Try the prefilled sample: “10 kg rice mattu 5 litre oil kodi.” The demo stock includes 50 kg rice, 3 L of Oil A, and 6 L of Oil B.</p><ol className="mt-4 space-y-3">{aiSteps.map((step, i) => <li key={step.title} className="flex gap-3"><span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-[#f5f5f5] text-xs">{i + 1}</span><div><p className="text-sm font-medium">{step.title}</p><p className="mt-0.5 text-xs leading-5 text-gray-500">{step.body}</p></div></li>)}</ol><Link href="/assistant" className="mt-5 inline-flex items-center gap-2 text-sm font-medium text-forest">Open assistant <ArrowRight size={14}/></Link></article>
          <article className="rounded-2xl border border-[#f2d6b9] bg-[#fff8f0] p-5 sm:p-6"><h2 className="font-medium text-[#75400f]">What is live in this demo?</h2><ul className="mt-3 space-y-2 text-sm leading-6 text-gray-700"><li>• Customer shop, quotation, owner approval, inventory update, and PDFs.</li><li>• The assistant’s offline parser works without an AI key; the page labels its mode.</li><li>• WhatsApp opens a prefilled message for manual sending. Automatic inbound WhatsApp needs Meta credentials and a public HTTPS webhook.</li><li>• No payment is taken and no supplier is contacted.</li></ul></article>
        </aside>
      </section>

      <section className="mt-8 rounded-3xl bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-4"><div><p className="text-xs uppercase tracking-widest text-gray-500">Suggested presentation script</p><h2 className="mt-2 text-2xl font-medium tracking-tight">A clear three-minute walkthrough</h2></div><Link href="/app" className="inline-flex items-center gap-2 rounded-full border px-4 py-2.5 text-sm">Open owner dashboard <ArrowRight size={14}/></Link></div>
        <ol className="mt-5 grid gap-3 md:grid-cols-2">
          <li className="rounded-xl bg-[#f7f8f6] p-4"><strong className="text-sm">1. Introduce the problem</strong><p className="mt-1 text-sm leading-6 text-gray-600">“Small shops receive orders while stock changes. VyaparFlow checks availability and keeps the owner in control.”</p></li>
          <li className="rounded-xl bg-[#f7f8f6] p-4"><strong className="text-sm">2. Show the customer side</strong><p className="mt-1 text-sm leading-6 text-gray-600">Open the customer shop in a private window, choose an in-stock item, enter sample contact details, and request a quotation.</p></li>
          <li className="rounded-xl bg-[#f7f8f6] p-4"><strong className="text-sm">3. Review as the shop owner</strong><p className="mt-1 text-sm leading-6 text-gray-600">Return to Approval Centre. Show the customer, quotation PDF, then approve the order.</p></li>
          <li className="rounded-xl bg-[#f7f8f6] p-4"><strong className="text-sm">4. Show the outcome</strong><p className="mt-1 text-sm leading-6 text-gray-600">Show the customer’s confirmed tracking page and bill PDF, then the updated inventory and audit trail.</p></li>
          <li className="rounded-xl bg-[#f7f8f6] p-4 md:col-span-2"><strong className="text-sm">5. Explain the intelligence and safety</strong><p className="mt-1 text-sm leading-6 text-gray-600">Open Assistant, run the sample Kannada-mixed request, point out extraction, product matching, stock shortage and recovery choices. Emphasize that AI proposes; deterministic checks validate; an owner approval executes.</p></li>
        </ol>
        <div className="mt-5 flex flex-wrap gap-2"><Link href="/approvals" className="rounded-full bg-forest px-4 py-2.5 text-sm text-white">Approval Centre</Link><Link href="/inventory" className="rounded-full border px-4 py-2.5 text-sm">Inventory</Link><Link href="/agents" className="rounded-full border px-4 py-2.5 text-sm">Agent activity</Link><Link href="/analytics" className="rounded-full border px-4 py-2.5 text-sm">Analytics</Link><Link href="/finance" className="rounded-full border px-4 py-2.5 text-sm">Finance</Link><Link href="/settings" className="rounded-full border px-4 py-2.5 text-sm">Settings and reset</Link></div>
      </section>

      <section className="mt-5 grid gap-5 md:grid-cols-3">
        <article className="rounded-2xl bg-white p-5 shadow-sm"><h2 className="font-medium">Keep inventory accurate</h2><p className="mt-2 text-sm leading-6 text-gray-600">The owner adds products and receives stock in batches. Batch numbers and expiry dates support available-stock and expiry checks.</p><Link href="/inventory" className="mt-4 inline-flex items-center gap-2 text-sm text-forest">Show inventory <ArrowRight size={14}/></Link></article>
        <article className="rounded-2xl bg-white p-5 shadow-sm"><h2 className="font-medium">Watch and suggest</h2><p className="mt-2 text-sm leading-6 text-gray-600">The watcher identifies low stock and expiring batches. It can prepare purchase-order drafts for owner review; it does not contact suppliers.</p><Link href="/agents" className="mt-4 inline-flex items-center gap-2 text-sm text-forest">Show agent activity <ArrowRight size={14}/></Link></article>
        <article className="rounded-2xl bg-white p-5 shadow-sm"><h2 className="font-medium">Review business data</h2><p className="mt-2 text-sm leading-6 text-gray-600">Analytics and finance summarize saved inventory, sales, orders, and expenses. These pages report system records; they don’t initiate payments.</p><div className="mt-4 flex gap-4 text-sm"><Link href="/analytics" className="text-forest">Analytics</Link><Link href="/finance" className="text-forest">Finance</Link></div></article>
      </section>

      <section className="mt-5 flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-gray-200 bg-[#f7f8f6] p-5"><div className="flex items-start gap-3"><RefreshCw size={17} className="mt-0.5 text-gray-500"/><div><h2 className="text-sm font-medium">Need to replay it?</h2><p className="mt-1 text-sm text-gray-600">The seeded demo dashboard has a Restore demo data button. It resets demo transactions and restores the sample catalogue and stock.</p></div></div><Link href="/app" className="rounded-full border bg-white px-4 py-2.5 text-sm">Open dashboard</Link></section>
      <footer className="px-1 py-8 text-xs text-gray-500">VyaparFlow AI · Understand. Validate. Suggest. Complete.</footer>
    </div>
  </main>;
}
