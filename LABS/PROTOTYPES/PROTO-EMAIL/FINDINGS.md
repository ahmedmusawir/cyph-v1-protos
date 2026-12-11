# Findings — PROTO-EMAIL (#6)

Written by the engineer. **Not a QA verdict.** The QA Lead's verdict on the candidate is ACCEPTED WITH REWORK, NOT CLOSED (`QA_RECORDS/`). This issue carries that rework; it has not been verified by her. Closure is the QA Lead's. Sections 1 to 5 are the candidate's findings, with evidence paths now pointing at the current run; section 6 is new. Everything below is about a **simulated** provider on one machine with synthetic data.

## 1. What was shown

Each line names the checks in `fixtures/expected/` and `evidence/run_2026-12-08_rw1/campaign_*/actual/`. "Provider" means the simulator. Its counts are taken from the simulator, not from the ledger.

| # | Shown | Checks |
|---|---|---|
| F-1 | One send per (report, report version, normalized recipient). `Billing@PBM-One.Example ` and `billing@pbm-one.example` are one pair: one ledger record, one provider call, one message | A02.1, A02.2 |
| F-2 | A changed report version to the same recipient is a new send, sent once, linked to the earlier one | A03.1–A03.5, versions A03.v1, A03.v2 |
| F-3 | An intentional resend of the same version is refused; no automatic path creates one | A04 |
| F-4 | Accepted with the answer lost, and never received, both leave the record UNRESOLVED. The ordinary automatic pass and a repeated request send nothing | T01.1, T02.1, T03.1, T04.1 |
| F-5 | Each timeout kind resolves to exactly one provider message, by a same-key retry and by a status query | T01.2, T02.2, T03.2, T04.2, T04.3 |
| F-6 | A worker killed after the provider call and before recording leaves the record claimed, then UNRESOLVED after the claim lease. It is not sent again. Provider holds one message | K01.1–K01.4; also K02.1–K02.3 (killed before the call) |
| F-7 | Two worker processes released together on the same pair, 200 trials: exactly one provider call, one message and one ledger record in every trial. Separately: a second database session's claim waits on the first one's row lock and then loses | C01, C02 |
| F-8 | Once the simulator has forgotten the key, the ledger still prevents a second message. The simulator itself would have created one (S03.2) | T08, T05.1, T05.2 |
| F-9 | A permanent rejection is final and keeps the provider's reason. A temporary one is retried with the same key, at most 3 times. An unreadable answer is UNRESOLVED, never a clean failure | R01, R05; R02, R03; R04, R06 |
| F-10 | Acceptance and delivery are separate fields and words. Delivery reports are handled when duplicated, out of order, about an unknown message, and when they arrive before acceptance is known. A bounce does not cause a resend | E01–E10, Z08, Z11–Z13 |
| F-11 | All 45 forbidden state moves are refused by a database trigger, even for the table owner, with the state unchanged. All 11 allowed moves occur in the run. A human decision cannot establish delivery | `transitions.csv` |
| F-12 | The runtime role cannot insert, update, delete or truncate any ledger table (32 attempts on 8 tables, plus 5 privilege probes). After each, the ledger hash and the simulator's counts are unchanged | `writes.csv` |
| F-13 | Cross-pharmacy pairings, real-looking recipients and malformed recipients are refused before anything is queued: no ledger change, no provider call | A07.1–A07.4, A08.1–A08.4, A09.1–A09.3 |
| F-14 | A non-local transport target is refused before any socket is created. A provider key offered in the environment is found nowhere afterwards | A10.1–A10.7, Z10 |
| F-15 | The prepared message carries From, the pharmacy's own Reply-To, recipient, subject and the report hash; link and attachment modes both work; the ledger keeps the hash of the rendered message; report content is in no log and not in the ledger | A05, A06, B01, `prepared.csv`, Z09 |
| F-16 | Two campaigns from an empty database give identical outcome files (16 in the candidate, 19 now). The controls are caught (three in the candidate, four now) | `campaign_comparison.txt`, control logs |
| F-17 | **RW-1.** A status query that gets no answer, or an unreadable answer, settles nothing: the send stays UNRESOLVED; neither the query nor the automatic pass makes a send call, at once, after the retry delay, or an hour later; the provider's counts for the pair do not move. A later clean status query resolves it to exactly one message. Shown for both timeout kinds inside and after the key window, and for abandoned claims | `status_faults.csv` Q01–Q07, `simulator_status.csv` Q00.1–Q00.3 |

## 2. Counts from the simulator (campaign 1; campaign 2 identical)

As at the candidate's totals (`totals.csv`, taken before section Q runs; unchanged from the candidate):

| Counter | Value |
|---|---|
| Send calls the simulator received | 255 |
| Send calls dropped before the simulator received them | 5 |
| Status queries | 10 |
| Messages the simulator holds | 241 |
| Most messages held for any one ledger key | 1 |
| Ledger records with a provider identifier that match exactly one held message | 233 of 233 |
| Held messages with no ledger record | 6, all from the simulator rule tests (S01–S06), which bypass the ledger on purpose |
| Provider calls the ledger says it started / calls the simulator saw or dropped for ledger keys | 249 / 249 |

