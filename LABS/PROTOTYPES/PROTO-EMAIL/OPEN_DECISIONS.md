# Open decisions

Nothing here is decided by this prototype. IDs continue from the QA Lead's review where it names the item.

## Kept open by the contract and the QA Lead's review

| ID | Decision | Who |
|---|---|---|
| OE-1 | Final PDF format of the report | Director, Architect |
| OE-2 | Attachment or link in production. Both are represented behind one switch here; neither is chosen | Director |
| OE-3 | Who may authorise an intentional resend of the same report version. Disabled here; `email.resend_same_version` always refuses | Director |
| OE-4 | How long a send may stay unresolved before a person is alerted | Director, Architect |
| OE-5 | The preview-and-confirm step planned for Phase 6 | Architect |
| OE-6 | Bounce feedback into PBM address corrections | Director |
| OE-7 | The production sending domain and its setup | Director |
| OE-8 | Whether patient data may pass through the mail provider at all | Director (compliance) |
| OE-9 | The real provider, its idempotency behaviour, and the authenticity of its delivery reports | Architect |
| OE-10 | Reply-To behaviour in real mail clients; attachment size limits | Architect, QA |

## Raised by the QA Lead's verdict of 2026-12-08 (QF-E5)

| ID | Decision | Behaviour today |
|---|---|---|
| OE-19 | A report that changes and then changes back to earlier content: should it be sent again? | Not sent again. That exact version already went to that recipient, so the existing record is reused (QA Lead's probe QA-3) |
| OE-20 | The same pair requested in the other delivery mode (attachment after link, or the reverse) | Ignored. The first mode stands; the request returns the existing record (QA-3) |
| OE-21 | A permanent rejection ends that pair for good. Is that intended? | Yes today: the only way out would be a resend, which is disabled (OE-3). QA-4 |

Also from the verdict, as requirements for Phase 6 rather than open choices: time must come from the database (QF-E1); one reconciler at a time (QF-E2); the claim lease must outlast the longest provider call (QF-E3); delivery reports must be authenticated (QF-E4). See `PHASE_6_TRANSFER.md` section 5.

## Raised by the engineering work

| ID | Decision | Why it matters |
|---|---|---|
| OE-11 | Is "status query found nothing" enough to call a send *confirmed not received* and allow the bounded retry? The prototype says yes (T04, R06). | With a real provider a status lookup can lag. Too early a "not found" would cause a duplicate. See `SIMULATOR_ASSUMPTIONS.md` A-6 |
| OE-12 | Can the real provider look a message up by a reference the sender supplies? | Without it, the status path (T02, T05, K01) does not exist and only the same-key retry inside the window or a person can resolve a lost answer |
| OE-13 | What a human decision "treat as accepted" should allow afterwards. Here it leaves the record ACCEPTED with no provider identifier, and later delivery reports for that message cannot be linked (E10). | A way to attach provider evidence later is not built |
| OE-14 | What a human decision "treat as not sent" should allow afterwards. Here it is final (T09). Sending again would be a resend, which is OE-3 | |
| OE-15 | The numbers: retry bound 3, retry delay 60 s × n, claim lease 300 s, ledger key window 82,800 s. All are placeholders in `email.setting` | |
| OE-16 | Address normalisation beyond trim and lowercase (plus-tags, dots, internationalised addresses). Contract v1.0 fixes trim and lowercase for the prototype only | Two spellings of one mailbox would be two pairs |
| OE-17 | A recipient may be on both pharmacies' lists (B02). The boundary enforced is "the recipient must be on *this* pharmacy's list". Confirm that is the intended rule | |
| OE-18 | A connection failure before any byte is sent is treated as a timeout (UNRESOLVED), the cautious choice. It could be treated as "not sent" | More unresolved records during a provider outage |
