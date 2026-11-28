# R-F256 — the ruled-behaviour residue: 19 unread survivors (CL-943) and a record nothing renews (CL-944)

Session A1, worktree wt-A1, 2026-11-20 (date -u). Cluster F256-RULED-BEHAVIOUR-RESIDUE, handed by the
dispatcher from batch B-9. Builds on `research/R-CL920-ruled-behaviour-plants.md` (A13, F246), which is
read first and not repeated here.

## Route (R4)

**CL-943, the claim with its file and quote.** `adaptive_apex/health/ruled_behaviour.py` `receipt_from`
reports UNREACHED and CRASHED rulings *"(reported, not graded ...)"*, and its docstring says *"a survivor is
a candidate, 70% of which developers did not act on"*. The register row: *"19 binding rulings ... Each is a
candidate the ruled-behaviour lens names nightly and nobody has read"*.

1. Our own data: the lens over this tree at 363ca9e4 reads UNREACHED 13 and CRASHED 6, the same 19 ids the
   row names (measured below).
2. The failing thing's own docstring: *"It never calls a ruling ENFORCED ... a survivor is a candidate"*. The
   lens declares that a reader is owed; it holds no place where a reader's verdict is kept other than
   `declared_plants.DECLARED` (a plant) and a test that cites the ruling (a link).
3. Provenance and scope: A13's note, *"The 14 UNREACHED and 6 CRASHED are candidates for a reader, one by
   one, as R-ECON-1 was; only R-ECON-1 is routed to a verdict here."* Clause (c): the declared limit says no
   reading exists; it places no bound on how many of the 19 are holes. One of the two read so far was a
   real hole (R-ECON-1, CL-934).
4. Consumer: `scripts/run_health_checker.py` step 6t-c, one shadow receipt.
5. The store: `artifacts/ruled_behaviour/history.jsonl`, 333 rows, all run on 2026-11-20.
6. The ledger: addendum 1399 carries the residue as LEFTOVERS; no disposition of any of the 19.

The claim survives every step.

**CL-944, the claim with its file and quote.** `scripts/run_ruled_behaviour.py`'s docstring: *"py -3.14
scripts/run_ruled_behaviour.py --prereg SHA ..."*, a session's command. `ruled_behaviour.status` reads only
the record. Grep over `scripts/`, `tools/`, `adaptive_apex/` for `run_ruled_behaviour`: the only callers are
the module's own docstrings, `tools/fold_clusters.py` (a file list) and `governance/gate_report.py` (a census
entry). Nothing runs it.

1. Our own data (measured below): two of the 27 ASSERTED proofs were already STALE on this tree within
   hours of the record: R-CL-05 (`gut:scripts/loop_background.py::run_cell_pipeline`) and R-CL-23
   (`gut:scripts/loop_background.py::judge_survivor`). The receipt reads AMBER (SKIPPED in shadow).
2. Docstring: A13's pre-mortem item 4, *"The driver is never re-run, so every proof goes STALE. Mitigation:
   STALE is the alarm"*. The alarm names the decay; nothing answers it.
3. Provenance: the row was measured by A13 at 1f8a5816 (addendum 1399).
4. Consumer: the same receipt; a STALE ruling is AMBER until a session re-runs it.
5. The store: every one of the 333 rows was written by a session's command on one day.
6. The ledger: LEFTOVERS of 1399; no disposition.

The claim survives every step.

## Check what exists (S3)

`tools/capability_inventory.py --check` on `ruled_behaviour`, `aimed_plants`, `weekly_heavy`, `rerun`,
`stale_proof` (2026-11-20):

- `health/ruled_behaviour.py`, `scripts/run_ruled_behaviour.py`, `governance/declared_plants.py`: the lens,
  its driver and its declared plants (A13). The driver takes `--only`; it has no notion of what is DUE.
- `health/aimed_plants.py` + `scripts/run_aimed_plants.py` (CL-812): the same record-and-reader shape, also
  run by hand only. Not a re-runner.
- `health/release_promotion.py` `start_daily_attempt`: the one precedent for the nightly STARTING a long run
  DETACHED, only on the live tree (`live_tree.is_live_tree`), only when none is running, its log under
  `data/governance/promotion_runs/`. The shape CL-944 needs; its unit is a promotion, not a plant.
