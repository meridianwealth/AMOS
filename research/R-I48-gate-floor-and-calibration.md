# R-I48 — Does the allocator need a floor, and are the gates "too strict"?

*Research, break tests and simulation, 2026-10-05, on two claims made in
session: (1) Hussain — "that's what the gates are for in creation; if a
strategy passes the gates it is good, so the allocator needs no floor; the
gates are what we should be ratcheting, neither too strict nor too lenient";
(2) this session — "the harness shows the gates are shut: 0 of 36 real edges
pass." Both claims are tested here against graded sources, the estate's own
records, and a simulation; where either has a gap, the gap is the finding.*

## 1. The questions, made precise

- **Q1.** Is a floor on forward edge at the allocator a second gate (R-002's
  shape), or something else?
- **Q2.** Is "0 of 36 planted real edges pass" a miscalibrated gate, or a
  mis-specified measurement?
- **Q3.** What does "neither too strict nor too lenient" mean mechanically,
  and what measures it today?

## 2. Sources, graded

| Grade | Source | What it contributes |
|---|---|---|
| A | MacLean, Thorp & Ziemba (eds.), *The Kelly Capital Growth Investment Criterion*, World Scientific 2011; Thorp 2006 | the growth-optimal fraction is f* = μ/σ² for a single bet: **non-positive expected edge ⇒ f* ≤ 0 ⇒ no position**. A refusal at edge ≤ 0 is the sizing arithmetic, not a threshold anyone sets |
| A | Bailey & López de Prado, *The Sharpe Ratio Efficient Frontier*, J. Risk 2012 | MinTRL: the track length at which an observed Sharpe is significant at confidence α against a benchmark — gate 1's first door, already the estate's (`research/deflated_sharpe.py`, derived as PSR's exact inverse) |
| A | Harvey, Liu & Zhu, *…and the Cross-Section of Expected Returns*, RFS 2016; Harvey & Liu, *False (and Missed) Discoveries in Financial Economics*, J. Finance 2020 | the DUAL objective — minimise false strategies without missing true ones — and the t ≥ 3.0 hurdle under multiple testing. A gate is judged on both error rates, never on one |
| A | Arnott, Harvey & Markowitz 2019 (conclusion) | *"the goal is not to eliminate all false positives. Indeed, that is easy — just reject every single strategy."* The exact failure a power of 0.00 describes |
| A | Bishop & Dilger, *Checking for Race Conditions in File Accesses*, Computing Systems 1996 (time-of-check-to-time-of-use) | a verdict taken at the gate is a fact about THEN; an act taken later on that verdict is unsafe where the fact can change in between. Forward edge changes between a T2 pass and a later allocation |
| A | ANSI/ISA-18.2 / IEC 62682 (alarm management) — already the basis of H45 (`health/gate_measurement.py`, ratified addendum 222) | detection and setpoint CHANGE are separate acts; a gate that self-loosens on observed outcomes is data snooping by construction (White 2000, Hansen 2005). Calibration is a ruled act with evidence, never an automatic one |
| D | `data/plants/verdicts_20260930.jsonl` joined to `truth_20260930.json`; `data/plants/verdicts_20261004.jsonl` (this estate, measured below) | the per-door, per-class table; the harness crash |
| D | `scripts/mc_gate_power_ceiling.py` (this note, §5) | the power arithmetically available to the first door at 3,300 bars |
| E | the harness's planted strengths (`scripts/plant_strategies.py`: DRIFT 0.25/0.5/1.0; TREND perfect-follower 1.0) | chosen a priori by the harness author; tested here, not assumed |

## 3. Break tests on claim (1) — "the gates are the floor, so no allocator floor"

**B1 — the Kelly arithmetic.** `allocate` fills a VACANT slot with the
best score, where score = E × W × D ÷ F and E is forward edge. With E < 0 the
score is negative, and the loop still picks the maximum (`scheduler.py`,
the greedy fill: `if best_score is None or s > best_score`). Grade-A says
f* ≤ 0 at E ≤ 0: the slot should hold NOTHING rather than the least-negative
candidate. **This is not a second gate** — it is the sizing rule the
allocator already claims to apply ("live slots by evidence") stopping at
zero. The claim's gap: a floor at zero is arithmetic, not a threshold; a
floor ABOVE zero would be a second gate. Hussain's instinct is right about
the second and silent on the first.

**B2 — time of check, time of use.** The T2 gate is passed once; `allocate`
runs on later triggers (`slot_freed`, `eligibility_change`, `pin`) and
re-reads nothing about edge except what the caller puts in `Candidate.edge`
and `Candidate.eligible`. Between the two, `evidence_sizing` may have moved a
strategy's lower 95% bound below zero (the T2 record of 2026-10-04 carries
`edge_lower_95 = -0.0018` on S-BG-0238 beside a positive mean). The gate's
verdict is about THEN. **The gap:** "passed the gates" is not a standing
fact; the allocator must read the CURRENT evidence block, and the estate
already defines what counts as edge there — **ARCH-06 §43 G6-2: the lower
95% bound on realised net Sharpe over a pre-registered window**. Eligibility
derived from G6-2 at decision time is ruled, not new.

