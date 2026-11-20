# R-CL879 — the weekly plant power line counts reversion families on TREND (F20)

Session A8, worktree wt-A8, 2026-11-20. Researched at ef56b95d. Cluster F20-HEALTH-ESTATE (dispatched
from batch B-7, Hussain 2026-11-19 "yes"). Logged 2026-11-19 by amos-assistant, found by A11; owned by A8.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/plant_weekly.py` `tally`:
`by_class[cls].append(bool(r.get("final")))` over every honest row, with no family split, read by
`power_receipt` for `OWED = {"TREND": (1.0, 0.5)}`. The plant's own definition,
`scripts/plant_strategies.py` docstring: *"TREND ×6 a block drift that flips sign with persistence ~120
bars, sized so a perfect follower earns ~Sharpe 1.0 — the edge the trend families are FOR; reversal
families should not own it"*. And `plant_weekly.py`'s own docstring: *"TREND by family"*.

1. Our own cached data: the live store, measured below.
2. The failing thing's own docstring says *"TREND by family"*; the code has no family split.
3. Provenance and scope: `OWED`'s figures are R-I48 §5's, for a FOLLOWER (*"perfect-follower Sharpe and
   a real follower's capture"*); its scope is the trend families.
4. Who consumes the value: `power_receipt` compares k/n with the first door's ceiling and a 2-sigma floor;
   the receipt is I49/I50's calibration signal (*"the other doors refuse edges MinTRL would admit"*).

**Answered at step 2 with clause (a): two owners disagree** — the plant's author and the module's own
docstring say by family, the tally counts all. The defect claim SURVIVES.

## Check what exists (S3)

`tools/capability_inventory.py --check "family mechanism"` (2026-11-20): `research/family_mechanism.py`
(time_series / cross_sectional / event: does not separate trend from reversion; ts_momentum and the
reversion families are all time_series). `research/shape_family_map.py` `bias_of` (map version 2, the
2026-10-09 key ruling: *"records each shape's bias direction"*): ts_momentum and breakout read
`continuation`, stretch_reversion and rsi_reversion read `reversion`. `research/pit_companion.py` holds a
local `TREND` tuple (not an owner). The build reads `bias_of`; it lists no family.

## Own measurement (drill step 10) — derived from data, the store named

The live plants store, newest complete seed 20261108 (`data/plants/verdicts_20261108.jsonl` joined to
`truth_20261108.json`), read 2026-11-20 through `tally`: TREND (1, 24) over the four families; the one
pass is breakout. Over the continuation families: 1 of 12; over the reversion families: 0 of 12 (every
one a correct refusal). The ceiling at Sharpe 1.0 x capture 0.5 over 3,300 bars is 0.57; the 2-sigma
floor is 0.37 at n = 24 and 0.28 at n = 12. Both readings (0.04, 0.08) are below both floors, so this
seed's colour does not change; the figure and its floor do (A11's evidence, reproduced).

## Differential (drill step 4)

- **D1, the denominator.** The tally counts cells no family is owed. Evidence: the author's line, the
  module's docstring, and 12 of the 24 cells being reversion families'. **Holds.**
- **D2, the ceiling.** The 0.57 ceiling is for a follower; a reversion family's ceiling on TREND is
  undefined (it is not designed to pass). A per-family ceiling would be a NEW number. Not taken.
- **D3, the plant.** The TREND plant may be too weak for the follower families too (1 of 12). That is
  I50's question, the shortfall the receipt exists to show, and is not changed by fixing D1.

## Gap (R3)

**Missing:** the tally does not know which families an OWED class is owed to. **Today, in its absence:**
`HC.plants.power` reads TREND over twice the cells owed, so a judge that rightly refuses a trend plant
with a reversion rule reads as power lost, and the 2-sigma floor is computed on the wrong n.

**What the mechanism does that the check does not require.** The check is "TREND counts only trend
families". The mechanism (a) reads the family's bias from the RATIFIED map, so a new family is classed by
the map's act, never by an edit here; (b) REPORTS the not-owed cells beside the figure, by family, so a
reversion family that starts passing trend plants is visible; (c) names any family the map does not
know and counts it as before, so an unmapped family can never silently shrink the denominator; (d) keys
the rule by class (`OWED_BIAS`), so a second owed class takes one line.

## Classification (drill step 6)

Not a HALT class. A health receipt's denominator, in a weekly CORRECT-lens receipt: no money, venue,
universe or compliance; no amendment; no append-only rewrite; no external send. **No new number:** the
ceiling, capture and floor rule are unchanged; the bias is the ratified map's. Self-resolved under
Hussain's 2026-10-05 word that health-checker upgrades need no ruling; provisional **R-CL879-1**: an owed
class's power is counted over the families the ratified shape map gives its bias, the rest reported.

## Pre-mortem (drill step 7)

Assume this failed in a month:
1. A family is re-filed by a new map version and silently leaves the denominator. Mitigation: it then
   appears, named, in the not-owed line; the map change is itself a governance act with a version.
2. A mis-mapped family hides a real shortfall. Mitigation: (b), the refusal count by family is printed.
3. The harness gains a family the map does not know and the nightly crashes. Mitigation: `owed_to`
   catches the map's KeyError and counts the cell, named (pinned by a twin).
4. The power line still reads AMBER on this seed and someone reads the fix as wrong. Stated in the
   measurement: the colour does not change on seed 20261108; the figure and the floor do.

## Research, graded (drill step 8)

Research leg run 2026-11-20 (research-leg agent, external literature only). Depth is stated per row; a row read
below full text decides nothing, and a second-hand quote is marked so.

| Grade | Source | Depth | Finding | Bearing |
|---|---|---|---|---|
| A | Nica & Wotawa (2012), EPTCS 86 (WS-FMDS), arXiv 1207.2234 | full text | the mutation score is "the ratio between the number of mutants detected and the total number of mutants" minus "the equivalent ones"; "The mutation score can be significantly improved when removing all equivalent mutants" | cases nothing can or should detect come out of a detection rate's denominator; leaving them in deflates it, as the 24-cell TREND figure did |
| B (preprint, venue not stated; sells nothing) | Cornejo, Pastore & Briand (2021), arXiv 2101.05111 | full text | "Equivalent and redundant mutants may bias the mutation score as an adequacy criterion"; their score is KND/(LNE+KND), LNE "the number of live, nonequivalent mutants" | the same restriction, with the formula stated: shapes the form, does not decide |
| A | Schuler & Zeller (2013), *STVR* 23(5) | abstract only | about 45% of undetected mutants were equivalent; classifying them by hand took about 15 minutes each, and their automatic detector had 75% precision, 56% recall | the bias can be large, and CLASSING cases is costly and fallible: why the class is read from the ratified map, not from each cell's behaviour |
| A | Papadakis, Henard, Harman, Jia & Le Traon (2016), *ISSTA* | abstract (summary) only | what goes into the denominator changed the conclusions of most experiments surveyed | supports it indirectly; no quote is used |
| A — **argues the other way** | Bossuyt et al. (2015), STARD 2015, *BMJ* 351:h5527, item 19 | full text of the item page | "Estimates of diagnostic accuracy may be biased if not all eligible participants undergo the index test"; the excluded must be shown "and the reasons for that" | an exclusion is a source of bias unless every excluded case is counted and its reason given: why the not-owed cells are REPORTED by family and never dropped |

Named and NOT used (not readable in this run): Jia & Harman (2011) *IEEE TSE*; Papadakis et al. (2019); Madeyski
et al. (2014) *IEEE TSE* 40(1), second-hand only; Neyman & Pearson (1933); Cohen (1988).

**The limit, stated.** An equivalent mutant is excluded because it CANNOT be killed, a fact about the code. A
reversion family's TREND cell is excluded because the ratified bias says it is not OWED a pass, a declaration.
That is the exclusion STARD guards against, and the build answers it the way STARD asks: the excluded cells are
counted, named by family, and carry their reason (the ratified map's bias) in the receipt every week.

Decide on A: an owed rate's denominator holds the owed cases; the excluded cells are reported with their reason.

## Reconciliation (drill step 9)

- **Code:** `tally` counts every honest row of a class.
- **Vault / record:** the plant's author (*"reversal families should not own it"*), the module docstring
  (*"TREND by family"*), I49's `OWED` comment (a FOLLOWER's Sharpe and capture), and the ratified shape
  map's bias directions.
- **Research:** a detection rate's denominator holds the cases that can and should be detected (Nica &
  Wotawa 2012, full text), and an exclusion is counted and reasoned in the open (STARD 2015, item 19).

**Where they disagree, and why:** a stale document inside the code, the other way round from usual: the
docstring stated the intent ("by family") and the code was never built to it.

## Simulation leg (drill step 13)

**Simulation leg (planted run):** tests/test_cl879_trend_power_owed.py

No figure, threshold or policy moves: the ceiling (0.57), capture (0.5) and 2-sigma floor rule are I49's,
unchanged; only n is corrected to the cells owed. Drill step 13 owes no simulation. The arithmetic of the
floor at both n is in the measurement above, and the behaviour is pinned by RED plants and GREEN twins in
`tests/test_cl879_trend_power_owed.py`, one of which plants a reading that is AMBER over 24 cells and GREEN
over 12 (6 passes: 0.25 below 0.37; 0.50 above 0.28).

**Agreement:** the code's own docstring, the plant's author and the live measurement (12 of 24 TREND cells
are reversion families', 0 of them passing) agree the denominator is wrong; and the research agrees (Nica & Wotawa 2012). They DISAGREE on
whether to drop the excluded cells: the mutation literature drops equivalents, STARD says count them and
give the reason. The build takes STARD's side: the reversion cells are reported by family, weekly.

## Build (2026-11-20, session A8)

`adaptive_apex/health/plant_weekly.py`: `OWED_BIAS = {"TREND": "continuation"}`; `owed_to(cls, family)`
reads `shape_family_map.bias_of` (True / False, None for a family the map does not know); `tally` counts an
owed class over the owed families and returns `power_not_owed` (k, n), `power_not_owed_families` and
`power_unmapped`; `power_receipt` prints the figure "over the continuation families it is owed to", the
refusal line by family, and any unmapped family. Nothing else in the module moves.

Plants and twins, `tests/test_cl879_trend_power_owed.py` (5): on the base ef56b95d all 5 RED (the three
plants on the figure, and the two twins on the new keys they read); after, 5 of 5, with the 10 of
`tests/test_health_plant_weekly.py` (its family "f" is unknown to the map and counts as before).

Live read after the fix, seed 20261108: *"TREND 1/12 = 0.08 against the first door's ceiling 0.57 ...
over the continuation families it is owed to); 0/12 cells of families TREND is not owed to
(rsi_reversion, stretch_reversion; a correct refusal is a pass not taken; not counted)"*, AMBER, as before.
