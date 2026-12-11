# Restore and verify without the repository

Everything needed is in the ZIP. No database, no network, no environment file.

## 1. Check the ZIP

```
sha256sum -c PROTO_PDF_HANDOFF_CANDIDATE_v1_0.zip.sha256
unzip -q PROTO_PDF_HANDOFF_CANDIDATE_v1_0.zip -d /some/new/dir
cd /some/new/dir/PROTO_PDF_HANDOFF_CANDIDATE_v1_0
```

## 2. Offline verification (no Python, no PDF tool)

```
sh scripts/verify_offline.sh
```

Expected last line: `VERIFY_OFFLINE: ALL OK`.

## 3. Full run

Runtime: Python 3 (standard library only) and poppler-utils (`pdftotext`, `pdfinfo`, `pdffonts`). The engineer's versions: Python 3.12.3, poppler 24.02.0, mawk 1.3.4, on Linux. Other versions have not been tried.

```
sh scripts/run_all.sh /some/new/evidence/dir
```

Expected, about one minute:

- `SUITE: 1039 checks, 1039 passed, 0 failed (12033 value comparisons)` three times (run 1, run 2, and once more after the controls);
- `outcome files identical: 74 files`;
- five controls, each ending `CAUGHT`;
- `sample PDFs matching this run: 24`;
- last line `RUN_ALL: ALL OK`.

Text extraction can differ in spacing between poppler versions. The suite does not depend on spacing, and the outcome files are compared only between runs on the same machine. Step 9 of `run_all.sh` compares the shipped sample PDFs with fresh exports by extracting text from both on your machine.

## 4. One report by hand

```
python3 -I generate.py --fixture fixtures/mixed --filter positive \
    --generated-on "2026-12-09 15:00 UTC" --out /some/new/dir/mixed/positive
```

This writes `preview.html` and `report.pdf`. Open the preview in a browser from the file system; it loads nothing from the network. To make the three filter links in the preview work, write the three filters of one fixture into sibling directories named `all`, `positive` and `negative`, or run `sh scripts/make_samples.sh /some/new/dir`.

## 5. Change a label

Edit `settings/report_settings.json` (or pass a copy with `--settings`), run the command in step 4 again. No code edit is needed.

## 6. Rebuild the expected results the independent way

```
sh expected/make_expected.sh
```

Shell, `awk` and `sort` only. `run_all.sh` step 3 does this on a temporary copy and compares.
