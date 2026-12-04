'use client';

import { FormEvent, useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowLeft, Check, CircleAlert, Languages, LoaderCircle, Send, Sparkles, X } from 'lucide-react';
import { AppHeader } from '@/components/AppHeader';
import { SignIn } from '@/components/SignIn';
import { API_URL, useSession } from '@/lib/session';

type Step = { sequence: number; agent: string; task: string; status: string; output?: Record<string, unknown> | null; error?: string | null };
type OrderOutput = { language: string; extracted_items: { product_text: string; quantity: string; unit?: string | null }[]; matched_items: { extracted: { product_text: string; quantity: string; unit?: string | null }; status: string; candidates: { product_id: number; name: string; confidence: number; unit: string }[] }[]; stock_checks: { product_id: number; product_name: string; requested: string; available: string; short_by: string; unit: string; alternatives: { product_id:number; name:string; unit:string; available:string; price_paise:number }[] }[]; needs_clarification: boolean; clarification_question?: string | null; ready_for_recovery: boolean };
const DEMO_MESSAGE = '10 kg rice mattu 5 litre oil kodi.';

export default function AssistantPage() {
  const { token, ready } = useSession();
  const [message, setMessage] = useState(DEMO_MESSAGE);
  const [llmLabel, setLlmLabel] = useState('Checking language model…');
  const [runId, setRunId] = useState('');
  const [steps, setSteps] = useState<Step[]>([]);
  const [output, setOutput] = useState<OrderOutput | null>(null);
  const [runStatus, setRunStatus] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [approvalNote, setApprovalNote] = useState('');
  const [approvalBusy, setApprovalBusy] = useState(false);
  const [recovery, setRecovery] = useState<Record<number, {product_id:number; quantity:number; label:string}>>({});

  useEffect(() => {
    if (!token) return;
    fetch(`${API_URL}/settings/llm`, { headers: { Authorization: `Bearer ${token}` } })
      .then((response) => response.ok ? response.json() : Promise.reject(new Error('Unable to read language model status')))
      .then((data) => setLlmLabel(data.label))
      .catch(() => setLlmLabel('Language model status unavailable'));
  }, [token]);

  const readRun = useCallback(async (nextRunId: string, authToken: string) => {
    const response = await fetch(`${API_URL}/runs/${nextRunId}`, { headers: { Authorization: `Bearer ${authToken}` }, cache: 'no-store' });
    if (!response.ok) throw new Error('Could not load the order run result');
    const data = await response.json();
    setRunStatus(data.status);
    setSteps(data.steps);
    setOutput(data.output);
    if (data.error) setError(data.error);
  }, []);

  async function submit(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault();
    if (!token || busy || !message.trim()) return;
    setBusy(true);
    setError('');
    setOutput(null);
    setSteps([]);
    setRunStatus('QUEUED');
    try {
      const response = await fetch(`${API_URL}/assistant/chat`, { method: 'POST', headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }, body: JSON.stringify({ message }) });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail ?? 'Could not start the order run');
      setRunId(body.run_id);
      const stream = await fetch(`${API_URL}/runs/${body.run_id}/stream`, { headers: { Authorization: `Bearer ${token}` } });
      if (!stream.ok || !stream.body) throw new Error('Could not connect to the live agent stream');
      const reader = stream.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let boundary = buffer.indexOf('\n\n');
        while (boundary >= 0) {
          const frame = buffer.slice(0, boundary);
          buffer = buffer.slice(boundary + 2);
          const eventName = frame.match(/^event:\s*(.+)$/m)?.[1]?.trim();
          const dataLine = frame.split('\n').find((line) => line.startsWith('data:'));
          if (dataLine) {
            const data = JSON.parse(dataLine.slice(5).trim());
            if (eventName === 'step') setSteps((previous) => [...previous.filter((step) => step.sequence !== data.sequence), data].sort((a, b) => a.sequence - b.sequence));
            if (eventName === 'complete') {
              setRunStatus(data.status);
              if (data.output) setOutput(data.output);
              if (data.error) setError(data.error);
            }
            if (eventName === 'timeout') setError(data.error);
          }
          boundary = buffer.indexOf('\n\n');
        }
      }
      await readRun(body.run_id, token);
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'The order run failed'); }
    finally { setBusy(false); }
  }

  async function sendForApproval() {
    if (!token || !output || approvalBusy) return;
    setApprovalBusy(true); setApprovalNote('');
    try {
      const items = output.stock_checks.flatMap((check) => {
        const selected = recovery[check.product_id];
        const quantity = selected?.quantity ?? Math.min(Number(check.requested), Number(check.available));
        const productId = selected?.product_id ?? check.product_id;
        return productId && quantity > 0 ? [{ product_id: productId, quantity: String(quantity) }] : [];
      });
      if (!items.length) throw new Error('No matched stock is available to quote.');
      const response = await fetch(`${API_URL}/approvals/orders`, { method: 'POST', headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }, body: JSON.stringify({ items }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail ?? 'Could not create approval request');
      setApprovalNote(`Quotation ${data.quote_id} sent for owner approval ? INR ${(data.total_paise / 100).toFixed(2)}`);
    } catch (reason) { setApprovalNote(reason instanceof Error ? reason.message : 'Could not create approval request'); }
    finally { setApprovalBusy(false); }
  }

  if (!ready) return <main className="grid min-h-screen place-items-center bg-canvas text-sm text-gray-500">Restoring your session…</main>;
  if (!token) return <SignIn/>;

  return <main className="min-h-screen bg-canvas px-4 py-5 text-[#17211c] sm:px-8"><div className="mx-auto max-w-5xl">
    <AppHeader/>
    <section className="mt-8"><Link href="/" className="inline-flex items-center gap-2 text-sm text-gray-500 hover:text-black"><ArrowLeft size={15}/> Dashboard</Link><div className="mt-4 rounded-2xl bg-forest p-6 text-white sm:p-8"><div className="flex items-center gap-2 text-sm text-white/70"><Sparkles size={16} className="text-saffron"/> Customer Order Agent</div><h1 className="mt-3 text-3xl font-medium tracking-[-0.04em]">Understand the order.<br/>Check the real stock.</h1><p className="mt-3 max-w-2xl text-sm leading-6 text-white/70">The order agent extracts the request, matches catalogue entries, and checks unexpired inventory. It does not create an order or change stock.</p></div></section>
    <section className="mt-5 rounded-2xl bg-white p-5 shadow-sm sm:p-7"><div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="font-medium">Customer message</h2><p className="mt-1 text-sm text-gray-500">English, Kannada, Hindi, or mixed text.</p></div><span className="inline-flex items-center gap-1.5 rounded-full bg-[#fff1e2] px-3 py-1.5 text-xs text-[#8c4b0b]"><Languages size={14}/>{llmLabel}</span></div>
      <form onSubmit={submit} className="mt-5"><textarea value={message} onChange={(event) => setMessage(event.target.value)} rows={3} maxLength={4000} className="w-full resize-y rounded-xl border border-gray-200 bg-[#fafafa] p-4 text-sm outline-none focus:border-saffron" aria-label="Customer order message"/><div className="mt-3 flex flex-wrap gap-3"><button type="button" onClick={() => setMessage(DEMO_MESSAGE)} className="rounded-full border border-gray-200 px-4 py-2.5 text-sm hover:bg-gray-50">Try demo message</button><button disabled={busy || !message.trim()} className="inline-flex items-center gap-2 rounded-full bg-forest px-5 py-2.5 text-sm text-white hover:bg-gray-800 disabled:opacity-50">{busy ? <LoaderCircle size={15} className="animate-spin"/> : <Send size={15}/>} {busy ? 'Processing…' : 'Process message'}</button></div></form>
      {error && <p role="alert" className="mt-4 flex items-start gap-2 rounded-xl bg-red-50 p-3 text-sm text-red-700"><CircleAlert size={16} className="mt-0.5 shrink-0"/>{error}</p>}
    </section>
    {(busy || steps.length > 0) && <section className="mt-5 rounded-2xl bg-white p-5 shadow-sm sm:p-7"><div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="font-medium">Live agent pipeline</h2><p className="mt-1 text-xs text-gray-500">Run {runId || 'starting…'}</p></div><span className="rounded-full bg-[#f5f5f5] px-3 py-1.5 text-xs">{runStatus || 'RUNNING'}</span></div><ol className="mt-5 space-y-3">{steps.map((step) => <li key={step.sequence} className="flex items-start gap-3 rounded-xl bg-[#fafafa] p-4"><span className={`mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full ${step.status === 'DONE' ? 'bg-green-50 text-green-700' : step.status === 'FAILED' ? 'bg-red-50 text-red-700' : 'bg-[#fff1e2] text-[#8c4b0b]'}`}>{step.status === 'DONE' ? <Check size={14}/> : step.status === 'FAILED' ? <X size={14}/> : <LoaderCircle size={14} className="animate-spin"/>}</span><div><p className="text-sm font-medium">{step.agent}</p><p className="mt-0.5 text-xs text-gray-500">{step.task}</p>{step.error && <p className="mt-2 text-xs text-red-700">{step.error}</p>}</div></li>)}</ol></section>}
    {output && <section className="mt-5 grid gap-5 lg:grid-cols-2"><article className="rounded-2xl bg-white p-5 shadow-sm sm:p-6"><h2 className="font-medium">Extracted request · {output.language.toUpperCase()}</h2>{output.extracted_items.length === 0 ? <p className="mt-3 text-sm text-gray-500">No order lines were recognized.</p> : <ul className="mt-4 space-y-2">{output.extracted_items.map((item, index) => <li key={`${item.product_text}-${index}`} className="flex justify-between rounded-xl bg-[#fafafa] px-4 py-3 text-sm"><span>{item.product_text}</span><strong className="font-medium">{item.quantity} {item.unit ?? ''}</strong></li>)}</ul>}{output.needs_clarification && <p className="mt-4 rounded-xl bg-[#fff1e2] p-3 text-sm text-[#8c4b0b]">{output.clarification_question ?? 'Please clarify the product or quantity.'}</p>}</article>
      <article className="rounded-2xl bg-white p-5 shadow-sm sm:p-6"><h2 className="font-medium">Catalogue and stock checks</h2>{output.matched_items.map((item, index) => <div key={`${item.extracted.product_text}-${index}`} className="mt-4 rounded-xl bg-[#fafafa] p-4"><p className="text-sm font-medium">{item.extracted.product_text}</p>{item.status === 'matched' ? <p className="mt-1 text-xs text-gray-500">Matched {item.candidates[0]?.name} · {Math.round((item.candidates[0]?.confidence ?? 0) * 100)}% confidence</p> : <div className="mt-2 text-xs text-gray-600">{item.status === 'ambiguous' ? 'More than one catalogue match; choose a product to continue.' : item.status === 'unit_mismatch' ? `Unit mismatch. Catalogue unit: ${'expected_unit' in item ? item.expected_unit : ''}` : 'No catalogue match. Please clarify.'}{item.candidates.length > 0 && <p className="mt-1">Candidates: {item.candidates.map((candidate) => candidate.name).join(', ')}</p>}</div>}</div>)}{output.stock_checks.length > 0 && <div className="mt-4 space-y-2">{output.stock_checks.map((check) => <div key={check.product_name} className="flex justify-between gap-3 rounded-xl border border-gray-100 p-3 text-sm"><span>{check.product_name}</span><span className="text-right">{check.available} / {check.requested} {check.unit}{Number(check.short_by) > 0 && <strong className="ml-2 rounded-full bg-[#fff1e2] px-2 py-1 text-xs text-[#8c4b0b]">Short {check.short_by}</strong>}</span></div>)}</div>}{output.ready_for_recovery && <div className="mt-5 rounded-xl bg-[#fff8ef] p-4"><h3 className="text-sm font-medium">Choose a recovery option for each shortage</h3>{output.stock_checks.filter((check) => Number(check.short_by)>0).map((check) => <div key={check.product_id} className="mt-3"><p className="text-xs text-gray-600">{check.product_name}: short {check.short_by} {check.unit}</p><div className="mt-2 flex flex-wrap gap-2"><button type="button" onClick={()=>setRecovery((previous)=>({...previous,[check.product_id]:{product_id:check.product_id,quantity:Number(check.available),label:'Partial fulfilment'}}))} className="rounded-full border bg-white px-3 py-2 text-xs">Partial ? {check.available} {check.unit} now</button>{check.alternatives.map((alternative)=><button key={alternative.product_id} type="button" onClick={()=>setRecovery((previous)=>({...previous,[check.product_id]:{product_id:alternative.product_id,quantity:Math.min(Number(check.requested),Number(alternative.available)),label:alternative.name}}))} className="rounded-full border bg-white px-3 py-2 text-xs">{alternative.name} ? {Math.min(Number(check.requested),Number(alternative.available))} {alternative.unit}</button>)}</div>{recovery[check.product_id]&&<p className="mt-2 text-xs text-green-800">Selected: {recovery[check.product_id].label}</p>}</div>)}</div>}<div className="mt-5 border-t border-gray-100 pt-4"><button onClick={sendForApproval} disabled={approvalBusy || output.needs_clarification || output.stock_checks.length===0} className="rounded-full bg-forest px-5 py-2.5 text-sm text-white disabled:opacity-40">{approvalBusy ? 'Preparing quotation...' : 'Review quote and send for owner approval'}</button>{approvalNote && <p className="mt-3 text-sm text-gray-600">{approvalNote} ? <a href="/approvals" className="underline">Open Approval Centre</a></p>}</div></article></section>}
    <footer className="px-1 py-8 text-xs text-gray-500">An owner must approve an order before the backend executes it.</footer>
  </div></main>;
}
