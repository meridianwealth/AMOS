# R-CL591-CL592 — what a close must run, and what it may read instead

F140-CLOSE-COST, second hand, session prod-6c, 2026-11-09. Rows CL-591 (correctness) and CL-592 (speed).
The evidence the hand came with is the read-only replay `artifacts/close_speed_replay_2026-11-09`
(commit 0674d065, scripts s0 to s8), read here and extended, never re-derived.

## 1. Route (R4) and the gaps (R3)

- **CL-591.** `import_graph.gate_modules` follows `adaptive_apex` imports, dotted `adaptive_apex` strings and a
  top-level `scripts/x` import. It does not follow `import scripts.x`, `from scripts import x`,
  `from scripts.x import y`, `tools.x`, a sibling gate, or a relative import. Today a change to
  `scripts/run_specifications.py` selects no gate that reaches it in those forms. On 2026-11-09 that was
  65 of 363 gates, including mc_f12_station and mc_f102_averaged_trading (RED at 1bfefe2c, which F89's close
  passed). The suite selector `test_select.direct_edges` already reads every one of those forms. So the gap
  is that the gate selector does not use the reader that exists, not that no reader exists.
- **CL-592.** `gate_verdicts.find` keys a GREEN on (gate, COMMIT, gate digest, date, python), so a later
  commit that touched none of a gate's files re-runs it. The nightly promotion and the attribution write
  nothing. Two closes on one head both run the same gate. `verify` runs G after T has failed. `submit` cannot
  see T's static half, because `verify(run_tests=False)` skipped it.

## 2. Sources, graded

| Grade | Source | Says | Use here |
|---|---|---|---|
| A | Gligoric, Eloussi & Marinov 2015, ISSTA (graded in `research/R-CL554-suite-time-build.md`) | a test is re-run only when a FILE it depends on changed, checked by checksum | the key is the blob ids of the closure, not the commit |
| A | Shi, Hadzi-Tanovic, Zhang, Marinov & Legunsen 2019, OOPSLA (same note) | **argues the other way**: static selection misses reflection-loaded dependencies | the reuse key is the WIDE closure (imports plus string-named files), wider than what selects |
| A | Machalica et al. 2019, ICSE-SEIP (same note) | **argues the other way on cost**: a full transitive selection is too expensive at scale, and a learned selector catching 95% was accepted | the cost of widening is measured (§3), and reuse, not dropping gates, is what pays for it |
| A | Luo et al. 2014, FSE (same note) | flaky tests exist; order and async waits are the main causes | stated limit: a flaky GREEN reused is believed, as on the same commit before |
| B | Bazel, *Common definitions* (tags), read 2026-11-09 at bazel.build/reference/be/common-definitions. Google's build tool documents its own behaviour; nothing is sold | *"`external` keyword will force test to be unconditionally executed (regardless of `--cache_test_results` value)"*; *"`no-cache` keyword results in the action or test never being cached"* | a result whose inputs are outside the key is never reused: the estate's declared live-state manifest already does this; the undeclared readers are date-keyed (§4) |
| B | Bazel, *Test encyclopedia*, read the same day | *"Tests should be hermetic ... If tests are not properly hermetic then they do not give historically reproducible results."* | why a clock or live-store reader cannot carry a GREEN across days |

