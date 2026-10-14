# R-CL242 — the rulings sitting's reach, the config-value lens, and the haircut's stale reason

F25 `GOV-CITED-RULINGS`, folded 2026-10-14 by session prod-2f. The rows are CL-242's engineering half
(its ruling was taken 2026-10-14) and register row L26's open items (b) and (c). Item (a) is a money-path
value and Hussain's; §5 is the evidence put beside it, not a decision.

**Provenance of the build.** A session (prod-f2) began this fold and died in the 2026-10-14 crash with its
work uncommitted. On Hussain's instruction, relayed by a peer and confirmed in this session, that residue was
snapshotted to the session scratchpad, the six files were written back to HEAD content, and the build was
redone from the row and HEAD. The residue was read as a list of ideas to re-derive and break-test, and two
of its choices did not survive (§3).

## 1. The gaps, named before the build (R3)

1. **A note's own RULINGS paragraph was never read.** `adaptive_apex/alerts/rulings.py` `rulings_paragraph`
   returns the first match only. A dated note filed under a closed addendum carries its own RULINGS line,
   so any decision raised there reached no queue. Today the system drops it silently.
2. **A note's LOCATION was read as its DISPOSITION.** `_retired_by_note` retired every raise in addendum N
   when any line said "note ... addendum N ... ratified|confirm|taken". Addendum 665 is where the sitting
   files its notes, so "Dated note 2026-10-14, under addendum 665 (the rulings sitting) — CL-242 RULED"
   retired every raise 665 still owed. Measured over addenda 500 on: the rule retired exactly three blocks,
   580, 665 and 700.
3. **A decision owed only in prose reached nothing.** 665's body says the 25 bps floor "is owed a ruling",
   686's that "the floor's own ruling stays owed", and neither RULINGS line raises it. That is the second
   harm on CL-242's row and CL-105's shape. Four fault rows were also folded or fixed while their "Needs a
   ruling" cell still reads owed, and the sitting asks OPEN rows only.
4. **L26 (c): the value lens never saw config.** `adaptive_apex/health/cited_values.py` reads `.py`
   UPPERCASE constants; both economics-gate numbers are `config/system.yaml` keys, so they had no pair at all.
5. **L26 (b): the haircut's reason was false.** `adaptive_apex/runtime/economics.py` justified 0.5 by "KC4
   IS NOT BUILT" and called R-ECON-2 "PENDING_TRIGGER". Both claims were already false, and the docstring
   also carried a strike that opened and never closed.

## 2. Graded sources

| Grade | Source | What it supports |
|---|---|---|
| A | Bennett & Carbonell, "Detecting Action-Items in E-mail", SIGIR 2005 (and the workshop version, table 6) | sentence-level action-item detection reaches F1 0.52-0.67; the authors note that highlighting a wrong sentence "hurts the user's trust" |
| A | Cohen, Carvalho & Mitchell, "Learning to Classify Email into Speech Acts", EMNLP 2004 | the best request/commit classes reach precision above 80% at recall above 50%; replicates the range above on another corpus |
| A | van der Sijs, Aarts, Vulto & Berg, JAMIA 13(2) 2006, review of 17 studies | decision-support alerts are overridden in 49-96% of cases; low specificity is a named error-producing condition |
| A | Rosenbloom et al., "Data from clinical notes: a perspective on the tension between structure and flexible documentation", JAMIA 18(2) 2011 — **argues the other way** | structured fields alone lose what writers put in prose; recommends post-hoc text processing BESIDE structure |
| A | McLean & Pontiff, "Does Academic Research Destroy Stock Return Predictability?", JF 2016 | over 97 predictors, returns are 26% lower out of sample and 58% lower after publication |
| A | Suhonen, Lennkh & Perez, "Quantifying Backtest Overfitting in Alternative Beta Strategies", JPM 2017 | over 215 bank strategies, a median 73% Sharpe deterioration from backtest to live, at least 50% in every asset class |
| A | Harvey & Liu, "Backtesting", JPM 2015 | the haircut is an OUTPUT of a multiple-testing correction, not a constant; above 50% below a Sharpe of about 0.4 |
| A | Jensen, Kelly & Pedersen, "Is There a Replication Crisis in Finance?", JF 2023 — **argues the other way** | most factors replicate out of sample in 93 countries, so the multiple-testing critique is overstated |
| B | Wiecki, Campbell, Lent & Stauth, "All that Glitters Is Not Gold", 2016, self-published by Quantopian, which sold the platform the strategies ran on | backtest Sharpe predicts out-of-sample Sharpe with R² below 0.025 over 888 algorithms |

