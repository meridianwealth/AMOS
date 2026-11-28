# R-CL486 — the forward replay of an aux-fed rule: the inputs the judge registered, and the params it scoped

*Session A3, worktree wt-A3, 2026-11-11. Cluster F125-FORWARD-AUX-REPLAY, row CL-486.*

## 1. Route (R4, in order)

**The claim, with its file and quote.** `adaptive_apex/testing/t0_parity.py`
`_rule_signals`: *"fn = rs.SINGLE[family] ... pos = fn(series, i, params, pos)"*,
with no `register_aux` anywhere under `adaptive_apex/testing/`, against
`adaptive_apex/research/family_scope.py` `register_sweep_series`: *"Once per
sweep: the live VIX, the cached leader, and the low-volatility panels for every
grid window, into the rules' auxiliary store"*, and `scripts/loop_background.py`
`_f04_gate`: *"rs.register_aux(f"vol.{sym}", st["ctx"].volume(sym))"* then
*"fs.apply_grid(rs, family, scope.params)"*.

1. **Our own cached data.** Measured on this tree (§7): the judge's positions
   and the forward's positions differ on real cells. Step 1 answered: the
   defect claim SURVIVES, and is larger than the row states.
2. **The failing thing's own docstring.** `_rule_signals`: *"via the SAME
   registered family rules the spec was judged with (wired, not duplicated —
   R-002)"*. The rule is the same; its INPUTS are not. The docstring claims
   parity it does not deliver for these families.
3. **Provenance and its scope.** `averaged_position.forward_params`: *"every
   other strategy runs exactly what it always ran — the family's cited grid
   point"*, `return rs.GRIDS[family][1]`. Its scope predates F04 (2026-10-13):
   the cited grid point of an F04 family is the LIBRARY's unscoped candidate,
   `{"ticker": "SPY"}` for `volume_spike`, `{"ticker": ""}` for
   `low_vol_rank`, `{"leader": "BTC-USD"}` for `lead_lag`. The judge never runs
   that point: `apply_grid` merges the cell's scope first.
4. **Who consumes the value.** `t0_parity.run_parity` (T0), `t1_paper.step_paper`
   and its delayed twin (T1), `held_book.replay_daily_returns`,
   `forward_edge_check.check`, `holder_restatement`. All reach `_rule_signals`.
5. **The store that records what happened.** `data/tester/registry.jsonl` holds
   49 strategies, none of an F04 family; `data/loop_state/bg_passes.jsonl`
   holds no aux-fed pass. LATENT, as the row says.
6. **The ledger.** CL-11 and CL-23 (ruled 2026-10-12, addendum 665) scope the
   families; F04's fold (addendum 694) registers the inputs at the judge.
   Nothing rules the forward side. No disposition exists for CL-486.
7. **External research** — §3.

Clause (c) is not engaged: no declared gap is offered for a value here.

## 2. Check what exists

`tools/capability_inventory.py --check` on `register_aux` (only
`scripts/run_specifications.py`), `forward_params` (`testing/averaged_position.py`,
`scripts/t0_parity_run.py`), `scoped_candidate` (`research/family_scope.py`),
`aux store` and `judged_params` (none). Present and REUSED: `ScopeContext`
(`volume`, `leader_series`, `low_vol_n`), `live_vix`, `pass_equities`,
`scoped_candidate`, `STALE_DAYS`, `prospecting/universe_files.load_universe`
(the same merge the loop performs by hand), `screening_stage.read_register`,
`asset_access.Blocked`'s BLOCKED vocabulary in both runners. Absent: any
function that says, for a FROZEN strategy, which inputs its rule reads and
whether they are present. **Nothing is duplicated:** the scope's injected
params move into one pure function the gate and the forward both call.

## 3. Sources, graded

