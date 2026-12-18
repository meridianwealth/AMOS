# R-CL1436-1 — a crowding measure that works, for the attention index (F341 / CL-1436)

Session A1, worktree wt-A1, 2026-12-18. Hand F341-INDEX-CROWDING-ABSENT (batch B-2026-12-18,
Hussain "approved"). Row CL-1436, logged on Hussain's word of 2026-12-11: *"log it with research
into a crowding measure that works"* (vault `05-build/open-items.md`, CL-1436 row). Research
only until the build section; the build is PROVISIONAL on this note (ledger 0766b79b).

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

**Simulation leg:** scripts/mc_r_cl1436_1_crowding_wiring.py

## Route (R4)

**The claim** (CL-1436, vault `05-build/open-items.md`): *"`scripts/run_prospecting.py` leaves
crowding UNMEASURED in the index since tick 2026-09-02d because the shipped measure reads
semantic-patch sector comovement, not arbitrage crowding, and no replacement measure was
researched"*.

1. **Cached data** — measured below (section "Measured on this tree"): the ratified v2 measure
   is computable TODAY on 187 family-patch cells covering 15 of 54 patches, which hold 1,112 of
   the 1,187 instruments. So "unmeasurable" is not why the term is absent.
2. **The failing thing's own docstring** — `adaptive_apex/prospecting/crowding.py`: *"Crowding
   v2 — Lou-Polk comomentum on RESIDUAL returns, benchmark-netted, gated by planted worlds.
   Ratified by Hussain 2026-09-02 (fabric ledger addendum 178); supersedes the raw-return v1
   whose live tick read sector membership as crowding."* And: *"the planted harness ... must
   pass ... and the gate record must exist before any index consumes this term."*
3. **Provenance and its scope** — `data/prospecting/crowding_gate.json`: `"passed": true`,
   `"run_on": "2026-09-02"`, `"n_seeds": 60`. The gate is OPEN. By clause (c) the tick's
   "UNMEASURED" declares an absence; it explains nothing about why.
