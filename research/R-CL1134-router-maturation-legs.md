# R-CL1134 — the return router's maturation: both legs recorded, a reachable rule, and a reader (F283 / CL-1134, CL-1401, CL-1137, session A13)

Four steps, PROVISIONAL R-CL1134-1. Handed by amos-assistant 2026-12-11 ("NEXT HAND AFTER CLEAR:
F283-ROUTER-MATURATION-UNREACHABLE, rows CL-1134, CL-1137, CL-1401"; Hussain: "learning loop is already
there in the design just the way its been built was wrong and restrictive"). Evidence: A6's fabric
contract, `research/R-FABRIC-CONTRACT-2026-12-10.md` section 4.1 (Q13) and section 5.2 (c).

## 1. Step 1 — route, what exists, the gap, every option broken on our stores (session A13, 2026-12-11)

**Four-step: step 1 of 4**

**The claims.**
- CL-1134: maturation "63 paper periods AND >= 30 fills, chosen a priori, UNRULED" is unreachable.
- CL-1401: no store records either maturation leg; the router stubs both with the maturation date.
- CL-1137: `router_credits.jsonl` has no reader, so a credit would change no decision.

**Route (R4).**
- **Step 2, the failing thing's own docstring.** `adaptive_apex/prospecting/boundary_learning.py` (P1):
  "Maturation = 63 distinct paper periods AND >= 30 filled trades (the g3 seam's horizon and T-R3's
  floor), chosen a priori, UNRULED: the spec's "max(triple-penance horizon, family MinTRL forward
  count)" has no store carrying either leg, so both legs are set to the maturation date and the basis
  says so." The module names its own rule as a stand-in for the design's.
  `adaptive_apex/prospecting/return_router.py`: "The two dates are supplied by the caller from the
  testing loop's own records (R-CL-16 owns triple-penance; R-CL-15/18 own MinTRL); this module does not
  recompute them — no fourth copy."
- **Step 3, the provenance and its scope.** The design, `amos_edge_prospecting_v4.yaml` line 211
  (`return_router.what`): "Maturation = max(triple-penance horizon, family MinTRL forward count);
  credits are shrunk, phase-boundary, anti-chasing." The same rule is M-R1 in
  `amos_health_checker_v10.yaml` (`tester_scoring.maturation`): "a verdict is scored only after
  max(triple-penance horizon, family MinTRL forward count) — never early (M-R1, preserved verbatim)".
  The triple-penance rule is R-CL-16, `amos_creation_loop_v21.yaml` line 238: "time under water > 3x the
  time to accumulate the quantile loss at 95% => falsified, not unlucky".
- **Step 6, the ledger / the record.** R2 check before any ask: Hussain answered Q13 "yes" on
  2026-12-10 (`research/R-FABRIC-CONTRACT-2026-12-10.md` section 4.1): "C-L1: maturation stays
  max(triple-penance horizon, family MinTRL forward count). While either leg is unrecorded the strategy
  gives NO credit and the row says why, never a zero (R4 clause c)." **The RULE is ruled.** CL-1134's
  ruling cell ("its definition is an owner ruling") is answered for the rule; what no record fixes is
  how each LEG is figured (which Sharpe the family MinTRL is taken at, which record the triple-penance
  horizon is read from, and what a falsified strategy does). Those are R-CL1134-1, below. The 63/30
  proxy is not the design's and Q13 does not keep it.
- **Clause (c).** The immature row reads e.g. `"S-BG-0311": "0 periods, 0 fills, 0 returns vs 63/30"`.
  That names a proxy shortfall and reads as "not yet". Under the design no leg is recorded for any
  strategy, so the true reading is "cannot mature: leg unrecorded".

**What exists (S3).** `tools/capability_inventory.py --check` for `min_trl`, `triple_penance`,
`tuw_limit`: no module matches. `--check router_credits`: `prospecting/boundary_learning.py` only. A
grep for MinTRL / penance over `adaptive_apex/` (31 files) finds:
- `research/drawdown_limit.py` `calculate` returns `bars_to_loss` and
  `time_under_water_limit_bars = t_star * (1 + PENANCE_MULTIPLE)` (line 261, PENANCE_MULTIPLE 3.0): the
  triple-penance horizon, in bars, is COMPUTED.
- `scripts/loop_background.py` lines 2959-2963 (F09 / CL-49) record it on every judged row as
  `performance.drawdown_limit.time_under_water_limit_bars`.
- `testing/stopout_distance.stopout_for_leg` computes the forward re-fit's `tuw_limit_bars` every
  judge cycle; `testing/forward_judge.py` line 718 keeps only `status, limit, room, dd_now,
  limit_source, policy, refit, needs_edge, refusal_edge` on the verdict row: the time bound is dropped.
- `research/holdout_discipline.mintrl_at_target` is Bailey and Lopez de Prado (2012) eq. 13 at a
  TARGET Sharpe, `RETRY_TARGET_SHARPE_ANNUAL = 1.0`, RATIFIED (R-CL774-1, ledger addendum 1542 item 10)
  for the retry block. `research/deflated_sharpe.py` `MINTRL_CONFIDENCE = 0.95`.
- `health/tester_scoring.py` takes both legs as supplied integers (`maturation_tick`); it computes
  neither.
- A6's absence finding (CL-1401's evidence) grepped `tuw_limit_bars|min_trl_forward|triple_penance`;
  the creation record's key is `time_under_water_limit_bars`, which that grep does not match. Corrected
  here by measurement, below: the leg IS recorded on judged rows, and NOT on any live strategy's.

**Measured on this tree's live stores** (read-only, `Adaptive_Apex_OneClick_Prod/data/`, 2026-12-11;
scripts `research/data/R-CL1134/m1.py` .. `m4.py`; derived from data):
- `data/prospecting/router_credits.jsonl`: 1 row, boundary 2026-10-01, matured 0, immature 1,890.
- Forward registry: 47 live strategies. Paper returns per strategy: min 28, median 28, max 76.
  Telemetry: 49 strategies with periods, max 73 periods, max 8 fills, 0 at 30 fills.
- `data/loop_state/bg_passes.jsonl`: 57 rows, run_on 2026-08-28..2026-10-29, **0 carry a `performance`
  block**. Of the 47 live strategies, 46 have a pass row with no time bound, 1 has no pass row (a
  re-entrant). `bg_failures.jsonl`: 799 of 7,104 judged rows carry the bound, 2026-10-12..2026-12-10.
  No pass has been written since 2026-10-29 (no `bg_pending.jsonl`), so the creation leg exists for
  judged rows and for no live strategy.
