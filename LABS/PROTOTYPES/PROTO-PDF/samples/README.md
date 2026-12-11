# Samples

`<fixture>/<filter>/preview.html` and `report.pdf` for all 8 fixtures and 3 filters, made by `sh scripts/make_samples.sh` with the generated-on time "2026-12-09 15:00 UTC". All data is invented.

| Wanted sample | File |
|---|---|
| All Claims | `mixed/all/report.pdf` |
| Positive Balances | `mixed/positive/report.pdf` |
| Negative Balances | `mixed/negative/report.pdf` |
| Empty result | `none_positive/positive/report.pdf` (also `no_claims/all/report.pdf`) |
| Multi-page | `pages3/all/report.pdf` (3 pages) |
| Last page filled exactly | `lastpage_full/all/report.pdf` (2 pages, 12 + 22) |
| One more than that | `lastpage_plus1/all/report.pdf` (3 pages, one row on the last) |
| Long pharmacy name, large amounts | `stress/all/report.pdf` |
| Float trap | `float_trap/all/report.pdf` |

The previews load their typeface from `../../../assets/fonts/`, so keep the folder layout. They load nothing from the network.
