# R-CL1527 — should the runtime reach watcher arm the executor and the bar loop? (F345 / CL-1527, carrier of CL-1339's remaining work; session A13, 2026-12-23)

**Four-step: step 4 of 4**

The question. CL-1339's build (b2d2b915, addendum 1725) declared 18 roots in `adaptive_apex/health/runtime_reach.py` and armed every one except `UNARMED_BY_DECISION = ("executor", "bar_loop")`. The source comment says: *"Arming them is a change inside the loop that places venue orders, which the fix drill's step 6 parks for the sitting; asked as a provisional"*. The provisional (`research/R-CL1339-runtime-reach-coverage.md`, Classification): *"Provisional ask to Hussain (via amos-assistant): arm them too. My recommendation is yes."* No answer is on the ledger (grep `UNARMED_BY_DECISION`, 2026-12-23).

## 1. Step 1 — each option broken ALONE on our stores

Measured on this tree, 2026-12-23. Derived from data: the live static census `data/health/reach.json` (run_on 2026-12-22), the live runtime store `data/health/runtime_reach.jsonl` and `releases/current/RELEASE.json`. The script is `research/data/R-CL1527/order_path_reach.py` and its output `research/data/R-CL1527/order_path_reach_2026-12-23.txt`.

- **What arming would reveal.**
  - The executor's `adaptive_apex` import closure is 220 modules. None is statically UNREACHED, but **67 carry 110 functions the static census calls uncalled**: `governance/agent_roles.py` 6, `execution/spread_estimate.py` 5, `research/trial_registry.py` 5, `execution/cost_registry.py` 4, and others.
  - The bar loop's closure is 158 modules, **37 of them carrying 64 uncalled functions**.
  - These are what a runtime record would split into "called by a path the tracer cannot follow" and "dead".

- **Neither registered process places a venue order** (read 2026-12-23 in code). This is the step-6 classification the park rests on:
  - **The executor** (`scripts/loop_executor.py` → `adaptive_apex/runtime/command_executor.py`) walks signed command envelopes. Its runner table maps commands only to `run_prospecting.py`, `fetch_crypto_universe.py`, `run_specifications.py`, `run_full_assurance.py`, `run_component_check.py`, `run_module_selftest.py` and `run_learner_measurement.py`, each run as a child process. No venue client appears in the module (grep `kraken|ibkr|venue|order` finds only a reconciler note and ledger ordering).
  - **The bar loop** is registered in `scripts/daemon_manager.py` as `["scripts/loop_bars.py", "--continuous"]`. Its `--live` flag reads: *"the operator's act: send orders that pass every preflight (never in the registered loop, which runs in shadow)"*. Without `--live`, `send` is None and no live sender is built.
  - So step 6's *"a change inside the loop that places venue orders"* applies to the bar loop's `--live` act only. It does not apply to the registered bar loop or to the executor.

- **The arming is not live anywhere yet.**
  - `releases/current` → `r20261207-0ba5bb7` (commit 0ba5bb7e), and its `runtime_reach.py` has no `UNARMED_BY_DECISION`. The CL-1339 build is b2d2b915 of 2026-12-11.
  - The live store has rows from six roots only: tester 1,888, prospecting 1,838, creation 203, watcher 43, nightly 10, backup 4. **Ten of the twelve roots CL-1339 armed have recorded nothing**, because the standing loops run the release.
  - Every option below takes effect only at the next adopted release, which is Hussain's act (CL-244). The scheduled watcher and backup appear to run code that carries the arming.

- **O1, leave both unarmed (today).**
  - BREAKS: 174 uncalled-by-census functions in the two closures stay unsplittable, and the nightly names the two roots every night as unarmed "by decision". That decision has not been made: it is a provisional with no answer since 2026-12-11, so the record describes a decision that does not exist.
  - Not fixable within the option.

