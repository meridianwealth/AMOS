# R-CL584 — a family whose pre-registered grid has one point (F147, CL-584)

Session adaptive-apex-oneclick-prod-3c, 2026-11-10. Handed by amos-assistant on Hussain's "yes".

## 1. The gap, named before the build (R3)

**Missing:** a way for the creation station to say that a family's whole pre-registered sweep is one point.
**What happens today without it:** `adaptive_apex/research/station_doors.py` `build` calls `se.ensemble(positions, ...)`
with no `omitted`, and `spec_ensemble.ensemble` refuses *"one variant with nothing omitted is not an ensemble — either
the family's sweep has one point (state that via `omitted` reasons upstream) or the caller pre-picked"*. F142 (cee38277)
admitted `nr7_close` with grid `({"n": 7},)`, the only one-point grid of 33 in `GRIDS`. So any release carrying
cee38277 raises `EnsembleMisuse` on every nr7_close cell the judge reaches, and `scripts/mc_f12_station.py` and
`scripts/mc_f102_averaged_trading.py` exit with no verdict (promotion row at 694423ee, CL-584's evidence).

**What the mechanism does that no check requires:** it states the one-point fact only where a caller VOUCHES that
the grid is the family's whole registered set, so a pre-pick of a larger grid is still refused. It also makes the
forward stage take that one statement and no other, so a one-point station that passes creation can run at T1.

## 2. Research, graded

| Grade | Source | What it says | Bearing here |
|---|---|---|---|
| B | Crabel 1990, *Day Trading with Short Term Price Patterns and Opening Range Breakout* (self-published practitioner, sold the book and ran a fund). Not read in full: definitions as quoted by secondary sources | NR4 and NR7 are the pattern's two stated look-backs: a bar narrower than the previous 3 or 6 | The source states TWO points, so a second registered point (n = 4) has a primary basis (addendum 533 R3) |
| C | Oxford Capital Strategies, NR7 on 42 futures 1980-2016 (vendor, sells strategies) | Not tradeable after costs without extra rules | Shapes nothing here; carried as the "against" reading for the rule itself |
| A | Volatility clustering of the range: Parkinson 1980 (J. Business); Chou 2005, CARR (J. Money, Credit and Banking) | A narrow range forecasts a narrow next range (persistence), with slow mean reversion | **Against** Crabel's "narrow precedes wide" as a near-term forecast; it is mean reversion, not a breakout |
| A | Bailey, Borwein, López de Prado & Zhu 2017 (J. Computational Finance), backtest overfitting | A result that holds only at one parameter value cannot be told from selection | Why the plateau door asks for a neighbour, and why a one-point family is not judgeable by it |
| B | Carver 2015, *Systematic Trading* (his own book; he sells it) | Average variants of a rule rather than pick one | The station's own premise (addendum 814); with one variant there is nothing to average, which is S0 |

The question CL-584 asks is a software one, and its answer rests on the code, not on these sources. The sources
bear on the SECOND question the build exposed (section 5): whether a one-point family can ever be judged.

## 3. Reconciliation: code, vault, research

* **Code against code (R4 clause a, the finding):** `averaged_position.station_positions` already called the ensemble
  with `{"_": "a one-member grid"}` for a one-member station, while `averaged_position.station_spec` refused ANY
  recorded omission, and the judge stated none. Three owners, three answers. The build gives them one constant
  (`station_doors.ONE_POINT_OMISSION`).
* **Code against ruling:** addendum 814 makes the judged object the station. A one-member station IS its point
  (`spec_ensemble`'s S0), so judging it as a station changes no number, and the record stays `kind: station`.
  Switching a one-point family to the candidate object instead was rejected: it would fork the object by grid
  size and leave the two gates crashing.
* **Vault against code:** CL-584's row names the route the guard names. Nothing stale.

## 4. Pre-registration (fixed before the first run)

The gate is `scripts/mc_cl584_one_point_station.py`; its docstring carries clauses I1 to I6 and plants P1 to P3,
verbatim. Default 240 worlds, seed 584. Every clause is a property that holds on every world or fails, so a
single failure is RED. There is no rate, so no noise test is owed (the materiality rule applies to rates).

## 5. What the build does NOT move, and is the finding (R3)

`robustness_gate`: *"any CANNOT_EVALUATE leaves the gate CANNOT_EVALUATE; only eight evaluated passes pass it."* The
plateau door (R-CL-15 door 2, `station_doors.leave_one_bet_out`) evaluates no unregistered point, so on a one-point
grid it reads CANNOT_EVALUATE on every cell. **Fixing the crash makes nr7_close run, and it can never pass gate 1.**
The route that would make it judgeable is a second registered point (Crabel's NR4), which changes the admitted
object and owes F142's bench and CL-254's door again on the new station. That is not done under a crash fix: it
re-opens a settled admission. It is logged through the door as CL-614, and the station now names the cause
on the door's reason instead of the generic "fewer than two merged members".

## 6. Break test, before adopting

* **Reused holdout / hindsight labels:** none. No return is read and no parameter is chosen.
* **Small N per cell:** n/a. **Uncounted trials:** none. The station over one point is the same one look the point
  already was, and `effective_trials` is read from the grid's variants exactly as before.
* **Cost differences:** none. With one member p-bar is 0 or 1, so CL-361 (flat minimum on partial steps) and
  CL-362 (the log-of-mix term) both vanish. They stay with F12.
* **A settled ruling it re-opens:** none. The guard is unchanged, addendum 814's object is unchanged, and the
  forward refusal of every other omission is unchanged (I5, and the unit pins).
* **An existing module it duplicates:** none. It removes a duplicate (the forward stage's private wording).
* **A pick getting through:** refused on every world (I2), and plant P1 (vouch by length alone) reads RED.

## 7. Self-resolved rulings (provisional, for Hussain)

* **R-CL584-1:** a one-point grid is stated through the guard's own route, `omitted`, with one shared constant, and
  only where the caller vouches the grid is the whole registered set. Recommendation: keep.
* **R-CL584-2:** the forward stage's intake (`station_spec`) reads that exact statement as a fact about the grid,
  which it re-derives, and only when the re-derived grid has one point. It refuses every other omission as before.
  Recommendation: keep.

## 8. Result (2026-11-10)

* **This gate, `scripts/mc_cl584_one_point_station.py`:** trial 1 crashed before any verdict (`low_vol` is in `GRIDS`
  and not in `rs.SINGLE`; the draw was amended to `rs.SINGLE` families, stated in the docstring, no clause moved).
  Trial 2 GREEN: I1-I6 held on 240 of 240 worlds, 0 skipped; P1 read RED on I2 (60 of 60), P2 on I1, I4 and I6,
  P3 on I1 and I5. Two trials in all.
* **`scripts/mc_f102_averaged_trading.py`** on the live cache through `--cache-dir`: GREEN, I1-I7 on 135 cells.
* **`scripts/mc_f12_station.py`:** its first run after the build still raised, at its OWN hand-built B2 ensemble
  (a second call site, found by running it). The call now carries the station's statement, and a one-member
  station adds no B2 row (the two weightings are one object). Second run GREEN: S0-S5, D0, G1 on 135 cells,
  B2 n=130, mean -0.00302, t -1.46, adopt_bets False, so the ruled weighting is unchanged.
* **The second finding is logged** as CL-614 (section 5), in this cluster.

## 9. The three legs

* **Research:** section 2's graded rows.
* **Measured on our own stores (derived from data):** `scripts/mc_f12_station.py` and `scripts/mc_f102_averaged_trading.py`
  read the live `data/cache` through `--cache-dir` on 2026-11-10: 135 real cells each, the nr7_close cells among them,
  both GREEN after the build and both raising before it. At bfa73b68, `GRIDS` holds one one-point family of 33.
* **Simulated:** `scripts/mc_cl584_one_point_station.py` over 240 seeded worlds plus three plants (section 8).

**Agreement:** the three legs agree on the mechanism: a one-member station is its point (S0, simulated on every
world and measured on the real cells), so stating the one-point grid changes no number. They also agree on what the
build does NOT do. The literature's demand for a neighbour (Bailey et al.) and the plateau door's own rule both say
a one-point family cannot be judged robust, which is CL-614. The one disagreement, Crabel's "narrow precedes wide"
against the A-grade persistence of the range, bears on whether nr7_close earns anything, not on this build, and is
carried to CL-614's re-admission.
