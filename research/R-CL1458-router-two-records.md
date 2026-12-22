# R-CL1458 — the return router keeps the group's record whole (S3-3)

F283-ROUTER-MATURATION-UNREACHABLE, row CL-1458 (K02), session A15, worktree wt-A15, 2026-12-18.
Built at 3bd21c50. The row is RULED (S3-3, Hussain 2026-12-11), so the build is not provisional and
no four-step ruling note is owed. This note carries the drill's sections for the build.

## Route

The defect claim, with its file and quote: `adaptive_apex/prospecting/return_router.py`
`MaturedOutcome.__post_init__` (lines 77-81 at 3bd21c50) reads *"membership weights sum to {total},
not 1 — double credit is refused, not averaged away (P-R16)"*, and `apply_at_boundary` (lines
140-141) reads `by_patch[patch] = by_patch.get(patch, 0.0) + w * o.contribution`, which splits one
contribution across the patches by weight.

R4's routing, in order:
1. Our own cached data: the live `data/prospecting/router_credits.jsonl` has 1 row (boundary
   2026-10-01): 0 credits, 0 stock credits, 0 routed, 0 matured, 1,890 immature. Nothing has been
   split yet, so the defect has not yet changed a stored figure. It is in the code path, not in the
   store.
2. The failing thing's own docstring: the module docstring still names P-R16's split and the
   sum-to-1 rule. That is the clause the ruling withdrew.
3. The provenance and its scope: P-R16 / C-L6's [AP] pass condition. S3-3 withdrew it
   (`research/R-FABRIC-CONTRACT-2026-12-10.md` section 5.6, *"C-L6's [AP] pass condition 'the weights
   sum to 1 per instrument' is withdrawn"*; the answer verbatim in
   `research/data/R-FABRIC-CONTRACT-2026-12-10/fabric_contract_answers_2026-12-11.txt` line 29).
4. Who consumes the value: `boundary_learning.route_and_apply` writes the credits to
   `router_credits.jsonl` (the `credits` key) beside A13's `stock_credits`
   (`maturation_legs.stock_credits`, 85ff6479, addendum 1733). No decision reads either yet
   (CL-1137, CL-1443).
5. The store: step 1.
6. The ledger: the ruling is recorded in the fabric contract note and in the door line 909ada6c.
   **The step that answered: 3.** Clause (a) applies: the code and the ruled contract contradict, and
   that contradiction is the finding.

## Differential

- **G1 (taken): the router's group record is wrong.** It refuses strengths that do not sum to 1 and
  multiplies the credit by the strength. Evidence for G1: the code quote above against S3-3's "no
  split of a stock's profit" and "C-L10's k/(k+2) stays, as membership STRENGTH and not as a share of
  credit".
- **G2 (rejected): the stock record is missing.** A13 already writes it: `maturation_legs.stock_credits`
  and the `stock_credits` key in the router row (boundary_learning.py, the row write). The evidence
  that separates G1 from G2: `grep stock_credits` finds the writer and its row key. So only the group
  side is wrong.
- **G3 (rejected): callers already pass unsplit weights, so nothing is wrong.** Every caller today
  passes `{patch: 1.0}` (`boundary_learning.matured_outcomes`, `recorded_outcomes`;
  `scripts/mc_r_cl1134_1*`), so the shipped figures equal the unsplit figures. But the guard would
  refuse the first outcome whose instrument is in two groups at C-L10 strengths, and the group record
  names no members, so the group-level data the ruling asks for does not exist. G3 explains why no
  figure has moved yet. It does not explain the defect away (R4 clause (b)).

## Gap

**What is missing:** a group record that gives each group the WHOLE contribution of every member and
says who the members were and how strongly each belonged. **What the system does today in its
absence:** it refuses any membership whose strengths do not sum to 1, it splits a contribution by
weight across groups, and the stored group credit is a bare sum with no member list. A learner sees
no group-level data that it could train on.

**What the mechanism does that the check does not require (R3):** the stored router row carries the
member list (strategy id, contribution, strength) for each group, so the group record is data a model
can train on. The check (the sum-to-1 refusal) would turn green with only the refusal deleted.

## Classification

Not in the delegation interval's stop list: no money, no venue order, no universe or compliance
change, no §51 or §46.3 amendment, no append-only rewrite, no external send. **No new number:** K
(ROUTER_K = 4.0) and the n/(n+K) shrink are unchanged. At strength 1.0 (every caller today) every
figure is the figure shipped before. The strength's validity range [0, 1] is k/(k+2)'s own range,
not a chosen number. The build is the ruled S3-3, so it is not provisional.

## Pre-mortem

