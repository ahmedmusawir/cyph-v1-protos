# PHASE_5_TRANSFER — what carries over to the product, and what does not

## Carries over as a design

- **Claim identity is store plus claim identifier.** Refills are separate claims. The identifier is stored exactly as received.
- **The store is never taken from the caller or the payload.** A run is opened with the store's key-and-NPI pair, the database resolves the store, and every later write names the run only. One importer role serves every store.
- **The importer has no table access.** It can only call four functions. A page is one function call, so the database decides, row by row, what is inserted, updated, left alone or rejected.
- **One page, one transaction.** Either every row of the page is dealt with or none is.
- **The count identity is a database constraint,** not only a test: a run record whose parts do not add up cannot be written. So is "a run cannot be marked succeeded unless it reached the last page".
- **Progress can only be recorded for a page already stored.** The database refuses the reverse order.
- **Nothing is deleted.** A correction moves the earlier version to a history table that names the run.
- **Unknown fields are dropped before the database.** Only a plain field name and a count are kept.
- **Rejected rows are listed with a reason** and the first 64 characters of the raw text of the one named field that failed.
- **One bad row never stops a page.** Each row is read and applied on its own inside the page's transaction. A row that cannot be read, is over a length limit, or raises any data error is rejected alone.
- **No lock that a caller can take by hand decides anything.** Run ownership is a row in a table no caller can touch; ordering is a row lock on a table no caller can touch. Nothing is shared between stores.

## Should change in the product

- **Store the page and record its progress in one transaction.** Here they are two steps, because the contract tests a failure between them (L-10 b). One transaction removes that failure.
- **A real clock.** The simulated clock exists so that two runs give identical files.
- **Dead runs.** Here a run left "running" by a dead importer is noticed when the next run for that store opens. The product needs a time limit or a monitor as well.
- **How a run is tied to its opener.** Here it is the database session (process number plus start time). **That does not survive a connection pooler,** which hands one database session to many callers, and the hosted product is likely to use one. The product needs a secret handed to the opener when the run is opened (stored only as a hash, with an expiry) or one transaction per run. The rule itself carries over: only whoever presented the store's pair can write to the run, and nothing a caller can take by hand counts.
- **Length limits and shapes.** The limits here are assumptions. With real data, set them from what Liberty sends, add a shape rule for the claim identifier and the drug code, and decide whether any raw text of a rejected row may be kept at all.
- **A marker far in the future** (QF-L4) blocks every later correction of that claim. The product should refuse a marker later than the time of the pull.
- **The reader roles.** Here each store has a database role. The product will have signed-in users, not a database role per pharmacy; the read barrier must be tied to the product's sign-in. **Isolation in a local database is not isolation in the hosted product or its sign-in (L-24).**
- **Where the key-and-NPI pairs live.** Here they are a table only the owner can read, loaded from a fixture. The product needs a secret store, and a rule for who may add a store.

## "Succeeded" on a restarted run is not proof that nothing was skipped (RW-3, QF-L3)

This is a limit of the design, not a fault that was fixed. It is tested and graded (rework stages 70 to 75).

- **What happens.** A restart begins at the page after the last one recorded as done. Pages are numbered by position in whatever the feed serves at that moment. If a claim that was on an earlier page has left the feed since, every later claim moves up one place. The claim that moves from the restart page back onto an already-done page is never asked for. The restarted run still reaches a short last page and closes as "succeeded".
- **Shown.** Nine claims, pages of three, the import killed during page 3, the first claim removed, then a restart: the restarted run is "succeeded" with eight of the nine claims stored, and the seventh claim is missing. The next full run stores it.
- **The same can happen inside one run** if a claim leaves the feed between two page requests. That case is not tested.
- **Why it cannot be closed here.** The feed is read by page number, and the rehearsal has no total count and no stable cursor to check against.
- **What the product must do.**
  1. Treat a restarted run's "succeeded" as "reached the end", not as "complete". Only a run that started at page 1 and was not interrupted can be called a full pass, and even that one is exposed to a feed that changes while it is read.
  2. After any restart, run one more full pass of the same window before the window is called done. Runs are safe to repeat: a replay changes nothing.
  3. Overlap the windows of scheduled pulls, so that a claim missed once is asked for again.
  4. If Liberty offers a total count, a stable sort key or a cursor, use it: compare the number of distinct claims received with the total, or page by key instead of by position.
  5. Record on the run whether it was a restart (it is: `resumed_run`), and show it wherever "succeeded" is shown.

## Does not carry over until real Liberty is seen

Everything in `FEED_ASSUMPTIONS.md`. In particular:

- **The old-versus-new rule depends on a last-changed marker.** If Liberty has none, the rule cannot be used as built.
- **The five fields may not all be in `/claims`.** Frank's code takes the drug code and the quantity from a second call that returns patient information.
- **Frank's code keeps one row per fill and prefers the "Primary" coverage row.** That suggests `/claims` can return more than one row per prescription fill. If so, store plus prescription-and-refill is not unique, and the real claim key needs another part. This is the most important thing Part B and Part C were meant to measure.
- **The last-page rule** (a short page ends the pull) is Frank's and is unconfirmed.

## Not built, on purpose

Scheduling of pulls. Any delete or reversal handling. Keeping raw pages. Other pharmacy systems. Rate-limit handling.