- `scripts/run_health_checker.py` `run_weekly_heavy`: in-process weekly checks; nothing that runs tests in
  an export.
- No module matches `stale_proof`; Glob of `adaptive_apex/health/*ruled*` and `scripts/*ruled*` by mtime
  returns only A13's three files.

## Own measurement, part 1 (drill step 10) — measured on this tree, 363ca9e4

Derived from data: `ruled_behaviour.status` over `governance/ruling_register.RULINGS` and the record.

| State | Count |
|---|---|
| UNCITED | 35 |
| ASSERTED | 25 |
| NO_SITE | 21 |
| UNREACHED | 13 (R-GOV-1, R-OM-4, R-VOC-4, R-EST-5, R-EST-14, R-COV-14, R-KILL-1, R-CL-12, R-CL-15, R-CL-22, R-CL-30, R-ECON-2, R-GIT-4) |
| NO_NODE | 7 |
| CRASHED | 6 (R-CER-1, R-TB-3, R-EST-1, R-EST-9, R-CL-17, R-CL-19) |
| STALE | 2 (R-CL-05, R-CL-23) |

The record: 333 rows (241 SURVIVED, 52 CRASHED, 40 ASSERTED) over three commits, all run on 2026-11-20.
It fingerprints or plants 206 distinct files. `git log --since=30.days` over those files: 218 commits on
21 active days, 4 to 29 a day; `scripts/loop_background.py` alone 54. So a hand-run record decays within a
day, and the lens has no way to tell a SURVIVED row on a changed site from one on an unchanged site: only
kills carry a test fingerprint, and a survivor is never re-read.

The same tree, read by `run_ruled_behaviour.plants_of` against the record (a scratch reading; the same
reading is the `due` function once built): 298 plants exist now, 297 are recorded, **1 has never been
planted** (`R-TB-1`, `gut:adaptive_apex/run_replay.py::main`, a citation that arrived after the run), and
**29 SURVIVED rows stand on a site that has changed since** (19 rulings, among them R-CL-12, R-CL-22,
R-CL-30, R-ECON-2, R-GIT-4, R-GOV-1 and R-TB-3 of CL-943's 19). The lens shows none of the 30: it reads
staleness on kills only. Hours after the record, the lens is already reading 2 stale proofs, 1 unplanted
citation and 29 survivors whose bytes moved, and only the first is visible.

## Differential (drill step 4)

For CL-944:

- **H1, no CADENCE.** Nothing starts the driver. Evidence: the grep above (no caller); every row is a
  session's run on one day.
- **H2, no SELECTION.** Even scheduled, a full run is about an hour of test time over four copies (A13's
  pilot, 3,582 s) and appends about 300 rows; nightly that is about 110,000 rows a year, most of them
  re-proving bytes that did not move, and it competes with the nightly's detached promotion attempt (also
  about an hour). Evidence: the record's size per run (297) and A13's timing.
- **H3, FRESHNESS READ ON KILLS ONLY.** `status` checks fingerprints only for ASSERTED and CRASHED rows; a
  SURVIVED row carries no test fingerprint and a new citing site or node is never compared with the
  record. Evidence: the 1 unplanted citation and the 29 survivors on moved sites above, none visible.

H1 alone would be closed by a cron line; the measurement shows H2 and H3 are what make a cron line either
too heavy (full runs) or blind (re-run only what the lens calls STALE, which misses 30 of 32 changes today).

For CL-943 (each of the 19 read against the four causes of `R-CL920` section "Differential", narrowed to
what a READER can find):

