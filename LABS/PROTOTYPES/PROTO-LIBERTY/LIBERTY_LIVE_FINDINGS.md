# LIBERTY_LIVE_FINDINGS — Part B, live read-only discovery

**Status: BLOCKED. The Liberty service could not be reached from the build VM. No sign-in was attempted. Nothing about Liberty was observed.**

Written by hand from the three released files in `live_results/`. Each passed the leak check before it left the live folder. No profiling was possible, because there is no response to profile.

## What happened

| Step | Result |
|---|---|
| Credentials file form check (names, no empty value, no quotes or spaces, NPI ten digits, https) | Pass. The key line is named `LIBERTY_CUSTOMER`; the Director decided it is the raw location key. |
| Request 1 (step S1 of `REQUEST_PLAN.md`) | No answer. The connection failed after 22 seconds. No status code was received. |
| Connection-only check, run twice, hours apart (no HTTP request, no credential sent) | The host name resolves to one public IPv4 address. A TCP connection to port 443 times out. No TLS handshake was reached. |
| The VM's own network | It has a default route. No proxy variable is set. |

- **Requests used:** 1 of 40. It is counted although it never left a TCP handshake.
- **401, 403, 429:** none. The stop marker was not written.
- **Raw responses saved:** one empty file.

## What this does and does not show

- It does **not** show that the credentials are wrong. They were never presented.
- It does **not** show that the service is down.
- A time-out, not a refusal, on a public address is what a firewall that only accepts listed source addresses looks like. That is a guess, not a finding. Other causes are possible: outbound filtering on this VM's network, or a base address that is not the service's.

## The eleven questions of Addendum 02

| # | Question | Answer |
|---|---|---|
| 1 | Does sign-in work for this store? | Not tested. The service was not reached. |
| 2 | Which field is the claim identifier, and does it carry a refill suffix? | Not tested. |
| 3 | Do the five fields the importer needs exist, and under what names and formats? | Not tested. |
| 4 | Paging: style, limits, last-page signal, ordering | Not tested. |
| 5 | Date filters: which fields, and whether the ends are inclusive | Not tested. |
| 6 | Is there a last-changed marker on a claim? | Not tested. |
| 7 | Do negative quantities or payments occur; is there a status or reversal field? | Not tested. |
| 8 | The format of dates and whether they carry a time zone | Not tested. |
| 9 | How far back history goes | Not tested. |
| 10 | Rate-limit headers | Not tested. |
| 11 | Which fields look like patient information; can a caller leave fields out? | Not tested. |

Location binding (a wrong key-and-NPI pair) was not tested and was never going to be: Addendum 02 forbids it.

## What Frank's code suggests, to be checked when Part B can run

These come from reading `imports.py` and `liberty_client.py`. They describe his code, not Liberty.

- `/claims` rows carry `ScriptNumber`, `RefillNumber`, `Coverage`, `DateSubmitted`, `RepliedTotal`, `BIN`, `PCN`, `AuthNumber`.
- His code keeps one row per prescription fill and prefers the row whose `Coverage` is "Primary". So one fill may have several claim rows. If so, store plus prescription-and-refill is **not** a unique claim key.
- He takes the drug code, the quantity and the patient's name from `GET /prescription/{scriptNumber}/{refillNumber}`. So `/claims` alone may not carry the five fields.
- He reads `DateSubmitted` as a date-and-time and cuts it to a date in UTC. The fill date could shift by a day.
- No last-changed marker appears in his code.

## How to run Part B once the service is reachable

Nothing needs rebuilding. From the module folder:

```
python3 -I scripts/live/cred_check.py        # form of the credentials file; yes/no only
scripts/live/gate.sh net_diag.py             # connection only; no HTTP request
scripts/live/gate.sh live_pull.py            # the planned requests; 39 of the 40 remain
scripts/live/gate.sh --copy-to live_results live_profile.py
scripts/live/part_c.sh ~/.cache/cyph-protos/liberty/c1
```

The pull script resumes: a step that got no answer is run again; a step that got an answer is never repeated. After the first profile, the field names it shows decide `scripts/live/adapter_map.json` and the `--key` and `--range` options of a second profile.

## The leak check

`live_results/LEAK_CHECK.txt` holds the check over this report, the ledger, the Part C result and the connection check. With no response saved, the values it searches for are the credential values, the host name and the two sign-in headers built from them. The check was also proven on invented pages, with a planted leak that it caught (`ENGINEERING_REPORT.md`, section 4).

**The QA Lead cannot rerun Parts B and C and will not be sent the live folder.** Her review of them is of the plan, the scripts, this report, the ledger and the leak check.
