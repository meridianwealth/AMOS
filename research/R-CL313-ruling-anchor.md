# R-CL313 — a ruling that reaches no row (F35, CL-313; CL-307 closed in the same act)

*2026-10-19, session adaptive-apex-oneclick-prod-07, handed F35-SITTING-RULING-ROUTE by
Hussain in session and re-handed on the assignments ledger by amos-assistant the same
morning (F35#2). Pre-registration `artifacts/mc_cl313_ruling_anchor/preregistration.md`
(sha1 `f739de44c480ba25bc9164a081ba85864e5914c9`) and the hand labels
`note_labels.json` (sha1 `307e02b1dc9c6d6e19318f2470d5fb382b1c1df3`), both hashed before
the gate's first run.*

## 1. Route (R4) — the two defect claims, with their files and quotes

- **Claim 1 (CL-313 shape 1):** a ruling recorded as a dated note under an older
  addendum is invisible to the ledger reader. Read at
  `adaptive_apex/governance/ruling_record.py` `ruled_segments`: *"for line in
  block.split("\n"): if not line.startswith("RULINGS"): continue"* — every other line of
  the block is skipped. The 2026-10-09..14 sittings wrote their rulings as dated notes
  under addendum 665 with no RULINGS line.
- **Claim 2 (CL-313 shape 2):** a RULINGS line naming a build and no row is owned by
  nobody. Read at `tools/record_ruling.py`: `--rows` is required, so the writer cannot
  be run for a ruling with no row; `ruled_rows` keys on `_CL_ID` only; nothing lists the
  remainder. Addendum 717's line: *"four ruled by Hussain 2026-10-15, verbatim above
  (release model, conditional on the inventory; ...)"* — no id.
- **Claim 3 (found by running the writer against the live register, step 1 of the
  routing — our own data before any literature):** `Plan.changed` read *"[r for r, (a,
  b) in self.cells.items() if a != b]"* over the WORKING COPY only. On 2026-10-19 the
  working copy's CL-72, CL-143, CL-279 and CL-284 cells carried amos-assistant's
  hand-written RULED notes (its commit was refused in its session on 2026-10-17) and
  vault HEAD did not; the writer reads them UNCHANGED and skips the commit.
- **No step explains any of the three away.** Step 5 (the store) is the ledger, which
  holds the notes and the lines; step 6 is addendum 782's own LEFTOVERS, which states
  shape 1 as a gap. Clause (a): the ledger and the cell are two owners that disagree,
  and that is the finding, as it was for CL-307.

## 2. Station 1 — the rows' figures, re-measured

- CL-313's row says the dated-note shape and the no-row shape; it gives no counts.
  Measured 2026-10-19 on the live ledger, addenda 500 on (`scratchpad` scripts
  `measure_shapes.py`, `measure_notes.py`, `measure_heads.py`; the figures are in the
  pre-registration): **53** dated notes say RULED / RATIFIED / CONFIRMED and name
  Hussain; **42** carry no RULINGS line; **39** say the word in the note's own italic
  head; 37 name a CL id; 33 quote him in `*"..."*`. Of **48** ruled RULINGS segments, 23
  name a row, 8 a ruling id of a row, 9 a ruling id of a cluster, 1 a register id, **2**
  an unresolvable id (611, 619's note), **5** nothing (715, 717, 722, 733, 773).
- The row's live instance, 717, was reopened by hand a day later (783) and has a row
  and a session now; the mechanism gap stayed, which is what this fold closes.
- CL-307's row stands as written; addendum 782's writer existed and had NOT run live.
  Its LEFTOVERS named the live run and the nightly `ruled` condition (now CL-314,
  before Hussain) as what kept it OPEN. The register itself was RERENDERED by Obsidian
  on the working copy (311 rows realigned, found by this session's first
  `register_shape` read) and would have refused the writer; repaired through
  `tools/register_shape.py --repair` with content preserved (14 rows of peers'
  uncommitted cells unchanged before and after).

## 3. Differential

- **Candidate A — the reader is too narrow** (reads RULINGS lines only). Evidence for:
  42 notes with no RULINGS line; the writer refuses `--addendum 665 --rows CL-167`
  before this fold. Against: nothing — but a reader that reads prose freely would
  re-open CL-242's finding (prose is F1 0.52–0.67, and an imprecise queue item is
  overridden 49–96% of the time), so the reader must be structured.
