# R-F22 — harnesses, tests and daemons that contaminate what they measure

*F22 `HARNESS-HYGIENE`: CL-85, CL-86, CL-102, CL-112, CL-156, and CL-201 (logged
by this act). 2026-10-09, session `-f2`. The gate is
`scripts/mc_f22_harness_hygiene.py`; its artifact is
`artifacts/mc_f22_harness_hygiene.json`.*

**Why these six are one cluster.** Each is a measurement or a maintenance act whose
own machinery changes, or fails to see, the thing it is about: a planted judge that
can write the live loop store (CL-85), a daemon watch set that does not hold the code
the daemon runs (CL-86), a probe that deletes the config's reasons while setting its
values (CL-102), a determinism test that asserts exclusive use of a counter the
running loops share (CL-112) and writes it unlocked (CL-201), and an isolation test
that pins a live store's count instead of the property (CL-156).

## 1. Station 1 — each row re-verified, and what it restated

| row | the row said | measured 2026-10-09 | consequence |
|---|---|---|---|
| CL-85 | the planted harness writes `bg_regime_lag_live.json` live | **the write half is CLOSED by I06** (`loop_sandbox`, 2026-10-03): a PEP 578 trace of the real `judge_survivor` on a plant that passes every door made 18 writes, **0 outside the scratch**. The read half is open — 19 live files are read — but `judge.py` makes g3/g4 records and g5 an annotation, so no read moves the verdict state | the residual is structural: the sandbox is a denylist BY NAME over the loop module's namespace; a path any other module binds would leak silently |
| CL-86 | the closure omits `scripts/run_specifications.py` | **that half is CLOSED by I05**: the creation closure (132 files) holds it. An independent oracle — import each registered loop in a fresh process and list what LOADED — found **two misses the row never named**: package `__init__.py` files (7 import code; the creation loop loaded `compliance/sharia.py`, `purification.py`, `universe.py` through `compliance/__init__.py`, none watched) and a file loaded by PATH (`tools/sectiongraph.py`, via `spec_from_file_location` in `l_emitter`) | **7 of 9 loops** loaded a file their watch set did not hold; `HC.daemon_code` is GREEN nightly because it recomputes the manager's own fingerprint over the same set, so it cannot see the walker's miss |
| CL-102 | `safe_dump` strips every comment | confirmed: `scripts/ibkr_probe_prepare.py` still wrote `yaml.safe_dump(cfg)`; on today's file 176 comments become 0 and 269 lines 77 | the next authenticated run strips them again |
| CL-112 | the test asserts exclusive ownership of a shared counter | confirmed, and **worse**: the test calls `build_l` OUTSIDE the emit lock, so it is itself an unlocked WRITER of production's counter | logged as CL-201 |
| CL-201 | (new) | the live counter reads **~9,920** while the charter checker's memo reads **27,759** (2026-10-05) and CL-112 sampled ~30,034 (2026-10-06): the sequence went BACKWARDS. `_next_seq` truncates before it writes and reads a failed parse as 0: three unlocked callers left a temp counter at **9 and 43 after 9,000 calls** | the page reads a falling seq as INTEGRITY; the charter's P1 identity will report a stuck emitter |
| CL-156 | the test pins ≥ 100 blocks; 82 exist; the filter counts equities | confirmed; the property (an fx failure leaves the other blocks alone) holds | — |

## 2. Route (R4), in order

| step | what it says | outcome |
|---|---|---|
| 1 own data | the PEP 578 trace (CL-85), the import oracle (CL-86), the real config (CL-102), the live counter and the charter memo (CL-201), `cost_blocks_for` on today's stores (CL-156) | every row re-measured; two rows half-closed already; one new fault |
| 2 the docstrings | `loop_sandbox`: "a path the loop builds inside a function from a literal ... is not seen"; `_emit_lock_acquire`: "on timeout the emit proceeds WITHOUT the lock"; and "two unlocked writers can mint EQUAL seqs" | the limits the fixes had to close were already written down by their owners |
| 3 provenance and scope | I05 and I06 (addendum 496 build order, 2026-10-02/03) each fixed the half its row named | neither carried a disposition for CL-85 / CL-86 — the rows read OPEN |
| 4 who consumes | `render_l` is the ONLY caller of `build_l` in either tree; 44 modules read `config/system.yaml` and its probe values reach `live_ibkr_adapter.py` order placement; six consumers read the closure | the seq can move into `render_l`; an overlay file would be a money-path change |
| 5 the store of what happened | `invariant_last_seq.txt` 27,759 against `emit_seq.txt` ~9,920 | R4 (a): a contradiction between two owners IS the finding |
| 6 the ledger | addenda 591 (I06), 581-era I05 note, 496; no ruling on any row | no ruling needed; every row reads "Needs a ruling: no" |
| 7 external research | §3 | reached only after 1–6 |

