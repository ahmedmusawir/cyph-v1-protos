# PROTO-EMAIL (#6) — rework RW-1 and RW-2 done; FINAL issue delivered (2026-12-08)

Closure not claimed. Closure is the QA Lead's.

## Deliverables in ~/Downloads
- `PROTO_EMAIL_HANDOFF_FINAL_v1_0.zip` — 1,085,790 bytes, 292 files, SHA-256 `d98996e73193bb9c3cfa03c47c714b0305259079fcc68f22da864ac5351a805a`
- `PROTO_EMAIL_HANDOFF_FINAL_v1_0.zip.sha256`
- `PROTO_EMAIL_HANDOFF_FINAL_v1_0.HANDOFF_VERIFICATION.txt` (clean extraction, newly initialised server, socket mode: RUN_ALL: ALL OK)

## RW-1
- Simulator can fail a status query: no answer, unreadable answer (own scripted list; send faults untouched).
- Sender and ledger not changed: worker.py, classify.py, both SQL files have the candidate's hashes.
- Seven new cases Q01–Q07 (31 checkpoints): both timeout kinds inside and after the key window; abandoned claims (killed after the call, killed before the call, after the key window). Each: two failed status queries, automatic pass at once, after 60 s, after 3,600 s more, then a clean query.
- In all seven before the clean query: UNRESOLVED, 0 automatic-pass calls, provider calls/drops/messages unchanged. After: exactly one message each.
- 327 checks per campaign = the candidate's 279 unchanged + 48 added (31 + 4 + 7 + 6). 19 outcome files identical between campaigns. The candidate's 12 checked outcome files unchanged in this run.
- Control 4 (the QA Lead's planted line, in a temporary copy): suite fails 284/43; caught on Q01.3 and Q05.3 (sim calls 2, expected 1), Q03.3 and Q07.3 (sim messages 2, expected 1), Q02.3, Q04.3, Q06.3 (sim messages 1, expected 0). No candidate check fails under it.
- Simulator at end of a campaign: 263 send calls received, 7 dropped, 34 status queries (16 without a usable answer), 249 messages held.

## RW-2
Records done: QA Lead's runtime; verdict in QA_RECORDS with hash; QF-E1…QF-E5 and her checks attributed to her (FINDINGS 6, PHASE_6_TRANSFER 5); OE-19…OE-21.

## Went wrong during the rework (ENGINEERING_REPORT section 10)
- Two new expectations corrected before any run (Q05 recovery also marks two parked claims).
- Quote error in verify_offline.sh caught by syntax check.
- First run 321/5: section Q's first automatic pass sent the state-matrix seed left parked in PREPARED. Seed now sent openly as step Q00.0; Q01.1 expectation not changed; four end-of-run totals corrected by that one send.

## Not done
- QF-E1…QF-E4 recorded, not fixed, not reproduced by the engineer (as ordered).
- RW-1 additions run on PostgreSQL 17.12 / psql 19.0 / Python 3.12.3 only.
- The QA Lead's own probes are not in the package.
