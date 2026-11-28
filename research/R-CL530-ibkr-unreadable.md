# R-CL530 — an IBKR read the gateway refused is not an empty account

F72-FILL-CAPTURE-UNSCHEDULED, row CL-530. Session A9, 2026-11-11. Hand:
Hussain at A9's terminal ("Take cluster F72-FILL-CAPTURE-UNSCHEDULED"),
recorded by amos-assistant (board F72#2).

## Route

The claim, with its file and quote: `adaptive_apex/connectors/ibkr_state_provider.py`
`fills_recent`: *"if r.status_code >= 400: return []"*, and the same shape in
`_positions`, `_orders` and `_account_summary`. Steps 1 to 6 of R4:

1. Our own data: `data/forward/fill_capture_runs.jsonl` holds 655 IBKR rows.
   495 read OK, and none of them has `n_read > 0`.
2. The provider's own docstring: *"NOT yet exercised against a live gateway
   ... a live connectivity test is what actually confirms these paths"*. That
   explains the mapping. It explains nothing about the error handling.
3. Provenance: CL-280 expects the IBKR arm to read UNREACHABLE until a login,
   but the record reads OK. This is clause (a): two owners contradict each
   other, and the contradiction is the finding.
4. Consumers: the fill capture, and the live path. `LiveIBKRAdapter`'s
   `get_open_positions` and `list_open_orders` feed `LiveBot.reconcile`.
5. What actually happened is in the gateway's own log (`gw.<day>.log`, read
   only). The defect claim SURVIVES: the venue refused the call, and the
   capture recorded it as served.

## Differential

- **(a) The provider swallows HTTP errors.** Separating evidence: HEAD's
  provider, fed a 401, returns `[]`, `[]` and a None summary (reproduced
  2026-11-11 from `git show 33003cfd`). On the record, every OK run's trades
  call answered 401, 500 or 400 in the gateway log. **Confirmed.**
- **(b) The capture misclassifies a raised error.** Rejected: `capture_once`
  records UNREACHABLE whenever the fetcher RAISES, and 167 IBKR rows did
  raise (ConnectionError) and read UNREACHABLE correctly.
- **(c) The account really had no fills.** This cannot be told apart from (a)
  on our own rows, which is the defect. The gateway log tells them apart: 478
  of the 495 OK runs were refused by the venue.
- **(d) Nothing knows the session state, so nothing can page.** Confirmed as
  the second gap. There is no record of `/iserver/auth/status` and no keepalive
  between capture cycles, and the alerts layer has no IBKR rule (`grep -i ibkr
  adaptive_apex/alerts/rules.py`: nothing).

## Gap

**What is missing:** a classification of the gateway's refusal, a record of
the gateway's own session word, a keepalive that holds a login, a page that
tells the owner in words, and a way to stop past OK rows covering hours the
venue never served.

**What the system does today without it:** it records IBKR OK over logged-out
hours and advances the watermark. The book ladder therefore reads IBKR as
measured, R-F72-3's hole rule cannot see a gap, and a live reconcile would
compare our book against an empty picture the venue never gave. The owner was
logged out for fifteen days and heard nothing.

## Classification

This sits outside every HALT class: no money, no venue order, no universe, no
compliance and no amendment. It is a read-path classification and a record.
Raising on a refused read moves the live path in the SAFE direction:
`LiveBot.reconcile` already catches a raised read, marks the adapter unhealthy
and returns RECONCILE_FAILED. The voids are an APPEND to a new record, and the
run record is never rewritten. **R-CL530-1 (provisional, self-resolved):** past
OK runs are voided only by the venue's own per-call refusal. This is the one
question the row raised for the build.

## Pre-mortem

Assume this fix failed a month from now. Why?

- The gateway changed its log format, so the void tool matches nothing. It
  then voids nothing, which is safe by its silence rule, and the tool prints
  UNMATCHED.
- IBKR returns a 200 carrying an error object on a new endpoint. That is
  covered for the four reads by `body_error`.
- The keepalive kept a session alive that the owner wanted closed. It tickles
  only while authenticated, and never logs in or re-initialises.
- The page fired on every IBKR daily reset. It does, once per episode, and
  that is the truth: the owner must log in again each time.
- The release was never adopted. Then nothing runs, and the report says so.

## Sources, graded