Calls and messages differ by design: a call can be rejected, dropped, or repeated under the same key.

At the end of the run, after section Q (`totals_rw1.csv`):

| Counter | Value |
|---|---|
| Send calls the simulator received | 263 |
| Send calls dropped before the simulator received them | 7 |
| Status queries | 34, of which 16 got no usable answer |
| Messages the simulator holds | 249 |
| Most messages held for any one ledger key | 1 |
| Ledger records with a provider identifier that match exactly one held message | 241 of 241 |
| Provider calls the ledger says it started / calls the simulator saw or dropped for ledger keys | 259 / 259 |

The difference from the first table is section Q: 7 new sends (7 calls received, 2 dropped, 7 messages, 24 status queries), and 1 call and 1 message for the state-matrix seed that had been left parked and is sent openly at the start of section Q (Q00.0).

## 3. Observations

- **O-1. The provider's idempotency key alone does not stop duplicates.** With the ledger's duplicate check removed (control 2), a repeated request after the key window produced a second message (T08: 2 held), and a repeated request after a never-received timeout produced a message the ledger did not expect (T03.1). Inside the window the provider's key did hold the message count at one, but every duplicate still cost a second provider call.
- **O-2. Treating a timeout as a failure is harmless only while the key is remembered.** With control 3, the resend inside the window was absorbed by the simulator's key (T01.1: 2 calls, 1 message). After the window it produced a second message (T05.1: 2 held). A never-received timeout was simply sent, which looks right but was not decided by evidence (T03.1, T04.1, T09).
- **O-3. A lost answer leaves the sender without the provider's message identifier.** Every status-query resolution here depends on looking the message up by our own reference. That is a simulator-only assumption (`SIMULATOR_ASSUMPTIONS.md` A-5).
- **O-4. A delivery report can arrive for a message the ledger cannot link.** E07 (unknown message) and E10 (the send accepted by human decision, which has no provider identifier) stay recorded as PENDING_LINK. Nothing alerts anyone.
- **O-5. One address on two pharmacies' lists is allowed** (B02). The boundary enforced is the pharmacy's own list, Reply-To and report.
- **O-6. A killed worker's claim blocks that send for the lease time** (300 simulated seconds), then it becomes UNRESOLVED and needs reconciliation even when no provider call was made (K02).

## 4. What is NOT proven (E-14)

None of these is closed by this prototype. All carry forward to Phase 6.

1. The real provider's idempotency behaviour: whether it has keys at all, how long it keeps them, what it does with a changed body, with concurrent calls, and with a key first used on a rejected call.
2. Real delivery, bounce and complaint reporting, and its **authenticity**. The simulator's reports are unsigned and trusted.
3. Sender-domain setup (SPF, DKIM, DMARC) and the production sending domain.
4. The per-pharmacy Reply-To as real mail clients treat it.
5. Attachment size limits.
6. The PDF. The "report" here is a four-line placeholder text file.
7. Attachment versus link. Both are represented; neither is chosen.
8. Whether patient data may pass through the provider at all.
9. Who may authorise a resend; how long a send may stay unresolved before a person is alerted; the preview-and-confirm step; bounce feedback into PBM address corrections.
10. Performance, volume, provider rate limits, and behaviour with more than two workers.
11. Any PostgreSQL version other than 17.12, any `psql` other than 19.0, any Python other than 3.12.3, any machine other than the engineer's VM.

## 5. Limits of the proof itself

- **L-1. The database enforces the state rules and the keys. It does not check that what the worker reports is true.** The runtime role can call `record_outcome` or `resolve_unresolved` with an invented provider message identifier, or `ingest_event` with an invented delivery report. A false "accepted" would mean a report that is never sent, not a duplicate. The worker is trusted to report what the provider said.
- **L-2. The owner role and a superuser are not bound by privileges.** Triggers stop the owner from making a forbidden move, deleting or truncating, but the owner can drop a trigger, and can insert rows directly. Control 2 does exactly that kind of thing on purpose.
- **L-3. Time is supplied by the caller.** Every function takes the simulated time as an argument. A product version would use the database clock. The retry delay, claim lease and key window are therefore proven as logic, not as real timing. **The QA Lead showed the consequence (QF-E1): a worker with a stale clock got a same-key retry through after the provider had forgotten the key, and the provider held two messages.**
- **L-4. Concurrency evidence is 200 trials of two processes** released together through a pipe, plus one deterministic lock demonstration. Which worker made the call split 110 to 90 and 106 to 94 in the candidate's campaigns, and 106 to 94 and 101 to 99 in this issue's, so the race was live. It is not a proof for all interleavings; the guarantee rests on the row lock and the uniqueness constraints.
- **L-5. The crash cases use a test hook** (`--hold`) inside the worker to stop it at a known point before the kill. The kill itself is a real SIGKILL of a separate process.
- **L-6. Control 3 runs a temporary copy of the module** with one file replaced. Control 2 changes the installed schema in the dedicated database and is removed by the next reset.
- **L-7. The clean-extraction check ran on the same VM** that built the package.
- **L-8. Documentation references for the simulator's rules were recalled, not opened** (no network). See `SIMULATOR_ASSUMPTIONS.md`.

