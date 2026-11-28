# R-F02 — Gates that cannot fail: building four rulings, two repairs, and asking CL-13 of the real judge

*Research, break tests and simulation, 2026-10-08, for cluster
`F02-GATES-THAT-CANNOT-FAIL` (CL-01, CL-02, CL-03, CL-13, CL-65, CL-128; and
CL-165, found and logged by this fold). Four of the six rows were RULED by
Hussain on 2026-10-07 (addenda 621–624); this note builds those rulings
exactly and re-rules none of them. Where research below disagrees with a
ruling's own estimate, that is recorded as a finding for the record, never
acted on (R3: nothing about the check changes to suit the build).*

## 1. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Bailey & López de Prado, *The Sharpe Ratio Efficient Frontier*, J. Risk 2012 — read from source this session | MinTRL is defined *"for SR̂ > SR*"*: *"We formally define the concept of Minimum Track Record Length (MinTRL) needed for rejecting the null hypothesis of 'skill beyond a given threshold'"*; *"if a track record is shorter than MinTRL, we do not have enough confidence that the observed SR̂ is above the designated threshold."* Below the threshold no length rejects the null — the CL-128 branch |
| A | Bailey & López de Prado, *The Deflated Sharpe Ratio*, J. Portfolio Management 2014 — read from source; **the source arguing the other way on CL-01** | the paper USES the DSR as a 95% accept/reject: *"the investor has determined that this is not a legitimate empirical discovery at a 95% confidence level"*, and warns *"If we apply the holdout method enough times (say 20 times for a 95% confidence level), false positives are no longer unlikely: They are expected."* |
| A | Harvey & Liu, *False (and Missed) Discoveries in Financial Economics*, J. Finance 2020 — read from source | *"We also establish a hurdle that is associated with a certain acceptable ratio of misses to false discoveries (Type II error scaled by Type I error), which effectively allows for differential costs of the two types of mistakes. Evaluating current methods, we find that they lack power to detect outperforming managers."* — the CL-65 ruling's direction, and the reason CL-13 must be asked as power AT a size |
| A | Hansen, *A Test for Superior Predictive Ability*, JBES 2005 — CITED AND NOT QUOTED (shapes nothing here) | KC4, the many-tries door R-CL-23 names |
| A | Hamilton 1989; Guidolin & Timmermann 2007 — via R-I50 §2, not re-read | lag's cost is a share of time on a stale state (CL-03) |
| B | Carver, *Systematic Trading* (2015), self-published practitioner selling the book — via R-I50 | shapes the cost question only |
| E | the 0.25 stale-share bound (R-I50 §4, ruled in 623) and the SESOI-by-capital method (R-I50 §5, ruled in 624) | pre-registered; Hussain's |

## 2. CL-01 — the creation score ranks (addendum 621)

**The opposing source, reconciled rather than ranked.** The DSR paper gates on
0.95. Its setting is one investor judging ONE strategy where the DSR is the
only multiplicity correction. In this estate KC4 (Hansen's SPA on the same
registered pool) is already that correction, and R-CL-23 names it the door;
asking the same null twice at 5% each only removes power — addendum 621
measured 10 of 23 passes falling to a 0.95 gate with no evidence they are
worse. The paper's own holdout warning is answered by CL-140's discipline
(addenda 642/643), not by a second deflation. **Built:** `CreationScore.role`
+ `stamp()` (`gates: False`, the re-open condition carried), persisted as
`g2_role`; `DeflatedSharpeResult.summary()` no longer prints SIGNIFICANT; the
judge's PASS reason says the score gated nothing.

## 3. CL-02 — `drawdown_envelope` retired, with its re-raise (addendum 622)

**Measured on the stores (2026-10-08, `data/loop_state/bg_passes.jsonl` +
`bg_failures.jsonl`, 5,462 judged rows):** the door read PASSED 2,362,
CANNOT_EVALUATE 3,100, FAILED **0**. Retiring it moves **1** g1 state and **1**
judgement (CANNOT_EVALUATE → PASSED, with KC4 false) and **0** final passes.

