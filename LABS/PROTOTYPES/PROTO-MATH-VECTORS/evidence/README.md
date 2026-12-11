# Evidence index

Run directories are read-only once written. Each has `manifest.txt`, `REPORT.md`, result CSVs, hashes, logs and `EVIDENCE_SHA256.txt`.

| Directory | What it is | Exit |
|---|---|---|
| `PMV-20261201T080019Z-normal` | Campaign normal run 1 | 0 |
| `control/PMV-20261201T080020Z-control` | HARNESS-FAIL-CONTROL-01, deliberate failure; outside all normal counts | 1 |
| `PMV-20261201T080022Z-normal` | Campaign normal run 2, after reset and reload | 0 |
| `CAMPAIGN_20261201T080019Z.log` | Campaign log: guard self-test, resets, three runs, hash re-check, comparison | 0 |
| `PMV-20261201T075927Z-normal` | First execution of the harness, before the campaign. Same fixtures and same results; kept because evidence is not deleted. Its tables print unformatted NUMERIC scale and it has no Python reference file. Not one of the two campaign runs | 0 |

## Rework RW-1 / RW-2 — 2026-12-02 (UTC timestamps in names)

Fixtures for these runs: 42 rows, 69 GRADED assertions per path. The 2026-12-01 directories above used the original fixtures (65) and are unchanged.

**Final campaign — the one to review** (`CAMPAIGN_20261202T034326Z.log`, exit 0):

| Directory | What it is | Exit |
|---|---|---|
| `PMV-20261202T034327Z-normal` | Normal run 1 | 0 |
| `PMV-20261202T034331Z-normal` | Normal run 2, after the controls, reset and reload; byte-identical result files to run 1 | 0 |
| `control/GUARD-IDENTITY-CONTROL-01-20261202T034326Z` | RW-2: successful read-only login to database `postgres`, then identity refusal | control 0; guard exit 3 inside |
| `control/PMV-20261202T034328Z-control` | HARNESS-FAIL-CONTROL-01, deliberately wrong expectation | 1 |
| `control/MUT-CLAMP-OWED-01-20261202T034328Z` | RW-1 mutation control: mutated SQL copies, diffs, code digests before / mutated / after, failing assertions, restore proof | control 0 |
| `control/PMV-20261202T034329Z-mutation` | The graded run of the mutated code (same runner and expectations) | 1 |

Everything under `control/` is outside the normal counts.

**Earlier on 2026-12-02, kept because evidence is not deleted:**

| Directory | Note |
|---|---|
| `control/GUARD-IDENTITY-CONTROL-01-20261202T034237Z` | First standalone run of the RW-2 control; same result |
| `CAMPAIGN_20261202T034251Z.log`, `PMV-20261202T034252Z-normal`, `PMV-20261202T034255Z-normal`, `control/GUARD-IDENTITY-CONTROL-01-20261202T034251Z`, `control/PMV-20261202T034252Z-control`, `control/MUT-CLAMP-OWED-01-20261202T034253Z`, `control/PMV-20261202T034254Z-mutation` | First rework campaign (exit 0, 69/69 on both paths). Its planted clamp used `GREATEST(x, 0)`, which in the set-based path also turned NULL owed into 0, so the mutated run showed a third failure (path agreement, 16 disagreements) besides the two required ones. The mutation was rewritten to leave NULL alone so the control isolates the overpaid row, and the campaign was rerun. No fixture, expectation or canonical calculation changed between the two campaigns |