## 6. The QA Lead's verdict on the candidate, and what this issue does about it

Verdict of 2026-12-08: **ACCEPTED WITH REWORK. NOT CLOSED.** The file is in `QA_RECORDS/`, unchanged. What follows in 6.1 to 6.3 is **the QA Lead's work, summarised by the engineer**. The engineer did not rerun her probes.

### 6.1 What the QA Lead reproduced

On PostgreSQL 16.15, `psql` 16.15, Python 3.13.18, local socket, a newly initialised server, from a clean extraction: offline verification passed; `RUN_ALL: ALL OK`; 279 of 279 in both campaigns; all 16 outcome files byte-identical to the engineer's; the three shipped controls caught; the package unchanged by the run. She found no defect in the ledger, the sender or the simulator.

### 6.2 The QA Lead's independent checks

| Her probe | Her result |
|---|---|
| QA-1. Six workers at once on one pair, 30 trials, six spellings of the same address | every trial: one ledger record, one provider call, one message. Five of the six workers each won some trials |
| QA-2. Four workers reconciling one unresolved send at once, both timeout kinds, retry only and retry mixed with status query | always one message, one winner, the rest refused. Extra same-key calls were made: QF-E2 |
| QA-3. Version A, then B, then A again; then A in the other delivery mode | two messages in total; the third and fourth requests reuse the existing record |
| QA-4. A permanently rejected pair requested again | reused, no call, zero messages |
| QA-5. 36 direct attacks as the runtime role (every write verb on the ledger and settings, internal functions, disabling or dropping the trigger, replacing a function, borrowing the owner role, shadow tables, illegal use of every operation on an accepted send, a real-looking recipient, a look-alike domain, two addresses in one field, a header injection, three cross-pharmacy pairings) | 36 of 36 refused; ledger hash and provider totals unchanged |
| QA-8. Status query while the provider is unreachable, both timeout kinds | stays unresolved; the automatic pass makes zero calls, then and later. **Her words: the real code is correct** |
| Twelve defects planted one at a time, the package's suite run against each | **eleven caught; one not caught** |

The one not caught is the reason for RW-1: with one line of `op_reconcile` changed, a status query that timed out or returned rubbish was read as "never received", and the automatic pass sent again. The candidate's suite passed with it in place, because the candidate's simulator could not fail a status query.

### 6.3 The QA Lead's findings carried forward

| ID | Finding (hers) | Status here |
|---|---|---|
| QF-E1 | A wrong clock defeats the key-expiry guard: with a stale clock she got two provider messages for one pair | Recorded. Not fixed: time is still supplied by the caller (L-3). Phase 6 must take time from the database |
| QF-E2 | Reconciliation is not single-flight: four reconcilers made four same-key calls; one message only because the simulator serialises calls and honours the key | Recorded. Not fixed. See `SIMULATOR_ASSUMPTIONS.md` A-11 |
| QF-E3 | The claim lease must outlast the longest provider call. Reasoned from the code, not tested | Recorded. Not tested here either. The lease is a placeholder (OE-15) |
| QF-E4 | A forged delivery report is applied: as the runtime role she reported a bounce and the record became BOUNCED; no resend followed | Recorded. This is L-1 made concrete. Report authenticity is a Phase 6 requirement |
| QF-E5 | Three behaviours need a product decision: a report that changes back is not sent again; the other delivery mode is ignored; a permanent rejection ends the pair | OE-19, OE-20, OE-21 |

Her judgment on the engineer's design decisions D-1 to D-9: accepted for the prototype; D-1 stays open as OE-11 and is, in her words, the riskiest against a real provider.

### 6.4 What this issue adds (RW-1), by the engineer

- The simulator can now fail a status query: no answer, and an unreadable answer (`simulator_status.csv` Q00.1, Q00.2).
- Seven new cases, 31 checkpoints (`status_faults.csv`): accepted-answer-lost and never-received, each inside and after the key window (Q01–Q04); abandoned claims after a kill, with and without a provider call, and after the key window (Q05–Q07). In each: two failed status queries, the automatic pass at once, after 60 s and after a further 3,600 s, then a clean query.
- In all seven, across the three checkpoints before the clean query: state UNRESOLVED, automatic pass 0 calls, provider calls, drops and messages for the pair unchanged. After the clean query: exactly one message in every case (for the three where the provider never had the message, after the one bounded retry).
- **The sender was not changed.** `scripts/pem/worker.py`, `scripts/pem/classify.py` and both SQL files have the same SHA-256 as in the candidate.
- Control 4 plants the QA Lead's line and is caught on all seven cases by a provider-side count: a second send call where the provider already held the message (Q01.3, Q05.3), a second message after the key window (Q03.3, Q07.3), and a message sent on no evidence (Q02.3, Q04.3, Q06.3).
- The candidate's 279 expectations are unchanged; 48 were added.

Limit of the new evidence: it ran on the engineer's runtime only, and the failed status query is, like every other fault, scripted in the simulator.
