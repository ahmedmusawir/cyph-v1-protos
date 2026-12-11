📋 PLAN — PROTO-REFDATA #4 (Director's order of 2026-12-07; contract v1.0; D-R1 approved)

1. Module at `LABS/PROTOTYPES/PROTO-REFDATA/`; contract saved verbatim as `CONTRACT.md`.
2. Database: dedicated `cyph_proto_refdata`, roles `cyph_prd_owner` (DDL, non-superuser) and `cyph_prd_runtime` (non-superuser, SELECT/INSERT only on published tables). Private throwaway PostgreSQL 17 cluster owned by the OS user, loopback/socket only, outside the repo — no sudo, and a different server from the math database. Guard follows the math pattern, endpoint configurable, no server-major pin, refuses `cyph_proto_math_vectors` by name.
3. Inputs: FUL slice for calc months 2026-04/05/06 cut by a deterministic rule from the #3 parent extracts (by hash); synthetic AAC and WAC multi-date fixtures; local listing fixtures; simulated HTTP 403.
4. Pipeline: offline whole-release validator, stage, update check, publish (one transaction), lookup with lag 0–30, append-only published tables.
5. Tests: two campaigns from an empty database, comparison, wrong-expectation control, planted fallback control, second-session publication failure, four permission refusals, guard identity control.
6. Handoff: private ZIP, clean extraction outside the repo against a fresh database.

Not touched: PROTO-MATH-VECTORS and its database, PROTO-FUL-API, env files, gcloud, git, network.
Open input: Friday's review file with R-1…R-17 is not on the VM; needed for the R mapping.
