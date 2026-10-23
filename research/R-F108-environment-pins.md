# R-F108 — environment pins: what a release runs ON, recorded, pinned, read

Session adaptive-apex-oneclick-prod-f7, 2026-10-23. Cluster F108-ENVIRONMENT-PINS, row CL-379 (gap N4 of the
live/working split, research/SPLIT-breaktest.md §9 Q2; the split plan RULED as build orders, addendum 859).

## 1. The gap, named before the build (R3)

A release proves its CODE byte for byte; its stamp named no interpreter and no package set, and
`requirements.txt` pinned nothing (8 lines, 0 `==`). The loops run on one shared system interpreter
(CPython 3.14.3, 195 distributions: 193 system site, 2 user site; no venv). So `pip install -U` by any session
changes what every standing loop computes with no commit, no release and no record. What the system did in the
gap's absence: nothing. F107's `run_identity` records the versions a process LOADED, but no reader compared them
with anything a release was gated on, and the release recorded nothing to compare with.

What the mechanism does that a check does not require: it makes an upgrade a RELEASE (rebuild, gate, replay,
adopt) rather than an install, by recording the gated environment, pinning the declared closure, refusing a plain
adopt onto a moved one, and asking every night whether the running release's environment moved since.

## 2. Sources, graded (full table and URLs: the session's research dossier, summarised here)

| Grade | Source | Finding used |
|---|---|---|
| A | Pimentel et al., MSR 2019 (1.16M notebooks) | 29.23% of executions failed on import errors; 61.17% of requirements.txt installs failed; 24.11% ran, 4.03% reproduced. Recommends pinning every package |
| A | Wang, Li, Zeller, ICSE 2021 | 67.76% of 1.01M library APIs added, removed or changed across versions: a name without a version is insufficient |
| A | Trisovic et al., Sci. Data 2022 | 74% of R files failed, 56% after cleaning; version incompatibility a named residual cause (R, transfer is inference) |
| A | Glatard et al., Front. Neuroinform. 2015 | changing only the math library moved results (Dice down to 0.59; ICA differed for a third of subjects) |
| A | Kula et al., EMSE 2018 — ARGUES THE OTHER WAY | 81.5% of 4,600 projects keep outdated dependencies; 69% of developers unaware of vulnerable ones |
| A | Decan, Mens, Constantinou, ICSME 2018 — the other way | median 24% of dependencies lag; lagging releases trail 7-9 months |
| A | Pashchenko et al., ESEM 2018 — the other way (SAP co-authors) | 81% of vulnerable dependencies fixable by updating |
| B | Stufft 2013 (pip/PyPI maintainer) | applications pin concrete versions; libraries declare abstract ones |
| B | uv docs (Astral, sells the tool) | a lock alone constrains nothing: `--locked` and exact sync are the enforcement half |
| B | Greff et al., Sacred, SciPy 2017 (own tool) | recording is heuristic ("should work most of the time"); records, never refuses |
| B | NumPy SIMD notes, PR 29699 (maintainers) | last-bit transcendental differences by version and CPU |
| S | NEP 19 | `Generator` streams may change on X.Y releases; reproducibility is met by pinning NumPy |
| S | pandas 3.0.0 (2026-01-21) | copy-on-write default, `str` dtype, microsecond datetimes |
| S | PEP 751 (accepted 2025-03-31), PEP 665 (rejected) | the standard lock is `pylock.toml`, hashes required |
| S | pip "Repeatable installs"; CPython `site`, `importlib.metadata` | `==` pins, constraints files; `-s`/`-I`/`PYTHONNOUSERSITE` change the visible set |
| C | vendor "fully reproducible environment" pages | ignored |

**What A decides:** declare and pin (Pimentel, Wang); the version matters, not only the name. **What B shapes:** a
lock must be checked against the running environment (uv), and recording alone does not refuse (Sacred). **The
A-grade case against** (Kula, Decan, Pashchenko): pins rot into lag and unpatched vulnerabilities, and a gate that
fires on every benign change trains its overriders. Honoured here by (i) refusing only what the lock covers and the
interpreter, (ii) making the upgrade route a rebuilt release, so lag is a visible choice, never a silent default.

