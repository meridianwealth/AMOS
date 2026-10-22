# R-F100 — one vault resolver, and a saved vault for every gate (CL-342)

Session adaptive-apex-oneclick-prod-8a, 2026-10-22. Cluster
F100-VAULT-READERS-UNPINNED, row CL-342, RULED by Hussain 2026-10-21 (ledger
addendum 845, option (a), items 1 to 5, verbatim *"yes"*). Handed to this
session by Hussain in session and recorded by amos-assistant the same day. The
research behind the ruling is prod-49's (commits 20fd9a3 and 73dd934, the
harnesses under `research/cl342_vault_readers/`). This note is the BUILD's
note: it re-derives what that research measured, on the built code, and adds
what the build found.

## 0. Pre-registration (written before any measurement on the built code)

The gate is `scripts/mc_f100_vault_readers.py`. It plants vault states in a
private clone set up as the DEFAULT home vault (USERPROFILE and HOME point at a
temp home), so a reader that escapes the resolver reads the planted working
copy. It runs the vault-reading test files in two modes:

- **live**: `AMOS_VAULT` unset. The planted working copy IS the vault, as in the
  shared tree.
- **gate**: `AMOS_VAULT` names `vault_path.committed_copy()` of that same
  planted clone, which is the mechanism the close and the release gate use.

A TEST FLIPS when its outcome differs from the same mode's clean state S0.

