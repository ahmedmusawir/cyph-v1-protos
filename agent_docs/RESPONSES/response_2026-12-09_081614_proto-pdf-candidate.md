# PROTO-PDF (#5) candidate v1.0 — return to the Director

Three files in `~/Downloads`:

- `PROTO_PDF_HANDOFF_CANDIDATE_v1_0.zip`: 2,087,610 bytes, 388 files, SHA-256 `58dc305cca89157f6b08c5d16b6fb29a2c4d6b6510458f027a737a1608a69a49`
- `PROTO_PDF_HANDOFF_CANDIDATE_v1_0.zip.sha256`
- `PROTO_PDF_HANDOFF_CANDIDATE_v1_0.HANDOFF_VERIFICATION.txt`: clean extraction, offline verification, full rerun, ending `CLEAN EXTRACTION: ALL OK`

Closure is not claimed. It is the QA Lead's.

## Engine
The module's own PDF writer, Python standard library, 332 lines. Nothing installed. Chrome 158, Firefox 155 and pycairo were on the VM and not used: a browser could not be shown to stay off the network, and both would have to exist on the replay machine. Typeface Liberation Sans 2.1.5 (Inter not installed). Logo is a placeholder (no file in Downloads). Colours approximated from the sample.

## Expected results, made independently
Shell, awk and sort (`expected/make_expected.sh`); no Python; cents by deleting the decimal point from the text. Written and hashed (67 files) before any generator file existed. Unchanged since; checked on every run and rebuilt and compared in `run_all.sh`.

## Counts
1,039 checks per run (43 for each of 24 cases, plus 7); 12,033 value comparisons inside them. Three runs all pass; 74 outcome files identical between runs and identical in the clean extraction.

## Controls
- 0 wrong expectation: 3 checks fail, card net +$46.16 against +$46.17.
- 1 cards from all rows: 9 named, card $808.40 against $606.25, reconcile fails.
- 2 zero in Positive: 7 named, two extra claim IDs, "7 claims" against "5 claims".
- 3a sign flipped: the generator's own self-check refuses to write; suite fails on `generator.ran`.
- 3b sign flipped and self-check flipped: 9 named, by value (-$12.15 against +$12.15).

## Could not do
Preview not opened in a browser (content parsed only). Engine untested on the product's server. One runtime. PDFs not tagged. Look judged by checklist and the Director's eye only.

## Director must decide
Logo file (OP-1); brand colours (OP-2); typeface (OP-3); whether the ZIP may carry the font files (OP-4); product PDF engine direction (OP-5); dark background (OP-6). Engineer's readings to confirm: OP-12 to OP-21.
