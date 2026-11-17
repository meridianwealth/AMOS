# R-CL718 — building comparator d, with (a)'s choice recorded beside it (F183, CL-718)

Session A2, worktree wt-A2, 2026-11-17 ~17:00Z, base 6ae57594. The build leg of a RULED row.
The research that chose d is A8's `research/R-F183-shadow-comparator.md` (f98b5b4d), which is
cited and not repeated here. This note covers what the build adds:
- the plumbing that d needs;
- the break-test of the added (a) record, which the re-ruling asks the builder to do;
- the measurement on today's stores.

**The ruling.** Ledger note 13089836 (2026-11-17), CL-718 RE-RULED by Hussain, *"yes"*. It reads:
*"the shadow challenge's comparator is d (the class-shrunk posterior pass rate), adopted NOW,
and beside every challenge the choice the pre-registered raw-yield comparator (a) would have
made is RECORDED, deciding nothing, so a disagreement and any change in whether hits convert to
passes are visible. The added record is amos-assistant's suggestion, not part of A8's break test
... the builder break-tests it."* It supersedes the 2026-11-16 reading of "adopt d" (f5f4aa0a).

**Claim state.** fold_claim REFUSED at 16:5xZ: *"F183-SHADOW-COMPARATOR-DEPLETION is
ruling-blocked by CL-729"*. The route (split CL-729 out of F183) was asked through
amos-assistant, and it is Hussain's call. This note is the research that runs while the claim
waits.

## 1. Route (R4)

The claim: `adaptive_apex/prospecting/focus_allocator.py` `allocate_attention` still decides
*"beats = (_yield_of(ev) > weakest_yield * (1.0 + SHADOW_MARGIN) and ev.spend > 0)"*, which is
comparator (a). The ruling says d.
- Step 1, cached data: §3 below.
- Step 2, the docstring says the comparator is *"as pre-registered"*.
- Step 6, the ledger: d was ruled on 2026-11-16 and re-ruled on 2026-11-17, and was never built.
  The assistant's measurement under 13089836 reads *"the live loop (release r20261111-b88fad4)
  still promotes on (a)"*.

Answered at step 6. This is an unbuilt ruled intent, the second of addendum 411's three causes.

## 2. Differential, and the gap

**Candidate gap 1 (taken).** The allocator has no pass evidence to compare.
- `PatchEvidence` (attention_index.py) carries looks, finds, spend and trials_in_cluster, and
  no judged-pass count.
- The recut (`presence_seeding.recut_from_bg_progress`) classifies the same outcome rows that
  hold "judged: PASSED", and throws the pass/fail distinction away into a hit.
- So d cannot be computed where the decision is made.

**Candidate gap 2 (rejected).** Only the decision line is wrong, and passes could be read
inside the allocator. Rejected for two reasons:
- The allocator reads no store but the fabric ledger (P-R10).
- A second scan of bg_progress would duplicate the recut. A8's §9 item 7 already says *"the
  recut c, d and e would extend with pass counts, not duplicate"*.

What separates the two gaps: the recut's own vocabulary already sees every "judged: PASSED"
row. Measured in §3: 40 passes in 17,885 recut-countable attempts on mapped instruments.

**THE GAP (R3).** Missing: a judged-pass count that travels with each patch's evidence, and a
comparator that uses it. What the system does today in its absence: it promotes on raw hit
yield. Measured on live data, 20 of the 26 promotions were crypto patches (A8 M1), and crypto's
conversion is the surrogate paradox: 2 passes in 5,071 attempts.

**What the mechanism does that no check requires.** Each challenge row carries both sides' hits,
passes and attempts. That lets a later reader see conversion move, in any patch, without
re-scanning bg_progress at that tick's state. No test needs this. The ruling's "visible" does.

## 3. Measured on this tree's live stores (derived from data)

`research/measure_cl718_d_vs_a.py`, read-only, run 2026-11-17 16:5xZ. Inputs:
`data/prospecting/fabric_ledger.jsonl`, `data/loop_state/bg_progress.jsonl` and
`data/prospecting/universe_u-2026-11-17.json` (live root).

**HINDSIGHT, declared.** bg_progress rows are mostly undated, so every past challenge is
re-decided on TODAY's pass counts. The figures below say how often the two comparators disagree
on the pairs the loop actually drew. They do not say what d would have decided on the day.

| class | recut attempts | judged passes | pooled rate |
|---|---|---|---|
| commodity | 879 | 0 | 0 (floored to 1e-4) |
| crypto | 5,071 | 2 | 0.00039 |
| equity | 10,074 | 28 | 0.00278 |
| forex | 1,861 | 9 | 0.00484 |

