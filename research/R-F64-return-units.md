# R-F64 — the R-CL-16 limit's return unit

*Fault CL-202, cluster F64-RCL16-RETURN-UNITS. Written 2026-10-13 by session
f64. The build is `adaptive_apex/research/monte_carlo.py` (`path_risk`'s
declared `returns_kind`) and `adaptive_apex/testing/stopout_distance.py`
(`log_returns_from_equity`, fed to both halves of the forward re-fit). The
gate is `scripts/mc_f64_return_units.py`; its full record is
`artifacts/f64_return_units_2026-10-13/result.json`.*

The question is not "should `path_risk` take log returns". It already
documents that it does. The question is **which callers actually hand it
what**, and what the R-CL-16 limit means in the equity unit the forward judge
compares it against.

---

## §1 — Station 1: the row's claims, re-measured

| Row's claim | Measured 2026-10-13 | Verdict |
|---|---|---|
| The creation judge feeds `path_risk` SIMPLE returns (`scripts/loop_background.py` `:1306-1310`, now `:1450-1451`) | `dev` is `rs.single_returns(...)` (`:1319`), whose body is `r = math.log(s[i][1] / s[i - 1][1]) if held else 0.0` (`scripts/run_specifications.py:1477`). M1: on a constant-long stub family the sum of its output equals ln(P_end / P_start) to 1.1e-15; the sum of simple returns differs by 1.1e-3 | **REFUTED.** The creation limit is fed log returns. It was never in the wrong unit |
| "every recorded creation-time limit is tighter than its own definition" | Follows from the row above. Every frozen limit `forward_judge.creation_limits` reads was computed on log returns | **REFUTED** |
| Feeding `log1p(r)` raises the binding limit (CHRW 0.478 -> 0.522, ...) | M2 replays the row's own route (`mc_per_strategy_limits.load_matrix`, which also calls `single_returns`): `log1p` of these series gives CHRW 0.497 -> 0.536, PSO 0.482 -> 0.523, and on AMD it drives the mean non-positive so the calculator REFUSES. The row applied `log1p` to series that were ALREADY log, a double conversion. Its numbers are the error of that conversion, not of the code | **REFUTED**, mechanism located |
| "the size measured for the ruling (3.4-4.4% false) was taken on the understated limit" | `scripts/mc_cl199_forward_stopout.py` fits limits on the same log matrix and measures forward drawdown as `1 - exp(cumsum(Rj) - peak)` (`underwater`): one unit throughout. FROZEN_LOSS reads no `stopout_distance` output | **REFUTED.** The ruling's evidence stands; the cluster note's "re-measure FROZEN_LOSS after the fix" has nothing to re-measure |
| `stopout_distance.returns_from_equity` yields simple returns and is passed to `path_risk` "the same way" (`:93`, now `:98`) | `out.append(float(b) / float(a) - 1.0)` is handed to `path_risk` and to `calculate` | **HOLDS.** This is the real defect, and the row's secondary sentence |
| (not in the row) what the forward re-fit's error IS | M3, all 15 live paper paths (`data/tester/t1_state.jsonl` via `forward_exposure.bar_path`): the drawdown `path_risk` reads off the simple returns UNDERSTATES the equity's own maximum drawdown on every path (S-BG-0238: 0.083808 against 0.084968). Fed ln(b/a), it reproduces it exactly on all 15 | **NEW**, derived from data |
| (not in the row) an overflow | S-BG-7900's paper path steps 0.958 -> 959.1 on 2026-10-09 (the MXNZAR re-scale; the strategy is VOID under addendum 665 and its void act is owed there, not here). As a simple return that is 1000, and `math.exp(1000)` overflows. `stopout_for_leg` catches it as `refused`, which is the wrong reason | **NEW** |
| (not in the row) the refusal | The calculator refuses on a non-positive MEAN. On simple returns that is the arithmetic mean, which stays positive on a leg whose compounded equity decays (volatility drag) | **NEW**, the decision with consequences (§3) |
| (not in the row) who consumes the re-fit | `forward_judge.forward_stopout` acts on it for a strategy with NO creation-time limit (8 of 15 at addendum 678) and routes its refusal to the edge check; the money page's kill board (`l_emitter._stopouts`) prints it. **Latent today:** every live path has fewer than 30 informative bars, so every re-fit reads `unmeasured` | **derived from data** |

