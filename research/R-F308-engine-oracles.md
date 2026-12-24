# R-F308: oracles on the engines' outputs: a pinned output, four metamorphic and two paper relations, one tester cycle through its real stages (F308-ENGINE-ORACLES: CL-1322, CL-1323, CL-1324)

Session A9, worktree wt-A9, 2026-12-24, built at base f43cee9f9 under the fold claim taken at build start.
Dispatched from batch B-2026-12-24a. Tier 3, `eng`. The rows are register rows, not fix-loop queue rows
(`fix_loop.py take CL-1322` answers "not a live row in the queue"), so the drill's `diagnose`, `contract`
and `prove` verbs have no row to act on; their content is carried in this note.

## 1. Route (R4)

* **CL-1322**, claim, `05-build/open-items.md` row CL-1322: *"No regression oracle exists on the engine's
  outputs ... the decision replay ... REPORTS changed signals but never fails a build"*.
  Step 2 (its own docstring), `scripts/replay_decisions.py` lines 1-12: *"A strategy whose signals differ
  ... is CHANGED and its evaluation window restarts at adoption"*. A report by design. Step 4 (who
  consumes it), `adaptive_apex/governance/promotion.py` `gate_record`: `"replay": {"status", "against",
  "changed"}`, and nothing else. Step 5 (the store), `data/governance/promotion_acts.jsonl`, measured
  2026-12-24: **42** `promotion_fail` rows, every one `RUN` with `changed: []` and the keys
  `against, changed, status` only. The row said 32 at 2026-12-10; ten more have failed since. **The
  claim SURVIVES**: no output is pinned, and the record cannot say what the replay measured.
* **CL-1323**, claim, row CL-1323: *"the creation and tester loops' `main` is called by no test"*.
  **Corrected by clause (a), a contradiction between the row and the tests:** `tests/test_activity_stamps.py:468`
  runs `assert lt.main() == 0` and `tests/test_cl557_tester_bar_refresh.py:266` does the same. Each
  calls `main` over a STUBBED `one_cycle`, though. `tests/tester_cycle_stubs.py` (F214 / CL-831) stubs
  every station of the cycles that are driven. `tests/test_cl984_c1_adjusted_default.py:150` drives the
  T1 station's `main` ALONE. The claim that survives is the row's mechanism: **no test runs the cycle's
  stages together.** Its wording does not survive.
* **CL-1324**, claim, row CL-1324: *"No test scales prices or shifts dates through the engine"*.
  Step 2, `adaptive_apex/health/checkers/correct.py` (the H5 block): `relation_scale_invariance` takes
  a `stat_fn` over a returns array, and no engine is behind it. Grep of `tests/` for an engine run under
  scaled or shifted prices: none. **The claim SURVIVES.**

## 2. Check what exists (S3)

`tools/capability_inventory.py --check metamorphic` lists `health/checkers/correct.py` and
`testing/stopout_distance.py`; neither drives an engine. `--check golden` lists nothing on engine
outputs. `--check replay_decisions` lists `scripts/replay_decisions.py` and `testing/window_restart.py`.
Reused rather than duplicated:

* `tests/tester_cycle_stubs.py` (the one stub table for the cycle). It is called with `make=` so that
  `forward_learning` is the real one, and with `run=` so that `run_stations` is the real one.
* `tests/test_cl482_forward_trusted_prefix.py` `_plant` (the trusted-series sidecar).
* The T1 world of `tests/test_cl984_c1_adjusted_default.py` `_t1_world`, followed as its pattern.
* `window_restart.diff_replays`' status vocabulary.

## 3. Differential

1. **(chosen) No oracle on outputs.** The engines are unit-tested, and the gaps are three missing
   test methods. Evidence: the measurements in section 4 found the relations HOLD on today's code, so
   the gap is the missing guard, not a present defect.
