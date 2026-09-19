# R-A3b — the per-strategy stop-out distance (R-CL-16) on the kill board

Filed 2026-09-19, charter UI track, fourth session (after B-036). Grades:
**[A]** ruled record · **[S1]** read/run in-repo · **[D]** derived from data.

## The gap, named (R3)

**Missing.** The kill board (A3 bind, 2026-09-18) reads `L.envelopes` and
states in words that the one distance not emitted is the per-strategy
stop-out. Inventory `--check stop-out`: `research/drawdown_limit.py` (the
ruled calculator), `testing/dynamic_envelope.py` (computes the limit for
the BOOK at the T2 gate and discards the object — [S1: lines 160-170]),
`testing/risk_switches.py` (takes a ruled limit as an argument). The T2
status object carries sizing evidence, no limit [S1]. `t1_state.jsonl`
carries equities only [S1].

**What the system does in its absence.** The board shows per-class money
bounds and a sentence; a reader cannot see how far any leg is from the
drawdown that would retire it.

**What the mechanism does that no check requires.** The limit is R-CL-16's
own calculator with R-CL-19's worse-of (bootstrap p95 vs closed-form MaxQL)
— one owner, no re-derivation; TWO floors are stated up front as
UNMEASURED with counts (the ruled 30-informative floor, reused from the
envelope engine; the resampler's 100-period floor, reused from
`path_risk`'s own check), so a flat paper path never gets a limit it did
not earn; the drawdown now is reported regardless; the seed is fixed so
the projection is a function of the store (the metamorphic pin); the
calculator's refusal is a status, never a throw; the resampler's ~0.7 s per
measured leg is memoised on the history itself.

## What governs [A]

R-CL-16 (limit from the strategy's own moments, recomputed with every
running-score update), R-CL-19 (worse-of), R-CL-15 (the door); charter law
1 (facts through L; the page renders); law 11 (paper is labelled);
CR-019's rule that the server owns arithmetic it enforces. `perf` and
`strategies[]` items are closed by the schema [S1] — a new key, CR-034.

## Alternatives

| | For | Against | Verdict |
|---|---|---|---|
| A. project in the emitter through the ruled calculator, memoised | no daemon edit, no ownership collision, deterministic (seed), one owner of the arithmetic | ~0.7 s per MEASURED leg on first sight (today: zero measured legs) | **chosen** |
| B. the T2 station persists a per-leg limit into t2_status.json | a store, hourly | edits the tester runner; the figure is recomputable from the store anyway (no second truth to persist); the station's own budget block was rewritten by the concurrent session today | surfaced in CR-034, default A |
| C. the page computes from `L.strategies[].series` | zero backend work | the page computing R-CL-16 — law 1, and a second implementation | refused |

## Measured [D]

Twelve paper legs; informative steps 0–8 of 14–429; every leg below the
ruled floor; current drawdowns 0.00–0.58 %. First measured leg on the
live book requires 30 informative AND 100 total steps.

## Break-test

- Lie: a limit on a flat path — refused by the floors (pinned).
- Lie: a "measured" figure that is not the calculator's — pinned against a
  direct call of `calculate(path_risk(...).maxdd_p95)`.
- Die: the calculator refuses — status `refused` with the message (pinned by
  a planted refusal).
- Drift: a leg's history grows past the floor — the memo key is the history
  itself, so the figure moves with the store.

## MC

The calculator and the resampler carry their own gates in the estate. The
projection is arithmetic over them; a seeded property loop (40 legs of
5–300 steps) pins room = limit − drawdown and the status/floor
consistency. **Prediction:** GREEN.

## Rulings

Self-resolved: A over B; the two floors stated as unmeasured; paper label.
Surfaced with CR-034: the seed; whether the station should persist per leg.
