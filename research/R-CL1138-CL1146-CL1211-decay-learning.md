# R-CL1138 / R-CL1146 / R-CL1211 — the forward decay circuit back to creation and the fabric

Session A9, worktree wt-A9, 2026-12-11. Cluster F17-CREATION-FEEDBACK-CIRCUIT, dispatched from
batch B-2026-12-11b (Hussain, 2026-12-11: "yes"). Base 976394e1. All three rows are `eng`, ruling
`no` in `05-build/open-items.md` (vault lines 1733, 1741, 1806).

The three rows are one circuit: the forward judge FILES a decay lesson (CL-1146), the fabric
READS it as a decay flag and must also read it CLOSE (CL-1211), and creation's g5 READS the
class's decay lessons as a fade rate (CL-1138). Each reader read a field the estate's writers do
not write.

## 1. Route (R4)

- **CL-1138.** Claim: g5's fade rate can never become a number. FILE
  `adaptive_apex/research/held_book.py` (HEAD 976394e1, `fade_rate_for`), QUOTE:
  `and str(r.get("edge_class") or r.get("family") or "") == edge_class]` and
  `resolved = [r for r in mine if r.get("resolved")]`. Step 2 (its own docstring) promises "the
  absence is now a measured fact that flips to a number the day a decay lesson resolves". Step 4
  (who consumes): `scripts/loop_background.py` `fade_rate_for(family, _lessons())` puts the
  reason on `G5Annotation.note` for every judged cell. Step 5 (the store): the writers
  (`research/decay_monitor.py` `run_monitor`, `testing/forward_judge.py` the RETIRED- row) write
  lesson_id, kind, date, source, strategy_id, cause, statement, response_route, router_route,
  resolved: no `family`, no `edge_class`, and `resolved` False. **Answered at step 5: the claim
  stands.** The row's further sentence (a T-R14 lesson is excluded by the cause filter) is NOT a
  defect: a T-R14 / refused-mean retirement lesson is the OUTCOME the rate measures
  (IMPLEMENTED), not a candidate; counting it would count a fade twice. Kept, now named
  `FADE_CAUSES`.
