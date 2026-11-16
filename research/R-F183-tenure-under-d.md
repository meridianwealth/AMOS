# R-F183-T — how long an applied shadow promotion holds, re-done under comparator d (F183)

Session A2, worktree wt-A2, 2026-11-16. Base aa475bbd. RESEARCH ONLY: folded into F183 with
CL-729 by amos-assistant. The item was sent back by Hussain (*"send all the thin ones back so
they go through the four step method"*).

**The item.** A8's self-resolved PROVISIONAL under addendum 1221 (F170 / CL-687): an applied
promotion holds ONE tick, then the index governs. It stays in force as built meanwhile
(LEFTOVERS: *"LIMIT — measured: no holding tenure reaches the 0.05 materiality, gate GREEN on 3
seeds"*).

**The audit's five gaps, and where each is answered here:**
1. The 0.05 materiality had no sensitivity check → §6 reports the verdict at 0.01, 0.02, 0.03
   and 0.05, and a gain must also exceed 2× its across-seed sd.
2. The plant criterion and two world calibrations changed after smoke runs → here nothing was
   changed; one execution-only smoke is disclosed in §6.
3. R-F170 §5's sources were carried, not re-read → §4, re-read this session.
4. The worlds were stationary → `mixed_break` adds breakpoints.
5. **It was simulated under the raw-yield comparator, which CL-718 replaced with d** → every
   policy here challenges and re-challenges with d. Each is run under the shipped index and
   under CL-729's recommended fh|300.

## 1. Route (R4)

**The claim.** `adaptive_apex/prospecting/focus_allocator.py` applies a promotion at the next
allocating tick, and after that tick the index governs (`pending_promotion`; R-F170 §6:
*"Tenure is one tick … This choice is PROVISIONAL"*).

1. **Cached data.** A8 measured 24 promotions in 94 ticks and live focus churn of about 0.2
   slots a tick (R-F170 §4, L1). Under d, promotions will be rarer: in A8's live-like world d
   promotes fewer than a does (R-F183 §8).
2. **The docstring** names one tick as F170's choice.
3. **Provenance.** "chosen a priori … PROVISIONAL". The spec (`fabric.shadow_challenge`) says
   *"is promoted at the next cadence tick"* and is silent on tenure.
4. **Consumers.** The focus feeds `emission.run_tick`'s table order, the creation loop's hand-off
   and the pre-screener's `patch_rank`. H32.fabric.improving counts promotions.
5. **The store.** It carries 2 days of applied one-tick promotions, too few to measure a tenure.
6. **The ledger.** Under addendum 1221 the item is a PROVISIONAL, now sent back. There is no
   other disposition.

**What answered:** nothing. Clause (b): silence is not an explanation, so the question
survives to research.

## 2. Break-test of the options, under d

| option | where it breaks under d | evidence |
|---|---|---|
| **one_tick** (as built) | **Exposure without learning.** d's posterior has prior strength N0 = 500 attempts. One tick gives the promoted patch 6, which moves its posterior by about 1%. The challenge exposes a winner but never learns whether it was right, and d's next verdict on it is the same. Lattimore & Szepesvári §33.2 (U2): an arm "must be played sufficiently often to be distinguished" | arithmetic: 6 / (500 + n) |
| **rechallenge** (hold while d still wins) | **Sticky.** For the same reason, d's verdict barely moves while the patch is held, so a holder stays almost indefinitely. Holders accumulate and crowd the index's slots. Every re-check consults the shadow's counterfactual again (Dwork U1) | arithmetic; simulated |
| **mvt** (hold while the posterior mean ≥ the pooled pass rate) | **Class-confounded.** The posterior is dominated by the class prior, so a holder in a high-pass class (forex, equity) holds and one in crypto never does, whatever the patch does. A8's surrogate paradox comes back through the exit rule. Charnov's rule compares the MARGINAL rate, and d's posterior is a cumulative one | M4 (A8); simulated |

**The refinement, from the research (§4):** **exposure** — hold EXPOSE = 5 ticks unconditionally,
which gives 30 attempts, then re-challenge with d.
- This is a learning block, then a re-check: Perchet et al. (U6) "a very small number of batches";
  Lattimore §33.2 (U2) a minimum exposure; Garivier–Moulines (U3) keep re-checking under drift.
- EXPOSE = 5 is **chosen a priori**: a block about the size of the live inter-promotion gap (94
  ticks / 24 promotions ≈ 4 ticks, R-F170 §4).
- It still re-uses the shadow (Dwork), but once per block, not once per tick.

## 3. Reconciliation

- **Code:** one tick.
- **Spec:** silent on tenure.
- **Research:** a minimum exposure, then a re-check, with forgetting under drift (§4).
- **Why they disagree:** **an assumption overturned**, not a stale document. F170 chose one tick
  under a raw-yield comparator, where 6 attempts move a hit-yield estimate by a lot (hits are
  60–90% of attempts). Under d, the comparator reads a rate of about 0.3% with prior strength
  500, so one tick buys almost no information. The reason one tick was enough no longer holds.

## 4. Research at the breaks (re-read this session)

Read 2026-11-16 by a delegated reader. Quotes are verbatim, from arXiv abstracts and the free
book PDF; the journal-of-record versions were **not read**.

| # | source | grade | read | verbatim | favours |
|---|---|---|---|---|---|
| U1 | Dwork et al. 2015, reusable holdout (arXiv 1506.02629) | A | abstract | "Reusing a holdout set adaptively multiple times can easily lead to overfitting to the holdout set itself." | **against one_tick and rechallenge**: fewer, coarser consultations |
| U2 | Lattimore & Szepesvári 2020, *Bandit Algorithms* (free PDF) | A | full text | §33.2: "each suboptimal arm must be played sufficiently often to be distinguished from the optimal arm"; §31.2: "any algorithm anticipating the possibility of an abrupt change must frequently explore all suboptimal arms to check that no change has occurred." | a minimum exposure, AND re-checking |
| U3 | Garivier & Moulines 2011 (arXiv 0805.3415) | A | abstract | "the distributions of rewards remain constant over epochs and change at unknown time instants." | **against an indefinite hold** |
| U4 | Charnov 1976 | primary NOT READ; restatement only (C until read) | Wikipedia | "when the marginal capture rate in the patch drops to the average capture rate for the habitat" | a rate-based exit; it compares the MARGINAL rate |
| U5 | Dekel, Ding, Koren & Peres 2014 (arXiv 1310.2997) | A, **against one_tick** | abstract | "the player incurs a unit cost each time he switches actions" (the rate itself was cut by the tool) | holding / batching |
| U6 | Perchet, Rigollet, Chassang & Snowberg 2016 (arXiv 1505.00369) | A | abstract | "a very small number of batches gives close to minimax optimal regret bounds."; "we derive optimal policies with low switching cost" | a block hold |

**Pattern.** No source supports exposing for one step and learning nothing (U2, U5, U6). No
source supports holding without re-checking (U2 §31.2, U3). The reconciled shape is
**exposure, then a re-challenge**. That is a synthesis across the sources; none states it for a
top-8 focus.

## 5. Gap and classification

**Gap (R3).** The tenure gives a promoted patch too little exposure for the ruled comparator to
learn from it. Today, under d, a promotion buys 6 attempts and then the index governs, whether
or not the patch was a real winner.

**Classification.** A promotion rule in a decision path (the focus), and a self-resolved
PROVISIONAL that was sent back. It goes to the sitting: one ask (§9).

## 6. Simulation: pre-registration

Written before the run. Script `scripts/mc_f183_tenure_under_d.py`; its header and `R24` literal
carry this text.

**Disclosure (break-test item 4).** One execution-only smoke ran every cell once (seed 1, world
0) to check that the code runs. Nothing was printed or scored. Seed 1 is excluded. Two dead
no-op lines were then removed (`if False` branches), with no change to the logic. No constant
moved.

**Policies:** none (the plant) · one_tick (as built) · rechallenge · mvt · exposure (EXPOSE 5).
Promotions are by d (P ≥ 0.80, N0 500, as ruled), at most one a tick, applied at the next tick.

**Indices:** shipped (hit|24) and fh|300 (CL-729's recommendation).

**Worlds** (from `mc_cl729_index_terms`, with the same constants and depletion 300):
confounded · aligned · mixed (the live-like world) · mixed_break, which is mixed with half the
patches redrawing their true rate from their class at a uniform tick (BREAK_P 0.5, a priori).
40 worlds per kind per seed.

**Score:** value over oracle (VoO). Also reported: applied share, barren share (slot-ticks on a
patch below the mean true v), promotions, and churn.

**Decision rule.**
- (i) **Plant:** `none` has an applied share below 1 on every cell → RED.
- (ii) **A holding policy replaces one_tick** only if, under BOTH indices:
  - in `mixed` AND `mixed_break`, its gain over one_tick is ≥ MATERIAL = 0.05 on every seed
    AND its mean gain is > 2 × the across-seed sd;
  - in `confounded` and `aligned`, it loses ≤ NO_LOSS = 0.02 on every seed.
- Otherwise **one_tick stands**.
- (iii) **Sensitivity, reported and not deciding:** the qualifying set at MATERIAL 0.01, 0.02,
  0.03 and 0.05.
- **Seeds:** 7, 11 and 739936 (2026-11-16's ordinal).
