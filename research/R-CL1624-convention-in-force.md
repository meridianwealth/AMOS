# R-CL1624 — creation reads the convention version IN FORCE on its run day, and every spawn path reads it

F17-CREATION-FEEDBACK-CIRCUIT / CL-1624, CL-1625. Session A10, worktree wt-A10, 2026-12-23. Fault rows: logged
by A1 (F67, R-CL1131-1 applied) at bc6d96f76, drafts `research/data/R-CL1131/fault_draft_spawn_effective.json`
and `fault_draft_book_spawn_paths.json`, eng, needs_ruling no, owner A10. The two rows joined F17 after its
close F17-20261223T012617Z-636 was queued; amos-assistant cancelled that close under the join rule.

## Route (R4)

**The claim, with its FILE and QUOTE.** `adaptive_apex/research/family_convention.py` `convention` (base
e52f3c115):

    entries = (versions or {}).get(family)
    if entries:
        e = entries[-1]

and `scripts/loop_background.py` at every creation site, e.g. `judge_survivor`:
`_conv = fs.cell_convention(rs, family, inst_key, interval, _conventions())`. Against it,
`adaptive_apex/testing/averaged_position.py` `convention_as_of`: *"a version whose `effective` date is after
`on` was not what the judge ran"*, filtering `effective <= on`.

1. **Our own cached data.** `config/family_conventions.yaml` holds the first ruled versions the record has
   ever carried: stoch_rsi and breakout version 2, `ruling: ADD-1926`, `effective: '2026-12-24'`. Measured on
   this tree (`research/data/R-CL1624/measure.py`, output `measure_2026-12-23.json`): on 2026-12-23, creation
   at the base reads version **2** for both families while the forward (CL-663) reads version **1**. The two
   owners disagree on both families on the day before the effective date.
2. **The failing thing's own docstring.** `convention`: *"The convention the next spawn of `family`
   carries"*, with no date in its signature. `_conventions`: *"the versions the record holds, read once per
   process"*. So a version takes effect at the next process start. The config's own header says the opposite:
   *"Effective the day after the ruling, so every row admitted before it keeps the legacy form"*.
3. **Provenance and its scope.** ADD-1926 (R-CL1131-1) set the effective date, and CL-663 set the forward's
   rule. Clause (a) applies: two owners of "which version applies on day D" contradict, and the contradiction
   IS the finding.