- **Candidate B — the record is written in the wrong place** (notes should carry a
  RULINGS line). True of the convention, and the 2026-10-14 CL-242 fold made note
  RULINGS paragraphs readable; but the 42 notes exist, and a convention cannot be
  enforced on text already written. Both candidates hold; the build reads the
  structured shape AND the audit names the notes that fail it, so a session can add the
  line.
- **Candidate C (shape 2) — a reader gap or a writer gap?** A reader gap: nothing lists
  the ownerless rulings. A writer gap: nothing opens a row. Both; the row says "REFUSE
  or open the row through the door, and the reader should see". Built: the anchor
  reader lists; the writer composes the door's draft; the door refuses it until a
  session fills the owner. Refusing a ruling at `record_ruling` is moot: the tool is
  never run for a ruling with no row, which is the gap.

## 4. Gap (R3)

- **Missing:** (1) a reader of a ruling recorded as a dated note; (2) an owner for every
  ruled record, derived or declared, and a list of those with none; (3) a route from an
  ownerless ruling to a row; (4) a `changed` that sees HEAD.
- **Today without them:** a note ruling leaves the row on the blocker list until a hand
  edit; a build-ruling waits with no row, no session and nothing showing it; a
  hand-written cell never reaches HEAD.
- **What the mechanism does that the check does not require:** the note reader dates
  the cell by the NOTE and names the clause a note fails; the anchor reader resolves
  `R-CL<n>-k` to its row and `R-F<n>-k` to its cluster so a ratification is never listed
  as ownerless when derivable; an anchor is a written act in the record's item form;
  the vault commit now goes through the commit route and carries its trailer (the old
  private-index commit carried none, and `HC.governance.commit_route` would have named
  it).

## 5. Classification

No money, no venue, no universe, no §51/§46.3, no append-only rewrite, no external
send, no new number in a decision path. The note reader is a NEW reader of the record
with the power to retire a blocker through the writer — the act-2 refutation of
addendum 782 (a reader retiring on a line it cannot fully interpret) applies, so: the
anchor reader is REPORT-ONLY from the start; the note reader retires only through the
writer, which proves the cell reads and dates it by the note; a note that fails any
clause retires nothing and is listed with the clause it fails.

## 6. Pre-mortem

"A month on, this failed because": (a) a sitting wrote `CL-39, the X (RULED)` for a
PART of a row with no partial cue, and the reader took it whole — found on the labelled
set (665.n34/n35) and closed by reading the body's `question N of`; the residual risk is
a part with no cue in head or body, which the writer's `--still-open` and the
adjudicating session still guard; (b) the anchor list grows and nobody disposes of it —
it prints on the board and the tickets tool, the two things a resuming session runs
first; (c) a note anchors the wrong id — the disposition is per line and per id, and the
`any_note_retires` plant is RED.

