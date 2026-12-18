# R-CL1416 — the targeting table as the creation loop's SOLE instrument source, by the four steps (F336 / CL-1416)

Session A11, worktree wt-A11, 2026-12-11. Cluster F336-CREATION-OFF-TABLE-SOURCE, row CL-1416
(defect 17 of `research/R-FABRIC-CONTRACT-2026-12-10.md` section 5.3, logged by amos-assistant
from A6's draft). Handed by amos-assistant on 2026-12-11: *"Hussain ruled "yes stick to the
design" (ledger addendum 1712): the fabric's targeting table is the creation loop's SOLE
instrument source. He also said it goes through the four steps BEFORE any build. Step 1:
measure what binding creation to the table does (instruments, families and timeframes lost; the
Q20 FX/commodity watch floor; shadow-slice challengers; A3's index-ordered cut at bb3a9cf9), and
break each option on our stores. If the research argues against the design, bring it back to me
and don't build."*

**The ruling, as recorded (addendum 1712).** *"CL-1416 — RULED by Hussain, 2026-12-11: "yes
stick to the design" (option a: the targeting table is the data gate's SOLE instrument source
for the creation loop, per amos_edge_prospecting_v4.yaml; creation stops hunting instruments
outside the table)."* Its stated cover: *"the Q20 watch floor (about 10 FX and 10 commodities
always screened and scored), the shadow-slice challengers (Q7), and A3's F322 cut by attention
index (bb3a9cf9)."*

**R2 check, before raising anything.** The ruling exists and is not re-asked. What step 1 must
check is what the DESIGN it points to says, because "stick to the design" binds to that text.

**Route (R4), the defect claim with its file and quote.** `scripts/loop_background.py` lines
3695-3698: *"cells whose instrument sits in the fabric's CURRENT targeting table move to the
front of their class queue, ranked by the table's own index — a reordering, never a filter"*.
The design, `amos_edge_prospecting_v4.yaml` line 35: *"the TARGETING TABLE is the data gate's
SOLE instrument source; the data gate stops choosing and starts receiving, otherwise
unchanged"*. Step 2 of the routing (the failing thing's own docstring) answers part of it.
`adaptive_apex/prospecting/targeting_table.py` lines 17-21 say the contract is built, and gated:
*"Q3 shadow-first (addendum 163): a table's mode is `shadow` until a cutover reference names the
PRE-REGISTERED comparison record that ruled the cutover. `sole_source` without that reference is
refused"*. Step 3 (the provenance and its scope) is the design's own ruling chain: addendum 163
Q3, *"SHADOW PHASE first. ... cutover to "sole instrument source" only when a PRE-REGISTERED
comparison (written before the phase starts) shows the table at least the incumbent's equal on
(a) data-gate ready rate and (b) edge-screen yield per look. Cutover is a research-lane,
phase-boundary event."* The pre-registration is `data/prospecting/cutover_preregistration.md`,
written 2026-09-01 before the first tick. Clause (a) applies: the code (a reordering) and the
design (sole source) are two owners that contradict, and that contradiction is the finding.

**Four-step: step 1 of 4**

## 1. Step 1 — break EVERY option alone, on our stores

Measurements: `research/data/R-CL1416/step1_measure.py`, read-only, over the live stores
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/` (fabric ledger, screen buckets,
universe snapshot, the targeting table, both machine universe files, `data/trials/kc4_pool.jsonl`)
and the RUNNING release's config (`releases/current/config/instrument_universe.yaml`,
`hunt_config.yaml`), day 2026-12-11. Output: `research/data/R-CL1416/step1_2026-12-11.txt`. Every
figure below is quoted from it (derived from data, store named). The F322 cut is reconstructed
with the logic of A3's `research/data/R-CL1403/measure_cut.py`, verbatim, which reproduces A3's
published class mix (equity 81, crypto 39).

### 1.0 What the table and creation hold today (measured 2026-12-11)

- **The table.** `targeting_table.json` generated 2026-12-11 by release r20261207-0ba5bb7:
  120 rows, *"mode": "shadow", "cutover_ref": null*. As shipped (volatility cut): equity 47,
  crypto 73. Under A3's F322 index cut (bb3a9cf9, not yet in a release): equity 81, crypto 39.
  Both cuts hold **0 forex, 0 commodity**. A3 measured forex entering at row 136 and spot metals
  at row 253 on the index (addendum 1706).
- **Creation's universe.** The hand file of the running release, plus the synced and discovered
  machine files, merged by `creation_universe_sync.merge_universes`: **1,258 instruments in 9
  classes. Every class hunts 5 intervals (1d, 8h, 4h, 1h, 15m), giving 6,290 cells.**
- **What creation tried in the last 30 days** (kc4_pool REGISTERED, 2026-11-11 to 2026-12-11):
  33,664 trials (21,385 S-BG strategy registrations) across 9 classes.
- **The consumer today, and a defect it carries.** `creation_universe_sync.attention_order`
  matches a cell to a row by *"str(cell.get("symbol", "")).split(".", 1)[0]"* (lines 199-201).
  The table names crypto by its base (`BTC-USD`), but equity and fx by the FULL vendor spelling
  (`SONY.US`, `EURUSD.FOREX`; the fabric's own universe nodes, `universe_u-2026-12-11.json`). So
  only crypto rows ever match. The creation loop's own log, `data/loop_state/bg_run.log`, three
  sweeps on 2026-12-10 and 2026-12-11: *"attention handoff: 365 cell(s) front-loaded from the
  targeting table (120 rows) across ['crypto']"*. That is 73 crypto rows × 5 intervals. **The 47
  equity rows have never been fronted.** Any sole-source filter built on this matcher would keep
  the table's crypto only. This defect is logged separately through the fault door (section 1.3).

### 1.1 What binding removes, by the measures the hand named

With the matcher corrected (full spelling OR base before the first "."):

| Measure | Table as shipped (vol cut) | Table under F322 (index cut) |
|---|---|---|
| Creation instruments kept, of 1,258 | **120 (9.5%)** | **120 (9.5%)** |
| Cells kept, of 6,290 | 600 (9.5%) | 600 (9.5%) |
| crypto kept, of 552 | 73 | 39 |
| equities_singles kept, of 637 | 47 | 81 |
| forex (28), commodities (17), fixed_income (2), real_estate (2), equities_screened (5), research proxies (4), research_only (11) | **0 of each** | **0 of each** |
| Hand-ruled instruments (`config/instrument_universe.yaml`) lost | 159 of 171 | 154 of 171 |
| Last 30 days' trials that stood on a table instrument | 3,540 of 33,664 (10.5%) | 4,216 (12.5%) |
| Trials by class lost: forex / commodities / equities_screened / fixed_income | 1,785 / 1,075 / 731 / 418, all | the same, all |
| Group A spot-route crypto on the table (43 approved+PASS) | 2 | **0** |
| BTC-USD, the one traded major | not on the table | not on the table |
| Timeframes | all 5 kept, on the kept instruments only | the same |
| Families | all 9 families seen in the window have some on-table trial | the same |

So binding removes about **90% of what creation hunts**. It removes **every** forex, commodity,
sukuk (SPSK), REIT (SPRE) and certified-fund (SPUS) cell. Under the F322 cut it also removes every
§8 Group A spot-route crypto, including BTC-USD. Families and timeframes survive only on the 120
kept instruments. The loss is in instruments and classes, not in families.

### 1.2 Each piece of the ruling's stated cover, measured

- **The Q20 watch floor does not reach creation.** Q20 is ruled (contract note section 4.1, his
  "yes"): *"a FLOOR on what the fabric WATCHES (screened and scored daily), not on what it hands
  to creation ... entry to the list stays on merit"*. A3's R-CL1403-1 (PROVISIONAL, addendum
  1706) builds no reserved table slots, on the same reading. Measured: 73 forex and 21 commodity
  instruments watched with a sentinel PASS today, **0 on either table**. Under sole source the
  floor keeps FX and commodity WATCHED, but creation never hunts them until their index out-ranks
  about 120 rows of equity and crypto. **The cover addendum 1712 names for missed markets does not
  cover creation, by Q20's own ruled words.** That is clause (a): two owners contradict.
- **Shadow-slice challengers reach creation only on PROMOTION.** The fabric ledger holds 154
  SHADOW records: challenges of forex/global/majors ×10, spot-route ×9, commodity spot-metals ×7,
  physical-etf ×7. Promotions on record are crypto only (board-admitted ×7, lookthrough-admitted
  ×6). A challenge scores a patch; it puts nothing on the table. On the record, FX reached the
  table on three days only (2026-11-22, 12-01, 12-03; contract note 5.2 (a)), each through a
  promotion into the focus. Commodity never has.
- **The F322 cut changes the mix but not the coverage.** It moves 34 rows from crypto to
  equity, so it **removes** the two spot-route rows the vol cut kept. It leaves FX and commodity
  at 0 (A3's own LIMIT: *"The cut fix does not table FX or commodity today"*).

### 1.3 A defect found on the way, through the door

`attention_order`'s base-only match (1.0) means the table's equity rows have never reached
creation's front, on today's code. This is a defect in the very consumer F336 binds, so it is
logged through `tools/log_fault.py` (draft then write) and joined to F336. Any option below
inherits the fix.

### 1.4 Each option, broken alone

**O-A — filter now, unconditionally: creation hunts only the current table's instruments.**
- Holds: it is the literal reading of addendum 1712's parenthesis, *"creation stops hunting
  instruments outside the table"*, and the smallest change (one filter where `attention_order`
  is called).
- Breaks: (i) **It re-opens a settled ruling, by name.** Q3 (addendum 163) rules cutover "only
  when a PRE-REGISTERED comparison ... shows the table at least the incumbent's equal". The
  pre-registration says *"changing it after the phase starts is a KC4-countable re-ruling, not an
  edit"*. The built constructor refuses a `sole_source` table without a `cutover_ref`. O-A
  cuts over with no comparison, which is the design's own refusal written around. (ii) 90% of
  creation's cells go, and all forex, commodity, sukuk, REIT and certified-fund cells with them
  (1.1). (iii) Under the F322 cut, BTC-USD and every Group A spot-route crypto leave creation.
  These are the only crypto §8 lets the estate trade. (iv) Its cover is not cover: the Q20 floor
  is ruled to be on watching, not handing (1.2). (v) The hand-ruled instruments (SPUS, SPSK,
  SPRE, the 28 forex majors) could only stay by Hussain's PIN (P-R29), and nothing can write a
  PIN today (C-G12, CL-1409, F327). (vi) Small N: the table is 120 instruments, so one day's
  index noise swaps whole patches in and out of creation's reach (the 2026-12-09 five-patch swap
  with no promotion, contract note 5.2 (b)).

**O-B — the design's contract as built: creation filters to the table ONLY when the table's
`mode` is `sole_source` with a `cutover_ref`; build the pre-registered comparison and run it at
the phase boundary.**
- Holds: it is the design end to end: the placement ruling (sole source), Q3 (shadow first, then
  cutover on the comparison) and the pre-registration as written. It re-opens nothing. It fills
  an unbuilt intent the estate already carries: the `MODES` seam and the constructor's refusal
  exist, but `load_targeting_rows` drops `mode`, so no consumer could ever see a cutover. The
  phase calendar exists (`phase_calendar.phase_of`, a quarter, a priori and UNRULED), so 2026-Q4
  ends 2026-12-31 and the first boundary is the 2027-01-01 tick.
- Breaks: (i) Creation is not bound today. It is bound at 2027-01-01 at the earliest, and only if
  the table wins on both criteria. (ii) **2026-Q4 is not a clean phase for the table.** Release
  r20261207 changed two index terms mid-phase (contract note 5.2 (b), R-CL729-1 provisional).
  F322, F324 and F325 change the cut, the seed and the synced universe within the phase. A
  comparison over Q4 measures a moving table. (iii) The pre-registration's own stated gaps: "the
  phase boundary date is not yet ruled", and the incumbent's per-tick candidates must be
  reconstructed from `hunt_config` and `bg_progress`. (iv) The comparison is a new research-lane
  computation with a decision rule. The rule is pre-registered, so it is not a NEW NUMBER, but
  the attribution (overlap counts for both) needs a measurement leg of its own. (v) If the
  table wins and the flip happens, every break in O-A from (ii) to (v) lands then. O-B moves them
  to the boundary and makes them conditional on evidence; it does not remove them.

**O-C — filter now, with carve-outs: the table, plus the hand-ruled file, plus the Q20 floor
classes, plus the traded majors.**
- Holds: it keeps BTC-USD, SPUS, SPSK, SPRE and the forex majors in creation.
- Breaks: (i) Every carve-out is creation hunting outside the table, which is what 1712 rules
  out. "SOLE" with exceptions is a second source by another name. (ii) It still re-opens Q3, like
  O-A. (iii) The carve-out list is a new decision a builder would be making, which is a
  governance call (S10).

**O-D — the status quo: the table reorders, never filters.**
- Holds: no coverage lost.
- Breaks: it is the reading 1712 ruled against. Kept as the baseline every option is measured
  against, not as a candidate.

### 1.5 Step-1 summary (no recommendation yet; that is step 3)

On our stores, binding creation to today's table keeps 120 of 1,258 instruments (9.5%). It
keeps no forex, commodity, sukuk, REIT or certified fund, and under F322 no Group A spot-route
crypto and not BTC-USD. The cover addendum 1712 names does not reach creation: the Q20 floor is
ruled to be on watching, not handing, and shadow challengers reach the table only on promotion,
which on record has been crypto only. **The design 1712 points to does not say "filter now".**
Its own Q3 ruling and the built constructor gate sole source on a pre-registered comparison at a
phase boundary, and that comparison has never been built. So the research does not argue against
the design. It argues against reading the ruling as an immediate, ungated filter (O-A), because
that reading re-opens Q3. Whether 1712 meant O-A (an immediate cutover that overrides Q3 and the
pre-registration) or O-B (the design's gated cutover) is a question about his ruling, not
something a builder can decide. It goes back to amos-assistant before any build. Separately, the
consumer's matcher (1.0) is a defect whichever reading stands.

**Four-step: step 2 of 4**

## 2. Step 2 — research at each break, graded, quoted from full text

Fetched 2026-12-11 by a research leg working from this session. How the text was read: each PDF
was converted to text through a public text proxy, and the quotes are extracts from that full
text, capped at about 125 characters. They are not hand-checked transcriptions, and are marked
where cut short. Grades follow addendum 411. No A-grade source covers this exact rule, a selector
cut over on two point estimates. Every source bears by analogy unless marked direct.

| Grade | # | Source | Seller / standing | Verbatim, with location | Bears on |
|---|---|---|---|---|---|
| A | S1 | Nosek, Ebersole, DeHaven, Mellor, "The preregistration revolution", PNAS 2018, https://pmc.ncbi.nlm.nih.gov/articles/PMC5856500/ | Center for Open Science (runs a preregistration registry) | *"Preregistration distinguishes analyses and outcomes that result from predictions from those that result from postdictions."* (abstract); preregistration *"does not eliminate the possibility of poor statistical practices, but it does make them detectable."* (Challenge 2) | O-A breaks (i): cutting over with no comparison turns the cutover into a postdiction. O-B keeps the 2026-09-01 pre-registration a prediction |
| C (unpublished manuscript; sells nothing) | S2 | Gelman & Loken, "The garden of forking paths", 2013, https://sites.stat.columbia.edu/gelman/research/unpublished/p_hacking.pdf | academic | *"A multiple comparisons problem does not have to come from 'fishing'"* (section 4.3) | The pre-registration's own clause, *"changing it after the phase starts is a KC4-countable re-ruling"*. Shapes the reading only; not leaned on |
| A | S3 | Sculley et al., "Hidden Technical Debt in Machine Learning Systems", NeurIPS 2015, https://proceedings.neurips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf | Google | *"CACE principle: Changing Anything Changes Everything."* (section 2); *"hidden feedback loops, in which two systems influence each other indirectly through the world."* (section 4) | O-A breaks (ii) and (iii): a sole-source switch changes what creation spends on, and the table is fed by creation's own outcomes (the fabric ledger's hand-down), a loop a one-quarter comparison may not show |
| A, direct | S4 | Breck, Cai, Nielsen, Salib, Sculley, "The ML Test Score", IEEE BigData 2017, https://research.google.com/pubs/archive/aad9f93b86b7addfea4c419b9100c6cdd26cacea.pdf | Google | *"Models are tested via a canary process before they enter production serving environments"*; *"turn up new models gradually, running old and new models concurrently."* (Infra 6); *"Models can be quickly and safely rolled back to a previous serving version."* (Infra 7) | The design's shadow-first Q3 is this practice. O-B keeps old and new running together, and the `mode` flip keeps a rollback. O-A has no concurrent run |
| B, ARGUES THE OTHER WAY | S5 | Johari, Pekelis, Walsh, "Always Valid Inference", arXiv:1512.04922v3, https://arxiv.org/abs/1512.04922 | Pekelis and Walsh worked with Optimizely, which sells A/B testing; the method ships on a commercial A/B testing platform (the leg quoted *"a large commercial A/B testing platform"*; the re-fetch checker read the abstract as "large scale", so the exact words are unconfirmed and not leaned on) | *"The incentive to continuously monitor experiments is strong because the opportunity cost of longer experiments is large."* (section 1); *"the user must choose n to trade off power against the opportunity cost of waiting for more samples."* (section 3) | Against O-B: a full quarter carries an opportunity cost, which here is the instruments creation keeps hunting while the table waits. It does NOT support O-A: its remedy is a sequential test designed in advance, never a switch with no test |
| B, abstract-only, NOT USED | S6 | Scott, "Multi-armed bandit experiments in the online service economy", ASMB 31 (2015) 37-49, https://research.google/pubs/pub42550/ | Google | abstract-only: *"the cost of experimenting is dominated by opportunity cost rather than the cost of obtaining experimental units."* | NOT USED: read at abstract depth only. It argues the same way as S5 and is not leaned on |
| A, direct | S7 | Dmitriev, Gupta, Kim, Vaz, "A Dirty Dozen", KDD 2017, https://www.microsoft.com/en-us/research/uploads/prod/2020/08/2017-08-KDDMetricInterpretationPitfalls.pdf | Microsoft experimentation team | *"we cannot assume that we did not impact the underpowered metric"* and, with low power, *"the observed change of the metric will be exaggerated."* (section 5.4) | The rule's form: a point-estimate comparison with no interval can pass or fail on noise when N is small. The table's share is 10.5% of trials (step 1, 1.1). Step 4 measures this |
| A | S8 | Crook, Frasca, Kohavi, Longbotham, "Seven Pitfalls", KDD 2009, https://exp-platform.com/Documents/2009-ExPpitfalls.pdf | Microsoft experimentation platform | *"The confidence interval provides a range of plausible values for the size of the effect."* (section 4) | Same as S7: a bare `>=` reports no range |
| A | S9 | "Design, data monitoring and analysis of clinical trials with co-primary endpoints: a review", J Biopharm Stat, https://pmc.ncbi.nlm.nih.gov/articles/PMC6135538 | academic | *"the Type II error rate increases as the number of endpoints being evaluated increases."* (section 1); *"80% × 80% =64%"* for the joint effect, assuming zero correlation (section 3.1) | The rule needs BOTH criteria, so its pass chances multiply. A truly better table can still be held, and, by our own arithmetic (not the source's), a truly equal one passes about a quarter of the time if the two criteria are independent |

**What the research changes against step 1.**
- **For O-B (the gated cutover):** S1, S4 and S3 support the design's shadow-first, pre-registered
  cutover with a rollback, which is O-B. Nothing found supports a cutover with no comparison
  (O-A). The one source that argues the other way (S5) argues for a SHORTER, designed sequential
  test, not for none.
- **Against the rule as pre-registered:** S7, S8 and S9 say the 2026-09-01 decision rule (two
  point estimates, both must hold, ties pass, no interval) may be noisy at our sample sizes. A
  truly worse table could cut over, and a truly better one could be held. No fetched source gives
  this rule's error rates, so step 4 measures them at our scale. Changing the rule is a
  KC4-countable re-ruling (its own words), so a weakness found here goes to Hussain and is not
  edited.
- **O-C** (carve-outs) gains nothing from the research: every carve-out is a second source.

**Four-step: step 3 of 4**

## 3. Step 3 — refine, and the recommendation

**Refinement.** No option is added. Steps 1 and 2 leave four options: O-A (filter now), O-B (the
design's gated cutover), O-C (filter now, with carve-outs) and O-D (the baseline). Two things are
refined, and neither is a new option:
- **O-B's reader.** `load_targeting_rows` drops `mode` (step 1, O-B). O-B needs the creation
  consumer to read `mode` and `cutover_ref`, and to filter only on `sole_source` with a reference.
  That is the contract as already built, and it adds no new number.
- **O-B's rule is taken as pre-registered.** Step 2 (S7-S9) says the two-point-estimate rule may
  be noisy. That is NOT refined here, because changing the rule is *"a KC4-countable re-ruling,
  not an edit"* (the pre-registration's own words). Step 4 measures the rule's error rates at our
  scale, and the result is reported to Hussain beside this recommendation. It is not acted on.

**Pooling, fixed before any prediction.** Each criterion is pooled over the full phase per
source, as the pre-registration says (*"each computed over the FULL phase, no partial reads"*).
It is not computed per class or per cell.

**RECOMMENDATION: O-B — read addendum 1712 as the design's gated cutover.** The fabric's
targeting table becomes creation's sole instrument source when the pre-registered comparison
(2026-09-01) shows the table at least the incumbent's equal over one full phase. The cutover is a
phase-boundary event that flips `mode` to `sole_source` with a `cutover_ref`. Until then the table
reorders creation's queue (it now matches equity and fx too, CL-1431) and filters nothing.

**The reason, from steps 1 and 2.**
1. **"Stick to the design" binds to the design's text**, and that text gates the cutover (Q3,
   addendum 163; the constructor refuses `sole_source` without `cutover_ref`). O-A writes around
   both and re-opens Q3 by name (step 1, O-A (i)). O-B re-opens nothing.
2. **The measured cost of O-A is large and lands now.** It keeps 120 of 1,258 instruments
   (9.5%). It drops every forex, commodity, sukuk, REIT and certified-fund cell. Under the F322
   cut it drops BTC-USD and every Group A spot-route crypto. And its named cover does not reach
   creation (step 1, 1.1 and 1.2). O-B moves that cost to a boundary and makes it conditional on
   evidence.
3. **The research supports a shadow-first, pre-registered switch with rollback (S1, S3, S4)**, and
   no source supports a switch with no comparison. The one source that argues the other way (S5)
   argues for a shorter designed test. That is a possible re-ruling of the rule, which is
   Hussain's to make, and it is not grounds for O-A.
4. **O-C is O-A with a second source** and a builder's carve-out list, which is a governance call
   (S10).

**What would change this recommendation:** Hussain stating that 1712 was meant to override Q3,
which is O-A, his call. Step 4 cannot change it in O-A's favour. If step 4 finds the pre-registered
rule uninformative at our N, that is a finding about O-B's gate, carried to him as a separate
question (§46.3 or a re-ruling of the pre-registration), never as a reason to cut over without a
gate.

**Four-step: step 4 of 4**

## 4. Step 4 — pre-registration

Written and committed BEFORE the gate is written into the tree or run. The gate,
`scripts/mc_r_cl1416_1_cutover_rule.py`, is committed alone after this, then run, and the results
cite this commit.

**Question.** At the scale our stores run at, can the 2026-09-01 pre-registered cutover rule tell a
better table from a worse one? The rule is: cutover iff the table's point estimate is >= the
incumbent's on BOTH (a) data-gate ready rate and (b) yield per look, over one full phase, with ties
passing. This tests O-B's gate. It does not re-run the cutover comparison and it does not change the
rule.

**Inputs, measured by the gate at run time from the live stores, read-only (derived from data):**
- (a) `data/loop_state/bg_data_gate.json` records: incumbent = every record, table = records whose
  instrument is on today's `targeting_table.json` (matched through `row_symbols`/`lookup`), and
  the rate = `ready` true.
- (b) the timing judge's BG batches (`judgement_record.reconcile`) for strategies spawned
  2026-10-01 to 2026-12-11: incumbent = every judged strategy, table = those on today's table, and
  the rate = `final_pass`.
- **Stated proxy (R1):** today's table stands in for each tick's (the fabric keeps no table
  history), and the window is 71 days of 2026-Q4. These inputs SIZE the simulation (N and base
  rate). They are not the cutover read.

**Simulation (chosen a priori).** One phase = 92 days. N for (b) is the window's N scaled by
92/71. N for (a) is the record count, since the gate re-reads each cell. The table's true rate is
the incumbent's measured rate × (1 + d) on both criteria, for d in {-0.20, -0.10, 0, +0.10,
+0.20}. Binomial draws: the table's draws are a subset of the incumbent's, so overlap counts for
both, which is the pre-registration's own attribution. 2,000 phases per (seed, d). Seeds: fixed
1416 and 1712, plus a fresh seed, the run day as YYYYMMDD.

**Criteria, fixed now (chosen a priori; ±20% is the smallest relative difference worth acting on
for a source swap that moves 90% of creation's cells):**
- **C1, discrimination:** P(cutover | table 20% worse on both) <= 0.05, on every seed.
- **C2, power:** P(cutover | table 20% better on both) >= 0.80, on every seed.
- **C3, the equal case:** P(cutover | equal) is REPORTED with no threshold. It is the rule's own tie
  policy, not a defect.
- **PASS** = C1 and C2 hold on every seed. **RED plant** `--plant-coinflip` (a fair coin per
  phase) must fail C1 on at least one seed. If it does not, the gate is broken and its result is void.

**What each outcome means for the ask, stated before the run.**
- **PASS:** O-B's gate is informative at our N. The recommendation (O-B) stands as is.
- **FAIL on C1** (a worse table cuts over too often): the recommendation stays O-B. A separate
  question goes to Hussain alongside it: whether the pre-registered rule should carry an interval
  (a re-ruling of the pre-registration, KC4-counted).
- **FAIL on C2** (a better table is held too often): the same, with the cost being delay, not a
  bad cutover.
- No outcome makes O-A the recommendation (step 3).

## 5. Results of the pre-registered gate (pre-registration 6081706c, gate d4d10c95)

Run 2026-12-11. Command: `py -3.14 scripts/mc_r_cl1416_1_cutover_rule.py --live <live root> --fresh
20261211`. Records: `artifacts/gates/r_cl1416_1_cutover_rule_2026-12-11.json` and, for the RED plant,
`artifacts/gates/r_cl1416_1_cutover_rule_red_2026-12-11.json`.

**Outcome: FAIL on C2. C1 holds. The RED plant reads RED-AS-EXPECTED, so the gate is live.**

| P(cutover), 2,000 phases | 20% worse | 10% worse | equal | 10% better | 20% better |
|---|---|---|---|---|---|
| seed 1416 | 0.000 | 0.000 | 0.254 | 0.535 | 0.546 |
| seed 1712 | 0.000 | 0.0005 | 0.2495 | 0.500 | 0.533 |
| seed 20261211 | 0.000 | 0.000 | 0.248 | 0.5275 | 0.5545 |

- **C1 holds on every seed:** a table 20% worse on both criteria never cuts over (0.000 ≤ 0.05).
- **C2 fails on every seed:** a table 20% better on both cuts over only 0.53-0.55 of the time
  (< 0.80). Under the pre-registered rule, a better table would be held at the boundary about
  half the time.
- **C3, the equal case:** 0.25, the rule's tie policy over two criteria.

**Why, from the measured inputs (derived from data, the live stores, 2026-12-11):** (b)'s base
rate is 0.35% (7 passes in 2,019 judged strategies in the window; the table's share is 182). Over
a 92-day phase the table expects about one pass, so its yield per look is mostly 0 or 1 pass. The
`>=` with ties passing then turns on whether that one pass happens. (a) is well powered (4,539
cells, 425 on the table), so it is (b) that fails C2. This is the low-power case S7 describes.

**The partial proxy read, stated because it was measured and must not be hidden (NOT the cutover
read: today's table stands in for each tick's, over 71 of 92 days):** on the table, the ready rate
is 0.565 against the incumbent's 0.738, and the yield per look is 0 of 182 against 7 of 2,019.
On both proxies the table is BELOW the incumbent. If that held over the full phase, the
pre-registered rule would hold the table in shadow (no cutover) at the 2027-01-01 boundary.

**What this does to the recommendation, as section 4 said before the run.** The recommendation
stays O-B. A separate question goes to Hussain alongside it, because C2 failed: the pre-registered
rule is underpowered on (b) at our N. A better table would be held about half the time, at the
cost of delay rather than a bad cutover. Whether the pre-registration should be re-ruled (for
example a longer phase for (b), or an interval in place of a bare `>=`) is his to decide,
KC4-counted. Nothing here edits it.

*Dated note, 2026-12-18 (session A11, F336 / CL-1416, R-CL1416-1 Q2):* section 5's C2 FAIL is true of the reading
of (b) that gate d4d10c95 used, the timing judge's `final_pass`. That reading is NOT the pre-registration's. The
2026-09-01 file words (b) as *"Edge-screen episodes ... that found edge concentration meeting the screen's own
recorded threshold, divided by episodes run"*. Section 4 above called today's table a stated proxy. It did not
flag the (b) reading as a departure from the words, and that was a miss. Measured by its words, (b) is powered:
gate 41e118d1 PASSES C1 and C2 on every seed, and its RED plant, the judge reading, reproduces this section's 0.53.
Section 5 and its records stand as a measurement of the judge reading. The "underpowered on (b)" conclusion, and
the Q2 framing that rested on it, are superseded by `research/R-CL1416-2-cutover-power.md` sections 1 and 5. Checked by re-measuring
both readings on the same stores and the same harness.
