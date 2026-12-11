# R-CL1403-1 — does the table cut order every patch by the attention index with no reserved class slots? (F322 / CL-1403, PROVISIONAL)

Session A3, worktree wt-A3, 2026-12-11. The build is bb3a9cf9 (ledger addendum 1706); the
build note is `research/R-CL1403-table-cut-by-index.md`. This note carries the four steps of the
one reading the build rests on.

**Four-step: step 3 of 4**

**The question.** Hussain's Q20 answer (`research/R-FABRIC-CONTRACT-2026-12-10.md` 4.1, "yes")
made "~10 FX pairs and ~10 commodities" a FLOOR on what the fabric WATCHES, "not on what it
hands to creation", and "entry to the list stays on merit". C-O7 grades a cut ordered by anything
but the index as a breach. The build reads those two together as: the cut orders every patch by
its attention index, with no reserved table rows for any class. Is that the reading to hold?

## 1. Step 1 — each option broken alone, on our stores

Derived from data: `research/data/R-CL1403/measure_cut.py` and
`research/data/R-CL1403/floor_displace.py` over the live `data/prospecting/` stores written
2026-12-11 00:37 (outputs `measure_2026-12-11.txt`, `floor_displace_2026-12-11.txt`). The
table is 120 rows; 8 focused equity patches fill 47.

### Option A — the index order, no reserved slots (built)

The 73 slots past the focus go to 15 equity patches (index 0.30 to 1.12),
crypto/global/commodity-gold (0.7362) and crypto/global/lookthrough-admitted (0.3627, 37 rows).
Forex (0.2192) starts at row 136 and spot metals (0.1142) at row 253. **Where it breaks:** the
table is only as good as the index, and the index under-rates forex for a reason unrelated to its
merit. Forex was never seeded at cold start (F324 / CL-1404, `"fx"` against `"forex"`, landed
2026-12-11), and the index terms are provisional (R-CL729-1). So A puts zero FX on the table
today partly because of a known index defect.

### Option B — the index order with a reserved floor of 10 FX and 10 commodity rows

Admits 10 forex/global/majors (0.2192), 4 spot-metals (0.1142) and 6 physical-etf (0.0590)
rows. Displaces the 20 lowest-ranked unfocused rows: 15 crypto/lookthrough-admitted (0.3627),
2 equity/IN/tech (0.3364), 1 equity/UK/staples (0.3133) and 2 equity/JP/discretionary (0.3006).
**Where it breaks:** every admitted row carries a lower index than every row it displaces (0.059
to 0.219 against 0.30 to 0.36). That contradicts "entry stays on merit". It also reads the
WATCH floor as a hand-off floor, which his Q20 answer rules out in words. It is also a new number
in a decision path (10 and 10 as table slots), which drill step 6 parks.

### Option C — class quotas proportional to the screened candidates

Candidate shares give equity 71.8, crypto 34.0, forex 11.0, commodity 3.2 of 120. **Where it
breaks:** class membership, not the index, then decides about 11 forex and 3 commodity slots. The
quota is a new number (the share rule) and is not merit. The universe's class mix is an
accident of what the catalogues list (crypto 556 nodes, commodity 21), not a measure of where
edge is.

### Option D — the shipped volatility order (the defect)

Equity 47, crypto 73, forex 0, commodity 0 (first forex row 711, first commodity row 487).
**Where it breaks:** it ignores the index entirely past the focus (C-O7 breach), writes the
volatility as `index_value`, and claims "allocator focus order" for a volatility order (R1).

### What step 1 finds across the options

Only A orders by merit. B and C admit FX and commodity by class, at a lower index than what they
displace, and each adds a number. D is the defect. A's own break is real: it inherits the index's
known under-rating of forex. That break is owned by the index (F324, R-CL729-1), not by the cut.

## 2. Step 2 — graded sources, full text, at each break

