# PROTO-EMAIL (#6) — candidate delivered (2026-12-08)

Not accepted. Acceptance and closure are Friday's.

## Deliverables in ~/Downloads
- `PROTO_EMAIL_HANDOFF_CANDIDATE_v1_0.zip` — 527,896 bytes, SHA-256 `ef704a215c03ecfb20e8c30437d94dd5f9125128a9309615ac71036ef4000d8b`, 157 files
- `PROTO_EMAIL_HANDOFF_CANDIDATE_v1_0.zip.sha256`
- `PROTO_EMAIL_HANDOFF_CANDIDATE_v1_0.HANDOFF_VERIFICATION.txt` (clean extraction, new server, socket mode: RUN_ALL: ALL OK)

## Result
- Guard verified first: self-test 25 PASS / 0 FAIL; identity control PASS.
- Campaign 1 and 2 from empty: 279 / 279 each; 16 outcome files identical.
- Simulator counters per campaign, kept separately: 255 send calls received, 5 dropped before receipt, 10 status queries, 241 messages held. Most messages for any ledger key: 1.
- Concurrency: 200 trials per campaign, exactly one provider call, message and ledger record in every trial (worker A/B made the call 110/90 and 106/94).
- Timeouts: accepted-answer-lost and never-received both UNRESOLVED, not resent; each resolved to one provider message by same-key retry (T01, T03) and status query (T02, T04).
- Crash (SIGKILL after provider call): UNRESOLVED after the lease, not resent, one message (K01).
- Expired key: no second message through the ledger (T08, T05); the simulator alone would create one (S03.2).
- Forbidden transitions: 45 / 45 refused by trigger, state unchanged. Direct writes by runtime role: 32 / 32 refused (42501) on 8 tables, ledger hash and provider counts unchanged; 8 owner-role deletes/truncates/updates refused by trigger.
- Controls: wrong expectation caught (T01.2); duplicate check removed caught on 9 named cases; timeout-as-failure caught on 6 named cases; real implementation restored, campaign 2 passes.

## Failed checks during the build (ENGINEERING_REPORT section 7)
1. A10 socket count: suite counted its own query. Fixed in the suite.
2. Z09–Z13: suite pulled the whole ledger into one CSV field. Fixed in the suite.
3. Control 3 named list: T06.1 wrongly predicted. Removed from the list; suite and expectations unchanged.
4. Guard self-test case 9: suite imported socket. Fixed.
5. verify_offline: fixture checksum paths wrong. Fixed; an undelivered ZIP built seconds earlier was deleted and rebuilt.
Expected results were written before the first run and never changed.

## Not done / gaps
- Only PostgreSQL 17.12, psql 19.0, Python 3.12.3; not run on Friday's 16.15 / 3.13.
- Simulator rules are assumptions; four are simulator-only; documentation sources recalled, not opened (no network).
- Database does not verify the worker's report of the provider's answer; owner role can drop triggers.
- sudo bootstrap path written, not run. Clean extraction on the same VM.
- CONTRACT.md typed from pasted text.
- Decisions for Friday/JARVIS: ENGINEERING_REPORT section 8 (notably: "status query found nothing" treated as confirmed not received).