## 3. Leg 1 — the literature (graded; quotes read from source by a research agent, checked by substring against extracted text)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Saltzer & Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), 1975 | "Base access decisions on permission rather than exclusion" | the fence is an ALLOWLIST of roots, not a denylist of stores |
| A | Gyori, Shi, Hariri & Marinov, ISSTA 2015 (PolDet) | tests that modify shared file-system state pollute later ones; 194 of 324 reports were relevant | a refusal is recorded as a LEAD, never as a confirmed defect |
| A | Shi et al., ESEC/FSE 2019 (iFixFlakies) | polluters and victims: state-polluting tests break order-dependent ones | the harness is the polluter, the live loop the victim |
| A | Luo, Hariri, Eloussi & Marinov, FSE 2014 | 47% of order-dependent flakes are on external resources; "ignoring the failure every time is equivalent to removing the test" | CL-112: fix the dependency, never rerun |
| A | Gruber, Lukasczyk, Kroiß & Fraser, ICST 2021 | order dependency is 59% of 7,571 Python flaky tests; 95% confidence of non-flakiness needs 170 reruns | CL-112: rerunning cannot certify the old test |
| A | Parry, Kapfhammer, Hilton & McMinn, TOSEM 2022 | "no clear, optimum number of reruns"; shared files are the shared resource to filter on | CL-112 |
| A | PEP 578 and the `sys.addaudithook` docs — **the source that argues the other way** | "This is not sandboxing"; hooks "are not suitable for implementing a 'sandbox'"; child processes are not covered | the fence is a tripwire, children are counted and void hermeticity unless on the measured read-only list |
| A | Chen et al., ACM Computing Surveys 51(1), 2018 | a metamorphic relation between executions needs no absolute oracle; relations are "necessary (but not sufficient)" | CL-156 becomes a relation, with a non-vacuity guard |
| A | van Deursen, Moonen, van den Bergh & Kok, XP2001 | Mystery Guest and Resource Optimism: a test on an external resource fails when the resource changes | CL-156's count against a growing store |
| A | Panichella et al., ICSME 2020 — **against** | a smell detector misclassified over 70% of smells | the rewrite rests on the measured failure, not on a smell label |
| A | Mokhov, Mitchell & Peyton Jones, JFP 2020 | a static over-approximation of dependencies is safe "but not vice versa"; a dynamic loader is INDIRECT | CL-86 errs toward MORE watched files |
| A | Holkner & Harland, ACSC 2009 — **against** pure static | static analysis of Python is "necessarily imprecise"; modules are imported by name | the runtime oracle is enforced in a test, not only the walker |
| A | YAML 1.2.2 §3.2.3.3 and §6.6 | comments "must not have any effect on the serialization tree or representation graph" | CL-102: every load/dump round trip is lossy by specification |
| B | ruamel.yaml docs and changelog (open-source author; sells nothing) | round-trip comments are its purpose; edge cases still fixed in 2025 | not adopted: a whole-document re-emit is what failed |
| B | Micco, Google Testing Blog 2016 (Google sells cloud and CI) | rerun-and-quarantine is economic at scale and "encourages developers to ignore flakiness" | the pro-rerun source names its own harm; not leaned on |
| A | Kubernetes Server-Side Apply; git-config includes (specifications) | a machine-owned layer avoids editing the human file, at the cost of a second place a value lives | rejected for CL-102: 44 readers, money path |

## 4. Leg 2 — MEASURED on this tree (D)

- **CL-85.** PEP 578 trace of the real judge on `PLANT-VEHM.US` / `ts_momentum`
  (seed 20261006, PASSED): 18 writes, 0 outside the scratch; 19 live reads, none
  reaching a door. Two failing plants traced: 18 and 41 writes, 0 live.
- **CL-86.** Static closure before → after, and loaded-but-unwatched before → after,
  per registered loop: creation 132 → 144 (11 → 0), tester 152 → 165 (1 → 0),
  fabric 89 → 98 (2 → 0), cost_sensitivity 138 → 150 (2 → 0), venue_fees 31 → 46
  (1 → 0), regime 61 → 78 (3 → 0), cross_asset 28 → 62 (3 → 0), executor and
  alerts 359 → 368 (0 → 0). **The cost, from git (539 commits in 30 days):
  restart-triggering commits +0 creation, +0 tester, +0 fabric, +2 regime, +1
  executor, +30 cross_asset** — and the 30 are TRUE dependencies:
  `cross_asset_panel → market_data → governance/__init__ → authority →
  eligibility_registry → config → config_resolution → cost_registry`. Before
  the fix the cross-asset loop ran stale registry code after each of them.
- **CL-201.** Live counter ~9,920 vs the checker's memo 27,759; three unlocked
  callers × 3,000 calls: the first version ended at 9 and 43 with 324 and 302 falls
  of more than 10; the rewrite, 0 falls of more than 10, 0 skips.
- **CL-102.** The real config: six edits keep 176 of 176 comments; `safe_dump` keeps 0.
- **CL-156.** Today's stores: 82 non-fx blocks; the relation is right on 4 of 4
  worlds, the pinned count on 1, the count re-pinned to 80 on 2.

## 5. Leg 3 — SIMULATION and planted controls (`scripts/mc_f22_harness_hygiene.py`)

