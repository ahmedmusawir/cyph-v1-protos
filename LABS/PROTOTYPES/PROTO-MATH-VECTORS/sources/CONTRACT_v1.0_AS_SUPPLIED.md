# PROTO-MATH-VECTORS — CONTRACT.md

**Version:** 1.0 — FINAL; QA CONTRACT REVIEW ACCEPTED WITH CORRECTIONS APPLIED  
**Date:** 2026-12-01 (Asia/Dhaka)  
**Director:** Tony · **Architect:** JARVIS · **QA Lead:** Friday · **Engineer:** Claudy  
**Execution status:** Contract finalized; implementation and evidence pending. No implementation, installation, database execution, or QA certification is claimed by this document.

## 1. Purpose and boundaries

Prove the settled OwedBook reimbursement arithmetic with reproducible, synthetic test vectors executed in local PostgreSQL. Produce inspectable evidence, including decimal-versus-binary64 differences, before considering Phase 5 adoption.

Execution machine: the dedicated Ubuntu VM identified in the 30 November Director agreement (as recorded in Friday’s attached review). Repository: the separate `cyber-pharma-protos` repository. Module path, relative to that repo root: `LABS/PROTOTYPES/PROTO-MATH-VECTORS/`. All project-owned work belongs there: this contract, source snapshots, fixture files, SQL, runner scripts, setup instructions, evidence, and findings. Reuse that repository if present; initialize it if absent. Do not use either product repository as the prototype workspace. The actual hostname, OS release, repo absolute path and origin must be captured at setup; they have not been independently inspected by this contract’s author.

No frontend, web server, application UI, hosted database, production integration, live claims, external reference-feed ingestion, Stripe work, or deployment is required. SQL functions and command-line scripts are sufficient. Synthetic fixture tables are allowed; production schema replication is unnecessary.

The reusable PostgreSQL installation, service, database storage, and local credentials necessarily live outside versioned project files. They are the infrastructure exception to “everything inside the proto repo.” The repo must contain enough setup and rebuild instructions to reproduce its database from scratch.

## 2. Authority and precedence

1. The Director ruling quoted below governs arithmetic for this prototype.
2. Expected values come from **math lab ledger v1.0, dated 2026-12-01**, in the supplied handoff: `00_INDEX_AND_DECISION_LEDGER.md`. Preserve its settled values and corrected historical expectations. Preserve its distinction between RULED, PROPOSED, OPEN, and EXTRACTED.
3. Friday's latest clarification governs evidence: her recomputation is corroboration only. The fixture-backed PostgreSQL execution is the proof; her check cannot substitute for it.
4. Original MATH_SPEC documents explain source behavior. Superseded desktop paths are historical comparisons, never acceptance targets.
5. Explicitly named supplemental vectors below extend coverage without modifying or masquerading as original ledger vectors.

**Director ruling, verbatim:**

> Approved for PROTO-MATH-VECTORS: Use NUMERIC arithmetic with decimal half-to-even rounding at five decimal places. Preserve the documented WAC truncation and final floor-to-cents steps. Keep float8 for comparison only. Record all differences and leave unresolved business rules open.

Recorded project reference supplied by Friday: `LABS/PROTOTYPES/DIRECTOR_RULING_PROTO_MATH_VECTORS_NUMERIC_ARITHMETIC_2026-12-01.md`. Claudy must locate and preserve this ruling in the proto repo, or report its absence before implementation acceptance. This draft quotes the supplied ruling; it does not claim to have inspected that repo file.

The ruling supersedes the handoff's binary64-fidelity recommendation **for this prototype only**. Record proposed Phase 5 adoption in `FINDINGS.md`; do not silently change the Phase 5 contract.

If a source conflict affects a graded value, stop grading that assertion and raise it to JARVIS/Friday. Never edit the answer key to make the implementation pass.

## 3. Source preservation and fixtures

The supplied ledger's SHA-256, calculated from its unmodified bytes:

`b3d2763f938f19cddf43d0bf4f60d3d76a420a8a6d6528afe2bfd19d02feeb19`

