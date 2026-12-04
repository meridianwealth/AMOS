# R-CL1061 — the judge's cost door reads one annualisation basis (F10 / CL-1061, session A13, 2026-12-04)

Logged by A3 (vault row dfc91d76, door lines f928c5aa) and handed to A13 by amos-assistant under F10,
dispatched in batch B-2026-12-02b. Engineering, register column `eng | no`.

## Route (R4)

**The claim, with file and quote:** `scripts/loop_background.py` `judge_survivor` (line 2755 at f928c5aa):
`vol_ann = math.sqrt(v_dev) * math.sqrt(252)`, against lines 2777-2778:
`sr_g = sharpe(gdev) * math.sqrt(bars_per_year)` and
`cost_sr = (trips * bars_per_year * cost) / vol_ann if vol_ann > 0 else None`. `dev` is the per-bar
development returns at the cell's own interval.

* Step 1 (our own data): `data/loop_state/bg_failures.jsonl` holds the door's value and threshold per row
  (measured below).
* Step 2 (the failing thing's docstring): `judge_survivor` declares no daily basis for `vol_ann`.
  `BARS_PER_YEAR`'s comment (line 1141) says "1d keeps the 252 every existing verdict was judged at
  (session convention, and consistency beats precision for crypto's 365); intraday crypto is 24/7 so its
  grains count real hours". It names 252 for **1d** only, so it does not explain a 252 applied at 1h.
* Step 4 (who consumes): `robustness_gate.py:551`, `passed=cost_sr_per_year <= family_cost_ceiling`. The
  door reads the RATIO of two annualised figures. The l_emitter, the scorecard and the benchmark read the
  door's state.
* **Answered at clause (a):** two annualisations of one development span inside one function. The
  contradiction is the finding. The defect claim survives.

The second question, **crypto 1d's 252**, is answered at step 2. The table's comment declares it a
convention, and it is not a defect in this door. Below I show that once the door has one basis, the basis
cancels, so no entry in the table can reach the door.

## Check what exists (S3)

`tools/capability_inventory.py --check cost_sr` and `--check annualis` list no shared cost-door reader. On
2026-10-08 `scripts/mc_judge_fill_cost_configs.py` (config **B**) SIMULATED this exact change: one literal,
`math.sqrt(252)` -> `math.sqrt(bars_per_year)`, through the real judge on 89 cached cells (artifact
`artifacts/data_requirements_2026-10-08/judge_configs/summary.json`). The ledger records no ruling on it,
and nothing was built. That gate's own source assert now refuses, by design ("the judge's vol line moved;
refusing to guess"). It is a dated record, not a live gate.

**The other readers of `vol_ann` and of fixed sqrt(252)** (asked by amos-assistant), searched across
`adaptive_apex/` and `scripts/loop_background.py`:

| site | reads | mixes two bases? |
|---|---|---|
| `loop_background.judge_survivor` | vol at 252, cost and Sharpe at `bars_per_year` | **YES: this row** |
| `research/hold_route.py:295-297` | vol, Sharpe and years all at 252 | no. The door ratio = 3 x rtc / (n x mean) cancels the basis |
| `research/pit_replay.py:382`, `research/pit_companion.py:144` | Sharpe at 252 | no. Record-only, and `forward_expectation.py` rescales the replay by sqrt(bpy/252) (addendum 1260) |
| `testing/t1_paper.py:1036` | Sharpe at 252 | no. Its own dated note (CL-08) says it no longer publishes a score |
| `runtime/regime_estimator.py:244` | daily vol for a daily labeller | no |
| `testing/capital_framework.py:570` | weekday daily vol x sqrt(252) | no, daily by construction |

## Differential

* **G1, the volatility's basis is wrong (sqrt(252) at every interval).** Evidence for: the cost and the
  Sharpe use `bars_per_year`. The recorded ratio divided by sqrt(bpy/252) reproduces A3's figures exactly
  (below). The 2026-10-08 real-judge run moved only sub-day cost-door counts under B (1h 7->5, 4h 10->6,
  8h 9->6, 1d 3->3).
* **G2, BARS_PER_YEAR's values are wrong (24/7 at every class; crypto 1d at 252), and the vol line is
  right.** Evidence against: if vol, cost and Sharpe share ONE basis q, then cost/ceiling =
  (trips x q x cost / (sd_net x sqrt(q))) / (mean_g / sd_g x sqrt(q) / 3) = 3 x trips x cost x sd_g /
  (sd_net x mean_g). q cancels, so no value of the table can move the door. Only the MIX moves it. G1
  holds.
* G2 is real ELSEWHERE. `holdout_discipline.mintrl_at_target` converts an annual target Sharpe to a
  per-bar one with `bars_per_year`, so there the value matters. That is a different gap, logged as its own
  row (see Leftovers), not built here.

## Gap (R3)

**Missing:** one annualisation basis for the cost door's three terms. **What the system does without
it:** every sub-day cell's cost in SR a year reads sqrt(BARS_PER_YEAR/252) times its value (15m 11.8x,
1h 5.9x, 4h 2.95x, 8h 2.08x), so the binding door for every intraday family refuses on the wrong number.

**What the mechanism does that the check does not require:** `cost_door_reading` takes ONE
`bars_per_year` for all three terms. That makes the verdict invariant to the basis, so neither a later
literal nor any `BARS_PER_YEAR` entry (crypto 1d's 252, the 24/7 count at sub-day for session-hours
classes) can move the door. The plants pin the invariance at all four sub-day intervals and the closed
form, not just the one 1h figure.

## Classification

No money, venue order, universe or compliance change, no §51/§46.3 amendment, no append-only rewrite, no
external send. **No new number in a decision path:** the volatility now takes the basis already handed to
the function, and the cost, the ceiling, the threshold (SR/3) and the table are unchanged. The door
admits more sub-day cells (below), but this is a correction, not a NEW figure. Engineering, no ruling.
The register row says `eng | no`.

## Pre-mortem

* *"Sub-day cells now pass and a bad intraday rule reaches paper."* Measured below: on the record the fix
  flips **0** final verdicts. Only 3 sub-day rows have the cost door as their sole failing G1 door, and
  none of the 3 passes KC4. The 2026-10-08 real-judge run (B) also moved PASSED by 0 at every interval.
  The other doors (sample sufficiency, plateau, KC1-KC4) still bind.
* *"The iid sqrt(q) scaling is wrong for autocorrelated sub-day returns (Lo 2002)."* Both vol terms
  (net in the cost, gross in the ceiling) scale by the same sqrt(q). The ratio is exact in per-bar units
  whatever the autocorrelation; only the recorded SR-a-year figures carry the iid scaling, as they did
  before.
* *"A caller hands a wrong `bars_per_year`."* The door can no longer be moved by it (invariance plant).
* *"A re-judge script asserts the old line."* `mc_judge_fill_cost_configs.py` does, and it refuses, as
  designed. It is a 2026-10-08 record and nothing runs it.

## Research (graded)

These sources are cited from their published texts as known; I did not re-read them in this session. The
decision does not lean on them: it rests on the algebraic identity above and on our own measurement (D).

| grade | source | what it says | bearing |
|---|---|---|---|
| A | Sharpe, W. F. (1994), "The Sharpe Ratio", *Journal of Portfolio Management* 21(1) | mean and standard deviation must be measured over the same interval before annualising | the mix in `judge_survivor` breaks this |
| A | Lo, A. W. (2002), "The Statistics of Sharpe Ratios", *Financial Analysts Journal* 58(4) | annualise a per-period SR by sqrt(q) only under iid. Under serial correlation the factor is eta(q), not sqrt(q) | **argues the other way** on the SR-a-year FIGURES. It does not reach the door's ratio, where both vol terms share the factor |
| B | Grinold, R. & Kahn, R. (2000), *Active Portfolio Management*, 2nd ed. (Barra/MSCI, selling risk models and the methodology built on them) | cost in information-ratio units = annual cost / annual active risk, both at one horizon | shapes the form of `cost_sr`; nothing is decided on it |

## Reconciliation

* **Code** (what runs): two bases in one function.
* **Vault** (what was ruled): `cost_speed_limit` is "ceiling = pre-cost SR/3" (the judge's `cost_reason`),
  a comparison of like with like. The `BARS_PER_YEAR` comment scopes 252 to 1d.
* **Research:** one interval for both moments (Sharpe 1994).

Code disagrees with vault and research. Cause: **unbuilt intent**. The 2026-10-08 break-test measured
config B and nothing built it. Vault and research agree.

## Own measurement (derived from data)

`research/cl1061/measure_verdict_reach.py` on the live `data/loop_state/bg_failures.jsonl` (sha256
prefix 099001e79966b040, 2026-12-04). It divides each recorded cost/ceiling ratio by sqrt(bpy/252):

| interval | read | pass now | pass fixed | cost the SOLE failing G1 door | ... and KC4 pass |
|---|---|---|---|---|---|
| 15m | 278 | 0 | 32 | 0 | 0 |
| 1h | 369 | 10 | 83 | 0 | 0 |
| 4h | 418 | 55 | 216 | 1 | 0 |
| 8h | 231 | 51 | 104 | 2 | 0 |
| 1d | 2,358 | 1,565 | 1,565 | 0 | 0 |

This reproduces A3's door counts (116 -> 435 sub-day) exactly. **New here:** the fix moves door counts and
G1 failure reasons, not final verdicts on the record.

## Simulation leg

**Simulation leg (planted run):** tests/test_cl1061_cost_door_one_annualisation.py

No figure, threshold or policy moves: one basis replaces two, and the threshold is unchanged. The
real-judge leg already exists: config B of `scripts/mc_judge_fill_cost_configs.py`, seed 20261008, 89
cells. Its cost-door fails under B were 15m 6, 1h 5, 4h 6, 8h 6, 1d 3. Under A they were 6, 7, 10, 9, 3.
PASSED was identical in A and B at every interval. B also changed `bars_per_year` per class, and by the
invariance above that cannot move the door, so B's door column IS this build's.

## Break-test (seven items)

* reused holdout: none read. The door uses development returns only.
* hindsight labels: none.
* small N per cell: the measurement is the whole store (3,654 rows with a reading), not a sample.
* uncounted trials: none added. Judged cells count as before.
* cost differences: cost and its basis unchanged. Only the vol's basis moves.
* a settled ruling it re-opens: none found. The ledger carries no ruling on config B, and
  `cost_speed_limit`'s SR/3 is unchanged.
* an existing module it duplicates: none. The door's arithmetic moved into one function, the same
  expressions.

## Plants

`tests/test_cl1061_cost_door_one_annualisation.py`: 8 nodes, **8 RED on HEAD f928c5aa**. Six fail with
AttributeError (no reader). The judge-wiring plant fails with "judge_survivor:2755 annualises with
sqrt(252)". All **8 GREEN** after the build. Twins: the daily reading equals HEAD's arithmetic bit for bit
(every 1d verdict stands), and the zero-vol (None) and non-positive-Sharpe (0.0) cases keep their recorded
values.

**fix_blast:** started against HEAD f928c5aa and stopped unfinished. Hussain's word of 2026-12-04, relayed
by amos-assistant: no step waits on a fix_blast while CL-1068 (every blast reports the same 111 moves)
is open. NOT ISOLATING, CL-1068 noise floor.

**Agreement:** all three legs agree that one span is annualised at one basis: Sharpe 1994 (research), the
door's own "pre-cost SR/3" comparison (vault), and the measurement reproducing A3's counts by the
sqrt(bpy/252) factor alone (code). They DISAGREE on one thing. Lo 2002 says the SR-a-year FIGURES carry
an iid assumption at sub-day. The door's ratio is immune to it, but the recorded figures are not, and
that stays as it was.

## Leftovers

* `BARS_PER_YEAR` carries a 24/7 bar count for every class at sub-day. Measured 2026-12-04 on the live
  cache, bars per calendar year 2023/2024/2025: `AMD_US_1h.csv` 1,994 / 2,004 / 1,950 (median 8 a date),
  `EURUSD_FOREX_1h.csv` 6,095 / 6,261 / 6,188, `BTC-USD_CC_1h.csv` 8,759 / 8,784 / 8,760; the table says
  8,760 for all three. `hunt_floor_bars` already derives bars per date from the data.
  `holdout_discipline.mintrl_at_target` reads the table's VALUE, so there it matters. The per-bar target
  Sharpe is target / sqrt(bpy), and MinTRL in bars scales with bpy, so the required track at US-equity 1h
  is about 8,760 / 2,000 = 4.4x too long, and about 1.4x at FX 1h. It is logged as its own row through
  the door. This build does not change it.
* `scripts/mc_judge_fill_cost_configs.py` refuses on its source assert from now on, by design.
