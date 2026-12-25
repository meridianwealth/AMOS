# R-CL1619 — the weekly paired timing print in `plant_weekly`, beside the g2 level

Session A13, worktree wt-A13, F345-SETTLED-RESIDUAL-BACKLOG hand #2, 2026-12-25. Carrier row CL-1619 (settled
CL-774's leftover). Base 74cc143ad.

## 1. Route (R4)

**The claim, with its file and quote.** `MILESTONE_LEDGER.md` addendum 1559 LEFTOVERS: "the weekly paired timing
print in plant_weekly still waits on A8's release of that file (CL-1028, F20), as 1509 recorded — `LIMIT — weekly
timing print unbuilt`". The ruled design, `research/R-CL774-timing-leak-and-rolling-holdout-four-steps.md` §3.2
Ra-1 (RATIFIED, addendum 1542 item 10): "`adaptive_apex/health/plant_weekly.py`'s tally reports the paired timing
reading beside the g2 level: the pairs whose leaked p is lower, the shift in sd, and the 0.05 counts each side.
`HC.plants.leak`'s state is still decided by the g2 level alone."

**Step that answered: 4, who consumes the value.** The reading exists as `scripts/plant_strategies.py`
`paired_timing` (built under 1509, pinned by `tests/test_cl774_retry_window.py::test_ra1_...`), and the verdict
rows carry `timing_dev` since the 2026-12-13 seed. Its only caller was that test: `plant_weekly.tally` and
`receipts_from_tally` (the weekly read, the one consumer the ruling names) never called it. CL-1028 (the file's
release) reads "~~OPEN~~ FIXED 2026-12-02", so the wait 1559 names is over.

## 2. Check what exists

`tools/capability_inventory.py --check "paired timing"` and `--check "timing permutation"`: the only matches are
`health/plant_weekly.py` (this build's docstring) and `research/selection_overfit.py` (the SHADOW block).
`grep -rn paired_timing` on the base: `scripts/plant_strategies.py:275` (the function), `selection_overfit.py:133`
(a pointer to it), `tests/test_cl774_retry_window.py:109-114`. So the computation exists once, in `scripts/`; the
build MOVES it, it does not write a second one.

## 3. Measure on our stores

Derived from data, the live plant store `data/plants/` read-only (`research/cl1619/live_print.txt`): ten verdict
files; the eight seeds 2026-09-30 to 2026-11-08 carry no `timing_dev` (judged before R-CL774-1); 2026-12-13 and
2026-12-20 carry it on 240 of 240 rows.

| seed | differing pairs | measured | leaked p lower | shift (sd) | < 0.05 honest / leak |
|---|---|---|---|---|---|
| 20261108 (committed fixture) | 82 | 82 | 66 | -0.634 | 10 / 31 |
| 20261213 | 102 | 102 | 90 | -0.705 | 6 / 25 |
| 20261220 | 101 | 101 | 83 | -0.644 | 4 / 24 |

The sign Ra-1 rests on (the leak shows MORE timing skill on the real judge) holds on both live seeds. The built
receipt on the live store (seed 20261220): AMBER from the g2 level (80/120 pairs lifted, +0.034), and the timing
line beside it; state unchanged by the timing.

## 4. Differential

- **G1 (taken): the reading exists and its one consumer never reads it.** Evidence: the function and the stored
  field both exist; `tally` has no timing key on the base (plant 1 fails with KeyError).
- **G2: the harness does not store the block.** Separated by §3: 240 of 240 rows carry `timing_dev` on the two
  newest seeds. Rejected.
- **G3: the ruling meant a new gate.** Separated by Ra-1's text: "recorded ... `HC.plants.leak`'s state is still
  decided by the g2 level alone". Rejected; the build moves no state.

## 5. Gap (R3)

**Missing:** a weekly read of the paired timing reading. **Today:** the figure is computed only when a session
runs the script function by hand; the sign and size R-CL774-1 rests on (66/82, -0.634 sd) are asserted from one
2026-11-08 seed and never re-read, and a turned sign would be learned from nobody.

**What the mechanism does that the check does not require:** (i) the script and the weekly read share ONE
function (`scripts.plant_strategies.paired_timing is plant_weekly.paired_timing`), so the two cannot drift;
(ii) a seed with no measured pair prints UNMEASURED, never 0 of 0 (clause (c)'s shape: an absent reading is not a
value); (iii) pairs whose timing was not MEASURED are counted ("m of n differing pairs measured"); (iv) a week the
sign turns is named in words against seed 20261108's 66/82 — still moving no state.

## 6. Classification

Not money, a venue order, the universe or compliance; no §51/§46.3 amendment; no append-only rewrite; no external
send. **No new number in a decision path:** the print decides nothing; the sign test is "more than half the
measured pairs", the same majority rule `receipts_from_tally` already uses for the g2 level, and it changes words
only. `TIMING_MEASURED_ON = "20261108"` names the seed of record (R-CL774-1 §1), not a threshold. Eng, no ruling.

## 7. Pre-mortem

Assume it failed in a month. (a) The harness stops storing `timing_dev` and the print reads UNMEASURED for weeks
unseen — mitigated: it says UNMEASURED by name on the receipt, and the seed's age is already on `inputs_note`.
(b) Someone reads "SIGN TURNED" as a leak alarm and gates on it — mitigated: the line says "decides nothing" and
names R-CL774-1 (a); a gate is a ruling. (c) The script's callers break on the move — mitigated: the name stays in
`scripts/plant_strategies.py` (re-export), `test_cl774`'s pin passes unchanged.

## 8. Research, graded

| Grade | # | Source | Finding |
|---|---|---|---|
| D | S1 | `data/plants/verdicts_2026121{3,20}.jsonl` (§3) | the sign holds on both live seeds; 0 unmeasured pairs. |
| D | S2 | `research/R-CL774-gate/plant_timing_20261108.jsonl` (committed 29f6bbf3) | 66/82, -0.634, 10/31: reproduced through `tally`. |
| A | S3 | White 2000; Bailey, Borwein, López de Prado and Zhu (PBO); Kaufman, Rosset and Perlich 2011 — as graded in `research/R-CL774-gate/sources.md` Q1 | NOT USED: not read in full by this session (A10 read them for R-CL774-1, the ratified design built here); nothing in this build rests on them beyond the ruling itself. |
| E | S4 (argues the other way) | bioLeak, arXiv 2604.10965, as graded in the same file: "the permutation-gap test detects prediction-label association rather than leakage specifically" | argues against treating the permutation as a leak signal at all; consistent with printing it as a description and gating nothing. |

**Graded leg: none read in full** by this session; the build carries out a ratified design whose research leg is
R-CL774's.

## 9. Reconciliation

Code: the reading exists in `scripts/` and is stored on every new verdict row; the weekly read ignored it. Vault:
CL-774's cell and addendum 1559 name the print as owed (LIMIT). Research: R-CL774's sources say record, do not
gate. They agree; the disagreement found is between the ruling's intent and the code (an unbuilt intent, the
second of addendum 411's three causes), now built.

## 10. Simulation leg

**Simulation leg (planted run):** tests/test_cl1619_weekly_paired_timing_print.py

No figure, threshold or policy moves, so no `scripts/mc_*` gate is owed. The tally and the receipt are run on
sealed plant directories (truth hashed into a manifest, as the harness writes them), on the committed 20261108
store and on planted pairs; the live store was read once, read-only (§3).

## 11. Break-test before adopting (addendum 411's seven items)

1. Reused holdout: none; nothing is fitted or selected.
2. Hindsight labels: none; the pairs and their trap labels are the harness's, sealed before the judge.
3. Small N per cell: 82-102 measured pairs per seed; the sign rule reads a majority, not a tail. Stated, not a rate.
4. Uncounted trials: none; the print selects nothing, so no trial enters any pool.
5. Cost differences: none; no cost is read.
6. A settled ruling it re-opens: none. R-CL774-1 (a) Ra-1 is built as ratified; `HC.plants.leak`'s state is the
   g2 level's (twin test); the role string still says "provisional" as 1509 wrote it — left as is, the ratification
   is on the record (addendum 1542) and the string is pinned by `test_cl774`'s `startswith("RECORDED")` only.
7. An existing module it duplicates: **broke at design and fixed** — the first reading was to call the script
   from the library; a library importing `scripts/` inverts the estate's direction, so the function MOVED into
   `plant_weekly` and the script re-exports it. One copy, pinned by identity.

## 12. Plants

On base 74cc143ad (`research/cl1619/plants_on_head.txt`): 10 collected, 9 failed (no `leak_timing`, no print, the
script's function is its own), 1 passed (the script's name reproduces step one). Built: 10 passed. Every test file
naming `plant_weekly` or `plant_strategies` (11 files): 95 collected, 95 passed (`research/cl1619/neighbours.txt`).

## 13. Agreement

**Agreement:** the ruling (Ra-1), the leftover (1559), the stored field and the live measurement agree: the reading
is stored, its sign holds on both live seeds, and it now prints weekly beside the g2 level and decides nothing.
Disagreement: none found; the one tension (the role string's "provisional") is stated in §11.6, not changed.

Residual: none.
