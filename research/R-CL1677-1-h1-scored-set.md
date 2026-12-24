# R-CL1677-1 — what the F139 H1 probe scores against a pytest session's loaded modules (F139 / CL-1677, session A14, 2026-12-24)

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

**Four-step: step 4 of 4 under way (pre-registration landed; the gate and results follow, each in its own commit)**

Row CL-1677: the selector-reach gate's H1 probe (`scripts/mc_f139_selector_reach.py` `probe`, pre-registered at
d26e88ed) scores the HARNESS arm alone against what a pytest session loads. Since CL-1251 (f03bd404) the selector
carries the root package's import-time modules through `boot` (`adaptive_apex/governance/test_select.py` `boot`,
and `Index` reach `closures | harness | boot`). At test-select-5, then, every harness arm reads inadmissible on
`adaptive_apex/token_owner.py`. Changing what H1 scores repairs a registered check (§46.3), so it is an ask.
Companion: `research/R-CL1659-1660-selector-gate-records.md`.

## 1. Step 1 — each option broken ALONE on our stores

Measured 2026-12-24 at e41bd456, read-only: `research/data/R-CL1677/break_options.py`, output `break_options.out`.
Inputs: `artifacts/mc_f139_selector_reach/probe_test-select-5_r1.json` (four configurations: hermetic, live, unset,
xdist2) and this tree's `test_select.Index(...).boot` = `adaptive_apex/__init__.py`, `adaptive_apex/token_owner.py`,
`scripts/__init__.py`, `tests/__init__.py`.

| Option | What H1 scores | one-hop misses | static misses | import-time misses | H1 verdict |
|---|---|---|---|---|---|
| A, as registered | harness alone | 1 (`token_owner.py`) in each of 4 configs | 1 in each | 7 in each | RED for ever: no harness rule can carry what CL-1251 moved to `boot` |
| B | harness with `boot` (the part of the shipped reach every test gets) | 0 in each of 4 | 0 in each | 6 in each | one-hop admissible; import-time still inadmissible, so H1 still separates the rules |
| C | drop H1; rely on H4 (the dynamic sample) | — | — | — | H4 reads per-test opens, not a whole session's loads; CL-1678 shows H4 has the same drift |

**What breaks each, alone:**
- **A** cannot pass while the selector ships CL-1251's design: the module it misses is one the shipped selector reaches
  by construction. Its RED says nothing about the harness rule.
- **B** breaks if `boot` were wrong, because H1 would then stop checking what `boot` claims. Measured: `boot`'s four
  files are package markers plus the one module `adaptive_apex/__init__.py` line 4 imports at import time; the
  probe's sessions load all four. B also keeps H1's discrimination: the import-time rule still misses 6.
- **C** loses the only check of a whole session (xdist, live and unset environments). H4 samples single tests.

## 2. Step 2 — sources, read in full, quoted

Read in full 2026-12-24 by this session's research leg for R-CL1676-1 (the same PDFs; no new fetch). Grade first.

