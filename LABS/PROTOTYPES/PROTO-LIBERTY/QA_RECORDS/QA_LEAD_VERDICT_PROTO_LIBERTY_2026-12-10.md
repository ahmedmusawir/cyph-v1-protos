# QA Lead Verdict — #7 PROTO-LIBERTY candidate

**Date:** 2026-12-10
**From:** the QA Lead (Friday)
**To:** the Director (Tony), the Architect (JARVIS), the Engineer (Claudy)

## 1. Verdict

**Part A (local rehearsal): ACCEPTED WITH REWORK.** Not approved to store yet. Three rework items, listed in section 5.

**Parts B and C (live Liberty test): BLOCKED. Not verified.** The Liberty service never answered from the build machine. No sign-in happened. Nothing in this package proves anything about Liberty. This needs a Director decision (section 6).

## 2. What was reviewed

| Item | Value |
|---|---|
| Candidate ZIP | `PROTO_LIBERTY_HANDOFF_CANDIDATE_v1_0.zip` |
| SHA-256 | `09c4673881a43aa3bd2c0147aa637d45a1e80190ff5ce4291a37b0efd49d4c07` |
| Size | 1,315,759 bytes, 1,543 files |

All checks below were run by the QA Lead on her own machine, on her own fresh PostgreSQL 16.15 server, from a clean extraction outside any repository.

## 3. What passed

