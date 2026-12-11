# QA Lead Review — PROTO-EMAIL (#6) proposed scope

**Date:** 2026-12-08
**Issued by:** the QA Lead
**To:** Director, the Architect, the Engineer
**Reviewed:** the Director's scope statement for #6 of 2026-12-08 (pasted text, no contract file yet)
**Result:** **Scope accepted with the changes below.** One Director decision is needed before the build (D-E1). The Engineer should receive this file and include it unchanged in the package under `QA_RECORDS/`.

## 1. What the scope already gets right

- Acceptance, explicit rejection, timeout and retry are the four cases that matter.
- Provider acceptance is kept apart from confirmed delivery.
- An unresolved timeout must not cause a blind resend.
- A failure control on the duplicate check is required.
- Placeholder report, synthetic data, simulated provider, local only. PDF format and attachment-versus-link stay open.

## 2. A scope change to record

The sprint note of 2026-11-28 planned this prototype against the real mail provider on the staging domain, with a per-pharmacy Reply-To and bounce handling. The scope is now a simulated provider. That is a sound choice for proving our own logic. It means the prototype **cannot** prove anything about the real provider. The findings must say so in plain words (see E-14).

## 3. Acceptance criteria changes

### Identity of a send

- **E-1 — Define the pair.** "The same report-recipient pair" must be an exact, written key: report identity, report version (a hash of the report content), and the recipient address after normalisation. Trimming and letter case must not create a second pair. Evidence: `Billing@Example.com ` and `billing@example.com` for the same report version count as one pair.
- **E-2 — A changed report is a new send, on purpose.** A new report version to the same recipient is allowed and is recorded as a new version, linked to the earlier one. Evidence for both: the duplicate is refused, the new version is sent once.
- **E-3 — A deliberate resend is a separate, recorded act.** If the prototype allows resending the same version at all, it needs an explicit authorisation recorded with who and why, and it gets its own attempt number. No automatic path may create one. Who may authorise it in the product stays an open decision.

### Outcomes and state

- **E-4 — Write the states and the allowed moves.** At minimum: prepared, claimed for sending, accepted by provider, rejected, unresolved, and later delivered or bounced. The contract lists every allowed move. Every other move is refused by the database, not only by application code. Evidence: one refusal case per forbidden move, with the state unchanged after it.
- **E-5 — Count at the provider, not in our log.** The pass condition for every duplicate scenario is the number of messages the simulated provider holds for that pair: exactly one. Our own send log agreeing with itself is not proof.
- **E-6 — Two kinds of timeout.** The simulator must produce both: (a) the provider accepted the message and the answer was lost; (b) the provider never received it. The sender cannot tell them apart. In both, the record becomes unresolved and no new send is created.
- **E-7 — How an unresolved send gets resolved.** Only by one of: a retry carrying the same idempotency key; a status query to the provider; a recorded human decision. Evidence for (a) and (b) each: after resolution the provider holds exactly one message.
- **E-8 — Crash between sending and recording.** Kill the sender after the provider call and before the outcome is stored. On restart the record is unresolved. It is not sent again. Provider count stays one.
- **E-9 — Two senders at once.** Two workers pick up the same pair at the same moment. Exactly one provider call results. Run it enough times to be meaningful and state the number.
- **E-10 — Rejections are not all alike.** A permanent rejection (bad address, refused content) is final and visible, with the provider's reason kept. A temporary one (rate limit, provider busy) may be retried a bounded number of times with the same key. An ambiguous provider error is treated as unresolved, never as a clean failure.
- **E-11 — Acceptance is not delivery.** Separate fields and separate words. The simulator later reports delivered, bounced and complained. Those reports must also be handled when they arrive twice, out of order, or for a message we do not know. A bounce after acceptance changes the record to bounced and does not trigger a resend. No log line, field or message uses "delivered" or "sent successfully" for an accepted message.

### The simulator

- **E-12 — The simulator's rules are assumptions, written down.** State exactly how it treats a repeated key with the same body, a repeated key with a different body, and a key older than its retention window. Mark each rule as an assumption about the real provider with the public documentation source, not as a proven fact.
- **E-13 — Our own ledger is the first guard.** Duplicate prevention must not depend on the provider remembering the key. Evidence: a retry made after the simulator has forgotten the key still produces no second message.

### Controls

- **E-15 — Two planted defects, not one.** (1) The duplicate check removed. (2) A timeout treated as a failure and resent. Each must make the suite fail on named cases, counted at the provider; the real code is then restored and the suite passes. Keep the wrong-expectation control from #4 as well.

### Preparation of the email

- **E-16 — What is prepared and logged.** From address, per-pharmacy Reply-To, recipient, subject, body, and a reference to the report by hash. The log keeps a hash of the rendered message and the outcome history. It does not keep the report content. Attachment and link are both represented behind one switch, neither chosen.
- **E-17 — Pharmacy boundary.** A send that pairs one pharmacy's report with another pharmacy's Reply-To or recipient list is refused. Two synthetic pharmacies are enough.
- **E-18 — Synthetic recipients only.** Addresses use reserved test domains. Evidence that no real address can be queued: a control with a real-looking domain is refused.

### No live send, proven

- **E-19 — The transport cannot reach a real provider.** The only transport in the package is the simulator on the local machine. No real provider key is read, and no variable such as a provider API key is consulted. Control: an attempt to point the transport at a non-local address is refused before any connection.

### Method and package

- **E-20 — Same isolation and packaging standard as #4.** Dedicated local storage with a guard on every script; no env files; no network; no commit or push. Two campaigns from empty with identical outcome files; offline verification from the ZIP alone; checksums and sidecar; runtime versions recorded; a clean-extraction transcript.
- **E-21 — Deterministic time.** Timeouts, retry delays and key expiry run on a simulated clock. No test depends on real waiting.
- **E-22 — Test every write, and its effect.** Lesson of #4: for the send ledger, test insert, update, delete and truncate by the runtime role, and check the provider count and the ledger hash after each refusal.

### Honest limits

- **E-14 — What is not proven.** FINDINGS and the Phase 6 transfer must list: the real provider's idempotency behaviour; real delivery, bounce and complaint reporting and its authenticity; sender-domain setup; the per-pharmacy Reply-To as real mail clients treat it; attachment size limits; the PDF; whether patient data may pass through the provider at all. None of these is closed by this prototype.

## 4. Decision for the Director

- **D-E1 — Where the ledger lives.** "No product database" is clear. It does not say what the prototype may use. Duplicate prevention under two senders at once is a database property, and proving it on a different engine than the product's would not transfer. **Recommendation:** a new dedicated local PostgreSQL database for this prototype only, under the same isolation waiver and six conditions as #4, with every script refusing the #1 and #4 prototype databases by name. This needs the Director's extension of the waiver, as D-R1 did for #4.

## 5. Kept open, outside the prototype's verdict

Final PDF format. Attachment versus link in production. Who may authorise a deliberate resend. How long a send may stay unresolved before a person is alerted. The preview-and-confirm step planned for Phase 6. Bounce feedback into PBM address corrections. The production sending domain.

## 6. Exit evidence I will grade

1. Provider count of exactly one for: accepted; both timeout kinds after resolution; crash; two senders; retry after key expiry.
2. Provider count of zero for: permanent rejection; cross-pharmacy send; real-looking recipient.
3. Every forbidden state move refused with state unchanged.
4. Delivery reports handled when duplicated, out of order and unknown.
5. Both planted defects and the wrong-expectation control caught.
6. Two identical campaigns, offline replay, and my own run from a clean extraction on my own database.
