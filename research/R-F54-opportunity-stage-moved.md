# R-F54 — the opportunity replay's stage reading, and its re-read (CL-157)

*Cluster F54-OPPORTUNITY-STAGE-MOVED, folded 2026-10-08. Code:
`adaptive_apex/health/stage_probers.py`, `adaptive_apex/health/opportunity_disposition.py`,
`adaptive_apex/health/opportunity_replay.py`. Gate: `scripts/mc_f54_opportunity_stage.py`.*

## 1. What the row asked, and the answer

CL-157: the replay now loses **17 at detection and 4 at regime** where G03 rests on 15 and 6 —
*"whether detection got WORSE or a regime fix moved two opportunities forward is unknown."*

**Detection got worse; nothing moved forward.** Measured on `data/health/opportunity_traces.jsonl`,
per opportunity per night: `OPP-2026-09-06-2` (RAY-USD) and `OPP-2026-09-03-3` (HNT-USD) both
moved **regime → detection** — they had been *in* the targeting table (index 0.069, screen approved)
and fell out of it. `data/prospecting/table_k.json` re-ruled K from 120 to **82** on 2026-10-05
(tablesim rev 2, p75 of creation consumption ×1.15). HNT had already flapped in and out since
09-21 while K was 120; the table is bucketed with pins and its index moves nightly, so churn at
the margin is the table's design, not a determinism defect (checked; not logged).

**And the question rested on a second defect.** "Lost at regime" was never a measurement:
`regime_label` is present on 167,455 trial events and filled on **0** (fault CL-55, cluster F06).
The prober convicted the regime stage whenever an instrument had trials and no label — so every
opportunity that cleared detection was "lost at regime", 4–6 a night, filed as G7 work orders
whose own `next_test` could never pass. G03's *"the regime six are a different gate"* (addendum
427 §2) is an artefact. Those opportunities had in fact reached creation: KEEP 29, BLZ 22,
SUSHI 62, DENT 132 REGISTERED trials.

**And a third, latent:** on 2026-09-09, -10, -11 and -18 the replay ran twice and both runs were
appended, so a night read whole counted **134 at detection of 22**.

## 2. Graded sources

| Grade | Source | What it says (quoted) | Bearing |
|---|---|---|---|
| A | Greenland & Finkle 1995, *Am J Epidemiol* 142(12):1255–64 (abstract) | "The method based on missing-data indicators can exhibit severe bias even when the data are missing completely at random"; "avoid using the missing-indicator method" | A blank read as an outcome ("lost") is the missing-indicator move. **Decided fix 1's form**: per ROW, not per field — the field-level first design ("convict once any row is filled") was dropped on this source |
| A | Rubin 1976, *Biometrika* 63(3) — quoted via ETS RB-75-14 abstract; the Biometrika text CITED AND NOT QUOTED | ignoring the missingness process "is generally appropriate if and only if the missing data are 'missing at random' and the observed data are 'observed at random'" | Here missingness is total and deterministic (no writer exists): nothing about the stage is inferable from the slot. Supports UNMEASURED |
| A | Luo, Hariri, Eloussi, Marinov 2014, FSE, "An empirical analysis of flaky tests" | "if a flaky test fails frequently, developers tend to ignore its failures and, thus, could miss real bugs"; "in the limit, ignoring the failure every time is equivalent to removing the test"; 47% of order-dependency flakes are "caused by dependency on external resources" | The 15/6/1 pin read a live store; it failed 22 of 29 nights and was listed as a known failure — removed in effect. Caveat: Luo's flaky is non-deterministic per version; ours is deterministic per input |
| A | Parry, Kapfhammer, Hilton, McMinn 2022, *ACM TOSEM* 31(1) art. 17, "A Survey of Flaky Tests" | "intermittent tests … with a history of passing and failing, regardless of software or hardware changes"; "a frequently failing flaky test may eventually be ignored by a developer, thus potentially causing genuine bugs to be missed" | The measured cost of the chronic red: the real move (K 120→82) went unread |
| A | Sendelbach & Funk 2013, *AACN Adv Crit Care* 24(4) (abstract) | "72% to 99% of clinical alarms are false"; fatigue "can result in desensitization to alarms and missed alarms" | A stage that reads "lost" for every opportunity is a 100%-false alarm; and why the move receipt alarms once per settled move, not nightly |
| B | Beyer et al. 2016, *Site Reliability Engineering* ch. 6 (Google, promoting its own practice; anecdote, no controlled measurement) | "Every page should be actionable"; "When pages occur too frequently, employees … ignore incoming alerts, sometimes even ignoring a 'real' page" | Shaped the AMBER-on-settle rule; decided nothing |
| C | Eagle 2015, Google Testing Blog, "Change-Detector Tests Considered Harmful" (opinion) | change detectors "do not catch any defects … should be re-written or deleted" | Leaned on for nothing |
| C | **Arguing the other way** — characterization / golden-master tests (Feathers 2004, CITED AND NOT QUOTED; Wikipedia "Characterization test"; ApprovalTests "Scrubbers" docs) | "the conservative path is to assume that the old behavior is the required behavior"; but "It depends not only on the software to be repeatable but also on the stability of the environment and input values"; volatile values "need to be masked / removed" | The pro-pin side's own precondition is FROZEN input. Taken: the 15/6/1 pin is **kept exactly**, re-pointed at the frozen night G03 measured (2026-09-26) in an append-only store |

