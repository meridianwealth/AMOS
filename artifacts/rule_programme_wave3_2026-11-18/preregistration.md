# F142 / CL-777, wave 3: pre-registration, written before any wave-3 candidate was run

Session A3, worktree wt-A3, 2026-11-18. Committed with the candidates it names, before the first bench run; the commit is
the record of order. An amendment is a new dated file; this file is not edited. Research:
`research/R-CL777-rule-programme-wave3.md`. Wave 1's pre-registration (`artifacts/rule_programme_2026-11-06/preregistration.md`)
governs everything this file does not change, and this file changes no door, threshold, series rule or order rule.

No wave-3 candidate has been run on any series when this is written. Read before writing: each short cell's cost ceiling
(derived from the registry and each reference series' own volatility, no rule return read) and the 2026-11-06 record
`seasonality__crypto__1d.json` (ADMIT), which is why RP-turn-of-month is here.

## The candidates, in bench order

1. `abnormal_fall_fx` on fx 1d, 8h, 4h. Grid (k 2.0, hold 1 day, window 63 days), (k 1.5, same); candidate k 2.0.
2. `abnormal_fall_subday` on crypto 1d, 8h, 4h. Same grid and candidate. Its 1d reading exists only to give the sub-day
   phi door its daily form; whatever it reads at 1d, it is NOT a candidate for crypto 1d, which holds `abnormal_drop`.
3. `seasonality` (the existing F89 turn-of-month family, d in 1, 3, 5, candidate 3) on crypto 1d, through the runner's
   existing CL-576 path. Its fx 1d record is written by that path too and is NOT a candidate: seasonality is off FX
   (R-CL576-1, `family_scope.OUT_OF_CLASS`).

Run: `py -3.14 scripts/run_rule_bench.py --as-of 2026-11-18 --out artifacts/rule_programme_wave3_2026-11-18/bench --only
abnormal_fall_fx abnormal_fall_subday seasonality`, reading the live cache shared (the worktree holds no stores).

## Grid bases (R1)

- k 2.0: Caporale & Plastun 2020, J. Economic Studies 48(1), section 3, read in full text: *"specifically, k = 2"*; five
  FX pairs 2008-2018, no costs charged. Grade A-.
- k 1.5: the admitted `abnormal_drop` form (Caporale & Plastun 2020, FMPM), crypto. Grade A-.
- Hold 1 day: the same JES paper's next-day reversal (Strategy 2), and Miralles-Quiros & Miralles-Quiros 2022 (J. Applied
  Economics, abstract), *"between 6 and 24 hours after the event"*. Grade A- for FX daily; grade E for the sub-day crypto
  event, which no source tests at our cost.
- Window 63 days: `abnormal_drop`'s a priori window; neither source states one.
- Candidate point k 2.0 on both: CHOSEN A PRIORI, the FX source's own value, and the rarer event of the two where every
  short cell's cost ceiling (12 to 46 trades a year) binds.

## Decisions fixed now, before any reading

- ADMIT on a cell: the register entry becomes ADMITTED for that cell, and the rule then owes its wiring under addendum
  1100's route (`rule_programme.wiring_gaps`) in a later act; nothing is wired by this run.
- RP-turn-of-month ADMIT on crypto 1d: the entry becomes ADMITTED with family `seasonality`, which is already hunted there.
- Any refusal stands, with its door's reason. **No wave-2-style move is pre-registered**: a rule refused here is not
  re-benched at another k in this cluster.
- **No cell is closed by this run.** A closure is a separate act carrying its own measurement and reopen condition.
- FX 1h and 15m: no candidate. No graded pass found a source at those speeds for any permitted structure, and a 63-day
  window is 6,048 15m bars, over the 6,000-bar tail. They stay owed as RESEARCH.

## What would make this wrong, written first

- The FX evidence is thin and split: 2 of 5 pairs pass for long-after-fall before costs in the JES paper, and the same
  authors' 2018 abstract says reversal does not profit in FX. An admission is a distinct look, never a verdict on edge.
- FX's book already carries reversal families (`rsi_reversion`, `dead_cat`, `stoch_rsi`); the breadth door may refuse on
  distinctness, which is the door working.
- The sub-day crypto event is grade E: no source tested it near 180 bps.
- The 2026-11-06 seasonality ADMIT was read without `abnormal_drop` in its book; this run reads it with it.
