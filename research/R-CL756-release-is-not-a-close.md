# R-CL756: a release is not a close (F140-CLOSE-COST, session A9, 2026-11-17; URGENT, Hussain via amos-assistant)

## Route (R4)

**Step 2, two owners' own words** (clause (a): the contradiction IS the finding):
- `tools/assignments.py` `release` wrote `AS.close(... verdict={"passed": False, "missing": ["released unverified, deliberately"]})` and printed *"it may now be handed again"*.
- `adaptive_apex/health/assignment_health.py`'s REOPENED rule: *"a CLOSED assignment the verifier no longer passes. The nightly writes `reopened`"*.

A release IS a closed assignment that does not verify, so every release was reopened onto its releaser as soon as the nightly ran.

**Step 5, the store** (`data/governance/assignments/assignments.jsonl`, live, read 2026-11-17):
- 199 releases have been written in the `closed` + marker shape.
- 20 reopens landed on a release: 15 on 2026-11-17 and 5 earlier (2026-10-20, 11-05, three on 11-13).
- 35 reopens landed on real closes. Those are the ruled act, and they stay.

## Differential

- **G1: the reopen rule is too broad.** Rejected as the whole answer: narrowing REOPENED alone leaves a release indistinguishable from a failed close everywhere else (the scoreboard's "finished", the reopen act).
- **G2: release has no act of its own.** It borrowed `close` with a failing verdict. *Evidence:* `close`'s own docstring calls this *"the deliberate act of re-handing"*, and the ledger carries no field that says "release".

G2 is the gap; G1 is its symptom.

## Gap (R3)

**What is missing:** a release as its own act.
- The cluster goes back to the pool, held by nobody.
- The dispatcher can offer it.
- The nightly names it ORPHAN while rows are open.
- It is never reopened.

**What happens today without it:** every release is reopened onto its releaser. No hand returns to the pool, sessions collect hands they are not working, and the door's owner check refuses new rows (OWNER_BUSY).

## Classification

Engineering. It is coordination state, with no money, venue, universe or compliance path. The REOPENED act is ruled (addendum 665, ruling 2), and it is KEPT for real closes; the twin pins that.

## Pre-mortem

**Code that predates the fix reads the new row wrong.** The nightly and the loops run the ADOPTED release, not the working line. A new event name would be ignored by that code, and the hand would read OPEN.

*Answer:* a release is still written as a `closed` row, now with `"release": true` beside the old marker.
- Old code reads it as ended and pooled.
- New code reads it as a release (`is_release`).
- Legacy rows (the marker alone) read as releases too, so nothing is rewritten.

**Limit, stated:** until a release carrying this build is adopted, the adopted nightly will reopen a release again. The repair below holds only from adoption on.

## Build

`adaptive_apex/governance/assignments.py`:
- `RELEASE_MARK`, `is_release`, and `Assignment.released`, set by `fold`; the state still reads CLOSED, so every "not OPEN" reader is unchanged.
- `release()` is the release act.
- `reopen()` refuses a released assignment.
- `scoreboard` stops counting a release as finished.

`adaptive_apex/health/assignment_health.assess`: a released assignment is named ORPHAN when rows are open and is never verified or reopened.

`tools/assignments.py release` calls `AS.release`.

**What it does that the check does not require:** the scoreboard's "finished" stops crediting a release, and the reopen act itself refuses a release, so no other caller can repeat the fault.

**Plants** (`tests/test_cl756_release_is_not_a_close.py`, 8 tests): 8 RED on 37a66f85, 8 GREEN after. The twin, a real close that stops verifying, is still reopened.

## Repair

The released hands the nightly reopened, and that are still OPEN on that reopen, are released again through the tool, `tools/assignments.py release`, after this lands. No ledger row is edited.

## Tests

**Focused** (the verb, with the loop census added because `assignments.py` is in a standing loop's reach): 740 collected, 733 passed, 7 failed. All 7 are environmental:
- 6 in `test_f91_session_accountability.py`: my `PYTEST_ADDOPTS` basetemp leaked into child pytest runs (*"basetemp must not be empty"*).
- 1 in `test_session_start_hook.py`: a long basetemp path pushed a line past `UNREAD_ROOM` under xdist.

Re-run without the env var: 144 collected, 143 passed. The one left passes when run alone.

**Agreement:** both owners' texts and the store agree on the mechanism. **Disagreement:** none left, because `close`'s docstring already named a release as a different act.
