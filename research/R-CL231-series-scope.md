# R-CL231 — a RULINGS cue before a colon governs every "; "-separated item of its series

*2026-10-15..16, session prod-c5, cluster F35-SITTING-RULING-ROUTE (fault CL-231, its engineering half).
The ledger addendum is the record; this note is the reasoning. Companion to `research/R-CL196-ledger-raises.md`
(the same reader's clause-by-clause fix) and to `research/R-CL231-eight-without-a-creation-limit.md`, which
carries the ruling half of CL-231 (ruled by Hussain 2026-10-14, "yes recreate").*

## 0. Pre-registration (fixed before `scripts/mc_cl231_series_scope.py` was run)

**The gap, named (R3).** `adaptive_apex/alerts/rulings.py` `_sentences` split a RULINGS paragraph at `. ` AND at
`; `, and `ruling_sentence` read each piece for its own cue. A raise phrased as a colon-introduced series —
*"Raised for Hussain: whether A; whether B"* — therefore put ONE decision to the sitting and dropped B as
SILENT. What the system did in its absence: addendum 678's second question (*"whether a replayed creation-time
limit may stand in for the 8 strategies with none recorded"*) reached no sitting between 2026-10-09 and
2026-10-14, and was ruled only because the F25 session read the fault row by hand. The same paragraph's
engineering clause (*"the units it made owed are aligned here ... (engineering's, per that note)"*) read OWED on
the word "owed" and was joined to the TIME-leg raise's text.

**The rule to be built.** A cue that stands BEFORE a sentence's first `: ` governs every `; `-separated clause of
the SAME sentence to its end; each is one decision (`s2`, `s3`, ...) and the head keeps the paragraph's `ADD-N`
id. A `; ` inside brackets is inside an item. An enumeration marker is the record's own element and takes the
enumeration path as before. A dash does not open a series. A clause naming engineering as the owner is NOT_HIS.

**The adoption rule, fixed before the ablations were scored.** A feature is kept only if, on EVERY one of the
three blind label sets, the reader finds at least as many labelled decisions as without it and produces no more
items matching no labelled decision; and is dropped if it does either on any set.

**The gate's legs.** L1, a seeded grammar scored against truth by construction (circular, stated). L2, three
blind-labelled sets per decision: the CL-196 development set (500–673), its held-out set (402–499), and the
CL-196 E row — addenda 674–746, labelled blind for this fold BEFORE the reader was changed. Gate: 678's second
raise is its own OWED item; on every set found ≥ the pre-CL-231 reader and unlabelled items ≤ it. Five plants,
each must read RED.

## 1. The fault, re-verified (station 1, HEAD 5bd426d, 2026-10-15)

| Claim in the row | Measured | Verdict |
|---|---|---|
| `_sentences` splits at the semicolon and `ruling_sentence` reads the second raise as SILENT | `ruling_sentence` over 678's four pieces: OWED / SILENT / SILENT / OWED | HOLDS |
| `ledger_raises` joins an engineering sentence to the time-leg raise as OWED | the one unlabelled Raise's text ends *"...(engineering's, per that note)"* | HOLDS |
| `queue()` holds ADD-678 with that `waits_on`, and the replayed-limit question appears nowhere | `rulings.queue('.', exclude_ticketed=False)`: ADD-678 present, `waits_on` as the row quotes; no item carries "replayed" | HOLDS |
| (not in the row) how often the shape occurs | 36 `; ` continuations of a cued sentence in addenda 402–746, 23 under a colon head, all 23 read SILENT | NEW — the measured scale |
| (not in the row) the ruling half | CL-231's cell carries Hussain's ruling of 2026-10-14; `ADD-678.p761d3d` is RULED by a prose-item note (ledger line 83361) | the question is answered; the reader is still blind to it |

## 2. The sources (station 5)