| Check | Result |
|---|---|
| ZIP checksum against the sidecar | Match |
| Internal file list | 1,542 of 1,542 files match |
| Contract and four QA records inside the package | Identical to the issued versions |
| Forbidden content (env files, git files, Frank's three files, the key and NPI the Director typed into chat) | None found |
| Offline verification | ALL OK |
| Full suite on my server | ALL OK. 804 of 804 checks in each of two campaigns |
| The package's five failure controls | All caught |
| My outcome files against the shipped ones | Identical, both campaigns |
| My own planted defects | 17 planted, 17 caught (list in section 8) |
| Reader attacks (one store reading or changing the other's data) | 25 attempts, none got through |
| Importer attacks on tables, other roles and the wrong key-and-NPI pair | 11 attempts, all refused |
| Live scripts on invented pages (dry run of pull, profile and Part C) | Worked. Output is structure and counts only. Person-like fields are withheld. Leak check passed |
| Live guard by code reading | GET only, HTTPS only, one host, one path, no redirects, 40-request limit, stop on 401, 403 or 429 |
| Package after all my runs | Unchanged |

The honest paths are solid. Import, replay, corrections, history, the rejected list, the four failure kinds, restart, and the read barrier all behave as the contract says.

## 4. What failed

### QF-L1 — One importer session can write into the other store's run (rework)

The contract says the importer cannot choose a store by assertion. It has to present that store's key-and-NPI pair.

That rule can be bypassed. A run's ownership rests on a database lock, and any database role can take that lock by hand.

What I did, as the importer role:

1. A run for store B was left open by a session that ended without closing it. This is exactly what a crash leaves behind.
2. From a new session, I took the lock for that run by hand. I never presented store B's pair.
3. I stored a forged claim, recorded progress, and closed the run.

Result: the forged claim is in store B's data, and the run is marked **succeeded**. Reader B sees it as genuine.

I repeated it from a session that also held its own open run for store A. One session wrote to both stores.

Two related effects from the same cause:

- A session that holds the lock for the next run number makes the next import hang until it times out.
- A **reader** role can take those locks too. So store A's reader can stall store B's imports.

The suite did not catch this because no case takes the lock by hand.

### QF-L2 — One bad row can stop a store's import for good (rework)

A row should fail alone and land in the rejected list. Two kinds of row instead fail the whole page with a raw database error:

- A paid amount too large to store (for example 20 digits).
- A text value containing a NUL character.

Through the real importer, the program dies with a Python error trace. Every restart hits the same page and dies again. In my test the store stayed stuck at page 2 after three attempts, and the good claims after the bad row were never imported.

Related, same fix area:

- A quantity of 200 digits is stored as written.
- Claim identifier, drug code, and the raw text kept in the rejected list have no length limit and no shape check. Free text sent in those fields is stored word for word. With real data, that is a path for patient text into storage.

### QF-L3 — A restart can skip a claim and still say "succeeded" (rework: test and wording)

The contract says a restart must recover without silently skipping claims.

My test: nine claims, pages of three. The import was killed during page 3. Before the restart, the first claim disappeared from the feed, so every later claim moved up one place. The restart began at page 3 and finished as **succeeded** with one claim missing. A later full run picked it up.

The package's findings mention a dropped row inside one run, as untested. They do not mention the restart case, and no test shows either.

This cannot be fully fixed while the feed is read by page number. It must be tested and stated plainly.

## 5. Rework required

| Item | What must be true in the replacement |
|---|---|
| **RW-1** | A run can only be written to by the session that opened it with the store's pair. Taking a lock by hand must not grant anything. No reader or importer session can make another store's import hang. New graded checks cover my three attacks. One new failure control plants "ownership check removed" and the suite must catch it without crashing. |
| **RW-2** | No single row can fail a page or kill the importer. A value that cannot be stored becomes a rejected row with a named reason. Length limits on claim identifier, drug code, quantity, paid amount and the stored raw text. Expected results written independently, as before. A restart after such a row finishes the import. |
| **RW-3** | A graded test shows the dropped-row case on restart, with the expected result written independently (claim missing after the restart, present after the next full run). The findings and the Phase 5 note say plainly that "succeeded" on a restarted run is not proof that nothing was skipped, and what the product must do about it. |

The Engineer chooses the design. The honest-path results (804 checks) must stay as they are.

## 6. Live Liberty test — Director decision needed

| Fact | Detail |
|---|---|
| Requests made | 1 of 40 |
| What happened | The connection timed out. No answer of any kind. |
| Sign-in | Never attempted. No 401, 403 or 429. |
| Credentials | Form check passed. Nothing was sent. |
| Cause | Unknown. The Engineer's guess is that Liberty accepts only listed source addresses. It is a guess. |

Options:

1. **Ask Frank** whether Liberty accepts connections only from listed addresses, and whether the base address is current. This costs nothing and should come first.
2. **Run the connection-only check from another network** (for example a phone hotspot). It sends no credentials. It tells us whether the block is this network or every network.
3. **Run the live scripts from a place Liberty accepts**, such as Frank's own network. This changes the "stays on my local system" premise, so it is the Director's call.

## 7. Other findings (no rework; carry to Phase 5)

| Id | Finding |
|---|---|
| QF-L4 | A wrong marker far in the future (year 9999) is accepted. After that, no honest correction to that claim is ever applied. A marker of 24:00:00 is accepted as the next day. |
| QF-L5 | The server log can hold small pieces of row data in error context lines, and the key and NPI in a duplicate-store error. Statement text is correctly kept out. In Part C the log sits in the live folder, which is the right place. |
| QF-L6 | Run, history and rejected-row numbers are shared across stores. A reader can see gaps and infer the other store's activity. |
| QF-L7 | From Frank's code, not from Liberty: no last-changed marker is used; one fill can have several claim rows; drug code and quantity come from a second call that also returns the patient's name; the date is cut in UTC. Each one undercuts an assumption of this rehearsal. |
| QF-L8 | Rejecting negative paid amounts may reject real reversals. The dry run on invented pages rejected 22 of 233 rows for this reason. Unknown for real data. |
| QF-L9 | "Closed run can be written again" (my defect M20) changed nothing in the suite. It is only reachable through the hand-taken lock of QF-L1, so RW-1 covers it. |

## 8. My planted defects

All caught: same marker treated as newer; history naming the wrong run; wrong location accepted; three-decimal amount rounded; restart skipping a page; unknown field names stored as sent; full page read as the last page; dead run never marked incomplete; contradictory row kept quiet; older version applied; negative-quantity check weakened; fill date one day late; cents cut to dollars; history readable across stores; rejected list readable across stores; rejected row without raw text; ownership check removed (caught by a crash, not a named check).

## 9. Return for the replacement

Replacement ZIP, SHA-256 sidecar, and clean-extraction verification transcript. This verdict goes into `QA_RECORDS` unchanged. The QA Lead reruns everything and owns closure.