- The bound's size on 1d judged rows, by the row's own dev Sharpe (annualised from the limit's `mean`
  and `innovation_sd`): SR < 0.5, n 559, median 6,708 bars; 0.5..1, n 115, median 1,740; 1..1.5, n 3,
  median 380.
- Family forward moments, pooled paper daily returns (`g3_resolution.paper_daily_returns`), and
  MinTRL (eq. 13, 95%) at two Sharpes:

| family | members | pooled n | ann SR | skew | raw kurt | MinTRL at 1.0 ann | MinTRL at own SR |
|---|---|---|---|---|---|---|---|
| buy_and_hold | 35 | 1,047 | -0.65 | -0.35 | 9.0 | 703 | inf |
| stretch_reversion | 3 | 203 | 1.32 | 3.34 | 23.3 | 555 | 299 |
| breakout | 2 | 120 | -0.54 | -0.98 | 10.5 | 731 | inf |
| ma_cross | 2 | 127 | -0.74 | -0.84 | 7.1 | 723 | inf |
| macd | 1 | 57 | -1.76 | -2.04 | 12.6 | 778 | inf |
| rsi_reversion | 1 | 56 | 0.05 | -2.0 | 12.8 | 777 | 300,751 |
| ma_crossover | 1 | 57 | -0.80 | -0.51 | 3.3 | 706 | inf |
| stoch_rsi | 1 | 54 | 4.29 | 2.46 | 12.2 | 585 | 21 |
| divergence | 1 | 57 | zero variance | | | | |

- `data/tester/stage_events.jsonl`: 1 event (a demote); 0 retirements recorded.

**Every option broken alone on these stores.**

Maturation rule:
- **O1 — status quo, 63 periods AND 30 fills, both legs stubbed.** 0 of 47 at 30 fills (max 8);
  buy-and-hold (35 of 47) fills once by construction and never matures. And when a leg DID reach 63/30,
  `MaturedOutcome`'s guard could never refuse, against Q13. Broken twice: unreachable, and not the ruled
  rule.
- **O2 — the design's rule, legs read only from records; a strategy that leaves the tester never
  matures.** 0 of 47 have a recorded triple-penance leg, so 0 credit for the whole live cohort, with
  the reason on the row (what Q13 asks). Future passes carry the creation leg. Breaks on survivorship:
  a strategy retired before its horizon (the R-CL-16 stop-out exists to retire the falsified) is never
  routed, so the router would see only the survivors. 0 retirements today, so not yet measurable here.
- **O3 — O2, plus a falsification matures.** A strategy the forward judge retires on the R-CL-16
  stop-out, or on T-R14's ABSENT edge, has shown what the horizon waits for ("falsified, not unlucky");
  it matures at its retirement with its realised contribution, a debit. No retirement exists today, so
  this changes no row now; it is the structural answer to O2's break. Untested on stores until a
  retirement exists.
- **O4 — legs at the strategy's own forward figures** (re-fit `tuw_limit_bars`, MinTRL at own forward
  Sharpe). Maturation then depends on the outcome being measured: MinTRL at own SR is infinite for 6 of
  8 families above (every non-positive one), so losers never mature and every credit is positive. The
  re-fit refuses on a non-positive mean (CL-199), the same direction. Broken: outcome-dependent
  stopping, credits biased up.

Family MinTRL forward count:
- **F1 — MinTRL at the ratified retry target, 1.0 annual, on the family's moments.** 555..778 paper
  days on every family above (2.2..3.1 years of daily bars). Reachable for any surviving strategy, not
  outcome-dependent beyond the moments. Breaks: R-CL774-1 ratified 1.0 for the retry block; carrying it
  here is a scope question (R4 step 3: the provenance AND its scope).
- **F2 — MinTRL at the family's own forward Sharpe.** That is O4's leg: infinite for 6 of 8. Broken.
- **F3 — MinTRL at the family's creation-time expectation** (EB_HC, `research/forward_expectation.py`,
  ruled R-L02-3 (a)). Fixed at hand-off, so no chasing; but an expectation at or below 0 is infinite, and
  the store's EB_HC values must be read per family first (not done in step 1).

Reader (CL-1137):
- **Rd1 — no reader** (status quo). A credit changes nothing; the loop stays open at its last link.
- **Rd2 — the attention index adds the patch's shrunk credit as a term.** A credit is a mean daily
  return; the index is a find-yield per cost. Adding them needs a conversion weight: a new number in a
  decision path.
- **Rd3 — a matured outcome VINDICATES or FALSIFIES the find it came from.** The index's `finds` count
  a pass as a find; a find whose strategy matured with a contribution at or below zero was not one, and
  is taken out of the patch's finds. Sign only, null at 0, no new magnitude. Breaks: the router's row
  stores per-patch sums, not per-outcome signs, so the router row must carry the outcomes.

**Differential.**
- (A) The legs were never computable, so a proxy was the only possible rule.
- (B) One leg is computed and dropped twice (passes ledger before 2026-10-12; the forward judge's
  verdict row today), the other is computable from ruled parts (eq. 13, the 95%, the family's paper
  moments) and has no owner; the proxy hid both.
What separates them: `drawdown_limit.calculate` returns `time_under_water_limit_bars` and judged rows
carry it since 2026-10-12 (799 rows). **(B) is the reading.**

**The gap (R3).**
- CL-1401: no per-strategy record of the two maturation legs. Today the router stubs both with the
  maturation date, so `MaturedOutcome`'s guard can never refuse, and an immature row names a proxy.
- CL-1134: the rule applied is a proxy no buy-and-hold leg can ever meet; the ruled rule (Q13) is not
  applied.
- CL-1137: no decision reads a routed credit.

**Classification.** Engineering inside the delegation interval for the recording (CL-1401) and for
applying the ruled rule (Q13). Two readings are self-resolved and therefore PROVISIONAL, R-CL1134-1:
which Sharpe the family MinTRL is taken at, and what a falsified strategy does. The reader's form
(CL-1137) moves a decision path once credits exist; built PROVISIONAL under the same id. No money,
venue order, universe or compliance act.

**Pre-mortem — assume this failed in a month: why?**
- The router still credits nothing for a year and the loop reads "dead": true, and the row must say
  when each strategy matures (a date), not only that it has not.
- A leg is recorded from the WRONG record (re-fit instead of creation) and maturation chases outcomes.
- The family MinTRL is computed on too few pooled returns (most families have 1-3 members, 54-203
  returns) and its kurtosis swings it: the count must carry its n and be recomputed from records, never
  frozen silently.
- Survivorship: retirements never route, and the credits read positive. O3 exists for this.
- The reader changes rankings on one outcome: the router's shrinkage (n/(n+4)) governs the credit, but
  a sign-only reader bypasses shrinkage; step 3 must simulate it.