**The other production callers, audited for unit** (the gap is a docstring-only
contract, so every caller was read): `scripts/calibration_run.py` (`dated_single`
-> `single_returns`, log), `dynamic_envelope.es_budget_fraction` (no live
caller of `compute_envelope`; only the design sims). The `mc_cl172_*`,
`mc_cl199_*`, `mc_per_strategy_limits` and `mc_strategy_risk_fit` gates all
fit on `single_returns` matrices (log). **One defective caller in the estate:
the forward re-fit.**

R4 note on the row: the row was written at step 3 (provenance) without step 4
(who produces the value). `single_returns`' body states its unit in one line.

## §2 — The research

| Grade | Source | What it says, and what it decides |
|---|---|---|
| A | Magdon-Ismail, M. & Atiya, A. F. (2004), *Maximum drawdown*, Risk 17(10); author preprint read from source (cs.rpi.edu/~magdon/ps/journal/drawdown_RISK04.pdf), p. 2. A trade-magazine venue; graded A because the statement is standard Ito calculus, replicated in the companion J. Appl. Prob. paper | *"This model assumes that profits are not reinvested. If profits are reinvested, then a Geometric Brownian motion is the appropriate model … equivalent formulas can be obtained by taking a log transformation: if x = log s, then x follows a Brownian motion with µ = µ̂ − ½σ̂² and σ = σ̂. (The MDD in this case is defined with respect to the percentage drawdown rather than absolute drawdown.)"* **Decides the unit rule:** a compounding book's percentage drawdown is a drawdown of the LOG curve, with the drift reduced by σ²/2 |
| A | Bailey, D. H. & López de Prado, M. (2015), *Stop-outs under serial correlation and 'the triple penance rule'*, Journal of Risk 18(2), read from source (escholarship.org qt758637dr). **The other way:** §3, Eq. 1-2 | *"a sequence of cash inflows ∆πτ … πt = ∑∆πτ"*, and the worked PM is in dollars (§7). The framework is ADDITIVE, so for a fixed-capital book simple P&L is right and MaxQL/capital is the fraction, with no exp. **But** §10, applying it to fund NAVs: *"In order to apply our framework, we first need to perform a logarithmic transformation on the NAVs … ∆πτ is the series of first order differences on the log-NAVs"*, and *"the convergence of the procedure requires µ̂ > 0"*. **Decides two things:** for a compounding equity path the source's own practice is log returns in, and the µ > 0 refusal is the source's, read on the log series |
| A | Hosseini, R. (2010), *Quantiles Equivariance*, arXiv:1004.0533 [math.ST], read from source; Theorem 3.1 | *"Suppose φ : R → R is non-decreasing. a) If φ is left continuous then lq_φ(X)(p) = φ(lq_X(p))."* A normative mathematical result. **Decides the conversion:** exp is continuous and increasing, so the α-quantile of wealth IS exp of the α-quantile of cumulative log return. `forward_judge.compounded_limit`'s 1 − exp(−MaxQL) is therefore EXACT when the closed form is computed on log returns, and has no basis on a sum of simple returns |
| A | Hudson, R. S. & Gregoriou, A. (2015), *Calculating and comparing security returns is harder than you think*, Int. Rev. Financial Analysis 38:151-162; ABSTRACT read (RePEc); body CITED AND NOT QUOTED (403) | Abstract: *"the mean of a return set calculated using logarithmic returns is less than the mean calculated using simple returns by an amount related to the variance of the set."* **Shapes** the refusal: the sign of the mean depends on the unit, so the refusal must read the unit the path compounds in |
| B | Meucci, A. (2010), *Linear vs. Compounded Returns*, GARP Risk Professional (SSRN 1586656). Meucci runs ARPM, which sells training. CITED AND NOT QUOTED (SSRN 403) | Shapes nothing |
| C | none leaned on | — |
| E | Worth pre-registering | Once a live leg passes the 30-informative and 100-step floors: the re-fit's limit on log returns against the same leg's limit on simple returns, recorded side by side. Expected: log >= simple on every leg, the gap growing with the leg's variance |