Attempts on instruments missing from today's universe: 1,794. They are excluded, exactly as the
live evidence fold excludes them (`inst_patch` from `snapshot.all_nodes`).

**98 challenges, on 69 distinct pairs:**

| | count |
|---|---|
| (a) would promote | 27 |
| d would promote | 13 |
| both | 2 |
| (a) only | 25 |
| d only | 11 |
| **both sides have 0 passes** | **66 of 98** |

- **Disagreement is the common case: 36 of 98.** The added record will carry signal from its
  first weeks.
- **d is mostly a class comparator today.** In 66 of 98 challenges neither side has a single
  pass, so d's verdict is the class prior plus the attempt counts. Examples:
  - equity/US/health promotes over crypto/global/research-only at P = 0.844 on 0/354 against
    0/621;
  - crypto/global/board-admitted (1 pass in 1,393) does NOT promote over equity/EU/staples
    (0/39), at P = 0.19.

  This is A8's own cost line for c and d (*"most of its signal is the class prior"*), now
  measured: 66/98.
- Ten patches hold all 40 passes. equity/US/unclassified (12 of 5,333) and equity/US/semis
  (9 of 503) carry over half.

## 4. Classification (drill step 6)

- A promotion moves the focus, which is the universe/attention path, and d brings new numbers
  into a decision path. Both are classed STOP.
- Both are RULED: 13089836 adopts d *"as presented"*. The constants are those of A8's §6
  table, which the ruling cites through f98b5b4d:
  - N0 = 500 attempts, the prior's strength;
  - PROB = 0.80, d's bar;
  - a class-rate floor of 1e-4, so that a zero-pass class keeps a proper prior.

  Each is chosen a priori in `scripts/mc_f183_shadow_comparator.py`, as that script's lines 95
  and 96 and its `_post` docstring say.
- The re-ruling counts the adoption as one KC4 trial.
- **Nothing new is chosen here.** One condition is added, that the shadow has at least one
  counted attempt. It is a guard, not a number: it is the spec's own *"measured yield"* word
  (`amos_edge_prospecting_v4.yaml` fabric.shadow_challenge) and mirrors (a)'s `ev.spend > 0`.

## 5. Pre-mortem: "this failed in a month: why?"

1. **Passes are silently dropped before the allocator.** FOUND IN THE CODE: `cold_start.seeded`
   rebuilds PatchEvidence field by field (cold_start.py:89), so any new field reaches the
   allocator as its default.
   - Fix: carry through with `dataclasses.replace`, so a future field cannot be dropped either.
   - Plant: seeded evidence keeps its passes.
2. **Old stores read as zero passes.** A presence store written before the build has no n_passes.
   Reading the missing key as 0 would be R4 clause (c)'s silent zero.
   - Fix: a missing count is None, meaning UNMEASURED.
   - d then refuses to promote, and the row says why. It never falls back to (a).
3. **The (a) record is read as a promotion.** The F170 applier (`pending_promotion`), H32
   (`learning_health.analyze_fabric_learning`) and `failure_learning.shadow_line` all key on
   EVENT TYPES.
   - Fix: (a)'s choice is written only into the SHADOW_CHALLENGE row's text, never as a
     SHADOW_PROMOTION.
   - Plant: when (a) beats and d does not, no SHADOW_PROMOTION is written and the next tick
     applies nothing.
