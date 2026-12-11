# Simulator assumptions (E-12)

The simulator (`scripts/provider_sim.py`) stands in for a mail provider. **Every rule below is an assumption about a real provider. None is a proven fact.** No real provider was contacted. The product code in this repository names no mail provider library, so there is no "the provider" to model yet.

**About the references.** The engineer was not allowed network access. The documentation below is cited **from memory and was not opened during this work**. Titles, URLs and details may be out of date or wrong. Each must be read again against the chosen provider before anything is built on it.

## The rules the simulator follows

| # | Rule | Shown by | Status |
|---|---|---|---|
| A-1 | The same key with the same message, inside the retention window, returns the first answer and creates no second message | S01, S03.1 | Assumption. Informed by R-1, R-2, R-3 |
| A-2 | The same key with a different message, inside the window, is refused as a conflict; nothing is stored | S02 | Assumption. Informed by R-1, R-2, R-3 |
| A-3 | After the retention window (86,400 simulated seconds) the key is forgotten. The same key then creates a **new** message | S03.2 | Assumption. The 24 hours is informed by R-1 and R-2. This is the rule that makes E-13 necessary |
| A-4 | A key is remembered only for a call that stored a message. A rejected call does not bind the key | S06 | **Simulator-only.** R-2 documents the opposite for its own service (the first result is kept even when it is an error). Unknown for mail providers |
| A-5 | A held message can be looked up by the sender's own reference (here: the idempotency key), and that lookup still works after the key window | S04 | **Simulator-only.** Real providers look a message up by *their* identifier, which is exactly what the sender lacks after a lost answer. Whether a real provider can search by a sender-supplied tag or header must be checked |
| A-6 | A status lookup that finds nothing means the provider never received the message | T04, R06, K-path | **Simulator-only.** A real lookup may lag behind acceptance. Treating "not found" as "not received" too early could cause a duplicate |
| A-7 | Delivery reports (delivered, bounced, complained) arrive later, may repeat, may arrive out of order, and carry the provider's message identifier | E01–E10 | Assumption. Informed by R-4 |
| A-8 | A delivery report is trusted as coming from the provider | — | **Not modelled.** The simulator's reports are not signed. Authenticity is open (E-14) |
| A-9 | The two timeouts look the same to the sender: no answer | S05.1, S05.2 | By construction (E-6) |
| A-10 | An unreadable answer may or may not mean the message was stored | R04, R06 | By construction (E-10) |
| A-11 | Two calls never run inside the provider at the same moment (the simulator handles one call at a time) | — | **Simulator-only.** R-1 and R-3 describe a separate "request still in progress" conflict for concurrent calls with one key. Not modelled. The ledger prevents the second call from being made at all (C01) |
| A-12 | A status query can itself fail: no answer, or an unreadable answer (added by rework RW-1) | Q00.1, Q00.2 | By construction. The candidate's simulator always answered a status query cleanly; that was the gap the QA Lead found |

## What our own ledger adds, independent of these rules

Duplicate prevention does not rely on A-1 or A-3. The ledger holds one record per (report, report version, normalized recipient) and makes one provider call per record unless the database allows a retry. T08 and T05 show no second message after the simulator has forgotten the key. Control 2 removes the ledger's duplicate check and shows what the provider's key alone does **not** prevent (T08: two messages).

The ledger uses a shorter window than the simulator for same-key reconciliation: 82,800 s against 86,400 s. The 3,600 s margin is a prototype choice, not a derived value.

## References (recalled, not opened; verify)

| # | Source | What it informed |
|---|---|---|
| R-1 | Resend documentation, "Idempotency Keys" (`https://resend.com/docs/dashboard/emails/idempotency-keys`): `Idempotency-Key` header on sending; keys kept 24 hours; same key with a different payload returns HTTP 409 `invalid_idempotent_request`; a call still in progress returns HTTP 409 `concurrent_idempotent_requests` | A-1, A-2, A-3, A-11 |
| R-2 | Stripe API reference, "Idempotent requests" (`https://docs.stripe.com/api/idempotent_requests`): the first result for a key is saved and replayed, including errors; keys may be removed after at least 24 hours; same key with different parameters is an error. Not a mail provider; cited as the best-known description of the pattern | A-1, A-2, A-3; contradicts A-4 |
| R-3 | IETF HTTP API working group draft, "The Idempotency-Key HTTP Header Field" (`draft-ietf-httpapi-idempotency-key-header`): the server publishes its own expiry policy; suggests a conflict answer for a concurrent retry and an "unprocessable" answer for a key reused with a different payload | A-1, A-2, A-11; shows the status codes differ between providers |
| R-4 | Resend documentation on webhooks (event types such as `email.delivered`, `email.bounced`, `email.complained`; signed deliveries; retries on failure) | A-7, A-8 |
| R-5 | RFC 2606 and RFC 6761 (reserved names: `example.com`, `example.net`, `example.org`, `.test`, `.example`, `.invalid`) | E-18, the reserved-domain rule in `sql/10_schema.sql` |

To the engineer's knowledge, several widely used mail providers document **no** idempotency key for sending at all. That is also unverified. If the chosen provider has none, A-1 to A-3 do not apply and the ledger is the only guard.