No source was found arguing the distinction is negligible for small
per-period returns. It is second order (r²/2 a step), and this estate trades
crypto at 4% daily vol, where I2 measures 3.7 points of p95.

**Where the sources disagree, and why.** Bailey & López de Prado's model is
additive; Magdon-Ismail & Atiya say that additive model is the
no-reinvestment case. They agree once the book is named. The paper equity
here is a COMPOUNDED path (each bar's equity is the previous bar's times its
ratio; `current_drawdown` measures a fraction of it), so the log branch
applies. Bailey & López de Prado's own fund application takes that branch.

**Code, vault, research reconciled.** The code documents "log in" and four
of five production callers comply. The vault row (CL-202) intended the
opposite reading of the main caller, from a measurement that double
converted. The research says the forward re-fit, the one caller born from an
equity path, must take ln(b/a) so both its halves are in the unit
`compounded_limit` already assumes. The row's intent (one unit for the limit
the judge compares) stands; its diagnosis of WHERE is replaced by the
measured one.

## §3 — The design, and what it does that the check does not require (R3)

**The gap:** `path_risk`'s unit is a docstring-only contract. The forward
re-fit breaks it. In its absence: understated resampled drawdowns, a
closed-form limit that `compounded_limit` converts as if it were a log loss
when it is not, an overflow mis-recorded as a refusal, and a refusal keyed on
an arithmetic mean that stays positive while compounded equity decays.

**The build.**
1. `path_risk(..., returns_kind="log" | "simple")`: a declared unit. "simple"
   is converted by log1p before resampling (exactly prod(1 + r) on the same
   indices). A step at or below −1 is refused; an unknown kind is refused.
   The kind is recorded on `PathRisk.returns_kind`.
2. `stopout_distance.log_returns_from_equity`: ln(b/a), handed to BOTH the
   resampler (declared `returns_kind="log"`) and the calculator. The record
   carries `returns_unit: "log"`. `returns_from_equity` stays and still
   counts informative steps.

**What it does that no check requires:** the unit is a recorded field on
every resampled result and every leg record, so a reader can see it; a
simple-returns caller has a correct door instead of a silent error; a
total-loss step is refused in words; the refusal now means what its message
says (*"the quantile path never recovers"*) in compounded wealth.

**Deliberately not done.** `scripts/loop_background.py` is not touched: its
call is correct, and a peer holds uncommitted lines in it. The default kind
stays "log", the documented contract, which every audited caller meets (R-F64-1
below). `drawdown_limit.calculate`'s worse-of compares a log loss with a
fraction internally; `compounded_limit` already re-does it in one unit
downstream (addendum 678), so that is not this fault.

## §4 — The criterion, written before the first run