**E (pre-registered and run):** plant stage moves in churned worlds and measure whether each is
surfaced under (a) the exact pin, (b) the conclusion plus the per-item move reader. No source
measures it; §4 does.

## 3. The three sources, reconciled

- **The code** convicted regime from a blank slot, and its own docstring forbade exactly that:
  *"rather than blaming a stage the records cannot convict (the first-lost rule cuts both ways)"*
  (`stage_probers.py`, H37 wiring 2026-09-09). The StageState docstring says an unwired probe must
  never return a pass; nothing said a blank slot must never return a fail.
- **The vault/ledger** ruled the stages (H37, v10 master) and G03's conclusion (addendum 427) but
  never what a stage may be read FROM; `blank_fields.py` (I18) already holds *"a constant can be a
  fact, and nothing is not a measurement"* — the estate had the principle, the prober did not apply it.
- **The research** (A) says a missing value is not an outcome. Disagreement explained: an
  **unbuilt intent** (CL-55's writer) plus a **stale document** (G03's split, measured on the artefact).

## 4. Measurement and simulation

Measured on our own stores (D): 29 replay nights; the exact pin fails on **22** (24 counting the
double-run nights); the conclusion *"detection is the sole leading loss stage"* fails on **0**;
the settle rule fires **3** times — BLZ on 09-20, HNT on 10-06, RAY on 10-07 — each a real loss
of ground; the guarded prober on tonight's estate reads detection 17, unmeasured-from-regime 4,
universe 1. Boundary flip rate, derived from data: **0.125** per night.

`scripts/mc_f54_opportunity_stage.py` over 203 seeds (fixed 7, 11; fresh = run day), real code
path night by night: I1 the real prober reads a blank estate UNMEASURED, the legacy prober on the
same estate convicts, a labelled twin passes; I2 a double-run night sums to 22, the legacy read 44;
I3 a CL-157-shaped settled move is named on its settle night only, 203/203, never early; I4 seven
opportunities eroding detection → data are named 203/203 while the conclusion alone is blind on
203/203 (the research's strongest objection to fix 2, answered); I5 a moved bottleneck files its
order exactly SETTLE_NIGHTS nights after the shift; I6 churn alone files **0** bottleneck orders
while the exact pin fires on **64%** of nights, and the settle rule raises **2.8** AMBERs per 30
nights, each a true held move; I7 deterministic (two runs, identical readings).

**Agreement:** the three legs agree on both mechanisms. The literature says a blank is not an
outcome and a chronically failing pin is removed in effect; our store shows the pin failing 22
of 29 nights and the regime verdict blank-derived on every row; the simulation shows the move
reader catching what the conclusion alone misses at no work-order cost on churn. They disagree
in one place, recorded: the research would leave the move reader unforced; we force it once per
settled move (AMBER), and measured the price (2.8 per 30 nights).

## 5. Before adopting — the seven checks

| Check | Finding |
|---|---|
| reused holdout | none — no model is fit; the replay is read, not tuned |
| hindsight labels | the settle rule needs 3 nights of hindsight by design; it never relabels a past night, and an old regime stop and a new unmeasured stop are the same position (no rewritten history) |
| small N per cell | 22 opportunities: hence the bottleneck work order only after the contradiction holds SETTLE_NIGHTS nights; one night's lead change is AMBER, no order |
| uncounted trials | none — nothing is selected among alternatives on the store; SETTLE_NIGHTS was reused from the fix loop, not tuned (3 chosen a priori, H38a / FIX_DRILL.md) |
| cost differences | none — health surface, no money path |
| a settled ruling it re-opens | none: H37's stage list and first-lost rule are kept; G03's conclusion stands and is now checked nightly; register G03's *figure* is corrected by the fold, not re-ruled |
| an existing module it duplicates | none: reuses `opportunity_disposition` (G03), `opportunity_replay`, `stable_finding_id`, `capability_receipt`; `blank_fields` names blank slots estate-wide but convicts nothing per stage, so the prober guard is a different consumer of the same principle |

**Limits, stated.** A slot can now establish a pass and never a loss: the regime and family stages
cannot be convicted until a record exists that says the station refused. The CL-55 writer is
cluster F06's, not this fold's. The 22-ish open replay work orders keyed per opportunity are not
touched; the moved ones now say "lost at detection", the regime-convicted ones are no longer
re-filed and read AMBER-unmeasured until CL-55 lands.
