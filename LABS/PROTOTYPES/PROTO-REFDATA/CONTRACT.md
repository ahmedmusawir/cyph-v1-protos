# PROTO-REFDATA — Small Reference-Data Pipeline
Version 1.0 | Approved for implementation

## Objective

Prove that a local pipeline can validate and publish complete price releases,
retain history, and return the reference price in force on a supplied date
with its source. A failed or unverified update must leave good data available.

Authority: Friday’s QA_LEAD_REVIEW_PROTO_REFDATA_CONTRACT_DRAFT_2026-12-07.md.
This contract incorporates R-1 through R-17. Friday waived a second draft review.

## D-R1 — Director decision

Tony approved extending the VM isolation waiver to PROTO-REFDATA under
Friday’s conditions. The original six conditions apply, with one addition:
every database script must explicitly refuse cyph_proto_math_vectors by name.

Use a dedicated local throwaway database and non-superuser runtime role.
Every database script must verify the local endpoint and exact dedicated
database before doing work. Do not load or inspect env files from the repo
or its parent. Do not use gcloud. The Director checks that no env file is
staged before any commit. Reassess isolation before using hosted services
or real pharmacy data. DEV, QA, production, and the math database are
outside scope. Existing Git restrictions still apply.

Use the math guard pattern, including the control that demonstrates a
successful connection to a different local database followed by identity
refusal. Keep the intended local socket or loopback endpoint configurable
for Friday’s fresh database. Record the actual PostgreSQL versions tested.
Do not hard-code a server major version.

## Inputs and publication

- Use verified local FUL extracts for calc months 2026-04, 2026-05, and
  2026-06 from the private #3 handoff. Record parent hashes, fixture hashes,
  and a deterministic selection rule. Include NDC 00002-3227-30, leading-zero
  NDCs, a disappearance between successive releases, a later first
  appearance, a changed rate, an equal rate with a different published
  string between May and June, at least three exact five-decimal
  midpoints, and every unit type present in the parent releases.
- Use multi-date synthetic AAC and WAC fixtures. Mark their releases
  SYNTHETIC and surface that marker in every lookup result sourced from them.
- Store calc period, publication date, derived effective date, and retrieval
  hash separately. Use the local listing fixture for publication dates.
  Simulate HTTP 403. A release with no verified publication date stays
  staged and reports “could not check for updates.” Exercise a successful
  check with no new release as a distinct outcome.
- Store raw and normalized NDC separately. Normalize to exactly 11 ASCII
  digits as text, retaining leading zeros. Reject ten-digit or malformed
  identifiers. Store the raw rate string exactly as published alongside
  its exact decimal and published unit. Verify both rate forms for every
  loaded row.
- Accept or reject each release as a whole. Exercise wrong header, missing
  header, truncated row, non-decimal rate, duplicate NDC within a release,
  empty file, and an HTML error body presented as data. Record row-level
  reasons where applicable and file-level reasons otherwise. Publish
  nothing from a rejected release.

## Lookup and resilience

- Take an implementation lag of 0–30 whole days as a lookup input.
  Reject values outside that range. Select the release in force for the
  date and lag, then look for the NDC within that release.
- For NDC 00002-3227-30 on 2026-06-01, prove lag 0 returns 0.495924 from
  the May publication, and lag 30 returns 0.636731 from the April
  publication. Exercise the day before and the day of a change.
- A match returns raw rate string, exact decimal, published unit, and
  release identity. If the NDC is absent, return “no reference in the
  release in force” and name the release. Do not return zero or fall back
  to an older release. A date before coverage returns “no release in force.”
- Replaying the same input under the same identity creates no duplicate
  prices. Equal row counts with different content remain distinguishable.
  Identical content under a new identity is accepted as a separate
  release and recorded as content-identical to its predecessor.
- Different bytes under an existing identity are held for review. Record
  both hashes in the audit and prove lookup still returns the published
  version.
- Force a publication to fail midway. From a second database session,
  prove only the prior release is visible before, during, and after
  the failure. Record evidence identifying the separate session.
- Using the runtime role, attempt UPDATE and DELETE on both published
  price rows and published release records. All four attempts must be
  refused. There is no truncate-and-reload path.

## Evidence and handoff

Run two campaigns starting from an empty dedicated database each time.
Compare lookup and audit outcomes. Run and record two separate controls:
a deliberately wrong expectation and a planted fallback-to-older-release
defect for a missing NDC. Both must be caught. Verify the normal suite
passes again with the controls removed.

Ship a private standalone ZIP with a Start Here guide, this contract,
schema, loader, fixtures, reproducible slice rule, commands, expected
results, evidence, findings, open decisions, Phase 4/5 transfer notes,
inventory, and SHA-256 checksums. Include the FUL slice only in the
private ZIP and keep it out of the public repo. Reference parent extracts
by hash and omit them from this ZIP.

Friday verifies the ZIP from a clean extraction against a fresh local
database. Document the required runtime so verification needs no original
VM, repo checkout, hosted database, or live credentials.

## Scope of closure

Closure covers the tested pipeline behavior. Performance and volume,
live retrieval, scheduling, Alabama’s actual implementation timing,
claim-unit mapping and conversion, FUL rounding policy, real AAC/WAC,
and the 231 MB CMS official file (OD-7) remain outside this proof.
Real AAC permissions, licensed WAC coverage and delivery, production
refresh cadence, and publication of approved corrections carry forward.
