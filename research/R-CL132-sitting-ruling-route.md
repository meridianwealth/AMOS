# R-CL132 — the rulings sitting routes a fault row by what its ruling cell SAYS

*2026-10-08, session `-eb`, cluster F35-SITTING-RULING-ROUTE (fault CL-132). The ledger addendum is the
record; this note is the reasoning.*

## 1. The fault, re-verified (station 1)

`adaptive_apex/alerts/rulings.py` `_fault_log_items` read:

    if "YES" not in needs.upper() or not status.upper().startswith("OPEN"):
        continue

and then retired a row on a second regex over the evidence and why columns joined:

    re.search(r"(RESOLVED|RATIFIED|RULED|DISPOSITION)[^|]{0,120}\b(all|every|taken|–|...)", notes, re.I)

Measured 2026-10-08 on the live fault log (131 readable rows, 101 OPEN) and `MILESTONE_LEDGER.md`:

| Claim | Measured | Verdict |
|---|---|---|
| CL-43 (`no for the record; **YES** later, if ...`) is queued though not owed | queued | HOLDS |
| CL-128 (`only if the repair moves a verdict ...`) can never be surfaced | not queued, and no other place lists it | HOLDS |
| (unstated) rows the cell itself says Hussain RULED are re-asked — an R2 breach | CL-18, 32, 35, 42, 44 each carry *"Dated disposition 2026-10-03 (addendum 533): RULED ... Hussain: 'taking your recommendation on all'"* and were queued; the ledger's ratification note under addendum 533 records all five | NEW, holds |
| (unstated) the retirement regex HIDES an owed ruling | it retires exactly ONE row today, CL-59, by reading lower-case prose (*"so nothing new is ruled."*) and running on into the next column's "(a) ... (b)"; CL-59's own text says *"Ruling 2 ... remains Hussain's"* | NEW, holds — the other direction |
| (unstated) struck text is read as live | CL-77's only YES is `~~**YES** (two)~~`; the substring sees it (CL-77 escaped the queue only because the evidence regex happened to retire it) | latent |

The row's figure (*"queue() returns 40 items"*) did not reproduce: 57 at this session's start, the queue
having moved since 2026-10-07. That is the queue's own drift, not a defect claim; the mechanism holds.

Who consumes the routing (R4 step 4): the bot's sitting (`adaptive_apex/alerts/telegram.py` `RL.queue`),
the governance-interval receipt (`adaptive_apex/health/governance_interval.py`, `exclude_ticketed=False`),
`tools/fold_clusters.py`'s waves-blocked-by-rulings view, and `scripts/mc_rulings_queue.py`. None writes
anything back; all read `queue()`'s ids.

## 2. The sources (station 5)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| B | Kiyavitskaya, Zeni, Mich & Berry, *Requirements for tools for ambiguity identification and measurement in natural language requirements specifications*, Requirements Engineering 13(3) 2008, pp. 207–239 — quoted from the authors' technical-report text | a tool for a natural-language task *"must find every instance of p ... It is acceptable that the tool report false positive instances of p ... so long as the number of these false positive instances of p does not overwhelm the user"*; *"The final decision of ambiguity remains with the human users of the tools."* | **THE SOURCE THAT ARGUES THE OTHER WAY.** Read plainly it defends the broad substring net: recall first, tolerate false positives. Grade B: peer-reviewed, but replicated only within the same research programme |
| B | Berry, *Empirical evaluation of tools for hairy requirements engineering tasks*, Empirical Software Engineering 2021 — **CITED AND NOT QUOTED** (read through an index summary only) | a "hairy" task demands *high recall* over high precision | restates the first source; shapes nothing beyond it |
| B | Mavin, Wilkinson, Harwood & Novak, *Easy Approach to Requirements Syntax (EARS)*, IEEE RE'09 — **CITED AND NOT QUOTED** from the paper (the pattern forms are quoted from a secondary summary) | a requirement's class is carried by a small vocabulary of LEADING keywords in a fixed order; a conditional obligation is written *"IF <trigger>, THEN ..."* / *"WHEN <trigger>, ..."* and is not active until its trigger | names the conditional class as a class rather than a parse error; the lead-keyword convention itself is the estate's own (the F27 door), so this shapes, it does not decide. Grade B: evaluated by its originating Rolls-Royce authors |
| E | pre-registered here | over the next ten folds that touch a watched row, whether any watched trigger fired without the ruling being raised | the watch's own measure (section 6) |

