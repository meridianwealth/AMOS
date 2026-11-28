# R-I38 — Can the health checker tell us a DESIGN ELEMENT is missing?

*Research, break tests and simulation for a proposal, 2026-10-03. Nothing
built. The question Hussain put: "how do we have the health checker tell us
if a certain element of the design needs an upgrade — so it would have told
us we need PIT replay, rather than us identifying the need?"*

## 1. The question, made precise

The fault log's 89 rows re-scored against the built checker (addendum 544)
leave 28 as "not a store's to catch". Seventeen of those are DESIGN
ABSENCES — no hunt, no theme taxonomy, no point-in-time replay, no notifier,
a 1,496-line `main()`. Every one was found by a human reading the pipeline
against something outside it. The question is whether a checker can do
that reading, and the honest sub-question is: **against what?** A checker
that measures the estate against the estate's own spec cannot see what the
spec also lacks.

## 2. Sources, graded

| Grade | Source | What it contributes |
|---|---|---|
| A | Arnott, Harvey & Markowitz, *A Backtesting Protocol in the Era of Machine Learning*, J. Financial Data Science 1(1), 2019 | A seven-category research protocol — motivation, multiple testing, sample choice, cross-validation, model dynamics, complexity, culture — an EXTERNAL reference list a lens can grade against. PIT replay, snooping and leak defence sit under categories 2–4 |
| A | Bailey, Borwein, López de Prado & Zhu, *Pseudo-Mathematics and Financial Charlatanism*, Notices of the AMS, 2014 | Backtest overfitting as the default failure; the minimum backtest length — items for the reference |
| A | Davis & Weyuker, *Pseudo-oracles for non-testable programs*, ACM 1981 | When no oracle says what is correct, a PLANTED truth is the oracle: the sealed-plant harness is this, and it detects a design absence (the judge cannot see a leak) without naming it |
| A | DeMillo, Lipton & Sayward, *Hints on test data selection*, IEEE Computer 1978 | The coupling effect: tests that catch simple planted faults catch the complex ones — the basis for one planter per stage rather than one per fault |
| A | Sutcliffe & Sawyer, *Requirements elicitation: towards the unknown unknowns*, RE'13 | The "knowness" frame: known-unknowns are elicitable by technique; UNKNOWN-unknowns are not — the limit a checker cannot cross, stated in the literature, not by us |
| B | Leveson, *The Use of Safety Cases in Certification and Regulation* (MIT working paper, 2011); Haddon-Cave, *The Nimrod Review* (2009) | Checklist and safety-case conformance degrades into a tick-box exercise with confirmation bias — the failure mode a protocol lens must be built against: PRESENT must be evidence, never declaration |
| D | This estate, 2026-10-03 (measured below) | A name-graded lens reads "notifier PRESENT" and "fresh screen PRESENT" on a tree where neither exists or runs |

## 3. The proposal as first stated, and what the break tests did to it

Four routes, each catching a design absence by a different mechanism:

- **R1 planted truths per stage** — a planted leak, edge or fault the stage
  should refuse and does not. *Exists* for the judge (I23) and the data gate
  (I14); absent for the screen, the pilot, the tester's intake, the allocator.
- **R2 claim without falsifier** — a published figure that no mechanism
  could prove wrong renders UNVERIFIED; the UNVERIFIED set is the design-gap
  list, maintained by the estate.
- **R3 external protocol lens** — a versioned checklist from the literature
  (AHM 2019 + Bailey et al. 2014 + an operations reference for alerting),
  graded nightly PRESENT / ABSENT / RULED-ABSENT.
- **R4 structure metrics** — function length, stage separability (found by
  the break test: CL-19 fits none of the first three).

### Break test B1 — the tick-box failure, reproduced on the live tree

Grading by NAME against the capability inventory (2026-10-03):

```
notif          4 modules   CL-89: no notifier exists        -> FALSE PRESENT
alert         10 modules   same                             -> FALSE PRESENT
fresh_screen   2 modules   UNREACHED by any running loop    -> FALSE PRESENT
light_scan     2 modules   UNREACHED                        -> FALSE PRESENT
point_in_time  0           CL-57: truly absent              -> correct
walk_forward   0           CL-25/26: truly absent           -> correct
deflated      22, reached  present                          -> correct
```

Three of nine probed items read PRESENT on a name while absent or dead.
This is Haddon-Cave's finding with our own files in it. **Consequence for
the proposal:** PRESENT is granted only on code REACH (I21's measured
closure) AND a planted exercise of the item; a name is not evidence. The
simulation carries this as a separate arm (P2).

### Break test B2 — the reference is the ceiling