**Two consumers the ruling did not name would have regressed silently**, found
by reading every reader before building: `l_emitter`'s dossier ROBUST group
required the door PASSED (it would read 0 on every new pass), and
`creation_feedback.f28_block` takes R-CL-12's fifth dial from the door's value.
So the door is not deleted: `GateVerdict.retired_doors` carries it computed
and never gating, the dossier skips a retired door a row lacks, and F28 reads
the retired record. **The re-raise** is `R-CL-31` (PENDING_TRIGGER). Its
condition was checked before it was written: `config/system.yaml` already
holds `risk.max_daily_loss_quote: 25.0`, a per-order refusal the ledger says
is *"not a kill switch firing"*, so "any loss figure" would have fired on the
day of writing; the trigger reads a BINDING ruling in the reserved `R-LOSS-`
family instead (`drawdown_reraise_due`).

## 4. CL-03 — the stale share, in shadow (addendum 623)

**Design choice, measured: the cell's own instrument, not the class dial.**
`scripts/mc_f02_gates.py` leg C, 80 real cached series from the judged cells,
dev window (first 75%), the loop's labels at registered defaults: stale share
min **0.010**, median **0.053**, p90 **0.111**, max **0.185**; within the
session class alone it runs 0.010–0.185, so a per-class figure would pass or
fail a whole class on its first instrument. Median lag is 0.0 on every one
(the CL-03 defect, reproduced). Dev window only — smoothed labels are
hindsight, and over the holdout they would put held-out prices into a gate-1
record.

**The finding the ruling anticipated.** Addendum 623 estimated shares of
~0.16–0.29 (*"stale share ≈ miss rate"*) and added *"missed regimes are
likelier short, so the true shares are probably lower"*. They are: **0 of 80
would be rejected at 0.25.** That is the ruling's own re-open condition (*"the
shadow record showing the bound rejects nearly everything or nothing"*) on the
a-priori census; the shadow record on live judgements is what the ruling asks
for, and it now accrues on every row. Not acted on: the bound is his.

## 5. CL-128 — the "never" branch, and the repair that was refuted first

**R4(a), the contradiction is the finding:** `robustness_gate.assemble`'s
comment said a "never" MinTRL becomes CANNOT_EVALUATE because *"g2 is where
the edge is judged"*; the loop passes `inf` and the door FAILS. **Addendum 621
decides it:** g2 gates nothing, so this door's FAILED is the only place gate 1
refuses a holdout at or below zero, and Bailey & López de Prado define MinTRL
only above the threshold. The code is right; the comment is the stale owner
(struck). What was wrong was the RECORD — CL-15 read 39% of the door as a
length shortfall. Branch `never`, reason naming the edge.

**The obvious repair was REFUTED before it was written.** A numeric
"Sharpe > 0" pair (value = holdout Sharpe, threshold = 0) would make the
record replay — and `holdout_discipline._required_from` reads that threshold
to size a retry, so it would have returned **0** and opened an immediate retry
for every such failed cell: a decision-path move, HALT class 7. The persisted
pair is therefore unchanged (observations, None) and pinned
(`test_the_never_record_keeps_the_pair_the_retry_gate_reads`, plant I3).
**No verdict moves**: 923 historical rows carry the old reason and are read by
the attribution's legacy path; new rows declare the branch.

## 6. CL-165 — found by the gate, fixed in the cluster's file

`haircut_sharpe` raised `DeflatedSharpeMisuse` past z ≈ 8.3 (`1 − Φ(z)` rounds
to 0), a type `judge_survivor` does not catch. Fixed with `erfc` and the lower
tail; **every input the old line answered still takes the old line**, pinned
exactly (`test_the_haircut_is_unchanged_wherever_it_used_to_answer`). Latent:
0 occurrences in `data/loop_state/bg_run.log`.

## 7. CL-13 — asked of the REAL judge

