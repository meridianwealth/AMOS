# Pre-registered shadow-challenge parameters (P-R5)

**Written 2026-09-02, before the first allocator tick.** Changing any value
after a tick has used it is a phase re-ruling, KC4-countable (R-CL-17).

| parameter | value | basis (R1) |
|---|---|---|
| shadow slice | 10% of L0/L1 looks per tick | chosen a priori — the reusable-holdout/H9 lesson sized small enough not to starve focus; grade E until the router measures the slice's yield |
| promotion margin | shadow patch yield must exceed the weakest focused patch's yield by ≥ 20% (relative) | chosen a priori; grade E — mirrors T-R17's anti-churn posture |
| promotions per tick | at most 1, displaced patch named in the ledger | spec P-R5, verbatim |
| rotation | seeded deterministic rotation over non-focus patches, seed = tick ordinal | standing rule: no unseeded randomness |

## Dated section, 2026-11-17: the comparator is d (F183 / CL-718, RULED)

**Ruled by Hussain, ledger note 13089836 (2026-11-17, "yes")**, superseding the
2026-11-16 reading of "adopt d" (f5f4aa0a). The QUANTITY the challenge compares
changes. The slice, the one-promotion-per-tick cap, the rotation and the
opponent (the weakest focused patch) are unchanged, and so is F170's one-tick
tenure. Built in `adaptive_apex/prospecting/focus_allocator.py` (`_d_verdict`,
`d_probability`); the build note is `research/R-CL718-comparator-d-build.md`.

| parameter | value | basis (R1) |
|---|---|---|
| comparator | d: promote when P(v_shadow > v_weakest) >= the bar, each side's Beta posterior on judged passes (an outcome starting "judged: PASSED") per recut attempt, prior centred on its class's pooled rate | ruled, 13089836, through A8's research/R-F183-shadow-comparator.md (f98b5b4d) |
| class | the patch id's first segment | the convention cold_start already uses |
| prior strength N0 | 500 attempts | chosen a priori in scripts/mc_f183_shadow_comparator.py; ruled with d |
| bar PROB | 0.80; it replaces the 20% margin as the deciding test | chosen a priori in the same script; ruled with d |
| class-rate floor | 1e-4 (one pass per 10,000 attempts), so a class with no pass keeps a proper prior | chosen a priori in the same script's `_post`; ruled with d |
| unmeasured | either side without a pass count, or a shadow with no counted attempt, promotes nothing and the row says so; d never falls back to (a) | R4 clause (c): a missing count is not a measured zero |
| the 20% margin row above | now governs only (a)'s RECORDED verdict, which decides nothing | 13089836: (a)'s choice is recorded beside every challenge |

**KC4.** Adopting d is ONE KC4 trial, as the ruling counts it. **Reading the
recorded (a)-vs-d disagreement to re-rule the comparator is a NEW trial, and
its count is fixed BEFORE the record is read** (the break-test of the added
record, R-CL718 section 7, items 1 and 3). The record stores both sides'
finds, passes and attempts, never a rate alone, so the N under any reading
is visible.
