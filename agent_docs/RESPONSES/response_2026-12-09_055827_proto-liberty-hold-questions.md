# PROTO-LIBERTY (#7): build hold, questions (2026-12-09 05:58 UTC)

Status: WAITING. Nothing built. D-L1 not yet approved by the Director in his own words.

Inputs verified: CONTRACT_PROTO_LIBERTY_v1_0.md 9fb743c8…9031 OK; QA_LEAD_REVIEW_PROTO_LIBERTY_SCOPE_2026-12-09.md ede05cff…ff0c OK.

Contract vs review: no contradiction found. Contract is stricter in L-17 (importer role, bypass roles), L-18 (rejected list, evidence, search), L-21 (more stages, L-9 counts, order check), L-14 (trial count), L-9 (every run). Review L-22 says "at least four" defects, contract says four.

Questions
Q1 L-7: may the simulated feed carry a per-claim last-changed marker (as an assumption)? Proposed rule: apply only if marker is newer than stored. Stale page served by the feed on instruction; importer keeps no raw pages.
Q2 L-18: extra field: drop the value and store the row (record the field name only, counted in the run), or reject the row?
Q3 L-15: where is the location named (page envelope, each row, both)? After a refused page: run status, and how its rows count in the L-9 sum given "nothing stored from it".
Q4 L-16/17: one importer role for both stores bound per run, or one importer role per store? Grading reads back as each store role; no all-store reader role. OK?
Q5 L-9: negative paid amount and zero quantity: reject or store?
Q6 L-18: keep no raw page at all, only a fingerprint of accepted fields. OK?
Q7 D-L1 form: private throwaway server under ~/.cache/cyph-protos/liberty/, own port, loopback, no sudo, as #4/#6; its initialising OS user is the server superuser, used for setup only. Feed on 127.0.0.1 HTTP. OK?

Readings I will take unless told otherwise: real process kills for L-10 b/c; NPIs invented to fail the NPI check digit; PHASE_5_TRANSFER.md named as the contract writes it.