| Grade | # | Source | Locator | Read | Bears on |
|---|---|---|---|---|---|
| A | S1 | Villar, S. S., Bowden, J. & Wason, J. (2015), "Multi-armed Bandit Models for the Optimal Design of Clinical Trials: Benefits and Challenges", *Statistical Science* 30(2), doi:10.1214/14-STS504 | https://ar5iv.labs.arxiv.org/html/1507.08025 (arXiv 1507.08025) | full text, section 3.1 "The Gittins Index Theorem" | Option A: allocate to the arm with the highest index, the index of each arm computed from that arm alone. A peer-reviewed review restating a theorem proved independently several times; it does not prove it itself |
| E | S2 | Li, F., Liu, J. & Ji, B. (2019), "Combinatorial Sleeping Bandits with Fairness Constraints", arXiv:1901.04891 v3 (peer-reviewed venue not checked, so graded E here) | https://arxiv.org/html/1901.04891v3 | full text, sections I-III (the first ~40,000 characters verbatim) | ARGUES THE OTHER WAY, for Options B and C: a learner may be required to give each arm a minimum share of plays |
| E | S3 | Cohen, S. N. & Treetanthiploet, T. (2019), "Gittins' theorem under uncertainty", arXiv:1907.05689 | https://arxiv.org/abs/1907.05689 | ABSTRACT ONLY — NOT USED | would limit S1 under model uncertainty; abstract only, so not leaned on |

**At Option A's break (the index under-rates forex).** S1, section 3.1, verbatim (the fetch tool returned the sentence as consecutive fragments of at most 125 characters, joined here): *"Specifically, the optimal policy pi* for problem P is to work on the bandit process with the highest index value, breaking ties randomly."* And: *"The Index theorem's significant impact derives from the possibility of using such a result to break the curse of dimensionality by decomposing the optimal solution to a K-armed MABP in terms of its independent parts"*. Scope: infinite horizon, geometric discounting, independent arms that do not change while idle. The fabric's patches are not that setting (the index is grade E and the patches drift while unfocused), so S1 shapes the ordering principle and does not prove the cut optimal. What S1 does settle for this break: the index policy ranks EVERY arm by its own index, and a wrong index is cured by computing the index correctly, not by overriding it per class. Forex's under-seeding is an index input (F324 / CL-1404).

**At Options B and C (a reserved share).** S2, section I, verbatim fragment: *"the player must ensure a (possibly different) minimum selection fraction for each individual arm"*; and *"she is also faced with a _new dilemma_: how to manage the balance between maximizing the reward and satisfying the fairness requirement"*. So a reserved floor is a legitimate design, but it is a REQUIREMENT someone sets: a constraint imposed from outside the reward. It is not something the reward-maximising order produces. In S2 the requirement is given; here, the one requirement Hussain gave (Q20) is a floor on what is WATCHED, and he said entry to the list stays on merit. S2 therefore argues for B only if Hussain sets a hand-off floor, which he has not.

## 3. Step 3 — refine, and the recommendation

**Refinement.** Step 1 found one real break in A: the table inherits the index's errors, and today
that includes forex never being seeded. Step 2 says the way to cure that is to correct the index's
input, not to override the order by class (S1). It also says a per-arm floor is a requirement
someone sets (S2), which Hussain has set for WATCHING only. A refined A therefore keeps the index
order and names, on every row, the order that placed it (built: the per-row `rank_basis`). It
leaves forex's index to F324 / CL-1404, which landed on 2026-12-11 and changes future ticks. A
refined B (a floor that applies only while a class's index is known to be biased) would need a
bias detector and a number for "biased". That is a new mechanism with a new number, and the bias
is already fixed at its source, so B is not refined further.

**Reconciliation (code · vault · research).** The code (bb3a9cf9) orders by the index. The vault
(C-O7, Q9, Q20) asks for index ordering, entry on merit, and a floor on watching only. The
research (S1) ranks every arm by its own index; S2 says a reserved share is a separate
requirement. All three agree on A. They disagree with a reading of C-G20 that would carry the
watch floor into the table, and Q20's own words settle that reading against it.

**Break-test before adopting (the seven items).**
- reused holdout: none, nothing is fitted;
- hindsight labels: none, the index is computed before the cut each tick;
- small N per cell: the index's own problem (grade E), not the cut's; the cut adds no estimate;
- uncounted trials: none, the order is not tuned;
- cost differences: none, nothing is charged differently;
- a settled ruling it re-opens: none; it applies Q20 and C-O7 as answered, and B would re-open Q20;
- an existing module it duplicates: none; it reads `allocate_attention`'s own index.

**Recommendation: CONFIRM R-CL1403-1 — option A.** The cut orders every patch by the attention
index, with no reserved table rows for any class. The reason: it is the only option that orders
by merit, as Q20 requires. Its one break, the under-seeded forex index, is cured at the index
(F324), and Hussain set no hand-off floor. What would change this: Hussain setting a floor on what
is HANDED to creation, which would make B (S2's constraint) the ruled design.
