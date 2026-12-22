# R-CL1465: crowding v2 is measured per phase but held off the attention index; R-CL1436-1 is now ruled yes (F348-CROWDING-SWITCH-RULING)

Session A11, worktree wt-A11, 2026-12-22. Row CL-1465 (vault `05-build/open-items.md`),
the residual of F341 / CL-1436. Dispatched from batch B-2026-12-22 (Hussain, "batch
approved"). The research behind the switch is `research/R-CL1436-1-crowding-measure.md`
(A1, READY on `tools/ask_readiness.py` at 6c5dffec); this note does not repeat it. It
records the route, the gap, the break test and the own-store measurement of the act
the ruling asked for.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/prospecting/crowding.py`, before
this build: `#: R-CL1436-1, UNRULED: the pre-registered RED branch holds the term off.`
then `APPLY_TO_INDEX = False`; and `phase_crowding`'s docstring: *"Held off (every value
None) unless the phase's record says applied."*

1. **Our own cached data.** Section 4: no phase record exists in the live store.
2. **The failing thing's own docstring.** The block above `APPLY_TO_INDEX` says
   *"Switching it on is the ruling R-CL1436-1, one flag below."* The hold is declared,
   not a defect, until the ruling.
3. **The provenance and its scope.** The False is the pre-registered RED branch of the
   gate in R-CL1436-1 sections 5 and 7. Its scope was "until R-CL1436-1 is ruled".
4. **Who consumes the value.** `boundary_record` (writes `applied` and `reason` into
   the phase record) and, through the record, `phase_crowding`, read by
   `scripts/run_prospecting.py` into every `PatchEvidence(crowding=...)` and so into
   `attention_index`'s `(1 - crowding)` factor. No other reader in `adaptive_apex/`,
   `scripts/`, `tools/` or `tests/` (grep for `APPLY_TO_INDEX`, `HELD_OFF_REASON`,
   `crowding_boundaries`, on this tree at 28488de9).
5. **The store that records what happened.** Section 4.
6. **The ledger.** Addendum 1834, item (1): *"switch crowding v2 into the attention
   index by flipping APPLY_TO_INDEX, with a dated note. His answer, verbatim: 'yes for
   ruling 1'."* This step answered: the scope of the hold (step 3) has ended.

## 2. Differential

- **G1, the flag is still False after the ruling.** Evidence: the code reads False at
  28488de9 and addendum 1834 rules it on. Separates from G2 because a default
  `boundary_record` writes `applied: false` (plant 2 RED on HEAD).
- **G2, the flag flips but a phase already recorded held off keeps the index
  uncrowded.** `record_boundary` appends nothing for a phase already recorded, so a
  held-off record would hold the term off until the next phase boundary. Evidence
  that separates: the live store has no record (section 4), so G2 has no instance
  today; the frozen-phase rule is ratified (R-CL1436-1, step 4), so G2 is a stated
  consequence, not a gap, and is pinned as a twin rather than changed.
- **G3, the live loop does not run the caller at all.** The current release
  `releases/current` is commit 0ba5bb7e (2026-12-07), before F341's caller
  (6d2e8af0, 2026-12-18). So no store exists and the switch reaches the live index
  only when a release carrying both is adopted. That adopt is Hussain's act
  (CL-244), not this build's; recorded as a LIMIT.

## 3. Gap (R3)

**What is missing:** the ruled switch. **What the system does today in its absence:**
every phase record says applied False and `phase_crowding` hands every patch None, so
the attention index carries crowding 0.0 with a declared gap and C-O13 stays unmet.

**What the mechanism does that the check does not require:** the applied record names
its authority (`APPLIED_REASON`: the ruling id, the date and addendum 1834), so a reader
of `data/prospecting/crowding_boundaries.jsonl` can tell an applied phase from a held-off
one and see why, without the ledger; and the frozen-phase rule is pinned explicitly
(a held-off phase stays held off), so the switch cannot be mistaken for a retroactive
re-write of a recorded phase.

## 4. Measured on our stores