4. **Who consumes the value** — `attention_index.PatchEvidence.crowding` (*"None = unmeasured
   (0.0, gap declared)"*). Grep of `adaptive_apex/`, `scripts/`, `tools/` on 2026-12-18:
   `rolling_residuals`, `comomentum`, `quintile_score`, `crowding_index_term` have NO caller
   outside `crowding_harness.py` and `tests/test_crowding_planted_worlds.py`. Nothing writes
   `PatchEvidence.crowding`.
5. **The store** — `fabric_ledger.jsonl` INDEX_VALUE rows: *"crowding reads 0.0 on 4,724 of
   4,731 index rows"* (`research/R-FABRIC-CONTRACT-2026-12-10.md` section 5, C-O13).
6. **The ledger** — answers. Addendum 173 (2026-09-02): v1 *"the proxy measures sector
   comovement, not arbitrage crowding"*, term *"stays DECLARED UNMEASURED"*. Addendum 178, SAME
   DAY: *"Crowding v2 per the ratified Lou-Polk rebuild: gate passed on 60 fresh seeds, term
   armed for boundaries"*, and *"the tilt applies at BOUNDARIES ... the quintile needs >= 10
   own-history boundary values"*.

**Clause (a), a contradiction between two owners, IS the finding:** the row (and the tick's
comment at `scripts/run_prospecting.py` *"Crowding stays UNMEASURED in the index: tick
2026-09-02d showed the sector-comovement artifact"*) describe the state after addendum 173;
addendum 178 replaced the measure the same day and "armed" it, but no boundary caller was ever
written. The row's *"no replacement measure was researched"* is stale: a replacement was
researched, ratified and gated. What was never built is its caller. **Step 6 answered.**

## Differential

- **G1: the measure is wrong** (the row's reading): v2 still reads sector comovement. Evidence
  against: the gate's world A (sector comovement, no crowding) reads -0.001 +- 0.021, and the
  necessity diagnostics show raw v1 at +0.60 in the same world (`crowding_gate.json`).
- **G2: the measure is right and unreached** — no caller computes the family-patch cells at a
  boundary, stores them, or writes `PatchEvidence.crowding`. Evidence for: the grep in Route
  step 4; the 4,724 zeros.
- **G3: the measure is unreachable on our data** — too few members or too short history.
  Evidence against: 187 cells measurable at 2026Q4 (measured below).
- **G4: the ratified design has a hole a caller cannot fill without new choices** — v2's unit is
  the family WITHIN a patch, the index is per PATCH; "selected" is defined against a trial
  registry that has no "selects" field; the own-history needs 10 boundary values that at a
  quarterly boundary arrive in 2029. Evidence for: all three are measured below.

G2 and G4 both hold and are what separate this row from a wiring-only fix: the caller needs
three choices the ratification did not make. G1 and G3 are refuted on the record and the stores.

## Gap

**Missing:** a boundary caller for the ratified crowding v2 — something that, once per phase,
measures each family-patch cell on the instruments the family selects, scores it, folds the
cells into one per-patch crowding value, records it, and hands it to `PatchEvidence.crowding` on
every tick of that phase. **What the system does today in its absence:** every patch enters the
index with crowding 0.0 and the gap declared; the index ranks every patch as though none were
crowded, and C-O13 grades unmet.

## Classification

A NEW NUMBER in a decision path (the index orders attention): the selection definition, the
history construction and the patch fold are choices the ratification (addendum 178) did not
make. Not money, not a venue order, not the universe, not compliance, not an append-only
rewrite. **By the delegation interval: park for the sitting — and by ledger 0766b79b, build it
PROVISIONAL on a READY four-step note** (the ask R-CL1436-1, routed to amos-assistant). The
ratified parts (residualisation, benchmark, quintile-against-own-history, (1 - q)^1, hygiene,
the gate) are not re-opened.

## Pre-mortem

Assume the wired term failed in a month. Why?
1. It penalised patches by NOISE: a persistent statistic ranked against overlapping history sits
   at its extremes (arcsine law), so random patches lose up to 99.9% of their index.
2. It penalised SELECTION, not crowding: presence hits are chosen on past returns, so the
   selected set comoves by construction (the v1 failure in a new form).
3. It flapped: recomputed every tick, the focus chased it (ratified against: boundaries only).
4. It hid behind a single family: a max-fold let one noisy cell crush a whole patch.
5. It silently read the live tree's cache from a worktree or a test (a determinism leak).

## Measured on this tree

Read-only, on the live stores (`data/prospecting/universe_u-2026-12-18.json`,
`data/prospecting/presence_records.json` tier `recut` with `present` true,
`data/cache` daily closes -> ISO-week last close -> weekly log returns). Factors: market =
equal-weight weekly return of the asset class's members, segment = equal-weight of the patch
(the gate record's *"market + segment (two-factor rolling OLS)"*). Scripts and outputs:
`research/data/R-CL1436-1/measure2.py`, `summ.py`, `m2.json`, `step1_summary.txt`,
`measure3_placebo.py`, `m3_placebo.json`, `step1_placebo.txt` (each measure script writes its
JSON to stdout, redirected to the `.json` beside it; `summ.py m2.json` prints the summary).

- Universe 1,187 nodes in 54 patches; 953 instruments with a cached weekly series.
- 577 family-patch cells carry a present hit; 190 have >= 3 selected and >= 3 non-selected
  (`MIN_MEMBERS = 3`); 187 are measurable at the 2026Q4 boundary with 107 complete weeks
  (52 beta + 52 comomentum + 3); they cover **15 patches**. Median selected set: 10.
- Current (2026Q4) v2 values: mean -0.005, median -0.001, sd 0.097, range -0.407..+0.365;
  90 of 187 positive. Historical (16 quarterly boundaries back to 2023Q1): mean +0.008,
  sd 0.106, n 2,787.
- **Adjacent-quarter correlation of a cell's value: 0.91** (2,785 pairs): a 52-week window
  stepped by 13 weeks shares 75% of its weeks.

## 1. Step 1 — break every option alone, on our stores

Each option is the whole caller; the ratified parts are common to all of them except O-E.

| Option | What it is | Break, measured |
|---|---|---|
| **O-A** keep unmeasured (today) | `PatchEvidence.crowding` stays None | C-O13 unmet; 4,724 of 4,731 index rows read 0.0 (contract note section 5). No patch is ever penalised. |
| **O-B** v2, the history STORED live, one value per cell per phase | the ratification read literally: quintile only after 10 stored boundary values | phase = calendar quarter (`phase_calendar.PHASE_BASIS`); first stored value 2026Q4, the tenth 2029Q1. **Zero influence for 9 phases (~27 months).** C-O13 stays unmet into 2029. Not a break of correctness; a break of the row (the term stays absent). |
| **O-C** v2, the own history BACKFILLED from the cache at the past phase boundaries, today's selection | at each boundary, the cell's value at the 15 prior quarter starts, each strictly trailing | 186 cells scored, 15 patches. **Quintile distribution 58 / 30 / 18 / 35 / 45 against 37.2 expected each** (`step1_summary.txt`): U-shaped, the arcsine signature of a persistent series (0.91) ranked against overlapping history; pre-mortem 1. Hindsight: today's selection is applied to past windows (a fixed basket's history, not the family's selection then); no outcome label enters. |
| **O-D** v2, ranked across CELLS at the boundary (cross-section, no own history) | quintile of the cell among all cells now | a rank forces 20% into the top quintile whether or not anything is crowded; the top quintile is class-skewed: commodity 5 of 9 cells, equity 20 of 112, crypto 9 of 49, forex 4 of 17. Re-opens the ratified step 4 (own history). |
| **O-E** raw v1 patch comovement | the withdrawn proxy | carried from ledger addendum 173 (tick 2026-09-02d flipped focus to single-instrument patches) and the gate record: raw v1 reads +0.60 in the no-crowding sector world A. Broken; kept only for completeness. |
| **O-F** placebo: the selected set against 200 random same-size subsets of the same patch, now | percentile of the selected set's mean pairwise residual correlation | 187 cells; **quintiles 27 / 27 / 37 / 34 / 62 against 37.4 expected** (`step1_placebo.txt`, seed 1436): selected sets comove MORE than random subsets. That is either crowding or selection on past returns (pre-mortem 2): the stores cannot separate them. Also re-opens ratified steps 3 and 4. |

**Patch fold** (needed by B, C, D, F; the ratification is silent):

| Fold | Break, measured (on O-C's scores) |
|---|---|
| **P1** mean of the measured cells, weighted by selected-set size | terms 0.19 (equity/US/semis) to 0.85 (equity/US/tech) across the 15 patches; no patch removed. |
| **P2** max over the cells | 14 of 15 patches hold a cell at quintile 5 or 4; under O-C 13 of 15 sit at max 1.00, so (1 - 0.999) = 0.001 multiplies nearly every measured patch: the fold penalises measurement, not crowding (pre-mortem 4). **Broken.** |

**What step 1 leaves standing:** O-A (correct, absent), O-B (correct, absent until 2029), O-C
(present, at risk of noise and selection), O-F (present, at risk of selection, re-opens a
ruling); P1 only. O-D and O-E and P2 are broken on the stores. Neither the U-shape (O-C) nor the
excess in O-F can be read as noise or as crowding from the stores: **indistinguishable states,
so the simulation of step 4 must plant both**.

## 2. Step 2 — research at each break, graded, quoted from full text

Sources fetched 2026-12-18 by this session (a research leg returned abstract and snippet depth
only; nothing it returned is used unless re-read here in full text).

| Source | Depth read | Grade | Bears on |
|---|---|---|---|
| Lou, D. and Polk, C., "Comomentum: Inferring Arbitrage Activity from Return Correlations", RFS 35(7), 2022 — accepted version, https://researchonline.lse.ac.uk/id/eprint/109318/1/Comomentum.pdf | FULL TEXT (pdftotext) | **A** (peer-reviewed; robustness incl. strictly out-of-sample, Table IV) | the measure (all options), O-C / O-B history, O-F |
| Barroso, P., Edelen, R. M. and Karehnke, P., "Crowding and Tail Risk in Momentum Returns", JFQA 57(4), 2022 — SSRN 3045019 version of 2020-10-17, https://www.amf-france.org/fr/sites/institutionnel/files/private/2022-04/1_paul_karehnke_article.pdf | FULL TEXT of the working-paper version, not the published one | **A** (peer-reviewed; the published text may differ) | the sign of the penalty; argues the other way on tail risk |
| Baltas, N., "The Impact of Crowding in Alternative Risk Premia Investing", FAJ 75(3), 2019 | ABSTRACT ONLY (paywalled; first circulated by Goldman Sachs, a seller of ARP products) | would be B | **NOT USED** — abstract-only. Carried as **E**: its divergence/convergence split is worth pre-registering |
| Our stores (section "Measured on this tree" and step 1) | — | D | every option |

**Lou-Polk, the construction (verbatim):** *"At the end of each month, we sort all stocks into
deciles based on their previous 12-month returns (skipping the most recent month). We then
compute pairwise abnormal correlations using 52 weekly (Friday to Friday) returns for all stocks
in each decile in the portfolio ranking period."* And: *"we industry-adjust all returns using the
Fama-French 30 industry portfolios as well as control for the Fama-French three factors ... Note
that we do not assume that stocks have constant Fama-French betas ... following Lewellen and
Nagel (2006), we allow betas to vary by estimating rolling-window regressions"*. This is v2's
steps 1 and 3 (ratified); it confirms the design, not a change.

**Lou-Polk, how the quintiles are formed (verbatim):** *"We then classify all months into five
groups based on"* comomentum — the full monthly series 1965-2015 (*"Full Sample: 1965-2015"*,
their Table III), roughly 600 monthly values from a DECILE of the CRSP cross-section, with a
strictly out-of-sample variant (*"measuring performance in a strictly out-of-sample fashion as
in Goyal and Welch (2008)"*). **At the break of O-C and O-B:** our own history is 10-15
quarterly values on a selected set of median 10 instruments. Lou-Polk's quintile breakpoints
rest on ~40 times as many time points, each from hundreds of stocks; nothing in the paper speaks
to a quintile on 10 overlapping values. Their result is about the TIME SERIES of one strategy's
crowding: *"the post-formation monthly momentum return is 1.06% per month lower ... when
comomentum is in the highest quintile compared to the lowest quintile"* and *"Year 2 ... 1.08%
per month lower"*, so a slow tilt over years one and two (v2's ratified step 4) is what the
evidence supports.

**Lou-Polk on selection-induced comovement (break of O-F):** *"One concern is that arbitrageurs
begin trading only after the momentum characteristic is observed. That concern is mitigated by
the fact that we measure the momentum characteristic based on a relatively long ranking period
of one year."* They select on past returns too, and handle common movement by the factor
controls and by comparing a strategy against ITSELF over time — never against random subsets
at one date. O-F's excess (62 of 187 top-quintile) is therefore exactly what Lou-Polk's design
avoids reading as crowding: selected-on-returns sets comove at a date for reasons that include
the selection. The time-series reading (O-B) differences that out; a cross-section at one date (O-D, O-F)
does not. O-C sits between: it applies TODAY's selection to past windows, so if selection
inflated comovement it would inflate the current value against its own history. On our stores
it does not show: current mean -0.005 against historical +0.008 (step 1), but the stores cannot
bound it, so step 4 plants it.

**Barroso, Edelen and Karehnke, arguing the other way (verbatim):** *"our empirical analysis
generally finds a negative relation between crowding proxies constructed from institutional
holdings and expected crash risk. Thus our analysis casts both theoretical and empirical doubt on
crowding as a stand-alone source of tail risk."* But on MEANS they agree: *"We find strong
evidence that crowding predicts negatively mean momentum returns, which is consistent with
theoretical prediction under all belief specifications considered."* And of Lou-Polk: *"our
results on unanticipated momentum capital and momentum returns are generally consistent with
these findings, but we do not attribute momentum's crashes to crowding."* **Bearing:** the
penalty is justified as an EXPECTED-YIELD tilt (lower mean returns from crowded edges, which is
what the attention index ranks: expected objective gain per unit cost), not as a crash guard.
Our index already uses it that way; no option is changed, but the note must not claim tail
protection.

**What no source settles, carried to step 4 as worlds:**
1. a quintile on 10-15 overlapping quarterly values (O-B, O-C) under a persistent NULL — our
   0.91 — reads extremes by noise (the arcsine law); no source tests it, so the simulation must;
2. selection on past returns with no crowding (O-F, and O-C's current value);
3. the divergence/convergence sign (Baltas, NOT USED, E) — not simulated here; recorded as a
   limit: the ratified (1 - q)^1 penalises every family alike.

## 3. Step 3 — refine, and the recommendation

**Standing after steps 1 and 2:** O-A (absent), O-B (absent until 2029Q1), O-C (present; at
risk of arcsine noise and of selection), O-F (present; re-opens ratified steps 3 and 4, and per
Lou-Polk reads selection as crowding). P1 is the only fold left standing.

**Refinement, no new option added:** O-C and O-B are the SAME quantity — a cell's v2 value at
each past phase boundary, strictly trailing — differing only in whether the boundaries before
the first live one are computed from the cache (O-C) or left empty (O-B). So O-C is O-B with its
history filled from the cache it would have read: the stored live values, once they exist, are
the same numbers the backfill computes (deterministic in the cache, same code). The one real
difference is the selection: O-C uses today's selection for the past windows. That is the risk
step 4 plants (world kind S).

**RECOMMENDATION: O-C with fold P1**, built PROVISIONAL:
- once per phase (the first tick of a phase with no record for it; `phase_calendar`), for each
  family-patch cell with >= 3 selected and >= 3 benchmark instruments (`MIN_MEMBERS`), where
  **selected = the instruments with a `present` recut presence record for that family** and
  benchmark = the patch's other members, after the ratified hygiene floors;
- the cell's v2 comomentum at that boundary and at each of the prior phase boundaries the cache
  covers (each strictly trailing, 52-week rolling betas on market + segment, 52-week window);
- the cell's score = ratified `quintile_score` against those prior values (>= 10, else
  unmeasured, the ratified floor unchanged);
- the patch's crowding = the mean of its scored cells weighted by selected-set size (P1);
  unmeasured where no cell scores;
- recorded once per phase in an append-only store, and read by every tick of that phase into
  `PatchEvidence.crowding`; the index's ratified `(1 - crowding)^1` is unchanged.

**Why, from steps 1 and 2:** it is the only standing option that makes C-O13 present this phase
(O-A and O-B leave it absent for 27 months); it keeps every ratified step (Lou-Polk's time-series
reading, which step 2 shows is what differences out selection at a date, against O-F's
cross-section); P1 is the only fold that does not penalise measurement itself (P2 broken, step
1). **It is adopted only if step 4's gate passes**; on a fail the build ships O-A's behaviour
(the term stays None) with the boundary record written for the record, so O-B's stored history
starts accruing either way.

**Criteria are fixed here, before the pre-registration, pooled over all seeds and patches of a
kind (not per seed):** detection AUC (a crowded-onset patch's term below a null patch's term)
>= 0.75; selection AUC (a selection-only patch's term below a null patch's term) within
[0.35, 0.65]. Chosen a priori: 0.75 is the conventional "acceptable" discrimination floor
(Hosmer-Lemeshow's 0.7-0.8 band, upper half), and +-0.15 around chance is the tolerance for an
artifact that must not read as crowding. Both grade E.

## 4. Step 4a — pre-registration (committed before any gate code is written)

**Gate:** `scripts/mc_r_cl1436_1_crowding_wiring.py`, committed ALONE after this section and
before any scored run. It calls the SHIPPED `crowding.rolling_residuals`, `comomentum`,
`mean_pairwise_correlation`, `quintile_score` and `crowding_index_term` (no copy of any).

**Seeds:** 1436 and 91436, each a separate run; 50 universes per seed.

**A universe:** 16 patches, 4 of each world kind below, each patch 25 instruments over T = 320
weekly returns; instruments 0-9 are the family's SELECTED set, 10-24 its benchmark (except kind
S, below). Each instrument: r = b_m m + b_s s + e, m ~ N(0, 0.02), s ~ N(0, 0.015) per patch,
e ~ N(0, 0.02), b_m and b_s ~ U(0.5, 1.5) fixed per instrument (the harness's SIG_MARKET,
SIG_SECTOR, SIG_IDIO). Factors handed to the residualiser: the universe's equal-weight market
return and the patch's equal-weight return (as measured on our stores, step 1). Boundaries:
week T and the 15 prior weeks T - 13k (k = 1..15), each >= 104 weeks in.

World kinds:
- **N** null: no crowding, selection arbitrary (instruments 0-9).
- **S** selection only: an UNMODELLED factor h with loadings U(0, 1.5) on all 25 instruments,
  h ~ N(0, 0.015) before week T - 52 and N(+0.005, 0.015) over the last 52 weeks (a trend);
  the selected set = the 10 instruments with the highest cumulative return over the last 52
  weeks (today's selection by a past-return rule, applied to every past window as O-C does).
- **C** crowded onset: N plus a crowding factor c ~ N(0, 0.6 x 0.02) loaded (1.0) on the
  selected set only over the last 52 weeks (the harness's SIG_CROWD; onset at T - 52).
- **K** crowded throughout: as C but from week 0. Diagnostic only, scores no criterion.

Arms (each scores a patch's term = `crowding_index_term(score)`; one cell per patch, so the
fold P1 is the identity here — a stated limit):
- **OC** (recommended): v2 comomentum at each boundary, score = `quintile_score(current,
  15 prior)`.
- **A0** red plant: today's index, crowding None (term 1.0 everywhere). Must FAIL D1.
- **P** red plant: OC without the benchmark (the selected set's mean pairwise residual
  correlation alone). Predicted to FAIL D2 (the harness's world F: no benchmark fails on an
  unmodelled common factor).
- **OF** comparator: placebo percentile of the selected set against 200 random same-size
  subsets at week T. Reported, scores no criterion; predicted to read S as crowded.

**Criteria, pooled over all universes of a seed (fixed in step 3):**
- **D1** detection: AUC of (term of a C patch < term of an N patch), ties half, >= 0.75.
- **D2** selection: AUC of (term of an S patch < term of an N patch) within [0.35, 0.65].

**GREEN** for a seed: OC holds D1 and D2, A0 fails D1, P fails D2. **The build adopts OC only if
both seeds are GREEN.** A RED seed: OC is not adopted, the term stays None, and the boundary
record is still written (step 3).

Deciding inputs: D1, D2

**Reported, not bars:** each arm's mean term per world kind; OF's D2; OC's AUC of K vs N
(predicted near 0.5: a time-series reading cannot see crowding that never changed — Lou-Polk's
own reading, and a limit to record); the share of N patches whose OC term is below 0.5.

## 5. Step 4b — results, round 1, against the pre-registration 6a2c9f29

Gate `scripts/mc_r_cl1436_1_crowding_wiring.py` committed alone at 2fd81778 (blob
6901c186eea1de99e57b10275199f7ec56e90779), run unchanged on seeds 1436 and 91436, 50 universes,
200 patches of each kind per seed. Records `artifacts/gate/mc_r_cl1436_1_crowding_wiring/seed1436.json`
and `seed91436.json`.

| Arm | D1 AUC (C below N) | D2 AUC (S below N) | K vs N | N share < 0.5 | mean term N / S / C / K |
|---|---|---|---|---|---|
| OC seed 1436 | **0.863** pass | **0.490** pass | 0.461 | 0.465 | 0.450 / 0.469 / 0.004 / 0.508 |
| OC seed 91436 | **0.845** pass | **0.513** pass | 0.461 | 0.480 | 0.438 / 0.422 / 0.001 / 0.488 |
| A0 (red) both | 0.500 fail, as planted | 0.500 | 0.500 | 0.000 | 1.0 everywhere |
| P (red) 1436 / 91436 | 0.848 / 0.843 | **0.474 / 0.505 — PASSES: the plant is not seen red** | 0.470 / 0.446 | 0.485 / 0.500 | |
| OF (comparator) 1436 / 91436 | 0.997 / 0.992 | **0.747 / 0.732 — reads selection as crowding** | 0.998 / 0.992 | 0.530 / 0.530 | |

**Verdict: RED on both seeds**, by the pre-registered rule: OC holds D1 and D2 and A0 fails D1,
but the red plant P does not fail D2. **So, as pre-registered, OC is NOT adopted on round 1.**

**What it shows.** World S (a factor that TRENDS in the last year, past-return selection) does
not exercise the benchmark: ranking a cell against its OWN history already differences out a
selection whose factor loadings are constant, with or without the benchmark. The gate therefore
cannot tell OC from P on D2, which is exactly what a red plant exists to prove; a plant not
seen red means the world is too weak to test the step it targets. R3: a check that does not move
is the finding, so it is recorded, not re-scored. OF reading S as crowded (0.75) confirms step
2's reading of Lou-Polk: a one-date cross-section counts selection as crowding.

**Also on the record:** OC's mean term on null patches is ~0.44, and 47-48% of null patches sit
below 0.5. The penalty is noisy across null patches, as the arcsine U-shape of step 1
predicted, but it does not separate them from S. Steady crowding (K) is invisible to every
time-series arm (AUC ~0.46), a stated limit of the ratified reading.

**Agreement:** the store (step 1: O-F's top-quintile excess, O-C's U-shape) and the simulation
agree that a cross-section reads selection as crowding and that the own-history quintile is
noisy. They DISAGREE on nothing measured, but the simulation could not test the benchmark,
which the harness's world F did (2026-09-02). Round 2 below carries that world into the wired
form.

## 6. Step 4c — pre-registration, round 2 (a world that exercises the benchmark)

**Why a round 2, and what it may not do.** Round 1's red plant P was not seen red, so its D2
could not test the benchmark step. Round 2 adds ONE world kind that the benchmark exists for
(the harness's world F, *"hidden factor on everyone, no crowd"*, which the 2026-09-02 gate ran
at the level and not on a backfilled history), on FRESH seeds. Nothing else changes: the same
arms, the same D1 floor and D2 band, and OC is still adopted only if a seed is GREEN on BOTH
seeds. Round 1 stays on the record as RED. **Trials counted: this is the second scored trial of
R-CL1436-1** (round 1: one gate, two seeds; round 2: one gate, two seeds).

**Gate:** `scripts/mc_r_cl1436_1b_crowding_wiring.py`, committed ALONE after this section. It
imports round 1's gate (blob 6901c186eea1de99e57b10275199f7ec56e90779, unchanged) for every
world, arm and AUC, and adds world kind F2.

**Seeds:** 21436 and 121436; 50 universes per seed, 4 patches of each kind N, S, C, K, F2.

**World kind F2** (common shock, no crowding): N plus an unmodelled factor h with loadings
U(0, 1.5) on ALL 25 instruments, h = 0 before week T - 52 and h ~ N(0, 0.015) over the last 52
weeks (the harness's SIG_HIDDEN); selection arbitrary (instruments 0-9).

**Criteria, pooled per seed:**
- **D1** detection: AUC (C term < N term) >= 0.75 (unchanged).
- **D2** selection-and-common-shock: AUC (F2 term < N term) within [0.35, 0.65]; round 1's
  S-vs-N AUC is reported beside it.

**GREEN** for a seed: OC holds D1 and D2, A0 fails D1, P fails D2.

Deciding inputs: D1, D2

**Prediction, stated before the run:** P fails D2 (the onset of a common factor raises the
selected set's residual correlation against its own history; only the benchmark nets it), OC
holds it.

## 7. Step 4d — results, round 2, against the pre-registration d9a2bea0

Gate `scripts/mc_r_cl1436_1b_crowding_wiring.py` committed alone at 3c864c04, run unchanged on
seeds 21436 and 121436. Records `artifacts/gate/mc_r_cl1436_1b_crowding_wiring/seed21436.json`
and `seed121436.json`.

| Arm | D1 AUC | D2 AUC (F2 below N) | S vs N | K vs N | N share < 0.5 |
|---|---|---|---|---|---|
| OC 21436 / 121436 | **0.879 / 0.869** pass | **0.554 / 0.474** pass | 0.541 / 0.490 | 0.518 / 0.503 | 0.390 / 0.470 |
| A0 (red) | 0.500 fail, as planted | 0.500 | | | 0.000 |
| P (red) 21436 / 121436 | 0.878 / 0.883 | **0.545 / 0.492 — PASSES again; my prediction was wrong** | 0.527 / 0.495 | | |
| OF 21436 / 121436 | 0.999 / 1.000 | 0.573 / 0.508 | **0.805 / 0.777** | 0.999 / 1.000 | |

**Verdict: RED on both seeds** by the pre-registered rule (P does not fail D2). **OC is NOT
adopted.** I predicted P would fail on F2; it did not. The reason is in the construction: the
residualiser's segment factor is the patch's own equal-weight return, so a shock common to the
patch loads on it and the rolling betas net it before any benchmark is subtracted. **The finding
(R3):** in the wired form, the benchmark step is not shown to be necessary by either round, and
two rounds on the same reading are enough. The gate does not fail OC. It fails to prove that
one of OC's ratified steps does work. No third round is run.

**Across both rounds, four seeds, 800 patches of each kind:** OC detects a crowding onset at AUC
0.85-0.88, does not read past-return selection (0.49-0.54) or a common shock (0.47-0.55) as
crowding, cannot see steady crowding (0.46-0.52), and penalises 39-48% of null patches below
0.5. OF reads selection as crowding in all four seeds (0.73-0.81).

**Agreement:** stores and simulation agree that a one-date cross-section (O-F) reads selection
as crowding, and that the own-history quintile is noisy across null patches. They disagree with
the harness record of 2026-09-02 on one point: the harness found the benchmark necessary
(world F, level form). In the wired, history-ranked form with a patch segment factor it is not
shown to be necessary.

## 8. What is built, and the ask

**Built PROVISIONAL (ledger 0766b79b), behaviour as the pre-registration's RED branch:** the
boundary caller this note's Gap names. Once per phase it computes every cell's v2 value and its
prior-boundary history, the ratified quintile score, and the P1 patch fold, and appends one
record per phase. **The index term stays None**: the record carries `applied: false` and the
reason (*"R-CL1436-1 gate RED (plant not seen red); term held off pending the ruling"*). So the
stored history (O-B) accrues from this phase on, whatever is ruled, and switching the term on
is one ruled flag.

**The ask, R-CL1436-1, for Hussain through amos-assistant:** switch crowding v2 (O-C with P1)
into the attention index? **Recommendation: yes, switch it on.** The pre-registered rule says no,
and the record keeps that. The rule failed on a red plant the worlds could not make fail, not on
OC: OC held both criteria on all four seeds. Against switching on: about 40-48% of null patches
take a term below 0.5, so the index is reordered by noise among unmeasurably different patches,
and steady crowding is invisible. Default until ruled: OFF (the pre-registered branch).