Five arms, each a healthy twin and plants on the same path (R24 block in the gate):
**GREEN, 13 of 13 plants RED** — FENCE 3/3 (non-loop module leak, swallowed leak,
`os.replace` into the live tree; the honest run refused nothing and kept its recorded
PASSED), SEQ 1/1 (the first `_next_seq` falls; the current one never by more than the
number of callers), FX 3/3, YAML 5/5 traps plus a 3,000-world seeded fuzz losing no
comment, CLOSURE 1/1 (the walker without the two fixes misses on every loop it missed
before).

**Agreement:** the three legs agree on every mechanism. The literature says
default-deny (Saltzer), fix-don't-rerun (Luo, Gruber, Parry), relation-not-count
(Chen), over-approximate dependencies (Mokhov), and that a YAML round trip cannot keep
comments (YAML 1.2.2); the measurements found each defect on this tree and the plants
fail exactly where the literature says the old designs fail. They DISAGREE in one
place, and it is carried as a limit: Mokhov and Holkner argue for a RUNTIME trace
unioned with the static set, and what is built is a static walker extended to the two
measured misses plus a runtime oracle that is a TEST at import time — a file loaded by
a computed path first reached after import is still unseen.

## 6. Gap (R3), and what each build does that its check does not require

| row | gap | built | beyond the check |
|---|---|---|---|
| CL-85 | no proof a planted run is hermetic; the sandbox moves names, not writes | `adaptive_apex/research/write_fence.py`, armed around `judge_survivor` in both plant harnesses; a non-hermetic cell is marked on its verdict row and the run exits 3 | covers every module and any harness; records swallowed refusals; counts unmediated children |
| CL-86 | the walker skipped package `__init__` files and path loads under `tools/` | `import_closure.package_inits`, `PATH_LOADED_ROOTS` | an INDEPENDENT oracle test over every loop `daemon_manager.LOOPS` registers, which `HC.daemon_code` structurally cannot be |
| CL-102 | no way to set a value in a commented config | `adaptive_apex/governance/yaml_scalar_edit.py`; the probe's `record_probe_values` | two proofs and named refusals; serves any hand-maintained YAML |
| CL-112 | a check asserting what the design never promised | the `+1` struck; the counter's contract asserted on a counter the test OWNS (`tests/test_emit_seq.py`) | — (a check repair; its own act) |
| CL-201 | the counter can reset and tests were unlocked writers of it | `_next_seq` writes whole through `durable_replace` and refuses to mint from an unreadable file; `build_l` is pure and `render_l` mints under the lock | every caller of `build_l` stops touching production state |
| CL-156 | a count stands in for a relation | the differential relation with a non-vacuity guard | catches a partial loss the count never could |

## 7. Decisions made here, self-resolved under the 2026-10-01 delegation (addendum 477), PROVISIONAL

1. **`tests/test_health_daemon_code.py::test_a_first_party_script_import_is_followed`
   gains one required file** (`adaptive_apex/__init__.py`) in the act that builds
   CL-86. R3 forbids changing a check to accommodate a build; this ADDS a requirement
   and removes none, and the list it extends encoded the very miss the oracle
   measured. Struck in place in the test; Hussain may rule it a separate act.
2. **A `.pyc` write into `__pycache__` is exempt from the fence**, counted. The
   alternative, `sys.dont_write_bytecode` while armed, changes the code under test's
   import behaviour.
3. **The live emit counter is restored once**, under the emit lock, to one above
   the largest value any observer recorded, after the fix lands; before and after are
   on the ledger. Not doing it leaves the charter's P1 identity reading a stuck
   emitter until the counter climbs past 27,759 on its own.
4. **CL-112's repair and CL-201's build are separate commits**, in that order, so
   the check is never changed in the act that needs it changed.

## 8. Limits, stated

- The fence mediates Python-level writes only (PEP 578): C code that raises no event,
  `ctypes` and child processes are outside it; a child not on `pool_witness`'s
  measured read-only list voids the hermetic claim by argv. Reads are not fenced:
  the judge reads 19 live files into g3/g4/g5, which record and annotate only.
- The weekly counterfactual re-judge (`scripts/counterfactual_cost_rejudge.py`)
  runs its judge in worker processes guarded by `pool_witness` for the pool only; it
  is not fenced here (it is another cluster's file and a multi-process design).
- The closure oracle sees what LOADS at import. A path computed at run time and
  first reached after import is invisible to both the walker and the oracle.
- The emit counter can still lose an update between two UNLOCKED callers (bounded by
  the number of callers); `render_l` holds the lock, and after this act no test is a
  caller.
- `yaml_scalar_edit` edits block mappings with single-line scalar targets only.
- The differential fx relation proves isolation on today's stores, two calls apart;
  a targeting-table write between the two calls would read as a difference (the
  fabric writes it about weekly).

## 9. Pre-mortem — how this could be wrong

- **The fence's honest run passes because the plant chosen writes little.** Answered
  by tracing the plant that passes EVERY door, the longest path the judge has.
- **The closure oracle passes because import is lazy.** Stated as a limit; the
  walker is deliberately an over-approximation of the oracle, never equal to it.
- **The seq rewrite skips emits under contention.** The gate's SEQ arm counts skips:
  0 in 3,000 contended calls.
