# Phase 6 transfer — what the receiving phase gets, and must not assume

From PROTO-EMAIL (#6), candidate v1.0. Not accepted yet: acceptance and closure are the QA Lead's.

## 1. What transfers

| Item | Where | Use |
|---|---|---|
| The send key: report identity, report-content hash, normalized recipient | `sql/10_schema.sql` (`send_pair_key`), `email.request_send` | One record per key; a repeat request returns the existing record |
| The state matrix as a database trigger | `sql/10_schema.sql` (`send_guard`) | Every move not listed in contract v1.0 is refused for every role |
| Writes only through functions; the runtime role holds SELECT and EXECUTE only | `sql/20_functions.sql` | SECURITY DEFINER, owner `cyph_pem_owner`, `search_path = pg_catalog, pg_temp` |
| The claim: one UPDATE that moves PREPARED to CLAIMED | `email.claim` | Two senders, one call |
| UNRESOLVED as a first-class state, with three recorded ways out | `email.begin_reconcile_retry`, `email.resolve_unresolved` | No blind resend |
| Call intent recorded before the provider call | `email.begin_provider_call` | After a crash the ledger knows a call may have been made |
| Delivery reports as an append-only inbox, linked later if they arrive early | `email.ingest_event`, `email.provider_event` | Duplicates, disorder and unknown messages are harmless |
| The test method: count at the provider; planted defects; simulated clock | `scripts/campaign.py`, `scripts/control_planted_defects.py` | Reusable against a provider sandbox |

## 2. What Phase 6 must not assume

1. **That the real provider behaves like the simulator.** Every simulator rule is an assumption (`SIMULATOR_ASSUMPTIONS.md`). Four are simulator-only: a rejected call does not bind the key (A-4), lookup by our own reference (A-5), "not found" means "not received" (A-6), and no two calls inside the provider at once (A-11).
2. **That the provider's idempotency key is a safety net.** It expires. The ledger is the first guard (finding O-1).
3. **That the status-query path exists.** It needs a provider lookup by a sender-supplied reference (OE-12).
4. **That delivery reports are authentic.** Nothing verifies them here.
5. **That the numbers are right.** Retry bound, delays, lease and key window are placeholders (OE-15).
6. **That trim-and-lowercase is enough** to identify a recipient (OE-16).
7. **That the worker is honest.** The database does not verify what the worker says the provider answered (limit L-1).
8. **That time works as tested.** Functions take the time as an argument (limit L-3).

## 3. Open items carried forward (contract v1.0, "Handoff and acceptance")

| Item | Status here |
|---|---|
| Real provider idempotency | Not tested. Simulated under stated assumptions |
| Delivery-event authenticity | Not modelled |
| Sender-domain setup | Not touched |
| Reply-To behaviour in real clients | Not tested. The header value is set per pharmacy and checked at the simulator only |
| Attachment size limits | Not tested. Placeholder attachment of a few hundred bytes |
| Final PDF | Not built. Placeholder text file |
| Attachment versus link | Both represented behind `delivery_mode`; neither chosen |
| Whether patient data may pass through the provider | Not decided. No patient data was used |
| Resend authority | Open. Resend is disabled |
| Unresolved alert timing | Open. Nothing alerts |
| Preview and confirmation | Not built |
| Bounce feedback into PBM address corrections | Not built. A bounce is recorded and causes no resend |
| Production sending domain | Open |

Further decisions raised by the build are OE-11 to OE-18 in `OPEN_DECISIONS.md`.

## 4. If Phase 6 reuses the suite against a provider sandbox

Replace `scripts/pem/transport.py` and the simulator; keep the ledger and the checks. The checks that will need the provider's cooperation are the two timeout fixtures (a way to lose an answer and to drop a call), key expiry (a way to pass 24 hours, or a shorter sandbox window) and the message count per key (a way to list what the provider holds). Where the sandbox cannot do these, say so rather than drop the check.

## 5. From the QA Lead's verdict of 2026-12-08 (QF-E1 to QF-E5)

These are the QA Lead's findings, from her own probes of the candidate. The engineer did not reproduce them; they are recorded as she stated them. None is fixed in this prototype: the verdict asked for them to be recorded, and the sender's behaviour was not to be changed.

| ID | Finding | What Phase 6 must do |
|---|---|---|
| QF-E1 | **A wrong clock defeats the key-expiry guard.** Time is supplied by the caller. The QA Lead sent a message whose answer was lost, let the provider forget the key, and retried through a worker with a stale clock. The ledger allowed the same-key retry and the provider then held **two** messages for the pair. With the honest clock the retry was refused | Take time from the database, never from the caller |
| QF-E2 | **Reconciliation is not single-flight.** Four workers reconciling one unresolved send made four same-key calls. One message resulted, but only because the simulator handles one call at a time and honours the key. The ledger stops a second caller at claim time, not at reconcile time | Let one reconciler at a time through, in the ledger |
| QF-E3 | **The claim lease must outlast the longest provider call.** Reasoned from the code, not tested. If a live worker's claim is recovered while its call is in flight, a status query can say "not found", the retry is sent, and the first call lands afterwards. One message then depends on the provider's key alone | State the rule and enforce it where the numbers are set |
| QF-E4 | **A forged delivery report is applied.** As the runtime role the QA Lead reported a bounce for an accepted send and the record became BOUNCED. No resend followed. Limit L-1 made concrete | Authenticate delivery reports |
| QF-E5 | **Three behaviours need a product decision:** a report that changes back to earlier content is not sent again; the same pair in the other delivery mode is ignored; a permanent rejection ends the pair for good | OE-19, OE-20, OE-21 in `OPEN_DECISIONS.md` |

Rework RW-1 adds one more thing Phase 6 must keep: **a status query that gets no usable answer settles nothing.** The send stays unresolved and nothing is sent. The suite now tests that (section Q) and control 4 shows the test bites.
