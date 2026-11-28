# R-CL905 — one stepped intraday decision (CL-905), and the mc_cl50 plant the view blinded (CL-906)

Session A1, worktree wt-A1, 2026-11-20. Cluster F199-PIT-REPLAY-PROOFS. Both faults were found
by A4 at the release gate of r20261119-784e31a and relayed on amos-assistant's word; both are
late siblings of CL-851 (the stepping view, 5842831b).

## Route (R4)

**Claim 1 (CL-905).** `adaptive_apex/research/intraday_session.py`, `roles_for`:
"key = (symbol, interval, int(open_min), int(hold_min), int(confirm_min), n, series[0][0] if n
else "", series[n // 2][0] if n else "", series[-1][0] if n else "")". `stepping_view.py`:
"`len(view)` is i+1". So under the view every bar is a new key and `decision_roles` runs over
the whole prefix at every bar.

**Claim 2 (CL-906).** `scripts/mc_cl50_convention_circuit.py`, `_edge_rule`: "if not
params.get("planted") or i + 1 >= len(series): return (i // 40) % 2". Under the view
`len(series)` is i+1, so the planted branch never runs.

| Step | What it returned |
|---|---|
| 1 our own cached data | not a data question: the cost depends on the bar count, the plant on the gate's own seeded series |
| 2 the failing thing's own docstring | **answers both.** `roles_for`'s comment says the memo is "Keyed on ... the length and three stamps, so a prefix of a series ... is a different key": the per-length key is deliberate (fault CL-297), and it was written when rules were handed whole series. `_edge_rule`'s docstring says "A rule that sees the next bar, which only a plant may": the plant is a look-ahead by its own statement |
| 3 the provenance and its scope | `stepping_view.py`: "cost at most 2.98x a whole-series loop, linear", from `scripts/mc_f199_cl851_stepview.py`, which names no intraday family. The scope of that figure never covered this family (R4 (c): a declared measurement that did not include it says nothing about its value) |
| 4 who consumes the value | every engine that steps `rs.SINGLE["intraday_momentum"]` through `_StepView`; the release gate `scripts/mc_cl517_intraday_family.py`; `family_convention.member_year_sharpes` for the plant |
| 5 the store of what happened | A4's release review: mc_cl517 GREEN in 48 s at r20261118-9af1181, TIMEOUT at 900 s in r20261119-784e31a; mc_cl50 GREEN at 9af1181, "RED I4,I8" in 784e31a |
| 6 the ledger | addendum 1321 carries the CL-851 ruling (option (a), the view). No disposition exists for either fault; CL-905 and CL-906 were logged today through the door |
| 7 external research | not needed to establish either defect |

Both claims SURVIVE the routing, and both reproduce on this tree at b42fee28 (Own measurement).

## Differential

CL-905, three candidate gaps:

1. **The memo's key cannot serve a stepping caller** (chosen). Evidence: `decision_roles` calls
   equal the bar count under the view and 1 on a whole series; positions are identical.
2. The view itself is slow (`__getitem__`, slices). Evidence against: on the fixed tree the
   same view walks 2,000 bars in 0.1 s; the view's own cost is the 2.98x the gate measured.
3. `close_instant` or the calendar is slow per stamp. Evidence against: one whole-series
   `decision_roles` over 2,000 stamps takes 0.018 s. The per-stamp cost is small; it was paid
   n(n+1)/2 times.

CL-906, two candidate gaps:

1. **The gate's plant is delivered by a future read, which the view refuses** (chosen).
   Evidence: with the planted answer delivered as data on the bar it is known at, the gate's
   planted family, twin and invariants equal its 2026-11-04 record field for field.
2. `family_convention` regressed under the view. Evidence against: the twin leg and legs I1 to
   I3, I6, I7 were GREEN in 784e31a; only the two invariants that need the plant read RED.

## Gap

CL-905. **Missing:** a way for a stepped rule to ask about ONE bar. `roles_for` answers a
whole series and memoises the answer by length. **Today, in its absence:** every engine that
steps `intraday_momentum` rebuilds the whole prefix's session structure at every bar, so a
cell costs time quadratic in bars and the release gate that walks the family times out.

CL-906. **Missing:** a causal channel for the gate's planted edge. **Today:** the planted
member silently trades the unplanted pattern, so the gate reads RED on a healthy tree and
cannot tell a healthy convention circuit from a broken one.

**What the mechanism does that no check requires (R3).** `role_at` is a general per-bar
reader, not a timing patch: it gives any stepped session-timed rule its decision from the
bar's own day; it reads no stamp after its bar on any container (a whole list as well as a
view); it shares `_day_entry` with `decision_roles`, so the day's rule has one statement; and
it hands a series it cannot walk back (descending close instants) to the prefix definition
instead of guessing. The release gate only needed to finish inside its budget.

## Classification

Neither touches money, a venue order, the universe, compliance, an amendment or an
append-only record. CL-905 adds ONE NEW NUMBER, `STAMP_ROWS_MAX` 4096, and it is not in a
decision path: it bounds a memo's memory, and a miss recomputes the same value (R1: chosen a
priori; one decision reads at most two trading days of bars, the finest hunted interval is
15m, 96 bars a continuous day, so 192 rows serve one series and 4096 about twenty side by
side). No position moves: measured 0 differences.

