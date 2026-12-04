# R-CL1058 — the leg key gets one grammar: a multi-leg strategy's `sid::inst` legs reach every forward reader

Session A2, worktree wt-A2, 2026-12-04. Cluster F16-PAPER-AND-FORWARD-EVIDENCE,
row CL-1058 (logged by A1 through the door, vault 81ade8c8, door lines
58d0bd18, ledger addendum 1598). Built on base 1eb1feb7.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/testing/forward_exposure.py`
`_belongs`: *"return sid == strategy_id or sid.startswith(strategy_id + "|")"*;
`adaptive_apex/testing/asset_access.py` `leg_key`: *"multi-leg strategies key
each leg `sid::instrument`"* and *"return f"{strategy_id}::{instrument}""*.

1. Our own cached data: `data/tester/t1_state.jsonl` and `telemetry.jsonl`
   hold 0 keys with `::` and 0 with `|` (49 distinct keys each, measured
   2026-12-04, `research/cl1058_runs/store_unmoved.txt`). Latent, as logged.
2. The failing thing's own docstring: `forward_exposure`'s module docstring
   promises *"ONE POINT PER BAR, PER LEG, THEN ACROSS LEGS"* and `bar_path`
   *"Multi-leg: R-CL-26's equal-weight mean of LEG equities"* — the reader
   was built FOR multi-leg keys and reads a separator nobody writes.
   `window_restart`'s docstring names the convention it assumed:
   *"Legs (`S-BG-0238|ibkr`) follow their strategy by prefix, the convention
   `forward_exposure._belongs` and the proxy-fidelity reader use."*
3. Provenance and scope: `leg_key` came in with d580002e (addenda 163-193);
   `_belongs` with 2b56a760 (CL-08, addendum 613), later. The `|` form's one
   real use is a T2 POOL key (`stretch_reversion|ibkr`,
   `forward_registry.py`), not a state-row leg — a different object.
4. Who consumes the value: the `::` key is consumed by `t1_paper_run`
   (writes state and trades under it), `pending_carry`, `holder_restatement`,
   `l_emitter` (`split("::")[0]`), and `basket_score_record` (reads per key
   around this fault). The `|` membership is consumed by six readers:
   `forward_exposure._belongs` (→ `bar_path`, `running_score_record`,
   `g3_resolution.paper_daily_returns`, `paper_rate.restated_bar_path`),
   `window_restart._owner` and `strategies_to_restart`, `forward_intake`
   (drawdown), `paper_rate.fill_instrument`.
5. The store that records what happened: as step 1 — no multi-leg row has
   ever been written.
6. The ledger: addendum 1598 records the finding; no ruling on the key.

**Answered at step 4, by clause (a):** two owners of one key disagree on its
separator; the contradiction IS the finding. The defect claim stands, and is
WIDER than logged: six readers, not one (`strategies_to_restart`,
`forward_intake`'s drawdown and trades, `fill_instrument` were not named).

## Check what exists

`tools/capability_inventory.py --check leg_key`: one module,
`testing/asset_access.py` (the writer); `--check "leg key"`: none. A grep of
`adaptive_apex/`, `scripts/`, `tools/` for `+ "|"`, `+ "::"`, `split("|"`,
`split("::"` in strategy-membership use found the six readers above and no
existing parser of the leg key. `l_emitter`'s `split("::")[0]` is a seventh
hand-rolled reader, of the RIGHT separator; outside this claim, left alone and
named in LEFTOVERS.

## Differential

- **(1) Reader-side separator** (the row's reading): readers should read `::`.
  Fixes the symptom; leaves six hand-rolled rules that can drift again.
- **(2) Writer-side separator**: `leg_key` should write `|`. Refuted by step 4:
  four consumers and the basket route read `::`; `|` already composes other
  keys (`t1_paper_run` blocked keys `sid|inst|interval`, T2 pool keys), so a
  `|` leg would be ambiguous with them.
- **(3) No owner of the grammar** (chosen): the key is built in one place and
  parsed in six, by hand. Evidence separating (1) from (3): the six readers
  disagree among themselves on more than the separator — `forward_intake`
  interleaves raw leg equities into one drawdown, `strategies_to_restart`
  splits instead of prefix-matching. A shared reader fixes all of them; a
  separator swap fixes one dimension.

`fix_loop.py diagnose` REFUSED (*"CL-1058 is not a live row in the queue
(state absent); only the checker opens rows"*): a door-logged row is not a
checker row. Recorded here instead: klass K14, locus
`adaptive_apex/testing/forward_exposure.py`, gap as below, alt (2).

## Gap (R3)

**Missing:** one owner of the leg-key grammar, in both directions. **Today in
its absence:** for any multi-leg strategy that is not a basket hold,
R-CL-26's aggregate score is refused forever (no points), its daily returns
are empty, a window restart never reaches its legs, a changed leg restarts a
non-existent id `S::inst`, the intake row's drawdown is None and its cost and
delay read no fills, and a leg's instrument cannot be read from its key.

**What the mechanism does that the check does not require:** `leg_keys.py`
owns build AND parse (`leg_key`, `belongs`, `owner_of`, `strategy_of`,
`instrument_of`, `is_leg`); the writer delegates to it; a census test refuses
any forward reader that hand-rolls `+ "|"`, `+ "::"` or `split` on either;
the intake drawdown of a multi-leg strategy is read on R-CL-26's COMBINED path,
not an interleave (an interleave would turn "None" into a wrong number, which
is worse than the fault); and the separator guards the prefix (`S-1` never
owns `S-10::X`).

## Classification

Not money, not a venue order, not the universe or compliance, no §51/§46.3
amendment, no append-only rewrite, no external send, **no new number** in a
decision path. Inside the delegation interval: built, not parked. No ruling
is open on CL-1058 or F16's rows (`fold_claim.py claim` granted with the
ruling check).

## Pre-mortem

Assume it failed in a month. (a) A seventh reader hand-rolls a separator
outside the four files the census reads — mitigation: the census names its
files; LEFTOVERS names `l_emitter` and `loop_background`'s `base + "|"` (a
cell key, not a leg). (b) The legacy `|` read matches a non-leg key — no live
key carries `|` (0 of 49) and the separator still guards the prefix. (c) The
first real multi-leg strategy writes legs whose dates differ; `combine_legs`
already carries a leg forward, unchanged here. (d) Single-leg figures move —
measured not to: 0 of 2,401 verdicts change.

## Research (graded)

Fetched by a research leg on 2026-12-04; quotes verbatim; UNFETCHED sources
are not quoted. The principle sources measure nothing (C); the clone studies
measure the nearest thing — copies of one piece of knowledge drifting apart —
which is a NEAR-MATCH, not a measure of this defect (our six readers were
written separately and all disagreed with the writer, not copied and edited).

| Grade | Source | Verbatim | Supports | Scope |
|---|---|---|---|---|
| A | Juergens, Deissenboeck, Hummel, Wagner, "Do Code Clones Matter?", ICSE 2009, https://arxiv.org/abs/1701.05472 (read at ar5iv) | *"The study lead to the identification of 107 faults that have been confirmed by the systems' developers."*; *"Our results suggest that nearly every second unintentionally inconsistent change to a clone leads to a fault."* | copies of one piece of knowledge that fall out of step carry real faults | grade note: qualified: peer-reviewed; its follow-up shares an author, so the replication is not independent; nothing sold; faults confirmed by the systems' developers. 5 systems (3 C#, 1 Cobol, 1 Java), *"not completely representative"*; copy-paste clones, not separately written parsers |
| A | Wagner, Abdulkhaleq, Kaya, Paar, SANER 2016, https://arxiv.org/abs/1611.08005 | *"Of the type-3 clones, 17 % contain faults."*; *"We found exactly the same rate of type-3 clones as Juergens et al."* | repeats the finding at a lower rate | grade note: qualified, as above: peer-reviewed follow-up of the row above, same co-author, own replication not checked. 3 Java systems, one company; *"the numbers can vary considerably"*; a different denominator from Juergens |
| A | **Against (c):** Rahman, Bird, Devanbu, "Clones: What is that Smell?", MSR 2010, https://www.microsoft.com/en-us/research/?p=160137 (abstract only) | *"the great majority of bugs are not significantly associated with clones."*; *"clones may be less defect prone than non-cloned code."* | duplication as such is not linked to more bugs | grade note: qualified: peer-reviewed, replication not checked; nothing sold. abstract only; measures clones overall, not drifted copies, so it does not contradict the narrower claim above |
| C | Hunt & Thomas, *The Pragmatic Programmer* 20th ed., Tip 15, https://pragprog.com/tips/ | *"Every piece of knowledge must have a single, unambiguous, authoritative representation within a system."* | the key's grammar is one piece of knowledge; six hand-rolled copies are six representations | grade note: asserted principle; the authors' own press sells the book. knowledge, not code; no defect data; tip text only |
| C | Alexis King, "Parse, don't validate" (2019), https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/ | *"a parser is just a function that consumes less-structured input and produces more-structured output."*; *"Ideally, this should happen at the boundary of your system, before any of the data is acted upon."* | parse the key once into (strategy, instrument) rather than each reader splitting the string | grade note: practitioner blog, nothing sold, no measurement. written for static types; silent on legacy forms |
| UNFETCHED | Parnas 1972, CACM 15(12), DOI 10.1145/361598.361623 | not quoted | (information hiding: a module hides a format likely to change) | grade note: six copies tried: image-only PDFs or 403s. not checked |
| C | **Against (a):** Sandi Metz, "The Wrong Abstraction" (2016), https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction | *"duplication is far cheaper than the wrong abstraction"* | a shared module that grows per-caller branches costs more than duplication | grade note: anecdote; the site sells her book *99 Bottles of OOP* and courses. aimed at diverging behaviour, not a storage format two sides must agree on; here the duplicates were the wrong ones |
| C | **Against (b):** RFC 9413, Thomson & Schinazi (IAB, 2023), https://www.rfc-editor.org/rfc/rfc9413.html | §4.2 *"Tolerating unexpected input instead conceals problems, making it harder, if not impossible, to fix them later."*; §5.9 workarounds documented with *"plans for removing the workaround."* | against keeping the `\|` read: it could hide a producer wrongly emitting it | grade note: consensus-reviewed, measures nothing, nothing sold. multi-party Internet protocols; one codebase owning both sides is outside its scope |
| E | E: does one build-and-parse owner cut format-mismatch defects? | (no measurement found) | the mechanism's benefit | pre-register if the census ever fires |

Decided on: the qualified A clone studies (drifted copies of one piece of
knowledge carry faults), read as a near-match only, and the estate's own
contradiction (step 4); no figure from them enters the build. Rahman et al.
bound the claim: the build does not assert that duplication is harmful in
general, only that a format's writer and readers must share one grammar. The
C sources are not leaned on. Shaped by the contrary sources: the module holds
grammar only (no reader-specific branches, answering Metz), and the legacy `|`
read is documented with its removal condition (answering RFC 9413 §5.9): it
retires when `tests/test_forward_exposure.py` and `tests/test_window_restart.py`
stop planting `sid|leg` legs, a test edit outside this build (LEFTOVERS).

## Reconciliation

The **code** runs `::` in the writer and `|` in six readers. The **vault**
(R-CL-26, open-items CL-1058) intended per-leg rows beside an aggregate, keyed
by `leg_key`. The **research** says a format's producer and parser belong in
one module. They disagree because of an **unbuilt intent**: R-CL-26's
aggregate reader was written (CL-08) before any multi-leg row existed and
copied a pool-key convention, and nothing joined writer and reader on a real
key. Where research argues the other way (RFC 9413 against accepting
unwritten forms), the reconciled picture keeps the `|` read only because
existing passing tests plant `sid|leg` legs and removing it would change what
they prove (S1); it matches no live row.

## Measurement (own, on our stores)

Measured on this tree against the live stores, read-only
(`research/cl1058_runs/store_unmoved.txt`): 49 distinct keys in each of
`t1_state.jsonl`, `telemetry.jsonl`, `registry.jsonl`; 0 carry `::` or `|`;
over all 2,401 (key × strategy) pairs, membership verdicts that differ old vs
new: **0**; instrument-from-key readings that differ: **0**; strategy-of-key
readings that differ: **0**. Derived from data: the change moves no live
figure.

## Simulation leg

**Simulation leg (planted run):** tests/test_cl1058_leg_key_owner.py

A Monte Carlo is not owed: no figure, threshold or policy moves (drill step 13 is conditioned
on one). The store measurement above is the leg that proves nothing live
moves; the plants prove the multi-leg path is now reached.

## Break-test before adopting

- Reused holdout / hindsight labels / small N per cell / uncounted trials:
  not applicable — no statistic is fitted or chosen.
- Cost differences: `forward_intake` now reads a multi-leg strategy's fills
  (written under leg keys), so its observed cost becomes the mean over legs'
  fills instead of absent; single-leg unchanged (0 differing).
- A settled ruling it re-opens: none; R-CL-26's equal-weight aggregate is the
  rule applied, F115's basket route unchanged (its per-key read returns the
  same points).
- An existing module it duplicates: none — the grammar had no parser; the
  writer now delegates to the new module rather than keeping a second copy.

## Plants

`tests/test_cl1058_leg_key_owner.py`, 14 tests. On HEAD 1eb1feb7 readers: 7
FAILED (P1 ×2, P2, P3, P4, P5, census), 7 PASSED (grammar ×2, every twin)
— `research/cl1058_runs/plants_on_head_1eb1feb7.txt`. After the fix: 14
passed — `research/cl1058_runs/plants_after_fix.txt`. Focused set
(`tools/suite_time.py focused --run`, selector test-select-4, 42 files for
the 8 changed paths): focused: 648 collected, 648 passed; live lane: 8
collected, 8 passed (sealed, snapshot ae5153089e47) —
`research/cl1058_runs/focused_after_fix.txt`.

**Agreement:** code, vault and research agree that the leg key has one
grammar and its writer's separator is `::`; they DISAGREE only on the legacy
`|` read, which research argues against and the code keeps for passing tests
that plant it, at no live cost (0 keys). The store measurement and the plants
agree: the multi-leg path is reached and no single-leg figure moves.
