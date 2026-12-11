# Director waiver — PROTO-MATH-VECTORS isolation

**Date:** 1 December 2026, Asia/Dhaka
**Decided by:** Tony (Director)
**Recorded by:** Friday (QA Lead), prototype lab
**Scope:** PROTO-MATH-VECTORS only. It does not extend to any other prototype.

## Why a waiver was needed

CONTRACT.md §4 requires a machine with no product checkouts or product credentials. The Engineer's status report of 1 December 2026 found, on the Ubuntu VM, without reading, moving or deleting anything:

- OwedBook source inside the prototype repository's working tree.
- A `.env.local` in that working tree holding the DEV database URL and secret-key variables.
- Stored gcloud credentials.
- Old review packs under `~/Downloads/_ARCHIVE`.

The Engineer stopped and asked for a decision: a clean VM, or a recorded waiver.

## The decision

The Director approves the isolation waiver for PROTO-MATH-VECTORS only, with all conditions below. The prototype proceeds on the existing Ubuntu VM.

## Conditions

1. A dedicated local prototype database and a non-superuser runtime role.
2. Every database script rejects non-local destinations and any database other than the dedicated prototype database.
3. No `.env` file from the repository or its parent directory may be loaded. The Engineer must not open or source the relocated file.
4. No gcloud commands in this module.
5. The Director checks that no env file is staged before any commit.
6. Isolation is reassessed before any prototype that uses hosted services or real data.

## Director actions reported complete

- The Director personally moved `.env.local` out of `cyph-v1-protos` into its parent directory, `~/NEXTJS/CYBER_PHARMA/`. The repo-root listing now shows only the example env files.
- PostgreSQL 17.12 installed natively inside the Ubuntu VM; cluster `17/main` created. The Engineer must still verify service readiness and the actual server version before executing tests.
- The source bundle is in the VM's Downloads folder. The Engineer must identify the correct bundle and verify its hashes.

These are the Director's reports. They are not yet evidenced by an Engineer run.

## Environment facts as stated by the Director

- Repository folder: `~/NEXTJS/CYBER_PHARMA/cyph-v1-protos`
- Module: `LABS/PROTOTYPES/PROTO-MATH-VECTORS/`
- PostgreSQL: native on the VM, by the Director's decision, so the server can be reused later.

## Recorded as unconfirmed

- **Repository origin.** The historical origin of `cyph-v1-protos` is not confirmed. The Architect is to direct the Engineer to inspect Git metadata and record it. It must not be assumed to be the retired Phase 3 repository.
- **DEV's PostgreSQL major version.** Not confirmed. The prototype proceeds on 17.12 under the QA Lead's allowance: NUMERIC results do not depend on the major version. The evidence must say "DEV version not confirmed".

## What this waiver does not do

- It claims no prototype execution and no math PASS.
- It does not remove QA review items R1 (row-wise and set-based paths), R3 (failure control run) or A1 (midpoint finding). They remain required.
- It does not authorize hosted databases, real data, or changes to product configuration.