| Grade | Source | What it says, and what it is used for |
|---|---|---|
| A | Breck, E., Polyzotis, N., Roy, S., Whang, S. E. and Zinkevich, M. (2019), "Data Validation for Machine Learning", *Proceedings of SysML (MLSys) 2019* (read from the paper's PDF) | *"Several factors contribute to this issue but the most common is different code paths used for generation of training and serving data."* *"Feature skew occurs when a particular feature for an example assumes different values in training versus at serving time. This can happen, for instance, when a developer adds or removes a feature from the training-data code path but inadvertently forgets to do the same to the serving path."* This is CL-486 exactly: the judge's path gained the registration in F04 and the forward's did not. Used for the design: ONE function owns what the rule reads, called from both paths |
| A | Sculley, D. et al. (2015), "Hidden Technical Debt in Machine Learning Systems", *NeurIPS 28* (read from the paper's PDF) | *"some input signals are unstable, meaning that they qualitatively or quantitatively change behavior over time"*, and pipeline jungles *"evolve organically, as new signals are identified and new information sources added incrementally"*. Used for treating every aux input as an unstable dependency whose freshness is checked at the point of use, not assumed |
| A | Breck et al. (2019), the same paper, on **time travel** — **THE SOURCE THAT ARGUES THE OTHER WAY** | *"This happens when the feature value is determined by querying a non-static source of data ... if the training data is generated by querying the same database then it is likely that the click count for each impression will appear higher compared to the serving data."* Recomputing an input from a live source at a later time can change its PAST values. It argues against the naive form of this fix for the low-volatility ranking, whose peer set is a live, non-static source |
| A | Brown, S. J., Goetzmann, W. N., Ibbotson, R. G. and Ross, S. A. (1992), "Survivorship Bias in Performance Studies", *Review of Financial Studies* 5(4), 553–580 (read from the abstract at RePEc; CITED AND NOT QUOTED beyond it) | A sample truncated to today's survivors makes volatility and returns look predictable. Shapes, with the time-travel passage, the decision that a ranking rebuilt from TODAY's peer set is point-in-time only for dates after it is built, and that a change to past membership must be NAMED, never absorbed |
| B | Zinkevich, M., "Rules of Machine Learning: Best Practices for ML Engineering" (Google developer guide; Google sells cloud ML platforms) — CITED AND NOT QUOTED | Log serving features and compare them with training. Shapes nothing beyond what Breck et al. (A) already carry; T0's recorded signal per data date is this estate's serving log |

## 4. Differential

* **G1 — the inputs are missing.** The forward registers nothing, so a rule
  reading `vix` or `lvrank.*` holds flat. Separating evidence: the measured
  flat runs of `vrp_timing` (0 bars in) and `low_vol_rank`.
* **G2 — the params are wrong.** The forward runs the library's unscoped
  candidate, so a rule reads the WRONG series, not none. Separating evidence:
  `volume_spike` on ADBE.US is NOT flat in the forward (310 bars in) and still
  differs from the judge on 872 bars, because it reads `vol.SPY`, a current
  column of the ETF volume file.
* **G3 — a stale input is read as a quiet market.** With G1 and G2 fixed, an
  input whose producer stops leaves the rule holding its last reading or flat;
  T1 then records a QUIET period, CL-480's indistinguishable-state shape.
* **G4 — an input restated between judgement and replay.** The low-volatility
  peer set is rebuilt from the live universe and screen; a peer that enters or
  leaves rewrites past membership.

All four are present. G1 alone (the row's own reading) would leave G2 open and
the build would turn the plant green on `vrp_timing` while `volume_spike`
traded SPY's volume in paper.

## 5. The gap, named (R3), and the pre-registration

**What is missing:** a forward-side owner of a frozen strategy's cell context —
the params the scope injected and the auxiliary series the rule reads — and a
refusal when an input is absent or stale. **What the system does today in its
absence:** it replays an F04 family at the library's candidate with the inputs
`load_aux` happens to hold, so two of the four families hold flat, one reads
another instrument's volume, and one reproduces by accident.

**What the mechanism does that the check does not require:** it also covers
`aux_trend` and `aux_extreme` (file-fed, not named by the row) under the same
freshness refusal; it scopes the params of every F04 family the forward could
admit, including the intraday, programme and range families whose `symbol` and
`interval` the scope injects; it keeps the gate and the forward on one function
so a later scope edit cannot split them; and it re-registers and recomputes
once if a concurrent aux-file refresh drops a registered series mid-replay.

Pre-registered before measuring the fix: on every real aux-fed cell of §7 the
fixed forward reproduces the judge's positions on every bar (zero differing
bars), and the gate's plants each go RED.

## 6. Classification (the drill's step 6)

Not money, not a venue order, not the universe or compliance, no §51/§46.3
amendment, no append-only rewrite, no external send. **No new number in a
decision path:** the freshness refusal reuses `family_scope.STALE_DAYS` (7,
chosen a priori and recorded there). Three self-resolved provisionals,
R-CL486-1..3 (§9), go to amos-assistant.

## 7. Measured on this tree

Measured 2026-11-11 on the live stores (judge path = `ScopeContext` +
`register_sweep_series` + the per-cell volume + the scoped candidate; forward
path = `forward_params` + `_rule_signals`), real daily series from `data/cache`:

| Cell | Bars | Differ | In (forward) | In (judge) |
|---|---|---|---|---|
| volume_spike ADBE.US | 9,031 | 872 | 310 | 610 |
| volume_spike NVDA.US | 6,742 | 408 | 80 | 330 |
| volume_spike UL.US | 9,031 | 920 | 264 | 802 |
| lead_lag DOGE-USD.CC | 4,461 | 0 | 1,831 | 1,831 |
| lead_lag ETH-USD.CC | 3,862 | 0 | 1,617 | 1,617 |
| vrp_timing SPUS.US | 1,481 | 1,273 | 0 | 1,273 |
| vrp_timing HLAL.US | 1,590 | 1,392 | 0 | 1,392 |
| low_vol_rank AAPL.US (58 PASS peers) | 9,031 | 7 | 0 | 7 |

`lead_lag` reproduces only because the library's leader column, `px.BTC-USD`,
has had a producer since F14 and is current; the row's "hold flat" was true of
it before 2026-10-19 and is not now. The after-fix measurement is §11.

## 8. The simulation leg

`scripts/mc_cl486_forward_aux_replay.py` — planted worlds with known aux
series, run through the shipped judge path and the shipped forward path.
Invariants and plants are in the gate's own `R24`; results in §11.

## 9. Break test before adopting

* **Reused holdout:** none — the forward replays no holdout.
* **Hindsight labels:** the low-volatility membership is causal by
  construction (`low_vol_membership` uses returns up to the date). The PEER
  SET is today's (§3, time travel; BGIR 1992). For the dates T1 trades, after
  admission, today's peers are the point-in-time set; a change to an earlier
  date's membership surfaces as T0's `DEFECT_DATA_REVISION` with the flipped
  date, not as a silent rewrite. **R-CL486-2** records this.
* **Small N per cell:** not applicable; positions, not a statistic.
* **Uncounted trials:** none; no strategy is selected or re-judged.
* **Cost differences:** none; costs are untouched.
* **A settled ruling it re-opens:** CL-11 and CL-23's scopes are read through
  the same function, unchanged; R-CL490-1's whole-window verdict is unchanged;
  CL-348's station path is untouched (a station's members carry the judged
  params already).
* **An existing module it duplicates:** none — §2.

What broke and was fixed: the first form refused nothing on a stale input and
replayed flat; the T1 runner does not catch an exception from `_step`, so a
raise inside `_rule_signals` would have stopped every strategy's paper step.
The refusal is therefore a BLOCKED leg in both runners, read before the step
(**R-CL486-3**), with `_rule_signals` itself raising only for a series it could
not keep registered.

**R-CL486-1** (provisional): the forward reconstructs a frozen F04 strategy's
params from its (family, instrument, interval) through `family_scope.cell_params`,
the function the scope itself uses.

## 10. Pre-mortem

Assume this failed in a month. (a) A peer entered the PASS set and every
`low_vol_rank` holder read DEFECT_DATA_REVISION on old dates; that is the
intended naming, and T0's lesson carries the date. (b) The cross-asset loop
stopped and every `vrp_timing` leg went BLOCKED for a week; correct, and
visible as BLOCKED in the exposure record, never QUIET. (c) A future scope edit
changed the injected params in the gate only; prevented, because both read
`cell_params`. (d) The creation loop's aux producer rewrote a file mid-replay
and the store dropped a registered series; the forward re-registers once and
otherwise raises a ParityDefect naming the series.

## 11. Results

**Measured on this tree after the fix** (the same eight real cells as §7, the
same live stores): every cell reads **0 differing bars**, as pre-registered —
volume_spike ADBE.US 610 in on both paths, NVDA.US 330, UL.US 802; vrp_timing
SPUS.US 1,273, HLAL.US 1,392; low_vol_rank AAPL.US 7; lead_lag unchanged.

**The station, which is what the loop judges** (`loop_background.JUDGED_OBJECT
= "station"`). Before the fix, on real cells, the forward REFUSED three of the
four families' stations (`StationUnreproducible`: the judged members carry
`ticker=ADBE.US`, `leader=BTC-USD.CC`, `ticker=AAPL.US`, which the unscoped
grid never reproduces) and replayed `vrp_timing` SPUS.US flat on 1,441 of 1,481
bars. After it, all four stations reproduce the judge's averaged position on
every bar (volume_spike 6 members, vrp_timing 4, low_vol_rank 2, lead_lag 6;
0 bars differ), and the input block reads None on every one. **The same
refusal held for every symbol-scoped family the forward could admit**
(`intraday_momentum`, `opex_week`, `nr7_close`, `abnormal_drop`): each judged
station was refused at HEAD and each point candidate carried no `symbol`. They
read no aux series. They fail through the same missing cell context, so the
fix covers them, and `tests/test_cl486_forward_aux_replay.py` pins all four.