CL-906 changes a GATE'S PLANT. R3 says nothing about a check may change to accommodate a
build. What changed is the channel by which the plant's member learns the planted answer; the
scenario, the seeds, the closes, the thresholds and all eight invariants are untouched, and
the result equals the recorded run. It is carried as a self-resolved PROVISIONAL for Hussain
(R-CL906-1) with this break-test, because the line between "the plant" and "the check" is his.

## Pre-mortem

Assume the fix failed in a month. Why?

* **A series that is not ascending.** `role_at` walks back; a bar of the day sitting outside
  the walk is not seen. Mitigated: a descent inside the walk hands the call to the prefix
  definition (tested); the limit outside the walk is stated in the docstring; and
  `decision_roles` itself stops a day's search at the first later bar, so no reader was ever
  defined on such a series.
* **A second stepped session rule calls `roles_for` again.** The comment at the memo now says
  a stepped rule asks `role_at`. A census test was considered and not added: one caller today.
* **The memo serves a stale calendar.** `_stamp_row` is keyed on symbol, interval and stamp;
  the calendar is already one process-wide object (`_default_calendar`), so this adds no new
  staleness, only the existing one. A calendar change needs a restart, as before.
* **The plant's signal field breaks a reader of the series.** `member_year_sharpes` reads
  fields 0 and 1 only; the gate's GREEN run is the evidence.

## Research, graded

No new external source was read for this row: both defects are in our own code and the
reconciled design question (step one bar at a time, precompute what is causal) was researched
for CL-851. The rows below are that note's, cited and not re-read today.