**What decided, and what shaped.** Decided on A. The prose-detection papers set the precision a prose reader
can claim, and van der Sijs sets what an imprecise item costs a decision-maker. Together they rule out
putting a prose reading into Hussain's queue. Rosenbloom rules out the opposite choice, reading structure
alone, which is exactly the defect CL-242 recorded. The reconciled design keeps both: structure is the
record, and prose is an audit a session routes into it. The B source agrees with the A sources on direction
and shapes nothing.

## 3. The mechanism, and what the crash residue got wrong

* `rulings_paragraphs` reads every RULINGS paragraph. A note's OWED raises become `ADD-N.rK`, with
  `ADD-N.rK.<label>` for an enumerated element. Provisionals in a note are not read: none ever was, and
  routing them now would decide CL-105 by this act.
* `_retired_by_note` no longer matches "under addendum N". This is a strike of a form the docstring itself
  named, and it is struck in place. 580's and 700's notes did settle them, so they now carry the item-level
  disposition `_item_retired` already reads.
* **Residue defect 1, found by measuring the queue against HEAD's reader:** a note that only RESTATES its
  own addendum's raises ("addendum 612's two raised items stand"; 609's "unchanged and still his") became a
  second item for one decision. `_restates_own` carries it by ADD-N.
* A note item is retired by its own id anywhere, or by a bare `ADD-N` disposition written AFTER it. A bare
  form written before a note cannot have settled what the note raised later.
* `prose_audit` and `closed_row_audit` are SESSION lists printed by `tools/rulings_tickets.py`, and never
  queue items (§2).
* **Residue defect 2, found by reading the live audit by hand:** the grammar read "No blank bracket was
  encountered" and a narrative "put it to him as a BLANK BRACKET" as owed, and it read a quoted RULINGS line
  that spans a sentence end as prose. Negation now covers "blank bracket", the bracket cue needs its state
  form ("is a BLANK BRACKET"), and quotations are stripped before the sentence split. On the live ledger:
  33 hits before the fixes, 5 of them false; 28 after, all 28 genuine statements that a ruling is owed.
* `rules.ruling_raised` alerts on every paragraph of the newest block that owes something. The first
  paragraph keeps its original key and each later note gets its own, so a note's raise is never swallowed as
  a repeat.
* **Not in the row's scope, measured and done because it is in this file:** `_retired_by_note` ran one
  full-ledger regex scan per addendum, 99% of the queue's time. All three of its patterns are line-local and
  name the number, so searching only the lines that hold it is the same search. The queue is identical
  (pinned against the full search for every addendum from 500) and builds in 1.8 s instead of 56 s.

**Config lens (L26 (c)).** `yaml_pairs_in` reads block-mapping numeric scalars through one classifier,
`_classify`, shared with `.py` constants. A register ruling with a `trigger_condition` reads **CONDITIONAL**,
never AGREE, and backs no sibling citation. Measured against HEAD's lens on the live tree: 117 pairs before,
125 after, no pair lost or changed, and 8 new config pairs. R-ECON-1 and R-ECON-2 had no pair before.
**Residue defect 3:** the residue's lens read the haircut's R-ECON-2 pair as **AGREE**. That certifies 0.5
against a ruling whose trigger measured TRUE on 2026-10-07 and which therefore now says 0.75. A value lens
cannot evaluate a trigger, and must say so rather than agree.

## 4. Measured on this tree

* Queue against HEAD's reader on the live ledger: no item lost. The gains are ADD-580, ADD-588.r2, ADD-665
  and ADD-700, each adjudicated by reading the record. 665 is CL-242's own target. 588.r2 is 588's REAL
  RULINGS line: a prose "Rulings." line earlier in the block was matched as its first paragraph, a quirk
  measured here and left. 580 and 700 were settled ("you do it"; "okay yes for both then") and receive
  item-level dispositions in this fold's addendum.