**B3 — the duplicate-gate hazard, taken seriously.** A floor set by the
allocator's author (say "edge ≥ 0.1") WOULD be R-002's shape: two owners of
"what is good enough", drifting apart. The resolution that survives all
three tests: **no number at the allocator; eligibility is derived from the
evidence block by the ruled G6-2 definition (lower bound > 0, status not
NO_EVIDENCE), and a caller's `eligible=True` is overridden where the block
says otherwise.** One owner (the evidence block), one definition (§43),
read at the moment of use.

## 4. Break tests on claim (2) — "the gates are shut: 0 of 36 real edges pass"

**B4 — route the reading (R4 step 5: the store that records what happened).**
The 0.00 is from seed 20260930 (the newest sound run). Joining its 96 honest
verdicts to the sealed truth, per door and per class:

| door | NULL fail | DRIFT fail | TREND fail | reading |
|---|---|---|---|---|
| sample_sufficiency (MinTRL) | 24/24 | 27/36 | 20/24 | binding everywhere |
| kc3_fragility | 17/24 | **34/36** | 17/24 | fails real edge MORE than noise |
| kc1_risk_gate (vs buy-and-hold) | 16/24 | **32/36** | 12/24 | same |
| kc2_return_floor (vs buy-and-hold) | 17/24 | **29/36** | 14/24 | same |
| cost_speed_limit | 17/24 | 11/36 | 11/24 | discriminates the right way |
| parameter_plateau | 14/24 | 8/36 | 13/24 | discriminates the right way |
| drawdown_envelope | 0 (18 cannot) | 0 (10 cannot) | 0 (14 cannot) | never fails; often cannot evaluate |
| regime_lag | 0/24 | 0/36 | 0/24 | **dead — passes every cell** |

**B5 — the DRIFT class tests buy-and-hold, not the strategy.** The harness
author wrote it: DRIFT is *"a premium a long holder owns"*. KC1 and KC2 are
measured AGAINST buy-and-hold of the same instrument (addendum 130: "any
better than buy-and-hold"). On a pure-drift path buy-and-hold is the
optimum, so a timing family that is in the market part of the time MUST
earn less than the comparator — KC1/KC2 failing 32/36 and 29/36 is the doors
being right about the strategy, not strict. **The harness's power line
("best DRIFT pass rate 0.00 against H2's 0.80") reports the wrong class as
power.** The class a timing family is FOR is TREND, and there KC1 passes
half the cells.

**B6 — H2's power is owed "at MinTRL lengths" (v10 master, `planted_truth`,
verbatim: "power: planted edges recovered at H2 rates at MinTRL lengths").**
The planted strengths against the ruled MinTRL at 95% confidence, with the
estate's own module:

| planted Sharpe (annualised) | MinTRL in daily bars | development bars available |
|---|---|---|
| 0.25 | 10,911 | 3,300 |
| 0.5 | 2,730 | 3,300 |
| 0.8 | 1,068 | 3,300 |
| 1.0 | 684 | 3,300 |

DRIFT 0.25 cannot be certified in 3,300 bars by ANY honest rule; DRIFT 0.5
only if the strategy captures essentially all of it. The harness demands
power where the spec says none is owed. **The claim's gap: "0 of 36 pass"
reads as a shut gate; two thirds of those 36 are edges the ruled arithmetic
says are not yet distinguishable from nothing at this sample size.**

**B7 — the harness itself broke, silently.** Seed 20261004 (the first fresh
weekly run) RAISED `FileNotFoundError: …bg_regime_dials.json` on **192 of
192 cells**. `newest_complete_seed` saw both trap kinds and would have
tallied it; over all-RAISED rows the door tally is EMPTY, so `HC.plants.doors`
would have read GREEN — "every door came out more than one way" — on a
crashed harness. Fixed in this act: `HC.plants.harness` names a run that
judged nothing (ERROR) and the readings fall back to the newest SOUND seed,
by name. The dials dependency is `scripts/loop_background.py`'s (the
creation track's file, in flight); the harness scratch root does not carry
it. Routed, not touched.