Preserve the ledger, original documents, supplied source checksum manifest, and `VERIFY/recompute_vectors_binary64.py`. Verify original-file hashes against `SOURCE_ORIGINALS_SHA256.txt` from the proper directory. Record the ledger hash separately: the originals manifest does not replace it.

Transcribe ledger inputs and settled expected values into machine-readable fixtures. Each assertion needs: stable vector/sub-case ID; source section/row; original versus supplemental status; inputs; expected value when settled; asserted fields; grade mode; and any unresolved dependency. Use decimal strings or direct NUMERIC literals, never a JSON/JavaScript/Python floating-point conversion on the graded input path.

Record SHA-256 for the exact fixture files before loading and in each run manifest. Fixture extraction is reviewable: show how every input and expected answer maps to its source. Loading must not alter fixture expectations. Never derive expected answers using the implementation under test. Supplemental expectations must have independent worked derivations.

Retain all V-01 through V-21, V-13b, V-16's three sub-cases, V-18's contamination sub-case, and S-01 through S-03. Preserve input precision; a displayed two-decimal rate is not a stored five-decimal rate. Do not invent missing paid values or expected owed values where a ledger row supplies neither.

## 4. Local PostgreSQL environment

Use a native system-level PostgreSQL server and `psql` client installed once inside the dedicated Ubuntu VM, reusable for later projects in that VM. Environment decision lineage: the Director’s 30 November agreement, reported in Friday’s review, selected this Ubuntu VM and separate `cyber-pharma-protos` repo with a container; the Director’s subsequent 1 December request selected a reusable system-level local PostgreSQL installation and instructed inclusion of that setup in this contract. This v1.0 reconciles those decisions by retaining the VM/repo and replacing the container with native PostgreSQL inside the VM. It does not authorize moving execution to the host desktop. Inspect the existing OS, installation, service, and occupied ports before choosing OS-specific installation commands. Reuse a suitable existing server; do not replace or upgrade an existing cluster merely for this prototype.

Create a dedicated database (suggested: `cyph_proto_math_vectors`) and dedicated non-superuser runtime role. Administrator access is for initial setup only. Restrict connections to local sockets/loopback. Keep passwords and connection strings out of git and evidence. Provide a credential-free example configuration and ignore the real local configuration.

No product checkouts or product credentials may be present on the execution VM. Verify and record that isolation before running; do not copy product repositories, environment files, service keys, or DEV connection strings onto it. If product material is found, report the environment mismatch and use a clean isolated VM rather than deleting it silently.

Record actual server/client versions, OS/architecture, hostname, database identity without secrets, relevant float settings, and setup commands. Record **DEV’s PostgreSQL major version beside the tested local major version**, with evidence provenance and any mismatch explicitly noted. Obtain DEV’s version from a Director-supplied version report or existing authorized evidence outside this VM; no product credentials are required here. If unavailable, mark it unknown, obtain the report, and do not claim environment evidence complete. Pin the tested major version in the README after environment discovery; this contract does not assume a version or that PostgreSQL is already installed.

Provide documented commands for setup, service start/status, connection verification, module reset, fixture loading, run, and report generation. Reset operations must target only the dedicated module/database and must not remove the shared PostgreSQL service or other projects' data. Scripts must verify their target before destructive reset.

The SQL calculation and assertions must execute in PostgreSQL. Shell/Python may orchestrate, format, and independently cross-check results, but a Python-only simulation cannot satisfy this contract. No Docker requirement or frontend framework is introduced.

## 5. Graded arithmetic specification

### 5.0 Two required NUMERIC execution paths

Implement both (a) a per-row PostgreSQL calculation function and (b) a set-based SQL calculation query over the same loaded fixture table. Both use NUMERIC throughout, follow the same operation order, and are graded separately against the same immutable fixture expectations. The set-based calculation must exercise relational calculation expressions rather than merely invoke the per-row calculator for each record; sharing the explicit half-to-even primitive is allowed.