* Prose audit on the live ledger: precision 28 of 28 after the fixes. Recall cannot be measured without a
  blind labelling of every body sentence, which was not done. It is stated as unmeasured, never as high.
* Closed-row audit: CL-91, CL-174, CL-189, CL-252.
* Config lens: 8 new pairs. R-ECON-1 reads SILENT on 2.0 and 25.0, because its ratified text holds no numeral
  by design (`tests/test_cl115_cited_rulings.py`). R-ECON-2 reads CONDITIONAL on 0.5. Nothing in config reads
  UNBACKED.
* **Call arguments**, the row's other named carrier, are not read. Neither economics ruling's number is
  passed as a literal argument anywhere: `EconomicsEngine` takes its defaults from its signature and from
  `config/system.yaml`. What re-opens it: a ruled number passed as a literal keyword argument.

## 5. L26 (a): the evidence beside the haircut, Hussain's to act on

R-ECON-2 is ratified ("adopt your recommendation", note under 619). Its trigger is TRUE: KC4 is a conjunct
of `final_pass` (`scripts/loop_background.py`), and intake halts without it
(`adaptive_apex/testing/intake.py`). Its consequent, 0.75, is unapplied. Moving a money-path value is HALT
class and was not done here. The reconciled reading of the three sources:

* **Code:** the haircut multiplies the edge, so 0.75 credits a backtest with 75% of its edge, a LOOSER gate.
* **Vault and ledger:** R-ECON-2's own text gives its reason as "the haircut is still doing KC4's job of
  guarding against lucky backtests". Addendum 629 already showed, from Harvey & Liu's published code, that a
  flat scalar cannot do that job.
* **Research:** the grade-A measurements of realised against backtested performance point BELOW 0.5, not to
  0.75: a 26% out-of-sample loss before publication decay (McLean & Pontiff) and a 73% median live Sharpe
  loss over bank strategies (Suhonen et al.). A selection correction such as KC4 addresses only the first
  part, data mining. It does not address decay, crowding or execution cost, which are what the haircut's
  name, edge realisation, describes. Jensen, Kelly & Pedersen argue that factors replicate. Replication is
  about whether the sign survives, not whether 75% of the magnitude does, so the paper does not support 0.75.

**So the trigger fired on its stated condition, but the condition's stated reason does not support the
consequent.** That is a reason to put the value back to him, not to apply it, and nothing here applies it.
`tests/test_cl115_cited_rulings.py` still pins 0.5 as the deliberate, recorded non-conformance.

## 6. Simulation

`scripts/mc_cl242_sitting_reach.py` runs four legs (generated ledgers, generated prose, the real ledger and
config worlds) over three seeds (7, 11 and the run date's ordinal), 400 worlds per seed per generated leg.
Record `artifacts/cl242_sitting_reach/mc_cl242_2026-10-14.json`: **GREEN**. The shipped code misroutes 0 of
1,200 ledgers, misreads 0 of 1,200 prose worlds, misclassifies 0 of 1,200 config worlds, and passes 6 of 6
live checks. All 10 plants read RED, each on its own leg: first paragraph only 623 ledgers; filed-under
retires 329 plus two live checks; restatement asked again 711; bare disposition retires a later note 66;
prose in the queue 824; per-sentence quotes 166 prose worlds; negation ignored 163; prefilter on "addendum
N" alone 407 plus the live equivalence; conditional read as stating 949 config worlds plus the live haircut
check; YAML reader absent 1,200 plus two live checks. The gate's own first run found a defect in the gate:
its `.py` twin was built by deleting YAML lines, which merged a deleted row's comment into the next key's
block (40 of 120 worlds). The twin is now built from the key rows. The generated legs are CIRCULAR: their grammar and the readers share an
author, so they prove the readers keep their stated convention under order and noise, nothing more. The
real leg carries the claims.

**Agreement:** the three legs agree on the mechanism. The literature says a prose reading belongs with the
session and structure belongs in the queue. The live ledger shows the record's owed rulings sat in exactly
those two places, unread. The simulation shows each fix carried by its plant going RED. They disagree on one
thing, stated rather than smoothed over: the prose grammar's recall is unmeasured on real text, so an empty
audit list means none FOUND, not none OWED.
