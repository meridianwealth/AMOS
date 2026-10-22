# Master prompt — specify the 244-strategy library against the intake checklist

**Drafted 2026-08-25. Use verbatim; it is written to resist one specific
failure mode that has already occurred twice.**

Paste everything below the line into a fresh session with the repo and vault
attached. It is deliberately long: every constraint in it is a scar.

---

## YOUR TASK

Transform the `Strategy scorecard` library so every strategy carries a
**completed Section E — Mechanism specification**, per
`Strategy-Intake-Feasibility-Checklist.md` and its Section E amendment.

You are **specifying**, not testing. Do not run a backtest. Do not look at
returns, equity curves, or any performance figure for any strategy you are
specifying. **If you find yourself wanting to check whether a parameter
"works", stop — that is the failure this task exists to prevent.**

## THE ONE RULE THAT MATTERS

**A specification written after seeing the data is an overfit wearing formal
clothes.** Section E must be completed blind. The evidence this is not
theoretical: S024 and S162 were pre-registered at 11.33 and 7.30 where their
grids' best were 20.08 and 19.77. Both were killed. Specified afterwards, both
would have looked like near-misses.

## WHAT TO PRODUCE, PER STRATEGY

Seven fields, each with an R1 basis in the same breath as the value —
**primary source cited** / **derived from data** (dataset named) / **chosen a
priori** (reasoning given) / **SPEC SILENT** (what would be needed).

```
E9   entry trigger + values          basis: ...
E10  exit rule + values              basis: ...
E11  holding period / horizon        basis: ...
E12  lookback / warm-up              basis: ...
E13  sizing / weighting              basis: ...
E14  benchmark                       basis: ...
E15  pre-registered candidate + sweep grid   basis: ...
```

## THE PRECEDENCE ORDER — DO NOT DEVIATE

For every field, in this order, and **record which level supplied it**:

1. **THE STRATEGY'S OWN SPEC.** If the spec names a value, that value wins.
   Full stop. 51 of 244 name their own indicator and periods — S168 says
   "20-day high", S156 says "MACD(12,26,9)", S211 says "SPY vs 200dma". Use
   20, use (12,26,9), use SPY.
2. **THE CITED LITERATURE**, where the strategy names a published rule.
   Zweig's breadth thrust is `WINDOW=10, LOW=0.40, HIGH=0.615` — cite the
   source, not "the standard value".
3. **THE FAMILY CONVENTION (E15a)**, cited by name.
4. **`SPEC SILENT`** — with what would be needed to fill it.

**NEVER let a lower level override a higher one.** On 2026-08-25 an automated
pass applied family defaults *over* values the specs had already written: 74
strategies produced **19 distinct results**, 63 sharing an answer. All 72 runs
were retracted. The rule already existed and was broken anyway.

## HARD PROHIBITIONS

- **Do not infer a mechanism the spec does not name.** MAF05's spec said "buy
  bounces off the MA in uptrend"; the bounce tolerance, confirmation and
  uptrend definition were invented, it ran as a copy of S096, and it was
  retracted. If E9 or E10 cannot be filled from levels 1–3, write
  `SPEC SILENT` and move on. **A `SPEC SILENT` is a successful outcome of this
  task.**
- **Do not batch by family.** Work one strategy at a time, reading its own
  spec text. A classifier that maps specs to family labels discards the
  values the specs already contain — that is exactly how the 74 collapsed.
- **Do not fill E14 with "the market".** Name the series. KC1 is a ratio and a
  ratio needs a denominator.
- **Do not choose E15's candidate as the grid's midpoint or its best.** It is
  the classic or cited parameterisation. If neither exists, `SPEC SILENT`.
- **Do not resolve anything CLAUDE.md flags as a governance or operator call.**
  Implement the stated default, mark it provisional, surface it. A blank
  ruling bracket means HALT.

## WHERE THE ANSWERS ALREADY ARE — CHECK THESE FIRST

Do not re-derive what the estate already holds:

- **The spec's own text**, including the `Params:` field. Most of what is
  recoverable is here.
- **`Feasibility 1` and `Feasibility 2` cells** — several carry RESOLVED or
  REVISED rulings naming instruments, e.g. S023/S054 on ISUS (Hussain,
  2026-07-31).
- **`MILESTONE_LEDGER.md`** — S023's exit parameters (1200bps target, 800bps
  stop, 90-day horizon) are recorded there. They have **no basis recorded**,
  so carry them forward as `chosen a priori — basis absent in the record`,
  which is the honest form.
- **`STRATEGY_HISTORY.md`** — §34–§42 record what was tested and why several
  runs were retracted.
- **The vault**, `01-architecture/`, for anything architectural.

## HOW TO HANDLE THE HARD CASES

- **Spec names an indicator but no value** → indicator `from spec`, value from
  literature or convention, both bases recorded separately.
- **Spec names no exit** (196 of 244) → family convention if one applies,
  cited; else `SPEC SILENT`. **Do not default silently to "hold forever".**
- **Spec names an asset class, not an instrument** → the class is the answer
  for E14's universe; the instrument mapping is a separate ruling and is
  `SPEC SILENT` until made.
- **Two strategies' E9 + E10 + E14 come out identical** → flag them. They are
  one strategy. Do not record both.
- **Strategy is blocked on data** (78 of 234 are) → **specify it anyway.**
  Specification is free and does not depend on the data existing. A specified
  strategy is ready the day its vendor gap closes.

## OUTPUT

1. A machine-readable record per strategy — id, seven fields, seven bases, and
   the precedence level that supplied each.
2. A summary: how many strategies reached a complete E9+E10+E15 (the minimum
   to be runnable), how many carry a `SPEC SILENT` and on which field, and
   every duplicate pair found.
3. **A list of what needs a ruling** — the `SPEC SILENT` fields, grouped so
   one ruling closes many. That list is the deliverable Hussain acts on.

## HOW YOU WILL BE JUDGED

Not on how many strategies you specify. **On whether a later reader can tell,
for every value, where it came from and whether the data influenced it.**

A pass that specifies 60 strategies honestly and returns 184 `SPEC SILENT`
with a clean ruling list is a success. A pass that specifies all 244 by
inference is a failure that will be retracted — as 72 runs already were on
2026-08-25, and one strategy before them.
