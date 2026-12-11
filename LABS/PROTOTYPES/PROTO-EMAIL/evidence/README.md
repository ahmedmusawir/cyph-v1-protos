# Evidence

| Path | What |
|---|---|
| `run_2026-12-08_rw1/` | **The current run**, after rework RW-1: guard self-test, guard identity control, campaign 1, control 1, controls 2, 3 and 4, campaign 2, comparison. `SUMMARY.txt` is the one-screen result. Same layout as below |
| `run_2026-12-08/` | **The candidate's run, kept as delivered** (the one the QA Lead compared hers with). `verify_offline.sh` step 4b checks that its outcome files are unchanged in the current run. The engineer's full run of `scripts/run_all.sh` on 2026-12-08: guard self-test, guard identity control, campaign 1, control 1, controls 2 and 3, campaign 2, comparison. `SUMMARY.txt` is the one-screen result |
| `run_2026-12-08/campaign_1/`, `campaign_2/` | each: `actual/` (outcome files), `campaign.log`, `worker.log`, `simulator_journal.jsonl`, `expectations.log`, `environment.txt` |
| `run_2026-12-08/control_planted_defects/` | the control log, and the complete evidence of the two failing runs of the suite |
| `development_runs/` | the failed checks met while building, kept as they were (see `ENGINEERING_REPORT.md` section 7) |

Logs contain wall-clock times, process ids, the local endpoint and which worker won each concurrency trial. Outcome files (`actual/`) do not. No credential appears anywhere; the identity control checks its own log for the generated passwords.