| Grade | Source | Contribution |
|---|---|---|
| A (ruling) | Hussain, ledger note 93827a16, addendum 1321 | "a replay engine that hides future candles and steps forward one bar at a time": the view stays; the rule adapts to it |
| B | Backtesting.py `init()` / Backtrader `runonce` documentation (open-source projects; Backtrader's author sold nothing, Backtesting.py is free), via research/R-F199-pit-replay-proofs.md Part 5 step 2 | stream engines precompute causal indicators once and read them at bar i: the hybrid the two declared caches use |
| B (contrary) | vectorbt's documentation (its author sells vectorbt PRO), via the same Part 5 | argues whole-array evaluation is the right design and per-bar stepping is needlessly slow. It is the argument for unwrapping the view here; rejected below because whole-series roles can differ from the prefix's |

## Reconciliation

* **Code** (what runs): a stepped rule gets a new prefix each bar; the memo is per length.
* **Vault / ruling** (what was intended): CL-851 (a), the rule sees only its own past. The
  census in `tests/test_f199_stepping_view.py` closes the unwrap list at `_ema` and
  `_vrp_path`.
* **Research** (what is known): the hybrid is standard, and the contrary source would unwrap.

They disagree on whether `roles_for` should become a third declared whole-series reader. WHY
not: the two declared caches are causal per element (an EMA at bar i never depends on bar
i+1). Whole-series ROLES are not: the entry is "the last bar of the day" inside a window, so
on an irregular series a later bar in the same window changes the entry of an earlier bar.
The prefix's roles are the causal ones, and they are what the view has computed since
5842831b. So the reconciled design keeps the view closed and computes the prefix's answer for
one bar directly. The census test does not move.

## Own measurement

Measured on this tree, derived from data built in the script (15m bars on the clock, symbol
BTC-USD.CC, open_min 30, hold_min 60): `research/measure_cl905_step_cost.py`, record
`artifacts/cl905_step_cost/run1.json`, run on the fixed tree with the old path kept callable
(`roles_for` on each view).

| Bars | OLD prefix role builds | OLD close instants computed | NEW prefix role builds | NEW close instants computed | NEW stamps read per bar |
|---|---|---|---|---|---|
| 250 | 250 | 31,375 | 0 | 250 | 45.1 |
| 500 | 500 | 125,250 | 0 | 500 | 48.6 |
| 1,000 | 1,000 | 500,500 | 0 | 1,000 | 49.2 |
| 2,000 | 2,000 | 2,001,000 | 0 | 2,000 | 50.1 |
| 4,000 | not run | not run | 0 | 4,000 | 50.2 |
| 8,000 | not run | not run | 0 | 8,000 | 50.4 |
| 16,000 | not run | not run | 0 | 16,000 | 50.4 |

OLD is n(n+1)/2 exactly; NEW is n, and its stamp reads per bar are flat. Answers that differ
between the two paths over the four compared lengths: 0. Wall time, information only (the
machine runs other sessions): 2,000 bars OLD 15.7 s, NEW 0.10 s.

Before the fix, at b42fee28, with the shipped rule: 2,000 bars, whole series 1 build and
0.018 s, viewed 2,000 builds and 16.7 s, 0 position differences (the scratch run that
confirmed A4's report; A4 measured 16.0 s at faf2bf1d).

The release gate `scripts/mc_cl517_intraday_family.py` on the fixed tree: GREEN, every
invariant I1 to I10 true, seed 20261103, in 19.8 s wall on the final code (it did not finish
in 900 s in 784e31a, and took 48 s at r20261118-9af1181 by A4's review). An earlier version of
the fix, which walked the previous day on every bar, was GREEN in 275 s on a loaded machine.

`scripts/mc_cl50_convention_circuit.py` on the fixed tree: GREEN; `planted_family`,
`twin_family` and `invariants` each EQUAL the record
`artifacts/mc_cl50_convention_circuit/run_2026-11-04.json`. The one key that differs is
`book.families`, 34 against 30: families added to `GRIDS` since that record, not this change.

## Simulation

Step 13 asks for a Monte Carlo gate where a figure, threshold or policy moves. None does in a
decision path. The proof here is deterministic and exhaustive on its cases instead: at EVERY
bar of seven series (crypto 15m and 1h, a US session with and without gaps, with a drifting
5-minute phase as EODHD's positional bars have, FX, and a symbol with no clock) `role_at`
equals `decision_roles` on the prefix, and the rule's positions equal an independent walk of
the prefix roles. No `mc_` script was written; the claim on
`scripts/mc_cl905_intraday_step_role.py` is released unused.

Scenario check against the research: the contrary source's scenario (whole-array evaluation)
is covered by the twin, which walks the rule on the whole list and on the view and requires
the same positions.

## Plants

`tests/test_cl905_intraday_step_role.py`, 28 nodes. On HEAD b42fee28 before the fix: 12 RED
(the seven equality cases, no-future-read, unsorted, no whole-prefix builds, one close instant
per stamp, the walk stops), 16 GREEN (the twins and the readers that must not move). After:
28 passed. One fixture of mine was wrong on the first green run and was corrected, not the
code: a 30-minute hold on a session venue has no HOLD bar by `decision_roles`' own two-step
rule, so two cases moved to 60 and 90 minutes to exercise every role.

## Break-test before adopting

* reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences:
  none applies; no strategy evidence is produced or read.
* **a settled ruling it re-opens:** no. CL-851 (a) stands; the view and its census are
  untouched. CL-297's rule (never key a cache on identity or on a length that can be recycled)
  is kept: the new memo is keyed on the stamp itself.
* **an existing module it duplicates:** `tools/capability_inventory.py --check` was not what
  found the answer here; the reading was. `decision_roles` already states the day's rule, so
  `role_at` does not restate it: the rule moved into `_day_entry` and both read it.
* **what broke while building:** the first `role_at` walked the previous day on every bar
  (116 stamp reads per call in the release gate's profile, 80% of its time). Only an ENTRY
  reads the previous day, so the walk now enters it only then: about 50 reads per bar.

## Agreement

**Agreement:** the three legs agree. The code shows the per-length memo under a per-bar
length; the ruling says the rule sees its own past only; the measurement shows n(n+1)/2
against n with identical answers. They DISAGREE with the contrary source on unwrapping, for
the reason in Reconciliation: whole-series roles are not causal per bar.