| Grade | Source | What it says, as used here |
|---|---|---|
| A | Yuan et al., "Simple Testing Can Prevent Most Critical Failures", OSDI 2014 | 92% of the catastrophic failures studied came from incorrect handling of non-fatal errors, and an empty or log-only handler is one of the trivial patterns behind 35%. Our `return []` is that pattern. |
| A | Huang et al., "Gray Failure: The Achilles' Heel of Cloud-Scale Systems", HotOS 2017 | Differential observability: a component's own health signal reads fine while its clients fail, so detection must take the client's view. That is the READS_FAILING leg. |
| A (vendor's own behaviour) | IBKR Web API authentication FAQ, read through search (the pages answer 403 to a fetch) | A session ends after about 5 to 6 minutes without requests; `/tickle` keeps it alive; a timed-out session can read `connected: true, authenticated: false`; a 401 means not fully authenticated. |
| B (practitioner; AWS sells the cloud the article argues for) | Gabrielson, "Avoiding fallback in distributed systems", Amazon Builders' Library | Fallback paths are hard to test and hide latent bugs; prefer pushing the failure to the caller. |
| B, **argues the other way** (Netflix publishes Hystrix to promote its resilience tooling) | Netflix Hystrix wiki, "How To Use": *"Fail Silent ... returning an empty response"*, recommended for most read commands | It holds where an empty answer is acceptable. It is not acceptable where the empty answer is itself recorded as a measurement, so it is rejected for this read. |
| A (method) | Begoli et al., PVLDB 14 (2021), already F72's basis | A watermark must track what the source can vouch for. |

## Reconciliation

- **Code against vault.** The vault row (CL-530) and CL-280 both assumed a
  logged-out IBKR arm reads UNREACHABLE. The code made that impossible. The
  cause is an **unbuilt intent**: the provider was a scaffold, and its own
  comment says it was never exercised.
- **Vault against research.** The row's remedy asks for the alert to read
  `auth/status`. The research (gray failure), backed by our own 11-07 log,
  shows that `auth/status` and `/tickle` can read healthy while reads fail. The
  row would have missed that, so the build adds the client-side leg. This is
  an **assumption the evidence has since overturned**, namely that the
  gateway's word is enough.
- **Research against code.** Hystrix's fail-silent advice is what the
  scaffold did. It does not apply where the answer is recorded as a
  measurement.

## Own measurement

Measured on this tree, read only (`data/forward/fill_capture_runs.jsonl`
against the gateway logs in the operator's `clientportal.gw/logs`):

- IBKR rows: 655, of which OK 495 and UNREACHABLE 160. No OK row has
  `n_read > 0`.
- Trades calls answered 200 on only 18 occasions since 2026-10-20: 5 on
  10-20, 2 on 11-04 and 11 on 11-06. The rest were 401, plus 16 answers of
  500 and 1 of 400 on 11-07.
- The void tool (dry run) gives 478 voids (401: 460, 500: 17, 400: 1), 14
  kept as served, and 3 unmatched on 2026-10-20 10:34 to 11:32, which stay
  OK.
- **The keepalive, derived from data.** On 11-04 the tickling stopped at
  16:45 and the next trades read, at 17:29, answered 401. On 11-06 there were
  1,199 tickles and every trades read answered 200.
- **The gray case, derived from data.** On 11-07 the gateway answered 2,007
  tickles 200 while trades answered 500 from 00:52 to 16:52.
- **Clock alignment.** The gateway log is UTC, and a call lands between -1 s
  and +1 s of `captured_at`, which sets the matcher's 5 s slack and 120 s
  window.

## Simulation

`scripts/mc_cl530_ibkr_unreadable.py` runs the shipped functions over 60
worlds per seed (14 days at minute resolution) and checks five invariants,
I1 to I5. Seeds 530 and 531 are fixed, and the fresh seed is the run day
(20261111). Every invariant holds on the build. Every plant reads RED:

| Plant | Reading |
|---|---|
| P1, the old provider | 31,952 false OK rows (fixed seeds) |
| P2, tickle read as health | 13 episodes unpaged |
| P3, the session word alone | 9 gray episodes unpaged |
| P4, no keepalive | 348,575 readable minutes lost after logins |
| P5, voiding by silence | 236 served runs voided |

The artifact is under `artifacts/cl530_ibkr_unreadable/`.

**Two of the gate's own readings were wrong on its first run, and RUNNING it
found both:**

- I3's window expression was malformed.
- P4 could not fail, because the plant still polled `auth/status` every
  minute, and that poll is itself a request that keeps the session alive.

Fixing I3 exposed a real cost. A READS_FAILING page can outlive its condition
by up to one capture cycle, because its observer reads hourly. That cost is
stated in the gate (`GRAY_LAG_MIN`) and accepted here.

**Scenarios the research covered and the gate checks:** a logged-out gateway,
a stopped gateway, an erroring gateway, the gray case, an idle timeout, a
daily reset, clock skew in the evidence, and a missing log day.

## Break test

- **Reused holdout and hindsight labels:** none. The voids are labelled by the
  venue's word at the time of each call, not by an outcome.
- **Small N per cell:** 478 voids against 14 kept.
- **Uncounted trials:** none; no strategy is judged.
- **Cost differences:** none.
- **A settled ruling it re-opens:** R-F72-2 and R-F72-3 stand unchanged. An OK
  run covers, and a voided run is not OK.
- **An existing module it duplicates:** none. It reuses `VenueError` and
  `RejectionClass` from `execution/venue_errors.py`, and the adapter's 60 s
  keepalive figure.
- **Rejected alternatives:**
  - Re-initialising a dropped brokerage session (`ssodh/init`) can displace
    the owner's other IBKR session. Never done.
  - Rewriting the 478 rows would break the append-only rule.
  - Voiding the unmatched runs would mean voiding by silence, and P5 measures
    the harm.

**Agreement:** all three legs agree. The code (HEAD's provider returns `[]`
on a 401), our own measurement (478 of 495 OK runs refused in the venue's log)
and the graded research (swallowed non-fatal errors, gray failure) point to
the same gap.

They disagree in exactly one place. The row's remedy trusted the gateway's own
session word, and both the 11-07 log and the gray-failure literature refute
that. The build follows the evidence, and the simulation's P3 measures what
the row's version would have missed.