## 5. The simulation — `scripts/mc_gate_power_ceiling.py`

Seed 20261005, 300 worlds × 3,300 bars per cell; a strategy in the market a
fraction c of bars; the first door applies the ruled MinTRL at 95% with
observed skew and kurtosis.

| capture c | SR 0 (false pass) | 0.25 | 0.5 | 1.0 | 1.5 | 2.0 |
|---|---|---|---|---|---|---|
| 1.0 | **0.050** | 0.23 | 0.57 | 0.98 | 1.00 | 1.00 |
| 0.5 | **0.030** | 0.16 | 0.33 | 0.82 | 0.98 | 1.00 |

False pass on NULL sits at the 5% a 95%-confidence rule allows: **the first
door is calibrated**, not strict. The smallest planted Sharpe at which H2's
0.80 is reachable is **1.0 annualised at full capture, and 1.0 at half
capture only just** — so TREND's "perfect follower earns 1.0" leaves a real
follower (c ≈ 0.5, captured SR ≈ 0.5) at power ≈ 0.33 by arithmetic alone,
before any other door. Plants: a door that ignores MinTRL false-passes
~50% of NULL → RED; a length-blind door passes everything → RED; both seen.

## 6. What survives, and what does not

**Claim (1) survives in its conclusion and not in its reasoning.** No
threshold belongs at the allocator (B3) — but "passed the gates" is a
verdict about THEN (B2), and the arithmetic already refuses edge ≤ 0 (B1).
The build that follows: the allocator derives eligibility from the CURRENT
evidence block by §43 G6-2 — the one ruled definition — and overrides a
caller's flag. Zero numbers introduced.

**Claim (2) does not survive.** The 0.00 is a mis-specified measurement
three ways: the power class is one buy-and-hold owns (B5); the planted
strengths are below what the ruled arithmetic can certify at this length
(B6); the fresh run that would have refreshed it crashed on every cell and
the checker would have read it GREEN (B7). What IS a gate finding, from the
same table: `regime_lag` is dead (passes 84 of 84), `drawdown_envelope`
never fails and cannot evaluate 42 of 84, and `kc3_fragility` fails planted
edge more often than planted noise on every class — a door that
anti-discriminates is a door to understand before it is a door to move.

**Claim (3), the method, survives and gets its instrument.** "Neither too
strict nor too lenient" is Harvey–Liu's dual objective; it is measured by
the two error rates per door on planted worlds whose truth a door is FOR,
at lengths where the spec owes power. Today's harness measures the right
rates on the wrong classes at the wrong lengths. The repair is to the
INSTRUMENT (§46.3's route: the harness's class design and the power line's
reading), with its own evidence and ruling — never in the same act as a
door change (ISA-18.2; H45).

## 7. Agreement between the legs

**Agreement:** the three legs agree. The literature (A) says a non-positive
edge sizes to zero by arithmetic, a verdict is about its moment, and a gate
is judged on both error rates at the lengths significance needs; the
estate's own record (D) shows the KC doors failing the class buy-and-hold
owns, MinTRL binding on edges below what 3,300 bars can certify, one dead
door and one anti-discriminating door; the simulation (D) shows the first
door false-passing exactly its 5% and reaching 0.80 power only from Sharpe
1.0 captured. **Where they disagree, the finding:** the harness's power
line and the spec's H2 disagree about WHERE power is owed — the line reads
DRIFT at 3,300 bars, the spec says "at MinTRL lengths" — and that
disagreement, not a loose or tight threshold, is why the gates read as shut.

*Dated correction, 2026-10-05 (append; found by `research/R-I49-power-line.md`
§8 test 5):* §5's sentence "leaves a real follower (c ≈ 0.5, captured SR ≈
0.5) at power ≈ 0.33" read the wrong column. In this simulation `c` is time
in the market, so the captured Sharpe is S·√c: at S = 1.0 and c = 0.5 the
table above reads **0.82**, which the analytic formula reproduces; 0.33 is
the S = 0.5 column. The conclusion it was used for (weak plants are not
certifiable at the first door at 3,300 bars) rests on the 0.25 and 0.5
columns and stands; the sentence does not.