## 3. Reconciling code, vault and research

* **Code** (measured): `release.py` stamp keys carry no environment; `run_identity._packages` records only LOADED
  distributions per process; the nightly and watcher pin the interpreter by absolute path
  (`scripts/run_health_checker_nightly.cmd`, the Q32 finding of 2026-09-08) and the loop manager task runs the same
  `pythoncore-3.14-64\python.exe`; bare `python` resolves to a SECOND interpreter (3.13.15) in a shell.
* **Vault** (ruled): addendum 859 ruled the split plan; §9 Q2's cover — record `sys.version` and a freeze digest at
  build, compare at readiness — is what was intended.
* **Research**: adds the half the vault cover lacked — a committed lock (pin, not only record) and the case against
  over-refusal.
* **Disagreement, resolved:** the dossier proposed refusing on a hand-declared numeric-critical set (numpy, pandas,
  scipy, statsmodels, hmmlearn). The import census (`tools/environment.py census`) shows **pandas is imported by
  nothing live**, so a hand list would refuse on a package the code never loads while missing `requests` and
  `psutil`, which it does. The refusal set here is DERIVED: the installed closure of the declared names (31 pins
  from 12 roots). Chosen over the hand list because it is derived from data and cannot go stale against the code.
* **Declaration defects found** (census, derived from data): imported and undeclared — scipy (23 files),
  scikit-learn (4), matplotlib (1, recorded on 2026-08-14 and not fixed), openpyxl (7); declared and imported by
  nothing — streamlit, pandas, reportlab (the archived console's). Declared and NOT installed: hmmlearn,
  statsmodels (guarded imports; the lock names them). Corrected in the requirements files, struck not deleted.

## 4. Measured on this tree

* Live interpreter: 195 distributions, probe 0.78 s; lock 31 pins; `tools/environment.py check` — LOCK HELD; the
  current release r20261017-556c49d reads UNRECORDED (it predates this fold). The nightly question reads AMBER
  (shadow-capped) for exactly that true reason.
* **E3, NumPy feature-line drift (pre-registered rule: a quantity moves if its bytes differ; materially if > 1e-9
  relative):** 33 quantities — the health checker's seeded generators (`checkers/correct.py`
  `parametric_jump_sv`, `adversarial_regimes`), `default_rng` normal/integers/choice/permutation/gamma, `eigvalsh`,
  `corrcoef`, `lstsq`, reductions — over seeds 1, 7, 2026, under numpy **2.4.2 (live) and 2.3.5** (a throwaway venv).
  **0 of 33 moved.** So one feature-line step was bit-identical on these paths: drift is not common, which is why
  the refusal is narrow and the route is a rebuild, not a ban. NEP 19 still permits a change on any X.Y; this
  measures one step, not the policy.
* **E4 (launch modes):** the probe runs the target interpreter as the loops do (no `-s`/`-I`); `-s` would read 193,
  not 195. The user-site flag and every site-moving `PYTHON*` variable are recorded and are part of the
  interpreter digest, so a launch-mode change reads as an interpreter change, never as package drift.

## 5. Simulation: `scripts/mc_f108_environment_pins.py`

Seeds 20261023 and 379 fixed, 99 fresh; 1,100 worlds each, eleven moves per cycle. **GREEN, 4 of 4 invariants**:
P1 the adopt refusal equals the truth on 3,300 of 3,300 worlds; P2 the lock reads BROKEN exactly when a pin moved
on 3,300 of 3,300; P3 the RECORD-ONLY alternative (the pre-fold adopt) catches 0 of 2,400 refusing worlds, the
ANY-DRIFT alternative refuses 600 of 900 non-event worlds (every unrelated upgrade and addition), this design 0;
P4 REAL — the live interpreter read twice is SAME with equal digests, and a real venv over the same site-packages
with a planted `numpy 0.0.1` dist-info reads DRIFT, refuses ("interpreter in_venv; locked numpy"), and the lock
names "numpy pinned 2.4.2, installed 0.0.1".

