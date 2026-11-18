# R-CL385 — release interpreter isolation (F112-RELEASE-INTERPRETER-ISOLATION)

Session A2, worktree wt-A2, 2026-11-16. RESEARCH ONLY up to station 3: CL-385 carries **Needs a ruling: YES**,
so this note ends with the ask, not a build. The measurement script is kept verbatim in Appendix A (the commit route refuses a research script that writes files, so it is not a tracked file).
Its output was read from a scratch folder and is quoted below.
One new fault found here was logged through the door as **CL-734** in this cluster (§4.3).

## 1. Route (R4)

**The claim.** Vault `05-build/open-items.md`, row CL-385: *"A release runs on the one shared system interpreter, so
any session's pip install still changes what the live loops compute; F108 detects it, nothing prevents it"*.

1. **Our own cached data.** Measured on this machine (§4). The scheduled task "AMOS Loop Manager" runs
   `C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe scripts\daemon_manager.py ensure` in
   `releases\current`. `scripts/daemon_manager.py` sets `PY = sys.executable` (line 61) and launches every loop with
   `[PY] + ...`. So the loops run on the same base interpreter as every session's `py -3.14`.
   It has no virtual environment, and its user site is enabled (`site.ENABLE_USER_SITE` True).
2. **The failing thing's own docstring.** `adaptive_apex/governance/environment.py` says *"It installs, upgrades and
   removes nothing ... It refuses nothing by itself"*. The pointer row (POINTERS.md, F108) says *"It detects; it does
   not prevent — the interpreter is shared, so an install is seen at the next adopt or night (fault CL-385)"*.
3. **Provenance and its scope.** `research/R-F108-environment-pins.md` §7 states it as a known limit: *"Prevention is a
   per-release virtual environment — a separate build"*.
4. **Who consumes it.** Every standing loop that `daemon_manager.py` launches, the release gate (`tools/release.py build
   --python`, default `sys.executable`), the health nightly, the bridge (cmd.exe running the same python.exe) and every
   session's tests.
5. **The store of what happened.** `tools/environment.py check` today: *"LOCK HELD"* and *"RELEASE r20261111-b88fad4
   SAME"*. No drift is live.
6. **The ledger.** Addenda 878 (F108 built), plus the R-F108-1 and R-F108-3 ratifications, each carrying *"LIMIT —
   CL-385 is its own open question"*. No disposition for CL-385 exists, so asking is not a re-ask (R2).

**The step that answered: 2 and 3.** The defect is a DECLARED gap, and clause (c) applies. The declaration explains why
nothing prevents an install, not whether one has happened. §4.1 measures the latter.

## 2. Check what exists (S3)

* `capability_inventory --check` terms: environment, venv, interpreter, EXTERNALLY-MANAGED.
  The only venv code is the F108 gate's throwaway (`scripts/mc_f108_environment_pins.py`, `--system-site-packages`).
  Nothing builds a release environment, and nothing marks the interpreter.
* `grep pip install|-m pip|ensurepip|venv` over `adaptive_apex/`, `scripts/` and `tools/`: no code installs anything.
  Installs come only from sessions, by hand.
* Reusable: `environment.snapshot`, `read_lock`, `lock_reading` and `compare`; the release stamp's `record_environment`
  and `environment_reading`; and the manager's per-launch `env` dict (it already sets `PYTHONDONTWRITEBYTECODE` for a
  release).

## 3. Differential

| candidate gap | evidence that separates it | verdict |
|---|---|---|
| G1. No barrier: any session's `pip install` writes the loops' site folder | pip 26.0.1 on the base interpreter has no `EXTERNALLY-MANAGED` marker (`Lib/EXTERNALLY-MANAGED` absent). §4.2 shows the marker would refuse it | **real** |
| G2. No separate environment: the release has no packages of its own, so even a sanctioned upgrade for a session's test moves the live loops | `sys.prefix == sys.base_prefix`, and the 193 system + 2 user-site distributions are shared | **real**: the root |
| G3. Installs are frequent, so this is an active hazard | dist-info install times: bulk 2026-02-27, then 04-19, 07-14, 08-04, 08-21 and 10-09 (user site: pytest-xdist and execnet). **None since F108 landed (2026-10-23)** | **not supported**: the hazard is real but rare (§4.1) |
| G4. The lock's closure is complete, so a clone of it reproduces the loops | §4.3: the clone fails 5 imports on tzdata | **false**: CL-734 |

