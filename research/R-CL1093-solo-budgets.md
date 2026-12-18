# R-CL1093 — 984's route taken for the gates that read GREEN alone

Session A4, worktree wt-A4, F118-RELEASE-GATE-CLEARING / CL-1093, 2026-12-14. Built on
2f628f39. Continues A7's step-19 stop (A7's solo record, c516476e). Research, build and proof in
one note.

## 1. Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, CL-1093: *"23 unbudgeted
gates that used to read GREEN under the 900 s default now TIMEOUT in the promotion ... none has a
984 budget"*. `adaptive_apex/governance/release_gates.py` (2f628f39): `TIMEOUT_S = 900`, and none of
the 23 is in `GATE_BUDGETS_S` except `mc_cl404_receipt_chain_anchor` (3032, measured 1010.5 s,
recorded 2026-10-29).

- Step 1, our own data: A7 ran each of the 23 ALONE and serially through `gate_copy.run` at
  0ba5bb7e with the cap raised to 3,600 s (`research/measure_cl1093_solo.py`, output
  `research/measure_cl1093_solo_2026-12-07.out.jsonl`, c516476e). Read here:
  - **20 GREEN** (A7's commit says 19; the record holds 20). 10 ran over the 900 s default alone,
    10 under it (so those 10 timed out on load, not on their own length).
  - `mc_cl226_inflight_poll` and `mc_cl404_receipt_chain_anchor` reached the 3,600 s cap: no length
    measured. cl404's 2026-10-29 budget (3,032 s) is below what it now needs.
  - `mc_cl730_one_hand` read **RED alone**: `TypeError: _mutate.<locals>.<lambda>() takes 3
    positional arguments but 4 were given`, from `dispatcher.busy_hands` calling `hand_busy(a,
    hist, jobs, open_of)`.
  - No gate script of the 23 changed between 0ba5bb7e and 2f628f39 (`git log` per path).
- Step 6, the ledger: addendum 984 is the ruled route (one solo measurement, a budget of
  `BUDGET_MULTIPLE` = 3 times it), and addendum 1650's batch table assigns it to CL-1093.
  Precedent for a gate whose solo run is UNDER the default: `mc_f21_commit_route`, 867 s, budget
  2,601 (prod-07, 2026-10-28).

Contradiction (a), recorded: A7's commit message and the record disagree on the GREEN count
(19 vs 20). The record is what this build reads.

## 2. Differential

| Candidate | Evidence | Verdict |
|---|---|---|
| D1. 984's route never taken: no budget, so the default cap kills a gate that needs longer (row's reading) | 10 gates run 941.9 to 2,578.8 s ALONE, over 900 s | **The reading** for those 10 |
| D2. Load: the gate fits the default alone but not in a loaded promotion | 10 gates run 333.3 to 875.4 s alone | **The reading** for those 10. 984 still applies (f21 precedent); a budget also moves them into the budgeted lane, capped at 2 per run and 4 across sessions, which is what lowers their load |
| D3. Not time at all | cl730: a TypeError alone | **The reading** for cl730: a stale mutant (section 3) |
| D4. Length unknown | cl226, cl404: cap reached | Measured again uncapped (section 8); not budgeted from this record |

`mc_s28f_tree_binding` (184.4 s alone): 3 times it is 553 s, below the default, so a 984 budget
would SHRINK its time. Not budgeted; it is the load case with no 984 remedy, stated, not built.

## 3. Gap (R3)

**Missing:** addendum 984's budget for the 19 gates that read GREEN alone with 3x above the default;
and, for cl730, a mutant matching the code it mutates. **Today, in its absence:** each reads TIMEOUT
(or RED) every night, the promotion cannot pass on code alone, and HC.release.promotion names each
UNOWNED.

**What the mechanism does that the check does not require.**
- The budgets come from the committed record by one rule (`ceil(3 x solo)`), and the new test reads
  that record, so a figure here cannot drift from its measurement.
- The excluded cases are pinned as twins (s28f_tree_binding, cl226, cl404, cl730), so a later
  reader cannot budget them from this record by mistake.
- cl730's F2 and F3 mutants now accept every parameter the real functions take, checked by
  signature, so the next added parameter fails a test instead of a nightly gate.

## 4. Classification

No money, venue, universe or compliance. No §51 or §46.3 amendment: the gates' criteria are
unchanged; cl730's mutation is unchanged, only its signature follows the real function. No
append-only record rewritten (the struck count in `tests/test_release_gate_budgets.py` follows that
test's own dated-note practice). **No new number:** each budget is 984's rule applied to a recorded
measurement.

## 5. Pre-mortem: "it failed in a month — why?"

1. **The budgets were measured under load from peers.** A7's runs were alone in their session, not
   on an idle machine. A loaded figure is longer, so the budget is wider: the safe direction.
2. **The promotion gets longer.** The budgeted lane holds 2 gates per run. Today it holds 28 gates,
   67,393 s solo (at least ~9.4 h at 2 per run); these 19 add 18,800 s solo (~2.6 h). The promotion
   records carry no durations (`promotion_acts.jsonl` events carry only the commit), so this is
   derived from the solo figures, not measured. Surfaced to amos-assistant; `BUDGETED_PER_RUN` is
   not changed here (a number in a decision path).
3. **A gate changed and its solo figure is stale.** None changed since 0ba5bb7e; a later change
   to a gate is the next session's re-measure (CL-990's route).
4. **cl730 has a second failure behind the TypeError.** Not yet run to its end with the repair; the
   run is owed and recorded in the addendum.