Measured on the live tree 2026-12-22 ~19:15Z:
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/prospecting/` holds no
`crowding_boundaries.jsonl` (directory listing; the newest prospecting writes are
dated 2026-12-22 00:24, e.g. `fabric_ledger.jsonl`, `frontier.json`). The release the
loops run, `releases/current`, is `RELEASE.json` commit 0ba5bb7e, and its
`adaptive_apex/prospecting/crowding.py` has no `APPLY_TO_INDEX` (grep, no match).
So no phase has been recorded held off on the live store, and the first record the
live loop writes, after an adopt that carries this commit, will be applied.
`phase_of("2026-12-22")` is 2026-Q4 and `phase_of("2027-01-01")` is 2027-Q1
(`adaptive_apex/prospecting/phase_calendar.py`).

## 5. Classification

The attention index steers where prospecting looks; it places no order, moves no money,
changes no universe membership and no compliance status. The one decision-path change
is a ruled flag (addendum 1834), not a new number. Not a stop under step 6.

## 6. Pre-mortem

Assume this failed in a month. (a) The adopt never happened, so the live index still
reads crowding 0.0: the LIMIT below says so, and the print line in `run_prospecting.py`
names how many patches were applied each tick. (b) About 39 to 48% of null patches take
a term below 0.5 (R-CL1436-1 sections 5 and 7), so the index reorders unmeasurably
different patches: ruled with that limit stated; carried as a LIMIT. (c) Steady crowding
is invisible to the time-series reading: the same.

## 7. Break test before adopting (step 14)

| Item | Finding |
|---|---|
| reused holdout | none: no figure is fitted or chosen here |
| hindsight labels | none: the record is causal by construction (strictly trailing boundaries, R-CL1436-1 step 4) |
| small N per cell | carried: the null-patch spread above; ruled with it stated |
| uncounted trials | none new: the gate rounds 1 and 2 are on the record (19136375, 0f772f36) |
| cost differences | none: the index moves attention, not money |
| a settled ruling it re-opens | the frozen-phase rule: kept, pinned by `test_twin_a_phase_recorded_held_off_stays_held_off`; the pre-registered RED verdict stays recorded, and the switch is by Hussain's ruling, not by re-reading the gate |
| an existing module it duplicates | none: the flag already existed; no new module |

Caught in test: none; every item held on first reading.

## 8. Simulation leg

**Simulation leg (planted run):** tests/test_cl1465_crowding_switched_on.py

Sources (graded; carried from R-CL1436-1 section 4, which read the paper in full text; not
re-read here because this build moves no figure):

| Grade | Source | Read | Used for |
|---|---|---|---|
| A | Lou, D. and Polk, C., "Comomentum: Inferring Arbitrage Activity from Return Correlations", RFS 35(7), 2022 — accepted version, https://researchonline.lse.ac.uk/id/eprint/109318/1/Comomentum.pdf (peer-reviewed; robustness incl. strictly out-of-sample) | FULL TEXT (pdftotext), by R-CL1436-1 | the measure the switch puts into the index |

No new figure, threshold or policy moves beyond the ruled flag. The simulation
behind the switch is R-CL1436-1's gate (`scripts/mc_r_cl1436_1_crowding_wiring.py`,
`scripts/mc_r_cl1436_1b_crowding_wiring.py`), round 2 at 0f772f36.

## 9. Reconciliation and agreement

Code (the flag False, the caller built), vault (CL-1465's cell: *"C-O13 stays unmet
until R-CL1436-1 is ruled"*) and research (R-CL1436-1 section 8, *"Recommendation: yes,
switch it on"*) agree; the ruling (addendum 1834) closes the one open term.

**Agreement:** all three legs agree that the switch is the act owed; the one
disagreement is the pre-registered rule (RED) against the recommendation (on), and
Hussain's ruling settles it while the RED verdict stays on the record.

## 10. Tests

`tests/test_cl1465_crowding_switched_on.py`: 3 plants RED on 28488de9 (flag False,
default record held off, no named authority), 2 twins green on it (a held-off phase
stays held off; the switch moves no measured value). `tests/test_cl1436_crowding_wired.py`
`test_twin_held_off_record_leaves_the_index_unchanged` asks for the held-off branch by
`apply=False` instead of asserting the flag's old value: 6 collected, 6 passed before
and after.

## 11. LIMITS

- The live loop runs release 0ba5bb7e, which has neither F341's caller nor this switch;
  the term reaches the live index only after an adopt carrying both (Hussain's act).
- About 39 to 48% of null patches take a term below 0.5, and steady crowding is
  invisible (R-CL1436-1 sections 5 and 7).

### Break test F348-CROWDING-SWITCH-RULING#1
- attack the check's own claim :: the plant says the shipped caller passes no `apply`; `research/data/R-CL1465/breaktest_seeds.py` walks `scripts/run_prospecting.py` and finds 1 `boundary_record` call (line 429) with 0 `apply` keywords (`research/data/R-CL1465/breaktest_seeds.txt`), so the flag is what the live tick reads
- include files I did not write :: `adaptive_apex/prospecting/attention_index.py:242` applies `(1.0 - crowding) ** CROWDING_EXPONENT`, A1's and the ratified factor; `tests/test_cl1436_crowding_wired.py` `test_twin_applied_record_is_clipped_and_the_index_accepts_it` passes through it
- vary the world size :: `research/data/R-CL1465/breaktest_seeds.txt`, seeds 1436, 7, 20261222, 1, 99: the crowded patch X reads 1.0 on all five; the null patch Y reads 0.75, 0.0, 1.0, 0.0, 0.25. Two of five null readings sit at or above 0.75: the null-patch spread R-CL1436-1 sections 5 and 7 measured and the ruling took with the limit stated (LEFTOVERS LIMIT), not a new fault
- try the obvious fix and show it is wrong :: the obvious fix is to apply the term to a phase already recorded held off; `tests/test_cl1465_crowding_switched_on.py` `test_twin_a_phase_recorded_held_off_stays_held_off` pins why not: it would rewrite a frozen phase (R-CL1436-1 step 4, ratified), and the live store holds no such phase (section 4)
- run it where I did not write the tests :: `py -3.14 -m pytest tests/test_cl1436_crowding_wired.py` (A1's file): 6 collected, 6 passed after the switch
- reproduce on the unchanged code first :: 3 plants of `tests/test_cl1465_crowding_switched_on.py` failed on 28488de9, the commit before `05e789ba`
- walk it on the AST, not on a string :: `research/data/R-CL1465/breaktest_seeds.py` uses `ast.walk` over `scripts/run_prospecting.py` for the call and its keywords, not a grep

Caught in test: none.