Hand classification of the 17 design absences by route (the weakest link
in this note — a human saying what a checker would catch is exactly the
"argued would-catch" that held on 8 of 63 claims before (addendum 496);
treated as the proposal's own claim to be tested, not as evidence):

| Route | Rows | Count |
|---|---|---|
| R3 on the AHM + ops reference | CL-14, 29, 34, 41, 57, 58, 59, 89 | 8 |
| R1 plantable | CL-14, 29, 57, 58, 59 | 5 |
| R2 falsifiable claim | CL-35, 57 | 2 |
| R4 structural | CL-19 | 1 |
| **union** | | **10 of 17** |
| human-only | CL-32, 33, 44, 46, 74, 75, 77 | 7 |

The seven human-only rows are one family: the SHAPE of the search space —
theme taxonomy, theme reachability, shapes per theme, presence granularity,
the hold/premium route, the bucket verdict, the hunt. No protocol in the
finance literature names "you need a hunt"; it is the estate's own
invention. Sutcliffe & Sawyer's frame says why: these are unknown-unknowns
until a human names them; after that they are known-unknowns and H41's
escalation (wired, I24) makes the second instance the checker's.

### Break test B3 — standing alarms on ruled absences

Three items are ABSENT BY RULING today (WhatsApp retired; the
regime-conditioned and re-entry routes shut until forward evidence, addendum
533). A lens without a RULED-ABSENT state alarms on each every night — three
standing AMBERs that teach the reader to ignore the lens. The state is
required; the simulation shows the cost without it.

### Break test B4 — PIT, specifically

Would the proposal have said "you need PIT replay" before Hussain did?
Three routes say yes, on the record: R1 — the leak plant passes the judge
(I23's reading, 28 of 48 pairs lifted) is operationally "no point-in-time
defence"; R2 — every published figure's provenance is holdout-after-
selection, so every strategy page would have read UNVERIFIED; R3 — AHM
category 4 ("out of sample is not really out of sample") graded against
reach reads ABSENT (`point_in_time` 0 modules). The first of these EXISTS
and said it on 2026-09-30; nobody read it as a design absence because the
score phase reported a pass rate. The level criterion (I23) is what made it
legible.

## 4. The simulation — `scripts/mc_design_absence.py`

4,000 worlds per arm, seed 20261003, 180-day horizon, 17 absences present
from day 0. Human audits: Poisson at 1 per 60 days (one audit compiled the
log after ~57 days — derived), per-item find probability m swept 0.4 / 0.6
/ 0.9 (unmeasured). Lens mapping error 0.10 evidence-graded (a priori), 0.33
name-graded (measured, B1). Planted-truth weekly power 0.58 (I23's reading).

| Arm (m = 0.6) | found by day 7 | by day 30 | by day 90 | never | alarms/night |
|---|---|---|---|---|---|
| human audits only (today) | 0.07 | 0.27 | 0.59 | 0.17 | 0 |
| protocol lens R3 alone | 0.46 | 0.57 | 0.77 | 0.10 | 0 |
| planted truths R1 alone | 0.22 | 0.47 | 0.72 | 0.11 | 0 |
| **all four routes** | **0.58** | **0.68** | **0.82** | **0.07** | 0 |
| all four, no RULED-ABSENT state | 0.59 | 0.68 | 0.83 | 0.07 | **3** |

At m = 0.4 the human baseline is 0.18 by day 30 against 0.65 with all
routes; at m = 0.9, 0.36 against 0.72. The ceiling is the seven human-only
rows: "never" cannot fall below what a human audit eventually finds of
them.

Plants, all RED as they must be: P1 a lens whose reference is OUR OWN SPEC
detects at exactly the human baseline (0.259 vs 0.256 by day 30) — the
reference is the mechanism, not the lens; P2 the name-graded lens shows
2.66 false PRESENT per world against 2.64 expected from the measured 0.33;
P3 zero detections off any route's own set.

## 5. What survives, and what does not

**Survives.** A design absence IS detectable, by three mechanisms that need
no new theory — a planted truth the stage should refuse (Davis-Weyuker's
pseudo-oracle), a claim with no falsifier, and an external protocol graded
by reach plus exercise — and in the simulation they move a 30-day catch
from about a quarter of absences to about two thirds, with "never" halved.
Two of the three partly exist; PIT would have been read by all three.

**Does not survive as first stated.** (i) Any PRESENT by name — B1 killed
it on our own tree. (ii) A lens without a RULED-ABSENT state — three
standing alarms. (iii) The claim that a checker finds design absences in
general: the seven search-space rows are human-only by the literature's own
frame, and no build changes that. (iv) The hand classification is the
proposal's claim, not its evidence; the simulation models the proposal, it
does not prove it. The proof is one item built in SHADOW — PIT replay on
the protocol lens — reading ABSENT on the live record for seven nights
while the human-only rows stay silent.

## 6. If it is built — the shape, not the build

1. `protocol_reference.yaml`: the AHM 2019 seven categories expanded to
   gradeable items, each with its source and grade; Bailey et al. 2014's
   minimum backtest length; an alerting item from an operations reference;
   RULED-ABSENT entries carry the addendum that ruled them.
2. A lens that grades each item PRESENT only on (reach of an implementing
   module) AND (a planted exercise that passed this week), ABSENT otherwise,
   RULED-ABSENT by the reference; in SHADOW under H68 until the benchmark's
   planted-absence class (a reference item whose module is removed in a
   copy) is caught on an unseen seed.
3. Planters for the four stages that have none — screen, pilot, intake,
   allocator — each a planted truth the stage should refuse.
4. The UNVERIFIED rule on published figures, extending the metric gate's
   R-A1 mark from one series to every figure without a falsifier.
5. A structure metric: functions over a ruled length, stages not callable
   alone.

Register row `I38 HC-DESIGN-ABSENCE`, PROPOSED. Not built in this act.

## 7. Agreement between the legs — dated addition, 2026-10-03 (I43)

**Agreement:** the three legs agree on the mechanism and disagree on the
reach. The literature (leg 1, grade A) says a planted truth is the oracle
when none exists and an external protocol is the reference a self-measuring
system lacks; the measurement on our own tree (leg 2, grade D) says a
name-graded reference lies — 3 of 9 items read PRESENT while absent — so
the protocol must be graded on reach, which the literature's tick-box
warning (grade B) also says; the simulation (leg 3) says the mechanisms
move a 30-day catch from 0.27 to 0.68. **Where they disagree:** the
literature frames the seven search-space rows as unknown-unknowns no
technique elicits, the simulation treats them as "never found" and the
measurement cannot see them at all — the disagreement is the finding: the
ceiling is the reference, not the lens, and no leg claims otherwise.
