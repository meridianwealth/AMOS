# CL-313 (with CL-307's close) — pre-registration (§0), written BEFORE any code or measurement

*2026-10-19, session adaptive-apex-oneclick-prod-07, handed F35-SITTING-RULING-ROUTE
by Hussain in session (re-handed on the assignments ledger by amos-assistant the same
morning). Its sha1 is recorded beside it in `prereg_sha1.txt` before the gate's first
run. Any later change is an ADDENDUM file with its own hash, never an edit here.*

## The gap (R3), named before the build

A ruling the ledger records reaches no row in two shapes (CL-313):

1. **A dated note under an older addendum.** It carries no `RULINGS:` line. The
   reader `ruling_record.ruled_segments` reads `RULINGS` lines only, so the ruling
   is invisible to `ruled_rows` (the board's "LEDGER SAYS RULED, CELL DOES NOT"), and
   the writer `tools/record_ruling.py` refuses it at step (a).
   Measured 2026-10-19 on the live ledger, addenda 500 on: **53** dated notes say
   RULED / RATIFIED / CONFIRMED and name Hussain; **42** of them carry no RULINGS
   line; of those, 39 say the word in the note's own italic head span, 37 name a CL
   id, 33 quote him in `*"..."*`.
2. **A RULINGS line that names a build and no row.** `ruled_segments` yields it;
   nothing anchors it to an owner. Measured 2026-10-19, addenda 500 on: 48 ruled
   segments; 23 name a CL row, 8 a ruling id of a row (`R-CL<n>-k`), 9 a ruling id
   of a cluster (`R-F<n>-k`), 1 a register id, **2 an unresolvable ruling id**
   (611's `R-1`.., 619's `R-ECON-2`) and **5 name nothing** (715, 717, 722, 733,
   773). 717 is the live instance the row names; 783 reopened CL-244 for it a
   day later by hand.

What the system does today in their absence: a ruled row stays on the blocker
list (shape 1) and a ruled build has no row, no owner and nothing that shows it
waiting (shape 2). CL-307's writer closes the first half only for rulings on a
RULINGS line.

**A third defect, found by reading the live register against the writer, not
by the row:** four ruled rows (CL-72, CL-143, CL-279, CL-284) carry the dated
RULED note in the vault WORKING COPY (hand-written by amos-assistant, its commit
refused) and not at vault HEAD. `ruling_record.plan` computes `changed` from the
working copy only, so the writer would report UNCHANGED and skip the commit, and
HEAD would keep saying OWED. This is CL-307's own mechanism and is fixed here.

**What the mechanism does that the acceptance check does not require:**
- the structured note reader takes a note's OWN date, not the block's, and refuses
  a note that is partial, unattributed or unquoted, by name;
- the anchor reader resolves ruling ids to their rows and clusters so that a
  ratification line is never listed as ownerless when its owner is derivable;
- an anchor disposition is a dated note in the record's own item form, so the
  list shrinks only by a written act, never by inference;
- the door stays the only writer of a row: the draft the writer composes is
  REFUSED by the door until a session fills the owner module and the cluster.

## The grammar of a structured note ruling (fixed before measuring precision)

A dated note records a ruling of a row WHOLE when ALL hold, read on the note's
italic head span `*Dated note ...*` (bold inside allowed) and its body:
- the head span contains RULED, RATIFIED or CONFIRMED (capitals);
- the head's SUBJECT (the text after the first `: ` or ` — ` in the span) names
  the row `CL-<n>` exactly (a `(CL-196)` context before the dash is not a subject);
- the note attributes the word to Hussain: `by Hussain`, `(Hussain`, `Hussain,
  verbatim`, `His answer, verbatim`, `Hussain's word/answer`; and nothing in the
  head says the rulings remain his (`remain(s) Hussain's`, `still his`, `still OWED`);
- the note carries a verbatim quote `*"..."*` or `"..."`;
- the head is not PARTIAL: no `sub-ruling N`, `decision N`, `(i)`/`(ii)`,
  `question N of`, `part`, `still OWED`, `provisional`, `with a ... condition`.

A note that fails a clause is not a ruling to this reader. The 42 live notes are
hand-labelled in the research note BEFORE the gate runs (N3), and precision on
the labelled set must be 1.0; recall is reported, with the misses named.

## Invariants (asserted by `scripts/mc_cl313_ruling_anchor.py`)

- **A1** on a synthetic ledger drawn by the seed, `anchors()` classes each ruled
  segment ROW / RULING_ID_ROW / RULING_ID_CLUSTER / REGISTER / UNRESOLVED /
  UNANCHORED exactly, and `unanchored()` lists exactly the last two.
- **A2** an anchor disposition (`ADD-N ANCHORED TO CL-n` / `ROW L73` / `BUILT
  (addendum M)` on a dated-note line) retires that item and no other.
- **N1** a whole, attributed, quoted note rules its row; partial, unattributed
  (719's shape), unquoted and context-only (676's shape) notes rule nothing.
- **N2** ids match exactly in a note head (CL-27 never CL-279).
- **N3** on the LIVE ledger, every note labelled WHOLE is read and no note
  labelled NOT-A-RULING or PARTIAL is read (precision 1.0; recall reported).
- **W6** on a clone where the working copy carries the RULED note and HEAD does
  not, `plan.changed` names the row and `commit` lands the cell at HEAD.
- **W7** the writer accepts a structured note ruling by the note's addendum, dates
  the cell by the NOTE, and the row leaves the queue.
- **D1** the draft composed from an unanchored ruling is REFUSED by the door's
  `validate` until `where` / `owner_module` / `cluster` are filled, and conforms
  once they are (synthetic cluster keys).
- **L1** the board (`--status`) and the tickets tool print the UNANCHORED items of
  a fixture ledger under "RULED, OWNED BY NO ROW".

## Plants, each RED on its invariant

- `silent_unanchored` — segments naming nothing are dropped: A1 RED.
- `any_note_retires` — a disposition naming another addendum retires: A2 RED.
- `note_without_quote` — an unquoted note read as a ruling: N1 RED.
- `partial_note_rules_whole` — a sub-ruling note retires the row: N1 RED.
- `unattributed_confirmed` — a session's CONFIRMED read as his: N1 RED.
- `substring_id` — the 1–2-digit prefix read: N2 RED.
- `wc_only_changed` — `changed` from the working copy only: W6 RED.
- `draft_fills_where` — the draft carries a resolving placeholder: D1 RED.

Seeds: fixed 20261019 and 7; fresh 1019, run once and recorded. Every world
runs on a clone of vault HEAD and a fixture copy of the ledger; the real vault,
ledger and assignments ledger are never written by the gate.

## Refutation clauses

- If N3's precision on the labelled set is below 1.0, the grammar is tightened
  by the clause the false reading violates and the gate re-run; the first run's
  record is kept. If no clause can exclude it without excluding a labelled WHOLE
  note, the note reader ships REPORT-ONLY (listed, never retiring) like act 2.
- If the resolved anchor classes leave a ruling id of a row that is NOT that
  row's whole ruling (767's option (D) shape), RULING_ID_ROW is reported, never
  retired — the same refutation that made act 2 report-only applies and is
  honoured from the start: anchors REPORT; only `tools/record_ruling.py` clears.
