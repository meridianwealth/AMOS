# R-CL1158 / R-CL1377 — earned authority reads every ruling of his, and the trading-first classifier classes every standing runner (F168, session A12, 2026-12-11)

Two engineering rows on F168-TRADING-FIRST, neither ruling-held (both registered `eng | no`). Built in
`adaptive_apex/governance/earned_authority.py` (CL-1158) and `adaptive_apex/governance/trading_constraint.py`
(CL-1377). Base 52c98704 (worktree wt-A12 synced 2026-12-11 ~11:55Z).

## 1. Route (R4)

**CL-1158, the claim:** `adaptive_apex/governance/earned_authority.py` `decisions_from_vault` at 52c98704,
quote: `seg = next((s for s in reversed(disp) if RL._RULED_WORD.search(s)), "")` — one disposition per row,
the newest; and `if cls not in (RL.RULED, RL.DEFERRED): continue` — a row whose cell lead now reads `no`
contributes nothing. Step 2 (the failing thing's own docstring) answers: the module docstring says *"It reads
his whole ruled record, not a sample"*, and graduation's clause (ii) is *"none of those rulings overturned or
redirected engineering's recommendation"*. The code contradicts its own docstring: clause (a), the finding.

**CL-1377, the claim:** `adaptive_apex/governance/trading_constraint.py` `stages_of` at 52c98704, quote:
`return STAGE_PATHS[best] if best else ()` with `STAGE_PATHS` listing `scripts/loop_executor.py` and
`scripts/capture_venue_telemetry.py` but not `scripts/loop_bars.py`. Step 2: the module docstring says the
class is *"DERIVED from the owner-module paths of its mechanism"*, and the table comment says *"Anything not
matched is estate (governance, health, alerts, reporting, tools, release)"* — a list that names no order
sender and no cost measurement. Step 4 (who consumes): `dispatcher.pick_next` through `order_for` and
`hand_share`. The default contradicts the table's own stated scope: clause (a).

## 2. Differential

CL-1158, two candidate gaps. (G1) the reader keeps one disposition per row; (G2) the reader's row filter
(`ruling_cell` RULED/DEFERRED) drops rulings on rows whose lead changed. Separated by measurement (section 6):
G1 alone accounts for 29 of the missing dispositions on RULED/DEFERRED rows, G2 for 13 more on 12 rows classed
NOT_OWED, OWED or UNREADABLE (157 + 29 + 13 = 199; CL-1072, CL-1073, CL-1086, CL-1089, CL-1117, CL-1208, CL-1247, CL-1326,
CL-778, CL-837, CL-77, CL-140). Both are real; the build closes both, since the row's own measure ("his whole
ruled record") is broken by each. A third candidate, (G3) the first-quotation rule misreads his words (CL-30's
fragment quotes a note title), is real and pre-existing but is a reading of WHICH words are his, not of which
rulings are read: out of scope, recorded in section 11.

CL-1377, two candidates. (H1) six runners are missing from the table; (H2) the default itself is the gap —
nothing distinguishes an unlisted path from a deliberate estate one, so the next runner added will repeat
H1. H2 is the row's own "no reading names the gap"; the build closes both: the entries, and
`unlisted_runners`, which names every standing or scheduled runner no entry classes.

## 3. Gap (R3)

**CL-1158.** Missing: a reader of every dated ruling of his. Today, in its absence, a CHANGE followed by a
later ruling on the same row (CL-695: *"dont adopt it, so your recommendation basically"* then *"yes"*) is
never seen by `graduated_standing`, so a graduated class would not be RETURNED on it; S1-5's per-
recommendation share (`milestone_score.s42_decisions`) reads a smaller, selected denominator.
**What the mechanism does that the check does not require:** it reads rulings on rows of EVERY lead class,
not only RULED/DEFERRED rows, and it classes each disposition on the cell's own words with the owner's own
predicates (`rulings._QUOTED`, `_RULED_WORD`, `_PROVISIONAL_WORD`, `DEFERRED_WORDS`), so a session's
provisional note citing another row's ruling is not read as his.