Join outputs by stable vector/scenario ID and assert agreement on every returned row and corresponding output field, using NULL-safe comparison. Check row counts, unique IDs, missing rows and extra rows so an empty or partial output cannot pass. For observational business cases, both paths must use the same declared scenario assumptions; their agreement is an implementation consistency assertion, not approval of the open business outcome. Non-arithmetic cases carry explicit N/A fields and remain in the reconciled inventory.

### 5.1 Types and operation order

Use PostgreSQL NUMERIC throughout the graded computation: input parsing, rate selection/derivation, rounding, multiplication, fee addition, final floor, and owed subtraction. No float8 intermediate or cast-through-float is permitted. Avoid fixed-scale columns that round raw rates before the explicit half-to-even step. Document division precision and ensure repeating WAC quotients cannot round across the subsequent truncation boundary; include an exact scaled-integer quotient/remainder cross-check where appropriate.

For supported positive-quantity, priceable cases:

1. Select the source rate using the ledger's ladder and known reference classification.
2. For package WAC, derive per-unit WAC and **truncate toward zero at five decimals** before any brand adjustment. Equivalent positive-input operation: `trunc(WAC / (package_size * package_multiplier), 5)`, with boundary-safe division precision.
3. Generic WAC uses that truncated unit rate. Brand WAC multiplies it by exact decimal `0.96`.
4. Explicitly round the selected/adjusted rate to five decimals using **decimal half-to-even**.
5. Compute `base = qty * rounded_rate` without cents rounding.
6. Add the applicable fixture fee, normally exact decimal `10.64`.
7. Compute `expected = floor((base + fee) * 100) / 100` in NUMERIC. Format as two decimals afterward; never round to nearest cents instead of flooring.
8. When an unambiguous fixture paid amount is supplied, compute signed `owed = expected - paid`. Never clamp negative owed to zero. Original fixture payments are cent-valued; no new general policy for sub-cent payments is implied.

No epsilon, tolerance adjustment, intermediate cents rounding, quantity omission, or invented fee is permitted. Final floor is mathematical floor, distinct from WAC truncation. Do not generalize supported positive-quantity behavior to unresolved negative/zero-quantity business rules.

### 5.2 Pricing ladder

For known brand classification: use available valid AAC; otherwise brand-adjusted WAC. Exclude FUL for brands. For known generics: compare AAC against FUL when AAC exists; otherwise compare derived generic WAC against FUL, using the available valid candidate(s). Choose the lower eligible rate. No available valid rate produces an explicit unpriceable/Take Action result.

Assert reference classification authority for V-21. Blank-reference fallback remains open. Ties may have a settled monetary result while the method label remains ungraded. U&C scenarios remain observational pending the fee-leg ruling. Use fixture dates/reference versions for any as-of lookup exercised; never select a reference row later than fill date.

### 5.3 Required explicit half-to-even operation

Implement and test an explicit NUMERIC half-to-even helper. PostgreSQL built-in `round(numeric, n)` alone is not compliant: it rounds midpoint ties away from zero. NUMERIC scale coercion alone is also insufficient.

For scale 5: scale the absolute input by 100000; split integer and fractional parts; below 0.5 keep the integer, above 0.5 increment it, exactly 0.5 choose the even integer; restore sign and divide by 100000. Keep every step NUMERIC. Test even and odd ties, ordinary below/above-tie values, zero, and negative ties as helper tests. Negative helper tests do not decide negative-quantity business rules.

**SUP-MIDPOINT-01 — synthetic control; supplemental, non-original acceptance vector**

Inputs: qty `1000`; raw AAC rate `0.123445`; known generic; no FUL/WAC/U&C; fee `10.64`.

Hand derivation: `0.123445 * 100000 = 12344.5`. The two nearest integers are 12344 (even) and 12345 (odd), so half-to-even selects `0.12344`. Base `1000 * 0.12344 = 123.44`; plus fee `134.08`; floor to cents gives **134.08**. Half-away-from-zero selects `0.12345`, producing **134.09**. Assert both the compliant rounded rate and expected amount. This catches incorrect midpoint behavior in money, not merely formatting.

