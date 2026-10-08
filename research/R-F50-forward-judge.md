# R-F50 — the forward stage's standing judge, and what "edge absent" can honestly mean

**Fault CL-150, cluster `F50-PASS-CANNOT-BE-REVOKED`, folded as `CR-FORWARD-JUDGE`.**
Written 2026-10-08 by the fold session. The ruling is not this note's: CL-150 was
recorded **ALREADY RULED** under T-R7, T-R11 and T-R14 of the ratified testing-loop spec
v3 (addendum 651, Hussain: *"taking your recommendation"*), and *"wiring the dial-based
demote and the T-R14 retire is engineering's"*. This note is the research and
measurement behind HOW it is wired, and it reconciles with an independent diagnosis
written the same afternoon by another session (`research/R-CL150-forward-demote-retire-wiring.md`,
DIAGNOSIS ONLY), which this build read in full and adopted on three points (section 5).

---

## 1. Station 1 — the row's own claims, re-measured (leg 2, measured on our own stores)

Measured 2026-10-08 on this tree.

| Row claim | Measured | Verdict |
|---|---|---|
| `promotion_judge`'s *"only first-party caller [is] a script absent from `daemon_manager.LOOPS`"* | `scripts/t2_live_run.py` IS absent from `LOOPS` — and is RUN every hourly cycle anyway, as a subprocess of `scripts/loop_tester.py` `run_stations` (`t2_live_run.py` beside `t0_parity_run.py` and `t1_paper_run.py`). It imports only `t2_promotion_gate`. `judge_promotion` and `discriminate_decay` have **0** callers | the conclusion holds; the stated route to it does not |
| the decay monitor *"files lessons that no consumer turns into a state change"* | 147 processed rows: **111** `held: no profile`, 35 `bad luck only`, 1 decay (PLACEHOLDER). 1,185 lessons, of which 746 `intake_mismatch` and 426 `data_revision` from other writers | holds |
| the live instance, S-BG-7669 | **has no F28 profile.** 8 of 15 registered strategies have none: every pass judged before 2026-09-18 stored its doors as PASSED/FAILED strings, and `creation_feedback.f28_block` only began persisting dial VALUES then. The spec's documentation contract forbids rebuilding them: *"everything ... is written HERE, at decision time — reconstruction after the fact is not a record"* | **new: T-R7 and T-R14 cannot be asked of CL-150's own instance at all** |
| a forward stage exists to receive a pass | no strategy is at T2: 10 `HOLDING_AT_T1`, 5 `REFUSED` (no cost dial) | the demote that can bite today is T1, which addendum 651 left open |
| — | `running_score_fell` is TRUE today on 4 strategies (S-BG-7669, -7900, -7903, -8878) — **all four profile-less** | the T-R14 case is live, on exactly the strategies that cannot be routed |
| — | fresh bars after each cell's verdict of record: **1–26**; the frozen rules' median holds 4–216 bars, maximum 27–693 | T-R14's fresh window holds 0 complete blocks for every strategy; nothing can be retired on it for months |
| — | every paper equity path: 7–22 steps, stop-out `unmeasured` on all 15 (ruled 30-informative floor) | the R-CL-16 channel is wired and silent |

**R4 routing of one figure that looked wrong.** The registered round trip for CHFSGD read
1.35 bps, against the 11.51 bps spread CLAUDE.md records. Step 2 answered: `testing/cost_dial.py`'s
own docstring — *"`dial_bps` is the RATE round trip (size-invariant components ...)"*, flat and
impact terms *"priced at the STATED notional and carried beside it in `at_notional`"* — and step 3:
the schedule is now `FX_CHFSGD_IBKR_INTERIM_UNMEASURED@2`; 11.51 was version 1's. Not a defect.

## 2. Leg 1 — the graded sources

Read FROM SOURCE by this session's research agent (PDFs fetched and extracted, quoted
with page); anything not so read is marked and shapes nothing.