| Grade | Source | What it says (verbatim) | How it is used |
|---|---|---|---|
| A | Harkema, Dowling, Thornblade & Chapman, *ConText*, J Biomed Inform 42(5) 2009, 839–851, §3.1.4, §3.1.2, Table 1 (read from the PMC manuscript) | *"the scope of a trigger term extends to the right of the trigger term and ends at a termination term or at the end of the sentence, whichever comes first"*; termination terms are lexical — *"Which, And, and But terms"* — no punctuation mark among them | **Decides the rule**: a cue's scope runs to its sentence's end; the old `; ` split was a terminator the convention never had |
| A | same, §5.3 error analysis — **the source arguing the other way** | *"in the sentence 'The patient denies tobacco use, drinks socially', the scope of the negation trigger 'denies' should include only the complement of the verb"* | **Bounds the rule**: sentence-end scope over-reaches into an independent clause, so the extension is opened only by a colon, never by every `; ` |
| A | Mehrabi, Krishnan, Sohn et al., *DEEPEN*, J Biomed Inform 54 2015, 213–219, abstract, Table 4, §6.1 | narrowing scope *raised precision (0.785 → 0.892) and cut recall (0.931 → 0.738)* on the Mayo disorders set; *"a negation word followed by multiple concepts separated with 'comma' and 'or' ... All five concepts within this sentence are falsely considered affirmed ... More than 20 of the false negatives ... had the same structure"* | **The strongest evidence, both ways**: a narrowed scope loses exactly the items of a cue-headed series — our defect, measured in another domain — and a widened one pays in precision, which the adoption rule charges for |
| A | Kiss & Strunk, *Unsupervised multilingual sentence boundary detection*, Comput Linguist 32(4) 2006, §6.3 p. 503, fn. 8 | the baseline that classifies *"sentence internal punctuation marks [; : ,]"* as boundaries is the straw man; *"Only periods were classified"* | the `; ` is sentence-internal in the field's own definition of a sentence |
| A− | Briscoe, *The syntax and semantics of punctuation and its use in interpretation*, SIGPARSE workshop 1996, §1 pp. 1–3, reporting Nunberg 1990 | *"textual adjunct clauses introduced by colons scope over following punctuation"*; *"enforce dash adjuncts to have lower precedence and narrower scope than colons or semi-colons"*; a text sentence holds *"text units (with a semi-colon at their right boundary)"* | **Decides the three shapes**: the colon's expansion governs what follows; the semicolon is otherwise a unit boundary; the dash has narrower scope than either |
| A− | Jones, *Exploring the role of punctuation in parsing natural text*, COLING 1994, p. 422 | *"in the context of colon and semicolon scoping, (8) is ambiguous ... (8) words : words ; words ."*; delimiters *"(e.g. comma, dash, parenthesis)"* remove an expression from its syntactic context | **The honest limit**: our exact shape is formally ambiguous — the rule is a disambiguation heuristic, measured in §4; and the dash is classed with the parenthesis, not the colon |
| A− | Say & Akman, *Current approaches to punctuation in computational linguistics*, Comput Humanit 30(6) 1997, preprint pp. 7, 12 | *"dashes indicate an abrupt change of subject, which acts as a discourse segment by itself"*; *"colon-expansions can be nested"* | the dash exclusion; a nested colon is left to the E row |
| B | Nunberg 1997, Stanford colloquium abstract (the authority's own, unrefereed) | the semicolon appears *"as a separator of items in series (i.e., the 'promotion' semicolon)"* and *"all semicolons have the property of insisting on widest scope within their clause"* | shapes nothing beyond Briscoe |
| B | Chicago Manual of Style, via the press's *Shop Talk* quizzes (sold by its press; §6.60–71 themselves CITED AND NOT QUOTED) | *"A colon introduces an element or a series of elements illustrating or amplifying what has preceded the colon"*; long items *"may need to be separated by semicolons rather than by commas"* | the writing convention the ledger follows; weight only as corroboration |
| — | Nunberg 1990; Huddleston & Pullum 2002 ch. 20; APA 7 | CITED AND NOT QUOTED | no weight |
| E | pre-registered | the E row of CL-196 is SPENT by this fold (§4); the next: label the RULINGS paragraphs of the 30 addenda after 746 blind, per decision, and score this reader; count the trailing-independent-clause shape, which the convention over-raises by design | §6 |

## 3. Reconciled

**The code** split at every `; ` and read each piece alone. **The vault** (CL-231's row) names the lost raise and
says the reader is this cluster's engineering work; the record (addendum 678) shows the writing convention the
ledger uses — a cue, a colon, items separated by semicolons because they carry commas and brackets. **The
research** says the cue's scope is its sentence (ConText, Kiss & Strunk), that a colon expansion governs the
punctuation after it and a dash does not (Briscoe, Jones, Say & Akman), and that widening scope is paid for in
precision (DEEPEN) — so the extension must be opened by the colon alone and measured for false asks.

Where they disagree, and why. The research agent's own suggestion — require parallel items (each starting
"whether") to defend against Jones's ambiguity — was **measured and rejected**: of the five series items the
rule produces on the live ledger, 567's *"any door move under I50"* and 586's *"set the canary share (5)"* do
not share their head's first word and are both labelled decisions, so the parallelism guard would lose two of
five true items to defend against a shape that occurs on zero of five. The dash form was tried the other way
and rejected by the same rule (§4). Kuhn's write-time grammar (CL-196 §2) remains the durable answer and is
still the E row's companion, not this act.

**What the mechanism does that the check does not require (R3):** the row asks that 678's second question
reach the sitting and that the engineering clause not be joined to the raise. The mechanism also (a) reads
every colon-introduced series on the ledger — five items on four addenda today, four of them labelled decisions
the sitting never carried (567, 586, 640 ×2) and one disposed; (b) keeps a bracketed `; ` inside its item, which
also repairs 555's element (e), truncated since CL-196 at *"(0.5 down on 10 rated"*; (c) reads a clause named
as engineering's as NOT_HIS whatever cue it carries, before the cue is read; (d) keeps the prose audit's split
and its hashed `p<hash>` ids exactly as they were, by reading the RULINGS paragraph through its own `_clauses`
and leaving `_sentences` to the prose reader.

## 4. The measurement and the simulation (station 6)

**Measured on the live ledger (D), per DECISION, against blind labels.** The CL-196 truth files were labelled
by readers that never saw either parser; the E-row set (674–746) was labelled blind by an independent reader
for this fold before the reader was changed (`artifacts/cl231_series_scope/truth_eset.json`, every quote an
exact substring of its paragraph, pinned by `tests/test_cl231_series_scope.py`). A decision is found when a
raise carries its quote's opening or the raise's own body is inside the quote; an item matching no labelled
decision is counted against the reader.

| Set | Reader | Decisions found | Items | Items matching no labelled decision |
|---|---|---|---|---|
| DEVELOPMENT 500–673 | pre-CL-231 | 67 / 87 | 60 | 5 |
| DEVELOPMENT 500–673 | shipped | **71 / 87** | 64 | 5 |
| HELD-OUT 402–499 | pre-CL-231 | 30 / 61 | 27 | 4 |
| HELD-OUT 402–499 | shipped | 30 / 61 | 27 | 4 |
| E ROW 674–746 (out of sample for both) | pre-CL-231 | 18 / 21 | 13 | 1 |
| E ROW 674–746 | shipped | **19 / 21** | 14 | 1 |

The one E-row item matching no label is 709's *"RAISED, not asked: G10's sequencing"*, which the labeller
flagged as uncertain and which both readers produce. The two E-row misses both readers share are 726 *"CL-266
needs his ruling"* and 732 *"CL-273 needs Hussain"* — a cue the reader lacks, measured below. The held-out set
has no colon series, so it moves on nothing, as it should.

**Ablations, each scored by the adoption rule.** `_clauses` with bracket-awareness: identical to `_sentences`
on 310 of the 345 live paragraphs from 402 and no labelled decision moves on the 35 where they differ.
The series rule: +4 development, +1 E row, 0 new unlabelled items on any set — KEPT. The dash as an opener:
+2 development (572's three), but +1 unlabelled item on held-out and false sub-items at 481 (*"one raised — the
trial budget ... which finding 6 says ..."*) and 533 (*"dispositions will be recorded as dated notes"*) — DROPPED;
572 is a known miss. The "needs a/his/Hussain's ruling" cue, tried for 726 and 732: +1 E row, but development
unlabelled items 5 → 13 (every *"Needs a ruling: no"* row quoted on a RULINGS line) — DROPPED; 726 and 732 are
known misses. The parallelism guard: −2 true items (567, 586), +0 — DROPPED.

**The simulation** — `scripts/mc_cl231_series_scope.py`, fixed seeds 231 and 678 plus the run day's ordinal,
2,000 worlds per seed: colon series of 2–4 items, bracketed `; ` inside items, `(a)`/`(b)` enumerations with
semicolons, dash-introduced series, negated heads, an engineering-owned tail clause, provisionals, neutral
prose and struck spans, shuffled, marked up and wrapped. **L1 is circular** — grammar and reader share an
author. Result 2026-10-15 (`artifacts/cl231_series_scope/mc_cl231_2026-10-15.json`): shipped reader 0
misroutes of 6,000; **5 of 5 plants RED** — the pre-CL-231 reader (3,376 of 6,000, and the 678 claim FAILS), a
dash opening a series (741), a bracketed `; ` splitting its item (774), the enumeration marker unseen (732),
the engineering clause read as owed (748); row claim HOLDS on L2. Two runs, byte-identical.

**The known limit, reported and not gated.** The one shape the convention gets wrong by design is Jones's
ambiguity: a trailing INDEPENDENT clause after a colon series (*"Raised for Hussain: A; the build proceeds"*)
is read as an item — 736 of 736 limit worlds. On the live ledger the shape occurs on 0 of the 5 series items
(each re-read by hand against its blind label).

**The break test found three defects in this fold's own work before it shipped, all by RUNNING the gate.**
(1) My first `_clauses` split a bracketed `; ` and only FLAGGED it, so the head was truncated and the item
after the bracket was LOST (the series reset on the flagged piece): the fix is to not split inside brackets at
all. (2) The engineering guard sat behind the cue test, so a cue-less engineering clause read SILENT and became
a series item: it now runs first. (3) A sixth plant — the marker check dropped from `_series_item` — read
GREEN: the check was dead code, because the enumeration branch precedes the series branch; it was removed from
the reader and the branch order is pinned by the `_marker` plant instead. Two further failures were the
generator's (its expected head text carried the whole sentence; `textwrap` broke on hyphens).

**CL-196's own gate** re-run on the changed reader: GREEN, 8 of 8 plants RED, row claim HOLDS
(`artifacts/cl196_ledger_raises/mc_cl196_2026-10-15.json`).

## 5. Before adopting it

* **Hindsight labels** — the E-row set was labelled by a reader that was told only the task and the owner's
  role, from the paragraphs alone, before the reader was changed; its two uncertain labels (686, 691) are scored
  as labelled. The CL-196 truth files predate this fold.
* **Reused holdout** — the CL-196 held-out set was scored once more, unchanged; the E row was CL-196's own
  pre-registered holdout and is now SPENT. The next holdout is named in §6.
* **Small N per cell** — 23 colon-series continuations on the whole ledger, 5 live items, 21 E-row decisions.
  Stated, not narrowed; the generated worlds show the rule's behaviour under shapes the ledger has not yet
  written, and prove nothing about their frequency.
* **Uncounted trials** — four designs were scored against the adoption rule (series, dash, needs-ruling cue,
  parallelism guard), one kept; the default configuration was scored before the rule was written down and the
  ablations after — recorded as such. Three reader defects and two generator defects were found by the gate.
* **Cost differences** — none; nothing on the money path reads this queue.
* **A settled ruling re-opened** — none. `ADD-678.s2`, now visible, is the decision Hussain ruled on
  2026-10-14 (*"yes recreate"*); it is disposed by an item-level note in the form CL-196 built, never re-asked
  (R2). `ADD-640.s2` (*"whether `provenance.py`'s check may ever REFUSE a series at the loader"*) is a decision
  raised on 2026-10-08 and never ruled — it now reaches the sitting for the first time, and is named in the
  hand-off. CL-105 is untouched: a provisional head opens no series.
* **A module duplicated** — none. `_clauses` is the one bracket-aware splitter in the estate
  (`tools/capability_inventory.py --check "semicolon"`: no hit).

## 6. What is left open

* **The next E row**: the 30 addenda after 746, labelled blind per decision — the only out-of-sample figure
  this design can still earn — and the count of the trailing-independent-clause shape.
* **Known misses, by name**: 572 (a dash-introduced series of three), 726 and 732 (*"needs his ruling"*), 404
  and 457 (CL-196's). Each is a different cue or shape, each measured to cost more than it gains today.
* **Kuhn's write-time grammar** stays the durable answer and stays its own act (R3).

**Agreement:** the three legs agree on the mechanism — ConText's sentence-end scope and Briscoe's colon rule
(A) are what the semicolon split broke; the measurement on our own ledger shows it (23 of 23 colon-series
continuations read SILENT before, and the rule recovers +4 and +1 labelled decisions on the development and
out-of-sample sets at no new unlabelled item); the simulation shows the reader holds the convention under
order, wrapping and noise with every plant RED. They disagree in one place, recorded: DEEPEN and ConText §5.3
warn that widened scope buys recall with precision, and Jones calls the shape ambiguous — the measured
answer on this ledger is zero false asks from the colon rule and two to three from every wider rule tried, so
the colon rule is kept and the wider ones are named as known misses.