Helper companions: `0.123455 -> 0.12346`; `-0.123445 -> -0.12344`; `-0.123455 -> -0.12346`.

**SUP-DIVERGENCE-01 — supplemental, non-original comparison vector**

Inputs: qty `76`; selected rate `8.34250`; fee `10.64`. No owed assertion without a supplied paid amount.

Exact decimal hand derivation: `76 * 8.34250 = 634.03000`; plus `10.64 = 644.67000`; scaled amount `64467.00000`; floor gives **644.67**. Friday’s confirmed binary64 comparison is **644.66**, with scaled pre-floor intermediate `64466.99999999999`. Report `NUMERIC minus float8 = +0.01`, with raw binary64 intermediates. The NUMERIC value is graded; the float8 value is a diagnostic reproduction target only. If the local comparison differs, record the actual value, implementation, environment, and discrepancy—never force its result or fail NUMERIC correctness solely for float8 divergence.

## 6. Assertion coverage and open business rules

Grade individual fields, not entire vectors indiscriminately.

| Coverage | Graded assertion | Open/observational portion |
|---|---|---|
| V-01..V-09 | Settled rates and expected money; supplied unambiguous owed | V-04/V-08 tie labels |
| V-10 | None depending on blank-indicator fallback | Record proposed fallback result 70.64 and historical brand-default comparison separately; no approval implied |
| V-11 | Quantity retained; expected 118.64; owed 18.64 | Superseded Path E only historical |
| V-12 | Fee 10.64; expected 36.24; owed 14.14 | Superseded 11.85 comparison only historical |
| V-13 / V-13b | Signed subtraction helper with explicitly supplied paid operand: 36.24−27.10=9.14; 36.24−40.00=−3.76 | Whether source fields total_paid and payment define that operand remains open |
| V-14 and supplemental zero-qty probe | None on business outcome | Record negative/zero quantity behavior without grading rejection, NULL, zero, or price as a business rule |
| V-15 | Explicit unpriceable/Take Action status; no ordinary successfully priced claim | NULL versus 0 representation remains open; distinguish unavailable money from settled zero |
| V-16 | Expected 24.33, 21.72, 18.46, with correct five-decimal rates | Full-precision alternatives diagnostic only |
| V-17 | Expected 10.85 | Float representation evidence |
| V-18 | Core 004146 BIN-only matching in a minimal synthetic probe | Key format and apostrophe normalization proposals recorded, not silently ratified |
| V-19 | None on cash override | Record valid-match versus cash-override behavior |
| V-20 | No payer-driven arithmetic change | Medicare reference source/classification is outside this arithmetic proof; explain limitation |
| V-21 | Reference classification wins; expected 36.24; owed 11.24 | None for supplied nonblank classification |
| S-01 | No choice between U&C business interpretations | Record both: 35.00/owed 5.00 versus 40.64/owed 10.64 |
| S-02 | Fractional qty; expected 26.70; owed 6.70 | None for supplied fixture |
| S-03 | Informational reconciliation | Display precision is insufficient to infer unique input; no invented golden rate |
| SUP-MIDPOINT-01 | Rate 0.12344; expected 134.08 | Wrong rounding-mode result shown as control |
| SUP-DIVERGENCE-01 | Expected 644.67 | float8 comparison diagnostic only |

The six explicitly open business topics are: U&C fee leg; negative/zero quantity; cash override; definition of paid; tie label; blank-indicator fallback. Record behavior and alternatives without business pass/fail. The newer Director ruling supersedes older recommendations to grade V-14 rejection or use proposed fallbacks as settled answers. Preserve unresolved status and owner in `FINDINGS.md`.

Manual Override and unresolved Medicare-source work are not implementation requirements here. Record exclusions rather than implying production readiness. Any newly discovered uncertainty follows the same open-rule treatment.

## 7. Comparison and evidence