**No A source exists for this question**, and none was invented. What decides is the estate's own
governing record, which is RULED, not literature: **R2** (*"Check the record for an existing disposition
before raising a ruling; if one exists, do not re-ask"*), **"A blank ruling bracket means HALT"**, and the
CLAUDE.md rule that the dated ledger entry, never a vault note, is the record of whether a decision is
ratified. The literature shapes HOW those rules are honoured, not WHETHER.

## 3. Reconciled

**The code** routed by a substring and retired by a cross-column regex. **The vault** shows what was meant:
the F27 door (`adaptive_apex/governance/fault_intake.py`) already makes the LEAD word govern a new row
(`no` or `**YES**`) and refuses a `no` cell that carries *yes* — it encoded the reader's defect as a
write-time constraint, so the door was right and the reader was stale. **The research** says recall must not
be traded for precision on a natural-language task, and that a human makes the final call.

Where they disagree, and why: KZMB's recall argument assumes the false positives are *potential* instances
for a human to discard. Here six of the seven misroutes are not potential: the record ITSELF says they are
not owed (a dated ruling Hussain gave, corroborated by the ledger; a ruling the row says is owed only
later). Asking them again is not a recall gain; it is R2 broken, at the cost of one of his decisions each.
And the substring's recall was not total either — it HID CL-59 and could not see CL-128. So the reconciled
design takes precision only where the record speaks, and keeps recall everywhere else:

* the LEAD word governs (the door's convention, one convention for writer and reader);
* struck text is not the claim;
* a `no` cell's YES clause decides — with a condition word it is CONDITIONAL, else OWED (scoped);
* a leading condition (*only if / when / once / unless / after*) is CONDITIONAL;
* in a `**YES**` cell the NEWEST disposition that speaks governs: SELF-RESOLVED keeps it asked exactly as
  before (whether provisionals enter the sitting is CL-105, Hussain's ruling, and is not taken here);
  RULED retires it — **only when it cites an addendum the ledger holds** — unless it says rulings are
  still open;
* the evidence columns retire only on a dated disposition WITHIN one column, in capitals, covering all,
  and never where it says a ruling is still his;
* anything else is UNREADABLE and **asked**, saying so (recall first; a blank bracket means HALT);
* CONDITIONAL rows are not asked but are WATCHED: `conditional_watch()`, printed at the end of
  `tools/rulings_tickets.py` — the first command a resuming session runs.

**What the mechanism does that the check does not require (R3):** the row asks only that conditionals stop
being mis-routed. The mechanism also (a) retires rows Hussain has ruled in-cell, corroborated against the
ledger rather than trusted from the vault; (b) restores CL-59, which the OLD evidence regex hid; (c) makes
conditional rulings visible to the sessions whose work can fire the trigger; (d) asks, rather than drops,
anything it cannot read.

**What was deliberately NOT changed.** The F27 door's `RULING_AMBIGUOUS` check now forbids a shape the
reader can read. Relaxing it would be changing a CHECK in the same act as a build — R3 forbids it — and the
stricter write-time convention costs nothing. Its comment still cites the substring; that is recorded in
the addendum for the door's owner, not edited here.

## 4. The measurement and the simulation (station 6)

`scripts/mc_cl132_sitting_route.py`, two legs, both run on the shipped reader and, on the same path, on
seven plants:

* **L1 generated** — 4,000 cells a seed on seeds 7, 11 and the run day's ordinal: every lead crossed with
  scoped and conditional YES clauses, struck spans carrying the word, up to three dated dispositions in
  random order (held addendum, absent addendum, still-open, self-resolved, neutral), and evidence columns
  carrying a real retirement, lower-case prose, or a "remains Hussain's" line. **This leg is circular** —
  the grammar and the reader share an author — and proves only that the reader implements its stated
  convention under order and noise.
* **L2 real** — the 101 OPEN live rows, against a truth table labelled by hand from each row's full text and
  the ledger: asked = CL-11, 14, 22, 23, 30, 34, 39, 40, 41, 45, 48, 50, 51, 52, 59, 62, 72, 74, 75, 76, 94,
  97, 105, 106; watched = CL-43, CL-128; every other OPEN row neither (its cell leads `no` with no live YES,
  or carries a ledger-corroborated ruling: CL-18, 32, 35, 42, 44).

Results, measured 2026-10-08: the shipped reader misroutes **0** on L2 and **0 of 12,000** on L1. The old
reader on L2 asks **6** wrongly (CL-18, 32, 35, 42, 43, 44) and hides **1** (CL-59). Every plant reads RED:
the old route verbatim, struck text read as live, the first disposition governing, RULED without the ledger,
an unreadable cell dropped, a leading condition read as `no`, still-open ignored. Two runs, byte-identical.

**The break test found three defects in my own reader, each before it shipped:** a lead pattern that knew
only *only if*, so *only when* read UNREADABLE (asked — the safe direction, still wrong); a still-open
pattern whose leading `\b` cannot precede `(`, so *"Rulings (b)–(e) open"* read RULED — and L1 MISSED it at
first because its still-open disposition cited no addendum and the ledger check masked the miss, which is
the reason the gate now generates still-open dispositions that cite a held addendum and carries a plant for
it; and, during the build, a backspace byte written into the ledger-check regex by a shell escape, which
sent the five RULED rows back to ASKED — the guard failing in the direction it was designed to fail.

**What the live queue does after (derived from data):** 57 items before, 52 after — six leave, one returns.

## 5. Before adopting it

* **Hindsight labels** — L2's truth was labelled after the reader was written, by the same session. Mitigated,
  not removed: two of the seven misroutes (CL-43, CL-128) were measured by the F27 session before this one
  began; the five RULED rows are corroborated by the ledger, an owner independent of this session; CL-59's
  label is its own row's words. The one judgement call is **CL-39** (*"**YES** if it is to gate"*): read as
  OWED because the lead governs and its Owner cell says *"whether station 1 gates is a ruling"* — the
  condition IS the question. Flagged here so a reader can disagree with it.
* **Small N per cell** — 101 OPEN rows, 31 carrying a YES or a condition. L1 exists for the combinations
  the live log does not hold.
* **Uncounted trials** — the reader was revised three times against the gate (the lead pattern, the
  still-open pattern, the ledger check added); all three are recorded above.
* **Cost differences** — none; nothing on the money path reads this queue.
* **A settled ruling re-opened** — none. R2 is applied, not reinterpreted; CL-105 (provisionals in the
  sitting) is left exactly as it was; the door is unchanged.
* **A module duplicated** — the door (`fault_intake.py`) validates at write time and is stricter; the reader
  reads the whole legacy log. They share a CONVENTION, stated in both, not code; unifying them would touch
  the door's check (R3, its own act).

## 6. What is left open

* The E row: whether a watched trigger ever fires unnoticed. The watch lists the trigger; it cannot know
  when engineering work makes one true. Measure over the next ten folds that touch CL-43 or CL-128.
* The door's comment cites the old substring; the door's owner may update it by the door's own route.

**Agreement:** the three legs agree on the mechanism — the record (R2, the ledger, the door's convention)
says what is owed, the measurement shows the substring broke it in both directions (6 asked wrongly, 1
hidden, 1 invisible), and the simulation shows the structural reader holds the convention under every
combination and order the grammar generates. They disagree on one thing, and it is recorded rather than
resolved: KZMB's recall-first principle would keep the broad net; the reconciliation keeps recall wherever
the record is silent or unreadable and takes precision only where the record itself speaks.