**What running the gate found (its first run was RED, 3 of 4):** 200 of 1,100 worlds a seed refused nothing — a
NEW shadowed copy of a locked name, and a name an upgrade pulled INTO the closure. Both were holes in `compare`
(the reading lost the requirement graph and ignored shadow keys); fixed, pinned by
`tests/test_environment_pins.py::test_plant_the_two_holes_the_gate_found_now_refuse`.

**An incident, caused and fixed in this session:** the gate's first REAL arm planted its dist-info at
`site.getsitepackages()[-1]` of a `--system-site-packages` venv — which is the SYSTEM folder. The live interpreter
carried a fake `numpy 0.0.1` dist-info from 16:42:31 for about 35 seconds; imports were unaffected (they resolve
the package folder), `importlib.metadata` could have read 0.0.1. Removed by this session; no store under `data/`
or `artifacts/` recorded the planted version (searched). The gate now plants under the venv's own `purelib` and
refuses any path outside the throwaway folder. Not a fault row: the defect was in this build's own unlanded gate and
was fixed before any commit; it is recorded here and in the addendum.

**Agreement:** the three legs agree on the mechanism and the narrow refusal. The A-grade sources say an
unrecorded, unpinned environment is the leading cause of failed re-runs; the tree measures exactly that state
(no pins, no record, a second interpreter on PATH) and one benign NumPy step changing nothing; the simulation
shows the closure-scoped refusal matches the truth everywhere while refuse-on-any-drift refuses two thirds of
non-events — the alarm-fatigue cost the case against pinning predicts. They disagree on the dossier's hand-picked
numeric set, resolved for the derived closure (§3).

## 6. Self-resolved provisionals (IN FORCE, AWAITING PRESENTATION via amos-assistant)

* **R-F108-1** — the refusal class is the interpreter (version, build, venv, user-site, site variables) plus the
  installed closure of the DECLARED names; drift outside it is named and never refuses. Break test: P1/P3 above.
* **R-F108-2** — a plain `tools/release.py adopt` refuses an UNRECORDED, UNREADABLE or refusing-DRIFT environment;
  `--interim` names the act on the history row. The same rule R-CL365-1 (ratified, addendum 871) applies to an
  ungated release. A build whose environment moves DURING its gate turns PASS into INCOMPLETE. Consequence stated:
  the current release r20261017-556c49d and every release built before this fold can be re-adopted (rollback is
  unaffected) only with `--interim` — the honest reading, since none recorded what it was gated on.
* **R-F108-3** — the requirements files are corrected from the census (four added, three struck), and the lock is
  the ONE source of versions, applied by `-c requirements.lock`; `requirements.txt` carries names only.
* **R-F108-4** — the nightly question `HC.release.environment` is born in SHADOW (H68) and reads the RELEASE's own
  lock.

## 7. Limits

* **Detects, does not prevent.** The interpreter stays shared; a `pip install` still changes it, and is now SEEN at
  the next adopt and the next night. Prevention is a per-release virtual environment — a separate build, logged through
  the door as CL-385 (new cluster F112-RELEASE-INTERPRETER-ISOLATION, Needs a ruling YES: it changes the interpreter
  the scheduled task runs).
* No hashes: an installed environment keeps no archive hash; `--require-hashes` needs a download (an outward act).
  PEP 751's `pylock.toml` requires hashes, so the lock is in pip's constraints form, not PEP 751's.
* Invisible to it: a native library a wheel loads from the system, a package importable without metadata, a file
  edited inside site-packages under an unchanged version.
* E3 measured one NumPy step; scipy, scikit-learn and the interpreter itself were not stepped.