Run a separate float8 comparison path for each arithmetic vector using the same declared input scenario and documented legacy operation order. Document rounding implementation: PostgreSQL float rounding is not assumed equivalent to Python's five-decimal round. Preserve the supplied Python binary64 script as independent historical corroboration, distinguishing Python results from PostgreSQL float8 results. Never implement “float comparison” by casting the final NUMERIC answer to float.

For every vector/sub-case, produce a machine-readable result row and readable table containing:

- ID, scenario, source, original/supplemental label, assertion grade mode.
- Inputs and chosen method; WAC truncation, selected raw rate, rounded rate, quantity product, fee, amount before floor, and final expected amount.
- Ledger/supplemental expected value; **row-wise NUMERIC result; set-based NUMERIC result; each path’s result versus the fixture; row-wise minus set-based difference and NULL-safe agreement status**; observed float8 result; and signed differences **row-wise NUMERIC minus float8** and **set-based NUMERIC minus float8**. Include owed comparison where its paid operand is defined. Record missing/extra/duplicate IDs explicitly.
- Per-field PASS/FAIL/OBSERVED/NOT-APPLICABLE and open-rule dependency/reason.

Non-arithmetic rows remain in the inventory with explicit N/A money and reason. For open variants, report separately named scenario rows so comparisons use the same assumptions. Preserve float intermediates with sufficient precision to explain floor boundaries, before casting/formatting could conceal them. Record all nonzero differences; do not apply a cents tolerance.

Each immutable run directory must contain run ID/time (including timezone), repo commit and dirty-state description, source/fixture hashes, PostgreSQL/client versions, exact commands, captured output/errors, result CSV or JSON, readable report, assertion counts, and findings references. Do not include credentials. Distinguish execution errors from graded arithmetic failures and open observations.

### 7.1 Assertion failure control (HARNESS-FAIL-CONTROL-01)

Run one separate, clearly labeled harness control against an isolated copy or transactional override of a settled fixture: deliberately change one expected value (for example V-11 expected 118.64 to 118.65) without changing the calculation. Use the normal comparison/reporting/exit-code mechanism. The control must visibly report FAIL for the altered assertion and the invoked runner process must exit non-zero. Capture its command, altered fixture/override, actual versus wrong expected value, output and process exit code in a separate control evidence directory. A launch error or SQL syntax failure is not proof of assertion detection.

Keep this deliberate failure out of all normal graded fixture hashes, runs and pass/fail counts. Preserve the canonical fixtures; verify their hashes afterward. The orchestration may catch this expected non-zero status to continue the campaign, but must not mask or rewrite the control runner’s exit status. If the control unexpectedly passes or exits zero, the harness is not accepted.

### 7.2 Required finding: synthetic midpoint versus real feed shapes

Seed `FINDINGS.md` with **MIDPOINT-INPUT-SHAPES — Phase 4/Phase 5**: SUP-MIDPOINT-01 is a synthetic control for compliance with the selected rounding mode, not a claim about current feed rates. As Friday reports, published AAC/FUL inputs already carry five decimals. A five-decimal WAC per-unit value multiplied by 0.96 cannot form an exact five-decimal rounding midpoint: after scaling by 100000 its fractional part is a multiple of 1/25, never 1/2. Friday reports zero midpoint cases across two million per-unit values; attribute this corroboration to Friday rather than claiming the prototype performed that survey. Rounding-mode differences become relevant if a future feed supplies rates with more than five decimals. Phase 4 must verify actual feed precision; Phase 5 adoption of this arithmetic remains a separate decision. Retain the synthetic control regardless.

## 8. Required repository deliverables

Within the module directory provide:

- `CONTRACT.md` (this finalized v1.0).
- `README.md`: local installation/reuse, service, setup, reset, run, evidence commands and limitations.
- `sources/`: preserved handoff originals, ledger, source manifests, Director ruling reference/copy.
- `fixtures/`: machine-readable fixture inputs/expectations, assertion classifications, checksums, source mapping.
- `sql/`: isolated schema, NUMERIC helper/calculation functions, fixture loader, assertions, float8 diagnostic implementation.
- `scripts/`: setup/reset/run/report orchestration as needed; implementation choices remain Claudy's within this contract.
- `evidence/<run-id>/`: complete run artifacts and per-vector comparison table.
- `FINDINGS.md`: arithmetic differences, unresolved questions/owners, exclusions, and explicit Phase 5 adoption finding.
- `ENGINEERING_REPORT.md`: what ran, results, failures, limitations, and reproducibility instructions.