2. **A present engine defect that an oracle would expose.** For example, an EMA cache serving another
   series (F67 / CL-297's shape), or a date-dependent rule filed as price-only. Separated by
   measurement. M1-M4 ran on all 30 families over two series. The only breaks were the six families
   that read a date or an external series by construction. P1 and P2 held on 11 families. **No present
   defect was found.**
3. **The replay's non-blocking is itself the defect.** Rejected as this build's reading. The row
   says that making it decide *"is a governance figure"*, and making it block is §28's release flow (S10).

## 4. Gap (R3), and the measurement on our stores

**Missing:**

* An oracle that fails when an engine's output changes.
* An oracle that holds the engines to relations true of any correct engine.
* A run of the tester cycle's stages one after the other.

**What the system does today without them:** a change that moves every verdict passes every test that
does not happen to pin that value. The replay reports it as CHANGED and records `changed: [...]` with no
count. A station writing where the next stage never reads is found only by the live loop.

**Measured on this tree** (derived from data, these files named):

* `research/data/R-F308/metamorphic_measure.txt` covers all 30 `SINGLE` families, run on the seeded
  GBM and on the committed `data/BTCUSDT_1d_full.csv` (2,958 daily bars).
  * M1 (x2, exact) and M2 (x3, 1e-12) hold everywhere.
  * M4 (additivity) holds everywhere.
  * M3 (dates +7 days) breaks on exactly `aux_extreme, aux_trend, lead_lag, opex_week, seasonality,
    volume_spike`. That is every family that reads a date or joins an external dated series.
  * Five families are flat on a close-only series.
* `research/data/R-F308/paper_measure.txt` covers 11 families through `step_paper`.
  * P1 (x2) holds.
  * P2 (bar by bar against one step) holds on the whole equity path, the trades and the final state.
  * The three per-step fields (`bar_equity`, `bars_this_step`, `trades_this_step`) differ by
    definition and are excluded.
* `data/governance/promotion_acts.jsonl` holds the 42 replay readings cited in section 1.

## 5. Classification

None of the stop classes applies:

* No money.
* No venue order.
* No change to the universe or to compliance.
* No §51 or §46.3 amendment.
* No append-only rewrite.
* No external send.
* No new number in a decision path.

The tolerances (1e-12, 12 cycles, admission bar 500) live in tests and decide nothing. The gate-record
`legs` count is a record that no verdict reads (`promotion.verdict` reads `changed`, unchanged).
**Proceed.**

## 6. Pre-mortem

*"The oracles failed within a month: why?"*

1. **The golden file is regenerated by reflex.** The test never rewrites its file: `--regen` is a named
   command, and the failure message says to state the moved outputs in the addendum.
2. **A new family slips past the relations.** `test_every_family_is_classified_exactly_once` fails on
   an unclassified family.
3. **A flat signal makes a relation vacuous.** Each relation asserts `trades > 0`.
4. **The e2e test plants the seam it checks.** Each module's OWN path constants are re-rooted at their
   own relative paths. The plant moves one writer's path and the test goes red.
5. **The e2e test drifts to a vacuous stage.** It asserts the intake EMITTED, and its first cycle names
   the deferral. The obvious one-cycle version was exactly this (section 9).
6. **The e2e test writes a live store.** It asserts that every original path constant's
   (size, mtime) is unchanged.
7. **A Python upgrade moves `random.gauss`.** The fixture is a committed CSV, never regenerated from
   a seed at test time.

## 7. Research, graded

Run as a research leg on 2026-12-24 (full texts where readable; abstract-only sources are NOT USED).

| Grade | # | Source | Read | Finding, and its scope |
|---|---|---|---|---|
| A | 1 | Kanewala & Bieman, "Testing scientific software: a systematic literature review", IST 56(10):1219-1232, 2014 (arXiv 1804.01954) | full text (100k of 105k characters) | §3.3: regression testing compares *"the current output to previous outputs"*; MRs *"manually identif[ied]"*; *"only one study that applied integration testing"*. §3.2: tolerance choice *"is difficult"*. Scope: scientific codes, not finance. (grade as read: A) |
| A | 2 | Goldberg, "What Every Computer Scientist Should Know About Floating-Point Arithmetic", ACM CSUR 23(1), 1991 | full text (100k of 233k characters) | Proof of Thm 7: *"Scaling by a power of two is harmless, since it changes only the exponent, not the significand."* Tolerance equality *"is not an equivalence relation"*. Grounds M1 as EXACT. (grade as read: A) |
| B | 3 | Fujita et al., "On the Effectiveness of Snapshot Testing: An Empirical Study", arXiv:2610.29549, 2026 | full text | **Against golden tests:** 16.7% of 60 respondents cite *"Easy to ignore issues and accidentally update snapshots"*, and 21.7% cite false positives. Scope: Jest UI projects, not numeric code. (graded B for want of peer review, not for an interest: a preprint by researchers who sell nothing; not replicated) |
| C | 4 | Jest documentation, "Snapshot Testing" | full | *"fight against the habit of regenerating snapshots when test suites fail"*. Regenerating is a reviewed act. Shaped the `--regen` design; not leaned on. (grade as read: C (guidance, unmeasured)) |
| B | 5 | Winters, Manshreck & Wright, *Software Engineering at Google*, ch. 14 | full | Larger tests exist for *"fidelity"*. On diff tests, *"it is not clear whether diffs are a good or bad thing"*: change is not correctness. (grade as read: B (Google sells cloud and tooling, not this method; unmeasured)) |
| NOT USED | 6 | Barr et al. 2015 TSE; Segura et al. 2016 TSE; Chen et al. 2018 CSUR; Baker et al. 2015 GMD | not readable (403 errors or PDF text) | Asked for through amos-assistant, as addendum 1833 requires. (grade as read: **NOT USED**) |

**The other way:** #3 and #5 argue against golden tests as an oracle of correctness, and #1 limits MT to
the relations a person finds. Both shaped the build. The golden test is labelled a CHANGE detector in its
docstring, and the metamorphic test carries #1's limit in its own text.

## 8. Reconciliation

* **Code** (what runs): the engines and the replay, unchanged in behaviour. The replay is a report.
* **Vault** (what was ruled): the rows, and ruling 3 of addendum 717 (the replay restarts windows; it
  does not gate).
* **Research** (what is known): change detection and metamorphic relations are complementary oracles,
  integration testing is understudied, and exact comparison is sound only where the arithmetic is exact.

**Disagreements, and why:**

* The row on CL-1323 against the tests, over `main` being called: a stale description. The row read
  the call sites without reading what they stubbed.
* The research's "tolerance is hard" against an exact digest in the golden file: no conflict. The
  golden compares the SAME code on the SAME inputs, where IEEE arithmetic is deterministic, and a moved
  ulp IS a change. M2 (x3) is the one inexact relation, and it carries a stated tolerance.

## 9. Simulation leg

No figure, threshold or policy moves in a decision path, so step 13's gate is not owed. The own
measurement is `research/data/R-F308/measure_metamorphic.py` and `research/data/R-F308/measure_paper.py`
(outputs in section 4).

**Simulation leg (planted run):** tests/test_f308_engine_metamorphic.py

The planted runs, all four files:

* `tests/test_f308_engine_golden.py`: one-ulp plant and paper-cost plant RED, twin GREEN.
* `tests/test_f308_engine_metamorphic.py`: absolute-level, dated-rule, cross-instrument-leak and
  re-step plants RED, twin GREEN.
* `tests/test_f308_tester_cycle_e2e.py`: moved-telemetry seam plant RED, twin GREEN.
* `tests/test_f308_replay_counts.py`.

**The obvious fix, and why it was wrong:** a one-cycle e2e test. Its stages ran, but the intake
deferred (`1 scored periods < 10`, then `declared absence (13A)`). The record is at
`research/data/R-F308/one_cycle_vacuous.txt`. The test now runs 12 cycles from 30 bars after admission.

**Scenarios the research covers that this misses:**

* Integration of the CREATION loop: a leftover (section 11).
* Relations over OHLC and volume, where the fixture carries closes only. The five QUIET and six AUX
  families are named as UNEXERCISED, not as held.

**Agreement:** the three legs AGREE that the oracles were absent:

* code: no pinned output, no engine under a relation, and no stage-to-stage run;
* stores: 42 replay readings with no count;
* literature: all three are standard oracles for software with no known answer.

They AGREE that today's engines keep every relation measured. They DISAGREE in one place, the row's
wording on CL-1323, which section 1 corrects.

## 10. What the build does that the checks do not require (R3)

* **Every family is classified.** A family added to `SINGLE` without a class fails the test.
* **Every relation must have power.** Each requires `trades > 0`.
* **Additivity (M4)** catches state leaking across instruments.
* **P2, the paper engine stepped bar by bar against one batch step.** This is the live loop's mode
  against every test's mode.
* **The e2e test re-roots the modules' OWN constants**, so a writer/reader path split is caught
  without a hand-written path.
* **The gate record counts the replay's legs** (`measured, CHANGED, UNCHANGED, UNMEASURED`), so an
  empty `changed` can be told apart from a replay that measured nothing.

## 11. Leftovers

* **The creation loop end to end.** `scripts/loop_background.py` `main` is not run through its real
  stages. That is CL-1323's other half, not claimed as built: logged through the door as **CL-1697** (K00:design, this cluster, owned by A9).
* **The replay's `unchanged` and `unmeasured` lists in `tools/release.py` `replay_against_current`
  split leg keys on `"|"`.** The leg separator is `"::"` (`testing/leg_keys.py` `LEG_SEP`; F16 /
  CL-1058 fixed only `strategies_to_restart`). A multi-leg strategy is therefore listed by its leg
  keys. Nothing decides on these lists (the gate record reads `changed` and now the `legs` count). It
  is logged through the door as **CL-1696** (K14, cluster F16-PAPER-AND-FORWARD-EVIDENCE, owned by
  A15), not fixed here: the file is unclaimed.

## 12. Break test (drill step 14)

The seven pre-adoption items:

* **Reused holdout:** none. Nothing is fitted or chosen on data.
* **Hindsight labels:** none.
* **Small N per cell:** stated. Two series and 30 families. P2 runs on 3 families in the test, after
  11 were measured. The five flat families are named UNEXERCISED.
* **Uncounted trials:** none. No strategy is scored.
* **Cost differences:** none decide anything. COST and COST_SIDE are a priori test inputs.
* **A settled ruling it re-opens:** none. The replay stays a report (ruling 3 of addendum 717).
* **An existing module it duplicates:** section 2. The stub table and the plants are reused. The
  `correct.py` relations take a statistic, not an engine, so they are complemented, not duplicated.

### Break test F308-ENGINE-ORACLES#1
- attack the check's own claim :: `tests/test_f308_engine_metamorphic.py` (four RED plants, each breaking exactly the relation it targets) and `tests/test_f308_tester_cycle_e2e.py` (the moved-telemetry plant: T1 exits 0 and trades, yet the intake receives nothing)
- include files I did not write :: `research/data/R-F308/closure_set.txt` (`tests/test_promotion.py`, `tests/test_cl526_promotion_record_runs.py`, `tests/test_cl474_accepted_reds.py` and the selector's set)
- vary the world size :: `research/data/R-F308/metamorphic_measure.txt` (700-bar fixture-shaped GBM against BTC's 2,958 bars; `log_corridor` trades on the longer series only and was reclassified QUIET)
- try the obvious fix and show it is wrong :: `research/data/R-F308/one_cycle_vacuous.txt` (one cycle: the intake defers and emits nothing)
- run it where I did not write the tests :: `research/data/R-F308/measure_metamorphic.py` over the committed `data/BTCUSDT_1d_full.csv`
- reproduce on the unchanged code first :: `research/data/R-F308/golden_before_pin.txt` (7 of 8 fail before the pin) and `research/data/R-F308/replay_counts_on_head.txt` (HEAD f43cee9f9 records `changed: []` with no count)
- walk it on the AST, not on a string :: NOT PERFORMED (no check here reads source; the classification test reads the live `SINGLE` registry, not text)