**The simulation** (`scripts/mc_cl486_forward_aux_replay.py`, artifacts under
the cl486_forward_aux_replay folder in `artifacts/`): GREEN on 3 fixed seeds x 40 worlds
and on a fresh seed (20261111) x 40 worlds. I1–I5 are clean on all 160 worlds.
All four plants are RED on their own invariants: unscoped I1+I2, no-register
I1+I2, silent-stale I3, leak I4. Two identical runs give byte-identical output.

**Three of the gate's own checks were false and were found by running it.**
(i) The first I4 compared a prefix run with a full run; a one-bar-ahead
membership shows only on the prefix's last bar, so the leak plant could not
fire. I4 now perturbs the FUTURE (a jump after each of the last eight month
turns) and asks that no decision at or before the turn moves. (ii) The planted
cell named `PLANT.US` was out of `vrp_timing`'s scope, because the scope admits
the three ruled indices only; the world now plants under `SPUS.US`.
(iii) The first full run read RED on I5 alone: in 12 of 120 fixed-seed worlds
the ranked instrument never ranked in the bottom quintile. The generator, not
the code, was at fault, and its volatility was moved under the lowest peer.

**Plants run on HEAD's code** (the test file copied out and run against the
main tree at 8dc7cfa0): 17 of 18 nodes fail. The one that passes is the
`lead_lag` point, which reproduces by accident at HEAD, as §7 measured. It is
the GREEN twin: the same path, healthy before and after.

## 12. Reconciliation

The CODE runs the judge with scoped params and registered inputs and the
forward with neither. The VAULT rules the scope (CL-11, CL-23) and says nothing
about the forward, because F04's fold was a creation-side fold and the forward
predated the families — an UNBUILT intent, not a stale document: R-002's
"wired, not duplicated" promise was made before F04 gave the rules inputs. The
RESEARCH (Breck et al.) names this as the most common skew and prescribes one
code path; it also warns (time travel) that a shared path over a live source
can rewrite the past, which is why the restatement is named rather than
prevented. The row itself was half right: two of four rules hold flat; one
trades another instrument's volume; one reproduces by accident.

**Agreement:** the three legs agree that the forward must read the same params and the same inputs as the judge through one owner; the measurement shows the two paths differing on 7 to 1,392 bars per real cell today, and the simulation reproduces the judge bar for bar once both read `cell_params` and `rule_inputs`. They DISAGREE on one point that is carried rather than closed: the research says a live, non-static source (the PASS peer set) can rewrite past inputs, so the forward reproduces the judge exactly only while the peer set is unchanged, and a change is named by T0 as a data revision.
