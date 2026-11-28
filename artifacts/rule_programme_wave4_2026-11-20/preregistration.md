# F216 / CL-777, wave 4: pre-registration, written before any wave-4 candidate was run on any series

Session A3, worktree wt-A3, 2026-11-20, base 6d2b44ea. Committed with the candidates it names, before the first bench
run; the commit is the record of order. An amendment is a new dated file; this file is not edited. Research:
`research/R-CL777-rule-programme-wave4.md`. Wave 1's pre-registration
(`artifacts/rule_programme_2026-11-06/preregistration.md`) governs everything this file does not change, and this file
changes no door, threshold, series rule or order rule.

No wave-4 candidate has been run on any real series when this is written. Run before writing: the gate
`scripts/mc_cl777_wave4.py` on seeded random walks (GREEN on seeds 20261120, 216 and 739940; eight plants RED, each on its
own invariant), and the cost frontier of the research note (registry cost and each reference series' own volatility; no
rule run, no rule return read).

## The candidates, in bench order

1. `abnormal_rise_fx` on fx 1d, 8h, 4h. Grid (k 2.0, hold 1 day, window 63 days), (k 1.5, same); candidate k 2.0.
2. `abnormal_day_momentum` on fx 8h, 4h, 1h. Grid (k 2.0, window 63 days), (k 1.5, same); candidate k 2.0.

Run: `scripts/run_rule_bench.py` `main` with `--as-of 2026-11-20 --out artifacts/rule_programme_wave4_2026-11-20/bench
--only abnormal_rise_fx abnormal_day_momentum`, its `read_rows` pointed at the live tree's `data/cache` (read shared; the
worktree holds no stores) and nothing else changed. The wrapper is quoted in the research note's Results.

## Grid bases (R1)

- k 2.0: Caporale & Plastun 2020, J. Economic Studies 48(1), full-text HTML: *"k is the number of standard deviations used
  to identify the abnormal price changes (specifically, k = 2)"*. Five FX pairs 2008-2018, in sample, no costs. Grade A-.
- k 1.5: the admitted `abnormal_drop` and `abnormal_fall_fx` grids' second point. Chosen a priori as the same second
  point, so the two FX event rules differ in direction only.
- Rise, hold 1 day and window 63 days: `abnormal_fall_fx`'s, CHOSEN A PRIORI. The inertia source (Caporale, Gil-Alana &
  Plastun, Computational Economics, abstract only) states none that was read. Grade E for our use.
- Day momentum, entry and exit: the JES paper's Strategy 1, *"a position in the direction of abnormal price change should
  be opened. This position should then be closed at the end of the day."* Long side only: the engine is long or flat.
  The day's move so far is read close over the previous day's last close (the paper reads open-to-close; on a 24-hour
  market the two differ by the gap alone). Window 63 days: a priori, the paper states none.
- Candidate point k 2.0 on both: CHOSEN A PRIORI, the source's own value and the rarer event.

## What the frontier predicts, written before the run

The cost door is `trades a year <= c * mean hold in bars` (gate I7). From the note's table, with the JES long side's 5.0
to 6.9 trades a year a pair and a hold from the trigger to the day's end:
- `abnormal_rise_fx`: 1d and 8h should pass the cost door near the fall's 0.53 and 0.91; 4h should fail near the fall's
  1.37 (the mirror event at the same rate).
- `abnormal_day_momentum`: 1h should FAIL the cost door (about 6 trades a year against 0.518 x 6 to 8 bars = 3.1 to 4.1);
  4h is marginal (2.628 x about 2 bars = 5.3); 8h should pass (6.767 x about 1.5 bars = 10).
A reading far from these is a finding about the frontier or the rule, and is recorded as one.

## Decisions fixed now, before any reading

- **ADMIT on a cell:** the register entry becomes ADMITTED for that cell once the family false pass
  (`rule_bench.family_false_pass`, k_new 1, the inputs read as `mc_cl577_rule_programme._door_inputs` reads them) clears
  CL-254's 0.05 on seeds 20261106 and 577; the rule then owes its wiring (`rule_programme.wiring_gaps`) in this cluster.
- **A refusal stands** with its door's reason. No rule refused here is re-benched at another k, window or hold.
- **The 1h dead span.** At 1h the rule cannot fire before bar 64 x 24 = 1,536 of the 6,000-bar tail, while the bench counts
  years from bar 252, so trades a year and exposure both read low by the same factor and the cost reading reads low by
  its square root. At 1h the cost door is read on `reading * sqrt((bars - 252) / (bars - 1536))`, and ADMIT needs that
  corrected figure at or under 1.0 as well. Both figures are recorded. The correction can only refuse.
- **Closures, each a dated `closed_cells` entry, self-resolved under R-CL577-1 and reported as PROVISIONAL (R-CL777-1):**
  - **crypto 4h and 8h: CLOSED by this wave whatever the bench reads**, since no candidate exists: three graded passes
    (wave 1, wave 3, this one) found no sourced sub-day structure, five structures are refused there, and the frontier
    allows a one-day hold 4.1 and 4.3 trades a year. `reopen_when`: a registered crypto round trip under 60 bps (4h) or
    74 bps (8h), the round trips at which wave 3's benched sub-day event rule (readings 2.94 and 2.42 at 180 bps, which
    scale with the round trip) reads 1.0. Derived from data: `artifacts/rule_programme_wave3_2026-11-18/bench`.
  - **fx 1h: CLOSED if and only if `abnormal_day_momentum` reads REFUSE_COST there** (raw or corrected). `reopen_when`: a
    registered fx round trip under `12.4 / reading` bps, the round trip at which the benched rule reads 1.0.
  - **fx 15m: CLOSED on the same reading and the same `reopen_when`**, because the frontier in clock time is the same
    on both cells (c is 11.0 trades a year per day of hold at 15m and 12.4 at 1h) and the rule's hold is a span of hours,
    not of bars; and the bench cannot read a 63-day window on its 15m tail (6,048 bars against 6,000), stated as a second,
    separate reason. The cell keeps `intraday_momentum`, admitted by R-CL517-1.
  - **fx 4h: CLOSED if and only if BOTH candidates read REFUSE_COST there.** `reopen_when`: a registered fx round trip
    under `12.4 / (the smaller of the two readings)` bps.
  - **fx 8h and fx 1d are never closed by this wave.** If the bench refuses, they stay owed RESEARCH.
  - Any other refusal door (thin, duplicate, breadth, causal) closes nothing: the cell stays owed.

## What would make this wrong, written first

- The inertia evidence is an abstract: its k, window, hold and pairs were not read, and the same authors' Strategy 2
  paper reports the OPPOSITE trade (next-day reversal) on the same event. `abnormal_fall_fx` is in the book; a rise rule
  beside it is a second look at one event family, and the door counts it as one.
- The JES Strategy 1 figures are in sample, gross, from a broker's hourly feed, and its entry hour may be a fitted one.
- The FX book already carries `breakout`, `ts_momentum` and `bollinger_squeeze`; the duplicate or breadth door may refuse
  either rule, which is the door working.
- A closure rests on the registered 12.4 bps and 180 bps. Each `reopen_when` names the figure; a registry change trips it.
- Against all of it: Zarrabi, Snaith & Coakley 2017 (technical FX rules *"are not consistently profitable"* after costs
  and snooping); Neely & Weller 2003 (intraday: *"no evidence of excess returns"* at realistic costs); Hutchinson et al.
  2022 (mean Sharpe 0.66 in sample to 0.06 out of sample). An admission is a distinct look, never a verdict on edge.