| Grade | Source | Verbatim | Bearing |
|---|---|---|---|
| A | Gligoric, Eloussi, Marinov 2015, Ekstazi, ISSTA, https://users.ece.utexas.edu/~gligoric/papers/GligoricETAL15Ekstazi.pdf | §1: "RTS is safe if it guarantees that the subset of selected tests includes all tests whose behavior may be affected by the changes." | safety is a property of the WHOLE selection: what a session loads must be inside what the selector reaches, by whichever part carries it. That is option B's set, not A's |
| A | the same (Ekstazi, https://users.ece.utexas.edu/~gligoric/papers/GligoricETAL15Ekstazi.pdf), arguing the other way on observed dependencies | §5: "if a dependency changes for another run that was not observed, the test will not be selected." | an OBSERVED-load check is never complete: four probe configurations cannot prove the harness rule carries everything. This argues against C (leaning on the dynamic sample's observations alone) and for keeping H1's per-rule comparison |
| A | Bell et al. 2018, DeFlaker, ICSE, https://doi.org/10.1145/3180155.3180164 | §2.3: "If any non-code files changed since the last run, DeFlaker warns that the failing test might be flaky and that the non-code changes may have caused the failure." | coverage must include what runs at import, not only edited code: the root package's import is such a path, and `boot` is where the selector puts it |

**Graded leg: decide on A** (Ekstazi). No source speaks to Python package-import reach specifically; that is our
design (CL-1251).

## 3. Step 3 — options refined, and the recommendation

- **B' (RECOMMENDED): H1 scores each harness rule together with `boot`, the shipped Index's own, computed on the
  probe's work tree; the record lists `boot` beside the arms.** This is the set the shipped selector adds to every
  test's reach (`closures | harness | boot`) less the per-test closure, so H1 asks whether a session loads anything
  the selector never gives a test. It keeps H1's per-rule comparison: import-time still misses 6.
- **A: keep H1 as registered.** It reads RED for as long as CL-1251's design ships, and so blocks the release gate
  on a design decision, not on a loss of reach.
- **C: drop H1.** Ekstazi §5 is the case against it: an observed-load check is incomplete, and the dynamic sample is
  one more observation, of single tests.

**Break-test of B' (the seven items):**
- reused holdout: the four probe configurations are the ones d26e88ed registered; nothing is tuned on them. Holds.
- hindsight labels: B' is defined by the shipped reach expression, not by which module happened to be missed. It
  would cover any module `boot` carries, not only `token_owner.py`. Holds; the gate plants a different boot member.
- small N per cell: four configurations, one session each, as registered. Stated, unchanged.
- uncounted trials: none beyond the three options of step 1.
- cost differences: none; `boot` is already computed by `Index`.
- a settled ruling it re-opens: it amends H1 of a registered gate (d26e88ed), which is why this is an ask.
- an existing module it duplicates: it CALLS `test_select.Index(...).boot` and does not copy it. That is CL-1678's
  lesson: a gate's copy of the reach drifts.

**RECOMMENDATION: B'**, because it scores what the selector ships and keeps the comparison H1 exists for. Until he
rules, nothing changes: the gate keeps reading RED on H1.

## 4. Step 4 — pre-registration (committed alone, before the gate exists)

**Gate:** `scripts/mc_cl1677_h1_scope.py`, to be committed alone after this section. It reads the committed probe
record `artifacts/mc_f139_selector_reach/probe_test-select-5_r1.json` and this tree's `test_select.Index(...).boot`,
and scores B' in each of the record's four configurations. It runs no pytest session and reads no live store.

**Criteria:**
- **G1** B' finds the one-hop and the static rule admissible (no loaded module missed) in all 4 configurations.
- **G2** B' keeps discrimination: the import-time rule is inadmissible in all 4 configurations.
- **G3 (plant: boot emptied)** with `boot` replaced by the empty set, B' finds one-hop inadmissible in all 4
  configurations. That shows G1 rests on `boot` and not on a scoring that admits everything.
- **G4 (plant: one boot member dropped)** with `adaptive_apex/__init__.py` removed from `boot` (a member other than
  `token_owner.py`), B' finds one-hop inadmissible in at least one configuration if that file is loaded there, and
  the gate prints whether it is. This is the hindsight-label check: B' does not admit only the module that was missed.

**Materiality:** each criterion is a set inclusion over named modules, with no threshold. One missed module is the
registered failure unit of H1 (d26e88ed).

**What would make me drop B':** G1 or G2 failing, or G3 not firing.

## 5. Results, against the pre-registration at 92f7de9d (gate f27117ea, one run)

Output `research/data/R-CL1677/gate_2026-12-24.txt`, rc 0, **PASS**.

- **G1 PASS:** B' finds one-hop and static admissible in all 4 configurations (0 modules missed).
- **G2 PASS:** import-time is inadmissible in all 4 (6 missed), so H1 still separates the rules.
- **G3 PASS:** with `boot` emptied, one-hop misses 1 module in each of the 4 configurations. G1 rests on `boot`.
- **G4 VACUOUS, stated plainly:** `adaptive_apex/__init__.py` is loaded in no configuration of the record, so the
  plant had nothing to remove. The hindsight-label check, that B' does not admit only `token_owner.py`, is
  therefore NOT established by the gate. It rests on the definition alone: B' scores the shipped `Index.boot`
  expression, which names four files, three of them package markers. A G4 premise must be chosen from the record
  before it is registered; this one was chosen from `boot` without reading the loaded sets.

**Simulation leg:** scripts/mc_cl1677_h1_scope.py

**Agreement:** the measurement (step 1), Ekstazi's safety definition and the gate agree. A session's loaded modules
fall inside what the shipped selector gives every test, and H1 should score that set (B'); the plant shows the
admission rests on `boot`. They disagree on one point: Ekstazi §5 says no observed-load check is complete, and
G4's vacuity is a small instance of it, since the record cannot show what it never loaded.

**RECOMMENDATION, restated: B'.** Until he rules, nothing changes.
