# PROTO-EMAIL (#6) — Contract v1.0
Status: Approved for implementation

## Decision and scope

D-E1: Tony approves a new dedicated local PostgreSQL database for #6
under Friday’s conditions. Apply the same six isolation conditions as #4.
Put a database guard on every executable entry point. Explicitly refuse
the #1 math and #4 reference-data databases by name. Use a dedicated
non-superuser runtime role. No product or hosted database, environment
files, real credentials, external network, commit, or push.

Build a local report-email workflow with synthetic data and a simulated
provider. This supersedes the live-provider staging plan for #6.
Friday’s QA Lead Review of 2026-12-08 is incorporated in full, including
E-1 through E-22 and all six exit criteria. Include it unchanged under
QA_RECORDS/.

## Send identity and preparation

Use the exact key (report ID, report-content hash, normalized recipient).
Trim and lowercase the address for this prototype. A duplicate request
reuses the existing ledger record. A changed report version may send
once and must link to its predecessor. Disable intentional resends of
the same version. Product authorization for resends remains open.

Prepare From, per-pharmacy Reply-To, recipient, subject, body, and report
reference by hash. Exercise placeholder attachment and link modes
behind one switch. Keep the rendered-message hash and outcome history
in the ledger. Keep report content out of logs.

Use two synthetic pharmacies. Reject cross-pharmacy report, Reply-To,
or recipient pairings. Permit only reserved test domains and reject a
real-looking recipient before queuing. The only transport is the local
simulator. Reject a non-local target before any connection. No provider
key may be read.

## State and recovery

Enforce this transition matrix in PostgreSQL. Refuse every unlisted
transition and verify that the state remains unchanged.

- PREPARED -> CLAIMED
- CLAIMED -> ACCEPTED, REJECTED, or UNRESOLVED
- REJECTED -> CLAIMED only for a confirmed temporary rejection, within
  the documented retry bound, using the original idempotency key
- UNRESOLVED -> ACCEPTED or REJECTED when provider evidence resolves it
- ACCEPTED -> DELIVERED, BOUNCED, or COMPLAINED
- DELIVERED -> COMPLAINED

A same-key retry used to reconcile an unresolved attempt stays on the
original attempt. It may run only within the simulator’s modeled key
retention window. After expiry, use status reconciliation or a recorded
human decision. A human decision alone cannot establish delivery. A
permanent rejection is final and keeps the provider’s reason.
Ambiguous errors and abandoned claims after a crash become UNRESOLVED.

Keep provider acceptance and delivery in separate fields and wording.
Duplicate events are harmless. Record out-of-order and unknown events
without incorrectly advancing or regressing state. Test a delivery
event arriving before acceptance and reconcile it once linked. Bounce
and complaint events never initiate a resend.

## Required proof

- Normalize the mixed-case, trailing-space example in E-1 to one send.
  Send a changed version once and verify its predecessor link.
- Exercise both timeout fixtures: accepted with response lost, and
  never received. The sender sees UNRESOLVED in both. Resolve each to
  exactly one provider-held message using the supported reconciliation
  paths. A normal retry cannot create a fresh attempt.
- Kill the worker after the provider call and before recording the
  outcome. Restart with the attempt unresolved and one provider message.
- Run two synchronized workers against the same pair repeatedly. Record
  the trial count and assert exactly one provider call per trial.
- Verify the provider-held count for every scenario. Require one for
  acceptance, resolved timeouts, crash, concurrent claim, and retry
  after key expiry. Require zero for permanent rejection,
  cross-pharmacy pairing, and a real-looking recipient.
- Record simulated same-key/same-body, same-key/different-body, and
  expired-key semantics with the public documentation references that
  inform the assumptions. Identify any simulator-only assumptions.
  Use a simulated clock. Prove the local ledger still prevents a
  second send once the simulator forgets the key.
- Refuse direct INSERT, UPDATE, DELETE, and TRUNCATE of the send ledger
  by the runtime role. Check the ledger hash and provider count after
  each refusal. Keep legitimate writes behind controlled operations.
- Catch both planted defects in named cases using provider counts:
  duplicate checking removed, and timeout misclassified as a clean
  failure and resent. Catch a deliberately wrong expectation too.
  Restore the real implementation and confirm the suite passes.

## Handoff and acceptance

Run two campaigns from empty state. Compare outcome files for identical
results. Package code, fixtures, documented dependencies and versions,
outcome evidence, offline verification, and Friday’s review in a
standalone ZIP. Include checksums, a SHA-256 sidecar, and an engineering
transcript from clean extraction. Friday independently reruns it on her
own fresh local database.

FINDINGS and the Phase 6 transfer record these open items: real provider
idempotency and delivery-event authenticity, sender-domain setup,
Reply-To behavior in real clients, attachment size limits, final PDF,
attachment versus link, whether patient data may pass through the
provider, resend authority, unresolved alert timing, preview and
confirmation, bounce feedback into PBM address corrections, and the
production sending domain. Prototype closure covers simulated behavior.
