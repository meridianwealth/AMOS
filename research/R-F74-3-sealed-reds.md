# R-F74-3 — two standing reds that failed every close: a planted T2 world that read the live cache (CL-1600), and a blast check only the ledger's last writer could pass (CL-1628)

F74-STANDING-REDS-UNOWNED #3, rows CL-1600 and CL-1628, session A6, worktree wt-A6, 2026-12-23. Both logged by
A6 (K12, `eng | no`). Base f18fbdb59. The close F74-20261214T221014Z-528 keeps its place (CL-1001).

## Route

**CL-1600.** The claim, with its file and quote: `tests/test_cost_dial.py`
`test_planted_pass_the_runner_resolves_refuses_and_reads_the_rate_dial` reads
`assert 1194.475550578 == 1600.0 ± 0.0016` in the close queue's linked tree and passes in wt-A6.
- Step 1 (our own cached data) answered. 1600 / 1194.4755 = 1.33950, a GBPUSD rate.
- Step 2 (the failing thing's docstring): `tests/t2_screened_world.py` says a plant "points the runner at its own world
  through `SCREENING_ROOT` and `SPREAD_ROOT` ... so it never reads the tree's stores".
- Step 3 (provenance): `scripts/t2_live_run.py` `_gbp_usd` reads
  `cached_gbp_rate("USD", on=day, cache_dir=REPO / "data" / "cache")`, added by F68 / CL-1185 (59ef49d2, A2,
  2026-12-22).

That path is a literal the world cannot redirect. It is linked onto the live cache in the close's tree and empty in an unlinked worktree. So the row's
own "ENV" reading (the close's red-cause pass) was wrong: it is a test-isolation defect, and R4 clause (b)
applies (the ENV label explained nothing).

**CL-1628.** The claim, with its file and quote: `tests/test_fix_blast.py` reads
`arts = sorted(folder.glob("*.json"))` and `res = json.loads(arts[-1]...)`, and asserts the names against
`text[text.rindex("\n## Addendum "):]`. Step 2 (the test's own docstring): "The newest blast artifact's moved
questions must each appear in the newest addendum". Two owners disagree (R4 clause (a)): the test means the
addendum of the commit whose blast it is, while the code reads whoever wrote last. And "newest" by file name is not newest by
anything: `f236_*` sorts after `cl*` and `2026-*`.

## Check what exists

- `tools/capability_inventory.py --check "cache seam"` and `--check "state coupled"`: no seam for the T2 runner's
  cache. `scripts/fix_blast.py` already carries `STATE_COUPLED` (exact names, F20 / CL-1068) and `set_aside`, so
  the build extends those and adds no second mechanism.
- `tests/t2_screened_world.py` is the existing sealing helper. The build extends it rather than adding a
  per-test patch.

## Differential

CL-1600:
1. **The planted world misses one store** (the fx cache), so the fix would be to patch `_gbp_usd` in the one test.
   Evidence against: the runner names `data/cache` literally in SIX places (lines 326, 1075, 1329, 1364, 1407,
   1542 at f18fbdb59) and `data/live` in one (1201). A one-test patch leaves the other plants able to read
   the live series cache the same way.
2. **The runner has no seam for these two stores at all** (chosen). Evidence for: every other store it reads is
   a module constant a plant repoints (`REG`, `TELEMETRY`, `PARITY`, `ENVELOPE`, `PASSES`, `SCREENING_ROOT`);
   these seven reads are the only exceptions.
3. **The close's linked layout is wrong** (the row's first locus). Evidence against: the linked tree is the
   estate's ruled layout for the close (CL-244). A test must pass in it; the layout is not this row's.

CL-1628:
1. **Newest by file name, rather than newest by commit**: sort by `run_on` or mtime instead. Evidence against: any
   ordering still binds one record to whichever addendum is last, so the peer-inherits-red failure remains.
2. **Bind each record to the ledger text that cites it** (chosen). Evidence for: the 402a4214 record was named in
   full by addendum 1939 and its dated note (b82b4862). It went red only when a later addendum by someone else became
   "newest".
3. **Board rows are noise the blast should set aside** (chosen, beside 2). Evidence for: f236_402a4214 has
   `moved` empty and 55 `HC.governance.assignments.*` rows in appeared/vanished, all SKIPPED on both sides.

## Gap

- CL-1600: missing, a seam for the T2 runner's cache and order-journal reads. Today a planted T2 world reads the
  tree's live GBPUSD and series cache through the link in the linked tree, and nothing in a worktree. So a planted
  verdict depends on the tree, and every queued close fails check T on it.
- CL-1628: missing, a binding from a blast record to the ledger text that cites it, and a family-level
  state-coupled set-aside. Today only the newest record by file name is read, against the newest addendum, so a
  session passes only while it is the ledger's last writer. The names it demands are board noise.

## Classification

Engineering, inside the delegation interval. CL-1600 changes no production path: `CACHE_DIR` and `LIVE_DIR`
equal the literals they replace. No money, order, universe or compliance is touched, and no new number is added in a decision
path. The test's `CUTOVER` is a test-side scope date, chosen a priori, and not a decision figure. No amendment
and no append-only rewrite.

## Pre-mortem

Assume this failed in a month:
(a) A new runner read names `REPO / "data" / ...` literally again. Partly guarded: the RED plant runs the full
planted pass under a REPO whose cache holds a cross, so a new literal cache read that reaches the pass's
assertions fails it. A read off that path is not caught. That is stated, not closed.
(b) A code change that really moves an assignments question is hidden in `set_aside`. It stays on the record
there (before/after, `why`), and `fix_blast` prints every set-aside row, but it is no longer owed a name. That is accepted:
the family's question set is board-driven.
(c) A session writes its blast and never cites the file name. The check then fails ("no ledger section cites the
record"), which is the point of R-24 (b).
(d) The cutover hides history. `cl1073_2026-12-04.json` (`ARCH.evidence_export` unnamed where cited) is named
here and in the addendum as a finding, not erased.

## Research

Graded leg, read in full through WebFetch by a research-leg agent on 2026-12-23. The tool answers through a
summarising model, so the quotes below are that model's rendering of the full text and are re-verified before
anything rests on a figure. Nothing here rests on a figure: the sources shape the choice of fix, they set no number.

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014, pp. 643-653, doi 10.1145/2635868.2635920; full text https://mir.cs.illinois.edu/marinov/publications/LuoETAL14FlakyTestsAnalysis.pdf | Test order dependency is 19 of 161 classified flaky-test fixes; 10 of the 19 come from an external dependency such as a shared file (section 4.2.3). Their fixes set up or clean up the state (14/19) or remove the dependency (3/19), and these remove the flakiness rather than lower its rate (section 5.1.3). Rerun-style "sleep" fixes only lower the rate (section 5.1.1) | Java Apache projects; a study of fix commits, not a trial. Our case is the 10-of-19 kind: a shared file on disk that a fixture did not own |
| A (venue to confirm) | Gruber, Lukasczyk, Kroiss, Fraser, "An Empirical Study of Flaky Tests in Python", arXiv 2101.09077 (ICST 2021); full text https://arxiv.org/pdf/2101.09077 | Partly the other way: reruns are "generally sufficient" outside infrastructure flakiness (section IV-C). But "Rerunning flaky tests might therefore mask actual bugs" (section I) | Our red is not flaky: it is deterministic per tree, so a rerun never cures it. The rerun remedy does not apply |
| ungraded (venue unconfirmed; interviews plus grey literature) | Habchi, Haben, Papadakis, Cordy, Le Traon, "A Qualitative Study on the Sources, Impacts, and Mitigation Strategies of Flaky Tests", arXiv 2112.04919; full text https://ar5iv.labs.arxiv.org/html/2112.04919 | ARGUES THE OTHER WAY: practitioners rarely fix and leave low-rate flakes alone (section V.C.3). Mocking is "more relevant for unit tests ... than integration" (section V.C.1). Quarantine is "a dangerous way to go" | Our red fails every queued close, so its rate is 1, not low; and a seam to the planted world's own files is not a mock of behaviour |

NOT USED: Parry et al., "A Survey of Flaky Tests", TOSEM 2021 (not fetched).

Decided on A: seal the shared file (Luo's "set up the state", the majority cure), never rerun or excuse it. Habchi shapes the
limit: the seam stays a path to the world's own real files, and the conversion still runs (no mock of `_gbp_usd`).

## Reconciliation

- Code (what runs): the runner's seven literal reads, and the blast test's newest-by-name reader.
- Vault (what was ruled): R-24 (b) requires that "the commit's addendum names each moved question" (the test's own module docstring),
  meaning the addendum of the commit, not the ledger's tail. `t2_screened_world`'s docstring requires a plant to
  read no tree store.
- Research: Luo (A) says a test that shares a file outside its fixture is cured by owning that state, which is the seam.

The code disagreed with both rulings for one reason each: an unbuilt intent for the runner (CL-1185 added a read
after the world's seal was written) and a stale reading for the test (written when one session wrote the
ledger at a time).

## Measurement

Measured on this tree (wt-A6, f18fbdb59, uncommitted build):
- Baseline before any edit, the 55 T2 and fix_blast test files: 877 collected, 876 passed, 1 failed (the
  CL-1628 test).
- CL-1600 plants on HEAD's runner and world (`research/data/R-CL1600/plants_on_head_f18fbdb59.txt`):
  - the RED plant fails `assert 1280.0 == 1600.0`, the fault's shape at a planted 1.25;
  - the seam test fails;
  - the GREEN twin and the original pass both pass.
  After the build, `tests/test_cost_dial.py` reads 14 collected, 13 passed, 1 deselected (it read 11, 10 and 1
  before).
- CL-1628 plants on HEAD's `fix_blast.py` (`research/data/R-CL1628/plants_on_head_f18fbdb59.txt`): both plants
  and the per-record check fail, and the three original unit tests pass. After the build: 6 collected, 6 passed
  (before: 4 collected, 3 passed).
- Derived from data (`artifacts/fix_blast/`, 36 records, against `MILESTONE_LEDGER.md` at f18fbdb59): under the
  per-record reading, every READING record from 2026-12-23 holds. Before the cutover one does not:
  `cl1073_2026-12-04.json` moved `ARCH.evidence_export`, which the single section citing it does not name. The
  records without a `reading` field (pre-CL-1068) carry 110 `ARCH.append_only` rows from failed nightlies and are out of scope.

## Simulation

No figure, threshold or policy moves, so no Monte Carlo gate. The plants are the simulation leg, run on HEAD and seen RED (records above).

**Simulation leg (planted run):** tests/test_cost_dial.py

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell and uncounted trials: none apply, because no figure is fitted.
- Cost differences: none.
- A settled ruling it re-opens: none. R-24 (b) is read more faithfully, and CL-1185's conversion is kept and now tested
  through its seam.
- An existing module it duplicates: none. It extends `STATE_COUPLED` and `screened_world`.

What breaks:
- A record that is cited only in a commit message, not in the ledger, now fails. That is intended.
- A record cited in two sections is read as their union. That is intended, as a dated note may complete an addendum.

## What the mechanism does that the check does not require

- CL-1600: it seals all seven cache and journal reads for every planted T2 world, not only the GBPUSD read
  in the one red test, and it adds a direct test that the conversion reads the seam and names an UNMEASURED
  basis when empty.
- CL-1628: `fix_blast.blast` itself now sets the board family aside, so new records are clean at the source, and
  `unnamed_in_ledger` is a reader any tool can call (handoff_check, the close). It also fails a READING record that
  no section cites, which the old check never looked at.

## A first attempt that regressed, recorded (FIX_DRILL step 23)

The first build bound `CACHE_DIR = REPO / "data" / "cache"` and `LIVE_DIR` once, at import. The focused set then read 21 failed and 941 passed (`research/data/R-CL1600/focused_first_attempt_21_red.txt`). The failures were in `test_cl1343_held_series`, `test_cl869_delay_on_read`, `test_f132_t2_reads_and_journal` and `test_f68_2_forward_cost_basis`. Those plants seal the runner by repointing `mod.REPO`, which is the seam they already had, and an import-time binding no longer followed it.

The fix: the seams default to `None`, and `_cache_dir()` and `_live_dir()` resolve them under `REPO` at call time. Both ways of sealing then work: repoint `REPO`, or set the seam, which is what `screened_world` does. The four files plus mine: 128 passed.

Skipped step: step 3 (check what exists) read the inventory for a cache seam, but did not search the tests for the seam the plants ALREADY used (`monkeypatch.setattr(mod, "REPO", ...)`). That search would have shown the binding rule before the build.

**Agreement:** the three legs agree on CL-1600. The code's literal reads are the unbuilt seal the vault's helper
already promises, and Luo's majority cure is to own the state. They DISAGREE on one point: the close labelled the red ENV,
and Gruber's rerun remedy would treat it as flaky. It is deterministic per tree, so neither applies. On CL-1628 the code
disagreed with R-24 (b)'s own wording, and the research leg is silent (no source on blast-naming checks).
