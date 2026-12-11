# Dependencies

| Need | Version used in this campaign | Notes |
|---|---|---|
| Python | 3.12.3 (CPython, Ubuntu 24.04 VM) | Standard library only: `csv`, `json`, `decimal`, `hashlib`, `http.client`, `ssl`, `urllib.parse`, `datetime`, `argparse`, `re`, `io`. Nothing was installed with pip; there is no virtual environment and no `requirements.txt` because there are no third-party packages. Any Python 3.8 or newer should work; the engineer tested only 3.12.3. The QA Lead ran the offline suite on Python 3.13 on another machine and it passed (verdict of 2026-12-07). |
| bash, coreutils (`sha256sum`, `mktemp`, `sed`, `grep`) | Ubuntu 24.04 defaults | Used by `scripts/run_offline.sh` and `scripts/control_wrong_expectation.sh`. |
| `pdftotext` (poppler-utils) | system copy at `/usr/bin/pdftotext` | Used once to produce `evidence/pages/ful_methodology_guide.txt` from the PDF. Not needed for any check. |
| Network | public HTTPS only | Needed only for `scripts/ful_fetch.py`, `scripts/ful_api.py` and `scripts/live_campaign.sh`. No check in `run_offline.sh` opens a socket. |

Not used: PostgreSQL, SQLite, Supabase, Node, npm, the product app, gcloud, any `.env` file, any credential, any account login.
Scripts are started with `python3 -I` (isolated mode) so no user site-packages or `PYTHON*` environment variables are read.
