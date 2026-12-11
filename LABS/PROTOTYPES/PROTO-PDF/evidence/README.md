# Evidence

| Folder | What it is |
|---|---|
| `run_2026-12-09/` | The engineer's official run of `scripts/run_all.sh`. |
| `run_2026-12-09/RUN_ALL_TRANSCRIPT.txt` | Everything that run printed. |
| `run_2026-12-09/run1/outcomes/`, `run2/outcomes/`, `run3_after_controls/outcomes/` | Outcome files of the three suite runs. Identical to each other. `checks.csv` lists every check; `summary.txt` the counts; `extracted/` what the suite read from each preview (`.preview.csv`) and from each PDF (`.pdf.csv`, `.pdf.txt`). |
| `run_2026-12-09/run1/work/label_test/` | The preview and PDF made with five changed labels, and beside it the changed settings file. |
| `run_2026-12-09/controls/` | One log per control, with the changed line, the named checks and every failed check. |
| `run_2026-12-09/sample_font_listing.txt` | `pdfinfo` and `pdffonts` output for the 24 shipped sample PDFs. |
| `run_2026-12-09/runtime_versions.txt` | Runtime of that run. Recorded, not compared. |
| `development_runs/run1_two_suite_faults/` | The first suite run during the build: 1,037 of 1,039. Both failures were faults in the suite. See `ENGINEERING_REPORT.md` section 7. |

The PDFs and previews the suite made during the run are not kept here, to avoid a second copy: `samples/` holds the same exports, and `run_all.sh` step 9 checks that their text matches.
