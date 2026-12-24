# R-CL1676-1 — what population the CL-554 replay scores the selector on (F139 / CL-1676, session A14, 2026-12-24)

Row CL-1676 (logged by A14 through the door, 2026-12-24): the CL-554 replay pools the fixed 200-commit
co-change history with the nightly pairs read from the LIVE `data/governance/promotion_acts.jsonl`, which grows;
at test-select-5 the pre-registered arm rule picks `all` where the selector ships `tests`, and the whole change
is the nightly stream. The question for Hussain: on what population the ruled arm and regex rules (CL-554,
`research/R-SUITE-TIME-modular-tests-one-runner.md` §4, `research/R-CL554-suite-time-build.md` §2 at ae245438)
score the shipped selector. It is a repair of a ruled check (§46.3's route), never taken with a build (R3).

**Four-step: step 1 of 4**

Companion: `research/R-CL1659-1660-selector-gate-records.md` (the build that wrote the record this reads).

## 1. Step 1 — each option broken ALONE on our stores

Measured 2026-12-24 at fcbad6b27, read-only: `research/data/R-CL1676/break_options.py`, output
`research/data/R-CL1676/break_options.out`. Inputs: `artifacts/mc_cl554_suite_time/replay_test-select-5.json`,
the gate's own `nightly_events()` over the live `promotion_acts.jsonl` (23 pairs, 117 events), and
`tests/live_state_tests.json`. The arm is the SHIPPED `tests` arm; the bar is the ruled one (recall >= 0.95 and
one-sided 95% Clopper-Pearson lower bound >= 0.90).

| Option | What it scores | n | hits | recall | lower | passes |
|---|---|---|---|---|---|---|
| O1 as ruled | co-change + every live nightly event | 412 | 372 | 0.903 | 0.876 | no |
| O2 | co-change only; nightly read beside, never pooled | 295 | 282 | 0.956 | 0.931 | yes |
| O3 | O1 frozen at a snapshot of the stream | = O1 today | | | | no |
| O4a | nightly less live-lane tests | 404 | 369 | 0.913 | 0.887 | no |
| O4b | O4a, pairs of at most the median span (240 files) | 354 | 319 | 0.901 | 0.871 | no |
| O4c | nightly on pairs whose diff touches a `.py` under the roots (21 of 23) | 402 | 372 | 0.925 | 0.900 | no |
| O4d | O4c less live-lane tests | 395 | 369 | 0.934 | 0.910 | no |

**What breaks each, alone:**
- **O1** breaks on its own input: the misses sit on the SMALLEST pairs, not the large anchor jumps (every pair of
  span 76 files or more has 0 misses). `be4a4175e9..2b0dafe951` changed ONE file,
  `research/R-CL946-close-queue-backlog.md`, and the nightly logged 7 new failures on it (6 in
  `tests/test_cl616_szz_challenges.py`, 1 in `tests/test_cl304_vault_route.py`), all missed. No diff-driven
  selector can select a test for a change that is no code; O1 scores the selector on events it cannot reach by
  construction, and its verdict moves with a store that grows nightly (9 events at test-select-4, 117 now)
  while the selector's code-history reading is identical at -4 and -5.
- **O2** breaks on what it throws away: the nightly stream is the only input that sees failures the co-change
  history cannot (a test that fails without being edited in the same commit). Under O2 a real reach miss the
  nightly caught is silently unscored. `481c7dfe8b..26d5ab34fd` changed only `tools/rollback_drill.py` and was
  followed by new failures in `tests/test_adopt_authority.py` and `tests/test_release_promotion.py`, both missed:
  that pair may be exactly such a miss, and O2 would never read it.
- **O3** fixes reproducibility only: a frozen snapshot replays the same verdict, and the verdict is O1's.
- **O4a-d** break on the same thing in turn: each filter is a proxy for "the diff caused this failure", and none
  reaches the bar; O4d still reads 0.934. A proxy chosen after seeing which filter passes would be a hindsight
  label (the break-test's own item), and no filter tested here passes anyway.

**What step 1 establishes:** the replay's nightly events mix two populations the record cannot tell apart, failures
the diff caused and failures it did not (history-reading tests, live state, order or timing). The variable that
separates them is not a property of the diff but of the failure: whether it REPRODUCES, failing at the later
commit and passing at the earlier one, on a clean tree with the live stores sealed. No option above reads that.