## 4. Own measurement (derived from data, this machine, 2026-11-16)

### 4.1 Incidence
Install events on the loop interpreter, read from the times of its `*.dist-info` folders: six dates in about nine
months (listed under G3). The last system-site install was 2026-08-21 and the last user-site install was 2026-10-09.
There have been none in the 24 days since F108.
**Basis:** derived from data, the dist-info folder times. **Limit:** an in-place file edit, or a reinstall at the same
version that keeps the folder, leaves no new folder time.

### 4.2 The PEP 668 marker, tried on a throwaway copy of the interpreter
The base interpreter was copied, without site-packages, into the scratch folder, and pip was bootstrapped offline by
`ensurepip`. `PYTHONUSERBASE` pointed into scratch, and nothing touched the live interpreter.

| # | act, with `Lib/EXTERNALLY-MANAGED` present unless stated | result |
|---|---|---|
| E1 | no marker: `pip install` | installs |
| E2 | `pip install` | **refused** (`externally-managed-environment`, with the marker's own message) |
| E3 | `pip install --user` | **refused** |
| E4 | `pip uninstall` | **refused** |
| E5 | `--break-system-packages` | installs (a NAMED override) |
| E8 | `PIP_BREAK_SYSTEM_PACKAGES=1` | installs (a named override, by env var) |
| E6 | `--target <site-packages>` | **installs: a bypass** |
| E7 | `--prefix <sys.prefix>` | **installs: a bypass** |
| E9/E10 | a venv of the marked interpreter, with or without system site | installs into the VENV only (the spec exempts venvs) |

pip's own code agrees: `pip/_internal/commands/install.py` runs `check_externally_managed()` only when
`installing_into_current_environment`, which is false under `--target`, `--prefix` or `--root`. The marker is
therefore a **guard against the ordinary act, not a lock**.

### 4.3 An offline clone of the locked closure (Appendix A)
* **M1, integrity.** The 31 locked distributions list 9,379 files and 321,037,424 bytes in their RECORDs.
  5,710 files carry a sha256, and **every one still matches**. The 3,669 without a hash are 3,638 `.pyc` files plus
  the 31 RECORD files themselves. This check sees what F108 cannot: an edit inside site-packages at an unchanged
  version.
* **M2, clone.** A fresh `venv --without-pip` was made, with no system site, and each RECORD file was copied byte for
  byte. **11.2 s, no network, no pip.** F108's own `lock_reading` on the clone reads *"every pin is what is installed"*.
  The clone has 31 distributions, `in_venv` True and the user site **off**. A numeric fingerprint (eigvalsh, expm, the
  t-cdf and a fitted LogisticRegression) is **bit-identical** in both interpreters (sha `cd90d362…`).
* **M3, sight.** The clone's `sys.path` is the base stdlib (`python314.zip`, `DLLs`, `Lib`) plus its own site-packages.
  Neither the shared site-packages nor the user site is on it.
* **Import smoke, every `adaptive_apex` module.** The shared interpreter imports 773 and fails 4: three design_sims
  modules on a cp1252 print and `runtime.attribution` on a stale import. These are pre-existing and the same in both.
  **The clone imports 768 and fails 9.** The 5 extra failures are all `ZoneInfoNotFoundError: 'No time zone found
  with key America/New_York'`, in `data_vendors.fx_minute_budget` and `series.fx_candle`, `fx_day`, `fx_drift` and
  `fx_vendor_compare`.
  On Windows, `zoneinfo` reads the **tzdata** package as data. Nothing imports it, so `declaration_census` cannot see
  it, and nothing declares or locks it. Twenty files use zoneinfo, including `runtime/session_calendar.py`,
  `execution/order_session.py` and `execution/spread_estimate.py`.
  **Logged as CL-734 (K05, F112, owned by A2).** It matters twice:
  * any isolated or rebuilt environment made from the lock breaks;
  * on the shared interpreter today, a tzdata update moves DST and session instants in decision paths, and F108 reads
    that as drift outside the closure, never refused.

## 5. Gap (R3)

**Missing:** a package environment that belongs to the release, and a barrier on the shared one. **What the system does
today without them:** the loops import from the one interpreter every session's pip writes. F108 bounds how long an
ungated environment runs (until the next adopt or nightly), not whether it runs. And the lock that a separate
environment would be built from is itself incomplete (CL-734).

## 6. Classification (drill step 6)

* **The interpreter the loops run on** is a change to the live execution environment. Every option except the status
  quo either changes what the standing loops run on or changes how every session may use pip. **STOP, for the sitting.**
  The row was already marked YES.
* **CL-734** adds a declaration and a pin (tzdata at the installed 2025.3). That is no new number in a decision path,
  only a pin on what already runs, and it needs no ruling. Its landing is held only by this cluster's ruling block
  (§10).

## 7. Pre-mortem: "the isolated environment failed in a month; why?"

1. **A hidden data or plugin dependency the lock missed.** Already found once (tzdata). Mitigation: the import smoke
   plus the release suite run INSIDE the cloned environment at build, so a missing dependency fails the GATE, not the
   loop.
2. **The base interpreter moved under every environment.** A venv shares the base stdlib and DLLs, and the Python install
   manager can update 3.14.x in place. F108's `interpreter_digest` already detects that, and an adopt refuses it.
   Prevention would need a private base copy, which is out of scope and named.
3. **The gate ran on a different environment from the loops.** `tools/release.py build` defaults `--python` to
   `sys.executable`. The gate must run on the release's own environment, or it gates the wrong thing.
4. **The manager and the loops disagree.** If the manager stays on the base interpreter (it only orchestrates and
   imports psutil), the loops get the environment's interpreter from the stamp. A manager that fails to resolve it must
   refuse the launch, never fall back silently to the base (no silent default, the registry's own rule).
5. **Disk and duplication.** 321 MB per environment. Keyed by the lock's digest, releases that share a lock share one
   environment, and nine releases on one lock are one copy.
6. **Elevated ensure.** An elevated `ensure` restarts the daemons (memory: elevated ensure restarts daemons). The
   environment folder must be readable to both tokens, and nothing writes it after build.

## 8. Research, graded

| source | grade | finding | how it bears |
|---|---|---|---|
| PEP 405, *Python Virtual Environments*, and the `venv` docs | **A** (the language's own specification, implemented in CPython) | a venv has its own site-packages; base stdlib shared; `include-system-site-packages = false` hides the base site; venvs are disposable and not relocatable | **decides** M2's shape: build per lock, never move |
| PEP 668 and the PyPA spec *Externally Managed Environments* | **A** (an accepted standard, implemented in pip ≥ 23 and **verified in pip 26.0.1's code and by E2–E10**) | the marker in the stdlib directory makes installers refuse into the base env and the user site, with a named override; venvs are exempt | **decides** option C, and its bypasses are measured, not assumed |
| PEP 376 / PEP 627, the RECORD file | **A** (spec) | RECORD lists every installed file with sha256; `.pyc` entries may be unhashed | **decides** the clone and M1's integrity check |
| Stringer et al. 2020, *Technical lag of dependencies in major package managers* (APSEC). Read secondhand only, through the search result; the original was not opened | **B** at best until read (peer-reviewed, but not checked here) | pinned dependencies are the main cause of technical lag | **THE CONTRARY SOURCE:** isolation and pinning freeze security fixes |
| Decan, Mens & Constantinou 2018, *On the evolution of technical lag in the npm package dependency network* (ICSME; arXiv 1806.01545) | **A** (peer-reviewed, replicated across ecosystems by Zerouali et al.) | lag grows over time through missed updates | shapes the upgrade route: an upgrade must be a cheap, NAMED act (a new lock leads to a new environment and a new release), or frozen environments rot |
| arXiv 2403.17382, *How quickly do development teams update their vulnerable dependencies?* (npm, PyPI and Cargo) | **B** (preprint, not yet replicated; the authors sell nothing) | most codebases carried a vulnerable dependency for over two years while a fix existed | the same contrary pressure |
| uv, conda and Nix: content-addressed environments keyed by the lock hash | **B** (practitioner design, self-published by the tools' makers; Astral and Anaconda sell tooling and services around them) | an environment's identity is its lock digest, built once and shared | **shapes** the "keyed by lock digest" proposal |

At least one source argues the other way: the technical-lag literature. Its cost is real here and is answered by
design, not dismissed. The estate's upgrade route is already "build a RELEASE on the new environment" (POINTERS, F108).
Isolation makes that route the only route, which is the point.

## 9. Reconciliation (code · vault · research)

* **Code:** one interpreter; F108 snapshots, locks and compares; the manager sets no interpreter of its own.
* **Vault / ledger:** CL-385's row frames prevention as *"a per-release virtual environment ... needs package downloads
  at build"* and says the cutover is an operator act. Addendum 783 and CL-244 say `tools/release.py` *"never touches
  the scheduled task"*.
* **Research:** a venv is the standard unit of isolation, and the marker is the standard barrier.
* **Where they disagree, and why.** The row assumes the environment needs **downloads**, an outward act. M2 shows it does
  not: the locked closure can be cloned offline from the gating interpreter's own RECORDs, byte for byte and verifiable.
  *This is an assumption the measurement overturned*, not a stale document. The row also assumes the cutover means
  repointing **the scheduled task**. It does not have to: the manager can stay on the base interpreter and launch the
  loops on the release's environment (`daemon_manager.py`'s `PY`), so the task's action is unchanged and CL-244's ruled
  cutover (R-CL244-10) is not re-opened.

## 10. The options, for the ruling

| | what | prevents | cost | who must act |
|---|---|---|---|---|
| **A** | the row's framing: a per-release venv built by `pip install -r requirements.txt` (downloads) | G2 | an outward download per build, the archive-hash gap stays | Hussain: downloads and the cutover |
| **B** (proposed) | a **per-lock environment, cloned offline**: at `release build`, copy the locked closure's RECORD files from the gating interpreter into `releases/_env/<lock digest>/`, verify every hashed file, run the gate on it and record its digest on the stamp. The manager launches loops with the stamp's environment interpreter and refuses if it is absent. Adopt refuses an environment whose RECORD hashes moved | G2, plus F108's blind spot (an in-place edit) | about 321 MB per distinct lock, about 11 s per build (measured); needs CL-734 first | Hussain: the loops' interpreter changes at the next adopt |
| **C** | the **PEP 668 marker** on the base interpreter, with an estate message (build a release, use a venv for tests) | G1 against the ordinary act (E2–E4) | every session's `pip install` into the base refuses. Bypasses stay (`--break-system-packages`, the env var, `--target`, `--prefix`), named in the message and the note | Hussain: it changes how every session may use pip |
| **D** | status quo: detect only (F108) | nothing | none; installs are rare (§4.1) | — |

**Recommendation: C now, B as the build, CL-734 first.**
C is one file, reversible by deleting it, and stops the casual act today.
B makes the release's packages its own, without downloads and without touching the scheduled task.
Neither re-opens a ruling.
Pre-adoption checklist (drill step 14), run on B and C:
* **reused holdout, hindsight labels:** not applicable (no statistic is fitted);
* **small N:** incidence is six events on one machine, stated, and the case rests on the mechanism, not the rate;
* **uncounted trials:** none, since no figure was searched;
* **cost differences:** disk and time measured as above;
* **a settled ruling it re-opens:** none. CL-244's cutover stays as ruled, and R-F108-1/2 stand (B only adds a refusal
  reason);
* **an existing module it duplicates:** none. B reuses `environment.py` and `release.py`, and C is a data file.

No Monte Carlo was run, because no figure, threshold or policy value moves. The choice is between mechanisms, and each
was tried for real (E1–E10, M1–M3), which is stronger than a simulation of them.
Scenarios the research covers that B misses: native libraries outside RECORD (the MSVC runtime in the base folder) and
an in-place base-interpreter update. Both are carried by F108's interpreter digest, not prevented.

**Agreement:** the three legs agree that the gap is real and that a venv is the standard prevention. They DISAGREE on
two points, both resolved by measurement: the vault row's "needs package downloads" (false: an offline clone is exact)
and the scheduled-task cutover (not needed if the manager launches the loops on the environment). The research's
contrary leg (technical lag) is accepted as a cost and answered by keeping the upgrade route a named act.

## 11. Ask (to amos-assistant, for Hussain)

**R-CL385-1:** which of A, B, C and D, or C+B (recommended).
**CL-734** needs no ruling. Its landing waits only because the cluster is ruling-blocked: a claim for its door lines was
refused, and `--no-ruling-check` was denied in auto mode, so the landing route is asked for too.

## 12. CL-734 built (2026-11-16, after R-CL385-1 was RULED "yes", ledger f86869d0: CL-734 first)

**Route.** Claim: vault row CL-734, *"`tzdata` is a runtime dependency no requirements file declares and the lock does
not pin"*. Answered at step 1 (our own measurement, section 4.3) and step 2: `environment.py` `imported_modules` says it
reads imports *"that are neither the standard library nor first-party"*, so a stdlib module that loads a distribution
as data is outside its sight by construction.

**Differential.** (a) tzdata is only a clone artefact: rejected, because the shared interpreter reads tzdata too, and
a tzdata upgrade there was named "drift outside the closure" and never refused. (b) The census misses data-loaded
distributions in general, not just tzdata: accepted as the mechanism. The fix is a map, not a one-off line in
`requirements.txt`.

**Gap.** Missing: any way for the census to know that a stdlib module needs a distribution it never imports. What
happened without it: tzdata 2025.3 was unlocked under 20 files that compute session and DST instants.

**Classification.** It adds a declaration and an exact pin of the version already installed and running. No number in
a decision path moves. A tzdata change now refuses a plain adopt (R-F108-2, locked package moved), which is the
intended effect.

**Pre-mortem.** A second data-loaded dependency the map does not name. The map needs the module's own documentation
cited per entry, and the clone's import smoke (section 4.3) is the detector that found this one; plan B's gate runs
inside the clone and will surface the next one as a gate failure.

**Reconciliation.** The code (the census's stdlib skip), the vault (CL-734) and the research (the zoneinfo
documentation: "If no system time zone data is available, the library will fall back to using the first-party tzdata
package", primary, grade A) agree.

**Measured on this tree.** `requirements.lock` regenerated by `tools/environment.py lock --write`: exactly one line
added, `tzdata==2025.3` (32 pins). The clone re-run on the new lock: 32 locked, lock HELD, fingerprint bit-identical,
and the import smoke reads 775 ok and 4 failed in both interpreters, with **no clone-only failure** (it had five).

**Simulation.** None. No figure, threshold or policy value moves, and the mechanism was tried for real.

**Mechanism vs check (R3).** The plant needs only zoneinfo flagged. The mechanism also (1) counts a declared data
dependency as USED, so it is never reported as declared-and-unused, and (2) is a map, so the next data-loaded
dependency is one cited line.

**Plants.** RED `test_plant_cl734_a_stdlib_module_that_loads_an_undeclared_distribution_is_undeclared` (fails on
06b6ad47) and GREEN twin `test_twin_cl734_the_same_tree_with_tzdata_declared_reads_clean`. The twin also fails on
06b6ad47, which reports a declared tzdata as imported by nothing. The live-tree census
`test_every_third_party_import_is_declared` read RED with the fix and tzdata undeclared, and GREEN once declared.

**Agreement:** all three legs agree. There is no disagreement to resolve.

## 13. Part C built (2026-11-16, R-CL385-1 RULED "yes", f86869d0): the PEP 668 marker

**Built.** In `adaptive_apex/governance/environment.py`:
- `MARKER_NAME`, `MARKER_LINES` and `marker_text`: the estate message, naming the route (lock, commit, release
  build), the alternative (a venv) and all four measured bypasses;
- `marker_reading`: MARKED, STALE, UNMARKED, or VENV (exempt by the spec, never read as a missing barrier);
- `stdlib_of`: asks the TARGET interpreter, the way pip asks it;
- `write_marker`: a crash-safe replace.

`tools/environment.py` gains `mark [--write]`, and `check` prints the marker without failing on it.

**Applied to the live loop interpreter** with `py -3.14 tools/environment.py mark --write`: it read UNMARKED before and
MARKED after. Then:
- `pip install --dry-run --no-index requests` refuses with `externally-managed-environment` and the estate message;
- `pip freeze --all` still reads 195 lines (`suite_compare.py` uses it, and it is unaffected);
- `tools/environment.py check`: LOCK HELD, RELEASE r20261111-b88fad4 SAME, MARKER MARKED.

The marker sits outside everything F108's snapshot hashes, so the interpreter digest does not move. It is undone by
deleting one file.

**Mechanism vs check (R3).** The plant needs only UNMARKED read. The mechanism also:
- carries the route in pip's own refusal, so the session that hits it learns the right act at the moment it is needed;
- tells a stale marker apart from the estate's own;
- exempts venvs, so B's environments are not read as a missing barrier.

**Plants**, in `tests/test_environment_pins.py`:
- RED: `test_plant_cl385c_an_interpreter_with_no_marker_reads_unmarked` and
  `test_plant_cl385c_a_marker_with_other_text_reads_stale`;
- GREEN twin: `test_twin_cl385c_the_written_marker_reads_marked_and_pip_shows_its_message`, whose message is
  parsed by pip's own `ExternallyManagedEnvironment.from_config` in a child process;
- `test_a_virtual_environment_is_never_asked_for_the_marker`.

All four fail on 51fb4ebf, since the functions do not exist there.

**Not covered.** A second interpreter on PATH (`Programs\Python\Python313`) is not the loops' interpreter and is not
marked. The bypasses stay, as measured and named.

## 14. Part B built (2026-11-16, R-CL385-1 RULED "yes", f86869d0): the release's own environment

**Built.**
- **`adaptive_apex/governance/release_env.py`.**
  - `build` clones the lock's closure from the source interpreter's RECORD files into `venv --without-pip`. It
    builds in a `.building` sibling, checks the clone with F108's `lock_reading` (it must read HELD), and only then
    renames it into place.
  - `verify` re-hashes every hashed file against the environment's own `ENVIRONMENT.json`, naming each file MOVED or
    MISSING.
  - `lock_digest` keys the environment folder (`<releases>/_env/<digest>`), so releases on one lock share one folder.
  - `launch_python` gives the stamp's environment interpreter, a REFUSAL if that interpreter is absent, or the
    shared interpreter (said so) for a stamp naming none.
- **`tools/release.py`.**
  - `build` makes the environment, names it on the stamp, and runs the gate, the replay and the F108 record on ITS
    interpreter.
  - `adopt` and `verify` re-hash it. A moved environment refuses a plain adopt; `--interim` names the act.
  - `--shared-interpreter` is the named, recorded way out.
- **`scripts/daemon_manager.py`.**
  - `start` launches on `_launch_python()`. A release with an absent environment is REFUSED; it never falls back.
  - `_managed_pids` now includes every descendant of a managed pid (psutil, with a CIM parent-map fallback).
- **`adaptive_apex/governance/store_write_census.py`** declares `build`'s write as NOT_RUN: only `tools/release.py
  build` calls it.

**Measured: the venv launcher (this machine, 2026-11-16).** A Windows venv's `python.exe` is a redirector. It starts
the BASE `python.exe` as a child with the same command line, and terminating the redirector kills the child (a job
object). Before this build, the manager's ghost walker read that child as a LOOP no PID file owns, and `ensure` would
have killed every loop it had just started. The plant
`test_plant_cl385b_a_loop_launched_through_a_venv_is_never_its_own_ghost` is RED against 28037857's manager and
GREEN after.

**Measured: real scale.** `release_env.build` on the estate's lock (32 pins):
- build 11.1 s: 10,035 files, 6,343 hashed, 321 MB;
- `verify` 0.8 s; a second build reuses it in 0.6 s;
- the import smoke in it: 777 ok, failing only the 4 pre-existing modules.

`tests/test_environment_pins.py` and `tests/test_release_env.py`, run INSIDE the environment: 54 collected, 53
passed, 1 skipped. The skip is the marker twin, which needs pip, and a release environment carries no installer.

**Mechanism vs check (R3).** The plants need a refused launch, a MOVED file and a non-ghost child. The mechanism also:
- gates the release on the interpreter its loops will run on;
- shares one environment across releases on one lock and keeps the old one for rollback;
- closes F108's stated blind spot, an edit inside an installed file at an unchanged version.

**Limits, stated.**
- The base interpreter (stdlib, DLLs) stays shared, and F108's interpreter digest detects an update to it.
- With no pip in the environment, `suite_compare.fingerprint` reads packages as None on both sides (same
  interpreter), which still compares equal. F108's stamp record carries the package list.
- The manager does not re-hash the environment at each `start`. Adopt and `verify` do.
- No release has been built or adopted yet: the loops move onto an environment only when Hussain adopts a release
  built after this, and the scheduled task is unchanged.

## Appendix A — the measurement script, verbatim (run as `py -3.14 measure_cl385_isolation.py --out <scratch dir>`)

```python
r"""CL-385 / F112 measurement — research support, not a gate and not a build.

Three measurements on THIS machine's loop interpreter, read-only towards it:

  M1  RECORD integrity of the locked closure: every file each locked
      distribution's dist-info RECORD lists, re-hashed (sha256, PEP 376 /
      PEP 627 form) against the hash pip wrote at install. Says whether the
      installed bytes are still the installed bytes, which F108's
      version-level snapshot cannot see (R-F108-environment-pins.md §7).
  M2  an OFFLINE clone of the closure into a fresh virtual environment
      (no system site, so no user site either): each locked distribution's
      RECORD files copied byte for byte, no network, no pip. Then F108's own
      `environment.snapshot` and `lock_reading` read the clone, and an import
      smoke plus a numeric fingerprint is computed in BOTH interpreters.
  M3  what the clone's interpreter can see: sys.path, user site, in_venv.

Everything it writes lands under --out (a scratch folder). It never writes
under the shared interpreter's prefix or user site: every destination path is
checked to sit under --out before the write, and the script refuses otherwise.

    py -3.14 research/measure_cl385_isolation.py --out <scratch dir>
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from importlib import metadata
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import environment as E  # noqa: E402

FINGERPRINT = r"""
import hashlib, json, numpy as np, scipy.linalg as sl, scipy.stats as st
from sklearn.linear_model import LogisticRegression
rng = np.random.default_rng(385)
a = rng.standard_normal((200, 200)); x = rng.standard_normal((500, 6))
y = (x @ np.arange(1, 7) + rng.standard_normal(500) > 0).astype(int)
m = LogisticRegression(max_iter=500).fit(x, y)
parts = [np.linalg.eigvalsh(a + a.T).tobytes(), sl.expm(a / 50).tobytes(),
         np.asarray(st.t.cdf(np.linspace(-3, 3, 61), 7)).tobytes(), m.coef_.tobytes()]
import matplotlib, psutil, yaml, requests, openpyxl
print(json.dumps({"sha": hashlib.sha256(b"".join(parts)).hexdigest(),
                  "numpy": np.__version__, "numpy_file": np.__file__}))
"""

PATHS = r"""
import json, site, sys
print(json.dumps({"prefix": sys.prefix, "base_prefix": sys.base_prefix,
                  "in_venv": sys.prefix != sys.base_prefix,
                  "user_site_enabled": bool(site.ENABLE_USER_SITE),
                  "path": [p for p in sys.path if p]}))
"""


def _b64sha(data: bytes) -> str:
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()


def record_rows(dist):
    text = dist.read_text("RECORD")
    if text is None:
        return None
    base = Path(dist.locate_file(""))
    for row in csv.reader(text.splitlines()):
        if not row:
            continue
        rel = row[0]
        h = row[1] if len(row) > 1 else ""
        yield rel, (base / rel).resolve(), h


def m1(locked):
    out = {"dists": 0, "files": 0, "bytes": 0, "hashed": 0, "unhashed": 0,
           "mismatch": [], "missing": [], "no_record": []}
    for name in sorted(locked):
        dist = metadata.distribution(name)
        rows = record_rows(dist)
        if rows is None:
            out["no_record"].append(name); continue
        out["dists"] += 1
        for rel, p, h in rows:
            out["files"] += 1
            if not p.exists():
                out["missing"].append(f"{name}:{rel}"); continue
            data = p.read_bytes(); out["bytes"] += len(data)
            if not h:
                out["unhashed"] += 1; continue
            out["hashed"] += 1
            if _b64sha(data) != h:
                out["mismatch"].append(f"{name}:{rel}")
    return out


def _inside(p: Path, root: Path) -> bool:
    try:
        p.resolve().relative_to(root.resolve()); return True
    except ValueError:
        return False


def m2(locked, out_dir: Path):
    venv = out_dir / "clone"
    if venv.exists():
        shutil.rmtree(venv)
    t0 = time.perf_counter()
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True)
    vpy = venv / "Scripts" / "python.exe"
    site_dir = Path(json.loads(subprocess.run(
        [str(vpy), "-c", "import json,sysconfig;print(json.dumps(sysconfig.get_path('purelib')))"],
        capture_output=True, text=True, check=True).stdout))
    if not _inside(site_dir, out_dir):
        raise SystemExit(f"REFUSED: clone site {site_dir} is outside {out_dir}")
    copied, skipped = 0, []
    for name in sorted(locked):
        dist = metadata.distribution(name)
        src_base = Path(dist.locate_file("")).resolve()
        for rel, src, _h in record_rows(dist) or ():
            dst = (site_dir / rel).resolve()
            if not _inside(dst, venv):          # e.g. ../../Scripts/x.exe lands under the venv too
                skipped.append(f"{name}:{rel}"); continue
            if src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst); copied += 1
    secs = time.perf_counter() - t0
    snap = E.snapshot(str(vpy))
    lock = E.read_lock(REPO / E.LOCK_NAME)
    reading = E.lock_reading(lock, snap)
    return vpy, {"seconds": round(secs, 1), "files_copied": copied, "skipped_outside": skipped[:10],
                 "lock_reading": reading.summary(),
                 "clone_distributions": len(snap.get("distributions", {})),
                 "clone_in_venv": snap["interpreter"].get("in_venv"),
                 "clone_user_site": snap["interpreter"].get("user_site_enabled")}


def run_py(py, code):
    r = subprocess.run([str(py), "-c", code], capture_output=True, text=True)
    if r.returncode:
        return {"error": r.stderr.strip().splitlines()[-1] if r.stderr else f"exit {r.returncode}"}
    return json.loads(r.stdout)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out_dir = Path(a.out); out_dir.mkdir(parents=True, exist_ok=True)
    if _inside(out_dir, Path(sys.prefix)) or _inside(out_dir, REPO):
        raise SystemExit("REFUSED: --out must be a scratch folder, not the interpreter or the repo")
    lock = E.read_lock(REPO / E.LOCK_NAME)
    locked = sorted(lock.pins)
    res = {"interpreter": sys.executable, "locked": len(locked)}
    res["M1"] = m1(locked)
    vpy, res["M2"] = m2(locked, out_dir)
    res["M2"]["fingerprint_shared"] = run_py(sys.executable, FINGERPRINT)
    res["M2"]["fingerprint_clone"] = run_py(vpy, FINGERPRINT)
    res["M2"]["fingerprint_equal"] = (res["M2"]["fingerprint_shared"].get("sha")
                                      == res["M2"]["fingerprint_clone"].get("sha"))
    res["M3"] = run_py(vpy, PATHS)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
```

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | PEP 405, *Python Virtual Environments*, and the `venv` docs (line 145) |
| A | PEP 668 and the PyPA spec *Externally Managed Environments* (line 146) |
| A | PEP 376 / PEP 627, the RECORD file (line 147) |
| A | Decan, Mens & Constantinou 2018, *On the evolution of technical lag in the npm package dependency network* (ICSME; arXiv 1806.01545) (line 149) |
| B | arXiv 2403.17382, *How quickly do development teams update their vulnerable dependencies?* (npm, PyPI and Cargo) (line 150) |
| B | uv, conda and Nix: content-addressed environments keyed by the lock hash (line 151) |
