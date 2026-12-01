# R-CL990 — CL-423's ruled re-open trigger, given a reader (F118, session A7, 2026-12-01)

Row: CL-990 (`[GATES]`, vault `05-build/open-items.md`). Cluster F118-RELEASE-GATE-CLEARING, handed to A7 on
2026-11-30. Addendum 1459 (CL-946 cycle 4, Hussain, *"yes"*) names this row the lever on the standing reds
(K1). The handing set one limit: no budget moves before a ruling. This build moves none.

## Route

**The claim, with its file and quote.** `adaptive_apex/governance/release_gates.py`, the CL-423 (C) block:
*"the first TIMEOUT under a three-times budget re-opens CL-423. A budget is never widened to pass one run."*
CL-990's claim is that nothing acts on that sentence.

The seven steps, in order:

1. **Our own cached data.** `data/governance/gate_verdicts.jsonl` (live, 22,139 rows on 2026-12-01). From each
   budget entry's recorded date to 2026-11-30: 224 TIMEOUT rows on budgeted gates, 212 of them ran the whole
   budget. Measured below.
2. **The failing thing's own docstring.** `release_gates.py` states the trigger as a rule ("re-opens"), with no
   function, test or reader named.
3. **The provenance and its scope.** Addendum 984 (CL-423 option C, ruled 2026-10-29). It sets the budget at three
   times one recorded measurement and the trigger above, for every `GATE_BUDGETS_S` entry. The scope is every
   entry, and the trigger has no exception for load.