Assume this failed in a month. Why?
1. **A stock in two groups is now counted in both group sums.** That is the ruling ("two separate
   records, no split"). A reader that sums group credits across groups double-counts. Mitigation: the
   member list names each strategy, so any cross-group total can de-duplicate; the basis text says
   "no split (S3-3)".
2. **A strength of 0.0 (a decay-zeroed membership, R-CL-26) still credits the group.** The ruling makes
   strength not a share of credit, so the credit is unchanged; the 0.0 is recorded on the member list.
   Whether a decayed member should still count is a reader's question. It is not settled here, and it
   is stated in the hand-off.
3. **A consumer of `PatchCredit` breaks on the new field.** The field has a default `()`, and the only
   consumer, `route_and_apply`, is updated. The focused set covers its readers.

## Research (graded)

Abstract depth for each source, stated. These sources shape the reading. They decide nothing: the
decision is the ruling.

| Grade | # | Source | What it says, and its scope |
|---|---|---|---|
| A | S1 | Shapley, L. S. (1953), "A value for n-person games" **NOT USED (2026-12-22, addendum 1833: full text not read)**, Contributions to the Theory of Games II | **The source that argues the other way.** Efficiency: a fair attribution splits the total so the parts sum to it. That is the logic of C-L6's sum-to-1. Its scope is ONE total shared among players. S3-3 asks for two records of two different things (a stock's own result, a group's result across its members), not a share-out of one total. So it does not govern here. |
| A | S2 | Gelman, A. & Hill, J. (2007), *Data Analysis Using Regression **NOT USED (2026-12-22, addendum 1833: full text not read)** and Multilevel/Hierarchical Models*, Cambridge UP | Multilevel models keep unit-level and group-level data, and a unit can belong to several groups (non-nested and multiple-membership structures). The group-level estimate is fitted from its members' whole observations. That supports keeping both records and the member list. |
| A | S3 | Browne, W. J., Goldstein, H. & Rasbash, J. (2001), "Multiple membership **NOT USED (2026-12-22, addendum 1833: full text not read)** multiple classification (MMMC) models", Statistical Modelling 1(2) | In multiple-membership models each unit's membership weights enter the MODEL, and the data keep the unit whole. That is the reason the strength is recorded on the member list for a learner to use, rather than applied to the stored credit. |

Decide on A: S2 and S3 support the record shape. S1 is the counter, read and placed out of scope
(one total shared out vs two records).

## Reconciliation

- **Code** (what runs): sum-to-1 refusal and a weighted split, one credit stream; A13's `stock_credits`
  beside it.
- **Vault / record** (what was ruled): S3-3, two records, no split, k/(k+2) as strength.
- **Research** (what is known): S2 and S3 keep the units whole and the memberships as data; S1's
  efficiency applies to sharing one total.
- **Why they disagreed:** an unbuilt intent. The contract changed on 2026-12-11, and the code still
  carried the P-R16 clause from before. A13 built the stock half the same day; the group half was
  owed (section 5.6, *"Owed by S3-3, stated and not built here"*).

## Own measurement

Measured on this tree's stores (the live `data/prospecting/router_credits.jsonl`, read 2026-12-18):
1 row, 0 credits, 0 stock credits, 0 matured, 1,890 immature. **No stored figure moves.** Every caller
passes `{patch: 1.0}` (grep over `adaptive_apex/`, `scripts/`), so the shipped figures are unchanged
at strength 1.0. The twin pins that.

Plants, written before the build, run on HEAD 3bd21c50's bytes:
`research/data/R-CL1458/plants_on_head_3bd21c50.out` (4 failed, 5 passed):
- `test_membership_strengths_need_not_sum_to_one_s3_3` (plant)
- `test_a_member_of_two_groups_credits_each_group_unsplit` (plant)
- `test_the_stored_group_record_names_its_members` (plant)
- `test_a_group_record_is_measured_across_its_members` (twin: its figures hold on HEAD, and it fails
  only on the new member list)

After the build: 9/9 in `tests/test_return_router.py`. The focused set is in
`research/data/R-CL1458/focused_build.txt`.

Tests replaced by function identity (S2): `test_membership_weights_must_sum_to_one_p_r16` and
`test_membership_splits_credit_across_patches` pinned the withdrawn clause. Baseline: router plus
maturation-leg tests, 16 collected and 16 passed. After: 18 collected and 18 passed (two replaced,
two added).

## Simulation

None. No figure, threshold or policy moves. The ruling sets the shape, and at strength 1.0 the
figures are identical (the twin).

**Simulation leg (planted run):** tests/test_return_router.py

## Break-test (step 14's seven)

- **Reused holdout:** none read.
- **Hindsight labels:** none; no label.
- **Small N per cell:** not touched; the shrink is unchanged.
- **Uncounted trials:** none; one shape, the ruled one.
- **Cost differences:** none; contributions are net paper returns, unchanged.
- **A settled ruling it re-opens:** none. It implements S3-3, and it keeps Q13's maturation guard and
  the Q4 hand-off join as they were.
- **An existing module it duplicates:** none. The stock record stays in `maturation_legs.stock_credits`;
  this adds only the group's member list to the router's existing group credit.

**Agreement:**
- The three legs AGREE: the ruling (S3-3), the research (S2, S3: whole units, memberships as data) and
  the code once built (an unsplit group record with its members) say the same thing.
- They DISAGREE only with S1. Efficiency would share one total, and S3-3 rules two records. S1 is read
  as out of scope, not overridden.
- The one thing left open: whether a decayed (strength 0.0) member should still count in a group's
  record. The ruling does not say, so it is recorded and left to the reader that CL-1137 and CL-1443
  owe.

## Dated note, 2026-12-22 — sources read in full (Hussain's rule, addendum 1833)

S1, S2 and S3 were read at abstract depth, which this note stated. Under the rule they are **NOT
USED**, and their citations, checked on Crossref 2026-12-22, are asked of amos-assistant:
- S1 Shapley 1953, "A Value for n-Person Games", in Kuhn & Tucker (eds.), Contributions to the Theory
  of Games II (Annals of Mathematics Studies 28), Princeton UP, pp. 307-317, doi
  10.1515/9781400881970-018.
- S2 Gelman & Hill 2007, Data Analysis Using Regression and Multilevel/Hierarchical Models, Cambridge
  UP, doi 10.1017/CBO9780511790942.
- S3 Browne, Goldstein & Rasbash 2001, "Multiple membership multiple classification (MMMC) models",
  Statistical Modelling 1(2) 103-124, doi 10.1191/147108201128113 (also registered as
  10.1177/1471082X0100100202).
The line "Decide on A: S2 and S3 support the record shape" is withdrawn as a basis. As the note's
first line already said, the build (5b803fce) was decided by the ruling (S3-3, CL-1458 RULED), not
by these sources. What changes is only that no source is now cited in support.