### 1.1 Step 1 addition — F3 measured, and a fifth maturation option broken (session A13, 2026-12-11)

**Four-step: step 1 of 4 (addition)**

- **F3 measured** (`research/data/R-CL1134/m5.py`, telemetry `evidence.expectation`, newest row per live
  strategy): 47 of 47 carry an expectation row and **0 carry a number**; each reads `state: no_figures`,
  "the row carries no development and holdout Sharpe with their bar counts (the performance block, F09 /
  CL-49)". F3 is broken on today's cohort by the same missing block as the triple-penance leg.
- **What the creation record carries for the moments.** A judged row's `performance` block has
  `development`, `holdout` (each with `skewness` and `kurtosis`, `kurtosis_convention: raw`) and
  `drawdown_limit`. 799 failure rows across 19 families carry it (top: rsi2_trend 137, stoch_rsi 90,
  opex_week 84, seasonality 67, stretch_reversion 66). So a family's moments ARE on record at a pass date,
  from the family's own judged rows, before any forward outcome exists.
- **O5 — intention to treat: both legs fixed AT HAND-OFF from records, the maturation date fixed with
  them, and a strategy that leaves the tester keeps its window** (its contribution counts the days it
  traded and 0 after it was flattened). Broken on our stores: the same 0 of 47 recorded legs as O2, so
  no credit for today's cohort, with the reason on the row. Unlike O2 a retirement does not drop the
  strategy, and unlike O3 a retirement does not bring its date forward, so neither survivors nor losers
  mature first. Cost: a falsified strategy's debit waits as long as a survivor's credit. 0 retirements on
  the store, so the difference from O2/O3 is not measurable here; step 3 simulates it.

## 2. Step 2 — graded sources on maturing a realised outcome before crediting it (session A13, 2026-12-11)

**Four-step: step 2 of 4**

Two source legs ran on 2026-12-11. The first read every target as an ABSTRACT or a secondary page: its
fetch tool could not decode a PDF. The second was blocked outright: PMC served a reCAPTCHA page and BMJ
answered 403. The full-text quotes below are from the estate's own committed source record,
`research/R-CL774-gate/sources.md` (R-CL774-1 step 2, a265bc4a, session A10). Those were read in full
text there and are cited here, not re-read.

| # | Grade | Source | Quote (location), depth | Bears on | Scope | Used |
|---|---|---|---|---|---|---|
| S1 | A | Bailey and López de Prado 2012, "The Sharpe Ratio Efficient Frontier", J. of Risk 15(2), doi:10.21314/JOR.2012.255 | "How long should a track record be in order to have statistical confidence that its Sharpe ratio is above a given threshold?" (s4, p.11); "a 2.73 years track record is required for an annualized Sharpe of 2 to be considered greater than 1 at a 95% confidence level." (s5); eq. 13 as in `holdout_discipline.mintrl_at_target`. FULL TEXT, read under R-CL774 | MinTRL is the leg's formula; SR* is a free input the paper sizes at hypothetical Sharpes | ex post on an observed SR; "infinite when SR <= SR*" (R-CL774's own scope note); never prescribes SR* | USED |
| S2 | A | Arnott, Harvey and Markowitz 2019, "A Backtesting Protocol in the Era of Machine Learning", JFDS 1(1), doi:10.3905/jfds.2019.1.064 | "the only true out of sample is the live trading experience." (4a); "The sample should never change after the research begins." (3a). FULL TEXT, read under R-CL774 | the window a forward outcome is judged on is fixed before the outcome is seen | research protocol, not attribution; no window size | USED |
| S3 | A | Garivier and Moulines 2011 (ALT, LNCS 6925; arXiv 0805.3415) | "the distributions of rewards remain constant over epochs and change at unknown time instants" (ar5iv HTML, primary, PARTIAL) | ARGUES THE OTHER WAY: under non-stationarity old rewards are biased evidence about the current one, so a credit that waits two or three years is learned on a stale edge | piecewise-stationary bandit with an assumed number of breakpoints; the sentence stating the bias was cut off by the fetch and is not quoted | USED, for the counter-argument only |
| S4 | A | Bailey and López de Prado 2015, "Stop-outs under serial correlation and the triple penance rule", J. of Risk 18(2) | abstract-only (risk.net) | the triple-penance horizon | not read in full: what a breach means is not quoted | NOT USED (abstract-only). The rule's owner here is R-CL-16, `amos_creation_loop_v21.yaml` line 238, quoted in step 1 |
| S5 | A | Brown, Goetzmann, Ibbotson and Ross 1992, "Survivorship bias in performance studies", RFS 5(4) | abstract-only (RePEc) | dropping non-survivors biases measured performance | mutual funds; no size in the abstract | NOT USED (abstract-only) |
| S6 | A | Bassler et al. 2010, JAMA 303(12) (STOPIT-2) | abstract-only (McMaster) | stopping on a favourable outcome inflates the estimate, worst in small samples | clinical relative risks | NOT USED (abstract-only) |
| S7 | A-venue letter | Berry, Carlin and Connor 2010, JAMA 304(2) | opening of the letter only | ARGUES THE OTHER WAY on S6's method | disputes S6's size and method, not that outcome-dependent stopping can bias | NOT USED (partial) |
| S8 | A (second-hand) | McLean and Pontiff 2016, J. Finance 71(1) | CFA digest only (Wiley 403) | edges decay after discovery: the other way, with S3 | US cross-sectional anomalies | NOT USED (secondary) |

**Grading the decision.**
- **Decide on A.** S1 fixes the leg's formula and says SR* is a chosen threshold, never a measured one.
  So "which Sharpe" is a choice the record must make: S1 does not make it. S2 says the window is fixed
  before the outcome is seen. That rules out O4 / F2: maturing on the strategy's own observed Sharpe lets
  the outcome move the window.
- **Let B shape.** No B source.
- **Never lean on C.** None used.
- **E, pre-registered.** Survivorship (S5) and outcome-dependent stopping (S6) could not be read in
  full. Their claim, that a window ended by the outcome biases the credit, is therefore NOT taken from
  the literature here. It is tested on our own simulation (grade D), pre-registered in step 4. The
  exploratory run (scratch, not a gate; 6 seeds) already reads that way:
  - In a mixed world with truth +0.37 bp/day, O5 credits +0.28 / +0.46 / +0.37 at years 3 / 5 / 7.
    O1 reads +3.7, O3 reads -6.5, O4 reads +23, and O2 matures nothing.
  - In a zero-edge world with truth -0.20, O5 reads -0.03 / -0.17 / -0.20.
