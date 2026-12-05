# Two-minute demo

The judge-facing workflow page is available at `/demo` and from the authenticated navigation as **Judge guide**. It explains the customer order, assistant message, approval, bill, inventory, watcher, analytics, and demo limitations.

1. Start PostgreSQL/API/frontend as described in the README and run migrations + seed.
2. Open `/` to show the public landing page. The hero scenario is explicitly labeled Demo data.
3. Open `/app`, sign in as the seeded owner, then open `/assistant`.
4. Keep the demo message `10 kg rice mattu 5 litre oil kodi.` and process it. Point out language detection, extracted lines, matching candidates, and the live Order Agent / Product Matching / Inventory Service progress. The assistant only extracts facts and reads stock.
5. For the seeded shortage, select partial oil fulfillment or an available alternative. Choose “Review quote and send for owner approval”. The quotation shows paise-derived prices and GST.
6. Open `/approvals`, inspect/download the PDF, then approve. The backend locks/rechecks stock and writes order, FEFO movements, and audit log. The completed approval now offers both the quotation PDF and an order-backed bill/tax invoice PDF with item quantities, unit prices, per-line GST, invoice/order numbers, subtotal, and total. Open `/inventory` to see updated quantities.
7. Open `/agents` and use “Run watcher now”. Review any low-stock/expiry findings and deduplicated pending purchase-order drafts; no supplier is contacted.
8. Open `/analytics` and `/finance` for deterministic summaries. `/settings` runs an isolated safety simulation of repeated approval and stale-stock rejection.

## Judge demo mode

The seeded owner dashboard includes a **Judge demo mode** panel with the customer shop link and a **Restore demo data** action. Use a private browser window for the customer side. Restoring clears the seeded demo store's orders, approvals, sales, custom products, inventory, audit history, agent activity, and expenses, then reloads the sample catalog and stock. It preserves the demo owner sign-in and store settings. This action is restricted to the seeded `vyaparflow-demo` store and is not available for registered customer stores.

If no LLM API key is configured, show the `Offline parser (no LLM key)` badge. It is a deterministic parser, not a hosted model. Supplier delivery and messaging are simulated and are never reported as completed integrations.

## Customer-side walkthrough

1. For a clean walkthrough, open `/register` and create an owner account with the business and owner details you want to show. The seeded `owner@vyaparflow.local` account is available for the preloaded demo store.
2. Open `/inventory`. Add products with names, units, prices and GST, then use **Receive stock** to enter batch number, quantity, purchase date, and optional expiry. The customer catalogue reads this live stock.
3. Open `/settings` to set the customer-facing shop name. Use **Preview shop** or share the shop link with the customer on the same running computer.
4. In the customer shop, choose products, enter the customer's name, phone, and preferred language, then request a quotation. The backend checks the live catalogue and stock and saves a pending owner approval.
5. Open `/approvals` as the owner. Review the customer and items, download the quotation, then approve and execute the order.
6. Return to the customer's tracking link. It changes to **Order confirmed** and provides the bill PDF. The bill is backed by the executed order and labels payment as not recorded.

## WhatsApp order flow

1. In `/settings`, enter the public WhatsApp Business phone number and Cloud API phone number ID. The customer shop shows a **Send order on WhatsApp** button that opens WhatsApp with the customer's cart, name, and phone prefilled.
2. For automatic processing, configure `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_API_VERSION`, and a public HTTPS `PUBLIC_BASE_URL` in `backend/.env`. Register the Settings webhook URL in the Meta app and subscribe to the `messages` webhook field.
3. An incoming text message is signature-checked, saved once, passed through the same multilingual extraction, matching, and inventory workflow, and replied to with stock options or a quotation link. When stock is available, a pending approval appears in the owner's Approval Centre; the owner can receive a separate WhatsApp alert. Approval/rejection updates are sent back to the customer.
4. Without Meta Cloud API credentials and a reachable HTTPS callback, the WhatsApp handoff link still opens with the order text, but automatic inbound processing and replies are unavailable. The owner can copy a received message into `/assistant` during a local-only presentation.

The shop and API can run on localhost for a same-computer presentation. Meta cannot call a localhost webhook; live WhatsApp automation requires a reachable HTTPS URL.
