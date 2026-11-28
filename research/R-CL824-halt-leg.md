# R-CL824 — the interval receipt's HALT-class leg and its sitting cap, read from the ratified file (F20 / I52)

Session A8, worktree wt-A8, 2026-11-19. Researched at 6f355d82. Cluster F20-HEALTH-ESTATE
(dispatched from batch B-7, Hussain 2026-11-19 "yes").

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/governance_interval.py`,
`receipt_from`, prints on every run:
*"HALT-class acts without a ruling: SKIPPED — the HALT list is X24's, unratified || sitting cap
K: unruled (X24)"*, and its docstring says the leg *"needs the HALT list, which is X24's and
unratified, so that leg is SKIPPED"*.

1. Our own cached data: `config/delegation_interval.yaml` reads *"RATIFIED BY: Hussain
   Chinikamwala ON: 2026-10-06"*, carries `halt_classes` ids 1-8 and `sitting.capacity_K: 4`.
2. The failing thing's own docstring: says unratified, dated by its own text to before
   2026-10-06 (CL-93's build). It was true when written.
3. Provenance and scope: X24 was RATIFIED 2026-10-06 (addendum 602, the file's own header).
4. Who consumes the value: `adaptive_apex/alerts/rulings.py` `capacity_k` reads K from that one
   file (*"the ONE source of the batch size"*); `adaptive_apex/governance/earned_authority.py`
   reads the same file and keys its `HALT_KEYWORDS` 1-8. Two owners read the file; the receipt
   does not. **Clause (a): the contradiction between the receipt and those two owners IS the
   finding.**
5. The store: the health receipts print the stale line every night (the row's evidence, A5,
   2026-11-17).

**Answered at step 4. The defect claim SURVIVES:** the receipt never re-read the file.

## Check what exists (S3)

`tools/capability_inventory.py --check` on `halt_classes`, `HALT class`, `halt_class`,
`delegation_interval` (2026-11-19):
- `governance/earned_authority.py`: `halt_classes_of(text)`, keyword classing, grade D,
  *"Wide on purpose: a false hit adds a class, which can only make an item MORE likely to be
  asked."*
- `alerts/rulings.py`: `capacity_k(path)`, the one reader of K; raises `CapacityUnavailable`.
- No module loads the `halt_classes` LIST itself. `earned_authority` hard-codes the ids 1-8 as
  its keyword keys.
- Tests: `tests/test_governance_interval.py`, `tests/test_cl105_presentation_route.py`. No test
  pins the text "unratified" (grep 2026-11-19).

The build reuses `capacity_k` and `halt_classes_of` and duplicates neither.

## Own measurement (drill step 10) — derived from data, the store named

Measured on this tree against the live `MILESTONE_LEDGER.md` and the vault closure build order,
2026-11-19, `assess("2026-11-19", ...)` with no queue and no tickets:
- 181 provisionals, 142 settled, **39 waiting** (38 ledger, 1 build order).
- `halt_classes_of` on the 300-character cut the receipt keeps: 21 of 39 waiting hit a class.
- `halt_classes_of` on the FULL RULINGS paragraph: **29 of 38** ledger provisionals hit a
  class. Per class over all 181 (cut text): 1:2, 2:19, 3:9, 4:38, 5:6, 6:5, 7:28, 8:1.
- **Hand-read of the nine waiting provisionals that hit a never-graduate class (1, 2, 3, 6):**
  - plausible: ADD-1138 R-CL527-1 (*"is not admitted, and discovery's approval of it is
    withdrawn"*: a universe change, class 3); ADD-1100 R-CL577-2 (*"the cost screen at a
    required gross Sharpe of 1.0, raised as near his boundary"*: a newly read number, class 7,
    though the keyword hit was class 3 "screen").
  - ambiguous: ADD-1124 (pausing an admitted family), ADD-1152 (*"T2 sends Kraken's engine
    deadline"*: order-path behaviour, not an external send), ADD-1161 (approvals' basis).
  - false: ADD-1139 (*"the past IBKR OK runs are never rewritten"*: the opposite of class 5),
    ADD-1182 (*"focus allocator"*), ADD-1217 (*"no exit variant ... is admitted"*: nothing
    built), ADD-1219 (*"Kraken BTC-USD's ... spread verdicts"*: a measurement).
  - So: 2 plausible, 3 ambiguous, 4 false of 9. **The keyword reader's false-hit rate on this
    set is 4/9 at best and 7/9 at worst.**
- Stated classifications: of the 39 waiting, the RULINGS block or the cited `research/R-CL*`
  note states a classification for about 6 (`m824b`, 2026-11-19): ADD-1122, 1164, 1221, 1250,
  1277 and the 1201/1219/1244 bodies. The file's requirement (*"listed for the sitting, with
  its CLASSIFICATION as well as its result"*) is met by a minority, in free text.

## Differential (drill step 4)

- **D1, a stale read only.** The receipt reads nothing from the file; the fix is to read K and
  the HALT list. Evidence: the file is ratified, two peers read it, the receipt prints a false
  "unratified". **Holds**, and is the whole of the false text.
- **D2, a grading gap.** Even with the file read, nothing classes a self-resolved act into a
  HALT class. Evidence: the measurement above. A keyword grade fires on 29 of 38 and is wrong on
  4-7 of 9 hand-read; a stated-classification grade is silent on ~33 of 39. **Holds**: no
  honest grader exists yet.
- **D3, the leg is mis-specified.** "HALT-class acts without a ruling" might belong to the
  commit route (acts are commits, not provisionals). Evidence against: the module's object is
  the self-resolved provisional (the ratified `provisional:` block), and the commit route has no
  HALT classing either. Not the gap here; named for CL-92's drift lens.

The gap is D1 + D2: read the file, and put the HALT-class SUSPECTS in front of the reader by
class without grading on a reader measured at 4-7 false of 9.

## Gap (R3)

**Missing:** the receipt never reads `config/delegation_interval.yaml`. **Today, in its
absence:** every nightly prints that X24 is unratified and K unruled, six weeks after both were
ratified, and grades and names no HALT-class act at all, so a self-resolved universe change
(ADD-1138) waits among 39 provisionals with nothing marking its class.

**What the mechanism does that the check does not require:** it reads the ratified HALT list and
K through the estate's one reader (and fails LOUD, naming the reason, if the file is unreadable
or its class list is not 1-8, instead of printing a stale word); it names every waiting
provisional that hits a never-graduate HALT class, with its classes, read on the FULL RULINGS
paragraph rather than the 300-character cut; and it states how many daily sittings the waiting
set needs at the ruled K and cadence.

## Classification (drill step 6)

Not a HALT class. A health receipt's detail text, in SHADOW; no money, venue, universe or
compliance; no amendment; no append-only record rewritten; no external send. **No new number
reaches a decision path:** K and the cadence are read from the ratified file, and the receipt's
outcome rule is unchanged (the HALT leg is reported, not graded). The choice NOT to grade is
self-resolved under Hussain's 2026-10-05 word that health-checker upgrades need no ruling, and
goes to the sitting as provisional **R-CL824-1**.

## Pre-mortem (drill step 7)

Assume this failed in a month:
1. The keyword list names 20 suspects nightly and nobody reads them (alarm fatigue). Mitigation:
   only never-graduate classes are NAMED; the rest are counted.
2. The file is re-ratified with a ninth class and the leg silently ignores it. Mitigation: the
   loader refuses a list that is not exactly the keyword reader's ids, and says so.
3. `capacity_k` raises and the receipt crashes the nightly. Mitigation: caught, printed as
   UNREADABLE with the reason.
4. A true HALT-class self-resolution hits no keyword and is missed. Not mitigated here: a
   miss-rate needs labelled truth, which is CL-812's aimed-plant work. Named as a limit.

## Research, graded (drill step 8)

Research leg run 2026-11-19 (research-leg agent). Most journal full texts were blocked; the
depth is stated per row, and a quote marked second-hand is NOT verbatim from the paper.

| Grade | Source | Depth | Finding | Bearing |
|---|---|---|---|---|
| A | Bliss, Gilson & Deaton (1995), *Ergonomics* 38(11):2300-2312 | abstract | "most subjects (about 90%)" matched their response rate to the alarm's true rate (alarms true 25/50/75%) | A flag that is false 4-7 times in 9 would be answered about as often as it is right, true flags included: do not grade on it |
| A | Dixon, Wickens & McCarley (2007), *Human Factors* 49(4):564-572 | second-hand | false-alarm-prone automation hurt both compliance and reliance; miss-prone hurt reliance only | False alarms are the costlier error for a monitor someone must act on |
| A | Parasuraman & Riley (1997), *Human Factors* 39(2):230-253 (review) | second-hand | operators disuse false-alarming systems, often because the base rate was ignored when setting the trade-off | True HALT self-resolutions are rare, so a sensitive keyword reader is mostly false: report, not grade |
| A | Corbin et al. (2023), DEPLOYR, *JAMIA* 30(9):1532-1542 | full text (arXiv 2303.06269) | "Silent trials are necessary before ML applications are integrated into clinical work-streams"; prospective AUROC 0.01-0.08 below retrospective | Supports SHADOW (the receipt already is) and warns that a reader tuned on the stored record overstates itself: the 9-row hand-read sets no bar |
| B | Cvach (2012), *Biomed Instrum Technol* 46(4):268-277 (integrative review incl. non-research items; sells nothing, graded B for evidential weight) | second-hand | alarm fatigue tracks "high false alarm rate, poor positive predictive value" | As Bliss |
| A — **argues the other way** | Wickens, Hutchins, Rice, Keller & Hughes (2009), *Human Factors* 51(4):446-462 | bibliographic page only | ~45% of 495 real ATC conflict alerts false, yet "does not appear to induce cry wolf behavior": experts checked each alert against the radar | A false flag is cheap when each is checkable against its source. That is why the leg NAMES the never-graduate hits (each checkable against its addendum) instead of hiding them |
| A — **argues the other way** | Getty, Swets, Pickett & Gonthier (1995), *J Exp Psychol Appl* 1(1):19-33 | second-hand | responses at each PPV were "essentially optimal for the cost-benefit structure" | Whether false flags matter depends on miss cost vs check cost: a governance input, not a figure. No threshold is set here |
| E | (none found) keyword flags vs the record's own stated class, for policy records | — | no primary study | Worth pre-registering on our own record: CL-812's aimed plants and false-alarm rate |
| A (contested) | Blair & Maron (1985), *CACM* 28(3):289-299 | second-hand | full-text keyword search retrieved "less than 20 percent" of relevant documents | Keyword readers also MISS; the pre-mortem's item 4 is a named limit |

Decide on A: do not grade a monitor whose false rate is this high; name the checkable hits, run
silent, and measure before any adoption.

## Reconciliation (drill step 9)

- **Code:** the receipt says unratified; `rulings.capacity_k` and `earned_authority` read the
  ratified file.
- **Vault:** I52 HC-GOV-INTERVAL OPEN, *"nothing for the receipt's remaining legs"*; CL-824's
  row.
- **Ledger:** addendum 602 ratified X24; 718 ruled the routing half (CL-105, built).

**Where they disagree, and why:** a stale document inside the code (the docstring and the detail
string were true at CL-93's build and were never re-read when X24 was ratified two days later).

## Simulation leg (drill step 13)

No figure, threshold or policy moves: K and the cadence are ruled values read from their file,
and the outcome rule is unchanged. Drill step 13 owes no simulation. The behaviour is pinned by
RED plants and GREEN twins in `tests/test_cl824_interval_halt_leg.py`.

## Break-test (drill step 14)

- Reused holdout / hindsight labels / small N per cell / uncounted trials: no fitted figure;
  the hand-read of 9 is used only to REFUSE grading, never to set a bar.
- Cost differences: none.
- A settled ruling it re-opens: none. It applies X24 (602) as ratified and leaves 718's
  routing as built.
- An existing module it duplicates: none; it calls `capacity_k` and `halt_classes_of`.

**Agreement:** code (two readers), vault (I52 open on this leg) and ledger (602) agree the file
is ratified and the receipt is stale. They DISAGREE on nothing about K. On the HALT leg the
research and the measurement agree that a keyword reader cannot grade; the vault asked for the
leg graded, and this build reports it instead, as provisional R-CL824-1.

## Build (2026-11-19, session A8; claim at 6f355d82, researched at 6f355d82)

`adaptive_apex/health/governance_interval.py`: `halt_list`, `interval_facts`, `_interval_text`;
`Provisional.ruling_text` (the whole RULINGS paragraph); each assessed row carries `halt_classes`;
`receipt_from(..., interval=)`; `interval_receipt` passes `interval_facts()`. The docstring carries a
dated note striking its two stale X24 sentences. The outcome rule is unchanged.

Plants and twins, `tests/test_cl824_interval_halt_leg.py`: on the pre-build tree 5 RED (the plants and
the live-file pin), 2 GREEN (the twins); after the build 7 of 7, with `test_governance_interval.py` and
`test_cl105_presentation_route.py` 28 of 28 together.

Live read, 2026-11-19 against the live ledger: *"10 of 40 waiting provisionals hit a never-graduate class
[1, 2, 3, 6]: ADD-1100 [3, 7], ADD-1124 [3, 4], ADD-1138 [2, 3, 4], ... ; 19 hit only classes 4, 5, 7 or
8 || sitting cap K = 4 (X24, ratified): 40 waiting need 10 sittings at a cadence of 1 day(s)"*.

**Provisional R-CL824-1 (self-resolved; health-checker upgrades need no ruling, Hussain 2026-10-05):**
the HALT-class leg REPORTS and does not grade, until a measured false-alarm rate exists (CL-812).
Break test: the hand-read above (4-7 false of 9) and the graded rows (Bliss 1995, Dixon 2007).