CL-13's framing (*"passes real candidates less often than noise"*) compared two
populations; addendum 496 recorded it not reproduced, and addendum 454 found
the real judge non-discriminating (0 of 24 nulls, 0 of 72 planted). The cluster
file `scripts/mc_discrimination.py` still models MinTRL ∧ KC4 only (454: *"The
model was wrong about the judge by the whole distance"*). **Built:** leg J of
`scripts/mc_f02_gates.py` drives `loop_background.judge_survivor` itself,
sandboxed by `loop_sandbox.redirect_loop_paths`, on ONE planted population, and
reports size, power and **per-door discrimination** (each door's fail rate
under the null against under a planted edge) after the fold.

**Measured (grade D, seed 20261008, 48 cells: 8 NULL / 4 DRIFT 0.5 / 4 DRIFT
1.0 / 8 TREND series × `ts_momentum`, `breakout`; artifact
`artifacts/mc_f02_gates.json`; 0 cells raised):** size **0 of 16** null cells
final-pass; power **1 of 32** (one DRIFT 1.0 cell). KC4 alone passes 3/16
nulls, 3/8 DRIFT 0.5, 8/8 DRIFT 1.0, 3/16 TREND. **The fold moved 0
judgements on these worlds.** Per-door fail rate, null → edge:

| door | under null | under edge |
|---|---|---|
| sample_sufficiency | 0.875 | 0.781 |
| parameter_plateau | 0.563 | 0.250 |
| regime_lag (median, still the door) | **0.000** | **0.000** |
| cost_speed_limit | 0.500 | 0.313 |
| kc1_risk_gate | 0.500 | **0.688** |
| kc2_return_floor | 0.563 | **0.656** |
| kc3_fragility | 0.813 | 0.844 |
| drawdown_envelope (retired record) | **0.000** | **0.000** |

Read with its N (16 and 32 cells; a rate's standard error is ~0.08–0.12):
two doors fail NOTHING in either population — the cluster's mechanism,
measured on the real judge rather than inferred from the record; the KC doors
lean the WRONG way (fail edges more than nulls), which is the direction CL-13
named, located at door level and consistent with addendum 454's cause 1 (the
buy-and-hold comparator owns a premium) — **a direction at about one standard
error, not a finding**, and its ruling (454's *"whether a family may be
admitted against a comparator other than buy-and-hold"*) is not this
cluster's. One fixed seed for this slow leg (~1.5 min a cell under load); the
fast legs run both.

## 8. CL-65 — the SESOI tied to capital, derived and wired nowhere

`scripts/derive_cl65_sesoi.py` (artifact `artifacts/derive_cl65_sesoi.json`)
calls the estate's own `evidence_sizing` and `cost_floor_gbp`; capital is
swept because it is an input, not a ruled figure. Selected rows (true
annualised Sharpe below which a real edge is not actionable; daily returns):

| venue (floor) | vol | evidence n | GBP 1k | GBP 10k | GBP 50k |
|---|---|---|---|---|---|
| Kraken (GBP 25) | 30% | 30 | 0.642 | 0.294 | 0.172 |
| Kraken (GBP 25) | 30% | 252 | 0.321 | 0.145 | 0.085 |
| IBKR (GBP 1,815) | 30% | 30 | never | 1.365 | 0.730 |
| IBKR (GBP 1,815) | 30% | 252 | never | 0.684 | 0.367 |

At GBP 1k nothing on IBKR is ever sized: the sized fraction caps at 1.0 and
the notional never reaches the floor. **Owed back to Hussain**; no decision
path reads any of it. Limits: volatility and evidence counts chosen a priori;
the shrink is taken at the true Sharpe's expected t².

## 9. Checked before adopting

Reused holdout: none — the shadow and the census read the dev window only;
the J leg's worlds are synthetic and sandboxed. Hindsight labels: the smoothed
labels are the TRUTH the lag is measured against, by construction, and are
read on the dev window only. Small N per cell: census 80 instruments; J leg
stated per class. Uncounted trials: the shadow uses the registered estimator
config (R-CL-19), registers nothing new; the J leg writes only its own scratch
pool. Cost differences: none — no cost path touched. Settled rulings: R-CL-11
("used again at sizing") kept by the retired record; R-CL-12's F28 dial kept;
R-CL-15 amended only as 622 rules; R-CL-23 restated, not changed. Duplicate
module: none — the stale share was already on `LagMeasurement`; the shadow is
one function beside it; the J leg reuses `plant_strategies`'s generators and
`loop_sandbox`.

## 10. Agreement

**Agreement:** the legs agree on every built change and disagree, usefully, in
two places. They agree that MinTRL below the threshold is a FAIL of the edge
(the paper's definition, the code, and the record once the branch is
declared), that g2 asking KC4's question again only costs power (the DSR paper
read against the estate's KC4, and addendum 621's measured 10 of 23), and that
the drawdown door could not fail (0 of 5,462 measured; true by construction).
**They disagree on the size of the stale share:** the ruling's rough estimate
(0.16–0.29) against the census (median 0.053, 0 of 80 over 0.25) — the shadow
exists for exactly this, and the finding goes to the ruling, not into the
bound. **And on the repair for CL-128:** the literature's natural record (a
Sharpe-against-zero pair) is the one the estate's own retry gate cannot read
safely; the code's constraint wins and the record carries the branch instead.