- **O2, arm both unconditionally (the provisional's recommendation).**
  - BREAKS: an operator's `loop_bars.py --live` run would also carry the recorder. That is a change inside a process that sends orders, which is exactly what step 6 parks.
    - The recorder is fail-open and costs +2.2% per call path (`runtime_reach.py` docstring, 200 runs x 10,000 calls).
    - A fail-open recorder can still slow an order path, and that is the sitting's to weigh.
  - Fixable: arm only when the act is not live (O3).

- **O3, arm the executor, and the bar loop only when it runs without `--live`.**
  - This covers every registered (shadow) run and leaves the one order-sending act unarmed, named as such.
  - BREAKS:
    - **(a) the live act's own reach stays unrecorded.** This is the one path where a static miss costs money, and it is named LIMIT, not hidden.
    - **(b) a shadow run's reach is not the live act's reach.** `send` and `reconcile` are None in shadow, so the code behind `_live_sender` and `_live_reconciler` is never traced. The record must say "shadow" on its root, or a reader will take the shadow trace as the live path's.
    - **(c) it re-reads A10's classification.** A10 parked both roots as order path, and this option says only the `--live` act is. That is an R4 (a) contradiction between the code's own `--live` help text and the park comment, recorded and resolved by reading the code, not by preference.
  - (b) is fixable by recording the shadow flag on the root's row. (a) stays a LIMIT.

- **O4, record the order path's reach from the test suite instead** (the live sender exercised under plants).
  - BREAKS: `arm_process` is refused under pytest by design (*"refused under pytest, so a test never claims a loop's root"*, addendum 1725), so a test run would need a second recorder. That duplicates a module, which is addendum 411's named failure. Test reach is also not standing-loop reach, which is the thing R-9's overturn asked for. **Dropped.**

Steps 2 to 4 follow in their own commits.

## 2. Step 2 — sources, quoted from full text

Read in full in this session by a read-only research leg (2026-12-23; rule 1833: no abstracts). Quotes came through a fetch tool that can cut long sentences. The R1/V1 refetch runs on this note before it is presented.

| Grade | Source | Verbatim, scope | Bears on |
|---|---|---|---|
| A | Bouzenia, Krishan, Pradel, "DyPyBench: A Benchmark of Executable Python Software", FSE 2024 (PACMSE 1, art. 167), https://arxiv.org/html/2403.00539v1 | "Remarkably, 51% of the edges in [G_dynamic] remain unrepresented in [G_static]." 39 Python projects, PyCG against DynaPyt; the dynamic graph comes from each project's test suite | Against O1: the static census misses about half of real call edges in Python, so the 174 census-uncalled functions in the two closures (step 1) cannot be read as dead without a runtime record. Peer-reviewed; replication not shown |
| B | Salis et al., "PyCG: Practical Call Graph Generation in Python", arXiv 2103.00587 (read at ar5iv; venue not fetched; academic, selling nothing) | "the effects of functions such as getattr and setattr are ignored." and "on average, 69.9% of all call edges are successfully retrieved." A small hand-labelled set of projects | Against O1: the static tracer's blind spots are exactly getattr-style dispatch, CL-1339's stated reason for a runtime record |
| A | Altmayer Pizzorno and Berger, "SlipCover: Near Zero-Overhead Code Coverage for Python", ISSTA 2023, https://arxiv.org/html/2305.02886v4. **ARGUES THE OTHER WAY** (older mechanism) | "coverage.py, introduces a median overhead of 180% with the standard Python interpreter" and its overhead "precludes its use in deployment". Real test suites; settrace-era tooling | Against arming a live path on a trace-based recorder. Our recorder is PEP 669 first-seen, measured at +2.2% (`runtime_reach.py`, grade D), so this bounds the older mechanism only. It is why O3 leaves the `--live` act out |
| B | Tiwari, Zhang, Monperrus, Baudry, "Production Monitoring to Improve Test Suites", arXiv 2012.01198 (KTH, preprint, selling nothing; read to character 100,000 of 120,466). **ARGUES THE OTHER WAY on cost** | "these methods, covered by the original test suite, but weakly-tested, provide a false sense of trust in the test suite." and "Overhead is an important aspect for interactive client-facing applications." Java, a heavy JVM agent (CPU 3.7% to 21%) | Both ways. Production shows what tests miss (against O4 as a substitute), and instrumenting a latency-sensitive path has a measured cost (for O3's exclusion of `--live`) |
| spec | Shannon, "PEP 669: Low Impact Monitoring for CPython", https://peps.python.org/pep-0669/ (the designer's spec of his own mechanism; not graded A) | "Coverage tools can be implemented at very low cost, by returning DISABLE in all callbacks." and changing events mid-run is "possibly taking hundreds of milliseconds as it triggers de-optimizations." | O3: arm once at process start, never toggled around the live act. A recorder switched on and off per order would pay the de-optimisation each time |
| C | Batchelder, "Coverage.py with sys.monitoring", blog, 2023-12-27, https://nedbatchelder.com/blog/202312/coveragepy_with_sysmonitoring.html (maintainer, free tool) | "should reduce the overhead... often lower than 5%" and "your timings might be different." | Weak support for the recorder's cost; not leaned on (C) |

NOT USED (full text not readable this session): Haas, Niedermayr, Roehm and Apel, "Is Static Analysis Able to Identify Unnecessary Source Code?", TOSEM 2020 (PDF unreadable, ACM 403). It is the candidate source for "static analysis is enough", and two authors are at CQSE, which sells Teamscale. Also Wang et al., ICST 2017, tests against field runs (PDF unreadable), and the PyCG PDF (ar5iv used instead).

No full-text source argues that static analysis alone suffices for Python reach. No source measures a PEP 669 first-seen recorder's overhead in a latency-sensitive loop: the +2.2% is ours (grade D, `runtime_reach.py` docstring).

## 3. Step 3 — options refined, and the recommendation

**Recommendation: O3. Arm the executor, and arm the bar loop only when it runs without `--live`. The `--live` act stays unarmed and named.**

Reasons:
- **O1 is dropped.** The static census misses about half of Python's real call edges (DyPyBench, step 2, A), and it is blind to getattr-style dispatch by construction (PyCG, step 2, B). The 174 census-uncalled functions in the two closures (step 1) cannot be read as dead without a runtime record, and the nightly's "unarmed by decision" names a decision nobody made.
- **O2 is dropped.** It arms an order-sending act. A fail-open recorder at +2.2% (grade D, ours) is cheap, but instrumenting a live, latency-sensitive path has a measured cost and risk (Tiwari et al., step 2, B; SlipCover, step 2, A, on older tooling), and step 6 parks that change for the sitting.
- **O4 is dropped** (step 1): it needs a second recorder, and test reach is bounded by test coverage (DyPyBench).
- **O3 is outside step 6's park as written.** Neither registered process places a venue order (step 1, read in code).

Refinements:
1. **The bar loop's root row carries `mode: "shadow"`** (`live: false`), so no reader takes a shadow trace for the live path's (step 1, O3 break (b)). The `--live` act calls no `arm_process` at all.
2. **Arm once at process start, never toggled** (PEP 669: changing events mid-run de-optimises, step 2).
3. **`UNARMED_BY_DECISION` becomes `("bar_loop --live",)`**, the one unarmed act, and the nightly names it.
4. **It takes effect only at the next adopted release**, as do the other 12 roots CL-1339 armed. That is stated on the record, not hidden (step 1: 10 of 12 have recorded nothing).

What this does NOT decide: whether the `--live` act should ever be armed. That stays Hussain's under step 6, with this note's measurement as its evidence.

## 4. Step 4 — pre-registration (committed before any gate code)

The gate is `scripts/mc_cl1527_reach_value.py`, committed ALONE after this section and before its results. It reads the live static census `data/health/reach.json` and the live runtime store `data/health/runtime_reach.jsonl`, and changes nothing. It tests the recommendation's load-bearing claim: that a runtime record on these roots adds information the static census cannot give.

- **Measured:** the union of functions the armed roots recorded at runtime (every row's `functions`) set against the census's `uncalled` list.
- **P1 (plant, a static miss):** a synthetic runtime row naming a census-uncalled function is read as a STATIC MISS (the census called it uncalled, a loop ran it).
- **T1 (twin):** a census-uncalled function no row names is read as UNCONFIRMED, never as dead and never as a miss.
- **K1 (the census misses on our own code):** of the census's uncalled functions, the count and share the armed roots saw run. PASS when at least one is seen: one is enough to show the census alone cannot call a function dead.
- **K2 (what arming adds, reported):** of the 110 executor-closure and 64 bar-loop-closure uncalled functions (step 1), how many the existing roots ALREADY saw run, and how many only these two roots could ever confirm. The second count is the information O3 buys.
- **K3 (what O3 leaves untraced, reported):** the functions statically reachable only through `scripts/loop_bars.py`'s `_live_sender` and `_live_reconciler`, which O3 leaves unarmed, counted by the same AST closure as step 1.
- **Seeds:** the reading is deterministic. A bootstrap over the runtime rows reports K1's share with a 95% interval on fixed seeds 1527 and 15271 and one fresh `--seed`, and decides nothing.
- **Materiality:** K1 failing (no census-uncalled function seen at runtime) sends the recommendation back to step 3, because the case for arming would then rest on the literature alone.

## 5. Results (gate 9ad9e20d, pre-registration d2ec7132)

**Simulation leg:** scripts/mc_cl1527_reach_value.py

`py -3.14 scripts/mc_cl1527_reach_value.py --seed 23122027` gave **VERDICT GREEN**. Record: `artifacts/mc_cl1527_reach_value/run_2026-12-23.json`. Derived from data: the live `data/health/reach.json` (328 uncalled) and `data/health/runtime_reach.jsonl` (4,015 rows).

- **P1** reads STATIC MISS; **T1** (`alerts/ask.py::build_prompt`) reads UNCONFIRMED.
- **K1 PASS, with a correction to its own reading.** 12 of 328 census-uncalled names were seen at runtime (0.037; bootstrap 95% 0.018 to 0.037 on every seed). But **10 of the 12 are classes**, and a class's body runs when its module is imported, so PY_START on it is not evidence it was instantiated. That is my gate's function-level reading conflating the two. The estate's own comparison, `runtime_reach.static_reach_misses`, works on modules and does not make this error. **Two are real function-level static misses:** `health/milestone_score.py::s1_1_windows` and `testing/promotion_judge.py::calibrate_h`. K1 still passes (at least one), but our census misses far fewer of its own "uncalled" names than DyPyBench's 51% of call edges would suggest. The step-2 literature over-states the gain here, and that is recorded rather than read past.
- **K2, what arming adds:** of the executor closure's 114 census-uncalled functions, the existing roots already saw 4, so **110 can be confirmed only by arming the executor**. Of the bar loop's 65, 3 were seen, so **62 only by arming the bar loop**.
- **K3, what O3 leaves untraced:** 25 modules are reachable only through `_live_sender` and `_live_reconciler`: the venue connectors (`connectors/kraken_adapter.py`, `ibkr_adapter.py`, `binance_adapter.py` and others). They hold 4 census-uncalled functions. This is the cost of keeping the `--live` act unarmed, and it is named as a LIMIT.

**What the results add.** Arming the two registered roots is what can settle 172 census-uncalled functions (110 + 62) one way or the other. The prior that the census is badly wrong is weaker on our code than the literature suggests (2 real misses of 328 seen so far). So the value of arming is mostly confirming dead code, not finding hidden calls, and that is still worth a +2.2% fail-open recorder on two processes that place no orders. The recommendation stands. Its stated reason shifts from "the census misses calls" to "the census cannot confirm what is dead".

**Agreement:** the code, the record and the research agree that the two registered roots place no orders and that a runtime record is the only way to settle the 172 names. They DISAGREE on the size of the static census's blind spot: the literature measures about 51% of call edges missed in open-source Python, and our store shows 2 of 328 uncalled names actually run. That is a different measure (names, not edges) on a different population (an estate whose census was built against its own dispatch), and the gap is the finding. The `--live` act's 25 connector modules stay unarmed, his to decide under step 6.

**READY state:** read by `tools/ask_readiness.py` on this note at its results commit.
