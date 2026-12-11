# PROTO-LIBERTY (#7) — rework delivered as FINAL v1.0 (2026-12-10)

Verdict file verified (sha256 2726c8d7…a4b7), read in full, copied unchanged into QA_RECORDS.
Part A only. No live request, no connection check; live folder and credentials file not opened, listed, read or changed.

## Files in ~/Downloads
- PROTO_LIBERTY_HANDOFF_FINAL_v1_0.zip — sha256 5420d29636d21912d1b7882a723a8eb8dd7fb0a0874dbd112c20051d9274a1b6, 1,707,204 bytes, 2,054 files
- PROTO_LIBERTY_HANDOFF_FINAL_v1_0.zip.sha256
- PROTO_LIBERTY_HANDOFF_FINAL_v1_0.HANDOFF_VERIFICATION.txt — CLEAN EXTRACTION: ALL OK (new server, port 54353)
- PROTO_LIBERTY_FINAL_CHANGES_SINCE_CANDIDATE.md — copy of the list inside the ZIP

## Results
- 1,092 checks per campaign: the candidate's 804 unchanged + 288 new. Both campaigns 1,092 of 1,092; outcome files identical.
- 414 frozen files unchanged. No frozen expected file had to change.
- Controls: 10, all caught. Candidate's 0–4; new 0R, 5 (ownership check removed, required), 6, 7, 8 (my additions).
- RW-1: no advisory locks; ownership = row in plb.run_session (pid + session start); store row lock; per-store clock.
- RW-2: store_page takes json; row-by-row; limits 64/32/20/16, raw text 64; importer exit 12, no traceback.
- RW-3: graded stages 70–75; claim missing after restart, present after next full run; wording in FINDINGS 2a and PHASE_5_TRANSFER.
- scripts/live/* byte-identical to the candidate; live guard self-test 16/16; dry run on invented pages rerun (233 rows, 211 stored, 22 rejected, leak check passed).

## For the reviewer
- A server set up for the candidate must rerun scripts/setup_admin.sh (owner becomes a member of the importer role), else PLB08.
- store_page now takes json, not jsonb (OD-25).
- Readings OD-22 to OD-29 need the QA Lead's confirmation.
Closure is the QA Lead's.
