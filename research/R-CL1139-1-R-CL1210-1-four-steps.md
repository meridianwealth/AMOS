# R-CL1139-1 and R-CL1210-1 — the four steps behind F193 hand 4's two readings

Session A9, worktree wt-A9, 2026-12-21. F193-GATE-MEASUREMENT-UNCALLED, rows CL-1139 and CL-1210. The
drill note is `research/R-F193-CL1139-CL1210-trigger-and-h71.md`.


**Simulation leg:** scripts/mc_f193_trigger_and_h71.py (pre-registered in section 4 before it exists)

The two readings, as questions:
- **R-CL1139-1:** which judged rows R-F08-2's re-open trigger (*"It re-opens if the own-grid KC4 pass
  rate rises above 0.22"*, addendum 708) reads, and how "rises above" is read. The row's second question,
  whether R-F08-2 is re-opened NOW, is a kept kind (a settled ruling it re-opens): it is asked, never
  self-resolved, and nothing here decides it.
- **R-CL1210-1:** how H71's two axes and ten classes are read from the records the estate keeps: (a) the
  class of each creation refusal, (b) when a decision is correct under point-in-time information, (c)
  when an outcome is good or adverse.

The consumers are the two nightly receipts the build adds (`scripts/run_health_checker.py`); both are
information and decide nothing.

## 1. Step 1 — break EVERY option alone, on our stores

**The stores.** The live tree, read-only, 2026-12-21, at d11b17df:
- `data/loop_state/bg_failures.jsonl` + `bg_passes.jsonl`: 7,217 judged rows;
- `data/tester/telemetry.jsonl`: the forward judge's period and verdict rows.

**Method.** Derived from data by `research/cl1139/measure_step1.py` and `research/cl1210/measure_step1.py`,
committed with this step, outputs beside them (`.out.txt`). Each reads the shipped functions where one
exists (`cross_rule_door.own_grid_pass_rate`). Rates carry a cell-clustered (instrument, interval)
one-sided 95% lower bound; Wilson intervals are in the outputs.

### 1.1 R-CL1139-1 — the population

**P1 — all judged rows ever (the code's input if wired as it stands).** 7,013 rows, rate 0.195, lower
bound 0.179: not met.
- BROKEN BY DILUTION. 5,474 of the rows were judged before the GATE existed and never change. For the
  cumulative rate to pass 0.22 with the GATE-era rows at 0.242, the GATE era needs
  N with (997 + 0.242 N) / (5,474 + N) > 0.22, so N > 9,400 rows. At the GATE era's pace (1,535 rows over
  the 68 days since 2026-10-13, about 23 a day) that is about 410 days. A real rise is invisible for
  over a year.

**P2 — rows the GATE acted on (`kc4_cross_rule.policy == "GATE"` on the row).** 1,535 rows, rate 0.242,
lower bound 0.2204: met, on the point and, by 0.0004, on the bound.
- It reads the population the policy's cost falls on, which is what the trigger guards.
- BROKEN, PARTLY, BY COMPOSITION (P2 with S0 below). The rise is carried by families that did not exist
  at the ruling: rsi2_trend 202 rows at 0.485, opex_week 128 at 0.336. At the ruling era's family mix the
  GATE-era rate is 0.217 (families present in both eras only).
- It dilutes too, more slowly: in a year the GATE era is itself a frozen cumulative mass.

**P3 — a trailing window of all rows.** 30 days: 283 rows, 0.223 (bound 0.176); 60 days: 1,504, 0.243
(bound 0.222); 90 days: 3,389, 0.226 (bound 0.207).
- BROKEN BY CHOICE: the verdict depends on the window (point met in all three; bound met only at 60
  days), and a window length is a new number nobody ruled. At 30 days the n is small enough that the
  point flips with a single batch (the last 7 days: 42 rows at 0.524).

**P4 — the ruling's own population (rows before the GATE's first row).** 5,474 rows, 0.182.
- BROKEN: it is frozen. It can never rise, so the trigger could never fire.

### 1.2 R-CL1139-1 — "rises above"