I1-I5 as stated in the gate's docstring: identity of the drawdown read to
1e-9 and no overflow refusal; an exact oracle (the same resampled indices
compounded as prod(b/a)) to 1e-6 (the record's 6 dp); the drag leg refused
and its healthy twin measured; on CL-199's worlds the refusal on the
compounded mean keeps REAL false at 5 years ≤ 0.05 and catches no fewer
broken legs; the declared kind exact.

## §5 — The simulation, and what it found

`scripts/mc_f64_return_units.py`, fixed seeds 20261013 and 7, then a fresh
seed; `--full` over all twelve CL-199 parts (six worlds x seeds 61009201 and
61009202, 400 paths, 11 legs).

- **On HEAD (before the build): RED** on I1 (an overflow refusal), I2 (oracle
  error 0.0371 and 0.0374 on the two seeds), I3 (the drag leg, terminal equity
  0.39, simple mean +0.0017, log mean −0.0023, was MEASURED) and I5 (no kind).
- **After: GREEN**, I1 worst error 0.0, I2 worst 4.8e-7 (the record's
  rounding), I3 refused / twin measured. Run twice, outputs identical.
- **I4 on the ruling's own worlds: no change at all.** All twelve parts give
  identical counts for simple and compounded means, e.g. W_ORIG_F 15 of 406
  broken caught, REAL false 0.0003 either way; W_REGIME 19 of 392 and 0.0072.
  The worlds' legs never have a mean between 0 and σ²/2. R-F50-4's measured
  figures therefore stand under the fix.
- **The first plant run found a NO-OP**: `--plant-refusal-on-simple-mean`
  read GREEN because those worlds cannot produce the shape. A drag-leg
  sub-check was added to I4 (it fires on every path compounded; never on the
  simple mean), and the plant now goes RED. 3 of 3 plants RED.

**Agreement:** the three legs agree on the mechanism and on the place. The
literature says a compounding path's drawdown and its µ > 0 condition are
read on log returns. Our stores say the creation caller already is, and the
forward re-fit is not (M3: understated on 15 of 15 live paths, exact once
logged). The simulation says the fix is exact against an independent oracle
and moves no retirement on the ruling's worlds. They disagree with the ROW,
whose headline was a double conversion.

## §6 — Before adopting: the seven checks

| Check | Finding |
|---|---|
| Reused holdout | None. No window is selected; the change is arithmetic on a given path |
| Hindsight labels | None. ln(b/a) at bar t uses bars t−1 and t only |
| Small N per cell | Live paths are 9-26 bars, all below the floors, so nothing live moves. The gate's own N is stated per invariant |
| Uncounted trials | One design tried and adopted. One gate check (I4) found false and repaired (§5). No parameter was searched |
| Cost differences | None. Costs enter the equity path before the unit is taken; the unit does not re-price |
| A settled ruling re-opened | R-CL-16 rules the limit from the strategy's own mean, volatility and autocorrelation; R-CL-19 the worse-of; R-F50-4 the refusal route; addendum 678 ALIGNED the unit to a compounded fraction of equity. This build makes the re-fit's inputs match that alignment. It re-opens none and moves none of the ruling's measured figures (I4) |
| An existing module duplicated | None. `log1p` conversion lives in `path_risk` once; `stopout_distance` reuses the ruled calculator unchanged |

## §7 — Rulings self-resolved (provisional, Hussain's to confirm)

- **R-F64-1:** `path_risk`'s default `returns_kind` stays "log". Basis: the
  documented contract, met by every audited caller (§1). A required argument
  would force edits at the nine other call sites (`dynamic_envelope`, `calibration_run`, the creation loop, four `mc_` gates, three design sims), most owned by other folds, for no change in
  behaviour.
- **R-F64-2:** for the forward re-fit, R-CL-16's "mean" is the mean of LOG
  returns: the paper equity compounds, and the source's own NAV practice and
  the refusal's own words ("never recovers") are about compounded wealth.
  Measured: no retirement on CL-199's worlds moves (I4).

## §8 — Named and NOT done

- **MaxQL is not the maximum drawdown.** Bailey & López de Prado's MaxQL is
  the worst pointwise quantile of cumulative loss from the START; the
  bootstrap half is the quantile of peak-to-trough drawdown. The worse-of
  compares two different statistics even in one unit. That is R-CL-19's
  design and a ruling, not a unit defect. Recorded, not raised.
- **S-BG-7900's paper equity of 957.6** is a corrupt record of a voided
  strategy. Its void act is owed under addendum 665. This build only stops
  the overflow mis-reading it.
- The pre-registered E row above waits on a live leg reaching the floors.