## 7. Research (graded, both ways)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Russell, van der Aalst, ter Hofstede & Edmond, "Workflow Resource Patterns" (BPM Center report; CAiSE 2005, LNCS 3520), §1 and patterns R-DA, R-DBOS, R-DBAS — read from the PDF at vdaalst.com/publications/p250.pdf | *"The ability to specify at design time the identity of the resource that will execute a task"* (R-DA); *"a resource initiates a search for an unallocated work item(s) which it is capable of undertaking"* (pull-based allocation); a work item's lifecycle has `offered` and `allocated` states before `started`, and *"Once an offered work item has been accepted by a resource, it is removed from all offered work queues and only appears on the queued list for the resource which has accepted it"* | **for** the anchor: a ruled build is a work item, and an item in no queue and allocated to no resource is a defect of the resource perspective, not a wording problem; and for a LIST (the offered queue) over inference |
| A | Kleppmann, *Designing Data-Intensive Applications* (2017), ch. 11–12, derived data (graded A in R-CL307) | one system of record, the rest derived | **for** the writer committing what HEAD lacks: the cell is derived from the ledger, so the working copy carrying it is not the record |
| A | Harkema, Dowling, Thornblade & Chapman, "ConText", J Biomed Inform 42 (2009) (graded A in R-CL196) | a cue scopes to its own clause | **for** reading the row id only in the clause that carries the ruled word (707's `RATIFIED; CL-262 found, logged and FIXED`) |
| A | Bennett & Carbonell, SIGIR 2005; van der Sijs et al., JAMIA 2006 (quoted from source in R-CL242 §2) | sentence-level detection reaches F1 0.52–0.67; imprecise alerts are overridden 49–96% of the time | **against** a free prose reader of notes: the reader is one structured shape with precision 1.0 required on a labelled set, and everything else is an audit line |
| A | Rosenbloom et al., JAMIA 18(2) 2011 — **argues the other way** (quoted from source in R-CL242 §2) | structure alone loses what writers put in prose; process text BESIDE structure | **shapes** the design: the audit names every note the structured reader does not read, with the clause it fails, so the prose is not lost — it is routed by a person |
| A | Parasuraman & Manzey, Human Factors 52(3) 2010 (graded A in R-CL307) | silent automation is trusted past its accuracy | **for** REPORT-ONLY anchors and a per-id written disposition |
| — | Codd 1970 (CACM 13(6)); Bainbridge 1983 (Automatica 19(6)) | CITED AND NOT QUOTED: the ACM and Elsevier copies returned 403 and the hosted scan has no text layer; neither shapes anything here | — |
| D | this note §8–§9 | the live shapes, the reader's precision on them, the plants | for the build as made |
| E | the residual risk in §6 (a): a part ruled with no partial cue in head or body | worth a pre-registered re-measurement when the next sitting writes notes |

**Agreement:** the legs agree. Russell et al. and Kleppmann say what the gap IS (an
unallocated item; a derived copy mistaken for the record); ConText, Bennett & Carbonell
and van der Sijs say how narrowly a note may be read; Rosenbloom says what the narrow
reader must not throw away. Where they could disagree — Rosenbloom against the narrow
reader — the design takes both: one structured shape retires, the audit keeps the rest.

## 8. Measured on our stores

- **The structured note grammar on the live ledger** (`note_labels.json`, 53 notes
  hand-labelled WHOLE / PARTIAL / ITEM / NOT before the gate ran): the reader reads
  **14** notes as whole row rulings; **14** are labelled WHOLE; false positives 0, misses
  0, wrong rows 0 — **precision 1.0, recall 1.0** on the labelled set (N3). Two
  tightenings were made AFTER the labels and BEFORE the gate, each on a note the first
  reading got wrong, and are disclosed: (i) the head span may wrap once across a line
  (five of 665's heads do; the first reader read no span); (ii) `provisional` is a
  partial cue only as the ruling's own qualifier, `(RULED, provisional)`, because
  665.n36 LIFTS a provisional flag and rules CL-30 whole. One known miss outside the
  WHOLE set: 791.n1 rules R-CL244-9 in the body's first bold line, not the head
  (labelled PARTIAL, one of ten provisionals).
- **The anchor classes on the live ledger:** 48 ROW, 10 RULING_ID_CLUSTER, 8
  RULING_ID_ROW, 3 ITEM, 2 UNRESOLVED, 11 UNANCHORED (5 RULINGS lines, 6 of 665's
  topic notes). All 13 are anchored by dated notes written in this fold (§10).
- **The HEAD lag:** on the live vault, CL-72 (768) and CL-279 (751) read UNCHANGED to
  the old `changed` and HEAD LAGS to the new; CL-105 (718) was never written at all.
  The live run is §10.

## 9. The gate — `scripts/mc_cl313_ruling_anchor.py`

Nine invariants (A1, A2, N1, N2, N3, W6, W7, D1, L1) and eight plants, each
monkeypatching one clause of the same reader in process. Records under
`artifacts/mc_cl313_ruling_anchor/`.

| Run | A1 | A2 | N1 | N2 | N3 | W6 | W7 | D1 | L1 |
|---|---|---|---|---|---|---|---|---|---|
| seed 20261019 (v1, first run) | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN |
| seed 20261019 (v2) | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN |
| seed 7 (v2) | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN |
| seed 1019, fresh, once (v2) | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN |
| plant `silent_unanchored` (both seeds) | **RED** | **RED** | GREEN | GREEN | GREEN | GREEN | GREEN | **RED** | **RED** |
| plant `any_note_retires` (both) | GREEN | **RED** | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN |
| plant `note_without_quote` (both) | GREEN | GREEN | **RED** | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN |
| plant `partial_note_rules_whole` (both) | GREEN | GREEN | **RED** | GREEN | **RED** | GREEN | GREEN | GREEN | GREEN |
| plant `unattributed_confirmed` (both) | GREEN | GREEN | **RED** | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN |
| plant `substring_id` (20261019) | GREEN | GREEN | **RED** | **RED** | **RED** | GREEN | GREEN | GREEN | GREEN |
| plant `substring_id` (7) | GREEN | GREEN | GREEN | **RED** | **RED** | GREEN | **RED** | GREEN | GREEN |
| plant `wc_only_changed` (both) | GREEN | GREEN | GREEN | GREEN | GREEN | **RED** | GREEN | GREEN | GREEN |
| plant `draft_fills_where` (both) | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN | **RED** | GREEN |

Eight plants, each RED on its own invariant on both fixed seeds; 19 runs in the v2
batch, every verdict as pre-registered. The v2 records are `v2_*.json`; the v1 clean
record is kept as it was.

**Disclosed:**
- **The first batch found three defects in the gate itself**, each fixed before the v2
  batch and none in the thing under test: (i) under `silent_unanchored` the world RAISED
  at D1 (no unanchored ruling, so no draft) instead of grading, and left no record — a
  refused draft is now D1 RED; (ii) the `unattributed_confirmed` fixture quoted one letter,
  so the QUOTE clause refused it and the attribution plant was never reached — the quote is
  two words now; (iii) N2 drew a row from the register, and a two-digit id made the prefix
  check vacuous — N2 uses synthetic `CL-279` against `CL-27`. The v1 batch's records are
  in the scratchpad, not the artifacts folder; the one v1 record kept is the first clean
  run, whose D1 ran the door's `validate` in process (the v2 D1 runs the door as a
  subprocess, HC-39d).
- **Plants RED beyond their own invariant:** `silent_unanchored` also A2, D1 and L1 (the
  list feeds all three); `partial_note_rules_whole` also N3 (the live sub-ruling notes
  retire); `substring_id` also N1, N3 and, on seed 7, W7 (a drawn two-digit row collides
  with its own prefix). Not re-cut: each is the same defect reaching a downstream reader.
- The v2 batch ran AFTER the live acts, so its `vault_head` differs from the v1 record's.

## 10. The live acts

- **The writer's first live run** (`tools/record_ruling.py --write`, 2026-10-19), six rows,
  five vault commits through the route, each one line (the named cell) and each carrying
  `Commit-Route: safe_commit`: CL-72 (768; HEAD LAGGED the working copy; 73b621f; added to
  F14's open assignment), CL-279 (751; HEAD LAGGED; df71142; F47 is closed, so unassigned),
  CL-105 (718; never written; e305d36; in no cluster, which the hand-on now says instead of
  raising after the write), CL-48 (764; `--still-open` links 2 and 4; 93c1d0c), CL-45 and
  CL-51 (767; `--still-open` the object choice and the merge line; e501120). Four of the
  six refused on the first attempt and each refusal was a defect (§1 claim 3, §8): the
  HEAD lag; the quoted word "provisional" (CL-105); the bare `**YES**` lead (CL-45); and
  a still-open wording outside the sitting's vocabulary (mine, not the tool's — "still
  his" is not "still open", and the tool was right to refuse).
- **The `ruled` events** (CL-314, addendum 792, built while this fold ran): the writer's
  hand-on looked for a function named `ruled`; the one that landed is `record_ruled`, so
  the five live runs wrote none. Fixed in the hand-on; the five events were then written
  with `tools/assignments.py ruled`. CL-279, CL-45 and CL-51 are RULED with no OPEN
  assignment and the nightly will name them RULED_UNHELD after one run day — that is the
  mechanism working, and it is in the hand-off.
- **The anchor notes**, nine dated notes under 611, 619, 665 (two), 715, 717, 722, 733
  and 773, each read from the record and each disposing of its id in the item form.
  `tools/record_ruling.py --anchors` read 5 after the first eight (one line anchoring six
  ids was read as one — the disposition regex asked for the word "note" within 200
  characters of EACH id; fixed, the line precondition is the dated-note head), then 0.
- **The board after:** F35 "5 rows, all folded"; LEDGER SAYS RULED, CELL DOES NOT: none;
  RULED, OWNED BY NO ROW: none.

## 11. Limits, stated

- The note reader is ONE shape. A ruling written any other way is an audit line, by
  design (Rosenbloom's half), and a session routes it. The audit's own precision is
  not measured: it lists every note that mentions the words and fails a clause.
- `anchors` resolves `R-F<n>-k` to a cluster by NUMBER; a cluster renumbered or
  retired reads UNRESOLVED and is listed, never guessed.
- The nightly `ruled` condition (a ruled row with no OPEN assignment for more than one
  run day) is CL-314, Needs a ruling YES, before Hussain; nothing here builds it.
- The anchor disposition vocabulary (`ANCHORED TO`, `BUILT`, `ROW`) is this fold's and
  is read nowhere else; the sitting's own dispositions (`RULED`, `NOT OWED`, `CARRIED
  BY ADD-M`) are untouched.