**C1 — the point estimate above 0.22 (the ruling's words read literally).**
- On P2 it is met by 0.022 with a clustered standard error of 0.013, under two standard errors.
- BROKEN UNDER REPEATED LOOKS: read nightly, a point rule on a rate whose truth sits at 0.22 is met on
  about half the nights by noise alone; at a truth of 0.21 it still fires on a sizeable minority while n
  is in the low thousands.

**C2 — the one-sided 95% lower bound above 0.22.**
- On P2 it is met by 0.0004.
- BROKEN AS A READING OF THE WORDS: "rises above 0.22" names no interval; a bound adds a confidence level
  the ruling did not state, and delays the trigger by about two standard errors. It is also met now, so
  on today's rows C1 and C2 agree on P2 and do not separate.

### 1.3 R-CL1139-1 — composition

**S0 — the raw rate.** It moves when the creation loop adds families, whatever their base rate.
**S1 — the rate standardised to the ruling-era family mix.** 0.217 on P2: not met.
- BROKEN AS THE DECIDING READING: new families can carry a genuinely higher base rate of edges, which is
  exactly what the trigger is for (the 0.22 is the simulated rate at a 5% base rate of true edges,
  `artifacts/breaktest_provisionals_2026-10-14/f08/calib_pi.txt`). Deciding on S1 would hide that rise.
- A finding beside it, from the same calibration file: the own-grid rate at pi 0 is 0.175-0.177 and at
  pi 0.05 is 0.174 (sr 0.5) or 0.217 (sr 1.0). The rate identifies the base rate only jointly with the
  Sharpe of the true edges. That is a property of the ratified threshold, stated and not changed (R3).

### 1.4 R-CL1210-1 (a) — the class of a creation refusal

7,160 refusals by first refusing door (judge order): sample_sufficiency 6,744; kc1_risk_gate 196;
parameter_plateau 84; cost_speed_limit 69; kc3_fragility 41; own-grid KC4 17; kc2_return_floor 4;
cross-rule 2; G4 2; CANNOT_EVALUATE 1.

**K1 — sample_sufficiency → `edge_insufficient_after_costs`.** Of the 6,744: 1,640 have no finite MinTRL
(no positive net Sharpe to establish), 362 have ten years or more of history and still fall short, 1,588
have under ten years, 3,154 carry no door record (written before door values were recorded).
- BROKEN for the short-history part: a refusal on 300 bars is as much "not enough data" as "no edge".

**K2 — sample_sufficiency → `unobservable`.**
- BROKEN for the 1,640 with no positive Sharpe and the 362 with ten years: their history was observed;
  the edge was not there.

**K3 — split by the door's own record, with no new number:** no finite MinTRL (no positive net Sharpe to
establish) → `edge_insufficient_after_costs`; a finite MinTRL the history falls short of → `unobservable`
(MinTRL is by construction the track record needed to observe the edge at the door's confidence); no door
record → `unobservable`, its basis "no door values on the row".
- Breaks on the 362 with ten years or more and a finite MinTRL: their edge is so small that no history
  would show it, which reads more like absent edge than unobservable. The ten years is only this step's
  probe, not a proposed threshold.
- Breaks where the row carries no door values (3,154): it cannot tell the two apart and says so.

The other doors carry no such split: kc1_risk_gate and G4 → `risk_limited`; cost_speed_limit and
kc2_return_floor → `edge_insufficient_after_costs`; parameter_plateau, regime_lag, kc3_fragility, own-grid
KC4 and cross-rule → `correctly_rejected` (a robustness or selection door refused under its ruled rule);
CANNOT_EVALUATE → `unobservable`.
- **The Sharia veto does not reach the judge**: screen notes on judged rows are PASS-*, RESEARCH-ONLY
  (§8 Group B, 278) or UNREVIEWED (169). No judged refusal is a veto, so none is `ineligible` here; the
  veto's own no-trades are outside these stores and are named as not read.

### 1.5 R-CL1210-1 (b) — correct under point-in-time information

**Q1 — the recorded door states follow from their own recorded value, threshold and comparison.**
8,757 agree, 0 disagree, 20,588 unreadable.
- BROKEN AS A LUCK DETECTOR: it finds nothing on today's rows, and the unreadable two thirds cannot be
  judged at all. It checks the record's arithmetic, not the decision.

**Q2 — a decision to trade is correct under PIT when a creation pass of record exists, judged on or
before the strategy's first forward period.** 48 of 49 paper strategies carry one; BH-ISUS-001 carries
none (hand-placed, before the creation judge).
- Breaks where the pass of record predates a door that is ruled now: the PIT reading must read the
  rules in force THEN (the row is the record of then; H71 forbids hindsight), so this is the correct
  direction, not a break. It breaks on a strategy whose pass row was rewritten; none is.

**Q3 — Q2 and Q1 together.** Q1 adds nothing on today's rows (0 disagreements).

### 1.6 R-CL1210-1 (c) — good or adverse outcome

The forward judge's `running_score` is the forward Sharpe with its own IID standard error.

**O-a — the sign.** 21 good, 28 adverse.
- BROKEN BY NOISE: on 60 returns the standard error is about 1.0, so the sign is close to a coin. Luck
  "found" by the sign would be mostly noise (M-R1: never score early).

**O-b — its own 95% interval (section 43 G6-2's 95%, cited):** GOOD where the lower bound is above 0,
ADVERSE where the upper bound is below 0, UNDETERMINED otherwise, with no quadrant given.
- 48 UNDETERMINED, 1 ADVERSE today. Honest, and nearly silent: it breaks as a source of findings until
  forward depth grows.

**O-c — the forward judge's verdict (hold, demote).** 2,761 hold, 1 demote.
- BROKEN: a hold is the judge's decision, not an outcome.

### 1.7 Step-1 summary (no recommendation yet; that is step 3)

- R-CL1139-1: P1 and P4 cannot fire in any useful time; P3 needs a window nobody ruled; P2 reads the
  policy's own rows and is met today, mostly through new families (S1 0.217). C1 and C2 agree on P2
  today.
- R-CL1210-1: K3 is the only refusal reading that tells short history from absent edge where the row
  carries the door; Q2 is the only PIT reading that can find a decision taken outside the gates; O-b is
  the only outcome reading that does not report noise as luck, and it is nearly silent today.
- The refusals' outcome axis has no store (`data/health/forward_follow` absent, R-CL880-1 pending).

## 2. Step 2 — the sources, fetched, quoted from full text, and graded

Fetched 2026-12-21 by a research leg; quotes are as the fetch returned them. Where only an abstract or a
summary page was read, the source is marked NOT USED and no figure here rests on it. Cameron & Miller is
quoted from the full-text read already on record (`research/R-CL1199-sizer-floor-unit-four-steps.md`,
fetched 2026-12-14 from https://cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf).

| Grade | Source | Read | Bears on |
|---|---|---|---|
| A | Cameron & Miller (2015), "A Practitioner's Guide to Cluster-Robust Inference", J. Human Resources 50(2), https://cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf | full text (on record) | C2: a clustered bound on 722 cells |
| A | Keiding & Clayton (2014), "Standardization and Control for Confounding in Observational Studies: A Historical Perspective", Statistical Science 29(4), https://ar5iv.labs.arxiv.org/html/1503.02853 | full text, partial | S0 / S1 |
| B | Xie, Zou, Xie & Veeravalli, "Sequential (Quickest) Change Detection: Classical Results and New Directions", arXiv:2104.04186 (review preprint; sells nothing) | full text, partial | C1 vs C2: the other way |
| B | Johari, Pekelis & Walsh, "Always Valid Inference", arXiv:1512.04922 (authors built Optimizely's stats engine: sells A/B testing) | full text, partial | C1: repeated looks |
| B | Chang, Atanasov, Patil, Mellers & Tetlock (2017), "Accountability and adaptive performance under uncertainty", Judgment and Decision Making 12(6), https://www.cambridge.org/core/product/A16B2380B817354B0F39A392BFD1FD5C/core-reader (peer-reviewed, one study, no replication found; sells nothing) | full text, partial | R-CL1210-1: the other way |
| — | Lan & DeMets (1983), Biometrika 70(3): abstract only, NOT USED | abstract | — |
| — | Aiyer et al. (2023), Int. Rev. Social Psychology 36, replication of Baron & Hershey (1988): abstract only, NOT USED | abstract | — |
| — | Lakkaraju et al. (2017), "The Selective Labels Problem", KDD: a summary page only, NOT USED | summary | — |
| — | Armitage, McPherson & Rowe (1969); Page (1954); Baron & Hershey (1988); Fischhoff (1975); Howard (1988): not read, NOT USED | — | — |

**Quotes.**
- Cameron & Miller §VI.A, reporting CGM 2008: a nominal 5% test *"had rejection rates of .068, .081,
  .118, and .208 for G equal to, respectively, 30, 20, 10 and 5."* §VI: *"One should at a minimum use
  T(G − 1) critical values"*.
- Keiding & Clayton: *"Standardization typically reweights the stratum-specific rates so that exposure
  categories become comparable."*
- Xie et al.: *"A larger threshold incurs fewer false alarms but leads to a larger detection delay, and
  vice versa."*
- Johari et al.: *"these inferences are wholly unreliable if users endogenously choose samples sizes by
  continuously monitoring their tests"*.
- Chang et al.: *"Holding forecasters accountable to outcomes ("getting it right") boosted forecasting
  accuracy beyond holding them accountable for process"*.

### What the full texts change against step 1

- **C2 is well-founded on our n, not on a small one.** Cameron & Miller's few-cluster distortion is at G
  of 30 or fewer; P2 has 722 cells, so the clustered bound is honest there. It would not be on a 7-day
  window (35 cells). This removes P3's short windows further.
- **C1 vs C2 is a trade, not a correction** (Xie et al., the other way): a bound buys fewer false
  triggers with a longer delay. Neither reading is "the right one" by the literature; the ruling's
  words pick the point. Johari et al. say what the point costs under nightly looks: its error is not the
  nominal one. That is a reason to print the bound beside the point, not to replace the point.
- **S1 is a description, not a decision** (Keiding & Clayton): standardisation makes two populations
  comparable on a chosen structure; it says nothing about which population a rule should govern. It
  belongs beside the raw rate as the composition part of the rise.
- **R-CL1210-1, the other way** (Chang et al.): outcome accountability measured better than process
  accountability in a forecasting tournament. H71 is ratified and keeps both axes; the source argues for
  not letting the decision axis excuse outcomes, which O-b already respects by giving no quadrant where
  the outcome is undetermined and by keeping WRONG_DECISION_ADVERSE_OUTCOME on the ordinary route.
- **No source compares P1, P2 and P3 head to head.** The dilution arithmetic in 1.1 is our own (grade D),
  not a sourced claim.

## 3. Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

### 3.1 Refinements considered

- **P2 read from the row, not from a date.** The GATE era is defined by each row's own
  `kc4_cross_rule.policy == "GATE"`, so a revert to RECORD stops the population growing without anyone
  editing a date, and a row judged under RECORD is never counted as the GATE's.
- **The other readings printed beside, never deciding.** The receipt carries P1 (cumulative), S1 (the
  GATE-era rate at the ruling-era family mix) and C2 (the cell-clustered one-sided 95% lower bound, with
  t(G − 1) as Cameron & Miller ask) next to the deciding P2/C1 figure, and says in words which of them
  agree. A reader sees a composition-carried crossing as one.
- **No window.** P3 is dropped: every window length is an unruled number, and the short ones are below
  Cameron & Miller's cluster counts.
- **Refusal classes: K3 plus the fixed door table** of 1.4, an unknown door named and counted, never
  classed.
- **PIT: Q2,** with Q1's arithmetic check reported as a count (it costs nothing and would catch a
  rewritten record).
- **Outcome: O-b,** with UNDETERMINED a stated state, no quadrant given there; the refusals' outcome
  axis UNMEASURED with its store named (`data/health/forward_follow`, R-CL880-1).

### 3.2 The recommendation, each with its reason

**R-CL1139-1 (PROVISIONAL, built):** the trigger reads **the rows the GATE decided (P2), by the point
estimate (C1)**, nightly, as `HC.creation.f08_2_reopen`, born in SHADOW; AMBER when met, GREEN when not,
the other three readings printed beside it.
- Reason: P2 is the only population that both can move and carries the policy's cost; C1 is the
  ruling's own words, and the literature (Xie et al.) makes C1 vs C2 a trade of delay for false
  triggers that the ruling, not this build, chose. Printing C2 and S1 meets the repeated-looks and
  composition findings without re-reading the threshold.
- It never touches `CROSS_RULE_POLICY` or `REOPEN_OWN_GRID_PASS_RATE`.

**The kept kind, ASKED and not built:** on today's rows the condition is MET on P2 (0.242; bound
0.2204, above by 0.0004) and NOT met at the ruling-era family mix (0.217) nor cumulatively (0.195).
Whether R-F08-2 is re-opened now is Hussain's, through amos-assistant.

**R-CL1210-1 (PROVISIONAL, built):** one nightly `H71` receipt over the existing stores, no new store:
- every judged refusal classed by K3 and the door table, counted per class, correct no-trades
  (`correctly_rejected`) kept as an evidence count;
- every forward paper strategy classified on both axes: PIT by Q2, outcome by O-b; a quadrant only where
  the outcome is GOOD or ADVERSE;
- AMBER on any WRONG_DECISION_GOOD_OUTCOME (luck is a finding, H71's words); GREEN otherwise; born in
  SHADOW.
- Reason: each of K3, Q2 and O-b is the only option in step 1 that does not report noise or a missing
  record as a classification; Chang et al.'s caution is met by keeping the adverse quadrants on the
  ordinary route and never excusing an outcome.

### 3.3 What step 4 must be able to overturn

- That the P2/C1 receipt fires on a planted base-rate rise inside the GATE-era rows and not on a planted
  composition-only rise without printing S1 below 0.22 beside it.
- That the H71 receipt flags a planted lucky decision (no pass of record, outcome GOOD by O-b), does not
  flag a planted noisy one (interval spans 0), and classes every planted refusal by its door.

## 4. Step 4a — pre-registration (committed before the gate script and before any code)

Committed at a HEAD where neither the gate `scripts/mc_f193_trigger_and_h71.py` nor any of the code
below exists. The gate lands next, alone; the build after it; the scored results last, citing this
commit.

**The code under test (names fixed now).**
- `adaptive_apex/research/cross_rule_door.py`: `reopen_reading(rows) -> dict` with keys `deciding`
  (P2/C1: `rows`, `passed`, `rate`, `met`), `cumulative` (P1), `bound` (C2: one-sided 95% lower bound,
  cell-clustered, t(G − 1)), `standardised` (S1: the GATE-era family rates at the pre-GATE family mix,
  families present in both), `skipped` (rows without `kc4_pass`), `agree` (words). The GATE era is a row
  whose `kc4_cross_rule.policy == "GATE"`. `own_grid_pass_rate` is unchanged.
- `adaptive_apex/health/decision_quality.py`: `refusal_class(row) -> (class | None, door, basis)`;
  `pit_correct(first_period, pass_row) -> (bool, basis)`; `outcome_state(score, se) -> "GOOD" |
  "ADVERSE" | "UNDETERMINED"`; `census(judged_rows, telemetry_rows) -> dict`.
- Receipts (born in shadow): `HC.creation.f08_2_reopen` and `H71`, built by functions the build names;
  the gate reads the two functions above and `census`, not the receipts.

**Arm T — the trigger, synthetic judged rows.** Each world draws ~1,500 GATE-era rows over 600 cells
and ~5,000 pre-GATE rows over 4 old families, plus 200 rows with policy RECORD. Three world kinds, a
third of the worlds each:
- `rise`: every family's GATE-era rate drawn in [0.26, 0.32];
- `composition`: old families at their pre-GATE rates (drawn in [0.15, 0.20]), plus one new family
  with 40% of the GATE-era rows at a rate in [0.45, 0.55];
- `null`: every family's GATE-era rate in [0.15, 0.20].
Invariants:
- **T1 DECIDING:** `deciding.met` equals (recomputed P2 point rate > 0.22) in every world, and the RECORD
  rows are never in `deciding.rows`.
- **T2 COMPOSITION SHOWN:** in `composition` worlds `standardised` < 0.22 in at least 95% of worlds; in
  `rise` worlds `standardised` > 0.22 in at least 95%.
- **T3 BOUND:** `bound` ≤ `deciding.rate` in every world, and in `null` worlds `bound` > 0.22 in at most
  5% of worlds.
Plants: `--plant-all-rows` (deciding reads every row with `kc4_pass`): T1 RED. `--plant-raw-as-standard`
(`standardised` returns the raw GATE-era rate): T2 RED.

**Arm H — H71, synthetic stores.** Each world writes judged refusals with a planted first door (the
table of section 1.4, plus one unknown door), passes of record, and forward period rows for 40
strategies with a planted (pass-of-record date, score, se):
- **H1 LUCK:** a strategy with no pass of record, or a pass judged AFTER its first forward period, and
  score − 1.96 se > 0, is WRONG_DECISION_GOOD_OUTCOME in every world, and the census names it as a
  finding; one whose interval spans 0 is given no quadrant and no finding.
- **H2 CLASSES:** every refusal is classed by its planted door per section 1.4 / K3; the unknown door is
  counted under its name and given no class; `correctly_rejected` refusals are counted as evidence.
- **H3 HINDSIGHT:** a pass of record judged after the first forward period never makes the decision
  correct under PIT.
Plants: `--plant-sign-outcome` (outcome by the sign of the score): H1 RED (noise flagged as luck).
`--plant-any-pass` (PIT ignores the pass's date): H3 RED.

**Seeds and verdict.** Fixed seeds 7 and 11, fresh seed the run day as an integer; 300 worlds per arm.
GREEN iff T1-T3 and H1-H3 hold on every seed; each plant must turn its own invariant RED. The record is
written through `gate_report.write_record` under `artifacts/mc_f193_trigger_and_h71/`.

**Predictions.** On the pre-build code: the gate exits with the functions absent (RED by construction,
recorded as such). After the build: GREEN on 7, 11 and the fresh seed; each plant RED on its own
invariant. If T2 fails in `rise` worlds, the S1 reading is wrong and the recommendation of 3.2 is
re-opened, not the threshold.

## 5. Step 4c — results, against the pre-registration 4309d456

**Gate:** `scripts/mc_f193_trigger_and_h71.py`, committed alone at e04fcb6f after the pre-registration and
unedited since. On the pre-build code it printed `RED: the code under test is absent` (exit 1), as
predicted.

**The code scored.** The build, in this tree's working copy before its commit: `cross_rule_door.py`
sha256 58d17003b229eb5e…, `decision_quality.py` sha256 3b44b336f6a335b8…. The build commit carries
these bytes (checked at that commit). Disclosed: before the scored runs, the gate ran once at 30 worlds
on seed 7 and once per plant at 30 worlds, unscored and unrecorded, to see it run; nothing was changed
after them.

**Records** (`artifacts/mc_f193_trigger_and_h71/`, through `gate_report.write_record`), 300 worlds each:

| Run | Verdict | Failing invariants | composition S1 < 0.22 | rise S1 > 0.22 | null bound > 0.22 |
|---|---|---|---|---|---|
| seed 7 | GREEN | none | 100 / 100 | 100 / 100 | 0 / 100 |
| seed 11 | GREEN | none | 100 / 100 | 100 / 100 | 0 / 100 |
| fresh seed 20261221 | GREEN | none | 100 / 100 | 100 / 100 | 0 / 100 |
| `--plant-all-rows` | RED | T1, T2 | 100 / 100 | 59 / 100 | 0 / 100 |
| `--plant-raw-as-standard` | RED | T2 | 0 / 100 | 100 / 100 | 0 / 100 |
| `--plant-sign-outcome` | RED | H1 | — | — | — |
| `--plant-any-pass` | RED | H1, H3 | — | — | — |

Every plant turned its own invariant RED. Two turned a second one too, and both are explained by the
plant: reading every row dilutes the GATE-era families, so S1 moves (T2); and a hindsight pass made
"correct" moves that strategy's quadrant (H1).

**Predictions against outcomes.** All as predicted. No prediction missed.

**What it does not show.** The worlds are synthetic. They test that the readings are the readings named,
not that 0.22 identifies a 5% base rate: section 1.3's finding (the rate identifies the base rate only
jointly with the edges' Sharpe) stands, and is reported, not changed.

**The live reading, 2026-12-21, through the built receipts on the live tree's stores:**
- `HC.creation.f08_2_reopen` would read AMBER (shadow: SKIPPED): MET at 0.2417 (371 of 1,535) on the
  rows the GATE decided; the bound 0.2204 agrees; the cumulative 0.1954 and the pre-GATE-mix 0.2168
  differ, so the rise is carried by the GATE era's family mix.
- `H71` GREEN: 7,160 refusals classed (unobservable 5,104, edge_insufficient_after_costs 1,713,
  risk_limited 198, correctly_rejected 144); one door not in the table, `drawdown_envelope` (1 row),
  named and unclassed; 49 forward strategies: 48 UNDETERMINED, 1 CORRECT_DECISION_ADVERSE_OUTCOME; one
  decided outside the gates (BH-ISUS-001); no luck finding.

**Both readings stay PROVISIONAL** (R-CL1139-1, R-CL1210-1), to amos-assistant. The kept kind, whether
R-F08-2 is re-opened now, is ASKED with the live reading above.

**Agreement:** the three legs AGREE that the ruling's statistic must be read on a population that can
move and that the rise today is a composition rise (code: the built reading; research: Keiding &
Clayton's standardisation as description; our store: 0.242 raw, 0.217 at the pre-GATE mix). They
DISAGREE on whether a point or a bound should decide (Xie et al.: a trade); the ruling's words decide,
and both are printed.

*Dated note, 2026-12-21 (session A9, after the results, before the build commit):* the results' "The
code scored" paragraph says the build commit carries the scored bytes. That is no longer exact for
`cross_rule_door.py`: a focused run found that `tests/test_cl219_cross_rule_kc4.py` pins the word
PROVISIONAL out of that file, so one docstring phrase was reworded (sha256 58d17003… → baf0d091…;
`decision_quality.py` unchanged at 3b44b336…). No logic moved. Checked by re-running the gate on the
final bytes on seeds 7, 11 and 20261221 at 300 worlds: each output is identical to its scored record.
The R1 and V1 checker records (spend under addendum 1809) are committed with this note: R1 read all
five sources as SUMMARY-ONLY or UNFETCHABLE (no quote contradicted); V1 found no claim WRONG.
*Dated note, 2026-12-22 (addendum 1833, Hussain: "can we make sure if you need access to literature you ask instead of reading abstracts"; FIX_DRILL 33009f51; session A9, hand F28):* every external source below was re-read against FULL TEXT, downloaded raw and extracted locally (pypdf / HTML strip), cited by URL and sha256 prefix. A source counts only on its full text. Result: all five USED sources are now read in full, and every quote the note rests on is in the full text. Cameron & Miller 2015, author's Feb 2015 version (`a2d6ef5622b5`): the rejection rates ".068, .081, .118, and .208" are on p.24, and "T(G-1) critical values" is on p.23. Keiding & Clayton 2014, arXiv:1503.02853 (`a9a4198fa6a2`): the quote is on p.1. The clause "says nothing about which population a rule should govern" is THIS NOTE'S INFERENCE, not the text's. Xie et al., arXiv:2104.04186 (`48da34058eba`): on p.4. Johari, Pekelis & Walsh, arXiv:1512.04922 (`5c2d29ac4846`): on p.1. Chang et al. 2017, JDM 12(6), Cambridge open access (`ea78f477549e`): on p.1 (journal p.610). The R1 checker's SUMMARY-ONLY reading of these five is superseded by this full read. Nothing the note recommends moves. Lan & DeMets 1983 stays NOT USED (paywalled, requested of Hussain). Lakkaraju et al. 2017 is now read in full (`ccc62a45799c`, cs.stanford.edu/~jure/pubs/contraction-kdd17.pdf). It stays NOT USED here because this note rests nothing on it. Aiyer et al. 2023 and the unread row stay NOT USED.

*Dated note, 2026-12-22 (A9; full text supplied by Hussain through amos-assistant, read locally, PDF not committed):*
**Lan & DeMets (1983), Biometrika 70(3):659-663**, `OneDrive\READING LIST FOR EDGE\Statistical and
sequential\70-3-659.pdf` (sha256 `2b7c2e3dda29`), 5 pages via pypdf, read in full. Its NOT USED mark is lifted.
What it says: *"it is widely recognized that when statistical data analyses are performed repeatedly, some
adjustment has to be made to maintain the probability of type I error at a specified level"*. It proposes a
spending function *"a*(t), which characterizes the rate at which the error level a is spent"*, so that a boundary
*"does not depend on the future decision times or the total number of decision times."* **What it moves (a
reading, not the recommendation):** R-CL1139-1 reads R-F08-2's 0.22 re-open trigger EVERY NIGHT. That is a
repeated look at one threshold, and by this source an unadjusted nightly re-read raises the chance of a false
"MET" above the level a single read carries. The trigger is a ruled point-estimate comparison (addendum 708),
not a test at a stated level, so nothing here re-opens it. But the MET reading asked of Hussain (0.2417 on the
GATE-decided rows) should be read as one of many nightly looks, not as a single test. Flagged to amos-assistant;
no figure or option of this note changes.
