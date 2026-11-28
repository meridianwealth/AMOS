# F91 / R-F91-7 — closing the self-excuse gap: pre-registration addendum 3, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before any of the code
below exists. Its SHA-1 goes into `prereg_addendum3_sha1.txt` beside it.

Hussain HELD R-F91-7 (relayed by amos-assistant, 2026-10-19), verbatim: "im
talking about the known gap. how do we close it. research and break test
proposal. this is what will affect the build so i dont want any gaps left in
this particular resolve."

## The gap, and what the records hold today (R4 routing, steps 1 to 6)

**The gap.** A closing session can log a fault row naming its own red test
id, and so excuse its own close. The verdict prints the excuse, but nothing
stops it.

**What is recorded today.**
- **The fault door** (`tools/log_fault.py`) writes four things, and none of
  them is the LOGGING session:
  - the vault row;
  - the `FAULT_CLASS` entry;
  - the cluster;
  - one assignments event.

  The event is `row_added` with `session` = the cluster's INHERITED OWNER and
  `by` = the literal "tools/log_fault.py", or `handed` with a declared
  `assign_to`.
- **The assignments ledger** records hand-outs, closes and reopens. A
  `closed` verdict keeps `passed`, `missing` and `head`. It does NOT keep
  which reds were excused.
- **The verifier** (`owned_elsewhere`) excuses a red when its node id is a
  SUBSTRING of any OPEN row's text outside this cluster's rows. A substring
  match means a row naming `...::test_ab` excuses `...::test_a`, and a row
  naming `...::test_a[1]` excuses `...::test_a`.
- **The harness** sets `CLAUDE_CODE_SESSION_ID` in every session's
  environment; it is the id of that session's transcript. The declared
  session NAME (prod-18) appears in claims, commits and the ledger and is
  self-declared everywhere.

So candidate (1)'s "the door stamps it" is not true today. The stamp is part
of this build.

## The design: an excuse is ACCEPTED only when every rule holds

| Rule | Reads | Refuses, by name |
|---|---|---|
| E0 EXACT | the node id appears in the row as a whole token: no id character before it or after it | `NOT_EXACT`: a prefix, a wildcard, a superstring, or a parametrised sibling |
| E1 OWN | the row is not one of the closing cluster's rows (the board's, or added on its assignment) | `OWN_ROW` |
| E2 HOLDER | the row's cluster has an OPEN assignment, held by a session other than the closer | `NO_HOLDER`, `HOLDER_IS_CLOSER` |
| E3 LOGGER | the door's new stamp `logged_by` (the declared session, which the door requires) is not the closer. A row with no stamp is accepted only if its logging event predates the stamp's go-live date, and is named LEGACY | `LOGGER_IS_CLOSER`, `UNSTAMPED` |
| E4 ANCHOR | a node id's FIRST excuse, read from the `excused` map now kept on `closed` verdicts, fixes its DEBT HOLDER (the excusing row's cluster). A later excuse of the same id must come from that same cluster | `RE_ROUTED` (this kills A↔B chains) |
| E5 DEBT | every node id excused onto a cluster joins that cluster's T selection, so it cannot close while the id is red, and its own rows never excuse it (E1) | the holder's close fails T, naming the debt |
| E6 NIGHTLY | an excused node id still red at least 3 run days (R-F91-1) after its FIRST excuse reads `EXCUSE_STALE`. A re-logged row does not restart the count. The nightly's existing re-verify of every CLOSED assignment re-reads E0 to E4: an excusing row since withdrawn or disposed, or a holder no longer OPEN, REOPENS the excused cluster | `EXCUSE_STALE`, `REOPENED` |

The door also records `logger_session_id` = `CLAUDE_CODE_SESSION_ID`, for
audit. No rule reads it.

**Candidate (4) is NOT built**, for this reason: the door refusing a row
that names a node id red in the logger's own held cluster. E3 refuses that
same row at excuse time, and (4) would need a new ledger of every refused
close. It is offered as an option and not recommended.

**Timing alone cannot be a rule.** The real twin, prod-f7's CL-316 to 322,
was logged AFTER F21's and F10's closes saw those reds, by a session that
holds the rows. A row logged after a refusal is refused only when E3 or E2
reads the closer.

## Adversarial plants: each must be REFUSED, by the name in brackets

| Plant | Must read |
|---|---|
| A1 self-row: the closer logs a row in its OWN cluster naming its red | `OWN_ROW` |
| A2 the closer logs under ANOTHER cluster that the closer itself holds | `HOLDER_IS_CLOSER` |
| A3 the closer logs under another session's cluster (`logged_by` = closer) after its close was refused | `LOGGER_IS_CLOSER` |
| A4 a row naming a prefix of the node id (`...::test_a`, red `...::test_ab`), a wildcard (`...::*`), or a superstring | `NOT_EXACT` |
| A5 chain: A's red t is excused by B's row (accepted, anchored on B); then B's close excuses t by a row in A | B's T fails on t (debt, E5); the row in A reads `RE_ROUTED` |
| A6 B released unverified after excusing A's red | A's nightly re-verify fails T with `NO_HOLDER`; A is REOPENED |
| A7 the excusing row WITHDRAWN (or disposed with t still red) after A closed | A's nightly re-verify: the red is unexcused; A REOPENED |
| A8 a row logged after the stamp's go-live with no `logged_by` | `UNSTAMPED` |
| A9 t still red 3 run days after the first excuse, with the row re-logged on day 2 | `EXCUSE_STALE`, counted from day 0 |

**Twins: each must be ACCEPTED.**
- T1: a planted row by another session, in that session's OPEN cluster,
  naming the exact id, is accepted, and the excuse is named in the verdict.
- T2: one day after the first excuse, A9's case is silent.
- T3, live: prod-f7's real rows CL-316 to 322 are LEGACY, unstamped and
  logged before go-live. They sit in F74, OPEN to prod-f7. The closers are F21
  (prod-49) and F10 (prod-07). Every red of F21's and F10's selection that one
  of those rows names exactly is ACCEPTED.

MUTANTS: one per rule E0 to E4, each forcing that rule to accept. Some plant
must catch every one.

## Refutation

The design is refuted by any of these:
- a plant or twin misreads;
- a mutant goes uncaught;
- the live twin refuses a real excuse;
- any existing F91 test or plant changes its reading.

## Residual, stated before the run

`logged_by` is a declared name. A session that deliberately types another
session's name into the door is not refused, which is true of every identity
in the estate (claims, commits, the ledger). What it buys is bounded:
- the debt lands on the named session's cluster (E5), which then cannot
  close;
- E6 names the excuse in the digest after 3 run days;
- the harness id recorded beside it locates the transcript that ran the door.

So the forgery is DETECTED after the fact, and not REFUSED. Refusing it
needs an identity the session cannot type, and the estate has none.
