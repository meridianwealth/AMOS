# R-F95 — paper's notional-free fx figure and the USD 2.00 minimum (CL-332)

*Session adaptive-apex-oneclick-prod-07, 2026-10-20. Gate `scripts/mc_f95_paper_fx_notional.py`,
pre-registration hashed before the gate existed (sha1 ca1a0d0262d8, in the gate's record folder).*

## 1. The claim, and the remedy it proposes

CL-332 (vault `05-build/open-items.md`): paper charges every fx strategy a notional-free class
figure, 6.20 bps a side, *"that omits IBKR's USD 2.00 per-order minimum, so below USD 100,000 a side
paper under-charges the published fx commission"*, and the consequence is *"the permissive direction on
the four fx paper strategies' forward scores"*. The cluster note proposes pricing paper's fx legs at the
traded notional through `cost_dial.resolve_cost_dial`.

## 2. Reconciling the three sources before measuring anything

* **The code** (`adaptive_apex/testing/asset_access.py` `widest_open_fx_side_cost_bps`): the figure is
  `spread_bps + commission_bps` of the widest OPEN fx row (MXNZAR v3: 6.00 + 0.20), applied as a
  fraction on every fx paper fill (`t1_paper.step_paper`, entry x 1/(1+c), exit x (1-c)). Paper has
  no notional at all: equity starts at 1.0 and the period row says *"paper size: none"*. T2 then
  restates every paper fill with the deployed size's flat and impact
  (`framework_deployment.restate`, `per_fill_restatement_bps`) before containment and precision.
* **The vault and the ledger.** G10 `CP-PAPER-SIG` already owns *"step_paper takes cost_side and is
  size-blind"* for every class. Ruling 737 (Hussain, *"taking your recommendation for g10"*) sequenced
  it after Z01 or by 2026-11-30 and fixed its specification: *"the twin charges the registry RATE at the
  fill's notional, and T2 keeps adding the flat and impact; otherwise the same design must change T2's
  restate"*. Decision 3 under addendum 665: every cost the forward stage judges is all-in at the
  framework's deployed size. Ruling R2 (built as G22 `CP-HALFSPREAD`, addendum 466): half the spread a
  side. Two of the four fx strategies (S-BG-7900, S-BG-7903, MXNZAR) are VOID by ruling
  (`config/void_evidence.yaml`, addendum 665 *"void them"*), so two are live: S-BG-7669 (CHFSGD) and
  S-BG-7685 (CHFZAR).
* **The research.** Fixed per-trade costs change behaviour out of proportion to their size — so a
  minimum must be priced at the size actually traded (row 1 below). The opposing convention models
  cost as a proportion of value only (row 2). The ruled design reconciles them rather than choosing:
  paper carries the proportional part, T2 carries the fixed part at the size the framework deploys.

**Why the three disagreed.** CL-332 read paper's figure as if it were the whole charge. It is not: the
judged charge is paper plus T2's restatement, a division the row's author did not route (R4 step 4,
*who consumes the value*). The row is right about paper's figure in isolation and wrong about the
charge that decides.

## 3. Graded sources

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Lo, Mamaysky & Wang (2004), *Asset Prices and Trading Volume under Fixed Transactions Costs*, JPE 112(5) 1054-1090; abstract read at the authors' copy | *"even small fixed costs can give rise to large "no-trade" regions for each agent's optimal trading policy"* | a fixed fee must be priced at the traded size; it is not a proportion. Supports T2 restating the minimum at the deployed size |
| A | Novy-Marx & Velikov (2016), *A Taxonomy of Anomalies and Their Trading Costs*, RFS 29(1) 104-147; abstract read at NBER w20721 | the opposing convention: anomaly costs carried as a proportional spread; the exact specification CITED AND NOT QUOTED | argues a proportional figure is the convention; shapes nothing beyond showing a rate-only paper charge is a recognised modelling choice, not an error by itself |
| A | IBKR, *Commissions Spot Currencies* (primary, the venue's own page, several regional copies) | 0.20 bps of trade value, *"Minimum per order: Tier I - USD 2.00"* | the registry's v3 minimum form (`cost_registry.minimum_form`) matches the venue: max(USD 2.00, 0.20 bps) |
| B | prod-7a's G10 break test (`breaktest_g10_2026-10-15`, our own, read through addendum 737) | at 30 fills condition (c) refuses CHFSGD and CHFZAR *"on the twin's CLASS rate alone"*; each contains at 98.6% or more at the registry | the over-charge direction, measured before this note |

## 4. Measured on our own stores (2026-10-20, as of that day, known_by = as_of)

Derived from data: `data/tester/t2_status.json` (deployed sizes, the restatement), the registry, and
the paper trade rows in `data/tester/telemetry.jsonl`.

| Strategy | Deployed | Rate a side | Flat a side | All-in a side | Paper | Paper + T2 restate |
|---|---|---|---|---|---|---|
| S-BG-7669 CHFSGD | USD 4,752 | 0.676 | 8.018 | 8.694 | 6.20 | 14.218 |
| S-BG-7685 CHFZAR | USD 1,993 | 0.855 | 9.837 | 10.691 | 6.20 | 16.037 |

* At the deployed size paper alone is 2.49 and 4.49 bps a side BELOW the all-in: CL-332's arithmetic
  holds for paper's figure in isolation.
* The JUDGED charge is 5.52 and 5.35 bps a fill ABOVE the all-in: T2 adds the whole minimum, so the
  error that decides is an over-charge, and it comes from the class figure (the widest cross, a full
  spread) — not from an omitted minimum.
* Only four paper fx fills exist, two per live strategy; the two entries were charged 29.45 bps a side
  under the superseded v1 figure. Replaying them (the exact multiplicative identity, W4) under
  condition 2's design raises paper equity by x1.002902 and x1.002440; under CL-332's remedy by
  x1.001637 and x1.000431. Neither correction lowers a forward score: the "permissive direction" claim
  is REFUTED on the record as it stands.
* The class figure sums a FULL spread a side (M2): MXNZAR 6.20 against R2's 3.20; EURUSD 1.60 / 0.90;
  CHFZAR 1.509 / 0.8545; CHFSGD 0.9522 / 0.6761. Logged as CL-345.

## 5. Simulation and break test

`scripts/mc_f95_paper_fx_notional.py`, 2,000 seeded worlds a seed (deployed size log-uniform on USD
500..50,000, the live crosses, R-F68-1's margin 0.5), fixed seeds 20261020 and 7, fresh 1020:

| Design | Contained (seed 20261020) |
|---|---|
| CURRENT (the class figure) | 756 of 2,000 |
| G10 condition 2 (registry rate in paper) | 2,000 of 2,000 |
| CL-332's remedy (all-in in paper) | 304 of 2,000 — failing in all 1,696 worlds whose flat exceeds the rate |

W1-W5 GREEN on all three seeds; the three plants (`restate_dropped`, `g10_fed_class_rate`,
`identity_no_exit_charge`) RED on both fixed seeds, each on its own invariant; a repeat run re-wrote
the same record byte for byte (determinism). The CL-332 remedy over-charges by exactly the flat a side
(W2): it is the minimum counted twice.

**Defects in my own gate, found by running it.** (1) W4 first passed on a synthetic path with TWO
trades — too few for an identity to mean anything; the path now trades six or more and W4 requires
six (a strengthening made after the pre-registration, recorded here). (2) A dead expression left in
the trade reader was removed before any record was written. (3) W3 was moved into its own store-free
function so a test can run it; the records re-written after the move were byte-identical, which is the
proof the move changed nothing.

**Scenarios the research covers that the ruled design might miss — checked.** The one found: the
evidence sizer reads the paper path's returns, which carry no fixed fee under either design, while T2's
cost tests do. Measured immaterial today (~~about -0.53 and -0.66 bps a step~~ *corrected 2026-10-20,
same session: those spread the flat over all 30 steps, but the sizer averages over its INFORMATIVE
steps; re-run through `evidence_sizing` itself on the real paper returns, which reproduced the stored
-2.83 bps and shrink 0.1224 exactly, netting moves S-BG-7669's mean -2.83 to -3.44 bps and S-BG-7685's
74.63 to 70.70, shrink 0.6311 to 0.6083; neither status moves* — on the two live rows, both
UNSIZED_BELOW_FLOOR), widening to the whole minimum under condition 2. Logged as CL-346 in its own
cluster, needing a ruling. The rest of the checklist: no holdout is touched (no strategy is judged
here); no hindsight label (charges are read as of each fill's day); N per cell is four fills, stated as
the limit; no trial is counted (nothing is selected); cost differences are the subject; the remedy
RE-OPENS a settled ruling (737 condition 2) — the reason it is dropped; no existing module is
duplicated (the gate calls `resolve_cost_dial`, `restate` and `contain_cost`, never a copy).

**Window rule.** The rule signals are identical under two charges (W5), so a paper cost change moves
equity and no decision: addendum 789's window rule would restart no window. When G10 builds, the forward
record will therefore hold fills charged under two bases with no restart between them — a property of
G10's build to state there, not a reason to act here.

## 6. Decision, by the rule fixed before the gate

W1, W2 and W3 GREEN, so: **CL-332's remedy is DROPPED** — it contradicts ruling 737's condition 2 and
double-counts the minimum T2 already adds. **CL-332 folds onto G10 `CP-PAPER-SIG`** with this note's
measurements as evidence for G10's build, and **CL-345** (the full spread) folds onto the same row,
logged and folded in one act. Nothing on the money path changes in this fold. **CL-346** stays OPEN in
F101, Hussain's to rule.

**Agreement:** the three legs agree that the minimum belongs at the deployed size (the literature on
fixed costs, the venue's own tier, and the restatement measured on our stores), and that the judged
charge for the two live fx strategies is an OVER-charge from the class figure, not an under-charge from
a missing minimum (the measurement and the 6,000 simulated worlds). They disagree only with CL-332's
reading of paper's figure as the whole charge, and the disagreement is explained by the division of
cost between paper and T2 that ruling 737 fixed.

## 7. Limits, stated

* Four paper fills, two per live strategy: the equity factors describe this record, not a rate.
* The deployed sizes are one day's (2026-10-20) risk-only sizes; the simulation spans USD 500..50,000
  to cover how they move.
* Entry and exit are read by alternation from admission, which holds because paper starts flat at
  admission (`t1_paper.step_paper`).
* The class figure is set by MXNZAR, whose two strategies are void; G10's per-instrument rate removes
  that dependence, and nothing here changes it before then.
