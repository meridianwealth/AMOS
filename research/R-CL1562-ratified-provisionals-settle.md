# R-CL1562 — the presentation list settles provisionals Hussain already ratified

Session A13, 2026-12-24, F345-SETTLED-RESIDUAL-BACKLOG (hand #2), row CL-1562 (eng, no ruling).
Built on 3c07cdeb. Evidence under `research/cl1562/`.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/governance_interval.py` reads ADD-1139
and ADD-1159 unsettled although both were ratified. Measured today: `rulings.provisionals(run_on=
"2026-12-24")` reads `{'id': 'ADD-1139', ... 'settled': False}` and `{'id': 'ADD-1159', ... 'settled':
False}`; the ledger reads, inside addendum 1139, *"Dated note under addendum 1139, 2026-11-11 (session
amos-assistant): R-CL530-1 RATIFIED by Hussain in the assistant session"*, and under 1182, *"CL-544 RULED
by Hussain in the assistant session: R-CL544-1 RATIFIED, option (a)."*

1. Our own data: the row's own reading (2026-12-22), re-read today after CL-1523 (c3ad2bd0) added R-id
   settling to the same module: still both unsettled, 123 of 331 list items unsettled.
2. The docstring: `confirmed_in_ledger` — *"a provisional that FIRST named R-ids PROVISIONAL is also
   settled when EVERY one of them reads ruled after it (`rid_settled`)"*; `Provisional.rids` — *"the R-ids
   this addendum FIRST named PROVISIONAL"*. So R-id settling reaches only provisionals made in the
   CL-1523 wording; and *"ruled after it"* is implemented as `k > after`.
3. Provenance and scope: CL-1523's note scopes its reader to the current wording ("PROVISIONAL
   R-CLn-k"); provisionals made by `_MADE` ("self-resolved") were out of its scope. Clause (c): that
   scope explains why they were not read, never that they are unruled.
4. Consumer: `adaptive_apex/alerts/rulings.py` `provisionals` / `presentation_list` — the one enumeration
   the sitting and its check share (CL-105); an item wrongly open is presented again (R2) and I52
   over-counts.
5. Store: the ledger, read below.
6. Ledger: both rulings are recorded (above). No disposition of the reader defect exists.

The step that answered: 2, with 1. The claim SURVIVES, with two located causes (section 4).

## 2. Check what exists

`tools/capability_inventory.py --check ratified`: 158 modules (the word is too common to separate
readers; `research/cl1562/inventory_ratified.txt`). Read directly: `governance/ruling_record.py` maps a
GIVEN ruling to its register ROW (`ruled_segments`, `names_row`), a different consumer; `alerts/queue.py`
has no settle reader of its own. The presentation list's settle readers are
`health/governance_interval.py` (this) and `alerts/rulings.py` (its consumer); CL-1523's
`_rid_confirm_hits`, `_ruled_in` and `rid_settled` already read an R-id ruling sentence. The build
reuses them; it adds no second sentence reader.

## 3. Measure on our stores

Live ledger at 3c07cdeb (`research/cl1562/measure_defined.py`, `.out`):

- unsettled ledger provisionals carrying NO rids: **101** (made by the older "self-resolved" wording);
- of those, defining at least one id in their RULINGS line (`R-X-n:` / `**R-X-n:**` / `R-X-n (`): **47**;
- of those, every defined id ruled by a LATER addendum: **5**; with dated notes inside their OWN
  addendum read too: **8** (811, 1139, 1140, 1159, 1182, 1202, 1244, 1659).

Before/after on the live ledger (`research/cl1562/live_effect.py`, HEAD copy `_gi_head_3c07cdeb.py.txt`):
313 ledger provisionals both; unsettled **177 -> 165**; newly settled 811, 1088, 1139, 1140, 1152,
1159, 1182, 1202, 1244, 1584, 1628, 1659; newly unsettled: **none**. The four not in the first measure
(1088, 1152, 1584, 1628) already carried CL-1523 rids and were ruled only in their own dated notes.

## 4. Differential

- **G1 — no ids for older-wording provisionals.** `ledger_provisionals` sets `rids = new` (ids beside a
  capital PROVISIONAL); a `_MADE`-made provisional gets `()`, so `confirmed_in_ledger` can settle it only
  through an `addendum N` reference. Predicts ADD-1159 (ruled at 1182 by R-id only). Confirmed: with its
  defined id, 1159 settles from 1182.
- **G2 — the own addendum is never read.** Every settle path requires `k > n`. Predicts ADD-1139, whose
  only ruling is a dated note inside 1139. Confirmed: `_rid_confirm_hits` places R-CL530-1 ruled at 1139
  only.
- **G3 (rejected) — the sentence reader misses the ratification wording.** `_ruled_in` reads both quoted
  sentences as ruling their ids (the hits at 1139 and 1182 exist); the misses are where the hits are
  looked for, not in reading them.

## 5. Gap (R3)

**Missing:** a way for a provisional to be settled by a ruling of its OWN ids, whatever wording made it,
and wherever the ruling was written (a later addendum or a dated note under its own). **Today:** a
provisional made by the older wording is settled only by an "addendum N ... ratified" sentence, and none
is settled by a dated note in its own addendum, so 12 ratified provisionals stay on the presentation list.

**What the mechanism does that the check does not require:** the row named two instances; the build
reads every provisional by its defined ids and its own notes, settles 12, keeps every later open
mention outranking an own-note ruling (T3), and refuses mentioned-only ids (T4) and a RULINGS line's own
"ratified" (T2).

## 6. Classification

Not money, an order, the universe or compliance; no §51/§46.3 amendment; no append-only rewrite (the
ledger is read only); no external send. No new number in a decision path (a pattern and a read
location). Engineering, no ruling.

## 7. Pre-mortem

Assume it failed in a month: (a) a false settle hides a waiting ruling from Hussain — the worse
direction. Guarded by: every one of the 12 settles read by hand (`audit_settles.out`,
`audit_own_notes.out`); all defined ids must be ruled (T5); a later open mention outranks (T3); the
RULINGS line itself is never read as its own ruling (T2). (b) A defined-form regex catches a reference
("R-X-n (addendum 9)") — that adds an id that must ALSO be ruled, so it errs toward unsettled, the safe
direction. (c) An own dated note that records a ruling of PART ("RULED in part") — `_PARTIAL` holds it.
(d) Cost: the addenda map is built once per ledger text (cached), not per provisional.

## 8. Research, graded

| Grade | # | Source | Finding |
|---|---|---|---|
| D | S1 | the live ledger, sections 3 and 4 | the two causes and the 12 instances, each read. |
| D | S2 (argues the other way) | the 89 unsettled no-rid provisionals that still read unsettled | most define no id or have no recorded ruling of it; the build does not and should not settle them — the defect is located, not every unsettled item explained. |

| A | S3 | Chapman, Bridewell, Hanbury, Cooper and Buchanan (2001), "A simple algorithm for identifying negated findings and diseases in discharge summaries" (NegEx), Journal of Biomedical Informatics 34(5):301-310, doi:10.1006/jbin.2001.1029 | the trigger-plus-window method of negation scope that CL-1523's `_NOT_RULED`, `_WAITING` and `_PARTIAL` resemble, which `own_note_rulings` reuses unchanged; NOT USED: not read in full here (as in research/R-CL1523-provisional-wording.md), nothing rests on it |

**Graded leg: none read in full**

This is a reader of our own record: where the ledger writes its rulings is answered by the ledger, and no
external source bears on it.

## 9. Reconciliation

Code: settles by R-id only CL-1523-made provisionals, only from later addenda. Vault/ledger: rulings are
written both as later addenda and as dated notes under the provisional's own addendum (both forms used
by amos-assistant, 2026-11-11 to 2026-12-04). Research: none. They disagree because CL-1523 scoped its
reader to the new wording (an unbuilt intent for the old), and the `k > n` rule predates the
dated-note-under-own-addendum convention.

## 10. Simulation leg

**Simulation leg (planted run):** tests/test_cl1562_ratified_provisionals_settle.py

No figure, threshold or policy moves; the leg is the plants plus the live before/after (section 3).

## 11. Break-test before adopting

Reused holdout / hindsight labels: none fitted. Small N: all 12 settles read whole. Uncounted trials: one
design. Cost: one cached map. A settled ruling re-opened: none (newly unsettled: none). A duplicate
module: none — CL-1523's reader is extended in place.

## 12. Plants

On HEAD 3c07cdeb: 9 collected, 4 failed (P1, P2, P3, T6), 5 passed (twins)
(`research/cl1562/plants_on_head_3c07cdeb.txt`). Built: 9/9, with `tests/test_cl1523_provisional_wording.py`
25/25.

## 13. Agreement

**Agreement:** the code's two located gaps and the ledger's two ruling forms agree, and the build's
settles are each confirmed by reading (12 of 12). Disagreement, stated: the row's "how many of the
list's 133 unsettled are ratified" is answered only for these two forms; 165 still read unsettled, and
any of those ratified in a third form (for example a blanket act this reader does not parse) is not
found by this build.