**Reconciled.** The code shows two readers, one blind to six import forms. The vault (CL-560's row) shows the
intent: widen, then decide whether to thin. The research supports a file-level key that must be wide.
The three agree on keying by content and on widening. They differ on cost. Machalica's alternative,
accepting misses, is not taken: CL-591's row is a miss that let a broken fold close. Reuse on unchanged
bytes is taken instead.

## 3. Measured (the replay, extended, and new)

- **Reuse policies** (replay s7 on 3.3 days of record, today's rule = 139.4 gate-hours). Wide closure,
  clock-dated, nightly fed, failing base reused on the same commit: 48.1 h saved, no recorded RED hidden.
  Script digest alone: 83.7 h saved, but 57 failures hidden, 50 of them from changed code.
- **New, this hand: live-store readers date-keyed too.** 47.3 h saved, no failure hidden, no base excuse
  (`s7b`, scratch copy of s7 with one variant added). Excluding live-store readers outright, the replay's
  own variant, keeps only 19.8 h.
- **New: the price of CL-591.** On the eight replayed closes (base..head, an over-estimate), the corrected
  closure selects 191 to 323 gates where the legacy reader selected 86 to 298. That is 0.2 to 6.9 more
  gate-hours per close, priced at each gate's recorded mean (the median for 25 to 47 unrecorded gates). The
  legacy set is contained in the corrected set on all eight. mc_f12_station and mc_f102 are selected on every
  one.
- **New: the key on the real tree.** At HEAD all 363 gates key. Before case folding, 321 did not: Windows
  resolves `health/CHECKERS` against the tracked `health/checkers`. 166 gates are date-keyed.
- **The NOT CLOSED record.** Of five, two failed on a T fault visible without running a test (F89: a cluster
  file differing from HEAD; F04: a test not at HEAD). Three failed on red tests. Four of the five ran G to the
  end after T had failed.

## 4. Rulings self-resolved (marked for Hussain)

- **R-CL591-1.** The selecting closure reads every import form, relative imports included. Both of CL-560's
  options widen, so this pre-empts only the widening; the thinning choice stays CL-560's, Hussain's.
  `gate_closure.SELECTION = "legacy"` reverts it.
- **R-CL592-1.** A gate whose own text reads the clock, or names a live store, carries the run date in its
  key. The basis is the measurement in §3 plus Bazel's hermeticity line. It is weaker than Bazel's `external`,
  which is the manifest's never-reuse.
- **R-CL592-2.** Only a RED is read back as failing, only at a base side, and only on the same base commit
  and closure key (TIMEOUT and ERROR are load).
- **R-CL592-3.** G is skipped once another check failed (`handoff_check.FAIL_FAST`). The verdict is NOT CLOSED
  either way. What is lost is G's report of reds, which the next close produces.

## 5. Pre-registration (written before the gate's first run)

Gate `scripts/mc_cl591_cl592_close_cost.py`, seeded synthetic estates through the REAL functions:
- **I1 SELECT_REACH**: the REAL `release_gates.select` over the REAL `gate_closure` index selects every gate whose
  TRUE import closure (an independent BFS over the generated edges) holds a changed file. Plant
  `legacy-reader` must turn it RED.
- **I2 REUSE_SAFE**: over random commits, days and closes, the REAL `gate_verdicts.split` and `rows_for`, with
  keys from the REAL `closure_digest`, never read a GREEN where the planted truth is RED, and never read back a
  failing base that is not failing. Plants `digest-only`, `undated`, `base-any-commit` and `timeout-read` must
  each turn it RED. The savings are reported, never gated.
- **I3 SHIPPED_TREE**: at the gate's own commit, a change to `scripts/run_specifications.py` selects
  mc_f12_station and mc_f102_averaged_trading. No gate is keyless. mc_f49_windowed_rho (clock) and
  mc_tiered_cost_pass_rate (live store) are date-keyed. Plant `legacy-reader` turns it RED.
- **I4 FAIL_FAST**: the REAL `verify`, with T failing, never calls G. Plant `no-fail-fast` turns it RED.
- **LIMIT world** (reported, not gated): a dependency neither imported nor string-named is outside the key, and
  the count of GREENs it hides is printed.

## 6. Results (the gate as pre-registered, run 2026-11-09)

Evidence is in `artifacts/cl591_cl592_close_cost_2026-11-09/`.
- **Unplanted, seed 591592: GREEN.** I1: no miss over 12 worlds. I2: no GREEN hidden and no false base
  across 944 runs, with 43.8% of gate runs read from the record. I3: GREEN at the gate's own commit. I4: GREEN.
- **Seed 7: GREEN**, with the same zeros.
- **Every plant RED.** `legacy-reader` misses 66 reaches and turns I3 RED too. `digest-only` hides 133
  GREENs. `undated` hides 107 GREENs and reads back 7 false bases. `base-any-commit` reads back 429 false
  bases. `timeout-read` reads back 11. `no-fail-fast` runs G after T failed.
- **One of the gate's own designs was false, and running it found that.** At a 5% base-timeout rate,
  `timeout-read` read GREEN: a newer GREEN on the same bytes nearly always cancelled the TIMEOUT row before it
  could be read back. So the plant could not fire. The world's rate is now 25%; the unfireable run is kept
  under its own name. The other four I2 plants were run at the old rate and were RED there.
- **LIMIT world** (one gate in three with a dependency neither imported nor named): 12 GREENs hidden on
  seed 591592, 4 on seed 7. This is the stated residual. The age bound is what limits it, and the replay of
  the real record found none.
- **The shipped path.** The key read 321 of 363 gates as keyless on the real tree until case folding was
  added (§3). No synthetic world could have shown that.

Agreement: the three legs agree that a GREEN may be read wherever every file its gate can be seen to load is
byte-identical, and nowhere else. The literature names the file as the unit; the replay of our own record
found no RED hidden at that rule and 57 hidden at the script digest alone; the simulation hides nothing
until a dependency is planted outside every edge the reader sees. They disagree on one point: Bazel never
caches a non-hermetic test, while this build date-keys the undeclared clock and live-store readers. The
replay measured that at no hidden RED, and the declared live-state gates still follow Bazel's rule.