4. **Who consumes the value.** `GATE_BUDGETS_S` is read by `release_gates.run_gates`, for the budget and the slot,
   and by three gates (`mc_cl572_close_queue`, `mc_rcl958_2_unbudgeted_slowdown` and its r2), which replay. No
   module reads a TIMEOUT against the budget it ran under. The health package names CL-990 only as benchmark class
   K05 (`health/benchmark.py`), and no question asks it. `red_routing.kind_of` labels a timeout TIMEOUT and owns
   it by declared key only, so the budgeted four read UNOWNED (addendum 1449's read of seq 23).
   **This step answered.** The rule has no consumer.
5. **The store of what happened.** The same verdict store: the trigger has fired on 10 gates since 2026-11-09.
6. **The ledger.** CL-423 reads *"~~OPEN~~ FIXED 2026-11-04"*. R-CL958-2 (A6) §3.1 already measured 32 budgeted
   release timeouts and carried the re-open *"as a LEFTOVER"*. Addendum 1459 hands the lever here.
7. **External research.** Not needed to answer, only to shape the build. See Research.

Clause (b) holds: steps 2 to 6 return no mechanism. The defect claim survives.

## Differential

Three candidate gaps, and the evidence that separates them:

- **D1, no reader of the trigger (the mechanism gap).** It predicts timeouts that recur unnamed while the row reads
  FIXED. Observed: 212 budget timeouts over 22 days, CL-423 FIXED, no open row naming a budgeted gate's timeout.
- **D2, the budgets are wrong (a figure gap).** It predicts finished runs crowding the budget. Observed for six
  gates: fastest finished runs after the first timeout doubled on the same gate file (mc_f102 4,960 s to 9,314 s
  on gate digest e54080b7; mc_f12 3,416 s to 6,278 s on 1af15c2b; mc_hunt_by_shape 2,002 s to 4,474 s on
  c48d0c56). Real, but a budget is a ruled number (984). D2 is what the reader must REPORT, not what this build
  may change.
- **D3, contention (CL-946's).** It predicts single timeouts with no rise in the fastest run. Observed for four
  gates: mc_f109, mc_f36, mc_f46 and mc_f56 each timed out once, on 2026-11-30 (the day of the mass release),
  with no slower finish since.

**What separates them:** D2 and D3 explain why a gate times out. Only D1 explains why 212 timeouts went unseen
under a ruled trigger, so D1 is the row's gap. D2 against D3 is decided per gate, by the fastest-run evidence,
and the reader carries that evidence.

## Gap

**What is missing:** a reader that applies CL-423 (C)'s trigger to the verdict store, entry by entry.

**What the system does today in its absence:** a budgeted gate's TIMEOUT reads FAIL in the close and the
promotion. `red_cause` labels it ENV (*"timed out or errored, not a verdict on the code"*), and red routing
labels it UNOWNED. No row re-opens, so the gate burns its whole budget again in every run that selects it:
363.2 gate-hours over 22 days.

**What the mechanism does that the check does not require (R3):**
- it reads EVERY entry, present and future, from `GATE_BUDGETS_S`, never a list of names;
- it separates a SLOWED gate from a LOADED machine with each breach's fastest finished run before and after;
- it sets apart a timeout SHORT of the budget, which ran under a smaller limit (12 rows on the record);
- it raises OFF_RULE when a budget stops being ceil(3 x measured), the form a budget "widened to pass one run"
  would take;
- it names an entry with no readable date, never drops it.

## Classification

Engineering, inside the delegation interval.
- No money, venue order, universe or compliance.
- No §51 or §46.3 amendment, and no append-only rewrite.
- No external send.
- **No new number in a decision path.** The reader changes no budget and no verdict. Its only comparisons are
  the ruled multiple (`release_gates.BUDGET_MULTIPLE`, read, not restated) and `seconds >= budget`, which the
  record shows needs no tolerance: every budget timeout ran 0.8 s to 124.7 s past its budget, and every short one
  stopped at 900.3 s to 946.4 s.
- The question is born in shadow (H68). Adopting it is the detector gate's act.

## Pre-mortem

Assume this build failed in a month. Why?

1. **It stays AMBER forever and is ignored.** The breaches are real and their cure is a ruled re-budget or a
   fixed gate. The receipt names the cure (a fresh measurement, a ruled re-budget, or removal), and the
   recommendation goes to Hussain through the assistant. A breach clears when its entry's recorded date moves.
2. **The date parse breaks on a new entry.** Pinned: `test_every_live_budget_entry_is_dated_and_on_the_984_rule`
   fails when an entry lacks its comment or leaves the rule.
3. **A base side on an old commit reads as a breach.** Answered by the short-timeout rule, measured on 12 rows.
4. **A reader's numbers are taken as a budget proposal.** The receipt states that the evidence is reported, not
   decided. The fastest-run ratio is no threshold.

## Research

Sources already read in full text and graded for R-CL932 (§2) and R-CL958-2 (§2), re-used here for the question
"what should happen when a declared time budget stops holding":

| Grade | Source | Finding | Bears on |
|---|---|---|---|
| A | Eck, Palomba, Castelluccio, Bacchelli, ESEC/FSE 2019 | Test Case Timeout is where *"the size of a single test grew over time without adjusting the max runtime value"* | D2: growth is a named cause; the reader shows it |
| A | Luo, Hariri, Eloussi, Marinov, FSE 2014 | *"Flaky tests should not simply be removed or disabled because they can help uncover bugs in the CUT"* | a timeout is evidence, so it is read, not excused |
| B | Berndt, Baltes, Bach, ICSE-SEIP 2024 (SAP; sells HANA) | re-derivation was not built because *"the execution time distribution of a test might change over time"*; *"Test timeouts account for 70% of flaky test failures"* | the moving distribution is the failure mode; detection first |
| B | Daly et al., ICPE 2020 (MongoDB Inc.; sells the database) | run time tracked apart from pass/fail, which *"contrasts with processing results for correctness tests in which the pass/fail result is determined at run time"* | a reader of run times beside the verdict |
| A | Silva et al. 2023; Shaker 2020 (direction) | CPU contention produces timing failures | D3 is real, so the reader must not call every timeout a slowdown |

**The other way.** Berndt et al. 2024b (B), *"the load on the testing infrastructure was not correlated with test
flakiness"*, argues against reading timeouts as load. Lam et al. ICSE 2020 (B, Microsoft) found raising a time
value *"actually have no effect on the tests' flaky-test-failure rates"*, which argues against re-budgeting as the
reflex cure. Both are why the reader reports the evidence and leaves the cure to CL-423's ruled route.

## Reconciliation

- **Code (what runs):** the budget is applied, and a timeout under it reads FAIL / ENV / UNOWNED. No reader
  exists.
- **Vault (what was ruled):** CL-423 reads FIXED, CL-990 reads OPEN, and addendum 1459 names CL-990 the lever.
- **Research (what is known):** run times drift, a timeout carries evidence, and detection is tracked apart from
  pass/fail.
- **Where they disagree, and why:** the vault says FIXED while the code's own rule has fired 212 times. The cause
  is an **unbuilt intent**: the rule was written as a comment and never given a reader, one of addendum 411's
  three named causes. Code and research agree once the reader exists.

## Measured on our stores

Derived from data: `data/governance/gate_verdicts.jsonl` of the live tree, read-only, by
`research/measure_cl990_budget_timeouts.py` and by the shipped reader (`gate_budgets.read`), with run_on
2026-11-30.

| Gate | Timeouts under budget | Gate-h | First | Fastest finished before / after the first timeout |
|---|---|---|---|---|
| mc_f102_averaged_trading | 27 | 97.6 | 11-19 | 997 s / 9,314 s |
| mc_f100_vault_readers | 46 | 93.4 | 11-20 | 2,846 s / 4,468 s |
| mc_f12_station | 27 | 70.7 | 11-19 | 710 s / 6,278 s |
| mc_f91_session_accountability | 60 | 46.9 | 11-22 | 851 s / 558 s |
| mc_hunt_by_shape | 21 | 30.2 | 11-19 | 2,002 s / 4,474 s |
| mc_f21_commit_route | 27 | 19.5 | 11-09 | 327 s / 302 s |
| mc_f56, mc_f36, mc_f109, mc_f46 | 1 each | 4.9 | 11-30 | none finished after |

- **Total:** 10 of 26 entries BREACHED, 212 timeouts, 363.2 gate-hours; 12 short timeouts set apart; 0 OFF_RULE,
  0 UNDATED.
- **By side** (all 224 timeouts): release_gate/head 67, close/head 61, attribution/head 58, close/base 38.
- **LIMITS:** a row carries no machine load. The fastest-run figure mixes gate digests where one gate changed
  (mc_f91's after-figure is a different digest from its slow runs). mc_f91's growth with the assignments
  ledger is its own declared limit (CL-832).

## Simulation

No figure, threshold or policy moves: the trigger is ruled, and the reader adds no number. The leg is the planted
run, the fault planted and its twin on the shipped reader. On HEAD 2b448ebc's code (a `git archive` export plus
the new test file) every node fails at import: the mechanism does not exist there.

**Simulation leg (planted run):** tests/test_cl990_gate_budgets.py

## Contract

- **Goes quiet:** nothing at once. HC.gates.budget_breach is born AMBER on the live store (in shadow). It goes
  quiet per gate as each breach is cured by CL-423's route, a fresh measurement or a ruled re-budget.
- **Must not move:** every gate verdict, every budget, the close and promotion readings, `red_routing`'s output,
  and every other health question.
- **By:** the first nightly after landing writes the receipt.

**Agreement:** the store, the code and the research agree on the gap: a ruled trigger with no reader, while run
times drift (Eck, Berndt). They DISAGREE on the cause per gate. The store shows six gates slowed on unchanged
gate files and four single timeouts on one day of load, so the reader reports both and decides neither, which is
the disagreement the research itself carries (Berndt 2024b against Silva and Shaker).

## What this build leaves (LEFTOVERS, each with its carrier)

- The ten breaches' cure: per gate, a fresh measurement, a ruled re-budget or a fix, by CL-423's route (984). A
  re-budget is a ruled number, so it is an ask, through the four steps. Carrier: CL-990 / F118.
- `red_routing` does not yet use this reader to own a budgeted gate's TIMEOUT. The vault cure (CL-990's Where
  cell names the gates by path, addendum 1449's LEFTOVER) is the interim. Carrier: CL-990.
