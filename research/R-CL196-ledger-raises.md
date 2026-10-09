# R-CL196 — the rulings sitting reads a ledger RULINGS paragraph clause by clause

*2026-10-09, session `f35`, cluster F35-SITTING-RULING-ROUTE (fault CL-196). The ledger addendum is the
record; this note is the reasoning. Companion to `research/R-CL132-sitting-ruling-route.md`, which fixed the
same sitting's fault-log reader.*

## 1. The fault, re-verified (station 1)

`adaptive_apex/alerts/rulings.py` `_ledger_items` read, at HEAD `0087b0a` (`:322` and `:324`, not the
`:310` / `:312` the row cites — the file moved):

    if not re.search(r"\braised\b", line, re.I):
        continue
    if re.match(r"\s*\W*(none|no ruling|nothing)\b", line, re.I):
        continue

where `line` is `RULINGS_LINE`'s capture — **the first physical line only**. Measured on the live ledger by
running the reader's own regexes over every addendum from 500 (`LEDGER_FROM`):

| Claim | Measured | Verdict |
|---|---|---|
| 584, 589, 591, 629 are dropped by the leading-"none" test | all four | HOLDS |
| ADD-629 is absent from `rulings.queue()` | absent; queue 71 (the row's 58 predates addendum 672's reopening) | HOLDS, figure moved |
| (unstated) the word test ASKS lines that only negate it | 528 *"resolved by research, not raised"*, 531 and 534 *"neither raised"*, 574 *"None raised"* — 4 of the 12 ledger items queued | NEW, the other direction |
| (unstated) a raise wrapped onto a later physical line is never read | 589 and 591: the raise is on the paragraph's third line, so fixing the leading-"none" test ALONE would not surface them | NEW — the row's implied remedy fails its own measurement |
| (unstated) one item per addendum | 672's nine rulings are ONE item; `settled_items` keys on the id, so one ticket would retire all nine; the brief shows ~170 characters of them | NEW |
| (unstated) a second reader has the same defect | `adaptive_apex/alerts/rules.py` `ruling_raised` (the P1 RULING RAISED alert on the newest addendum) suppresses on `none` ANYWHERE in the line | NEW |

**The row's boundary with CL-105, read under R4 clause (a).** The row assigns lines "phrased as surfaced or
self-resolved" to CL-105 while naming 584, 589 and 591 — all phrased *surfaced* — as its own. CL-105's own
ruling cell scopes only **"whether and how PROVISIONALS enter the sitting"**. A decision *"surfaced for Hussain
and deliberately NOT taken"* is not a provisional; addendum 672 drew the same line when it raised the nine
owed rulings itself and left the provisionals riding CL-105. So: owed, however phrased, is this reader's;
provisional is CL-105's and is not moved in either direction (§3).

## 2. The sources (station 5)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Harkema, Dowling, Thornblade & Chapman, *ConText: an algorithm for determining negation, experiencer, and temporal status from clinical reports*, J Biomed Inform 42(5) 2009, 839–851 (PMC2757457, read from the author manuscript) | §3.1: *"the scope of a trigger term extends to the right of the trigger term and ends at a termination term or at the end of the sentence, whichever comes first"*; termination groups include *"And, and But terms"*; §4.2, extending scope *"leads to a small increase in the number of false positives ... more than offset by an increase in true negatives"* | **Decides the rule**: a negation cue scopes forward to a terminator or its sentence's end, never the paragraph. The old reader's defect is exactly an unbounded scope |
| A | Chapman, Bridewell, Hanbury, Cooper & Buchanan, *A simple algorithm for identifying negated findings and diseases in discharge summaries* (NegEx), J Biomed Inform 34(5) 2001, 301–310 — **abstract only read**; the body's scope rule is CITED AND NOT QUOTED (quoted secondhand from ConText §3.1.4) | abstract: NegEx *"limits the scope of the negation phrases"*; specificity 94.5% vs 85.3% for the baseline, sensitivity 77.8% vs 88.3% | the precedent ConText extends; shapes nothing beyond it |
| A | Wu, Miller, Masanz et al., *Negation's not solved: generalizability versus optimizability in clinical natural language processing*, PLoS ONE 9(11) 2014, e112774 — **the source arguing the other way** | rule-based NegEx F1 95.3% on its own test set, *"When used without modification on other corpora, performance fell to unacceptable levels (e.g., F1 = 62.3% on SHARP data)"*; *"an optimizable solution does not equal a generalizable solution"* | **Shapes the measurement**: cues tuned on the development addenda must be scored on HELD-OUT in-domain text never tuned on — addenda 402–499 — and the held-out figure is the one reported |
| A | Kuhn, *A Survey and Classification of Controlled Natural Languages*, Computational Linguistics 40(1) 2014, 121–170, §3.1 | imprecise languages are those whose *"automatic interpretation ... is 'AI-complete'"*; P3 languages are restricted enough *"to make automatic interpretation reliable"* | **argues the other way on design**: fix the grammar at WRITE time rather than read prose better. A classification, not an experiment — recorded as the E row, not built (§6) |
| E | pre-registered here | over the next 30 addenda written after this fold, label each RULINGS paragraph blind and score the shipped reader — the honest out-of-sample figure | §6 |