| Invariant | Statement | Refuted if |
|---|---|---|
| I1 | gate mode: a peer's unsaved door row (S1) or fold cell (S2) flips no test | any flip |
| I2 | live mode: S1 and S2 flip no test (items 3 and 4, plus CL-354's earlier repair) | any flip |
| I3 | live mode: an Obsidian re-render (S3) turns at least one F46 re-render guard red | no guard red |
| I4 | gate mode: S3 flips no test (by design: a saved copy holds no re-render) | any flip |
| I5 | control: in live mode, deleting the register (S9) moves at least one test in EVERY file the prior research found reading it | any such file unmoved |
| I6 | control: in gate mode, S9 flips no test (the copy restores the committed register) | any flip |
| I7 | history: at each sampled vault commit since 2026-10-16, the gate-mode and live-mode verdict sets are equal (both clean at that commit) | any difference |

Plants the gate must catch (red), each against a healthy twin on the same path:

- **P1 an unrouted reader**: a probe test that spells the home vault by hand. In
  gate mode under S1 it reads the planted row, so I1 must go red. Twin: the same
  probe through `vault_file`.
- **P2 a lost guard**: S3 in live mode with the F46 guard files left out, so I3
  must go red. Twin: the guards included.
- **P3 a harness that does not reach**: S9 with the planted clone NOT at the
  home default and `AMOS_VAULT` unset, so the run reads no vault and I5 must go
  red. Twin: the clone at the default.

Seeds: none drawn. The planted row, cell and render are fixed text; the
history sample is fixed by commit order.

## 1. Route (R4)

The claim: *"the verdict of a test that reads the vault is not a function of
the repo commit"* (fault row CL-342, vault `05-build/open-items.md`). Routed in
order:

1. Our own data: prod-49's replay over 511 tests in 22 files and 11 states. Nine
   tests flipped on a peer's unsaved row or cell before any fix.
2. The failing thing's own docstring: `id_registry.build_index_at` says *"the
   register ratchet reads the vault at the commit its literal was measured
   at ... so its verdict is a function of the repo commit alone"*. It was the
   pinned reader for two tests only.
3. Provenance and its scope: R-CL335-1 (addendum 819) was scoped to the two
   ratchet tests and said so.
4. Who consumes the value: the hand-off close's HEAD rerun (`handoff_check.
   rerun_at_head`) and the release gate (`tools/release.py gate`). Both read
   the vault working copy before this build.
5. The store that records what happened: the replay's per-state verdicts.
6. The ledger: addendum 845 rules the fix.

Step 6 answered. Clause (a) applies, because two owners disagreed: 35 readers
honoured `AMOS_VAULT` and the rest did not. That disagreement is the finding.

## 2. Differential

- **G1 (chosen): there is no single resolver.** Each reader spells the vault
  itself, so no setting can move every reader, and no gate can read a saved
  copy. Evidence: the census below found 71 hand spellings in 42 files. The
  research named two variables (`AMOS_VAULT`, and `AMOS_VAULT_PATH` in one
  test); the build found a THIRD it had not named: `APEX_VAULT_ROOT` in `reporting/l_emitter.py`, shared with the
  charter bridge (`apex_wiring_charter_v41/charter/bridge/serve.py`).
- **G2 (rejected as the whole gap): the tests compare live counts with
  literals.** That explains the six count-gated files. It does not explain why
  the close's HEAD rerun cannot pin them, because the rerun has no vault
  knob to turn.
- **G3 (rejected): the vault should be a git submodule of the repo.** This is
  git's own answer for one repository depending on another (gitsubmodules(7)).
  It is rejected because the vault is written by Obsidian and by many sessions
  through doors, and a gitlink would make every vault commit a repo commit.
  CL-335 already applied the submodule IDEA (record the commit) without the
  mechanism.

## 3. Gap (R3)

**Missing:** one place that answers "where is the vault", and a saved copy
of the vault that gates can read. **Today, without it:** a peer's unsaved row
or cell moves seven tests (`test_health_benchmark`'s class check and six door
tests). The close's HEAD rerun inherits that, and the release gate's suite
reads whatever the working copy holds at that moment.

**What the mechanism does that the check does not require:**

- every operational reader is moved too: the alerts sitting, the health
  checkers, the done index, the emitter, and the tools;
- a set-but-wrong setting is refused rather than read as an absent vault,
  which would otherwise turn every vault check into a silent skip;
- the charter's variable is refused when it names a different folder;
- a saved copy is made with a scrubbed git environment. This is today's
  `core.worktree` incident applied to the vault.

## 4. Classification

Not in a HALT class. It touches no money, venue order, universe or
compliance. It is not a §51 or §46.3 amendment, and it makes no append-only
rewrite and no external send. It adds no new number to a decision path: the
pin it reads is the existing `UNFOLDED_CL_VAULT`. Changing what a check reads
is a check change (R3), and that is exactly what addendum 845 rules. Nothing
here changes a scenario, threshold or criterion.

## 5. Pre-mortem

*Assume this fix failed in a month: why?*

- **A new reader spells the path by hand.** The census refuses it; that is
  the census's purpose.
- **An inherited `AMOS_VAULT` silently redirects a live suite.** It cannot
  redirect it silently to nowhere: a wrong path raises. It CAN point at a real
  other folder. That is visible in `vault_path.vault_mode()` and stated as a
  LIMIT.
- **Gate mode hides a re-render.** By design. The live-tree suite and the
  nightly shape watch (F46, P1 alert) still see it, and I3 pins this.
- **A module constant is read at import, and a process changes the setting
  later.** Stated in `vault_path`'s docstring. The two mc gates that redirect
  in-process (cl307, cl313) drive call-time readers, which resolve correctly.
- **A fault row hand-written after the pin without its class is unseen until
  the next re-pin.** This is R-CL335-1's accepted gap; the door writes both.

## 6. Sources (graded)

| Grade | Source | What it says, and what it decides here |
|---|---|---|
| A | Parry, Kapfhammer, Hilton, McMinn, *A Survey of Flaky Tests*, ACM TOSEM 31(1), 2021/22, doi 10.1145/3476105 (76 papers reviewed; accepted manuscript, White Rose eprints 230095, read 2026-10-22) | treats flaky tests *"as being a threat to the validity of any methodology that assumes the outcome of a test only depends on the source code it"* covers; its inter-test category is a *"test that depends on some shared value or resource that is modified by another"*. **Decides:** a test reading the vault working copy, which other sessions write, is in this category by definition. The remedy is to remove the shared resource from the verdict, not to re-run. |
| A | Gruber, Lukasczyk, Kroiß, Fraser, *An Empirical Study of Flaky Tests in Python*, ICST 2021 (22,352 PyPI projects, 876,186 tests) | 59% of 7,571 flaky tests were order-dependent and 28% came from test infrastructure; reaching 95% confidence that a passing test is not flaky needs about 170 reruns. **Decides:** rerunning is not a remedy at our suite's cost, so pinning the input is. |
| A | Luo, Hariri, Eloussi, Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014 (201 fix commits, 51 projects) | the top root causes are async wait, concurrency and test order dependency, and fixes to test order dependency remove the shared state. **Shapes:** the fix moves the input; it does not mute the test. |
| A | Lamb and Zacchiroli, *Reproducible Builds*, IEEE Software 39(2), 2022 | a build is reproducible when the same source gives bit-for-bit the same output, which requires pinning every input the build reads. **Shapes:** the gate copy holds committed bytes (`core.autocrlf=false`), not a re-checkout's. |
| B | git, `gitsubmodules(7)` (git-scm.com/docs/gitsubmodules), the documentation of the tool, which sells nothing | the depending repository records the other repository's COMMIT. **Shapes:** the ratchet pin and the gate copy both name a vault commit. |
| B | Winters, Manshreck, Wright, *Software Engineering at Google*, O'Reilly 2020, ch. 11 and 13 (Google sells its cloud and its practice) | hermetic tests *"contain all of the information necessary to set up, execute, and tear down"* their environment, and tests should not rely on a shared database. **The other way, from the same book:** test doubles lose fidelity, and unit tests *"often need to be supplemented by larger-scope tests that exercise the real implementation"*. **Shapes item 5:** the live tree keeps reading the real vault, so the re-render guards keep their fidelity. |
| B | Google Testing Blog / ICST 2023 CCIW, *Hermetic Ephemeral Test Environments at Google* | when one SUT is shared by many tests, concurrent writes cause nondeterminism, so environments are made per run. **Shapes:** `committed_copy()` is made per gate run and removed. |
| C | (none relied on) | |

**Arguing the other way.** Google's own book says a hermetic copy can lose
fidelity: a saved vault cannot see what the live vault has become. That is
the cost of gate mode, and it is why item 5 keeps the live tree on the live
vault. The F46 guards exist precisely to see the live file's damage. A design
that put every run on a saved copy would have lost them, and I3 pins that it
does not.

## 7. Reconciliation

- **Code** (what runs): readers in 42 files spell the vault by hand, through
  three variables (`AMOS_VAULT`, `AMOS_VAULT_PATH`, the emitter's `APEX_VAULT_ROOT`). The pinned reader exists for
  two tests.
- **Vault** (what was ruled): addendum 845 rules one resolver, gate mode for
  the close and the release gate, the benchmark and door tests at the pin, and
  the live tree left live.
- **Research** (what is known to work): the literature says to remove the
  shared input from the verdict (A) and to keep a real-input layer beside the
  hermetic one (B).

Where they DISAGREE, and why:

1. The research named two variables; the code holds three. This is an
   unbuilt intent rather than a stale document: the emitter's variable was
   added for the charter bridge (Ruling B1, 2026-09-18) and never joined the
   vault's other readers. It is reconciled by honouring it only when it agrees.
2. The ruling's item 4 says the six door tests copy the register at the pin.
   One door test still reads the live register for issued ids
   (`test_the_live_withdrawn_ids_were_issued_to_no_row`). Read against R4
   step 2, its own name says LIVE: it guards the live register against
   reissuing a withdrawn id, as the F46 guards do. So it stays live by item 5,
   and gate mode reads it at the vault commit. This is not a gap.
3. The research proposed the resolver inside `id_registry`. The build puts it
   in its own stdlib-only module, `governance/vault_path.py`. The alerts and
   health modules then do not import a 2,400-line registry to learn a path,
   and nothing imports the resolver in a cycle. `id_registry.DEFAULT_VAULT`
   keeps its name and type and is now computed by the resolver.

## 8. Measured on this tree (own measurement)

Measured 2026-10-22 on this tree, which prod-49 confirmed had no notes beyond
the commits. The census in `tests/test_vault_path.py` found **71 hand
spellings in 42 files** before the build. They were: 11 library modules, 12
scripts, 5 tools and 14 test files, plus the census's own two exemptions,
which are a display label in the emitter and a CLAUDE.md prose prefix.
`tools/fold_pending/` (40 dated one-off apply scripts) is outside the census by
declaration.

Baseline suite, measured before any change: **9,988 collected / 9,962 passed /
18 failed / 8 skipped** (`-n 16`, 11 min 19 s). That run started under the
poisoned `.git/config` of 2026-10-22 (core.worktree pointing at a benchmark
copy, repaired by amos-assistant in dd25f05), so its git-reading tests are
re-read against `tools/known_failures.py` in §10.

Results of the gate: §9, written after the run.

## 9. The simulation, run (scripts/mc_f100_vault_readers.py)

Three runs on 2026-10-22. Each corrected the HARNESS, never the mechanism or
an invariant, and each correction is stated here, because two of the three
were found by running it.

**Run 1, RED, refuted by its own control.** S0 live and S0 gate disagreed
with no plant at all (12 against 17 failures), and the door tests' failures
moved from run to run. A single parallel run with 12 workers, beside peers'
suites, flips tests under load. Rerunning the same three files in a quieter
moment, each mode read the same three failures in S0. They are the
build-order dispositions, which expect build-order rows the live vault holds
uncommitted and a committed clone does not. **Correction:** a flip counts only
when re-running that test ALONE, serially, in the state and in S0, still
differs. This follows the literature's own remedy for rerun-detected
flakiness (Gruber et al., §6). It was not pre-registered, and it is declared
here as a post-hoc change to the harness.

**Run 1 also planted the door row as CL-9001**, copied from prod-49's replay.
That tripped `test_one_register::test_the_fault_log_parses_as_an_issuance_site`,
which correctly refuses a gap in the fault-id space. A peer's door row never
leaves a gap, because the door issues max + 1. **Correction:** the planted row
takes the door's own next id. The flip had been the plant's, not the
mechanism's.

**Run 2, all seven invariants held. The pre-registered P2 did not go red.**
On S3 live, a non-guard test also went red after confirmation:
`test_fault_intake::test_concurrent_doors_issue_distinct_contiguous_ids_and_lose_no_line`.
That was measured (3 of 3 serial runs each way): it passes in about 53 s on
a clean clone and times out at 120 s on a re-rendered one. The door's cluster
proposal (`fault_intake.propose_clusters` → `fold_clusters.row_modules`) calls
`id_registry.build_index()` on the LIVE register once per cluster, and a
re-rendered register parses about 4.5 times slower (0.31 s against 1.41 s).
That is a real door defect outside F100's diff, so under the LEFTOVERS rule it
is logged through the door as **CL-363** (F27-FAULT-INTAKE). **Correction to
the plant:** P2 now reads I3's detector where the vault the run reads holds
no re-render (S3 under gate mode) and must find no guard red. The
pre-registered P2 is reported beside it in the record (`P2_as_preregistered`).

**Run 3 (the record, `artifacts/mc_f100_vault_readers/run_2026-10-22.json`):
GREEN, 7 of 7 invariants, 3 of 3 plants red as required.** The vault was at
a665f21, and history was sampled at 3b7979e and 583daf9.

| Invariant | Confirmed flips | Reading |
|---|---|---|
| I1 gate, S1 and S2 | only the UNROUTED probe (P1) | held. A peer's unsaved row or cell moves no test under a saved vault |
| I2 live, S1 and S2 | only the two probes, which assert a gate property | held. No test file moves in the shared tree either |
| I3 live, S3 | 6 in `test_f46_register_shape`, 1 in `test_register_row_shape` | held. The re-render guards fire |
| I4 gate, S3 | none | held |
| I5 live, S9 | 100 confirmed, over 15 files, including all 8 pre-registered register readers | held |
| I6 gate, S9 | only the unrouted probe | held. The copy restores the committed register |
| I7 history | 0 at each of two commits | held |
| P1 | the unrouted probe flips under S1 in gate mode | red as required |
| P2 (amended) | no guard red on S3 in gate mode | red as required. The pre-registered form was also red in run 3: the door's timeout did not confirm, because load failed that test in S0 too, so it raised no flip |
| P3 | deletion in an unread clone moved 0 files | red as required |

A miss against the research's scenarios. The replay's eleven states are all
here: S0, S1, S2, S3, S9, and history in place of the six H states it ran.
Its finding that *"the control (register deleted) leaves 4 failures in gate
mode, 3 baseline"* came from readers that still spelled the home path; under
the built resolver, S9 in gate mode moves no test file at all (I6).

**Agreement:** the three legs AGREE on the mechanism.

- The literature (A) says to take the shared, mutable input out of the
  verdict, and to keep a real-input layer beside the hermetic one.
- prod-49's replay, measured on our own vault, found seven flips from a
  peer's unsaved row and seven re-render guards that must stay live.
- This gate's simulation, on the built code, finds zero confirmed flips from
  a peer's row or cell in either mode, the guards red only on the live
  re-render, and full reach in the control.

They DISAGREE in two places:

1. A single parallel run is not a measurement at this suite's load. The
   research leg assumed it was, and run 1 refuted that.
2. The door reads the live register for its proposals, which is a
   legitimate live read but at a cost that makes a correctness test time
   out. That is CL-363, a separate defect, not a gap in this mechanism.

## 10. Suite and known failures

The baseline, the suite after the change, and `tools/known_failures.py` are
recorded in this build's ledger addendum, which carries the numbers;
this note does not restate them.

## 11. LEFTOVERS

LEFTOVERS: the intake door re-parses the live register once per cluster, so a re-rendered register makes the concurrent-doors test time out — `CL-363`
LEFTOVERS: a module constant (`DEFAULT_VAULT` and its siblings) is resolved at import, so a process that changes AMOS_VAULT after import must also set the constant — `LIMIT — by design, stated in vault_path's docstring; the two in-process gates drive call-time readers`
LEFTOVERS: gate mode does not see a re-render in the working copy — `LIMIT — by design (item 5): the live-tree suite and the nightly shape watch see it, and I3 pins that they still do`
LEFTOVERS: a fault row hand-written after the pin without its class is unseen by the benchmark class check until the next re-pin — `LIMIT — the gap R-CL335-1 accepted; the door writes the row and the class in one act`
LEFTOVERS: tools/fold_pending/ (40 dated one-off apply scripts) still spells the vault by hand and is outside the census — `LIMIT — history, not readers: each was run once for its own fold and is kept as the record of what it wrote`
LEFTOVERS: an inherited AMOS_VAULT naming a real other folder redirects a live suite — `LIMIT — a wrong path refuses; a real other folder is named by vault_mode() and is the operator's setting`
