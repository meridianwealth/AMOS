# R-CL105 — the sitting's reader and the route Hussain ruled for provisionals (F35, session A9, 2026-11-18)

Row CL-105, re-clustered into F35-SITTING-RULING-ROUTE by A2's CL-770 (ledger note f33d2db7, "yes"). Its open
part, verbatim from its Status cell: *"ruled in addendum 718; the queue does not yet read the presentation list or
IN FORCE AWAITING PRESENTATION"*. Addendum 718's LEFTOVERS: *"the rulings sitting's queue
(`adaptive_apex/alerts/rulings.py`) and the nightly `HC.governance.interval` still model the pre-ruling route —
LIMIT — owed build: the queue should read the assistant's presentation list and IN FORCE AWAITING PRESENTATION as
a status; CL-105's fold"*.

This note is steps 2-10 of FIX_DRILL. It is research; nothing is built by it.

## 1. Route (R4)

The claim: the reader still models the pre-718 route. FILE `adaptive_apex/alerts/rulings.py`, QUOTE (its own
comment at the cell convention): *"YES ... SELF-RESOLVED  PROVISIONAL: stays in the sitting exactly as before —
whether provisionals enter it is CL-105's ruling, Hussain's, and this reader does not take it"*, and at the ledger
reader: *"PROVISIONALS ARE FROZEN. Whether a self-resolved ruling enters the sitting is CL-105's ruling,
Hussain's."*

