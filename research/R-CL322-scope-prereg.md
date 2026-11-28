# R-CL322 — PRE-REGISTRATION: replaying the R-24 (c) scope options over every research note

Session A6, worktree wt-A6, F74 / CL-322, 2026-11-17. **Committed BEFORE the replay runs.** Any change to the rules
below after this commit is a new pre-registration with its own commit, never an edit to this file.

## The population

Every `research/R-*.md` at the commit the replay runs on, read as UTF-8 with errors replaced. That is what
`tools/r24_conformance.survey_notes` reads. **Excluded:** this note and its results note (they are about the rule),
named in the replay's output.

**Declared now:** this note is itself one of the cases being asked about. It is a pre-registration, so it carries
no measurement, simulation or agreement line, and under O1 (today's rule) it reads nonconforming and raises the
count by one. It keeps the `R-` name rather than dodging the detector, because renaming it would game the count.

## The classification rules (chosen a priori, R1)

Each note gets ONE class, checked in this order (first match wins):

1. **PREREG** — the file name contains `prereg`, OR a markdown heading (a line starting `#`) contains
   `pre-regist` (case-insensitive). A pre-registration states intent before data, so it has nothing yet to measure,
   simulate or reconcile.
2. **PROPOSAL** — a markdown heading contains any of `recommend`, `proposal`, `propos`, `option`, `the ask`,
   `one ask`, `ruling`, `decision` (case-insensitive). *Basis:* R-24 (c) names a "proposal note"; a note that
   puts options or a recommendation to a ruler says so in a heading in this estate's house style. Chosen a priori,
   not fitted to the outcome.
3. **RECORD** — everything else: measurements, wiring and implementation notes, post-incident records, station reports.

Each note also gets four flags, measured independently of its class:

- **GRADED_STRICT** — the current detector, `^\|\s*(A|B)\s*\|` (multiline).
- **GRADED_ANY** — GRADED_STRICT, or any of: a table cell `\|\s*\**(A|B)\**\s*\|`; `[\(\[](A|B)[\)\]]`; `\bgrade[sd]?\b\s*[:=]?\s*\**(A|B)\b`
  (case-insensitive); `\*\*(A|B)\*\*\s*[—\-:(]`.
- **POINTER** — the text names another `research/R-*.md` file, or another `R-…md` file, within 300 characters of
  one of `graded`, `source table`, `not redone`, `grade` (case-insensitive).
- **CITES_EXTERNAL** — an author-year citation: `[A-Z][A-Za-z\-]+( et al\.?| (and|&) [A-Z][A-Za-z\-]+)?,? \(?(19|20)\d\d\)?`.

The current detector's other three legs (`own_measurement`, `simulation`, `agreement_line`) are read unchanged from
`tools/r24_conformance.note_legs`.

## The options replayed

- **O1 every note** — every note must carry all four legs (today's rule).
- **O2 proposal only** — only PROPOSAL notes must.
- **O3 proposal plus pointers** — as O2, and a POINTER counts as the graded leg.
- **O4 cite-triggered** — any note that is CITES_EXTERNAL must carry the graded leg; a PROPOSAL note must carry all
  four; others carry nothing. This is my own option, added at step 1.
- Each option is replayed under GRADED_STRICT and under GRADED_ANY (with no check change versus with a widened
  detector), so eight cells in all.

## The metrics, fixed now

Per option and detector:
- **required**: notes the option binds.
- **failing**: required notes that lack at least one required leg.
- **copyable**: failing notes whose only missing graded leg is supplied by GRADED_ANY. Fixable by copying the note's
  own grade.
- **HOLLOW**: required notes that need the graded leg and are not GRADED_ANY, not POINTER, and not CITES_EXTERNAL.
  To comply, such a note would have to acquire a source it never used. **This is the headline metric**, since a
  hollow leg is the failure Strathern (1997) and Campbell (1979) predict.
- **escaped**: notes that are CITES_EXTERNAL and not GRADED_ANY, but that the option does NOT bind. These are
  literature claims left ungraded.

## What would change my recommendation (decided now)

My working recommendation is O3. It is overturned if O3's **escaped** count exceeds 10% of all CITES_EXTERNAL notes,
or if the PROPOSAL rule, spot-checked on 20 notes drawn by `random.Random(20261117)` from the population, misclassifies
more than 4 of the 20 against my own reading recorded BEFORE I look at the class. Either outcome is reported
whichever way it goes.

*Dated addition, 2026-11-18, AFTER the run (session A6). The rules above are unchanged; this records what they
produced.* Results: `research/R-CL322-scope-results.md` (6f38889b).

| Grade | Source, as graded in the results note |
|---|---|
| A | Cochrane Handbook ch. 14 and ch. V |
| A | Kaplow (1992), Rules versus Standards, 42 Duke L.J. 557 |

Measured on our own notes (derived from data, 434 notes): the pre-registered replay (a simulation of four options under
two detectors) fired its own overturn. The heading classifier agreed with a blind reading on 10 of 20.

**Agreement:** the legs agree that scoping by an inferred kind is not workable, which is why O5 was proposed and
then replayed in `research/R-CL322-o5-prereg.md`.