4. **H32 mixes two comparators.** Its incumbent win share pools every promotion since
   2026-09-02, and after the switch "the index lost" means a different quantity.
   - Fix: each challenge row names its comparator. H32 and the failure-learning shadow line
     report the share since the first d row, with the (a)-era share beside it.
   - This is a health-checker reading, needing no ruling (memory: "health-checker upgrades need
     no ruling").
5. **A8's parse continuity breaks.** `research/measure_f183_comparators.py` reads the substring
   *"shadow yield X vs weakest focused Y"*. The new row keeps that substring for (a)'s yields.

## 6. Research, graded, and reconciliation

The sources are A8's §5 (S1–S16, graded there) and are not re-fetched. One new primary source
is read, the estate's own spec:
- `amos_edge_prospecting_v4.yaml` P-R35 forbids ranking patches *"by realised or simulated
  performance metrics"*.
- `amos_edge_prospecting_v5_overlay.yaml` P-R40 defines the fabric's own targeting feedback as
  *"passes ... per row handed down, vs the shadow slice counterfactual"*.

**Reconciliation.**

| leg | what it says |
|---|---|
| code | ranks on hits |
| vault / spec | P-R35 bans performance ranking; P-R40 uses gate PASSES as the vindication unit |
| research (A8) | the hit is a paradoxical surrogate |

- They agree once the object is named. A judged pass is a gate outcome, the unit P-R40 already
  scores the shadow slice with. It is not a return, Sharpe or P&L. `run_prospecting.py`'s own
  comment says presence counts are *"P-R35-clean: gate outcomes and survival counts, never
  returns"*.
- The `PresenceRecord` constructor's text scan stays as it is. n_passes is an integer count,
  not text.
- Where the sources differ: P-R39's timing clause (*"consumes simplicity-gate outcomes only
  after the producing batch has closed"*) is for BUCKET vindication, not for the shadow
  comparator. A8's LIMIT L1 (non-adaptive estimate, S15) stands, carried.

## 7. Break-test of the ADDED record (the ruling's ask), the seven items

1. **Reused holdout.** The record decides nothing, so it leaks nothing into this tick. Its risk
   is later: reading it to re-rule the comparator is a look at the same challenges. So **any
   decision read from it is a new KC4 trial and needs its count fixed BEFORE reading.** That is
   written into the pre-registration's dated section, not left to a successor.
2. **Hindsight labels.** None live. Both verdicts are computed from rows written before the tick.
   The §3 measurement IS hindsighted and says so.
3. **Small N per cell.**
   - 36 disagreements in 98 challenges historically.
   - Passes accrue at about 40 per 2.5 months, so a "conversion changed" reading will rest on
     single-digit counts per patch for months.
   - The record stores the raw counts, never a rate alone, so the reader sees the N.
4. **Uncounted trials.** Recording is not a trial. Adopting d is one, per the ruling.
5. **Cost differences.** None. Attention is unmetered this phase, and the pass count rides the
   recut's existing scan with no second read of bg_progress.
6. **A settled ruling it re-opens.** None. The slice, the one-per-tick cap and F170's one-tick
   tenure are unchanged. The margin is replaced by PROB, which is part of d as ruled. P-R35 is
   reconciled in §6, not reopened.
7. **An existing module it duplicates.** The inventory was run with `--check "pass count"`,
   `--check posterior` and `--check shrink`. No library module computes a class-shrunk
   pass-rate comparison; it exists only in the sim scripts. The build extends the recut and
   does not re-scan.

**Break found and fixed in the design:** items 3 and 1 together. A record of verdicts alone
("(a): BEATS / d: does not") would show disagreement but not WHY, and would invite re-ruling
from a rate on N = 0. So the row carries both sides' (hits, passes, attempts), and the
pre-registration names the reading as a future KC4 trial.

## 8. The build, as designed (waits on the claim)

1. `presence.PresenceRecord` gains `n_passes: Optional[int] = None`, with 0 ≤ n_passes ≤ n_hits.
   `save_records` and `load_records` carry it. An old store loads as None. STORE_VERSION is
   unchanged because the field is additive.
2. `presence_seeding.recut_from_bg_progress` counts a pass as an outcome starting
   "judged: PASSED". Its attempts and hits are unchanged (pinned).
3. `attention_index.PatchEvidence` gains `passes` and `pass_attempts`, both Optional, both read
   by nothing in the index. CL-729 owns the index terms.
4. `cold_start.seeded` uses `dataclasses.replace`.
5. In `run_prospecting.allocator`, a patch's passes are summed from the recut's n_passes. Any
   record without the count makes that patch UNMEASURED (None).
6. `focus_allocator`:
   - d decides: the class is the patch id's first segment, the convention cold_start already
     uses; the pooled class rate is taken over the measured evidence; a Beta posterior per
     patch; the normal approximation to P(shadow > weakest) ≥ PROB.
   - It is the same arithmetic as the sim's `_beats("d")`, and a test pins the shipped path to
     the sim function.
   - (a) is computed and recorded only.
   - The row's `reason` names the comparator.
   - Either side unmeasured → no promotion, and the row says so.
7. H32 and `failure_learning.shadow_line` report the share since the first d row, with the
   (a)-era share beside it.
8. `data/prospecting/shadow_preregistration.md` gets a dated section: the comparator d, its
   constants with their R1 basis, the (a) record, and the KC4 note from item 1.

Plants (RED on HEAD, GREEN after) and their twins:
- the d verdict on a crypto-over-equity pair where (a) promotes;
- the seeded field carry;
- an old store reading as UNMEASURED;
- (a)-only → no SHADOW_PROMOTION;
- the shipped path equal to the sim's `_beats("d")`.

**Agreement:** measurement (§3: 36/98 disagree, 66/98 on the class prior alone), the spec
(P-R40's pass unit) and A8's research agree that d is buildable as ruled and P-R35-clean. They
DISAGREE on how much signal d carries today: the measurement says it is mostly the class prior,
and A8 said the same thing as a cost. That is recorded, not resolved: the ruling accepted it.