| Grade | Source | Read | What it settles |
|---|---|---|---|
| A | Lakens 2017, *Equivalence tests: a practical primer*, Social Psychological and Personality Science 8(4) | author's accepted manuscript | *"researchers often incorrectly conclude an effect is absent based a non-significant result ... The TOST procedure can be used to statistically reject the presence of effects large enough to be considered worthwhile"* — ABSENT must be a bound BELOW a smallest effect of interest, never a failure to reject |
| A | Howard, Ramdas, McAuliffe & Sekhon 2021, *Time-uniform, nonparametric, nonasymptotic confidence sequences*, Annals of Statistics 49(2) | arXiv 1810.08240v9 | *"we make no assumptions on the stopping rule used by an experimenter to decide when to end the experiment, or when to act"*; and *"monitored continuously using inferential methods that assume a fixed sample ... inflates Type I error substantially"* — the hourly re-ask needs a time-uniform bound; `containment.uniform_half_width` is this paper's normal-mixture boundary |
| A | Ramdas, Grünwald, Vovk & Shafer 2023, *Game-theoretic statistics and safe anytime-valid inference*, Statistical Science 38(4) | arXiv 2210.01948v2 | *"group sequential methods ... typically require a prespecified final sample size, and a prespecified set of times"* — so alpha-spending does not fit open-ended monitoring |
| A | Lan & DeMets 1983, *Discrete sequential boundaries for clinical trials*, Biometrika 70(3) | course-site copy | spending frees the look times but indexes *"0 < t1 < ... < tK = 1"* — a planned maximum this monitor does not have |
| A | Lo 2002, *The statistics of Sharpe ratios*, Financial Analysts Journal 58(4) | typeset article | *"the annual Sharpe ratio for a hedge fund can be overstated by as much as 65 percent because of the presence of serial correlation"* — the AR(1) inflation in `edge_state` |
| A | Hedegaard & Hodrick 2016, *Estimating the risk-return trade-off with overlapping data inference*, J. Banking & Finance 67 | authors' preprint | overlapping data needs explicit treatment; non-overlapping sampling is valid at a cost in power — the block design |
| A | McLean & Pontiff 2016, *Does academic research destroy stock return predictability?*, J. Finance 71(1) | published version | *"returns are 26% lower out-of-sample and 58% lower post-publication"* and *"We can reject the hypothesis that return predictability disappears entirely"* — edges SHRINK; a SESOI at the holdout figure would retire live edges |
| A | Chen & Zimmermann 2022, *Open source cross-sectional asset pricing*, Critical Finance Review 11(2) — the replication | May 2021 version | *"returns decay post-publication but remain positive"*, and *"the remaining predictability is eliminated by effective bid-ask spreads"* — the economic SESOI is the COST |
| A | Bailey & López de Prado 2015, *Stop-outs under serial correlation and "the triple penance rule"*, J. Risk 18(2) | eScholarship version — **an opposing source** | *"ignoring the effect of serial correlation leads to a gross underestimation of the downside potential ... some hedge funds may be firing more than three times the number of skillful portfolio managers"* |
| A | Kaminski & Lo 2014, *When do stop-loss rules stop losses?*, J. Financial Markets 18 — **the opposing source** | **abstract only**; propositions CITED AND NOT QUOTED | *"under the Random Walk Hypothesis, simple 0/1 stop-loss rules always decrease a strategy's expected return"* |
| A | Basseville & Nikiforov 1993, *Detection of Abrupt Changes*, Prentice Hall | authors' PDF | Siegmund's ARL with b = h + 1.166 confirmed (p.187, Table 5.1: exact 2.0e3, Siegmund 2.07e3 at h=3); ARL presumes a restart after each alarm (p.151) — `calibrate_h`'s formula stands, and its target is not this build's to choose |
| B | — | — | no practitioner source was leaned on |
| C | Emerson, Kittelson & Gillen 2005 (working paper); Jitlal et al. 2011 (conference abstract) | abstracts | conditional-power futility *"killed"* moderate real effects — shapes the rejection of conditional power, decides nothing |

