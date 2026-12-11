# Dependencies

Nothing was installed for this prototype. Everything below was already on the VM.

## To generate a preview and a PDF

| Need | Version on the engineer's VM | Note |
|---|---|---|
| Python | 3.12.3 (`/usr/bin/python3`), run as `python3 -I` | Standard library only. No `pip` package. |
| Font files | Liberation Sans Regular and Bold, version 2.1.5, from the Ubuntu package `fonts-liberation` 1:2.1.5-3 | Copied into `assets/fonts/` with their licence text (SIL Open Font License 1.1). Embedding permission field `fsType` is 0: no restriction. The generator reads these copies, not the system fonts. |

The PDF engine is the module's own writer, `generator/pdf_writer.py` (332 lines, standard library). There is no third-party PDF library and no browser.

## To run the suite

| Need | Version on the engineer's VM | Used for |
|---|---|---|
| poppler-utils: `pdftotext`, `pdfinfo`, `pdffonts` | 24.02.0 | Reading text, word positions, page count, page size and the font listing out of the exported PDFs |
| `sh`, `awk`, `sort`, `sha256sum`, `diff`, `cmp` | mawk 1.3.4, GNU coreutils 9.4 | Rebuilding the expected files, comparing runs, checksums |

## To verify offline (no generation)

`sh`, `sha256sum`, `awk`, `diff`, `find`, `sort`. No Python and no PDF tool.

## Present on the VM and not used

Google Chrome 158.0.8127.107, Firefox 155.0.1, Ghostscript 10.02.1 (used once by hand to confirm a PDF parses; not part of any script), pycairo 1.25.1 with cairo 1.18.0, Node 22.14.0, Playwright's Chromium in `~/.cache/ms-playwright`. Not present: wkhtmltopdf, WeasyPrint, ReportLab, fpdf, LaTeX, LibreOffice, pandoc, Typst, qpdf, the Inter typeface. See `ENGINEERING_REPORT.md` section 2 for why the engine was chosen.

## Not used at all

No database. No network. No environment file. No gcloud. No email. No operating-system clock: the generated-on time is an argument.
