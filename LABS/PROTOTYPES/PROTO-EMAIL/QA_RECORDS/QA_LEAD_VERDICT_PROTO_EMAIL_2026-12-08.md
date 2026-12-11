# QA Lead Verdict — PROTO-EMAIL (#6) candidate v1.0

**Date:** 2026-12-08
**Issued by:** the QA Lead
**To:** Director, the Engineer
**Verdict:** **ACCEPTED WITH REWORK. NOT CLOSED.**

One gap in the test suite on the property the Director named: an unresolved timeout must not trigger a blind resend. The sender's code is correct there. The suite does not protect it. No defect was found in the ledger, the sender or the simulator.

## 1. Candidate reviewed

| Item | Value |
|---|---|
| File | `PROTO_EMAIL_HANDOFF_CANDIDATE_v1_0.zip` |
| SHA-256 | `ef704a215c03ecfb20e8c30437d94dd5f9125128a9309615ac71036ef4000d8b` |
| Size | 527,896 bytes; 158 files, 157 in `SHA256SUMS.txt`, all verified |
| Graded against | CONTRACT.md v1.0 and the QA Lead's scope review E-1 to E-22 (`cfdf944b…f9770`, present unchanged in the package) |

## 2. What I verified myself

Runtime: PostgreSQL 16.15, psql 16.15, Python 3.13.18, local socket, a newly initialised throwaway server, clean extraction outside any repository. The engineer's runtime was PostgreSQL 17.12, psql 19.0, Python 3.12.3. **The package now has two runtimes behind it.**

| Check | Result |
|---|---|
| ZIP checksum against the sidecar; internal manifest | match; 157 of 157; no env, git or credential files |
| Offline replay from the ZIP alone | VERIFY_OFFLINE: ALL OK |
| Full run on my fresh database | RUN_ALL: ALL OK. 279 of 279 in both campaigns. Guard self-test and identity control pass |
| Three shipped controls | wrong expectation caught on exactly one check; both planted defects caught on every named case by the provider-side count; real code restored |
| My outcome files against the shipped ones | all 16 byte-identical, both campaigns |
| Package unchanged by the run | 157 of 157 still OK |

### My own probes (not the package's suite)

Counts taken by my own reading of the simulator's journal.

| Probe | Result |
|---|---|
| QA-1. Six workers at once on one pair, 30 trials, six spellings of the same address (case, spaces, tabs) | every trial: one ledger record, one provider call, one message. Five of the six workers each won some trials, so the race was live |
| QA-2. Four workers reconciling one unresolved send at once, both timeout kinds, retry only and retry mixed with status query | always one message, one winner, the rest refused. See QF-E2 for the extra calls |
| QA-3. Version A, then B, then A again; then A in the other delivery mode | two messages in total. The third and fourth requests reuse the existing record |
| QA-4. A permanently rejected pair requested again | reused, no call, zero messages |
| QA-5. 36 direct attacks as the runtime role: every write verb on the ledger and the settings, internal functions, disabling or dropping the trigger, replacing a function, borrowing the owner role, shadow tables, illegal use of every operation on an accepted send, a real-looking recipient, a look-alike domain, two addresses in one field, a header injection, three cross-pharmacy pairings | 36 of 36 refused. Ledger hash and provider totals unchanged |
| QA-8. Status query while the provider is unreachable, both timeout kinds | stays unresolved; the automatic pass makes zero calls, then and later. **The real code is correct** |

### Twelve defects I planted, one at a time

The package's suite was run against each. Eleven were caught: address not lower-cased; key expiry ignored; any pharmacy's recipient accepted; duplicate delivery report not detected; claim lease ignored; automatic pass retrying unresolved sends; retry bound raised; unreadable answer treated as a temporary rejection; permanent rejection treated as temporary; any domain allowed; a bounce accepted after delivery.

**One was not caught.** See RW-1.

## 3. Rework required

### RW-1 — the suite does not test a status query that gets no usable answer

