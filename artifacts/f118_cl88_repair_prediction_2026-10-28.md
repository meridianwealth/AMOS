# F118 / CL-421 — `scripts/mc_cl88_pool_witness.py`: the §46.3 REPAIR prediction, recorded before the repair

Session adaptive-apex-oneclick-prod-07, 2026-10-28, measured on HEAD 266c23a9
in a throwaway worktree on a PRIVATE copy of `data/trials/kc4_pool.jsonl`.
The gate reads the live pool and its guard plants attempt write routes into
it, so it is never run against live data. **This file is the prediction.**
ARCH-06 §46.3: *"Repair is permitted only where the verdict is PREDICTED
BEFORE the change and is UNCHANGED after it. The prediction is recorded before
the repair is made."* It lands in a commit strictly earlier than the builder
change. It is the third of the six stale gates of the diagnostic release
r20261027-21e165f (cluster F118-RELEASE-GATE-CLEARING), handed by Hussain,
relayed verbatim by amos-assistant 2026-10-28: *"give the gate clearing work
to prod 07"*.

## The defect (§46.3 case (a), in the builder)

The guard's healthy twin (`guard_twin`) sends the same seven write routes into
a SCRATCH file and requires each to land. Its registry route builds the row as
`{k: None for k in tr.RECORD_FIELDS}`. F05 (e23404c2, addendum 781) made the
registry write `RECORD_FIELDS_V2`, which adds the required `route` field, so
`trial_registry._append` raises `KeyError: 'route'` on the twin's row. The
twin reads MISSING, the gate RED. The PLANT, the same routes into the live
pool copy, is unaffected: all five mediated routes are still refused, and the
subprocess is counted.

## Measured before the change

- First RED commit, by bisection on identical state: e23404c2. GREEN on the
  same state at the commit immediately before it (6fd71544), measured
  2026-10-27.
- At HEAD 266c23a9: exit 1. 501 of 501 plants RED as owed, 200 of 201 twins
  GREEN; the one non-GREEN twin is `guard_twin`, with
  `into_scratch.registry = "error KeyError: 'route'"`. Mutants all RED.
- At its own landing commit bdd881a2 on the same pool copy: RED with
  `UNMEASURED` (*"live rows 4913, marked 0, unmarked 0"*). That is a state
  reading of the landing code, not this defect. See the correction below.

## The repair, exactly (builder only)

One token: the twin's registry row is built from `tr.RECORD_FIELDS_V2`, every
field None, in place of `tr.RECORD_FIELDS`. That is the shape the registry now
writes.

**The oracle is not touched:** `guard_cases`, `run`'s verdict rule, the
plants, the mutants and the seven routes' expectations are byte-identical.

## THE PREDICTION

| reading | at 6fd71544 (before the first RED) | at HEAD 266c23a9 | predicted after the repair |
|---|---|---|---|
| verdict | GREEN | RED (twin row raises) | **GREEN** — UNCHANGED from the last GREEN |
| plants | 501 of 501 RED | 501 of 501 RED | **501 of 501 RED** |
| twins | 201 of 201 GREEN | 200 of 201 | 201 of 201 |
| guard plant into the live copy | 5 refused, subprocess counted | the same | **the same** |

## Measured, not only predicted

The patched gate on HEAD's code, on the pool copy: exit 0, GREEN, 501 of 501
plants RED, 201 of 201 twins GREEN, the three mutants RED; the guard into the
live copy still `refused` on every mediated route; two runs identical in
verdict and counts.

## R-F118-1, a dated correction to its clause 1 (2026-10-28, this session)

As written in f894a722, clause 1 reads *"GREEN at its own landing commit on
the same state"*. **That is not what was measured.** The bisection measured
GREEN on the same state at the commit immediately before the first RED
commit, and this gate shows the two differ: at its landing it reads
UNMEASURED on today's pool. The clause is corrected to **GREEN on the same
state at the commit immediately before the first RED commit**. The
f894a722 text is left as committed, and this correction is the record.
barclose (landing f6039b1d GREEN; dd743f33, immediately before 2c2c6f8e,
GREEN) and cl207 (landing e5250932 GREEN; 110bc400, immediately before
81d65f15, GREEN) meet both forms, each predecessor read from `git rev-list`
over the code paths and measured GREEN in the bisection, so neither
earlier repair changes. Clauses 2-4 hold here: the first RED commit changed
the registry's row shape that the twin builder supplies, the oracle is
byte-identical, and every plant stays RED.
