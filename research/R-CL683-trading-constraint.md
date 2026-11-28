# R-CL683 — what is blocking trading, read weekly, and the order hands go in (F168-TRADING-FIRST, CL-683)

Session A5, worktree wt-A5, 2026-11-16. Built as RULED: R-CL683-1, Hussain *"yes"*, ledger
note under addendum 1251 (b8fb8f98), from the cluster research `research/R-F168-trading-first.md`
(3519cbfc; sections 1-5 are this row's stations 1-3 and are cited, not repeated). Built after
CL-685 (11fe83fb, addendum 1253), whose weekly ladder this row reads.

## 1. Route (R4)

**The claim:** nothing measures what is blocking trading, and nothing orders hands by it.
FILE and QUOTE: `adaptive_apex/governance/dispatcher.py` (at 9074a89b) `pick_next`,
`def order(item): ... return (1 if tiers.get(key_, 0) in gate else 0, wave_i, pos)` — the order
is tier, wave, position, and nothing else; `tools/fold_clusters.py` `Cluster` carries `tier`
and no pipeline field.

1. Our own cached data: the assignments ledger (live, read-only) — 102 hands since 2026-11-12.
2. The docstring: `pick_next` names the batch, the tier gate, ALONE and DEFERRED; no word on
   trading.
3. Provenance and scope: tier 1 is *"on the money path or the binding constraint"*
   (`fold_clusters.Cluster.tier`'s own comment); the constraint is never named anywhere.
4. Who consumes: `dispatch`, `hand_on_submit`, `tools/dispatch.py next`.
5. The store of what happened: no store records a weekly stage figure; CL-685's headline is
   sent, not kept.
6. The ledger: the row, the trading-first direction (2026-11-12) and R-CL683-1.

The claim SURVIVES at step 5 (clause b: the steps return nothing).

## 2. Check what exists (S3, S4)

`tools/capability_inventory.py --check` on "trading pipeline", "pipeline class", "capacity
budget", "capacity share", "headline record": *"No module matches"*; "constraint" matches only
docstrings in the health runner; "weekly record" matches `governance/store_floor.py` (a store
gone backwards — a different question). Reused, not duplicated: `reporting/trading_headline.measure`
(the counts), `governance/locked_append.append_line` (the append), `fold_clusters.Cluster.files`
(the owner paths), the assignments ledger (the hands).

## 3. Differential (two or more candidate gaps)

- **G1 — no constraint is named** (the stage figures exist only in a sent message). Evidence for:
  step 5 above.
- **G2 — no class says which clusters are trading**. Evidence for: `Cluster` has no field; tags
  exist but are written by the builder (Kerr's hazard).
- **G3 — the order ignores both** even if they existed. Evidence for: `order()` above.
- Separating evidence: G1 alone would leave hands unchanged; G2 alone gives a share with no
  stage to aim at; the ruling names all three as parts (1)-(3). The gap is the conjunction, and
  the build closes each.

## 4. Gap (R3)

**Missing:** a weekly record of the ladder's counts, a constraint read from it, a pipeline
class derived from owner paths, a hand share against a floor, and an order that applies them.
**Today, in its absence:** capacity goes where the batch and tier order put it: 39 of 102
hands since 2026-11-12 (38%) went to path-derived pipeline clusters before the class was
refined, 45 of 102 (44%) after (section 9).

**What the mechanism does that the check does not require:** it keeps a durable, first-write-
wins weekly record (a re-measure cannot rewrite what was read); it orders research-only hands
too, not only builds; it prints the constraint and the share on every `dispatch next`, so the
reading is visible before any hand; and it names an unreadable record instead of failing toward
the old order silently.

## 5. Classification

Governance tooling (the dispatcher's order). No money, no venue order, no universe or
compliance change, no §51/§46.3 amendment, no append-only rewrite, no external send. The new
numbers (FALL_WEEKS 4, FLOOR 0.60) are RULED in R-CL683-1, not chosen here. Within the
delegation interval. Readings of the ruling that are this build's are listed in section 13 and
go to amos-assistant as provisionals.

## 6. Pre-mortem — "this fix failed in a month: why?"

1. **Stage 5 is always the constraint.** G6-2 reads 0 for about five years, so once stages 1-4
   are non-zero and not falling, the constraint is G6-2 and its clusters (the forward judge,
   6 on the board) go first every time. This is the ruling read literally; it is recorded as a
   finding for the four-headline re-read, not changed here.
2. **The falling rule never fires.** Measured (section 10): it catches a true halving over four
   weeks only 1-19% of the time. A falling stage is in practice named when it reaches zero.
   Stated as a limit; the alternative that catches more contradicts the ruling's own example.
3. **The class is wrong for a cluster.** Paths are a proxy. Answer: the table is in code with a
   test per override; a misclassified cluster is fixed by one table entry, and the builder can
   not move it by labelling.
4. **The record is not written** (loop_alerts down on a Monday, or `measure` raising). Answer:
   the failure is named in the cycle summary; the dispatcher keeps the last record; the next
   Monday writes the next week. A missed week is a gap in the series, not a zero.
5. **A peer edits `read_world` (A9 holds it, F140).** Answer: the claim is extended before the
   commit; the commit lands only through `safe_commit`, which refuses an edit outside it.

## 7. Research (graded)

Cited from `research/R-F168-trading-first.md` section 3 (not re-read in this session): Little
1961 (A), Goldratt (B, sells consulting and books), Reinertsen (B, sells consulting and books),
Goodhart / Campbell (A, contrary), Kerr 1975 (A). The contrary source shaped two mechanisms:
the class is derived, never labelled (Kerr, Goodhart), and the falling rule is strict so a
noisy count does not move capacity week to week (the ruling's own change).

## 8. Reconciliation

- **Code:** tier and wave order; no constraint; no class.
- **Vault and ledger:** trading-first taken 2026-11-12; R-CL683-1 ruled with four parts and his
  direction that a zero is edge not yet found.
- **Research:** name one constraint; budget against a measured queue; beware labels.
- **Where they disagree, and why:** the tag-based 48% in the cluster research against the
  path-derived 44% here: an **unbuilt intent** (the tag was never meant as a class) and the
  difference is the measure of it. The ruling's "falling" against the measured detection rate:
  an **assumption** (that a falling rule would catch declines) that the simulation narrows;
  recorded, not settled by ranking.

## 9. Own measurement (derived from data: the live assignments ledger and `tools/fold_clusters.py`, read-only, 2026-11-16)

- 182 clusters on the board; 97 pipeline by owner path (53%). Stage membership among pipeline
  clusters: creation 57, paper intake 19, paper trading 34, forward judge 6.
- Hands since 2026-11-12: 45 of 102 to pipeline clusters (44%) by the shipped class; 48% by
  row tag (cluster research section 1). Since 2026-11-16: 13 of 33 (first refinement).
- Three ties are estate by rule (F06, F22, F165); three clusters have no classified path
  (F55, F100, F173) and vote neither.
- `tools/dispatch.py next` on the live board: *"TRADING CONSTRAINT: no weekly record yet, so
  the present order stands (R-CL683-1, part 4)"*.

## 10. Simulation leg

`scripts/mc_cl683_trading_constraint.py`, R24 literal, seeds 7, 11, 683 and fresh 739934: **GREEN**
(`artifacts/mc_cl683_trading_constraint.json`).
- A, false constraint on FLAT Poisson noise per weekly read (lambda 2/4/6/10): week-on-week
  0.28-0.46 (RED), non-strict four-week 0.06-0.08, **shipped strict four-week 0.003-0.025**
  (gate: <= 0.10 and below week-on-week).
- A, caught a TRUE halving over four weeks (reported, not gated): week-on-week 0.40-0.60,
  non-strict 0.22-0.29, **shipped 0.01-0.19**.
- B, 120 hands, board 53% pipeline: **shipped** hands a ready constraint cluster on 100% of
  hands and reaches a true pipeline share of 0.60-0.79; plants **no-order** 0.06-0.20 and
  **tag-chosen** 0.04-0.14 (true share; the label met its own floor) — both RED.
- Scenarios the research covers and the gate does not: a constraint that moves between stages
  week to week (handled by recomputing per hand; not sampled); a record gap (section 6.4).

## 11. Break test (the seven)

- reused holdout / hindsight labels / small N per cell: not applicable to the order; the falling
  rule's N is four weekly counts by ruling, and section 10 measures its error both ways.
- uncounted trials: three falling rules were compared; all three are reported.
- cost differences: none.
- a settled ruling it re-opens: the tier order *"a priority, not a block"* (2026-11-12) is kept
  behind the trading key, and the floor is itself a priority, never a block (tested).
- an existing module it duplicates: none (section 2); the counts are CL-685's reader, the append
  is `locked_append`.
- Broke and fixed during the build: the first class table let a cluster's own `mc_` gate and
  its config vote estate, which turned 13 clusters into ties (all estate) and read the share at
  38%; gates, tests and config now vote neither and the venue scripts sit on stage 3 (44%).

## 12. Plants

`tests/test_cl683_trading_constraint.py`, 21 nodes. With the parent's dispatcher (9074a89b) in
place: 7 failed (every order node and the read_world wiring), the rest RED there because the
module is absent. On the build: 21 passed. RED plant:
`test_plant_a_constraint_cluster_goes_before_a_tier_1_estate_cluster`; twin:
`test_twin_no_weekly_record_leaves_the_present_order`.

**Agreement:** code, ruling and research agree a constraint must be named from a measured
weekly figure and capacity pointed at it; they DISAGREE on whether a falling rule can see a
decline at four weekly counts — the research's queue view assumes it can, the simulation says
it mostly cannot — and the build carries the ruled rule with that limit stated.

## 13. Readings of the ruling that are this build's (PROVISIONAL, to amos-assistant)

1. The count each stage is read on: the timing figure of each rung, holds apart — stage 2 =
   timing legs in paper, stage 4 = timing legs with an early lower-95 above zero.
2. "Falling across four weeks" = the last four records strictly decreasing. Basis: it names no
   window of the ruling's own example series 4, 3, 2, 2, 2, 6; non-strict would name two.
3. Pipeline = more classified owner paths on a stage than off; a tie is estate.
4. The floor counts every hand, research-only included, from the first record's Monday.
5. Finding for the four-headline re-read: stage 5 (G6-2) is the constraint whenever 1-4 are
   healthy, for years, by construction.

## 14. Limits, stated

- The path table is a proxy and needs an entry when a pipeline module lands outside it.
- The first record is written on the first Monday a release carrying this commit runs
  `loop_alerts`; until then the present order stands, as ruled.
- The record holds only weeks the loop saw on a Monday; nothing back-fills a missed week.
