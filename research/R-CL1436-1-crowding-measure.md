# R-CL1436-1 — a crowding measure that works, for the attention index (F341 / CL-1436)

Session A1, worktree wt-A1, 2026-12-18. Hand F341-INDEX-CROWDING-ABSENT (batch B-2026-12-18,
Hussain "approved"). Row CL-1436, logged on Hussain's word of 2026-12-11: *"log it with research
into a crowding measure that works"* (vault `05-build/open-items.md`, CL-1436 row). Research
only until the build section; the build is PROVISIONAL on this note (ledger 0766b79b).

**Four-step: step 1 of 4**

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