**CL-1377.** Missing: an explicit class for each standing runner, and a reading that names a runner with none.
Today the bar loop and four cost runners vote estate while the library each drives votes pipeline.
**What the mechanism does that the check does not require:** it also lists the six DELIBERATE estate runners
(alerts, shared watch, weekly probe, and the three scheduled processes), and `unlisted_runners` reads both the
daemon's LOOPS and the scheduled `.cmd` scripts (CL-1104's `scheduled_scripts`), so a future runner is named
before it is mis-ordered.

## 4. Classification

Neither row touches money, a venue order, the universe or compliance, a §51/§46.3 amendment, an append-only
rewrite or an external send. No new number enters a decision path: R-CL683-1's floor (0.60), FALL_WEEKS and
R-CL684-1's bar (30) are unchanged. CL-1377's entries follow the rule the table already applies ("each takes
the stage of the library it drives"), so no new reading of R-CL683-1 is made. **Engineering's to build.**

## 5. Pre-mortem

Assume each fix failed in a month. CL-1158: (a) counting several rulings on one row inflates the count toward
the 30-ruling bar — pseudoreplication (Hurlbert 1984) — so a class graduates on fewer independent questions;
(b) a new disposition shape reads as his ruling when it is not. Mitigations: (a) graduation is HIS act and the
module never adds a class (`standing` reports ELIGIBLE, never GRADUATED); the measured effect is the other way
(more UNREAD and one more CHANGE make classes LESS eligible, section 6); `Decision.id` stays the row so a
consumer can group; (b) the provisional and quoted twins pin the owner's predicates. CL-1377: (a) a cost
runner is mis-staged (3 vs 1); impact is the stage set of a pipeline cluster, which `order_for` reads only for
constraint clusters, and the stage follows the library already classed; (b) the next runner is added without
an entry — `unlisted_runners` names it and the plant test fails.

## 6. Measured on this tree (own measurement leg)

Measured 2026-12-11 on the vault working copy (`rulings.DEFAULT_VAULT`), read-only, HEAD reader (git show
52c98704) against the built reader, script in the scratchpad (m1158c.py):

| | HEAD reader | built reader |
|---|---|---|
| decisions | 157 (157 rows) | 199 (169 rows) |
| ACCEPT / UNREAD / CHANGE | 107 / 46 / 4 | 131 / 63 / 5 |
| HEAD decisions not read by the build | — | 0 |

201 dispositions carry a RULED word; the two not read are CL-978 (a session's PROVISIONAL note citing CL-722's
ruling) and an undated CL-30 fragment whose RULED word is only inside a quoted note title; neither was read by
HEAD. The new CHANGE is CL-695 (2026-12-04). Effect on `standing`: class 4 moves NEEDS_READING (65) to
NOT_ELIGIBLE (85); class "none" moves UNMEASURED (28) to NEEDS_READING (39); no class becomes ELIGIBLE.
`s42_decisions` on 2026-12-11 from 2026-11-16: 87 decisions in the window.

CL-1377, derived from data: `data/governance/assignments/assignments.jsonl` in the live tree (2,635 rows,
sha256 305d8106da3aeb0d), read-only, through the shipped `pipeline_class`/`hand_share` and
`tools/fold_clusters.py` CLUSTERS (m1377.py): since 2026-11-23, 127 of 208 hands pipeline at HEAD, 129 of 208
built; pipeline clusters 163 → 165; flipped exactly F287-SENSITIVITY-LEG-UNRESOLVABLE and F293-CREDENTIAL-SCOPE,
the two A9 named on 2026-12-10 (reproduced). Of the 18 standing and scheduled runners, 9 voted estate by
default at HEAD; all 18 are explicit after.

## 7. Sources (graded)

Cited from the published record, not re-fetched this session.

| Grade | Source | What it says here |
|---|---|---|
| A | Hurlbert, S. H. (1984). Pseudoreplication and the design of ecological field experiments. *Ecological Monographs* 54(2), 187-211. | ARGUES THE OTHER WAY: repeated observations on one unit are not independent; counting them as n overstates the evidence. Applied: several rulings on one row are not 30 independent questions. |
| A | Altman, D. G. & Bland, J. M. (1997). Units of analysis. *BMJ* 314, 1874. | The unit of analysis must match the question asked. Graduation asks "has he overturned a recommendation in this class", whose unit is the RULING; S1-5 is ruled per recommendation. |
| A | Kerr, S. (1975). On the folly of rewarding A, while hoping for B. *Academy of Management Journal* 18(4), 769-783. | A measure that omits part of the work misdirects effort to what it counts (the basis of R-CL683-1's derived class, carried from research/R-F168-trading-first.md). |
| A | Reiter, R. (1978). On closed world data bases. In *Logic and Data Bases*, Plenum, 55-76. | A closed-world default ("not listed = false") is sound only when the list is complete; otherwise absence is unknown, not negative. `stages_of`'s estate default is a closed-world assumption on an incomplete list. |

## 8. Reconciliation

Code (what runs): one disposition per RULED row; unlisted runners estate. Vault (what was ruled): R-CL684-1
counts "he has ruled on it at least 30 times" and "none of those rulings overturned" — per ruling, not per row;
R-CL683-1 derives the class from owner-module paths. Research: Altman & Bland put the unit at the ruling for
these questions; Hurlbert warns the count may overstate independence. **Why they disagree:** an unbuilt intent
(the docstring's "whole ruled record" was never what the code read) and, for CL-1377, a stale table (the bar
loop and cost runners became standing after the table was written, CL-683 on 2026-11-16). Hurlbert's point is
reconciled, not dropped: for clause (ii) (any overturn) every ruling must be read regardless of independence;
for the 30-count the ruling's own words count rulings, and graduation stays his act, so the count only decides
what is PUT to him.

## 9. Simulation

No threshold, figure or policy moves (the reader's output and the classifier's input change; the bar, the
floor and the window do not), so the leg is a planted run.

**Simulation leg (planted run):** tests/test_cl1158_every_ruling_read.py

The second row's planted run is tests/test_cl1377_standing_runners_classed.py. On 52c98704: CL-1158 4 plants
RED, 3 twins green; CL-1377 10 RED (6 named runners, the completeness plant, and 3 twins that call the new
`classed_explicitly`/`unlisted_runners`; their `stages_of` assertions hold at HEAD). Built: 7/7 and 10/10.

## 10. Break-test before adopting

Reused holdout: none, no model is fitted. Hindsight labels: none, each ruling is read as written on its own
date. Small N per cell: the count per class is reported, not judged here; class 8 stays UNMEASURED at 1.
Uncounted trials: none. Cost differences: none. **A settled ruling it re-opens:** none — R-CL684-1's bar and
R-CL683-1's floor and rule are read as ruled. **An existing module it duplicates:** `rulings.ruling_cell`
classes a cell's NEWEST speaking disposition; `his_ruling` reuses its predicates rather than re-stating them,
and a twin pins their agreement on the deciding disposition. `store_write_census.loop_scripts` and
`scheduled_scripts` are reused for the runner set, not re-parsed.

**Agreement:** the code, the vault and the sources agree that the reader must read every ruling (the docstring,
R-CL684-1's per-ruling wording, Altman & Bland) and that an unlisted runner must not pass as a decision
(R-CL683-1's derived class, Reiter). They DISAGREE on the count's independence (Hurlbert): reconciled by
graduation remaining his act and by the measured direction (no class became more eligible).

## 11. Limits and leftovers

- CL-1158: his words are still the FIRST quotation in a disposition (pre-existing, G3 above). CL-30's fragment
  shows it can quote a note title; it reads UNREAD, which blocks rather than grants. Not logged as a new row:
  the UNREAD fallback already makes it safe; a reader of his words is a separate change.
- CL-1158: `s42_instruments.reliance` times each decision against `asks[d.item]`, keyed by row, so several
  rulings on one row share the row's ask date. Stated, not changed: the asks store is per item.
- CL-1377: whether a `.cmd` is REGISTERED with the scheduler is live state (CL-1104's stated limit, inherited).
