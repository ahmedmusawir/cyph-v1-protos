# PROTO-LIBERTY (#7) candidate v1.0 — summary to the Director (2026-12-10)

Deliverables in ~/Downloads: PROTO_LIBERTY_HANDOFF_CANDIDATE_v1_0.zip (1,315,759 bytes, 1,541 files, sha256 09c4673881a43aa3bd2c0147aa637d45a1e80190ff5ce4291a37b0efd49d4c07), .zip.sha256, .HANDOFF_VERIFICATION.txt (CLEAN EXTRACTION: ALL OK on a newly initialised server).

Part A complete: 804/804 checks in each of two campaigns, 57,197 values, outcome files identical; controls 0-4 caught (1, 249, 121, 360, 441 failing checks).
Part B BLOCKED: host resolves, TCP 443 times out from this VM; no sign-in attempted; 1 of 40 requests used; all eleven questions "not tested".
Part C did not run: no pages. Script exercised on invented pages only.

Isolation: row-level security on four tables for one reader role per store; importer has no table access and writes only through four functions; run opened by key-and-NPI pair; suite never runs as owner or superuser after setup.
Old versus new: newer last-changed marker wins; same marker and different content is rejected; older is not applied.
Failures: feed 500 on page 2; SIGKILL after commit before progress; SIGKILL before commit; half-sent body; dataset switch after page 1; three processes started together, five trials.
Expected results: shell and awk, frozen 2026-12-09T11:21:22Z before the importer ran against the feed; order rests on timestamp and my word.
Mistakes: ENGINEERING_REPORT.md section 7 (eight items).
Director decisions: OD-1 route to Liberty; OD-2 /prescription call; OD-3 agreement; OD-4 when to run live_cleanup.sh; OD-5 key line name.
Closure not claimed.