- **The other way (S3, S8).** A two-to-three-year window credits a possibly decayed edge. That is a cost
  of the RULE, and Q13 ruled the rule. It is recorded, not acted on: shortening the window is a change
  to max(...), which is Hussain's. What this row CAN do against staleness is make each credit carry its
  window dates, so the reader can see how old the evidence is.

**Disagreements.** S1/S2 against S3/S8: rigour needs a long window fixed in advance, while
non-stationarity says a long window learns the past. They are not reconciled by a source. The ruled
rule settles which side governs here, and the record keeps the cost visible.

## 3. Step 3 — the options refined, broken again, and the recommendation (session A13, 2026-12-11)

**Four-step: step 3 of 4**

**Maturation (CL-1134, CL-1401).** O1 is broken: it is unreachable and is not the ruled rule. O2 is
broken: every strategy the stop-out retires is dropped, so only survivors are credited; in the
exploratory run no strategy survives to its window at all. O3 is broken: losers mature first, so every
early boundary reads low (-6.5 bp/day against a truth of +0.37). O4 / F2 are broken by S2 and by the
run: the outcome moves the window (+23 against +0.37). F3 has no number for any live strategy.

**The RECOMMENDATION, R-CL1134-1 (PROVISIONAL): O5 with F1. Both legs and the maturation date are
fixed at hand-off from records. The contribution is the intention-to-treat mean over that window.**

1. **Triple-penance leg.** Read from the strategy's verdict-of-record pass row (the EARLIEST pass row,
   the same rule as `forward_judge.creation_limits`): `performance.drawdown_limit.time_under_water_limit_bars`
   (R-CL-16, `drawdown_limit.py:261`), in that row's bar interval. It is converted to paper periods by the
   interval's bars per paper period, rounded up. It is never taken from the forward re-fit (O4).
   - Absent: the leg reads UNRECORDED, with the reason "pass row carries no R-CL-16 time bound (written
     before F09 / CL-49, 2026-10-12)".
