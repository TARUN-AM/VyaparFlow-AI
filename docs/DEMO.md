# Two-minute demo

1. Start PostgreSQL/API/frontend as described in the README and run migrations + seed.
2. Open `/` to show the public landing page. The hero scenario is explicitly labeled Demo data.
3. Open `/app`, sign in as the seeded owner, then open `/assistant`.
4. Keep the demo message `10 kg rice mattu 5 litre oil kodi.` and process it. Point out language detection, extracted lines, matching candidates, and the live Order Agent / Product Matching / Inventory Service progress. The assistant only extracts facts and reads stock.
5. For the seeded shortage, select partial oil fulfillment or an available alternative. Choose “Review quote and send for owner approval”. The quotation shows paise-derived prices and GST.
6. Open `/approvals`, inspect/download the PDF, then approve. The backend locks/rechecks stock and writes order, FEFO movements, and audit log. Open `/inventory` to see updated quantities.
7. Open `/agents` and use “Run watcher now”. Review any low-stock/expiry findings and deduplicated pending purchase-order drafts; no supplier is contacted.
8. Open `/analytics` and `/finance` for deterministic summaries. `/settings` runs an isolated safety simulation of repeated approval and stale-stock rejection.

If no LLM API key is configured, show the `Offline parser (no LLM key)` badge. It is a deterministic parser, not a hosted model. Supplier delivery and messaging are simulated and are never reported as completed integrations.