- **CL-1146.** Claim: the refused-mean ABSENT retirement files no decay lesson. FILE
  `adaptive_apex/testing/forward_judge.py` (HEAD), QUOTE: `if e["event"] == "retire" and \` /
  `"running_score_floor" in e["channels_fired"]:`. Step 6 (the ledger): addendum 662 "the judge
  files a `ROUTE_DECAY` lesson only on an ABSENT-check retirement"; addendum 678 added the
  refused-mean ABSENT retirement and says nothing of lessons. **R4 clause (a): two owners
  (662's rule, the code's channel test) disagree for the second path; that is the finding.**
- **CL-1211.** Claim: a fabric decay flag can never clear. FILE
  `adaptive_apex/prospecting/boundary_learning.py` (HEAD), QUOTE:
  `if l.get("resolved") or str(l.get("response_route", "")) != ROUTE_DECAY:`. Step 2: the flags
  file's basis says "cleared when the lesson resolves". Step 4/5: `forward_judge.
  _lessons_by_strategy` docstring, "A lesson closes in EITHER of two stores ... Reading one and
  not the other would hold a demotion open". No writer sets a lesson row's `resolved` true.
  **Claim stands.** The A5 R12 note under the row (the RAISE side is by design, CL-162) is
  respected: the route filter is not widened to T-R14.

## 2. Measured on our stores (derived from data, live tree, read only, 2026-12-11)

`data/forward/lessons.jsonl` 1,519 rows; `data/forward/lesson_resolutions.jsonl` 634 rows
(425 data_revision, 209 intake_mismatch; no resolution field, rule closures); 1 RESOLUTION event
row (LESSON-PLACEHOLDER-0001, REJECTED). Decay-candidate lessons (`FADE_CAUSES`): 122, of which
121 REAL on 4 strategies, each a different family through the tester registry's `family`
(S-BG-12567 ma_crossover 36, S-BG-10385 breakout 32, S-BG-11265 rsi_reversion 29, S-BG-10924
macd 24) and 1 PLACEHOLDER (S064, no registry row). 0 closed in either store. Registry: 47 live
rows; the registry's family vocabulary is the creation loop's (`ma_crossover`, `breakout`,
`rsi_reversion`, `macd` occur in both). `data/prospecting/decay_flags.json`: 0 flags.

HEAD vs build on these stores (`research/cl1138_live_measure.txt`): HEAD reads "0 decay
lesson(s)" for all four families; the build reads 36 / 32 / 29 / 24 lessons on 1 condition each,
rate None ("0 resolved"). `decayed_instruments` is `{}` under both (no ROUTE_DECAY lesson open).

## 3. Differential

- **CL-1138.** (G1) the join field is missing from the writers (fix the writers to stamp
  `family`); (G2) the reader joins on a field the writers never had (fix the reader to join
  through the registry). Separating evidence: 121 rows already exist with no family and the
  ledger is append-only, so G1 alone leaves every past lesson unjoined; the registry carries
  `family` for every live strategy today. G2 is the gap; G1 would be a second source of the
  same fact. Also (G3) the reader reads `resolved` on the row, which no writer updates: the
  same defect as CL-1211, one fold for both. (G4) the unit: CL-1240 measured 113 ids for 4
  score-fell conditions, so a rate over ids weighs a condition by its filing days.
- **CL-1146.** (G1) the filing condition names one of two confirmed-ABSENT channels; (G2) the
  refused-mean path is not confirmed decay and correctly files nothing. Separating evidence:
  `stopout_breached` breaches only on `needs_edge` AND `refusal_edge.state == ABSENT`, the same
  fresh-data edge check T-R14 asks; CL-162 defines decay as "confirmed ABSENT". G1.
- **CL-1211.** (G1) the reader ignores both closing stores; (G2) the writers should update the
  row. G2 is barred: the lessons ledger is append-only ("Nothing may write into that ledger",
  `lesson_resolution.py` docstring). G1.

## 4. Gap (R3)

Missing: ONE closure fold for the lessons ledger that every reader of a lesson's open/closed
state uses, a class join for g5 that uses the record that carries the class, and the decay
lesson on the second confirmed-ABSENT path. What the system does today in their absence: g5
writes a false "0 decay lesson(s)" on every verdict; a refused-mean ABSENT retirement teaches the
fabric nothing; a fabric flag raised once would zero an instrument's odds weight for ever.

What the mechanism does that the checks do not require: `lesson_resolution.fold_closures` is now
the one copy of the two-store rule, and `forward_judge._lessons_by_strategy` and
`_fold_lessons_rows` read through it (no second copy left to drift); g5 counts CONDITIONS, so
its rate is right whether or not CL-1240 is fixed; `is_confirmed_absent_retirement` names the
rule (both paths, and what is NOT decay: a measured-limit breach, a bound re-judge) as a
predicate any later reader can use.

## 5. Classification

Engineering. No money, venue order, universe or compliance change; no §51/§46.3 amendment; no
append-only rewrite (the lessons ledger is only appended, by the existing writer); no external
send; no NEW NUMBER in a decision path. g5 is annotation only (`research/judge.py`
`G5Annotation`: "No haircut — annotation only"). The fabric's flag clearing executes the ruled
basis "cleared when the lesson resolves" (R-CL-26, addendum 168). The new lesson is the ruled
response of addendum 662 applied to the path 678 added.

## 6. Pre-mortem: assume it failed in a month. Why?

1. A rule closure (`lesson_resolutions.jsonl`) is read as a non-fade, and a later rule for
   score-fell closes a condition that was in fact retired. Guard: IMPLEMENTED in any lesson of
   the condition wins over a later closure (implemented, not merely resolved).
2. The refused-mean lesson double-counts with a T-R14 retirement on the same strategy. Guard:
   retirement is terminal and `fold_stages` writes one retire per strategy; the lesson id is
   `RETIRED-<event_id>`, one per event.
3. A strategy leaves the registry (void), its lessons stop joining, and g5's count falls. That
   is CL-395's rule (a void id is not evidence), read through `forward_registry.live_rows`.
4. A family renamed between creation and registry splits a class. Measured today: the
   vocabularies coincide for every family with lessons.
5. Someone widens `decayed_instruments` to T-R14 lessons. Pinned by the CL-1211 twin.

## 7. Research, graded

| Grade | Source | Finding | Scope here |
|---|---|---|---|
| A | Hurlbert, "Pseudoreplication and the design of ecological field experiments", Ecological Monographs 54(2), 1984 | repeated observations of one unit are not independent replicates; count the unit | g5's unit is the (strategy, cause) condition, not the daily lesson id (CL-1240's 113 ids / 4 conditions) |
| A | Snodgrass, *Developing Time-Oriented Database Applications in SQL*, Morgan Kaufmann 1999 | an append-only fact table records state changes as new rows; current state is derived by reading them, never by the original row | a lesson's closure lives in the RESOLUTION row and the resolutions store; the reader must fold them |
| B | Fowler, "Event Sourcing", martinfowler.com 2005 (consultant; sells ThoughtWorks consulting and books) | state is a fold over the event log; every reader must apply the same fold | one fold function, `fold_closures`, used by every reader |
| B, **argues the other way** | the CRUD / update-in-place pattern (any ORM's documentation, e.g. Django's model `save()`; framework vendors) | keep the current state on the row; readers stay trivial | barred here: the ledger is append-only by ruling (S6, `lesson_resolution.py` docstring), and 121 past rows cannot be updated |
| D | our stores, §2 | 121 decay-candidate lessons, 4 conditions, 0 joinable at HEAD | the defect's size today |

Decide on A: count conditions, fold the closures. The opposing B is not usable under the
append-only ruling, and the past rows decide it anyway.

## 8. Reconciliation

Code (what runs): two readers of lesson state already fold both stores (`forward_judge`), two
did not (`fade_rate_for`, `decayed_instruments`). Vault / ledger (what was ruled): addendum 662
files the decay lesson on an ABSENT-check retirement; 678 added a second such retirement and
was silent on lessons (an UNBUILT INTENT, not a contrary ruling); R-CL-26's basis says a flag
clears on resolution (an unbuilt intent in the reader). Research: derived state over an
append-only log is a fold, and replicate units must not be pseudo-replicated. All three agree on
the build; the code's two non-folding readers are the stale party.

## 9. Break test (step 14)

- **Reused holdout, hindsight labels, uncounted trials:** no trial is judged; g5 is annotation.
- **Small N per cell:** 4 conditions, 0 resolved: the rate stays None with its reason ("not a
  rate of zero"); nothing reads a number from fewer than one resolved condition.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. CL-162 (decay only from confirmed ABSENT) is kept:
  the fabric route filter is unchanged and pinned; the cause filter of g5 is kept.
- **An existing module it duplicates:** `forward_judge._fold_lessons_rows` was a second copy
  of `decay_monitor._fold_lessons`; it now delegates to `fold_closures`. `decay_monitor.
  _fold_lessons` reads a path, not rows, and is left as it is (its readers are not in scope).

## 10. Simulation leg

**Simulation leg (planted run):** tests/test_cl1138_cl1146_cl1211_decay_learning.py

No figure, threshold or policy moves (FIX_DRILL step 13 applies "where a figure, threshold or
policy moves"): g5 is annotation, the flag clearing executes a ruled basis, the lesson is a
ruled response. No Monte Carlo is owed. Planted run instead:
`tests/test_cl1138_cl1146_cl1211_decay_learning.py`, 11 tests. On HEAD 976394e1
(`research/cl1138_head_run.txt`): 10 failed, 1 passed (the row-level twin). The plants fail for
the defect's own reason (CL-1146: `AssertionError: []`, no lesson filed; CL-1211: the flag
`{'X': ['L1']}` stays after its RESOLUTION row; CL-1138: the count). Some twins also fail on HEAD
on the new keyword arguments (`registry=`, `resolutions=`), which is the interface, not the
defect. On the build: 11 passed; with `tests/test_held_book.py`, `tests/test_f50_forward_judge.py`
and `tests/test_learning_wires_fabric.py`: 69 passed.

**Agreement:** the code's own fold in `forward_judge`, the ledger's rules (662, R-CL-26) and the
measurement agree: a lesson is closed by either store, its class is the registry's, and a
refused-mean ABSENT retirement is confirmed decay. They disagree only with the three readers'
HEAD lines, which were the gap. The one reading this build chooses (condition, not lesson id, as
g5's unit) agrees with the A source and with CL-1240's measurement, and is right with or without
CL-1240's fix.

## 11. Break test (step 14), registered (session A9, 2026-12-11)

### Break test F17-CREATION-FEEDBACK-CIRCUIT#1
- attack the check's own claim :: `tests/test_learning_wires_fabric.py` `test_decayed_member_pools_nothing_and_a_resolved_lesson_clears_it` passed on HEAD 976394e1 by setting a lesson row's own `resolved: True`, which no writer does; the plants in `tests/test_cl1138_cl1146_cl1211_decay_learning.py` use writer-shaped rows (a RESOLUTION event row, a `lesson_resolutions.jsonl` row) and fail on HEAD (`research/cl1138_head_run.txt`)
- include files I did not write :: `tests/test_f50_forward_judge.py`, `tests/test_held_book.py`, `tests/test_learning_wires_fabric.py`, A13's `tests/test_cl1412_vindication_inputs.py` and `tests/test_cl1412_handoff_class.py`: 77 collected, 77 passed on the synced tree with the build (aee879f1)
- vary the world size :: the live stores, 1,519 lessons, 634 resolutions and 47 live registry rows, against the plants' 1 to 4 rows: `research/cl1138_live_measure.txt`, `research/cl1138/break_test_out.txt`
- try the obvious fix and show it is wrong :: the obvious fix for CL-1211, counting the T-R14 route as decay, flags 4 live instruments (DPLM.LSE 36, 009150.KO 32, CHRW.US 29, ATEYY.US 24 lessons) on unconfirmed decay and zeroes their odds, undoing CL-162: `py -3.14 research/cl1138/break_test.py <live tree>`, output `research/cl1138/break_test_out.txt`; the twin `test_cl1211_twin_an_open_decay_lesson_still_flags_and_t_r14_never_does` pins it
- run it where I did not write the tests :: `py -3.14 tools/suite_time.py focused --paths <the six paths> --scanners --run`: 3,378 collected, 3,364 passed; cl395 names files this build did not touch; the other 8 failures and 4 errors were git object-database write refusals and pass in isolation, 157 collected, 157 passed; live lane 47 collected, 44 passed, 3 red before the change
- reproduce on the unchanged code first :: `research/cl1138_head_run.txt`: on HEAD 976394e1, 10 failed and 1 passed, each plant for the defect's own reason
- walk it on the AST, not on a string :: `research/cl1138/break_test.py` walks `scripts/loop_background.py` and `adaptive_apex/prospecting/boundary_learning.py` with `ast`: `fade_rate_for` at loop_background.py:3300 passes `registry` and `resolutions`; `decayed_instruments` at boundary_learning.py:372 passes three positional arguments (`research/cl1138/break_test_out.txt`)
