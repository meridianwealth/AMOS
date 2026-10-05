# R-I56 — vetting a component before calling it unimplemented (CL-104)

*Research, break tests, simulation and build, 2026-10-05, under Hussain's
standing instruction for health-checker upgrades ("as long as what we are
building is backed with breaktested research and our build is thorough,
triangulated and has been put into simulations, you have my blessing").*

## 1. Route — the claim, with its file and quote (R4)

The nightly report says *"17 of 50 spec components have NO implementing
module by either channel"* (`data/health/full_assurance_report.txt`), from
`adaptive_apex/health/component_implementation.py`, whose own docstring says
*"CANDIDATE links only"* and *"the vetting still owed"*. R4 step 2 — the
module's own docstring — answers what it is (a candidate generator); step 5 —
the store of what happened — shows no step ever vets it. The claim survives:
the line is a finding of unknown precision that nothing resolves.

## 2. Gap

**What is missing:** a vetting step between F17's candidates and the line a
reader acts on. **What the system does today in its absence:** prints the
unvetted 17 every night, beside a note that they are unvetted.

## 3. Differential

(a) F17's channels are too weak and need more channels; (b) the candidates are
mostly right and the defect is only presentation; (c) the components really
are unimplemented and the code that claims to implement them does not.
Separated by hand-vetting the 17 against the code (§5): (b) refuted (1 of 17
right), (c) refuted for 13 of 17, (a) is the gap — a channel that CONFIRMS a
link is missing, not merely one more candidate source.

## 4. Pre-mortem

Assume the vetting rule failed in a month — why? (1) It called an absent
component implemented because a generic word collided — the dangerous
direction, hiding the one real gap. (2) It became F17 again: a negative grade
of unknown precision. (3) It was fitted to these 17 and failed on new
components. Each is a break test below.

## 5. Sources, graded, and the measurement

| Grade | Source | Contributes |
|---|---|---|
| A | Antoniol, Canfora, Casazza, De Lucia & Merlo, *Recovering traceability links between code and documentation*, IEEE TSE 2002 | identifier-based requirement-to-code recovery: high recall, poor precision; vocabularies collide — the failure the strict rule is built against |
| A | De Lucia, Fasano, Oliveto & Tortora, *Recovering traceability links in software artifact management systems using information retrieval*, ACM TOSEM 2007 | IR link recovery needs a VETTING step; precision cannot be pushed to full automation — what F17's own note cites |
| A (contrary) | Cleland-Huang, Gotel, Huffman Hayes, Mäder & Zisman, *Software traceability: trends and future directions*, FOSE 2014 | automated recovery remains unreliable and practice leans on human-vetted matrices — argues against any automatic verdict; applied as: the rule never grades from weak evidence, and leaves UNVETTED where a person must look |
| D | **measured on this tree**: the 17 hand-vetted against the code (13 implemented and reached, 3 built and unreached, 1 absent); the 33 F17 joined, graded by the rule and its negatives hand-checked | the ground truth |
| D | `scripts/mc_component_vetting.py` | the rule on estates it never saw |

## 6. Reconciliation

Code: F17 generates candidates and prints them as a verdict. Vault: the F17
ratification wanted the ABSENCE stated ("the useful half where the code for a
component is missing is good") — a stated absence, which an unvetted one is
not. Research: link recovery needs a vetting step and cannot be fully
automated. They disagree only on the code's presentation, and the reconciled
picture is a vetting step that grades from strong evidence and says UNVETTED
otherwise — the vault's intent, the research's limit.

## 7. Classification

Inside the delegation interval: a health-checker report and receipt; no money,
no venue order, no new number in a trading decision path.

## 8. Break tests, in the order they bit

1. **The loose rule hid the one true absence** (any word in a docstring head
   → implemented): 18 Not-ready remedy and 28 Spec ensemble read implemented
   from a data-gate docstring using both words. Fixed: the head channel needs
   the PHRASE.
2. **The phrase-only rule was safe and timid** (10 of 17 unvetted). Fixed by
   a cause, not an outcome: a label is a LIST of parts with qualifiers, and
   modules are named after the first part.
3. **One-word docstring anchors were weak** ("Netting" in a T2 gate head).
   Fixed: a one-word anchor matches by stem only.
4. **The held-out 33 caught over-fitting** — 3 of its 6 negatives were false
   (35 pessimistic paper engine, 42 per-instrument decay, 50 harness itself).
   Fixed by three causes: weak evidence supports no verdict either way; for a
   CROSS-CUTTING component the harness IS the implementation (F17's own rule);
   one compound qualifier is allowed inside a phrase.
5. **A planted passing comment counted as implementation** — the head read
   40 lines, not the docstring. Fixed to read the docstring only.
6. **Hindsight, stated:** the held-out set was looked at while fixing (4), so
   it is not fully out-of-sample; the simulation and the planted tests are
   the legs that are.

**Checked before adopting:** no reused holdout beyond the one stated; no
hindsight labels in the rule (each fix names a cause); N stated (17 + 33,
small); no uncounted trial; no cost change; settled rulings — F17's
ratification is served, not re-opened, and its line stays as the record;
duplicate module — none: this consumes `component_implementation.project()`
and the I21 reach census.

## 9. Simulation — `scripts/mc_component_vetting.py` (R24; both plants RED)

400 estates × 50 components, seeds 20261005 and 20261006:

| rule | precision of what it calls unimplemented | absences hidden | unvetted |
|---|---|---|---|
| F17 today | 0.41 | 0.43 | 0 |
| loose (any word) | 0.74 | 0.20 | 0 |
| **strict (this rule)** | **1.00** | **0.02** | 0.20 |

The first form of the collision plant MISSED: removing collisions left the
loose rule at 0.75, which found the strict rule's SECOND source of precision —
refusing to read "no name found" as "absent". The corrected plant removes both
and goes RED.

## 10. Result on the estate

On the 17: every negative grade true, none hidden, 8 left UNVETTED. On the 33:
every negative grade true (5, 6, 29 — built, reached by nothing). Across the
50: 4 of the 7 real gaps named with certainty; the rest said, not guessed.

**Agreement:** the three legs agree. The literature (A) says link recovery is
high-recall, low-precision and needs vetting, and — contrary — that full
automation is not reached; the measurement on this tree shows F17's line right
1 time in 17 and the strict rule's negatives right 4 times in 4; the
simulation shows precision 1.00 against 0.41 on estates the rule never saw.
**Where they disagree, the finding:** the simulation credits the strict rule
with avoiding name collisions alone, and the plant that removed collisions
said otherwise — half its precision comes from declining to call a missing
name an absence, which is the contrary source's point made mechanical.