Do not mark draft placeholders as executed evidence. No git add/commit/push/merge is authorized by this contract; the Director retains git authority.

## 9. Exit criteria for Friday's review

Acceptance requires all of the following:

1. This v1.0 records Friday’s accepted-with-corrections contract review and implements R1–R3/A1. No second contract review or extra approval stop before the run is required. Claudy proceeds under the finalized contract and execution instructions; Friday reviews fixture transcription/source mapping with the evidence.
2. Ledger/original integrity is verified; fixture hashes and independent expected-value lineage are recorded.
3. Actual PostgreSQL in the dedicated Ubuntu VM executes both the per-row function and the set-based query against the same fixture table. Both use NUMERIC throughout with explicit half-to-even, documented WAC truncation, and final floor to cents. Evidence identifies the VM/repo/module, verifies no product checkouts/credentials, and records tested and DEV PostgreSQL major versions side by side with any difference.
4. Every settled monetary/rate assertion passes exactly on both NUMERIC paths; every output row reconciles and both paths agree field by field with NULL-safe checks. No changed ledger expectations, epsilon adjustments, or floated graded intermediates. HARNESS-FAIL-CONTROL-01 separately demonstrates a deliberately wrong expected value reports FAIL with non-zero runner exit; exclude it from normal graded counts.
5. Midpoint helper controls and SUP-MIDPOINT-01 pass; SUP-DIVERGENCE-01 produces NUMERIC 644.67.
6. All required vectors/sub-cases appear; all open business scenarios have recorded observations without invented acceptance rules.
7. Per-vector NUMERIC/float8/difference evidence is complete, with N/A explanations and raw divergence traces. float8 is never graded.
8. Reset/reload and a second run reproduce settled NUMERIC results and fixture hashes. Reset is confined to this module. Explain any float8 or environmental difference.
9. Engineering walkthrough verifies source loading, half-even helper, V-06 WAC stages, all V-16 cases, midpoint control, divergence trace, and open-rule report. Director may review commands/results; no UI required.
10. Claudy supplies the engineering report and evidence; Friday independently reviews and issues the QA verdict. Green engineering output alone is not certification.
11. FINDINGS.md explicitly says the arithmetic ruling is prototype-only, Phase 5 adoption requires a separate decision, and synthetic-vector success does not replace Heather/Frank’s real-data validation. Include MIDPOINT-INPUT-SHAPES with the synthetic-control limitation and Phase 4/Phase 5 implications.

Runner exit status must distinguish settled assertion/execution failures from a completed run with open observations. A completed run is not itself Friday's PASS verdict. Report counts by category; do not inflate the pass count with ungraded scenarios.

## 10. Review record

**Friday:** ACCEPT WITH CORRECTIONS, 2026-12-01; no second contract review required. Review reference: `LABS/PROTOTYPES/QA_LEAD_REVIEW_PROTO_MATH_VECTORS_CONTRACT_v0_1_2026-12-01.md`. Preserve the supplied review file in the repo at that path.  
**JARVIS:** v1.0 issued with R1 (two NUMERIC paths/evidence/agreement), R2 (VM/repo/native setup decision lineage, isolation and version comparison), R3 (separate failing assertion control), and A1 (synthetic midpoint label and required finding) applied.  
**Director decisions:** Arithmetic ruling and environment decision lineage recorded in §§2/4. No new business-rule approvals inferred.  
**Claudy execution:** Authorized to proceed under this final contract and execution instructions without another contract approval stop; installation/run/certification have not yet occurred in this authoring session.

Technical reference checked for rounding/type behavior: [PostgreSQL numeric types documentation](https://www.postgresql.org/docs/current/datatype-numeric.html). The execution report must record documentation/version relevant to the actually installed server.