Not read from source, shaping nothing: Page 1954, Siegmund 1985 (formula via Basseville &
Nikiforov), O'Brien & Fleming 1979, Hansen & Hodrick 1980, Newey & West 1987, Schuirmann 1987.

## 3. Leg 3 — the simulation

`scripts/mc_f50_forward_judge.py`, seeds 7 and 11, 400 replications per cell, a held
position switching in and out (median hold 10 bars), the check re-asked at every completed
block over 2,000 bars, SESOI set to the S=0.25 edge itself. Seed 7, first run:

    P(ever ABSENT)         iid     AR(1) 0.3
    genuine S 1.0         0.000      0.000
    genuine S 0.5         0.000      0.000
    genuine S 0.25 (=δ)   0.0025     0.005      size bar alpha + 2se = 0.072
    dead    S 0           0.0225     0.010      REPORTED, gated on nothing
    decayed S -0.5        0.190      0.1025
    decayed S -1.0        0.695      0.385
    PLANT fixed-n bound re-asked        0.280   (RED)
    PLANT per-bar, AR(1) 0.3            0.4325  (RED)

The design measurements that set the module's constants, each on the record in the module:
floor 3 blocks retired a genuine S1 edge 4.3% of the time over 2,000 bars, floors 10/20/30
retired it 0.0% with identical power on S -1 (`MIN_BLOCKS = 10`); on the 14 replayable real
strategies' dev bars, lag-1 autocorrelation of block means fell inside ±0.07 for 13 of 14 at
3x the median hold against three outside ±0.18 at 1x (`BLOCK_MULT = 3`); ignoring dependence
(block 1, AR 0.3) retired a genuine edge 78% of the time in the exploratory run.

The research agent's own simulations (grade E here — they are this session's, D on the
estate's scale) agree in direction: a fixed-n test re-run daily pushed false-retire at the
SESOI from 5% to 37–49% while the Howard sequence held it at or below 3.7%; per-bar overlapping
P&L gave 79.9% false-retire, blocks of 1x the hold 7.9%, 3x 3.9%.

## 4. The decisions, each with its basis

* **ABSENT = the anytime-valid UPPER bound of the frozen rule's gross mean per bar falls below
  the SESOI** (Lakens' form, Howard's bound); PRESENT = the lower bound clears zero; else
  UNDECIDED, which is NEVER passed to `discriminate_decay` as absent.
* **SESOI = the instrument's REGISTERED round-trip rate x the rule's own trades per bar** —
  primary-sourced (`execution/cost_registry.py`), never fitted or chosen; Chen & Zimmermann's
  finding is why the cost is the economic floor. An instrument the registry cannot price has
  no SESOI and reads UNDECIDED. The RATE, not the at-notional total, because the flat minimum
  at the £25 pilot (~625 bps a side) would make every edge "absent" — the same reason
  `cost_dial` separates them. The smaller SESOI is the conservative direction.
* **Fresh data only**: bars after the cell's FIRST judgement (addendum 642's verdict of
  record), with the straddling position purged — addendum 643 (1) forbids reading held-out
  data for a pass.
* **The dial-CUSUM leg is NOT wired.** T-R5 revised ratifies *"h calibrated numerically to a
  chosen in-control run length"* and chooses none; this build first wrote an a-priori 520-day
  run length and WITHDREW it on reading the diagnosis note, which classifies that number as the
  sitting's. The dial-CROSSED leg needs no number: the thresholds are each strategy's own F28
  dials.

Self-resolved readings, PROVISIONAL until Hussain's confirm (addendum 477's delegation):
**`R-F50-1`** a T1 -> T0 demotion lifts only when its lesson is closed (in either closure store)
and the T2 evidence clock restarts at reinstatement — T-R7's *"promote only on the full gate"*,
with T0's own exit already held by the verdict of record; **`R-F50-2`** demotion and retirement
act at the T2 station, and T1 paper keeps stepping (T-R15, T-R2); **`R-F50-3`** the SESOI is
the registered rate cost per bar, above.

## 5. Reconciling with the diagnosis note