## 3. Reconciled

**The code** read a negation cue as scoping over a paragraph, read one physical line, and made one item per
addendum. **The vault and ledger** show what was meant: the module's own docstring says the sitting carries
*"the ledger's addenda whose RULINGS line raises something no later note resolves"*; addendum 672 raised nine
owed rulings *"where the sitting reads them"* precisely because it could not see 584/589/591/629; CL-105 owns
only the provisionals. **The research** says scope ends at the sentence or a terminator (A), and that rules
must be measured on held-out text from their own domain (A, Wu).

Where they disagree, and why. Kuhn's controlled-language argument says the fix belongs at write time. It is
right about the future and silent about the past: the ledger is append-only and 174 addenda from 500 already
carry free prose, so a reader is required whatever the writing convention becomes. A write-time convention
would also change what every session's addendum must say and what `tests/test_done_index.py`'s seam check
reads — a CHECK change, which R3 forbids in the same act as a build. It is the E row.

The reconciled design, in `adaptive_apex/alerts/rulings.py`:

* the WHOLE paragraph (the regex `governance_interval.py` already uses), struck text removed, cut at FILES;
* sentences split at `. ! ?` and a space **whatever follows** (the ledger starts sentences in lower case), or
  at `; `, rejoining after an abbreviation;
* a sentence is OWED when an affirmative raise cue survives once every NEGATED raise is removed — a negation
  cue (`none`, `neither`, `not`, `never`, `without`, `rather than`, ...) scopes forward to a terminator
  (`, : ; — (` or ConText's *and* / *but*) within 60 characters; `raised none` is a post-negation;
* PROVISIONAL (self-resolved, self-ruled, *for his confirm*) and NOT_HIS (engineering reading, findings,
  *owed by* a session, a restatement *as 599 records*) are not owed;
* items are the record's OWN enumeration — `(a)`, `L03.b` — never a split this reader invents; one
  unenumerated raise keeps the old id `ADD-N`, so no id ever handed out changes meaning;
* **provisionals are frozen**: a provisional sentence is routed exactly as the pre-CL-196 reader routed its
  addendum (`_legacy_routes`, kept verbatim for that purpose only);
* an owed raise naming only fault rows the fault-log reader already ASKS or WATCHES is that row's question —
  measured against `routing()`, never inferred from a word like "logged". **A CLOSED fault row does not
  carry it**: CL-115 is FIXED by addendum 629, the very act that raised R-ECON-2's still-owed consequent — a
  fault fixed is not a ruling given (a widening I wrote and reverted before it shipped);
* retirement: the old whole-addendum note forms unchanged, plus an ITEM-LEVEL dated note naming `ADD-N.label`
  (or bare `ADD-N`, the whole addendum) with a disposition in CAPITALS — RESOLVED / RULED / RATIFIED /
  CONFIRMED / NOT OWED / `CARRIED BY ADD-M...`. Capitals only: *"awaiting his confirm"* is the waiting noun.
  **Duplicates are never retired by inference**: 672's L18.c bullet cites *"addenda 616 and 638"* as basis
  while 616's open question (R-EST-9 / `AlignedForecaster`) is a different decision, so a citation rule would
  have hidden it. A session that READ both records writes the note;
* `rules.py` `ruling_raised` reads the newest addendum through the same `ledger_raises`, OWED only.

**What the mechanism does that the check does not require (R3):** the row asks that a raise after a leading
"none" reach Hussain. The mechanism also (a) stops asking the four lines that only negate the word; (b) reads
the whole paragraph; (c) splits an enumerated raise so a ticket settles one decision, not nine; (d) gives
sessions an item-level, quoted disposition form, so the queue can be cleared by the record instead of by his
taps; (e) defers to the fault log where it already asks; (f) repairs the second reader, the P1 alert.

## 4. The measurement and the simulation (station 6)

**Measured on the live ledger (D).** Blind labels by an independent reader that never saw the parser
(`artifacts/cl196_ledger_raises/truth_parse.json`, 272 paragraphs, addenda 402–673), scored at the paragraph
level — does it put an owed decision to Hussain:

| Set | Reader | Recall | Precision | False asks | Missed |
|---|---|---|---|---|---|
| DEVELOPMENT 500–673 | old | 0.229 | 0.733 | 4 | 37 |
| DEVELOPMENT 500–673 | shipped | 0.896 | 0.935 | 3 | 5 |
| HELD OUT 402–499 | old | 0.061 | 1.000 (2 hits) | 0 | 31 |
| HELD OUT 402–499 | shipped | **0.727** | **0.889** | 3 | 9 |

**The held-out figure is the honest one**, and the gap to the development set is Wu's effect measured in our
own ledger: the development cues were revised once against the development errors (prepared / left with /
OPEN and his; `without`; `owed by`; the restatement; `and (b)`), and the held-out score did not move at all
from before that revision (0.727 / 0.889 both times). The held-out set was never tuned on. Of its nine misses,
six restate register rows Hussain already owns (*"Open for Hussain, unchanged: CR-046 ..."*) — the register
reader carries those to the sitting — one is an ambiguous provisional (454), and two are phrasings the reader
cannot see (404 *"No standard supplies them"*, 457 *"a governance call with exactly two honest answers"*).

**What it does to the live queue (D).** Ledger items 12 → 48 before any disposition note. An independent
check of each against the record (`artifacts/cl196_ledger_raises/truth_disposition.json`, every disposition
quoted with its ledger line and **each quote re-read by this session at that line**): 25 owed now, 14 already
RULED, 7 SUPERSEDED, 2 put nothing to him. Asking the 14 would breach R2; the addendum records each one's
disposition in the item-level form, and the queue then carries the owed ones only.

**The simulation** — `scripts/mc_cl196_ledger_raises.py`, fixed seeds 7 and 11 plus the run day's ordinal:
L1 a generated grammar (negated leads, owed phrasings, a negated and an owed clause in one sentence across a
terminator, `(a)`/`L03.b` enumerations with an optional *and*, provisionals, engineering readings, struck
spans, random order and wrapping) and a retirement world (RULED / CARRIED BY / the waiting noun / no note).
**L1 is circular** — grammar and reader share an author. Eight plants, each replacing one shipped function,
each must read RED: the old reader verbatim; a leading none scoping the paragraph; the first line only; one
item per paragraph; the negation cue ignored; a scope that ignores its terminator; a provisional read as
owed; the waiting noun read as a disposition. Result 2026-10-09: shipped reader 0 misroutes of 9,000
generated paragraphs and 0 of 300 retirement worlds; **8 of 8 plants RED**; the row's claim holds on L2.
Two runs, byte-identical artifact (`artifacts/cl196_ledger_raises/mc_cl196_2026-10-09.json`).

**The break test found a defect in my own reader before it shipped:** `_SENTENCE` split only before a
capital, so a lower-case sentence (*"... own words. none resolved and two decisions surfaced for him"*)
merged with its neighbour and took that neighbour's cue — L1 caught it at 478 of 3,000 worlds, and it also
dropped the last element of an enumeration followed by a lower-case sentence. Fixed by splitting whatever
follows and rejoining after abbreviations; L1 then read 0. **The reverted widening** (closed fault rows
carry a raise) is recorded in §3.

## 5. Before adopting it

* **Hindsight labels** — mitigated: both truth files were written by readers that never saw this parser,
  labelled from the text alone (parse) and from the record with a quote per item (disposition), and every
  disposition quote was re-read here at its cited line. The labeller flagged its own ambiguous cases (533,
  536, 608, 612, 613, 626, 627, 635, 658, 663, 665, among others); they are scored as labelled, not re-judged.
* **Reused holdout** — the held-out set was scored before and after the one development revision and never
  tuned on; its figure did not move. After this note it is no longer unseen: the E row is the next holdout.
* **Small N per cell** — 98 held-out paragraphs, 33 with an owed decision. The recall interval is wide
  (0.558–0.849 at 95%, Wilson, derived from 24 of 33); stated, not narrowed.
* **Uncounted trials** — the cue set was revised three times: once against the development errors (listed
  in §4), once for the sentence split the gate found, and once after `tests/test_alerts.py` caught a
  regression — *"(a) which lenses are P1 — OPEN"* must raise the P1 alert. A bare `OPEN` cue was tried first
  and REJECTED on measurement (development precision 0.935 → 0.915, held-out 0.889 → 0.828, no recall gain:
  OPEN is mostly a row's STATUS, *"`HC-DQ-6` is OPEN"*); the dash form *"— OPEN"* restored both figures
  exactly. One widening was written and reverted (§3). All are recorded.
* **Cost differences** — none; nothing on the money path reads this queue.
* **A settled ruling re-opened** — none. R2 is applied (the 14 RULED items are retired by quoting the
  ruling, never re-asked); CL-105 is untouched in both directions by the freeze; X24's capacity K is
  untouched. **The classification of this act** (X24 requires it listed): inside the interval — it changes
  which already-owed decisions the existing sitting can SEE, adds no kind of item, and moves no provisional.
  The other reading — that changing what reaches his phone is HALT class 6, *"an external send"* — is
  recorded; the CL-132 fold (addendum 635) changed the same sitting's routing as an engineering act, and
  this act follows that precedent. **PROVISIONAL** until his confirm.
* **A module duplicated** — none. The paragraph regex is the one `governance_interval.py` already uses; the
  negation scope is new because no module in the estate had one (`tools/capability_inventory.py --check
  "RULINGS line"`: four modules, none scoping a cue). `governance_interval.py`'s provisional reader is left
  unchanged — it reads provisionals, which this act does not route.

## 6. What is left open

* **The E row**: label the next 30 RULINGS paragraphs blind and score the shipped reader — the only
  out-of-sample figure this design can still earn.
* **Kuhn's write-time grammar** (one `RAISED:` line per decision, an id per item) — a convention for every
  session and a change to the seam CHECK, so its own act under R3, and a proposal for the owner.
* **Known false asks the reader keeps**: none left on the live queue after the dispositions (the three that
  put nothing to him — 601, 635, 663 — are recorded NOT OWED, quoting their own lines). Known misses on held-out text: 404
  and 457's phrasings.
* **548 stays asked on purpose**: its line says de-duplicating addendum 535 *"needs the operator's call"*,
  while CL-155's row reads eng / no ruling — a contradiction between two owners is the finding (R4 (a)).

**Agreement:** the three legs agree on the mechanism — ConText's scope rule (A) is exactly what the old
reader broke, the measurement on our own ledger shows it in both directions (37 of 48 owed development
paragraphs and 31 of 33 held-out ones missed; 4 negated lines asked), and the simulation shows the shipped
reader holds the convention under order, wrapping and noise with every plant RED. They disagree on two
things, both recorded rather than resolved: Wu's generalisation warning is borne out by our own held-out
gap (0.90 development against 0.73 held-out recall), so the held-out figure is the one claimed; and Kuhn
argues the durable fix is at write time, which is the E row's companion and not this act.
