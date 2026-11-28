# R-CL107 — a register row that cannot be read correctly says so

*Opened 2026-10-06 by the fault-log fold's eighth cluster (`L08`
`CR-ROW-SHAPE`). Fault CL-107, logged by this session; owner module
`adaptive_apex/governance/id_registry.py`.*

Grades: **A** peer-reviewed and replicated · **B** authoritative standard or
practitioner-measured, not a replicated result (said) · **C** marketing or
anecdote · **E** worth pre-registering.

---

## 1. HOW THIS FAULT WAS FOUND, which is the whole argument for fixing it

At this cluster's own station 2 the fold's clustering listing printed two fault
rows' **Register-row** cell as `δ̂` and `window mean − p0` — mathematics, where a
register id belongs. I noted it looked wrong and moved on.

Those two rows, **CL-76 and CL-77, each actually read `**YES**` in Needs-a-ruling**
— *"**YES** (three)"* and *"**YES** (two)"*. My listing marked neither as
needing one, because the value it read for that column was prose from four cells
earlier.

**The fault log's own shape defeated the fold's station 4, in the direction of
treating a required ruling as not required.** Station 4's rule is that *"no
cluster is researched around an un-ruled premise"*. A row that hides its own
`YES` makes that rule unenforceable, silently. That is the harm, and it is
demonstrated on this session rather than argued.

---

## 2. Leg 1 — MEASURED on this tree (`scripts/measure_register_row_shape.py`, artefact `artifacts/measure_register_row_shape.json`)

Measured through the estate's OWN parser (`id_registry.build_index`), not a
splitter written here — L05's lesson, where measuring my own reading would have
proved nothing about the estate's.

**9 mis-shaped rows of 372 issuances**, across two registers:

| register | rows | declared columns | mis-shaped |
|---|---|---|---|
| `open-items.md` — the fault log | 106 | 10 | **4** (CL-15, CL-28, CL-76, CL-77) |
| `open-items.md` — the live register | 177 | 13 | 0 |
| `retired-items.md` | 45 | 5 | **5** (CP-G1, CP-G2, CP-Q3, CP-Q4, REG-42) |
| the four other sites | 44 | 4–11 | 0 |

**THE CAUSE SEPARATES INTO TWO DEFECTS, and the fix differs for each.**

* **8 rows carry a BARE `|`** inside a cell — absolute-value notation (`|ρ₁|`,
  `|δ̂|`, `|error|`, `|window mean − p0|`). That is a row defect. **The correct
  parse is not mechanically recoverable**: a bare pipe is indistinguishable from
  a column separator, so no reader can know which cell is which.
* **1 row is CORRECTLY ESCAPED and still mis-parses** — CL-28's
  `"signal_permutation\|beats_chance"`. That is a PARSER defect:
  `id_registry._cells` does `line.strip().strip("|").split("|")`, which splits on
  `\|` too. For this row the correct parse IS knowable, and **5 of its 10 columns
  read wrong**:

