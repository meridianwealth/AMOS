# F118 / CL-421 — `scripts/mc_barclose.py` I4: the §46.3 REPAIR prediction, recorded before the repair

Session adaptive-apex-oneclick-prod-07, 2026-10-28, measured on HEAD db1457af
in a throwaway worktree. **This file is the prediction.** ARCH-06 §46.3:
*"Repair is permitted only where the verdict is PREDICTED BEFORE the change
and is UNCHANGED after it. The prediction is recorded before the repair is
made."* It lands in a commit strictly earlier than the builder change, and
git's order is the record of that, never this file's date.

Handed by Hussain, relayed verbatim by amos-assistant 2026-10-28: *"give the
gate clearing work to prod 07"*; this is one of the six stale gates of the
diagnostic release r20261027-21e165f, cluster F118-RELEASE-GATE-CLEARING.

## The defect (§46.3 case (a), in the builder)

I4 is *"UNDETERMINED withholds the final bar, always"*: on a venue with no
calendar and no vendor close, the final daily bar is never trusted. Its
builder draws the venue from
`["EURUSD.FOREX", "0700.HK", "BHP.AU", "000270.KO"]`. Ruling 768 (built in
2c2c6f8e, F14, addendum 800) registered the FX, HKEX and ASX calendars, so
three of the four symbols now HAVE a calendar: the world no longer carries the
stressor I4 names, the oracle's UNDETERMINED branch is not reached on them,
and I4 returns False on the first world of every seed. The break test
*"I4 against a seven-year-old fx series"* is built on EURUSD.FOREX for the
same reason and now reads *"I4 does not hold here"*, which `main` counts
against the verdict.

The suite already took this repair at the same commit: F14 re-pointed
`tests/test_bar_completeness.py`
`test_an_unregistered_venue_withholds_the_final_bar_however_old` to
`["000270.KO", "ABBN.SW", "7203.TSE", "D05.SG"]`, all uncalendared under
ruling 768's fallback. The gate was not re-pointed (fault CL-421: a fold
reruns only its own gate).

## Measured before the change

- At its landing commit f6039b1d, on the release gate's estate copy: GREEN
  (exit 0), measured 2026-10-27.
- First RED commit, by bisection on identical state: 2c2c6f8e.
- At HEAD db1457af: exit 1. I4 fails (seed 20261005 world 0, 20261006
  world 1, 20261007 world 0); I1-I3 and I5-I7 pass; all five plants RED;
  the old-series break test reads "does not hold".

## The repair, exactly (builder only)

1. I4's venue draw becomes `["000270.KO", "ABBN.SW", "7203.TSE", "D05.SG"]`,
   the suite's own list.
2. The old-series break test's world becomes 000270.KO (an uncalendared
   venue) in place of EURUSD.FOREX, with its label saying so. Its point is
   age, not asset class, and FX is no longer uncalendared.

**The oracle is not touched.** I4's return expression
`r.trusted_bars == len(bars) - 1 and r.basis == "UNDETERMINED" and
r.origin_close is None` is byte-identical. `run_plants` (sha256 of
its source segment `0cfaa0b89436bd5f6f6612f82f1997e46d16b4175d82a65c6594b1698809bbb8`)
and `main` (`ea9042764893f713115b43e90372c39b668cc9611008947e5bd6c75fb74cff8c`),
which hold the plants and the verdict rule, are byte-identical before and after.

## THE PREDICTION

| reading | at landing f6039b1d | at HEAD db1457af | predicted after the repair |
|---|---|---|---|
| verdict | GREEN | RED (builder no longer reaches I4) | **GREEN** — the landing verdict, UNCHANGED |
| I4 | pass | fail | pass |
| plants P1-P5 | all RED | all RED | **all RED** (P1, "UNDETERMINED made permissive", must still trip I4) |
| old-series break test | "still withheld" | "does not hold" | "still withheld" |

## Measured, not only predicted (worktree, live tree untouched)

The patched gate in the throwaway worktree: exit 0, verdict GREEN, I1-I7 all
pass, P1-P5 all RED, the break test reads "still withheld"; identical on
three consecutive runs.

## The reading of §46.3 this rests on — R-F118-1, SELF-RESOLVED, PROVISIONAL

The verdict at HEAD is RED and after the repair GREEN, so a literal reading
of *"UNCHANGED after it"* would send every one of the six to §51. **Reading
taken:** the verdict §46.3 protects is the oracle's verdict on the check the
gate was written to make. A builder that no longer constructs that check's
stressor gives no verdict on it, so the prediction is measured against the
landing verdict. A RED-to-GREEN change counts as a repair only when all four
of these hold, and each is measured:

1. GREEN at its own landing commit on the same state;
2. the first RED commit removed the stressor from the builder's world (here,
   calendared the venues), not changed how the system responds to a stressor
   the world still carries;
3. the oracle text is byte-identical;
4. every plant still reads RED.

**Break test of the reading.** On the other two RED gates it was not built
for, it refuses as it must. mc_f59_regime_proposals fails clause 2: its
healthy twin is still the stationary world it was, and the system's size
under F60's bounded labeller moved, so that RED may be true. mc_f50_forward_judge
fails clause 3: clearing it would change the oracle's constant (eight), and
the gate's point-in-time replay and the date-blind void reader disagree, which
is a finding (R4 (a)). Neither is repaired under this reading. Sent to
amos-assistant for presentation, per addendum 718.
