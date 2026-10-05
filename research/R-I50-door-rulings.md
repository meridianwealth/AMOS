# R-I50 — The three door rulings the fault log asks (CL-02, CL-03, CL-65), researched to the point a ruling can be made on evidence

*Research, break tests and simulation, 2026-10-05. Register row I50 points at
three fault-log rows that each ask Hussain a ruling. Under delegation
("solve any rulings you may need on your own with proper research") this note
takes each as far as evidence goes and states, for each, what is a ruling and
what is not. No door is moved here: detection and setpoint change are
separate acts (ISA-18.2 / IEC 62682; H45, ratified addendum 222).*

## 1. The three questions, verbatim from the log

- **CL-02** `drawdown_envelope` cannot fail — *"which half a gate consumes.
  R-CL-16 forbids a chosen ceiling; candidate: `closed_form_loss`."*
- **CL-03** `regime_lag` gates on the one statistic that cannot fail —
  *"which statistic gates."*
- **CL-65** measured discrimination — *"the cost ratio and the SESOI are the
  two numbers every hurdle derives from."*

## 2. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Bailey & López de Prado, *Drawdown-Based Stop-Outs and the Triple Penance Rule*, J. Risk 2015 (2014 wp) | MaxQL and the penance time are STOP-OUT quantities — when to stop a running strategy — derived from its own moments; the paper's object is live risk, not admission |
| A | Hamilton 1989; Guidolin & Timmermann 2007 (regime switching, filtered vs smoothed probabilities) | a filtered (real-time) label lags the smoothed truth by construction; the cost of lag to a trader is the fraction of positions held on a stale state — a SHARE, not a quantile of delay |
| A | Lakens, Scheel & Isager, *Equivalence Testing for Psychological Research*, AMPPS 2018 | the SESOI is the smallest effect that would change a decision; power is defined against it, and it is a judgement about consequences, never derived from the data being tested |
| A | Harvey & Liu, *False (and Missed) Discoveries in Financial Economics*, J. Finance 2020 | both error rates, jointly; the hurdle depends on the cost of each error |
| B | Carver, *Systematic Trading* (2015) — the "speed limit", costs ≤ one third of expected pre-cost Sharpe; self-published practitioner, selling the book | shapes the cost-ratio question; the estate already rules it may shape, not stand in (`robustness_gate.py`'s cost door docstring) |
| D | this estate: the log's measurement for CL-02 (value == threshold on 936 of 1,021 rows carrying both, 91.7%); `data/forward/regime_lag_dial.json` (median 0.0, mean 0.19–0.38, worst 8–22, unresolved 48–81 of ~275 per instrument); the plant record of 20260930 (R-I48 §4) | what the doors actually do |
| D | `scripts/mc_regime_lag_statistic.py` (this note, §4) | which lag statistic discriminates |
| E | the SESOI and cost-ratio figures proposed in §5 | pre-register; Hussain's to set |

## 3. CL-02 — `drawdown_envelope`

**What the door is.** `door_passes` tests `resampled_p95 <= min(binding_loss, hard_floor)` where
`binding_loss = max(closed_form, bootstrap_p95)` and `resampled_p95` IS the
bootstrap p95 — so without a `hard_floor` the test is `x <= max(a, x)`: true
by construction. The judge never supplies `hard_floor` (no caller passes it).
R-CL-11 made the resampled drawdown a gate-1 door "and at sizing"; R-CL-19 made
the limit worse-of; together they make the gate tautological and the stop-out
correct. The limit is already used where it belongs: `testing/stopout_distance.py`
and `testing/risk_switches.py` read it live.

**Break test B1 — the log's candidate, `closed_form_loss`.** A gate
`bootstrap_p95 <= closed_form` compares two estimates of the same quantile: it
fails exactly when the trades' own tails are fatter than an AR(1) with
Gaussian innovations predicts — which real returns almost always are (excess
kurtosis). Measured: the bootstrap was the worse on 91.7% of judged rows, so
this gate would fail ~92% of strategies for the model's known deficiency, not
for risk. It is a model-misfit test wearing a risk door's name. **Refuted as
a gate.**

**Break test B2 — the ruled hard floor.** R-CL-16 names "broker margin" as the
floor, "a fact, not a rule". Under R-CL-21 the mandate is *no borrowed
exposure*: an unlevered spot book has no margin call, so the fact is 1.0 and
the floor never binds. By the rulings' own terms this door has nothing to
reject for this estate's book.

**What is a ruling.** Two honest resolutions, both §51/§46.3 amendments to
R-CL-15, both Hussain's:
(a) **retire `drawdown_envelope` as a gate-1 door** (seven doors), keeping the
calculated limit as the live stop-out it already is — the reading the
evidence supports; or
(b) **give the gate a floor that is a fact for THIS book** — the ruled
capital-at-risk fraction the kill switch acts on, if one exists as a ruled
figure (none found: `risk_switches.py` derisks by distance to the calculated
stop-out, not by a fixed fraction). Absent such a figure, (b) needs a number
and is therefore a ruling, not a derivation.
A third form is offered as **E**: fail when the triple-penance recovery time
(`time_under_water_limit_bars`) exceeds the forward-evidence window the
estate can observe — a strategy whose own model says recovery takes longer
than the paper book will watch cannot be falsified by forward evidence inside
the window. No number of ours, but the window's length is unruled.

**Recommendation to Hussain:** (a).

## 4. CL-03 — `regime_lag`

**What the door is.** `median caught lag < median hold`. The dial's author
chose the median so that a miss would not be averaged into one number, and
reported `unresolved`, `worst`, `transitions` beside it — but only the median
reaches the door. On the live dial the median is 0.0 on every class while 17–29%
of transitions are never caught and the worst lag is 8–22 bars.

**Simulation — `scripts/mc_regime_lag_statistic.py`** (seed 20261005; 1,620
worlds over mean regime length D ∈ {40,120,250}, mean lag L ∈ {0,2,8,20},
miss probability m ∈ {0,0.1,0.3}, hold H ∈ {5,10,30}). The oracle is the DAMAGE
lag does: the share of held bars on a stale label minus the same share under a
perfect detector on the same truth; HARMFUL above 0.25 (a priori, stated).
Candidates all compared to the same hold H:

| statistic vs H | hit on HARMFUL | quiet on HARMLESS |
|---|---|---|
| median (the door today) | 0.27 | 0.87 |
| p90 | 0.58 | 0.65 |
| mean of caught | 0.39 | 0.81 |
| expected, misses at regime length | 0.94 | 0.61 |
| miss rate ≤ 0.10 | 0.995 | 0.48 |

Plant: a statistic reading 0.0 everywhere fails no harmful world → RED, seen.

**Finding.** No lag quantile compared to the hold discriminates: the hold is
the wrong comparator. A missed 250-bar regime against a 5-bar hold is a huge
lag and a small damage; the quantity that carries the harm is the **stale
share** — (Σ caught lags + Σ missed regime lengths) / bars — which the dial
can compute from what it already records. Its bound is a number. **CL-03's
ruling is therefore not "which statistic" (the stale share, derived) but "what
stale share is tolerable" — proposed 0.25 as E, the oracle's own figure,
pre-registered, Hussain's to set.** The dial's author's reasoning survives:
misses are not averaged into a delay; they are counted as the bars they cost.

**What is engineering (no ruling):** `measure_lag` can return the stale
share beside the median today, the loop can persist it (`loop_background.py`,
the creation track's), and the door can READ it once the bound is ruled.

## 5. CL-65 — the cost ratio and the SESOI

**Why they are rulings.** Lakens 2018 (A): the SESOI is a judgement about what
effect would change a decision, never derivable from the sample. Harvey–Liu
2020 (A): the hurdle depends on the relative cost of a false and a missed
discovery — an owner's trade-off.

**What research can hand over (E, pre-registered proposals with their
derivation path):**
- **SESOI in net Sharpe:** the smallest net edge at which the paper book
  would size the strategy above the ruled floor — i.e. the edge at which
  `evidence_sizing`'s shrunk Kelly fraction clears the budget floor
  (`budget_estimator`: GBP 1,815 at 5.51 bps, addendum 324) at the ruled
  quarter-Kelly. Below it a true edge is not actionable at this capital, so
  missing it costs nothing; above it a miss is a missed discovery. Derivable
  once capital and the floor are fixed; the figure moves with capital, so it
  is re-ruled, not frozen.
- **Cost ratio:** Carver's one-third (B) shapes the question; the estate's
  measured toll-gate figures (`item10.cost_sensitivity`: crypto toll half-cost
  69 bps) are the D-grade evidence. Proposal: the ratio of modelled round-trip
  cost to the SESOI's gross-equivalent edge, bounded so that net SESOI stays
  positive — which reduces the "two numbers" to one once the SESOI is set.

## 6. Checked before adopting (the protocol's list)

No reused holdout (the MC is synthetic; the measurements are the live record);
no hindsight labels (the MC's detector is causal by construction; the live
dial compares filtered to smoothed as §35 requires); N per cell: 15 worlds ×
108 cells, stated; no uncounted trial; no cost change; **settled rulings
touched: R-CL-15/16/19 — named, and nothing here changes them; the
recommendation is an amendment through §51, Hussain's**; no duplicate module
(the stale share is a new return field of `measure_lag`, not a second
measurer).

## 7. Agreement

**Agreement:** the three legs agree on each door. CL-02: the literature says
MaxQL is a stop-out quantity, the record shows the gate tautological and the
candidate fix failing 92% for the model's deficiency, and no simulation is
owed because the arithmetic decides — retire the door as a gate. CL-03: the
literature says lag's cost is a share of positions, the record shows the
median at 0.0 with a fifth of transitions never caught, and the simulation
shows no lag quantile against the hold discriminates while the stale share
is the damage itself. CL-65: the literature says both figures are judgements;
the record supplies the derivation path. **Where they disagree, the finding:**
the fault log framed CL-03 as "which statistic" and the simulation says the
answer is "which BOUND on a different quantity" — the question in the log
was one step short.