| column | the estate reads | correct |
|---|---|---|
| Why it matters | `beats_chance"` outside the module…` | `The one direct detector…` |
| Owner | `The one direct detector…` | `eng` |
| Needs a ruling | `eng` | `no` |
| Register row | `no` | `—` |
| Status | `—` | **`OPEN`** |

**BLAST RADIUS: 28 call sites read an ISSUANCE's cell BY NAME**, across four
files, and every one inherits the shift. *(The first measurement said 124 and
was wrong: it counted every `.cell(` in the estate, most of which belong to
`reporting/scorecard_writer.py`'s unrelated scorecard-cell API. A substring is
not a reference — the same mistake L06's reader census made twice, caught here by
reading the callers rather than trusting the count.)* The accessor's own docstring is apposite and half-right: *"By name
because an index is what `scripts/check_claim.py` had wrong… A name survives a
column being inserted; an index does not."* **A name does not survive a row
gaining a delimiter**, which is this gap. The module learned half the lesson.

**THE PARSER CHECKS A LOWER BOUND, NEVER THE DECLARED COUNT.**
`_parse_table_site` admits a row on `len(cells) > site.id_column` — enough cells
to find the id. Nothing compares the row's width with its header's.

---

## 3. Leg 2 — the literature, graded, BOTH SIDES quoted from source

| Grade | Source | Read | What it says |
|---|---|---|---|
| A | Sassaman, Patterson, Bratus & Locasto, *Security Applications of Formal Language Theory*, **IEEE Systems Journal 7(3), 2013** | **CITED AND NOT QUOTED** — the langsec.org host failed TLS certificate verification. Wording found in search summaries is not read from source and shapes nothing | a sound parser accepts its language and **rejects everything else** |
| B | **RFC 9413** (IAB), *Maintaining Robust Protocols* | **QUOTED** | tolerating non-conforming input conceals faults and entrenches them |
| B | **RFC 1122** §1.2.2 (Standards Track) | **QUOTED. ARGUES THE OTHER WAY** | be liberal in what you accept |

Both RFCs are graded **B** rather than A for consistency with L07's grading of
the ICMJE requirement: they are authoritative standards, not replicated
empirical results. Said rather than quietly inflated.

### 3.1 The contrary source, quoted

RFC 1122 §1.2.2, the Robustness Principle:

> "Be liberal in what you accept, and conservative in what you send"

> "Software should be written to deal with every conceivable error, no matter
> how unlikely; sooner or later a packet will come in with that particular
> combination of errors and attributes, and unless the software is prepared,
> chaos can ensue."

**Read straight, this argues for REPAIRING the mis-shaped row** — recover what
you can, carry on. It is a Standards-Track RFC and it is the default instinct.

### 3.2 Why it loses here, quoted

RFC 9413 §4.1, on the feedback cycle:

> "An implementation that reacts to variations in the manner recommended in the
> robustness principle enters a pathological feedback cycle."

> "These errors can become entrenched, forcing other implementations to be
> tolerant of those errors."

> "A flaw can become entrenched as a de facto standard. Any implementation of
> the protocol is required to replicate the aberrant behavior, or it is not
> interoperable."

§4.2, which is this fault exactly:

> "Tolerating unexpected input instead conceals problems, making it harder, if
> not impossible, to fix them later."

And §5.1, whose title is the design this build adopts — **"Virtuous
Intolerance"**:

> "Choosing to generate fatal errors for unspecified conditions instead of
> attempting error recovery can ensure that faults receive attention."

**The estate has already reached the same conclusion once, in this very
module.** `_parse_table_site` raises `RegisterShapeChanged` when a declared
header is absent, and the reason is written down: *"A parser that silently finds
nothing would report zero collisions and read as a pass."* That is §5.1 at the
TABLE level. The gap is the same posture at the ROW level.

### 3.3 The honest limit

The one A-grade source is cited and not quoted. The decision rests on leg 1
(the demonstrated station-4 failure) and on the estate's own precedent in the
same function, with RFC 9413 as the articulation rather than the authority.

---

## 4. Reconcile — code, vault, research, and WHY they differ

| | says | why it differs |
|---|---|---|
| **code** | `_cells` splits on every `\|`; `_parse_table_site` checks a lower bound; `cell()` indexes by header position | not staleness. The module was built to answer *"which register issued this id"*, for which finding the ID column is sufficient — and it says so. `cell()` arrived later (28 callers now) and inherited a parser that never had to be exact about anything but the id |
| **vault** | the four fault rows carry bare pipes in mathematical notation, written by sessions documenting a measurement | nobody was wrong: `|ρ₁|` is how a correlation's magnitude is written. The register's grammar simply never said a literal pipe must be escaped, and nothing checked |
| **research** | a parser must be definite about what it accepts, and tolerating a malformed record conceals the fault | agrees with the estate's own `RegisterShapeChanged` precedent and against the instinct RFC 1122 encodes |

Where all three agree once the evidence is in: a row that cannot be read
correctly must say so rather than serve shifted values. Where the research
corrects the code: a lower bound is not a shape check. **Where leg 1 corrects
the obvious fix:** honouring `\|` repairs exactly ONE of the nine rows — the
other eight are not mechanically recoverable, so the parser cannot be the whole
answer and must refuse what it cannot read.

---

## 5. Before adopting — the standing checklist

| check | verdict |
|---|---|
| reused holdout | not applicable |
| hindsight labels | none |
| small N per cell | a census: 372 issuances, 9 mis-shaped, 28 call sites |
| uncounted trials | none |
| cost differences | none |
| **a settled ruling it re-opens** | **none.** It EXTENDS `RegisterShapeChanged`'s own stated posture from the table to the row. No fault row's words are edited — the eight bare-pipe rows are DECLARED unreadable, not repaired, because *"You never write: a fault row's existing words"* |
| **an existing module it duplicates** | none: `tools/capability_inventory.py --check "row shape"` returns nothing but this cluster's own measurement. The escape-aware splitter is added beside `_cells` in the module that owns the grammar, not a second parser elsewhere |

**The one thing this build must NOT do**, and it is the trap: *repair* the eight
rows by guessing which pipes are separators. For CL-76 a human can read the
intent; a parser cannot, and a parser that guesses is RFC 9413 §4.1's feedback
cycle with the estate's own register as the protocol.

---

## 6. Leg 3 — simulation

`scripts/mc_register_row_shape.py`: planted rows through the SHIPPED
`id_registry` parser — a bare pipe, an escaped pipe, a missing cell, a row whose
extra pipe lands inside the id column, and a well-formed control — with the
two-way ratchet of addendum 495's shape. The invariants and plants are in that
script's own `R24` literal; the artefact is
`artifacts/mc_register_row_shape.json`. Written and run before the fix. **Twelve
of this programme's own checks have now come back false**, so each invariant is
attacked on a known-good world before it is trusted.

---

## 7. The verdict-moving part, named and NOT taken

**Taken:** `_cells` honours `\|`; a row whose width differs from its header's is
recorded as MIS-SHAPED; `cell()` refuses to serve a value from one; the nine
known rows are declared in a shrink-only ratchet so a tenth fails a test and a
repair lets the baseline fall.

**NOT taken — repairing the eight bare-pipe rows.** That is editing a fault
row's existing words, which the fold's own line forbids, and §5's trap. They are
surfaced by name with their real trailing values where a human can read them,
and left for the pen that owns those words.

**NOT taken — raising on the LIVE register.** All 177 live Seq rows are
well-formed, so nothing in `tools/register.py`'s path changes today. The refusal
bites on the fault log and `retired-items.md`, which is where it should.

**NOT taken — a grammar rule that a cell may not contain a pipe at all.** That
would outlaw `|ρ₁|` in a document whose job is to record measurements. The
escape exists; what was missing is a reader that honours it and a check that
notices when it is absent.

---

**Agreement:** all three legs agree that a record which cannot be read
correctly must declare that rather than serve a shifted value, and leg 1 shows
ours serves one on 9 of 372 rows — with 5 of 10 columns wrong on the single row
whose correct parse is knowable, and a hidden `**YES**` ruling on two whose is
not. The legs DISAGREE on what to do with a malformed input, and the
disagreement is the oldest one in protocol design: RFC 1122 says be liberal and
RFC 9413 §4.1 says that liberality is a *"pathological feedback cycle"* whose
errors *"become entrenched"*. RFC 9413 wins here for a reason specific to this
estate rather than by authority — **the register is not a protocol between
strangers, it is a record this programme's own station 4 reads to decide whether
a ruling is required**, so concealment costs a governance check rather than an
interoperability edge. Leg 1 is also the only leg that could have told us the
obvious fix (honour the escape) repairs **one row of nine**; reading would have
left the other eight looking solved.