Planted defect M3, in `scripts/pem/worker.py`, `op_reconcile`, status branch: the line `elif kind == "reply" and reply.get("found") is False:` changed to `elif not (kind == "reply" and reply.get("found") is True):`. With it, a status query that times out or returns rubbish is read as "the provider never received it". The send becomes a temporary rejection and the automatic pass sends it again. For a message the provider already holds, after the key window, that is a duplicate. **The suite passed with this defect in place** (apart from the four totals rows that move only because I shortened the concurrency trials for speed).

Cause: the simulator's faults apply to send calls only. A status query always answers cleanly. `STILL_UNRESOLVED` occurs once in the whole run, for a same-key retry, never for a status query.

Required:

1. The simulator can fail a status query: no answer, and an unreadable answer.
2. New cases, for both timeout kinds (accepted with the answer lost; never received), inside the key window and after it: the status query gets no usable answer. Expected: the send stays UNRESOLVED; no send call is made by the query or by the automatic pass, at once or after the retry delay; the provider count for the pair is unchanged. Then a later clean status query resolves it to exactly one message.
3. The same for an abandoned claim after a crash (the K path).
4. Planted defect M3 above must make the suite fail on named cases, judged by the provider-side count. Add it as a fourth control or show it another way. I will rerun it.
5. Existing expectations stay unchanged. Additions only.

### RW-2 — records and re-issue

1. `DEPENDENCIES.md` and `RESTORE_WITHOUT_REPOSITORY.md`: add the QA Lead's runtime as tested (PostgreSQL 16.15, psql 16.15, Python 3.13.18, socket mode).
2. `QA_RECORDS/`: add this verdict unchanged, with its SHA-256.
3. `FINDINGS.md` and `PHASE_6_TRANSFER.md`: add QF-E1 to QF-E5 below, and summarise my independent checks, attributed to the QA Lead.
4. `OPEN_DECISIONS.md`: add the three product questions in QF-E5.
5. Re-issue as `PROTO_EMAIL_HANDOFF_FINAL_v1_0.zip` with rebuilt checksums, sidecar and a fresh clean-extraction transcript. Do not claim closure.

## 4. Findings to carry forward (no rework beyond recording them)

- **QF-E1 — a wrong clock defeats the key-expiry guard.** The package says time is supplied by the caller (L-3). The consequence is not stated: I sent a message whose answer was lost, let the provider forget the key, and retried through a worker with a stale clock. The ledger allowed the same-key retry and the provider then held **two** messages for the pair. With the honest clock the same retry was refused. The product must take time from the database, never from the caller.
- **QF-E2 — reconciliation is not single-flight.** Four workers reconciling one unresolved send made four same-key calls to the provider. One message resulted, but only because the simulator handles one call at a time and honours the key. The ledger stops a second caller at claim time; it does not at reconcile time. Phase 6 should let one reconciler at a time through, in the ledger.
- **QF-E3 — the claim lease must outlast the longest provider call.** Reasoned from the code, not tested. If a live worker's claim is recovered while its call is still in flight, a status query can say "not found", the retry is sent, and the first call lands afterwards. One message then depends on the provider's key alone. State the rule and enforce it where the numbers are set.
- **QF-E4 — a forged delivery report is applied.** As the runtime role I reported a bounce for an accepted send and the record became BOUNCED. No resend followed. This is limit L-1 made concrete, and the reason report authenticity is a Phase 6 requirement.
- **QF-E5 — three behaviours that need a product decision.** (a) A report that changes and then changes back to earlier content is not sent again, because that exact version already went to that recipient. (b) Asking for the same pair in the other delivery mode is ignored; the first mode stands. (c) A permanent rejection ends that pair for good; the only way out would be a resend, which is disabled.

## 5. Judgment calls reviewed

D-1 to D-9 in the engineering report are accepted for the prototype. D-1 (a status query that finds nothing allows the bounded retry) is sound against the simulator and is the riskiest against a real provider; it stays open as OE-11. The engineer's own corrections during the build (five, all in test or packaging code, with logs kept) are accepted. The contract in the package is a transcription of pasted text.

## 6. Outside this verdict

Final PDF format; attachment versus link; the real provider and everything about it; sender domain; whether patient data may pass through the provider; resend authority; unresolved alert timing; preview and confirm; bounce feedback into address corrections.