- **V1, WRONG BREAK.** A test enforces the ruled behaviour, but gutting the citing functions does not break
  what it asserts (R-EST-2's case). Remedy: a declared plant.
- **V2, HOLE.** No test in `tests/` asserts the ruled behaviour (R-ECON-1's case). Remedy: a test, and a
  declared plant that shows it failing without it; a fault through the door.
- **V3, NOT BEHAVIOUR.** The ruling governs a disposition, a location or a process no test reaches; the
  citations are pointers. Remedy: record the reading, so the lens stops naming it as unread.
- **V4, CRASH ONLY.** The citing nodes reach the code and assert nothing the ruling requires, or they do and
  the gut was too coarse to show it. Remedy: a declared plant that breaks the behaviour without crashing.

What separates them is a hand reading of each ruling against its sites and nodes, then a run of each
proposed plant through the driver on an export.

## Gap (R3)

**CL-944. Missing:** a rule for which recorded plants are DUE to run again, and something that runs
exactly those, unattended, and records them where the lens reads. **Today, in its absence:** the record is
renewed only when a session runs the driver by hand. Measured on this tree hours after the only runs: 2
kill-proofs STALE (AMBER, in shadow), 1 citation never planted, 29 survivors standing on bytes that moved,
the last two invisible.

**What the mechanism does that the check does not require.** The check is "the driver is re-run". The
mechanism (a) decides DUE per plant from what changed: a plant never recorded, a planted site whose bytes
moved, a citing node set or any of its test files that moved, or a proof older than a stated age; (b)
records the citing node set's fingerprint on every row, survivors included, so a survivor's bytes are
compared too; (c) starts one detached run a night only on the live tree, only when something is due and no
run is going, at below-normal priority, and writes to a live store (never the tracked
`artifacts/ruled_behaviour/history.jsonl`: CL-167, a daemon never writes a tracked file); (d) the lens reads
both records in order and reports the DUE count with ids, so a renewal that stopped is visible.

**CL-943. Missing:** a reading of each of the 19 survivors, and a place for each verdict the lens reads
(the declared plant, the linked test, or a recorded "not behaviour" reading). **Today:** the lens names the
same 19 every night and nothing distinguishes a read survivor from an unread one.

## Classification (drill step 6)

Not a HALT class for either row. A health lens born in SHADOW, a driver that breaks code only in an export
of a commit, a detached nightly start on the promotion attempt's own pattern, and declared plants each
quoting the ruling's own words: no money, venue, universe or compliance; no §51 or §46.3 amendment; no
append-only rewrite (the tracked record is only appended to by sessions, as before; the nightly writes a
new live store); no external send. The one new number, the age at which a proof is re-run whatever changed
(7 days, chosen a priori below), sits in a health lens, not a decision path. Self-resolved under Hussain's
2026-10-05 word on health-checker upgrades and carried as provisional **R-F256-1**. Any HOLE the reading
finds is a fault through the door; a test for it is engineering's.

## Pre-mortem (drill step 7)

Assume this failed in a month:

1. The nightly run competes with the promotion attempt and both time out; a timeout reads as a kill
   (`TIMEOUT`, an exception), so a survivor turns CRASHED falsely. Mitigation: below-normal priority, two
   workers, and a timed-out node graded as it is today (EXC, so never ASSERTED); the receipt counts
   timeouts so load shows.
2. The due set is always everything (a fingerprint that never matches, e.g. line endings), so each night is
   a full hour. Mitigation: fingerprints are LF-normalised (as `fingerprint` already is); a test pins that an
   untouched tree is due for nothing.
3. A dependency outside the fingerprinted files (a helper the test imports) changes the outcome and nothing
   re-runs it. Mitigation: the age rule bounds that window to 7 days.
4. The two records disagree on order, and an old session row hides a newer nightly row. Mitigation: rows
   carry `recorded_at` (the driver's edge clock, never read in grading) and the merge sorts on it.
5. The run starts from a worktree or an estate copy and writes a live store there. Mitigation: only on
   `live_tree.is_live_tree`, as the promotion attempt.
6. A reader's V3 verdict silences a ruling that later gains a reachable site. Mitigation: a V3 reading is
   recorded with the site and node fingerprints it was made on and lapses when they move.

## Simulation leg (drill step 13) and pre-registration (2026-11-20, A1; before any mechanism code)

No trading figure, threshold or policy moves, so no `mc_` gate with an R24 literal is owed; one health
policy number (the 7-day age) is chosen a priori. What is owed is proof that `due` and the starter tell
the cases apart. Pre-registered here, before the code:

- **World:** a synthetic repository in a temporary folder (A13's `tests/test_cl920_ruled_behaviour.py`
  world reused): a register, citing functions, citing tests, and a record. The whole population, no seed.
- **Plants (each must be named DUE with its own reason, and no other):**
  d1 a citing function added after the record: DUE `new`;
  d2 a recorded SURVIVED plant whose site bytes changed: DUE `site`;
  d3 a recorded plant whose citing node set gained a node, or one of whose test files changed: DUE `nodes`;
  d4 a recorded plant older than 7 days on unchanged bytes: DUE `age`;
  d5 a row with no node fingerprint (every row before this build): DUE `nodes`;
  d6 a newer row in the nightly store supersedes an older tracked row for the same plant, so a STALE kill
  re-proven tonight reads fresh.
- **Twins (must be silent):** e1 an untouched tree with fresh rows: nothing due; e2 a ruling that no longer
  binds: nothing due; e3 a CRLF copy of an LF site: not due; e4 the starter on a non-live tree, or with a run
  going, or with nothing due: no start.
- **Pass, chosen a priori:** 6 of 6 and 4 of 4 (amended below to 7 of 7 before any code). Anything less is a FAIL and the nightly start is not wired.
- **Plant added by the research (Shi, Bell & Marinov 2019, below):** d7 a node that passes the baseline,
  fails under the plant, and fails AGAIN on the untouched file put back is graded FLAKY for that run, never a
  kill, and the plant stays due.
- **Added before any code, from pre-mortem item 4 of R-CL920 (a renewal that stops is the decay this row
  names):** d8 plants are due and no row was renewed by the nightly in the last 2 run days: the receipt reads
  AMBER, "renewal stopped" (2 days, chosen a priori on the promotion attempt's own basis,
  `release_promotion.ATTEMPT_WINDOW_DAYS`: tonight's run starts after tonight's receipt); twin e5 plants are
  due and the nightly renewed a row yesterday: no alarm.
- **Pass, as amended before any code:** 8 of 8 and 5 of 5.
- **Scenario check against the research:** ReMT's "most efficient when successively applied to each and
  every version" is the nightly cadence over the changed set (d1-d3); Ojdanic et al.'s 81% of commit-relevant
  mutants outside the change is the dependency the fingerprints cannot see, bounded by the age rule (d4);
  the long-standing-mutants study's 52% degradation is why a reused row is re-checked against its bytes
  rather than trusted (d2, d3, d5); Shi et al.'s 5-point run-to-run variation is d7. Equivalence does not
  arise as a grade (as in R-CL920).

**Simulation leg (planted run):** tests/test_f256_ruled_behaviour_rerun.py

## Research, graded (drill step 8; research leg, 2026-11-20)

The leg could not reach four primary PDFs (ReMT, the ICSME 2020 paper, Shi 2019, Cachia 2013). Nothing it
read has a replication it fetched, so no row is A; a peer-reviewed full text without one is E here, as the
scale requires. The two A rows on what a kill and a survivor mean are R-CL920's (Niedermayr 2016,
Vera-Perez 2019, full text there) and are not re-read.

| Grade | Source | Depth | Finding | Bearing |
|---|---|---|---|---|
| B | Petrovic, Ivankovic, Fraser & Just, "Practical Mutation Testing at Scale" (Google staff and two academics: they built and run the system they evaluate), arXiv:2102.11378 | full text | *"Mutants are only generated for lines that are changed."*; per snapshot *"we rerun mutation testing on the new code and report new mutants"*; 776,740 changelists; nothing on reusing results across snapshots | renew on change, per change, is practised at scale; it says nothing about decay of old results |
| E | Zhang, Marinov, Zhang & Khurshid (2012), ReMT, ISSTA | second-hand, through the full text of arXiv:2104.10865 (Seshat) section 5.4 | *"reuses mutation testing results from the previous version and selects only the subset of tests that are affected by the latest change"*; *"most efficient when successively applied to each and every version: if intervals become longer, changes will accumulate"*; sound only if the test selection is | reuse is sound only with a sound selection; renew often |
| E | Seshat, arXiv:2104.10865 | full text, unreplicated | predicts kill matrices *"with the average F-score of 0.83 for versions that are up to years apart"* | a prediction, not an execution; not used |
| E — **argues the other way** | Ojdanic, Soremekun, Degiovanni, Papadakis & Le Traon, arXiv:2112.14566 | full text, unreplicated | *"Most (81%) commit-relevant mutants are outside of developers' committed changes"*; *"it is highly pertinent to test the interaction of committed changes with the rest of the unmodified program."* (Java, 5 projects, 288 commits) | selecting only on the planted file misses most change effects: the age rule |
| E — **argues the other way** | "Keeping Mutation Test Suites Consistent and Relevant with Long-Standing Mutants", arXiv:2212.11762 | full text, unreplicated | *"on overage, 52% degrade"* (source's spelling); *"re-compute mutant suites per release ... makes mutation results inconsistent"* | neither blind reuse nor blind regeneration is clean: re-check each kept row against its bytes |
| E | Shi, Bell & Marinov (2019), ISSTA | abstract | *"mutation scores vary by 5 percentage points on average between repeated executions"*; *"Almost all modern software projects have some flaky tests."* | a kill must be re-checked on the untouched file: d7 |
| E | Cachia, Micallef & Colombo (2013), ENTCS 294 | abstract | *"incremental mutation testing ... leverages the iterative nature of agile development"*, results *"preliminary"* | context only |
| C | Stryker documentation (sells nothing measured; a tool's own spec) | full page | a Timeout mutant *"is counted as "detected""* | the load trap: a timeout must never read as an assertion kill (already EXC here) |

No source gives a cadence in commits per day; the 7-day age is chosen a priori (below), not sourced.

**Agreement:** (preliminary, before the build) the code (a record renewed only by hand, staleness read on
kills only), the vault (CL-944: a proof can only go stale) and the research (renew on change; reuse is sound
only with a sound selection; most change effects lie outside the changed file; flaky runs move scores) agree
that renewal must be scheduled, selected on change, re-checked against its bytes, and bounded in age. They
disagree on whether the changed file alone selects soundly: ReMT and Google select on the change, Ojdanic et
al. say 81% of what a change affects lies elsewhere; decided by selecting on the change AND an age bound.

## Pre-registration amended for CL-943's reading record (2026-11-20, A1; before its code)

The 19 were read (section below). Two are V3: no plant can stand because the ruling governs no code
behaviour. Without a record of that reading the lens names them UNREACHED every night, read or not.
Mechanism, pre-registered before its code: a READING in `governance/declared_plants.py` (`READINGS`), each
quoting its ruling's own words, saying why no plant applies, and naming the citing sites and nodes it was
made on. Plants for `tests/test_f256_ruled_behaviour_rerun.py`:

- r1 a ruling with no kill and a standing reading reads `READ_NO_BEHAVIOUR`, counted with its id, not graded;
- r2 the same ruling after a NEW citing node or site appears reads UNREACHED again (the reading lapses: it
  was made on other links; pre-mortem item 6);
- r3 a reading whose quote is not the ruling's words is refused, the receipt AMBER, as a declared plant;
- twin s1: a reading never hides a kill: a ruling with a fresh ASSERTED proof reads ASSERTED whatever.

Pass: 4 of 4.

## Own measurement, part 2: the 19 read by hand (drill step 10) — measured on an export of 363ca9e4

Four readers (each read-only, one per group of about five rulings) read every ruling's text, its citing
functions and its citing nodes, then searched `tests/` beyond the citing nodes. Each proposed plant was then
run by me through the driver's own `run_job` on an export of 363ca9e4, untouched baseline first (a scratch
runner calling `scripts/run_ruled_behaviour.py` with the candidate plants; nothing recorded). **22 of 22
proposed plants were killed by ASSERTION; none was refused** (every quote is the ruling's own words).

| Ruling | Was | Verdict | Where the ruled behaviour really lives | Enforcing node (cites the id?) |
|---|---|---|---|---|
| R-OM-4 | UNREACHED | V1 | `RegimeCall.declared_regime` (no citation) | test_regime_assess_seam empty-window node (no) |
| R-VOC-4 | UNREACHED | V1 | literals inside `regime_estimator._distribute` | test_regime_estimator single-asset node (section comment only) |
| R-EST-5 | UNREACHED | V1, 2 plants | the 250-bar floor in `parameter_store` and `regime_estimator` | test_parameter_store (names it `r_est_5s`), test_f60_regime_window (module prose) |
| R-EST-14 | UNREACHED | V1 | `regime_recorder` `live_eligible` | test_regime_wiring_stage_one, 2 nodes (section comment) |
| R-KILL-1 | UNREACHED | V1 | `hansen_spa.spa_test` (no citation) | test_hansen_spa noise node (no) |
| R-CL-12 | UNREACHED | V1 + a HOLE (CL-959) | `forward_feedback.attribute`'s crossing test; the ORDER pinned by nothing | test_forward_feedback, 3 nodes (no); new node for the order |
| R-CL-15 | UNREACHED | V1 | `robustness_gate.assemble` (module-level citations only) | test_robustness_gate F28 node (yes) |
| R-CL-22 | UNREACHED | V1, 2 plants | `data_gate.evaluate`'s estimate; `pilot_test.run_pilot`'s outcome | test_cl937 twin (yes); test_pilot_test (yes and no) |
| R-CL-30 | UNREACHED | V1 | the judge modules' SOURCE (no stamp import) | test_overlay_adoption judge node (yes) |
| R-ECON-2 | UNREACHED | V1 | `config/system.yaml` `edge_realization_haircut: 0.5` | test_cl115 and test_cited_values (yes) |
| R-GIT-4 | UNREACHED | V1 | `session_binding.check` (no citation) | test_session_binding, 5 nodes (module prose) |
| R-CER-1 | CRASHED | V4 | the retired branch of `apex_harness_m11.classify` | test_decline_evidence (yes), test_domain_c_rulings (no) |
| R-TB-3 | CRASHED | V4, 2 plants | the admissibility moment in `bar_completeness`; staleness in `aligned_series_replay` | test_bar_completeness, test_aligned_series_replay (no) |
| R-EST-1 | CRASHED | V4 | the window handed over in `RegimeAssess.assess` | test_regime_assess_seam, test_regime_wiring_stage_one (no) |
| R-EST-9 | CRASHED | V4 | the forward recursion in `regime_filter.filtered_probabilities` | test_regime_filter second-step node (no); the statsmodels oracle node is SKIPPED here |
| R-CL-17 | CRASHED | V4, 2 plants | the embargo in `selection_overfit` and `holdout_discipline` | test_f01, test_cl140 (yes) |
| R-CL-19 | CRASHED | V4, 2 plants | worse-of in `drawdown_limit.calculate`; the wiring in `stopout_distance` | test_regime_lag_and_drawdown_limit, test_stopout_distance (yes) |
| R-GOV-1 | UNREACHED | V3 | the ruled thing IS a test (the conformance check and its own negative control) | n/a: recorded as a reading |
| R-COV-14 | UNREACHED | V3 | a rule for how tests are WRITTEN | n/a: recorded as a reading |

So of 19 survivors: **15 were enforced all along by a test the lens could not link or a break it did not
make** (Vera-Perez's finding, here 15 of 19), 2 govern no code behaviour, and **1 held a real hole: R-CL-12's
order (CL-959, logged through the door, vault 9d885574)**, replayed by me: `DIAL_ORDER` reversed, 27 of 27
nodes passed. Together with A13's two (R-EST-2 enforced, R-ECON-1 a hole), 2 of 21 survivors read were holes.

**Stated limits of the reading.** (1) A ruling now ASSERTED by one plant may hold other clauses no plant
breaks: R-CL-17's rolling held-out window and downside correlation, R-CL-19's shadow status and per-class
estimator config, R-CL-22's known-knowns wording, R-EST-5's out-of-sample selection, R-EST-14's
decision-boundary clause (stage two, not built). The lens grades per ruling, not per clause. (2) R-EST-9's own
validation, the statsmodels oracle, is SKIPPED where statsmodels is absent; the plant is killed by the
non-citing second-step node instead. (3) R-EST-9's id also names an unregistered "calibration haircut" in
`runtime/regime_forecast.py`; `testing/cited_values.py` already records it ("One id, two rulings; the haircut
is absent from the register"), so it is not re-logged. (4) R-EST-14: `pipeline.py` writes a field named
`regime_live_eligible` from call uncertainty, not the diagnostic; its own comment says it is "NOT a claim that
the regime is tradeable", so on R4's step 2 (its own docstring) it is not routed as a defect here.

## Reconciliation (drill step 9)

- **Code:** the lens reads staleness on kills only and nothing renews the record; the generic gut misses a
  behaviour held in an uncited function, a constant, a config value or a signature.
- **Vault:** CL-943 asks for the 19 to be read; CL-944 says a proof can only go stale. R-CL920's pre-mortem
  item 4 named the decay and left its answer to a hand.
- **Research:** renew on change (Google, B; ReMT, E), reuse only against a sound selection, most change effects
  lie outside the change (Ojdanic, E), flaky runs move scores (Shi, E); survivors are mostly not holes
  (Vera-Perez, A, via R-CL920).

**Where they disagree, and why.** The vault row reads the 19 as possible holes; the reading found 1 of 19, as
the A row predicts (a survivor is a candidate). An unbuilt intent: the citation was meant to point at the
enforcing test and in 15 of 19 it points beside it; the declared plant is the link the citation failed to be.
The research selects on the change; our own data says the change selection alone sees 2 of 32 changes the
lens cares about (the kill fingerprints) unless survivors and node sets are fingerprinted too.

## Build (2026-11-20, session A1; pre-registrations 80a380f5 and 1fcee00b)

- `adaptive_apex/health/ruled_behaviour.py`: `plants` (the one owner of what a plant is; the driver's
  `plants_of` reads it), `nodes_fingerprint`, `due` (new, flaky, site, nodes, age), `merged_rows` and `records`
  (the two records in recorded order), FLAKY ignored by `status`, `Reading` honoured by `status` as
  READ_NO_BEHAVIOUR only on its own links and never over a kill, `refused` checks readings, the receipt reports
  DUE and turns AMBER on a stopped renewal, `start_due_rerun` and `running_rerun`.
- `scripts/run_ruled_behaviour.py`: `fp_nodes` on every row, the flaky re-check on the untouched file,
  `--due`, `--record`, `--state`, `recorded_at` at the edge.
- `scripts/run_health_checker.py` step 6t-c: the detached nightly start after the receipt.
- `adaptive_apex/governance/live_stores.py`: `data/health/ruled_behaviour/` a writer-owned prefix (E), its state
  file (M) and log (L) by exact entries, so the nightly's exclude ignores them at birth.
- `adaptive_apex/governance/declared_plants.py`: 23 new declared plants (the 22 verified and CL-959's order
  plant) and 2 readings.
- CL-959: `tests/test_forward_feedback.py::test_when_two_causal_dials_are_crossed_the_earlier_in_f28_order_names_the_cause`
  (RED under the reversed order, green as built; file 13 collected before, 14 after).

## Results against the pre-registrations at 80a380f5 and 1fcee00b

- **Plants and twins** (`tests/test_f256_ruled_behaviour_rerun.py`, 17 nodes): d1 new, d2 site, d3 nodes, d4 age
  (due at 7 days, not at 6), d5 nodes, d6 the nightly row supersedes the older session row whichever file is
  read first, d7 FLAKY and still due, d8 renewal stopped AMBER; e1 nothing due, e2 the unbound ruling never due,
  e3 CRLF not due, e4 no start off the live tree, with nothing due, or beside a live pid, e5 a renewal last night
  GREEN; r1 READ_NO_BEHAVIOUR, r2 lapses on a new node and on a new site, r3 a false quote refused and AMBER,
  s1 a reading never hides a kill. **8 of 8, 5 of 5, 4 of 4: PASS.** 13 were RED on 363ca9e4 and r1-s1 RED
  before the reading code.
- **The live record** (`scripts/run_ruled_behaviour.py --prereg 80a380f5 --commit 245af6d6 --due --only` the 19,
  R-CL-12's new plant, the 2 stale and the 1 unplanted, 2026-11-20): due 126 plants, baseline 113 nodes, 112
  passed, 0 not green; 126 rows recorded (ASSERTED 26, CRASHED 21, SURVIVED 79), every declared plant ASSERTED,
  no FLAKY. The lens over this tree then reads **ASSERTED 44 (was 25), UNREACHED 0 (was 13), CRASHED 0 (was 6),
  STALE 0 (was 2), READ_NO_BEHAVIOUR 2**, NO_NODE 7, NO_SITE 21, UNCITED 35. It reads AMBER (SKIPPED in shadow)
  on "renewal stopped": 195 plants of other rulings are due because their rows predate the node fingerprint;
  the nightly's first renewal takes them (about an hour, once), and the reading turns GREEN when it lands.

**Agreement:** the plants (17 of 17), the live record (19 survivors converted, 22 of 22 declared plants killed
by assertion, 0 flaky) and the research agree: a survivor is mostly a link the citation failed to make (15 of
19 here, as Vera-Perez found), a renewal selected on change must also fingerprint what survived and be bounded
in age, and a flake must be re-checked before it counts. They disagree twice, and both are recorded: the
change-only selection of ReMT and Google against Ojdanic et al.'s 81% outside the change (decided by the age
bound), and the vault's reading of the 19 as possible holes against the reading's 1 of 19 (CL-959, built).