The diagnosis (`research/R-CL150-forward-demote-retire-wiring.md`) and this build were written
independently and AGREE on: the routes are uncalled; `forward_feedback.attribute` sends a
falling score with no dial crossed straight to the pre-T-R14 `ROUTE_DECAY` and *"the moment
the retire route is wired to this attribution, the estate retires on a returns-only
reading"* — this build never acts on `ROUTE_DECAY` without the edge check, and its gate plants
exactly that (`--plant-undecided-is-absent`, `--plant-returns-demote`); and at T1 a dial
alarm must not stop paper (T-R15).

Adopted from it, each changing this build: **(i)** no ARL is chosen (above); **(ii)** a
verdict row is written per strategy per data day, `hold` included, through
`telemetry_store.write_verdict`, so the calibration loop has a denominator; **(iii)** the T2
station writes `DEMOTED`, the spelling `monitors.c41` knows.

Where they differ, stated rather than resolved: the diagnosis classes the row PARK FOR THE
SITTING on (a) money and (b) the unchosen ARL. On (b) this build wires nothing that needs the
number. On (a) the wired acts only ever REMOVE a strategy from promotion — the T2 station
refuses, it never places — the fail-closed direction; nothing is at T2 and T2 is gated behind
the Sharia authority. Its own suggested sitting option, *"a ruling that the dial-CROSSED leg
alone is the demote trigger and the CUSUM leg waits for T2 exposure"*, is what is built,
marked provisional.

**Agreement:** the three legs agree on the mechanism and on its limit. The sources (Lakens,
Howard, Ramdas) say ABSENT must be a time-uniform bound below an economic SESOI; our stores
say no strategy has the fresh data for one and eight have no dials to route; the simulation
says the rule holds its false-retire rate at or below 0.005 on genuine edges, separates a
decayed-negative edge (0.385–0.695), and CANNOT tell an exactly-dead edge from noise inside
2,000 bars (0.010–0.023) — which is T-R11's own design measurement, and the opposing sources'
point: a strategy's own P&L carries little information about whether it died. **They disagree
on one thing, recorded:** the first-written anti-vacuity bar of 0.5 at AR(1) 0.3 was not met
(0.385); the gate keeps 0.5 where it was met and the AR claim is separation above the size bar.

## 5b. CL-162 — the lesson that said "retire" on a falling score

Logged the same afternoon by the diagnosis note's author into this cluster. `attribute`
follows the spec's earlier `failure_attribution` table and routes *"none crossed, score
fell"* to `ROUTE_DECAY` (*"genuine edge decay — retire"*). Station 1 for it found one
consumer the row does not name: `prospecting/boundary_learning.decayed_instruments` counts
every open lesson on `ROUTE_DECAY` as a DECAYED INSTRUMENT, so a returns-only reading was
already feeding the fabric's odds. Fixed without touching `attribute` or its pinned
behaviour: `decay_monitor` files the router's route verbatim as `router_route` and the ruled
response, `ROUTE_T_R14`, as `response_route`; the judge files a `ROUTE_DECAY` lesson only when
it retires on an ABSENT edge check. On today's stores the change moves nothing: the one open
lesson on `ROUTE_DECAY` is a PLACEHOLDER (measured, `data/forward/lessons.jsonl`).

## 6. What this build left open, each with its owner

1. **8 strategies are unjudgeable by T-R7 and T-R14** — no F28 profile, and the spec forbids
   reconstruction. Only the stop-out channel watches them. Hussain's if a re-recording route is
   wanted; engineering's to log.
2. **An exactly-dead edge is not detectable on its own P&L inside years** — the research agent's
   E-grade proposal (pool fresh evidence across instruments or use a signal-level statistic) is
   worth pre-registering as an experiment; not built.
3. **`monitors.c41` does not know `RETIRED`**, a ruled verdict — a CHECK repair, its own act
   under R3, not taken here. It cannot fire until a retirement exists.
4. **The dial-CUSUM leg** waits on an in-control run length — the sitting's.
5. **BH-ISUS-001** reads UNDECIDED (buy-and-hold completes no trade) on the SPY proxy that fault
   CL-164 says has no basis.