**The step that answered: 1**, our own record and its measurement, with the code read at 2. CL-1625's claim
(the book's candidate `rs.GRIDS[family][1]` and `E_FIELDS[family]` read directly by seven scripts) answered at
the same step: a read of the named lines, and a structural scan (below) that found **two more** sites the draft
did not name (`loop_open_universe.py` main, `loop_kk_queue.py` `_screen_carry`'s spawn).

## Differential (two or more candidate gaps, and the evidence that separates them)

- **H1. The resolver has no day.** `convention` cannot answer "which version on D", so no caller could pass one.
- **H2. The callers dropped a day the resolver had.** Separating evidence: the resolver's signature at the base
  is `convention(family, grids, versions=None, over=None)`. No day parameter exists, so H2 is false. The forward
  built its own filter (`convention_as_of`) because the owner had none: a second copy of the filter.
- **H3. Only the hub is affected.** Against: the AST scan in the plant finds `GRIDS[..][1]` or `E_FIELDS[..]`
  reads in seven scripts besides the hub (CL-1625). Those paths ignore every version, dated or not, so they are
  a separate gap with the same consumer.
- **H4. No live leg moves, so nothing is wrong.** The draft says rows admitted since CL-663 store their judged
  params. That bounds the forward, not creation: clause (c). A declared "no live leg moves" explains the
  absence of a live harm. It does not bound what creation spawns and records from a version not yet in force.

## Gap (R3)

**What is missing:**
- One owner of "the record as it stood on day D", read by creation, the forward and the yearly check alike.
- One reading of a spawn's candidate and §E fields that every creation path outside the hub uses.

**What the system does today in their absence:**
- A ruled version takes effect at the next process start, not on its ruled day. Creation can spawn and judge a
  rule the record says was not yet in force, while the forward and the mechanism check read the earlier one.
- Eight scripts spawn, screen or re-judge the book's candidate and record the book's E9 whatever is ruled.
  `run_presample_rejudge` crashed on that before F67, and the rest silently run the unruled form.

## Classification

- Not money, a venue order, the universe or compliance, and not a §51 or §46.3 amendment.
- No append-only file is rewritten.
- No external send.
- **No new number in a decision path.** The day already exists at every site (`run_on`, `as_of`); the
  effective dates are ADD-1926's.
- eng, needs_ruling no, as logged. **The build proceeds.**

## Pre-mortem: "this fix failed in a month; why?"

1. **A re-judge of a row judged before a version is re-run after it**, on the new version. `run_bound_rejudge`
   says *"only the delay changed"*. This build reads the version in force on the day the judge sweeps
   (`as_of`), so the candidate is always in the judge's own grid (a straddle would raise StopIteration, as
   `run_presample_rejudge` did before F67). Across a version change, "only the delay changed" therefore does
   not hold. **No worse than the base**, which read the newest version. Recorded as a LIMIT, not built: honouring
   it needs the judge to take a convention day apart from its run day.
2. **A caller passes no day.** Undated still reads the newest (CL-663's pin). The plant fails on any creation
   call of `_conventions()` or `cell_convention` with no day, in the hub and the eight scripts.
3. **A new spawn script is written with `rs.GRIDS[family][1]`.** Only the hub and the eight named scripts are scanned. A new
   script is outside the plant: the LIMIT of a per-file scan.
4. **The process clock is not the run day.** The day is `run_on`, the loop's own decision date (S8), never the
   wall clock. A long-running process crossing midnight reads the new version on its next cell's `run_on`.
5. **The yearly check proposes against the wrong version.** It now reads the version in force on its own
   `run_on` (`family_convention.step`), the same day every other reader uses.

## Research, graded (addendum 411; full text only, addendum 1833)

Both pages were fetched on 2026-12-23 and read; the Feature Toggles page was read through its first ~40,000 of
59,079 characters (the rest was not read verbatim and is NOT USED).

| Grade | # | Source (full text) | Quote, verbatim | What it does not cover |
|---|---|---|---|---|
| **B** (Thoughtworks consultant; sells consulting and books on enterprise patterns) | R1 | Martin Fowler, "Effectivity", 2004-03-07, https://martinfowler.com/eaaDev/Effectivity.html | *"Add a time period to an object to show when it is effective."*; *"any query that wants to look at current information needs to add a clause in its logic to test the effectivity range."* | No ruling step and no scheduled activation of a configuration |
| **B** (as R1; Pete Hodgson, consultant) | R2 (other way) | Pete Hodgson, "Feature Toggles (aka Feature Flags)", 2017-10-09, https://martinfowler.com/articles/feature-toggles.html | *"Managing toggle configuration via source control and re-deployments is preferable"*; *"needing to roll out a new release in order to flip an Ops Toggle is unlikely to make an Operations person happy."* | Has no concept of a configuration with a future effective date |

The same grades, keyed by grade:

| Grade | Rows | Interest named |
|---|---|---|
| B | R1 | Martin Fowler, Thoughtworks: sells consulting and books on enterprise patterns |
| B | R2 | Pete Hodgson, consultant; published on Thoughtworks' Fowler site |

No peer-reviewed source was read, so **nothing is graded A**. The decision rests on our own record and on
CL-663, a settled ruling of this estate. R1 shapes it: an effectivity range has to be tested by EVERY query that
reads current information, which is exactly the clause creation lacked. R2 argues the other way: a change taking
effect when its release is deployed is a respected practice. Under CL-244 a ruled version reaches the loops only
through a release, so the two compose: the release carries the record, and the record's own date decides the
day. R2 does not cover a dated record, so it does not argue for ignoring one.

## Reconciliation (code, vault, research)

- **Code** (what runs): the resolver takes the newest entry; the forward filters by date in its own copy.
- **Vault and ledger** (what was ruled): CL-663 ruled the forward's dated reading; ADD-1926 ruled an effective
  date and its own header says rows before it keep the legacy form. **The dated reading was ruled twice and
  built once**, in the forward's private copy: an unbuilt intent, one of addendum 411's three causes.
- **Research:** R1 says every reader of current information tests the range. R2 says release-time activation is
  legitimate; under CL-244 that is the release carrying the record, and the record's date still governs.

The build moves the filter into the owner (`family_convention.in_force`) and makes the forward's copy delegate
to it, so there is one copy.

## Own measurement (this tree and the live store)

Derived from data: `config/family_conventions.yaml` (the ruled record) read by `research/data/R-CL1624/measure.py`,
output `research/data/R-CL1624/measure_2026-12-23.json`:

| family | day | creation at base | creation with the build | forward (CL-663) |
|---|---|---|---|---|
| breakout | 2026-12-23 | 2 | 1 | 1 |
| breakout | 2026-12-24 | 2 | 2 | 2 |
| stoch_rsi | 2026-12-23 | 2 | 1 | 1 |
| stoch_rsi | 2026-12-24 | 2 | 2 | 2 |

Undated `_conventions())` calls in `loop_background.py`: 4 at the base (plus two through `cell_convention` with
no day), 0 with the build. **Not live:** the record and ADD-1926 are not in the adopted release
r20261207-0ba5bb7 (CL-244), so no standing loop has spawned version 2 early. The build lands before the
release that carries the record.

## Plants and simulation leg

`tests/test_cl1624_convention_in_force.py`, 28 tests.

**Plants**, run on the base e52f3c115, all RED there:
- `test_red_the_day_before_effective_creation_reads_version_1` and
  `test_red_the_cell_convention_the_day_before_is_the_book`: the resolver had no day.
- `test_red_in_force_drops_a_version_not_yet_effective`, `test_red_the_last_fix_is_never_a_future_convention`.
- `test_red_no_creation_path_reads_the_record_undated` (AST scan, the hub and the eight scripts): RED on
  loop_background (six lines), run_bound_rejudge, run_presample_rejudge.
- `test_red_no_spawn_path_reads_the_book_candidate_or_e_fields` (AST scan): RED on seven of the eight scripts (all but `run_presample_rejudge`, fixed in F67).
- `test_red_the_loop_reads_the_record_as_of_its_day`.
- `test_red_the_judged_row_replay_reads_the_record_on_its_run_day`: `adaptive_apex/research/pit_replay.py`
  `replay_judged` resolved the row's convention basis undated with `run_on` in hand. Found by the break test's
  AST walk (below), outside the scripts scan, and fixed in the same build.

On the base the three twins that pass `on=` also fail, as a TypeError: the keyword did not exist
(`research/data/R-CL1624/plants_on_base_e52f3c115.out`: 19 failed, 9 passed).

**Twins**, the paths that must not move:
- `test_green_on_the_effective_day_creation_reads_the_ruled_version`;
- `test_green_undated_still_reads_the_newest` (CL-663's pin);
- `test_green_the_forward_and_creation_agree_on_every_day`;
- `test_green_a_family_with_no_versions_reads_the_book_on_any_day`.

**Simulation leg (planted run):** tests/test_cl1624_convention_in_force.py

**Simulation leg, gates re-run.** No figure, threshold or policy moves: the day a ruled version takes effect
moves from the next process start to its ruled date. The existing convention tests are re-run unchanged:
`tests/test_cl50_convention_circuit.py`, `tests/test_cl671_scoped_convention.py`,
`tests/test_cl663_params_provenance.py`. **Scenarios the research covers and this build does not:** R1's
retroactive correction (a version whose `effective` is later restated). The record has no such entry, and the
loader refuses an entry without a ruling.

## Break-test before adopting (drill step 14)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** none apply. No model is fitted and
  no threshold is chosen.
- **Cost differences:** none. No cost is read differently.
- **A settled ruling it re-opens:** none. It carries CL-663's dated reading to creation and honours ADD-1926's
  effective date. CL-663's undated pin is kept and tested.
- **An existing module it duplicates:** it REMOVES one: `convention_as_of`'s private filter now delegates to
  `family_convention.in_force`. `loop_kk_queue.e_fields_for` reads its own book plus
  `loop_background.ruled_form` (F67), and copies neither.
- **Tests whose fakes model `loop_background`:** `tests/test_f153_rerun.py`,
  `tests/test_cl814_convention_recheck.py` and `tests/test_cl814_2_attributable_pair.py` gained the two new
  members of the interface (`spawn_candidate`, `e_fields_for`). Source anchors in
  `tests/test_f88_creation_form.py`, `tests/test_cell_prediction.py` and
  `tests/test_cl96_boundary_owner_callers.py` followed the dated spelling, each with a dated note; the order or
  property each asserts did not move. Collected counts unchanged (25, 19, 7, 12, 48, 10).

## What the mechanism does that the check does not require (R3)

- The yearly convention check (`family_convention.step`) and the replay's last-fix label (`family_fixes.last_fix`
  through `_conventions(run_on)`) read the same dated record, so a version not yet in force is neither proposed
  against nor counted as a fix the run has seen.
- `form_record` records the §E form of the version in force on the judged day, so a row's recorded form matches
  the rule it was judged on.
- Every re-judge reads the candidate through the same owner as its judge's sweep, so the candidate is always in
  the grid: the StopIteration `run_presample_rejudge` hit cannot recur on another script.

**Agreement:** our record, the code and the research agree:
- the record: ADD-1926 sets 2026-12-24 and the config says rows before it keep the legacy form;
- the code: CL-663's forward already reads by date, and the measurement shows creation disagreeing with it on
  both families on 2026-12-23 and agreeing with the build on both days;
- the research: R1, every reader of current information tests the range.

**They disagree** on activation: R2 says deployment is a legitimate activation point. Under CL-244 the release
carries the record, so both hold. The re-judge LIMIT (pre-mortem 1) remains.

**Readers the build leaves, named by the AST walk** (`research/data/R-CL1624/bt_ast_walk.out`, 58 files with a
book or undated read, of which all but six are `mc_` or `measure_` measurements of the book):
`scripts/break_t1_paper.py`, `scripts/probe_intraday_50.py` and `scripts/run_rule_bench.py` measure the book's
rules as such. `scripts/replay_cl219_passes.py` and `scripts/replay_decisions.py` replay past decisions on the
book's candidate and spawn nothing: they are LEFTOVERS (a replay of a registry leg should read the row's own
derivation, CL-663, which is a different row's question). `family_scope.scoped_candidate`, the version-1 branch
of `averaged_position.derived_params` and `_conventions`' own cache read ARE the owners.

### Break test F17-CREATION-FEEDBACK-CIRCUIT#2
- attack the check's own claim :: `research/data/R-CL1624/bt_ast_walk.py` (output `research/data/R-CL1624/bt_ast_walk.out`): the plant's scan does NOT catch an aliased `g = rs.GRIDS; g[family][1]`, `getattr(rs, 'GRIDS')[family][1]` or `grid, c = rs.GRIDS[family]` (all three false); none of the three spellings occurs in the eight scripts, and the gap is the per-file scan's stated LIMIT
- include files I did not write :: `tests/test_cl663_params_provenance.py`, `tests/test_cl50_convention_circuit.py` and `tests/test_cl671_scoped_convention.py` (the forward's and the convention circuit's own tests), green inside the focused set of 49 files: 832 collected, 827 passed, 4 deselected, 1 peer red
- vary the world size :: `research/data/R-CL1624/bt_world.py` (output `research/data/R-CL1624/bt_world.out`): a three-version record over 150 days, the build wrong on 0 days; the base's undated read wrong on 90
- try the obvious fix and show it is wrong :: `research/data/R-CL1624/bt_world.out`: filtering the record once at process start (the obvious fix, one line in `_conventions`) is wrong on 120 of 612 process-days in the same world, because a process outlives the effective date; the build filters on each site's `run_on`
- run it where I did not write the tests :: `py -3.14 tools/suite_time.py select --paths <the 13 build files> --run`, the closure set, recorded in addendum 1968
- reproduce on the unchanged code first :: `research/data/R-CL1624/plants_on_base_e52f3c115.out`: the plants run on a `git archive` of base e52f3c115, 16 plants RED
- walk it on the AST, not on a string :: `research/data/R-CL1624/bt_ast_walk.out`: every `GRIDS[..][1]` read and undated convention call across scripts/ and adaptive_apex/; it found `adaptive_apex/research/pit_replay.py:782`, fixed in this build
