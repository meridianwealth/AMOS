# R-CL1403-1 — does the table cut order every patch by the attention index with no reserved class slots? (F322 / CL-1403, PROVISIONAL)

Session A3, worktree wt-A3, 2026-12-11. The build is bb3a9cf9 (ledger addendum 1706); the
build note is `research/R-CL1403-table-cut-by-index.md`. This note carries the four steps of the
one reading the build rests on.

**Four-step: step 4 of 4**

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

## 4. Step 4 — pre-registration

Committed before its gate exists. **Simulation leg:** scripts/mc_r_cl1403_1_floor.py

**The question the gate answers.** On planted fabrics where the index is a noisy reading of each
patch's true value, what does each cut put on the table: the mean true value per tabled row. It
checks the recommendation's premise (A, the index order, beats a reserved class floor while the
index is unbiased) and prices the floor's case (how much B helps while one class's index is biased
low, the F324 situation).

**Worlds** (chosen a priori, stated). 40 patches, 10 in each of four classes (equity, crypto,
forex, commodity). Each patch has 1 to 8 instruments, uniform. True value v ~ U(0, 1) per patch.
Index x = v + N(0, 0.15^2) + beta for forex patches, with beta = 0 (unbiased) or beta = -0.3
(forex read low; reported only). Instrument daily vol is drawn independently of v: crypto
U(0.04, 0.08), others U(0.002, 0.02). This is the shape that made the shipped cut table crypto.
The focus is the 8 highest x. The table holds T = 60 rows. The floor is 5 forex and 5 commodity
rows, which is 10 of 120 scaled to 60. 5,000 worlds per beta per seed.

**Cuts**, each applied to the same world:
- **A** — the focus in x order, then every other patch by x, vol inside a patch (built);
- **B** — A, then the lowest-ranked unfocused rows replaced by the highest-x forex and commodity
  rows not already tabled, up to 5 of each (the floor);
- **D** — the focus in x order, then every other row by vol (the shipped defect).

**Metric:** V = mean true value v over the tabled rows.

**Criteria**, on each seed:
- **P0 (the RED plant):** at beta = 0, V_D < V_A in at least 95% of worlds.
- **P1 (the carrier):** at beta = 0, mean(V_A - V_B) > 0 with its 95% interval (mean +- 1.96 se)
  wholly above 0.
- **P2 (reported, not deciding):** at beta = -0.3, mean(V_A - V_B) with its interval, and the share
  of worlds where B beats A. This is the price of leaving forex's bias to F324.

**Decision.** GREEN iff P0 and P1 hold on both seeds: CONFIRM R-CL1403-1 as step 3 says. RED iff P1
fails on either seed: the recommendation is withdrawn and the ask goes to Hussain neutral, with A and
B and P2's price. AMBER iff P1 holds and P0 fails: the plant is wrong, and the recommendation stands
on steps 1 to 3 alone, said.

**The draws.** Seed 1403, fixed; fresh seed 20261211, declared. One run per seed, no re-runs, no
amendments. The output is kept verbatim in `research/data/R-CL1403/mc_r_cl1403_1_run.txt`.

## 5. Results of the pre-registered gate (pre-registration 035269d9, gate d7f76af8)

One run per seed, output verbatim in `research/data/R-CL1403/mc_r_cl1403_1_run.txt`. **VERDICT
GREEN** on both seeds.

| Seed | beta | share V_D < V_A | mean(V_A - V_B) [95% interval] | share B beats A |
|---|---|---|---|---|
| 1403 (fixed) | 0.0 | 0.9960 | +0.00034 [+0.00025, +0.00043] | 0.0392 |
| 1403 (fixed) | -0.3 | 0.9962 | -0.00314 [-0.00339, -0.00288] | 0.3396 |
| 20261211 (fresh) | 0.0 | 0.9948 | +0.00045 [+0.00035, +0.00054] | 0.0362 |
| 20261211 (fresh) | -0.3 | 0.9958 | -0.00332 [-0.00358, -0.00306] | 0.3470 |

- **P0 holds:** the shipped vol cut loses to the index cut in about 99.5% of worlds.
- **P1 holds:** with an unbiased index, the floor costs value. The cost is SMALL, though: about
  0.0004 of mean true value per row, on a U(0, 1) scale.
- **P2, reported:** with forex read 0.3 low, the floor GAINS about 0.003, and B beats A in about
  34% of worlds. That is the price of leaving the bias to the index. It is real and is ten times P1's
  margin.

**What this changes.** Nothing in the decision: GREEN, so confirm A. But the recommendation is held
to its premise. A is right because forex's under-rating is cured at the index (F324 / CL-1404,
landed 2026-12-11). Had that cure not landed, P2 says a floor would be the better interim. The
reading to watch: whether forex's index rises on the ticks after F324. If it does not, the bias has
another source, and B's case reopens.

**Simulation leg:** scripts/mc_r_cl1403_1_floor.py

**Agreement:** the stores (step 1: a floor admits rows at index 0.059-0.219 over rows at 0.30-0.36),
the research (S1: rank every arm by its own index; S2: a floor is a requirement someone sets) and the
simulation (P1: an unbiased index beats a floor) agree on A. They DISAGREE where the index is biased.
There the simulation (P2) favours the floor, and S1 assumes the index is right. That disagreement is
why the recommendation rests on F324's cure and names the reading that would reopen it.
