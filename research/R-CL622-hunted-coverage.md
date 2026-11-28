# R-CL622 — the rule programme's coverage counts only what the hunt runs

F142-RULE-BREADTH, row CL-622. Session A3, worktree `wt-A3`, 2026-11-11. Built under the method of ledger
addendum 411 and FIX_DRILL.md.

## 1. Route (R4), the claim with its file and quote

**The claim.** `adaptive_apex/research/rule_programme.py` `coverage` counts a family the hunt does not run:
*"designed = tuple(sorted(c.family or c.id for c in here if c.state == ADMITTED))"*. `rule_library.PAUSED` names
nr7_close from data day 2026-11-10 (*"Admitted families the creation loop does NOT hunt, from a dated data day
on"*), and coverage reads no pause.

Walked in R4's order:

1. **Our own data.** `tools/rule_programme.py coverage` on HEAD 9142f84a reads `1d equity FULL designed:
   nr7_close, opex_week, rsi2_trend`. The paused family is listed as designed. The claim survives.
2. **The failing thing's own docstring.** The module says coverage *"derives the (interval, market) table from
   that register and from who is actually hunted"*. The code reads the register only. **A contradiction between
   the docstring and the code is the finding (R4 clause a).**
3. **The provenance and its scope.** The pause is R-CL614-1 (addendum 1124), keyed on the DATA day. Coverage
   takes no date, so it cannot read a dated pause at all.
4. **Who consumes the value.** `tools/rule_programme.py` (the work list a building session reads) and
   `health/full_assurance.py` `_rule_programme` (the nightly's `RULE COVERAGE` line). Neither decides a trade.
   The CL-577 gate's I5 reads `cells[("1d", "equity")] == FULL`.
5. **The store that records what happened.** `family_scope.ScopeContext.decide` refuses nr7_close's cells from
   2026-11-10 (`tests/test_cl614_nr7_pause.py`), so the hunt is right and only the reading is wrong.
6. **The ledger.** Addendum 1124: *"Changing that moves the CL-577 gate's I5, so it went through the door"*.
   **That is false on the register as it stands, and measured so here (section 8):** daily equities hold three
   admitted rules, not two. Without nr7_close they hold opex_week and rsi2_trend, which is still the target of 2.
   The row itself repeats it: *"daily equities read FULL (opex_week and nr7_close)"* omits rsi2_trend. The CL-614
   note's section 9 skipped step 1 of R4 for its own claim: it did not run the table it reasoned about.

The defect claim survives every step. What does not survive is its stated consequence: no cell's STATE is wrong
today. The designed list and the nightly line are wrong, and the mechanism would hide owed work the first time a
pause takes a cell under target.

## 2. Differential

- **A. Coverage reads no pause** (the row's reading). Separated by: `coverage` takes no date and imports
  nothing from `rule_library`. Confirmed.
- **B. Coverage reads no HUNT STATE at all, of which the pause is one case.** An admitted family is also not
  hunted when it is missing from an owner the loop reads: `EFFECTS`, `theme_variants`, `family_scope`'s tuples,
  the admission file. `wiring_gaps` already names those, and coverage does not call it. Separated by: the
  docstring's *"who is actually hunted"* covers both, and the 2026-11-06 build created `wiring_gaps` precisely
  because rule entry is *"one decision spread over several tables"*. Today every admitted family reads *"in every
  owner"* (measured, section 8), so B has no live instance, and it is the larger gap.
- **C. The pause is in the wrong place** — it should be a register state (`PAUSED` beside `ADMITTED`).
  Rejected: the pause is keyed on a data day and read by `family_scope` on the hunt's path. A second copy in the
  register is the duplicate the checklist forbids, and two copies of one fact are R-002's shape.

**Decided: B.** Coverage counts a rule for a cell only where it is admitted there AND hunted on the day asked:
not paused on that data day, and in every owner.

## 3. Gap (R3)

**Missing:** a reading of the hunt state on the coverage path. **What the system does today in its absence:** it
lists an admitted family as a designed rule on its cells whether or not the hunt runs it, so the work list can
read a cell at target while one of its rules spends no look, and owe nothing there.

**What the mechanism does that the row's check does not require:**
- reads the wiring as well as the pause, so a family dropped from any owner leaves the count too (gap B);
- names each held family on its cell with the reason the hunt gives, and carries that reason into the owed
  work, so a short cell says WHICH rule would refill it and on what (the pause's own `reopen_when`);
- refuses a pause the hunt would not apply (a family in `PAUSED` that `family_scope` does not read the pause
  for), so the coverage and the hunt cannot disagree about one family;
- says when the hunt state was NOT read, rather than reading admitted as hunted in silence.

## 4. Classification

Not a delegation-interval class. No money, no venue order, no universe or compliance change, no §51 or §46.3
amendment, no append-only rewrite, no external send. **No new number in a decision path:** coverage is a work
list and the nightly line *"A line and no receipt"*; nothing gates on it (`rule_programme`'s docstring: *"No bar
here gates a strategy"*). The target of 2 is unchanged. The CL-577 gate's I5 is not edited (R3), and reads the
same verdict (section 8).

## 5. Pre-mortem

Assume this failed in a month. Why?

- **The coverage says held while the hunt runs it.** A pause written for a non-programme family (rsi2_trend,
  intraday_momentum) is not read by `family_scope`, which applies `pause_reason` only to `PROGRAMME_FAMILIES`.
  Guard: `hunt_holds` refuses that pause by name, and a test pins it.
- **The nightly date is not the data day.** The nightly passes its run day; the creation loop's data day lags
  it by at most one bar. On the pause's first day the line could read one day early. Accepted and stated: the
  line is a work list, and the pause's own `from` is the record.
- **A caller forgets the hunt state.** `coverage(prog)` without holds keeps the admitted fold for the gate that
  calls it that way, and `summary_line` then says the hunt state was not read.
- **Wiring is slow or fails in the nightly.** Measured 0.36 s for all five families. A failure is caught by
  the nightly's `guarded` wrapper and named.

## 6. Research, graded

| Source | Grade | What it says, and what it bears on |
|---|---|---|
| Grinold (1989) *The Fundamental Law of Active Management*, JPM; Grinold & Kahn (1999), *Active Portfolio Management* | **A** (peer-reviewed, the basis of a replicated literature) | Breadth is the number of independent bets actually taken. A rule that takes no bet adds nothing to breadth. |
| Clarke, de Silva & Thorley (2002), *Portfolio Constraints and the Fundamental Law*, FAJ 58(5) | **A** (peer-reviewed; extended by the same authors 2006, JOIM, and applied 2005, FAJ) | *"The transfer coefficient turns out to be a simple scaling factor in the generalized fundamental law"*: a forecast counts only to the degree it reaches positions. A paused rule has a transfer of zero; counting it is counting a forecast that never reaches a position. |
| Michaud, Esch & Michaud (2020), *Estimation Error and the Fundamental Law: Is Quant Fundamentally Flawed?*, J. Investing | **B** — New Frontier Advisors sells resampled-efficiency optimisation, which the paper's conclusion favours. A published reply disputes its setup. | **Argues the other way:** a count of bets is an unreliable measure of breadth under estimation error. Bears on this build as a limit: a coverage COUNT is a work list and never a breadth measurement, so it must stay ungraded and ungating, as the module already rules. It does not argue for counting an unhunted rule. |
| Rahman, Querel, Rigby & Adams (2016), *Feature toggles: practitioner practices and a case study*, MSR '16 | **A** (peer-reviewed; the dead-toggle finding repeated by later MSR studies on Chromium, 2023) | A switched-off feature whose inventory still reads it as live is a known, measured form of technical debt. The register keeping an ADMITTED state while the hunt pauses it is exactly that shape, so the reader must show the switch. |
| E | — | Whether a held rule should count as a fraction of a designed rule. Not pre-registered: no source gives a fraction, and A says zero. |

**Decided on A:** count only what reaches the hunt. **B shapes:** the count stays a list, never a score.

## 7. Pre-registration (fixed before the first run)

The gate is `scripts/mc_cl622_hunted_coverage.py`. Every invariant is an exact logical identity, so there is no
noise to test materiality against; a single counter-example is a RED.

- **I1 HELD NEVER COUNTED.** Over seeded random registers, pauses, wiring gaps and as-of days: on every cell,
  `designed` equals the admitted families on that cell less the held ones, and the cell reads FULL only when that
  count reaches the target.
- **I2 TWIN, NOTHING HELD.** With an empty holds map, every cell (state and every list) equals the pre-fix fold,
  a frozen copy of the HEAD 9142f84a formula inside the gate.
- **I3 THE DATA DAY.** A pause dated after the as-of day holds nothing; on or after, it holds the family.
- **I4 THE ROUTE IS OWED.** A cell short of target with a held family names that family and its reason in its
  owed line.
- **I5 THE SHIPPED REGISTER.** As of 2026-11-10: nr7_close held on daily equities with R-CL614-1's reason,
  designed reads `opex_week, rsi2_trend`, the state reads FULL. As of 2026-11-06: nr7_close counts, as before.
  Every admitted family is wired.
- **I6 PAUSE AND HUNT AGREE.** Every `PAUSED` family is one `family_scope` reads the pause for, and
  `hunt_holds` refuses a planted pause on a family it does not.
- **I7 DETERMINISM.** Two runs of I1 to I6 on one seed give one digest.

Plants, each through the one `run` path: `count_held` (holds ignored by the fold: I1 and I5 RED), `clock` (a
pause applied on any date: I3 RED), `silent` (the held reason dropped from owed: I4 RED), `stray_pause` (a pause
on a non-programme family accepted: I6 RED). Twin: `no_holds` must read GREEN on I2. Seeds: fixed 20261111 and
622; fresh, the run day. Worlds: 400 registers a seed.

**Decision rule.** Adopt only if every invariant reads GREEN on both fixed seeds and the fresh one, every plant
reads RED on its named invariant, and the CL-577 gate reads GREEN unchanged afterwards.

## 8. Result (2026-11-11, after the pre-registration was committed at 6ccff80d)

Measured on this tree, the gate `scripts/mc_cl622_hunted_coverage.py`, records under
`artifacts/mc_cl622_hunted_coverage/`, build commit 0d095cbd:

- **GREEN 7 of 7** on seeds 20261111 (digest e53cc9e9f777) and 622 (b641e2e24c06). The fresh seed is the run day,
  20261111, which is also the first fixed seed today. Run again through `tools/worktree.py gate --commit 0d095cbd`
  with the live cache: GREEN 7 of 7, the same digest.
- **I1:** 400 worlds a seed, 0 counter-examples. **I3:** 400 draws, 0. **I4:** 1,272 held families on short cells,
  every one named with its reason in its owed line.
- **I5, the shipped register:** as of 2026-11-10 daily equities read designed `opex_week, rsi2_trend`, held
  `nr7_close` with R-CL614-1's reason, state FULL; as of 2026-11-06 nr7_close counts; every admitted family is in
  every owner.
- **Plants:** `count_held` RED on I1 (1,535 counter-examples), I4 and I5; `clock` RED on I3 (194) and I5;
  `silent` RED on I4 (1,272) and I5; `stray_pause` RED on I6. **Twin** `no_holds` GREEN, 6 of 6.
- **The CL-577 gate, unedited, at 0d095cbd with the live cache:** GREEN 8 of 8 (digest b10e5eac5612). Its I5
  still reads daily equities FULL, as section 1 predicted. Run from the bare worktree it reads RED on I1 (0 bars
  checked) and I4 (the range input's listing record); both are the worktree lacking the cache, not this change.
- **Tests:** `tests/test_cl622_hunted_coverage.py` 10 collected, 10 passed; at HEAD 9142f84a nine failed and the
  one twin passed.

**The tool's reading today** (`tools/rule_programme.py coverage`): *"1 cells at the target of 2, 2 thin, 6
empty, 6 closed with a reason; owed: 0 bench, 8 research; hunted as of 2026-11-11, 1 held (nr7_close)"*. No
cell's state moved; the designed list and the line did.

## 9. Break test, before adopting

- **Reused holdout.** None read. The gate reads registers and pauses, never a return.
- **Hindsight labels.** The invariants and plants were committed before the first run (6ccff80d). Nothing was
  tuned after.
- **Small N per cell.** Not a statistical claim: every invariant is an identity, checked on 400 seeded worlds a
  seed and on the shipped register, so one counter-example is enough to refuse.
- **Uncounted trials.** No look is taken on any cell. Coverage spends nothing.
- **Cost differences.** None. No figure here is priced.
- **A settled ruling it re-opens.** R-CL614-1 (the pause) is read, not changed: its owner stays
  `rule_library.PAUSED` and deleting the entry still reverts it, now in the coverage too. R-CL577-1 makes a
  rule's entry engineering's; this changes what the work list counts, not what enters. The target of 2 and its
  basis are unchanged. `config/family_admissions.yaml`'s *"removal from EFFECTS is a governance act"* is not
  touched: an unwired family is reported held, never removed.
- **An existing module it duplicates.** `tools/capability_inventory.py --check hunted` names 18 modules; none
  folds admitted rules by cell. The pause is read through `pause_reason` and the wiring through `wiring_gaps`,
  both existing; no second copy of either fact was written. **What broke on the break test, and was fixed:** the
  first design read the pause for every admitted family, but `family_scope` applies the pause to
  `PROGRAMME_FAMILIES` only, so a pause on rsi2_trend would have read held in the coverage while the hunt kept
  running it. `hunt_holds` now refuses that pause (I6).
- **Found while break-testing, outside this diff: CL-662.** `tools/breadth.py`'s hunted book (EFFECTS less the
  theme plan) reads no pause either: `tools/breadth.py coverage` lists nr7_close among momentum's running families.
  Its third reader writes R5's write-once yearly record, where a family leaving can read as a never-fall FALL, so
  it is logged into this cluster with that one question marked for a ruling, not built here.

## 10. Reconciliation: code, vault, research

- **Code** ran the admitted fold while its own docstring promised *"who is actually hunted"*. It now does what
  its docstring says.
- **Vault.** The CL-622 row and addendum 1124 said the fix would move the CL-577 gate's I5. They were wrong for
  a stale reason: they reasoned about a two-rule cell and never printed the table, which held three. **The cause
  was step 1 of R4 skipped** (our own data before reasoning), recorded so the next row is held to it.
- **Research** (A): breadth is the bets actually taken, and a forecast counts only as far as it reaches
  positions. That is what the code now counts. The B source's caution (counts are a poor breadth measure) agrees
  with the module's own rule that the table is a work list and never a score, and asks for nothing more.

## 11. The three legs

**Agreement:** the research (Grinold; Clarke, de Silva and Thorley: an untaken bet adds nothing), our measurement
(nr7_close is refused on every cell by the scope from 2026-11-10, and the table listed it as designed) and the
code's own docstring agree that a paused rule must not count. They DISAGREE in one place: the vault row predicted a
cell-state change, and the measurement shows none today, because rsi2_trend fills the cell. The disagreement is
the row's arithmetic, not the mechanism.

## 12. Rulings

None asked and none self-resolved in this build: what the work list counts is engineering's under R-CL577-1. CL-662
carries one question for Hussain (whether a hunt pause takes a family out of R5's yearly breadth record), marked
on its own row.

## 13. The graded sources in the R24 reader's form

Section 6's table, unchanged in content, with the grade in the first column, which is the form `tools/r24_conformance.py` reads. Section 6 stays as pre-registered at 6ccff80d.

| Grade | Source | What it says, and what it bears on |
|---|---|---|
| A | Grinold (1989) *The Fundamental Law of Active Management*, JPM; Grinold & Kahn (1999), *Active Portfolio Management* (peer-reviewed, the basis of a replicated literature) | Breadth is the number of independent bets actually taken. A rule that takes no bet adds nothing to breadth. |
| A | Clarke, de Silva & Thorley (2002), *Portfolio Constraints and the Fundamental Law*, FAJ 58(5) (peer-reviewed; extended by the same authors 2006, JOIM, and applied 2005, FAJ) | *"The transfer coefficient turns out to be a simple scaling factor in the generalized fundamental law"*: a forecast counts only to the degree it reaches positions. A paused rule has a transfer of zero; counting it is counting a forecast that never reaches a position. |
| B | Michaud, Esch & Michaud (2020), *Estimation Error and the Fundamental Law: Is Quant Fundamentally Flawed?*, J. Investing (New Frontier Advisors sells resampled-efficiency optimisation, which the paper's conclusion favours. A published reply disputes its setup.) | **Argues the other way:** a count of bets is an unreliable measure of breadth under estimation error. Bears on this build as a limit: a coverage COUNT is a work list and never a breadth measurement, so it must stay ungraded and ungating, as the module already rules. It does not argue for counting an unhunted rule. |
| A | Rahman, Querel, Rigby & Adams (2016), *Feature toggles: practitioner practices and a case study*, MSR '16 (peer-reviewed; the dead-toggle finding repeated by later MSR studies on Chromium, 2023) | A switched-off feature whose inventory still reads it as live is a known, measured form of technical debt. The register keeping an ADMITTED state while the hunt pauses it is exactly that shape, so the reader must show the switch. |
| E | — | Whether a held rule should count as a fraction of a designed rule. Not pre-registered: no source gives a fraction, and A says zero. |