2. **Family MinTRL leg.** `holdout_discipline.mintrl_at_target` (S1's eq. 13, 95%) at the RATIFIED target
   `RETRY_TARGET_SHARPE_ANNUAL` (1.0; R-CL774-1, addendum 1542).
   - Moments: the MEDIAN holdout skewness and the median raw kurtosis over the family's judged rows on
     record ON OR BEFORE the strategy's pass date, at the strategy's own interval.
   - Those rows are read from `bg_passes.jsonl` and `bg_failures.jsonl`, `performance.holdout`. "Family"
     is read as the design's word: a family's track-record need, not the strategy's own.
   - The count is in bars of that interval and is converted to paper periods as in leg 1.
   - No family row carrying the moments: UNRECORDED, with the reason.
   - Why the ratified target and not another number: S1 makes SR* a chosen threshold. The estate has
     exactly one ratified choice of it for a forward track-record length (the retry block). Carrying it
     here is a SCOPE extension (R4 step 3), so it is PROVISIONAL and named.
3. **Maturation date.** It is the strategy's first paper period plus max(leg 1, leg 2) paper periods,
   counted on the strategy's own paper periods while it trades.
   - A strategy that has LEFT the tester (absent from the live registry) keeps its window. Its date is
     counted in weekdays from its first paper period, a stated approximation of paper periods it can no
     longer produce.
   - `MaturedOutcome` receives the two legs' own end dates. Its guard is then real: `matured_on` is their
     max and can never precede it.
4. **Contribution.** The sum of the strategy's paper daily returns inside the window, divided by the
   window length in periods. Days after it left count 0, because the flattened position earned nothing.
   This is the intention-to-treat estimand (S2: the window is fixed before the outcome is seen).
5. **Recorded per strategy, every boundary,** in a new store `data/prospecting/maturation_legs.json`
   (replaced whole, kill-safe):
   - each leg with its value, units, source row and reason;
   - the window, the projected maturity date, and the state: MATURED, IMMATURE (with its date) or
     UNRECORDED (with which leg and why).
   The router row's `maturity` block reports these counts instead of the 63/30 text. A strategy with no
   paper record is counted apart as "never entered the tester": it has no live contribution, and a barren
   hand-off is the deep-dive debit, not this router's.

**Reader (CL-1137).** Rd1 is broken: the loop stays open. Rd2 needs a conversion weight, which would be a
new number. **Recommendation: Rd3 as a shrunk VINDICATION MULTIPLIER on the patch's finds.**
- ~~Over every boundary row of `router_credits.jsonl`, take each patch's matured outcomes with their signs:
  n matured, k with contribution > 0.~~
- ~~multiplier = (k + 1) / (n + 2) / 0.5. That is the Beta(1,1) posterior mean (the router's own
  `_VIND_PRIOR`, a priori, P-R39's) over its prior mean.~~
- ~~It is exactly 1 with no matured outcome, so the index is unchanged today, byte for byte.~~
  *(Dated retraction, 2026-12-11, session A13: the three lines above were the PROPOSED Rd3 and were
  never built. Rd3 was DROPPED by its pre-registered criterion (e), section 5 and ledger addendum 1733;
  round 2, sections 6-8, found no reader form that passes.)*
- The attention index multiplies `finds` by it inside the shrunk-yield term and names it in its basis.
- What it does that the check does not require: a falsified find LOWERS its patch's yield, and a vindicated
  one RAISES it. The router row therefore now carries per-patch `n_matured` and `n_positive`.

**Broken again before adoption (step 14's seven):**
- **Reused holdout.** None: the router reads paper outcomes, never a creation holdout. The family moments
  come from judged rows dated on or before the pass, so they are pre-hand-off.
- **Hindsight labels.** The window and legs are fixed from pre-hand-off records. A family's later judged
  rows never move an existing strategy's window: the "on or before the pass date" cut.
- **Small N per cell.**
  - The family moments rest on the family's judged rows; families with few rows swing the kurtosis. The
    leg records its row count.
  - The multiplier is Beta-shrunk: one outcome moves it to 1.33 or 0.67, never to 0 or 2.
- **Uncounted trials.** None: no selection is made on the credits.
- **Cost differences.** Paper returns are net of the registry's declared costs by construction.
- **A settled ruling it re-opens.**
  - Q13 is kept: the max(...) rule, and no credit while a leg is unrecorded.
  - R-CL774-1's target is reused, not re-chosen.
  - P-R13's crowding exponent is untouched.
- **An existing module it duplicates.** No: the legs are read from `drawdown_limit`'s recorded output and
  computed by `mintrl_at_target`, with no fourth copy (`return_router`'s own docstring rule).

**What the record will say today.** All 47 live strategies are UNRECORDED on the triple-penance leg:
their pass rows predate F09. The router credits nothing, says so per strategy, and the reader stays at 1.
That is Q13's "no credit while a leg is unrecorded", applied. The first strategy passed after 2026-10-12
carries both legs.

**Not done here, and named.**
- The forward judge's verdict row drops the re-fit's `tuw_limit_bars` (step 1). It is not used by this
  design (O4), so it is left alone.
- Shortening the window against staleness (S3) is a change to the ruled rule, and it is Hussain's.

## 4. Step 4 — pre-registration, committed alone before the gate and before any code (session A13, 2026-12-11)

**Four-step: step 4 of 4 — pre-registration**

**Gate:** `scripts/mc_r_cl1134_1_maturation.py`, committed ALONE after this section, run once per seed set,
record under `artifacts/` through `gate_report.write_record`.

**Same path.** The gate calls the shipped pieces the recommendation stands on:
- `research.drawdown_limit.calculate` on each simulated strategy's creation series (the triple-penance
  leg, `time_under_water_limit_bars`);
- `research.holdout_discipline.mintrl_at_target` at `RETRY_TARGET_SHARPE_ANNUAL` (the MinTRL leg);
- `prospecting.return_router.MaturedOutcome` and `ReturnRouter` for every credit (the Q13 guard, with
  the legs' real end dates).
The five maturation rules (O1-O5) are the gate's own policies, as section 1 states them.

**Worlds** (per seed, 8 worlds of 20 patches). Strategies are handed off over 4 years (exponential gaps,
mean 120 days); each is followed for 7 years.
- A strategy is REAL with the patch's probability q, with a true annual Sharpe drawn from U(0.5, 1.5).
  Otherwise it is FALSE, at -0.2 annual (the cost drag).
- Creation series: 504 bars at the creation Sharpe. The creation Sharpe is the true one floored at 0,
  plus a selection inflation of 0.8 and N(0, 0.3) noise, floored at 0.3.
- Daily paper returns: normal, sd 1%.
- Stop-out: the strategy is retired when its drawdown exceeds the creation `binding_loss`.
- Half the strategies are buy-and-hold (1 fill); the rest fill every 10 days.
- Two worlds: **mixed**, with q ~ U(0.1, 0.9) per patch, and **zero-edge**, with q = 0 everywhere.
- Estimand (truth): the intention-to-treat mean daily contribution over each strategy's
  max(leg 1, leg 2) window, post-retirement days 0, averaged over every handed-off strategy whose window
  ends inside the 7 years.

**Seeds:** fixed 1134 and 1401, plus the fresh run day 20261211.

**Criteria, fixed here before the first run:**
- **(a)** zero-edge world: O5's credited mean is within 0.5 bp/day of the truth at year 5 AND at year 7,
  every seed.
- **(b)** mixed world: the same bound for O5, every seed.
- **(c)** discrimination: O1, O3 and O4 each breach the 0.5 bp/day bound at year 7 in at least one of
  the two worlds, every seed. O2's matured count is reported.
- **(d)** Q13: in the mixed world with the triple-penance leg withheld for every 3rd strategy, 0 credits
  come from a withheld strategy. And an outcome planted with `matured_on` one day before
  max(leg ends) is REFUSED by the shipped `MaturedOutcome` guard, every seed.
- **(e)** reader: the multiplier is exactly 1.0 for every patch with no matured outcome. In the mixed
  world at year 7, the mean over worlds of the Spearman correlation between each patch's multiplier and
  its q is at least 0.3, every seed. The zero-edge world's mean is reported.
- **RED (`--plant-proxy`):** with O1 (63 periods and 30 fills) run as the shipped rule, criterion (b)
  must fail on at least one seed.

**What would make me drop the recommendation:**
- (a) or (b) fail on any seed: the intention-to-treat credit is not unbiased in our own world.
- (d) fails: the guard is still stubbed.
- (e) fails: the reader carries no information about patch quality at Stage-1-plus horizons, and it is
  dropped to Rd1 with the reason recorded.

The 0.5 bp/day bound is chosen a priori. It is one seventh of O1's exploratory bias (+3.7) and above
O5's exploratory error (at most 0.17), so it separates the rules without sitting at either. It gates
this research only, never a decision path.

### 4.1 Pre-registration 2 — the world's creation draw, corrected after gate 1 crashed (session A13, 2026-12-11)

**Four-step: step 4 of 4 — pre-registration 2**

**What happened.** Gate 1 (`scripts/mc_r_cl1134_1_maturation.py`, 28c3f5de) was run once, healthy, with
`--fresh 20261211`. It crashed on seed 1134, in its first world, before any criterion was read. Its
error: `DrawdownLimitMisuse: mean -0.000091 is not positive: the quantile path never recovers, so no
maximum quantile loss exists`. One simulated creation series of 504 bars had drawn a negative sample
mean, and the shipped `calculate` refuses that, by design. No record was written; nothing was scored.

**The correction, and only this.** A strategy whose creation series the shipped calculator refuses could
not have passed creation: no R-CL-16 limit, no pass. So the world REDRAWS that strategy's creation series
until `calculate` accepts it, and counts the redraws per seed in the record. The true Sharpe, the paper
path and every other draw are unchanged.

**Gate 2:** `scripts/mc_r_cl1134_1b_maturation.py`, committed ALONE after this section. It is gate 1's
text with the redraw and its count, and it cites this pre-registration. Seeds and criteria (a)-(e) are
unchanged, and so is the RED: section 4 stands as written. Gate 1 is not run again.

## 5. Step 4 results — gate 2 of record and the RED run (session A13, 2026-12-11)

These results are read against pre-registration 7440e7f4 (section 4) and pre-registration 2 54613e71
(section 4.1). The gate is `scripts/mc_r_cl1134_1b_maturation.py` (2982049a), with seeds 1134, 1401 and
20261211.

Records:
- `artifacts/R-CL1134-1/gate2_healthy.json`: outcome FAIL, on (e) only.
- `artifacts/R-CL1134-1/gate2_red_proxy.json`: RED-AS-EXPECTED.

Creation redraws per seed: 604, 614 and 563 (section 4.1's correction, counted).

| seed | world | truth bp/day | O5 bias y5 / y7 | O1 y7 | O3 y7 | O4 y7 | O2 matured | Spearman (e) |
|---|---|---|---|---|---|---|---|---|
| 1134 | mixed | +0.346 | -0.007 / +0.054 | +3.13 | -7.66 | +22.07 | 3 | 0.161 |
| 1134 | zero | -0.145 | +0.003 / 0.000 | +2.81 | -8.38 | +20.58 | 1 | -0.019 |
| 1401 | mixed | +0.417 | +0.050 / +0.040 | +2.25 | -7.71 | +21.41 | 5 | 0.206 |
| 1401 | zero | -0.090 | 0.000 / 0.000 | +2.39 | -7.92 | +21.73 | 3 | -0.043 |
| 20261211 | mixed | +0.390 | +0.020 / +0.009 | +3.07 | -7.77 | +21.13 | 4 | 0.143 |
| 20261211 | zero | -0.123 | -0.054 / 0.000 | +1.84 | -8.62 | +21.52 | 0 | 0.086 |

Criteria:
- **(a) PASS, every seed.** In the zero-edge world O5 is within 0.054 bp/day of the truth.
- **(b) PASS, every seed.** In the mixed world O5 is within 0.054 bp/day of the truth.
- **(c) PASS, every seed.** O1 (+1.8..+3.1), O3 (-7.7..-8.6) and O4 (+20.6..+22.1) each breach 0.5 bp/day.
  O2 matures 0 to 5 strategies per seed: under the stop-out almost nothing survives to its window.
- **(d) PASS, every seed.** 0 credits from a withheld-leg strategy. 24 of 24 planted outcomes per world
  set were refused by the shipped `MaturedOutcome` guard. 158 to 160 patches were routed through the
  shipped `ReturnRouter`.
- **(e) FAIL, every seed.** The multiplier is exactly 1.0 wherever nothing matured. But the mixed world's
  mean Spearman with q is 0.161, 0.206 and 0.143, all below 0.3. The zero world reads -0.04..+0.09.
- **RED.** With O1 as the shipped rule, (a) and (b) fail on all three seeds.

**Disposition, by the rule fixed in section 4.**
- **Maturation (CL-1134, CL-1401): ADOPT O5 with F1.** It is unbiased in both worlds on every seed, the
  proxy is caught, and the Q13 guard is real.
- **Reader (CL-1137): DROPPED to Rd1.** Section 4: "(e) fails: the reader carries no information about
  patch quality at Stage-1-plus horizons, and it is dropped to Rd1 with the reason recorded." The finding,
  under R3 ("where a build does not move the verdict, that is the finding"): a Beta-shrunk sign over the
  roughly four matured outcomes a patch accrues in seven years carries a weak signal (0.14-0.21). That
  falls below the bar, and the gap is larger than a reader. A credit needs either more outcomes per patch
  or a magnitude, and a magnitude is Rd2's conversion weight: a new number that is not engineering's to
  set. **CL-1137 stays OPEN**, and this section is its evidence. Nothing is built for it in this cluster.

**Agreement:**
- The three legs AGREE on maturation:
  - the code's own guard (`MaturedOutcome`) already encodes the design's max(...);
  - the record (Q13) rules it;
  - the research (S1, S2) and our simulation agree that only a window fixed before the outcome credits
    without bias.
- They DISAGREE on time. S3 and S8 say a two-to-three-year window learns a stale edge, and the ruled
  rule and S2 say to wait. That cost is recorded, not resolved: it is the rule's, and the rule is
  Hussain's.
- On the reader, the simulation disagrees with the design's expectation that matured credits steer
  attention: at the outcome counts a patch can accrue, they barely do.

**Simulation leg:** scripts/mc_r_cl1134_1b_maturation.py

## 6. Step 1 (round 2, CL-1137) — the readers the design names, measured on our stores (session A13, 2026-12-11)

**Four-step: step 1 of 4 (round 2, CL-1137 only)**

Handed by amos-assistant 2026-12-11 after section 5 dropped Rd3: "a second research round on a credit
reader that passes its pre-registered bar, by the four steps. A magnitude reader's conversion weight is a
new number, so it goes PROVISIONAL with its own basis. Use the two-record credits (stock and group)."
Sections 1-5 stand; nothing in them is re-opened. The bar is section 4's criterion (e) and is NOT
changed here (R3: nothing about the check may be changed to accommodate a build).

**Route (R4), what round 1 did not read.**
- **Step 3, the provenance and its scope.** The design names WHERE a matured contribution is read, in the
  v5 overlay (`amos_edge_prospecting_v5_overlay.yaml`, `anchor_return_router.passing_learning_loop`,
  P-R40, ratified): "targeting-table vindication = passes + matured shortfall-adjusted live contribution
  per row handed down, vs the shadow slice counterfactual, per stamp class and per level"; "effect: index
  and stamp weights move one step per phase at boundaries, shrunk toward initial". And
  `amos_edge_prospecting_v4.yaml` line 129 (P-R13): the crowding weight is "learned by the return router,
  never hand-set". Round 1's Rd1-Rd3 read the credit per PATCH; the overlay reads it per STAMP CLASS.
- **Step 2, the failing thing's own docstring.** `adaptive_apex/prospecting/vindication_arms.py` declares
  the seam (S5): "the LIVE-CONTRIBUTION half of P-R40's metric is absent: no shortfall-adjusted
  contribution is attributed to any fabric decision (X1; the router's maturity legs are F283). It is
  written as absent, never 0." `measure` returns `"live_contribution": None`.
- **Step 6, the record.** P-R35 (performance-ranking prohibition, in force) was a possible break of any
  reader. It is answered, not re-asked (R2): fabric contract Q4, Hussain "yes" 2026-12-10
  (`research/R-FABRIC-CONTRACT-2026-12-10.md` section 4.1): "a pass or contribution figure handed back
  by the learning loop after the judge ruled may move weights (C-L12) and is not a breach."
- **Clause (a), a contradiction between two owners.** `boundary_learning.py` docstring: "the credits,
  rates, weights and flags are records the allocator and the spawner read on their own terms."
  `grep -rn stamp_weights` over `adaptive_apex/ scripts/ tools/` (2026-12-11): the writer
  (`boundary_learning.py`) and the live-store lists (`governance/live_stores.py:93`,
  `scripts/mc_cl167_live_stores.py:496`) only. **No reader.** So P-R40's weights change no decision
  either: wiring a credit into them alone would move CL-1137's open link one store along, not close it.
  This is a fault of its own (the weights' reader), logged through the door, not built here.

**Measured on the live tree's stores** (read-only, `Adaptive_Apex_OneClick_Prod/data/`, 2026-12-11;
`research/data/R-CL1137/m1.py`, `m2.py`, outputs `m1.out`, `m2.out`; derived from data):
- Fabric ledger: 9,712 hand_off rows, 8,472 strategies, first 2022-02-16, last 2026-12-10, over 18
  patches. **0** carry a stamp class at hand-down (the CL-1412 marker postdates them).
- Targeting table: 120 rows in 5 stamp classes; one class ("unmeasured (no vetted volume)|unmeasured (no
  quote data at L0, declared)") holds 91 of 120.
- The P-R40 arms have never been measured (`exploration_slice.json` has no `arms`; the last boundary,
  2026-10-01, predates CL-1412). `stamp_weights.json`: 4 classes, all deferred, 0 stepped.
- Live forward registry, 47 strategies: 10 handed down, 2 in the shadow arm on their spawn date, 35 on
  neither arm. **A shadow-arm contribution half would rest on 2 strategies.**
- **The rate that bounds any reader:** 10 handed-down strategies reached paper, all handed down
  2026-08-30..2026-10-29 (about 60 days), over 5 of 18 patches (equity/US/semis 4). None since
  2026-10-29 (no pass written since). Against gate 2's a-priori world (one hand-off per patch every 120
  days, every one on paper), the estate's record is sparser and more concentrated.

**Every option, broken on the gate world and the stores (exploration, not a gate;
`research/data/R-CL1137/e1.py`..`e4.py`, outputs `explore_outputs.md`; each imports gate 2's world
unchanged).** The statistic is criterion (e)'s: the mean over 8 worlds of Spearman(reader, q).
- **R2-1 — magnitude, per patch: the router's own shrunk credit** (raw sum / (n + ROUTER_K), no new
  number). Year 7: 0.288 (e1, three seeds pooled). Below 0.3, and not per seed.
- **R2-2 — magnitude, per patch, as a probability: 2 x P(patch mean > 0)** under an empirical-Bayes
  normal prior centred on the router's zero prior, its variance derived from the cross-patch spread
  (the design's own "hierarchical empirical-Bayes shrunk across patches", `focus_allocator`
  `shrinkage_and_exploration`). Dimensionless and exactly 1 with no outcome, so its conversion is the
  same form as Rd3's (posterior over prior mean). Per seed, year 7 (e2): 0.322, 0.298, **0.132**, 0.181,
  0.365. Fails "every seed": the spread across seeds (0.13-0.37) is the finding, not the mean.
- **R2-3 — soft labels:** each outcome's probability of being real from a two-component mixture fitted
  over all matured outcomes, in place of Rd3's sign. Worse (e3): 0.02-0.21; EM is unstable at these
  counts, and in the zero-edge world it reads -0.05..+0.10.
- **R2-4 — P-R40's contribution half per stamp class vs the shadow arm.** Not simulable honestly: no
  measured class structure exists to build a world from (0 hand-downs carry a class; 91 of 120 rows in
  one class), and the shadow side rests on 2 live strategies. And its output has no reader (above).
- **R2-5 — P-R13, the crowding exponent learned from credits.** Needs a cross-patch regression of
  credits on crowding: strictly fewer degrees of freedom than R2-2's per-patch ranking, on the same
  outcomes. Broken by R2-2's own result.
- **The two-record credits (stock and group).** In the gate world one strategy is one stock in one
  patch, so the stock record adds no outcome a patch lacks. On the stores, a stock's record is a subset
  of its group's: it cannot raise the count per group.

**What the horizon scan says (e4).** R2-2's Spearman per seed rises with matured outcomes per patch:
about 4.5 outcomes (7 years) 0.13-0.37; about 8 (10 years) 0.22-0.52; about 13 (14 years) 0.34-0.54,
the first horizon where every seed clears 0.3. **The binding quantity is matured outcomes per patch, not
the reader's form.** Magnitude buys about +0.07 over sign at year 7 (0.29 against 0.21), not the
distance to the bar on every seed.

**Differential.**
- (A) The form was wrong: a sign discards the magnitude, and a magnitude reader would pass.
- (B) The data rate bounds every per-patch reader: at about 4-5 matured outcomes per patch, no
  statistic carries patch quality reliably enough for the bar on every seed.
What separates them: e1/e2 (the best magnitude forms reach 0.29 on average and 0.13 on one seed) and e4
(every seed clears only near 13 outcomes per patch). **(B) is the reading.** (A) is real but small.

**The gap (R3), restated for round 2.** CL-1137's mechanism (a decision that reads a routed credit) is
not missing a FORM; it is missing enough matured outcomes per decision unit for any form to inform it.
What the system does today in its absence: no decision reads a credit, and none should yet, because at
the estate's rate a credit-driven ranking would be mostly noise.

## 7. Step 2 (round 2, CL-1137) — graded sources on ranking units from few outcomes (session A13, 2026-12-11)

**Four-step: step 2 of 4 (round 2)**

One source leg ran on 2026-12-11 (research-leg agent). Efron and Morris 1975 (JASA) came back as an
undecodable PDF. Its full-text quote is the estate's own earlier read, `research/R-F183-shadow-comparator.md`
line 191, and is cited there, not re-read. Quotes marked SUMMARISER came through a fetch summariser and
could not be byte-checked.

| # | Grade | Source | Quote (location), depth | Bears on | Scope | Used |
|---|---|---|---|---|---|---|
| T1 | A | Goldstein and Spiegelhalter 1996, "League tables and their limitations", JRSS-A 159(3):385-409, doi:10.2307/2983325, preprint https://www.bristol.ac.uk/media-library/sites/cmm/migrated/documents/limitations-of-league-tables.pdf | "The multi-level model, in spite of making the individual estimates more accurate, has the effect of making the ranks even more uncertain" (5.2.2, p.20); "about two thirds of all possible comparisons do not allow separation" (4.2.2, p.16); "we can use such rankings as screening instruments, but not as definitive judgements" (p.16). FULL TEXT (preprint) | ARGUES THE OTHER WAY from "shrink and rank": ranks from unit outcomes are wide, and shrinkage widens honest rank intervals | 8-762 outcomes per unit (schools, surgeons), far more than our 4-13; Gaussian random effects | USED |
| T2 | A (by inheritance from JASA 1975) | Efron and Morris 1977, "Stein's paradox in statistics", Scientific American 236(5):119-127, https://www.gwern.net/doc/statistics/bayes/1977-efron.pdf | "Stein's method is 3.5 times as accurate" (p.121); "The James-Stein estimators are also likely to be preferable for determining the ordering of the true means" (p.124); "it cannot be demonstrated, however, that Stein's method is superior for any particular city" (p.126). FULL TEXT, the authors' popular account | shrinkage buys accuracy of each unit's MEAN; the ranking claim carries no metric | with equal counts one common shrink factor keeps the raw order (the leg's arithmetic on their formula) | USED |
| T3 | A | Shen and Louis 1998, "Triple-goal estimates in two-stage hierarchical models", JRSS-B 60(2):455-471, doi:10.1111/1467-9868.00135 | posterior means are optimal for squared error but "can perform poorly" for ranks (SUMMARISER, abstract) | ranking needs its own target, not shrunk means | abstract only | NOT USED (abstract) |
| T4 | A | Lockwood, Louis and McCaffrey 2002, JEBS 27(3):255-270, https://www.rand.org/pubs/external_publications/EP20021221.html | "even when using optimal procedures, MSE is large for the commonly encountered variance ratios" (SUMMARISER, abstract) | optimal rank estimators still fail at realistic signal-to-noise | abstract only | NOT USED (abstract) |
| T5 | A | Hofer et al. 1999, JAMA 281(22):2098-2105, https://jamanetwork.com/journals/jama/articlepdf/190302/joc90013.pdf | reliability "is calculated as a function of n and the ICC using the Spearman-Brown prophecy formula"; "more than 100 patients ... for profiles to have a reliability of 0.80" (SUMMARISER, abstract and one methods line) | how many outcomes per unit a reliable ranking needs | ICC <= 0.04 is physicians', not ours | USED for the FORM (Spearman-Brown) only, never its figures |
| T6 | A (theory) | Joulani, Gyorgy and Szepesvari 2013, ICML, PMLR 28(3):1453-1461, arXiv 1306.0686 | "delay increases the regret in a multiplicative way in adversarial problems, and in an additive way in stochastic problems" (abstract); an upper bound, "we do not have lower bounds" (5). FULL TEXT (arXiv v2) | the cost of learning only from outcomes years late | i.i.d. rewards for the additive case; no figure carries over | USED, with S3/S8, for the staleness counter-argument |
| T7 | A | Henderson and Newton 2016, JRSS-B 78(4):781-804, arXiv 1312.5776 | raw approaches "tend to favor units with high measurement error" (abstract) | with UNEQUAL counts, shrinkage re-orders which units top a list | large-scale inference, many units; abstract only | NOT USED (abstract) |

**Grading the decision.**
- **Decide on A.** T1 and T2 agree on the mechanism and disagree on its use: shrinkage makes each patch's
  mean better (T2), and it does not make the ORDER of patches knowable from a handful of outcomes (T1).
  T5's Spearman-Brown form explains e4 without fitting it: reliability = n rho / (1 + (n - 1) rho) rises
  with matured outcomes per unit n, for any statistic. Our rho is not measured, and no figure from T5
  enters anything here.
- **Let B shape.** No B source.
- **Never lean on C.** None.
- **E, pre-registered or measured.** Whether a reader carries patch quality at our counts is our own
  simulation's question (grade D). Section 6's exploration answers it, and the literature agrees.
- **The other way.** T1 argues against any reader that ranks patches from 4-13 outcomes. T2 argues for
  shrinkage, but for means. Both stand; they are not contradictory once rank and mean are separated.

## 8. Step 3 (round 2, CL-1137) — the recommendation (session A13, 2026-12-11)

**Four-step: step 3 of 4 (round 2)**

**No reader is recommended for adoption, and none is built.** Every form tried (R2-1 to R2-5, section 6)
misses criterion (e) on at least one seed at year 7. The reason is the one the literature gives (T1, T5):
the number of matured outcomes per patch, not the reader's form. Under section 4's own rule and R3 ("where
a build does not move the verdict, that is the finding"), the finding is recorded and nothing is built
again on the same reading.

**What the finding is, in one line each.**
- The best per-patch form (R2-2, an empirical-Bayes magnitude reader, 2 x P(patch mean > 0)) reaches
  0.13-0.37 by seed at year 7. It first clears 0.3 on every seed at about 13 matured outcomes per patch
  (14 years in gate 2's world).
- The estate's measured rate (section 6) is sparser than that world's: 10 handed-down strategies on paper
  in about 60 days over 5 of 18 patches, and none since 2026-10-29. At that rate, 13 matured outcomes per
  patch is roughly a decade away. **(Derived from data and gate 2's world; an order of magnitude, not a
  forecast.)**
- The design's own reader of a matured contribution is P-R40, per stamp class. Its weights have no
  reader (CL-1443, logged today into this cluster), and its shadow side rests on 2 live strategies. So the
  design's route is also not yet a decision path.

**What would change the finding (for the assistant to route, not for this session to act on).**
1. **The maturation length**, the max(...) window of 2.2-3 years, already going to Hussain as its own
   question. It is the larger of the two factors in outcomes per patch per year.
2. **The hand-off-to-paper rate**: no pass has been written since 2026-10-29. That is a creation-side
   throughput matter, not this row's.
3. **Criterion (e) itself.** (e) asks for 0.3 at year 7, a horizon at which gate 2's world cannot
   supply the information to any reader (e4; T1, T5). If (e) is wrong, that goes by the repair route as
   its own act, with its own evidence, never in the same act as a build (R3). This note does not change
   it and does not propose a new bar.

**What the record says today, and keeps saying.** CL-1137 stays OPEN. `router_credits.jsonl` keeps both
records (group `credits` and `stock_credits`, Hussain 2026-12-11), and the maturation legs keep their
window dates. Every matured outcome therefore accrues from now on, and a later reader loses none of them.
The note's section 5 disposition (Rd1) stands, now with the reason that no FORM can fix it.

**Break-test of this recommendation (step 14's seven).**
- **Reused holdout:** none; nothing reads a holdout.
- **Hindsight labels:** the exploration chose the forms after seeing Rd3 fail. That is why nothing is
  adopted on it. A reader proposed from e1-e4 would have to be pre-registered on a fresh seed, and e4 says
  it would fail at year 7.
- **Small N per cell:** this IS the finding.
- **Uncounted trials:** six reader forms were explored (Rd3 in round 1, R2-1, R2-2, R2-3, and R2-4 and
  R2-5 argued rather than run). They are listed here, so they are counted. None was selected.
- **Cost differences:** none; paper returns are net.
- **A settled ruling it re-opens:** none. Q13, Q4 and the stock/group split are kept, and (e) is not
  touched.
- **An existing module it duplicates:** none; nothing is built.

**Agreement:**
- The three legs AGREE that no reader passes now:
  - the code: P-R40's weights, the design's named reader, have no consumer (CL-1443);
  - the record: (e) was fixed before round 1 and is unchanged;
  - the research: T1 and T5 say ranking needs far more outcomes per unit, and our own simulation (e4)
    puts the need near 13 per patch.
- They DISAGREE on the design's expectation. The v5 harmony record ("matured learning +6% genuine passes
  vs none") was a 24-phase simulation with its own outcome rate. At our measured rate, the matured credit
  arrives too slowly and too sparsely to steer patches. The cause is not reconciled here. It is either a
  rate assumption in that simulation or the 2.2-3 year window the ruled rule imposes, and both are
  Hussain's.

**Simulation leg:** research/data/R-CL1137/e4.py