## 6. Sources

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| — | 1 | `MILESTONE_LEDGER.md` addendum 984 (RULED by Hussain), via `release_gates.py`'s own comment | "a budget of three times it" (addendum 1650's batch table: "addendum 984: a solo run, then a 3x budget") | The rule applied. No external research is needed for applying a ruled rule; none is claimed. |
| D | 2 | `research/measure_cl1093_solo_2026-12-07.out.jsonl` (A7, c516476e) | per-gate verdict and seconds | The measurements. |
| A | 3 | Luo, Hariri, Eloussi and Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014 (peer-reviewed; the categories replicated by Eck et al., "Understanding Flaky Tests: The Developer's Perspective", ESEC/FSE 2019) | the top three root-cause categories are async wait, concurrency and test order dependency (abstract, paraphrased) | Why a fixed time limit reads a run under load as a failure: the time-dependent class is the largest. It argues AGAINST a budget as the cure (fix the wait, not the clock), which is why the budget is 984's ruled rule here and the concurrency cap is the load leg. Added 2026-12-18 (session A4) for R-24 (c). |

The source arguing the other way: D2's 10 gates fit the default alone, so a budget treats a load
problem with a time budget. Taken into account: the budgeted lane's concurrency cap is the part of
984 that lowers load, and f21's precedent applies 984 to a sub-default solo run.

## 7. Reconciliation

- **The code** has no budget for the 19 and a mutant one parameter short for cl730.
- **The vault** (ruling 984, addendum 1650) names the route.
- **The record** (A7's solo run) supplies the figures.

They disagree because of an **unbuilt intent**: A7 measured and stopped at step 19 when the hand
passed to A4.

## 8. Measured

- The solo record above (A7, 2026-12-07).
- cl226 and cl404 measured again, alone, uncapped (14,400 s) from 2026-12-14 ~21:50Z
  (`research/measure_cl1093_solo_2026-12-14_uncapped.out.jsonl`); this session's focused suite
  ran beside part of it, so it is a loaded figure. Their budgets follow it in a later landing.

**Simulation leg (planted run):** tests/test_cl1093_solo_budgets.py

## 9. Break-test

- Reused holdout, hindsight labels, uncounted trials: N/A, no statistic. Small N per cell: one solo
  run per gate, which is what 984 rules.
- Cost differences: section 5, item 2.
- A settled ruling it re-opens: none; 984 as written.
- An existing module it duplicates: none; `GATE_BUDGETS_S` is the one table.

**Agreement:** the record (20 GREEN alone), the ruling (984) and the code (no budget) agree on D1
and D2. **Disagreement:** A7's GREEN count, and the row's "23 ... budget" reading, which does not
fit cl226, cl404 (length unknown) or cl730 (not time).

## 10. Proof

- `tests/test_cl1093_solo_budgets.py`: 4 collected. On 2f628f39 the 2 plants fail and the 2 twins
  pass (`research/cl1093_plants_on_2f628f39.txt`). After, 4/4.
- `tests/test_release_gate_budgets.py`: 8 collected before and after; its count line struck 28 ->
  47 by its own practice; 8/8.
- Focused set: see the addendum.

## 11. Dated addition, 2026-12-18 (session A4): cl226 and cl404 measured, uncapped

- The 2026-12-14 uncapped run was killed by Claude Code for low system memory before either gate
  finished (its output file holds no row). With amos-assistant's yes (an engineering call, 95.3 GB
  free), the two gates were measured again, alone, serially, cap 14,400 s, on 2f628f39 through
  `research/measure_cl1093_solo.py` (`research/measure_cl1093_solo_2026-12-18_uncapped.out.jsonl`,
  stderr beside it). Nothing else heavy ran; one read-only research fork ran beside the first gate.
  - `mc_cl226_inflight_poll`: GREEN, 4,100.0 s -> budget ceil(3 x 4,100.0) = 12,300 s (new).
  - `mc_cl404_receipt_chain_anchor`: GREEN, 5,059.4 s -> budget ceil(3 x 5,059.4) = 15,179 s,
    replacing 3,032 s (set 2026-10-29 on a RED 1,010.5 s run). Provenance: derived from data, the
    store named; rule chosen by addendum 984, as written.
- Both entries carry their measurement and date on the line. `tests/test_cl1093_solo_budgets.py`
  gains a plant (`test_plant_the_two_capped_gates_take_their_uncapped_solo_984_budget`), RED on
  2f628f39 (`research/cl1093_plant_uncapped_on_2f628f39.txt`: cl226 None, cl404 3032), and its twin
  on the capped record keeps its name with its old docstring clause struck. Its reader now skips the
  harness's progress lines. `tests/test_release_gate_budgets.py` count struck 47 -> 48.
- Cost (W6, FOR HUSSAIN): beyond the 19 (section 5), these two add 24,447 s, about 6.8 h, of budgeted
  time to a release lane (12,300 s new + 15,179 - 3,032 s on cl404). A budget is a ceiling, not a run:
  measured alone they take 4,100 s and 5,059 s.
- `mc_cl730_one_hand`, its F2/F3 mutants repaired (they now take the dispatcher's `open_of`), run
  alone to its end in wt-A4 on 2f628f39 plus the repair (the harness exports HEAD, which lacks it):
  GREEN in 589.1 s (`research/cl1093_mc_cl730_run_2026-12-18.txt`; row
  `research/measure_cl1093_solo_2026-12-18_cl730.out.jsonl`) -> budget ceil(3 x 589.1) = 1,768 s.
  Not a hermetic estate copy: it reads the live board READ-ONLY only under --replay, which was not
  passed. Plant `test_plant_cl730_repaired_takes_its_solo_984_budget`; the twin's cl730 clause struck.
  `tests/test_release_gate_budgets.py` count struck 48 -> 49. The three together add 26,215 s
  (~7.3 h) of budgeted ceiling beyond the 19.
- Tests: the two budget files 12 collected, 12 passed before; 14 collected, 14 passed after.