- Step 2, its own docstring: it declares itself waiting on CL-105's ruling. That ruling was given on 2026-10-15
  (addendum 718), so the comment is a stale document (cause one of addendum 411's three).
- Step 4, who consumes it: `queue()` feeds the sitting (`tools/rulings_tickets.py`, the phone digest) and
  `adaptive_apex/health/governance_interval.py` (I52, `HC.governance.interval`), which counts a provisional
  "visible" only when `queue()` carries or mentions it.
- Step 5, the store of what happened: the ledger. Measured below (section 7): sessions WRITE 718's status on the
  ledger ("IN FORCE, AWAITING PRESENTATION, sent to amos-assistant", e.g. addendum 1138's RULINGS line). No reader
  reads those words.
- Step 6, the ledger: 718 is the ruling; nothing since retires the LEFTOVER (A2 re-read it OPEN at f33d2db7).

Answered at step 5, under clause (a): the record (the ledger's own status words) and the reader contradict.

## 2. Differential

- **G1 — no status for a break-tested provisional.** The reader has PROVISIONAL (asked as "awaiting his
  confirm") and nothing for 718's IN FORCE, AWAITING PRESENTATION. Evidence for: `ruling_cell` and
  `_ledger_items` have no such class; 57 of the 87 invisible blocks carry the words. Predicts: the six
  provisionals the queue DOES carry are asked like blocking decisions.
- **G2 — the presentation route is not read.** 718 routes provisionals through the assistant, but the reader's
  only surface is the phone queue; the assistant's list (`research/R-ASSISTANT-PRESENTATION-LIST.md`) is a hand
  VIEW. Evidence for: I52 counts 87 provisionals invisible, every one a ledger-made provisional after 718.
  Predicts: the invisible set grows with every provisional reported to the assistant.
- **G3 (tested, partly refuted) — I52 over-counts, so the gap is smaller than it reads.** `_MADE` matches
  "self-resolved" inside a negation: addendum 946's line is *"none — no ruling was needed or self-resolved"*.
  Measured: about 10 of the 87 are negated-only (heuristic, section 7). It shrinks the number, it does not
  remove the gap: about 77 remain.

Separating evidence: G1 alone would leave I52 GREEN once the six were re-labelled; it is AMBER on 77+ that the
queue never carries at all. G2 alone would not explain why the six that ARE carried are asked as decisions. Both
hold; G3 is a defect of the measuring instrument, recorded with it.

## 3. Gap (R3)

**Missing:** one reading of the record that gives every provisional its 718 standing and puts it in the place
718 routes it to. **Today, in its absence:** the phone queue asks 6 provisionals as if they blocked work;
about 77 others are in no reader at all; the assistant keeps them by hand in an 865-line view that no check
compares with the ledger; and I52, the check written to catch exactly this, is SHADOW and counts negations.

## 4. Classification

The sitting's queue reaches his phone, and the row's own cell names routing as *"an external send on X24's
proposed HALT list"*. The ROUTE is ruled (718, clauses 1-4): provisionals reach him through the assistant, in
turn, and stand as built. Building what 718 rules is not a new external send; it removes asks his ruling
says should not reach him as asks. Not parked. Two parts would be his and are NOT taken here: any change to
the HALT classes, and any provisional moved to RATIFIED without his word (clause 3).

## 5. Pre-mortem — this fix failed in a month: why?

1. The break-tested test reads words, and a session writes "break-tested" without one: a provisional stands
   as built on a claim. Mitigation: IN FORCE requires the ledger block to NAME its break test (a gate script
   path or a "Break test" section), else it is UNTESTED and asked.
2. A provisional moved off the phone and the assistant never presents it: invisible again, now by design.
   Mitigation: I52's visibility becomes "on the generated presentation list"; the list's age is reported,
   and the presentation list is GENERATED from the ledger, never maintained by hand.
3. A negation read as a provisional floods the list (G3). Mitigation: one shared negation rule, the reader's
   own `_PROSE_NEGATED` family, used by I52 too; planted.
4. A rule-against comes back and no rebuild row is raised (718 clause 4). Out of this build's reach;
   named as a LIMIT.

## 6. Research, graded

| Source | Grade | What it says here |
|---|---|---|
| Parasuraman & Manzey 2010, *Human Factors* 52(3), complacency and automation bias | A | Already cited on CL-105's row. Batch acceptance of automated proposals raises omission errors; one item at a time, with the proposal's evidence, reduces them. Supports presenting provisionals individually. Cited, not re-quoted. |
| Bainbridge 1983, "Ironies of automation", *Automatica* | A | The operator left to monitor what automation decided loses the context to overrule it. Supports showing each IN FORCE item WITH its break test, not as a bare count. Cited, not quoted. |
| Management-by-exception (Sheridan 2002, *Humans and Automation*) | A (textbook synthesis) | **The other way:** a supervisor shown only exceptions decides better than one shown everything. Read against: it argues for keeping IN FORCE items OFF his phone, which is what 718 rules. It does not argue for dropping them from any reader, which is the defect. |
| R-ASSISTANT-PRESENTATION-LIST.md (this estate) | D | The hand view. Says itself it is a VIEW and the ledger the record. |

Decided on A: present individually, with evidence; keep exceptions (OWED) on the phone. Let B shape: none.
Never C.

## 7. Own measurement (derived from data: this tree's `MILESTONE_LEDGER.md` at 2026-11-18, the live vault)

- `rulings.queue('.')`: 186 items; 6 provisionals carried (`ADD-612`, `ADD-664`, `ADD-766`, `ADD-793`,
  `ADD-945`, `CL-76`), each worded "awaiting his confirm".
- `governance_interval.assess(2026-11-18)`: 197 provisionals, 116 waiting, **87 invisible**, all from the
  ledger, ages up to 46 days (median waiting age 15), 0 ever answered, 0 overturned.
- Of the 87: 57 blocks carry "IN FORCE"; 60 RULINGS lines name the assistant; about 10 are negated-only
  (`739, 917, 918, 946, 1077, 1167, 1170, 1187, 1197, 1203`, a heuristic of this note, to be planted, not
  trusted).

## 8. Reconciliation

- **Code:** asks provisionals, holds them "frozen" pending a ruling.
- **Vault/ledger:** the ruling exists (718), and sessions write its status words every time.
- **Research:** individual presentation with evidence; exceptions to the supervisor, not everything.
- **Why they disagree:** a stale document (the frozen comment) and an unbuilt intent (718's LEFTOVER). No
  assumption is overturned.

## 9. The design proposed (to be simulated and break-tested before any build)

- D1. One reading, `rulings.provisionals(repo, vault)`: every provisional the record makes (I52's enumeration
  moved into the reader, the negation fixed), each with a standing: `IN_FORCE` (its block names a break test),
  `UNTESTED` (it names none: asked, and its session owes the break test), `RATIFIED`/`OVERTURNED` (a later
  ledger sentence or ticket settles it).
- D2. `queue()` stops asking `IN_FORCE` items; `UNTESTED` stays asked. `tools/rulings_tickets.py` prints the
  presentation list (IN_FORCE, oldest first) for the assistant.
- D3. I52 reads "visible" as on the queue OR on the generated presentation list, and reports the list's age.
- Alternative refused: read the hand view. It is a view, not the record (its own first lines), and would make
  a stale document authoritative.

## 10. Still owed before building

Contract (step 11), plants and twins (step 12), the simulation `scripts/mc_cl105_presentation_route.py`
(step 13: seeded ledgers with tested, untested, negated, ratified and overturned provisionals; plants: the
negation ignored, a bare "break-tested" claim admitted, an IN_FORCE item dropped from every reader), the
break-test of section 9 (step 14), and triangulation (step 15).

**Agreement:** preliminary — code, record and research agree on the gap and on 718's route. They part on
one point: the hand view, which the research would retire, and which the assistant uses today. That is
for the simulation and break-test to settle.
