# R-CL1468-3 — J5 re-based on the saving speed the estate needs (four steps)

F118 / CL-1468, session A4, worktree wt-A4, 2026-12-23. Four steps because the bar it proposes is Hussain's to rule
(a §46.3 matter: J5's bar). The ruling it carries out: R-CL1468-2, RULED by Hussain 2026-12-23, ledger addendum 1973
(e01aabc9; vault e7c9b951): neither O1 nor O3. His words, via amos-assistant: *"we dont necessarily need to save 10x
more than th plain way we just have to find the right speed of saving which works for our estat and benchmark it to
that"*, then "yes" to: (1) an ABSOLUTE J5 bar from what the estate needs, measured on the busy machine (nothing
deferred; the newest price readable within a bound derived from the loops' own bar and read cadence, plus a margin);
(2) a lighter RELATIVE margin over the plain way, kept only to catch the fix being undone, set from busy-machine
readings; (3) A4 measures, proposes the number, and tests that it catches a broken fix (e.g. the in_place plant) and
stays quiet on a normal busy night. J5 and its gate (`scripts/mc_cl351_cache_pair_journal.py`) are UNCHANGED until he
rules the number (R3).

**Four-step: step 1 of 4**

## 1. Step 1 — what the estate needs, read from the code (each figure with its file and its own provenance)

### 1.1 What J5 measures today

- The bar, `scripts/mc_cl351_cache_pair_journal.py:42`: *"J5 SHARED: at least 10x the build's publishes land, and none
  defers."* Line 200: `inv["J5"] = res["shared"]["deferred"] == 0 and res["shared"]["publishes"] >= 10 * max(1, b["publishes"])`.
- SHARED arm (`arm_shared`, lines 101-137): one writer thread, no sleep, each turn `pair_lock(p)` then
  `D.write_texts(((p, body(k)), (side, "{}")), if_refused="defer")` of a 120,000-row CSV; three reader threads read it
  through `D.open_shared`. A PUBLISH is one finished `write_texts`; a DEFERRED is one that returned `D.DEFERRED` (a
  refused rename left pending). Each arm runs `secs` = 15.0 s (line 178, `--secs` default line 218).
- The plain way ("b"): `kill_trial.arm_contend_journal(d, secs, "defer")` (`adaptive_apex/runtime/kill_trial.py`
  353-441): the same writer with 3 plain `open()` readers outside the lock and 2 door readers inside it.
- The broken fix: the same arm with `mode="in_place"` (`if_refused="in_place"`, the R-F98-2 fallback), counted as
  `fell_back`; it feeds J4 today, not J5.
- The production path exercised: `market_data._publish` (`adaptive_apex/data_vendors/market_data.py:716`),
  `write_texts(..., if_refused="defer")` at 785-788, `recover_pending()` at 798. Its docstring (744-746): the old
  fallback was reached when a reader *"held the CSV past ~311 ms — and one plain read of the largest cache file holds
  it 443 ms, measured."*

### 1.2 How often the estate writes the cache (the need on the write side)

One `_publish` per vendor fetch (`get_daily` 1256, `get_daily_ohlcv` 1322, intraday 1496, `get_bars` 1632, companion
451), one series pair per call. The writers: the creation loop refreshes a cell at most once per hourly sweep and only
once the day has rolled (`scripts/loop_background.py:6072`, sleep 3600 at :6440); cross-asset writes one
`get_daily(..., refresh=True)` per roster name on a new FRED day (`cross_asset_panel.py:604-652`); the tester asks once
per (symbol, interval) per hourly cycle after a bar closes (`bar_refresh.py:54-57`); the regime deflator once per UTC
day. **So the estate's need is about one publish per series per day, hourly at most**, never back-to-back.

### 1.3 How fresh a reader needs the newest price (the need on the read side)

| Reader | Read cadence (file) | Freshness bar (file, its stated provenance) |
|---|---|---|
| Creation loop | hourly sweep (`loop_background.py:6440`) | `STALE_MAX_AGE_DAYS` = 30 (`prospecting/sentinel.py:111`, grade D, measured 2026-09-09) |
| Regime loop | 60 s, but on the venue ticker; the cache once per UTC day (`regime_loop.py:154, 289-296, 345-347`) | `DEFLATOR_MAX_AGE_DAYS` = 5 (`:163`, chosen a priori) |
| Cross-asset loop | 900 s (`cross_asset_loop.py:203`) | none found; stops at FRED's newest day (`cross_asset_panel.py:635`) |
| Paper tester | 3600 s default (`loop_tester.py:522`) | `STALE_AFTER_DAYS` crypto 3, default 5 (`testing/forward_exposure.py:99`, chosen a priori) |
| Watcher | hourly | `FRESHNESS_MAX_AGE_DAYS` crypto 3, fx 5, equity 8 (`health/watcher.py:84`, derived from data plus 2 days a priori) |
| Aux feeds | retry 6 h | `STALE_AFTER_DAYS` = 1 (`data_vendors/aux_feeds.py:89-90`, no provenance at the site) |

**The tightest read cadence on the cache is the cross-asset loop's 900 s**; every freshness bar is in DAYS. So a
publish that lands within one 900 s poll meets every reader; the bound the ruling asks for (newest price readable
within the loops' own bar and cadence, plus a margin) is set by 900 s, not by the 15 s back-to-back rate J5 counts.

### 1.4 What this means for the bar (to be measured in step 1b, not decided here)

J5's current figure (10x the plain way's publishes in 15 s) measures throughput far beyond any need in 1.2-1.3. An
absolute bar built from the need reads LATENCY and LOSS, not throughput: (i) no publish deferred, and (ii) the slowest
publish on a busy machine lands well within 900 s with margin. Step 1b measures, on the busy machine, the SHARED arm's
per-publish latency distribution (max and high quantiles) and publishes per 15 s, the plain way's, and the in_place
plant's, from the gate's existing arms, without changing the gate. Round 2's busy-machine controls of R-CL1468-2
(`research/cl1468/census_window_r2_2026-12-23.jsonl`, 30 pairs) are the first readings of the relative ratio on a busy
night (geomean 10.23, 66.7% of pairs at or above 10x), so a relative margin well under 10x stays quiet on a normal
busy night by that record.

**Owed next (step 1b):** a measuring script under `research/cl1468/` that runs the gate's own SHARED, plain and
in_place arms on the live busy machine for N seeds and records per-publish latency, publishes, deferred and fell_back;
then steps 2 (sources), 3 (options broken, recommendation with the numbers), 4 (pre-registration, gate, run).

## 1b. Step 1 (returned to) — the gate's own arms, measured on the busy machine (derived from data)

`research/cl1468/measure_r3.py` (committed with this section) runs the gate's three arms by import, unedited:
SHARED (`mc_cl351_cache_pair_journal.arm_shared`), the plain way (`kill_trial.arm_contend_journal`, `defer`) and the
broken fix (the same arm, `in_place`), 15 s each, wrapping only `durable_replace.write_texts` and
`locked_append.pair_lock` to time each publish (latency = the writer's lock wait + its write; a deferred publish is
counted as loss, never as a latency). **30 repetitions, 2026-12-23 23:40:21Z to 2026-12-24 00:02:46Z, on the live busy
machine** (busy share over the SHARED arm: median 0.772). Raw: `research/cl1468/measure_r3_2026-12-24.txt` (one line
per repetition), `research/cl1468/measure_r3_2026-12-24.json`.

| Arm | Publishes per 15 s (min / median / max) | Deferred (reps with any; total) | Fell back in place (reps with any) | Slowest publish (worst rep / median rep) | p99 (median rep) | p50 (median rep) |
|---|---|---|---|---|---|---|
| SHARED (the build) | 38 / 70.5 / 103 | 0 of 30; 0 | 0 of 30 | 1.578 s / 0.969 s | 0.764 s | 0.118 s |
| plain way | 8 / 12 / 14 | **30 of 30; 251** | 0 of 30 | 2.816 s / 1.787 s | 1.787 s | 1.413 s |
| in_place (broken fix) | 15 / 21 / 27 | 0 of 30; 0 | **30 of 30** | 2.877 s / 1.185 s | 1.185 s | 0.601 s |

**The ratio J5 gates on today (SHARED / plain publishes):** min 2.71, median 5.66, max 9.36, geomean 5.74; **30 of 30
under 10x** (9 under 5x, 1 under 3x). Beside it, round 2 of R-CL1468-2 (30 control pairs, 2026-12-23 05:35Z-15:25Z,
`research/cl1468/census_window_r2_2026-12-23.jsonl`): min 6.31, median 10.44, max 13.73, geomean 10.23, 0 deferred.
So tonight's machine is busier than round 2's and the 10x bar is red on every repetition of a healthy build.

What this shows against the need of step 1.3:

- **Latency is three orders below the need.** The slowest of ~2,100 SHARED publishes took 1.578 s; the tightest reader
  polls every 900 s. Even the broken arms' slowest (2.877 s) is far inside 900 s. A latency bound near the need cannot
  tell the build from the plain way or the broken fix; only a bound near the readings could, and that is a throughput
  bar again by another name.
- **Loss separates them cleanly.** The plain way deferred on every repetition (251 deferrals); SHARED never did. The
  broken fix never defers (it writes in place instead) and fell back on every repetition. So the readings that tell
  the build from both broken arms are deferred and fell_back, not speed.
- **The relative leg, read on two busy nights:** SHARED never fell below 2.71x the plain way in 60 readings (30 tonight,
  30 in round 2). The fix undone puts SHARED's readers back to plain readers, which is the plain arm, ratio about 1x.
- The writer is closed-loop (step 2, source 4): these latencies are a floor on what a scheduled publish would see, not a
  ceiling. At 1.6 s against 900 s the under-report would have to exceed 500x to matter.


**Four-step: step 2 of 4**

## 2. Step 2 — the sources, fetched and quoted in full text

Found by a research-leg agent (2026-12-23), then **each re-read from its raw bytes** in the session scratchpad on
2026-12-24 (addendum 1833), never committed; every quote below was found exactly in the raw text with tags stripped
and whitespace collapsed. Grades: A peer-reviewed and replicated; B practitioner-measured, self-published (seller
named); C marketing or anecdote; E worth pre-registering.

| # | Grade | Source | Raw read (bytes, sha256) | Quote, exact | Bears on |
|---|---|---|---|---|---|
| 1 | B (Google, which sells cloud services; prescriptive, not a measurement) | Jones, Wilkes, Murphy & Smith, "Service Level Objectives", *Site Reliability Engineering* ch. 4, O'Reilly 2016, https://sre.google/sre-book/service-level-objectives/ | 67,930, 60851ff3487e | "Start by thinking about (or finding out!) what your users care about, not what you can measure."; "We generally prefer to work with percentiles rather than the mean"; "A simple average can obscure these tail latencies" | the bar from the readers' need (step 1.3), and a tail statistic, never the mean |
| 2 | B (Google, as 1) | Alvidrez, "Embracing Risk", *Site Reliability Engineering* ch. 3, O'Reilly 2016, https://sre.google/sre-book/embracing-risk/ | 71,516, 5849644147f5 | "reliable enough, but no more reliable than it needs to be"; "explicitly align the risk taken by a given service with the risk the business is willing to bear" | against J5's 10x throughput, which measures far past any need; the margin is the owner's choice of risk |
| 3 | B (Google, as 1) | Thurgood & Ferguson, "Implementing SLOs", *The Site Reliability Workbook* ch. 2, O'Reilly 2018, https://sre.google/workbook/implementing-slos/ | 104,090, 1b02c7f3f640 | "we advise against picking an SLO based upon current performance"; "the error budget is 100% minus the SLO"; "doesn't have to be correct" | **against a bar set from a measured baseline**, which is what the 10x ratio is; a first bar may be revised |
| 4 | B (Tene was CTO of Azul Systems, which sells JVMs and latency tooling; demonstrated, not peer-reviewed) | Tene, wrk2 README, https://github.com/giltene/wrk2 (read as raw README.md) | 36,097, f87241d5c348 | "Coordinated Omission"; "Since each connection will only begin to send a request after receiving a response"; "coordinating with the server" | a closed-loop writer under-reports its tail: J5's writer is closed-loop, so the latency step 1b reads is a FLOOR on what a scheduled publish would see, stated with the figure |
| 5 | A (peer-reviewed, NOT replicated; MongoDB staff, MongoDB sells a database) | Daly et al., change-point detection in CI, ICPE '20, https://ar5iv.labs.arxiv.org/html/2003.00584 (read in full in R-CL1468-2 s.2, row 2: 135,492, ed6d9b43593a) | carried | "Using a static threshold (e.g., 10%) led to a lot of alerts for changes on noisy tests" | **argues the other way**: any fixed bar on a noisy reading, absolute or relative, alarms falsely or misses; its remedy needs a run history, not a one-run gate |
| 6 | C (one practitioner's runs; author of the free Criterion.rs, sells nothing) | bheisler, "Are Benchmarks From Cloud CI Services Reliable?", https://bheisler.github.io/post/benchmarking-in-the-cloud (read in full in R-CL1468-2 s.2, row 6: 31,171, 0606fdea0ff1) | carried | "differences of as much as 50% are fairly common with no change in the code at all" | the relative leg must stay light; not leaned on |

**NOT USED** (full text not reached as text): Dean & Barroso, "The Tail at Scale", CACM 2013 (cacm.acm.org 403;
barroso.org PDF not readable as text); Kalibera & Jones, ISMM 2013 (PDF streams not readable; DOI
10.1145/2464157.2464160); Tene, "How NOT to Measure Latency", QCon SF 2015 (transcripts and slides 403; search snippets
only, so its reported case for gating on the maximum is not cited). Asked for through amos-assistant only if step 3
turns on them (addendum 1833).

### 2.1 What the sources add to steps 1 and 1b

- Sources 1-3 support the ruling's shape: a bar from what the readers need (step 1.3's 900 s), not from a baseline.
  Source 3 argues directly against a bar taken from current performance, which is what a 10x ratio of two measured
  arms is.
- Source 1 prefers a percentile to the mean. The estate's need is a bound that EVERY publish meets (a reader polling at
  900 s misses its window on the one publish that is late), so the step-3 options read the MAXIMUM beside a high
  percentile; Tene's case for the maximum is not citable here (NOT USED), so that choice is ours, chosen a priori from
  step 1.3, not sourced.
- Source 4: the arms' writer is closed-loop, so a measured latency is a floor, not a ceiling. With the need at 900 s
  and the readings in step 1b, how large the under-report could be bears on the margin, and is stated there.
- Source 5 argues against any fixed bar on a noisy reading; no source gives a margin number. Every margin in step 3 is
  derived from data (step 1b, the busy machine) or chosen a priori, and says which.

**Four-step: step 3 of 4**

## 3. Step 3 — the options, each broken on the readings of step 1b, and the recommendation

Two plants stand for "the fix undone", both arms the gate already runs (step 1b measured them):
**P1, the readers back to plain** (`kill_trial.arm_contend_journal(..., "defer")`: the writer that defers when a
plain reader holds the file, which is the SHARED arm without `D.open_shared`); **P2, the in-place fallback**
(the same arm, `"in_place"`, R-F98-2's harm). The healthy arm is SHARED. Scores below are IN-SAMPLE (the 30
repetitions of step 1b, the same readings the numbers were read from); step 4 re-runs them fresh.

### 3.1 The options

| Option | Bar (each figure with its basis) | SHARED healthy (quiet) | P1 plain readers (red) | P2 in place (red) |
|---|---|---|---|---|
| O0 — today's J5 | deferred 0 and SHARED >= 10x the plain way (CL-469, ruled) | **0 of 30 quiet** | 30 of 30 red | not run by J5 |
| O1 — absolute only | deferred 0; fell back 0; at least 1 publish; slowest publish <= **90 s** | 30 of 30 quiet | 30 of 30 red (deferred, every rep) | 30 of 30 red (fell back, every rep) |
| O2 — relative only | SHARED >= **1.5x** the plain way | 30 of 30 quiet | 30 of 30 red (ratio 1 by construction) | **23 of 30 PASS** (median 21 vs 12 publishes, 1.75x) |
| O3 — absolute + light relative (the ruling's shape) | O1 and O2 together | 30 of 30 quiet | 30 of 30 red | 30 of 30 red |

The figures and their bases (R1):

- **deferred 0**: the ruling's own words (addendum 1973, "nothing deferred"); the loss that separates the build from
  P1 in step 1b (0 of 30 against 30 of 30).
- **fell back 0**: not in today's J5 (`arm_shared` has no fell-back count, because under `defer` it cannot fall back).
  Added because step 1b shows P2 never defers: a bar of "deferred 0" alone PASSES the in-place harm. Read from each
  publish's `write_texts` result (`D.FELL_BACK_IN_PLACE`), as `measure_r3.py` does, never inferred.
- **at least 1 publish**: so an idle writer cannot pass (R24's reason, J4's twin); chosen a priori.
- **slowest publish <= 90 s**: the need is the tightest cache reader's 900 s poll (step 1.3,
  `cross_asset_loop.py:203`); 90 s is that cadence with a **10x margin, chosen a priori** (a publish lands within a
  tenth of a poll, so a late publish is caught a whole poll before a reader would see stale data). The readings sit
  57x under it (worst 1.578 s); the closed-loop under-report (step 2, source 4) would have to exceed 57x to touch it.
  It gates on the MAXIMUM, not a percentile, because every publish is one a reader may need (step 2.1; chosen a
  priori, not sourced).
- **1.5x**: **derived from data, then rounded down a priori**. The lowest healthy ratio in 60 busy readings is 2.71
  (step 1b; round 2's lowest 6.31); P1 is 1x by construction. The geometric midpoint of 1 and 2.71 is 1.65; 1.5 is
  that rounded down, toward quiet.

### 3.2 Each option broken

- **O0** is red on every healthy repetition tonight (30 of 30, step 1b): the defect R-CL1468-2 was raised on. Struck
  by the ruling.
- **O1** catches both plants on loss alone, and its latency leg catches nothing today: every arm, broken or not, is
  under 3 s against 90 s. It is a guard against a publish that hangs (a lock held for minutes, a wait on a dead
  reader), a failure none of the plants produces. That is stated, not hidden: the latency leg is need-derived and
  currently idle.
- **O2** alone passes P2 on 23 of 30: the in-place writer is faster than the deferring one because it never waits.
  So a ratio cannot be the bar; this is why the ruling keeps it "lighter" and beside an absolute bar.
- **O3**: quiet on 30 of 30, red on 60 of 60. The relative leg adds one thing O1 lacks: a SHARED arm that keeps 0
  deferred and 0 fell back but slows to the plain way's speed (for example, the share-delete open replaced by a
  retry loop that waits the plain reader out) goes red on 1.5x and quiet on O1.

### 3.3 Break-test (addendum 411's seven), on O3

- **Reused holdout**: 1.5x was read from the same 60 readings it is scored on here. Step 4 scores it on fresh
  repetitions only, pre-registered before they run.
- **Hindsight labels**: none. Healthy and plants are labelled by the code each arm runs, not by the outcome.
- **Small N per cell**: 60 healthy readings, lowest 2.71. With 0 of 60 below 2.71, the rule of three bounds the
  chance of one healthy reading below 2.71 at about 5% (95% confidence); below 1.5 is unmeasured. Step 4's fresh run
  adds readings and reports the lowest ratio.
- **Uncounted trials**: this is J5's third proposal (R-CL1468-1: O3 and option (ii) tested; R-CL1468-2: census window,
  rounds 1-3). All counted in those notes; this one is counted here.
- **Cost differences**: no trading cost. Run cost: the gate already runs SHARED and P1 (as `contend_build`) and P2 (as
  `contend_plant`) for 15 s each, so O3 adds no arm, only the publish-result count in SHARED.
- **A settled ruling it re-opens**: CL-469 (ab0249f8, J5's 10x, read solo). R-CL1468-2's ruling (addendum 1973)
  re-bases J5 explicitly, so the 10x is opened by Hussain's own act. **Whether J5 stays in `release_gates.SOLO_GATES`
  is NOT proposed here**: O3 should no longer need a quiet machine, but that is a separate change, recorded for after
  his ruling.
- **An existing module it duplicates**: none. O3 reuses the gate's three arms and `durable_replace`'s result codes;
  step 4's trial script imports them.

### 3.4 Recommendation

**O3**: J5 becomes "SHARED defers 0 and falls back 0, lands at least 1 publish, its slowest publish lands within
90 s, and it lands at least 1.5x the plain way's publishes". Numbers: 90 s = 900 s cadence / 10, margin chosen a
priori; 1.5x derived from data (lowest of 60 busy readings 2.71, P1 1x) and rounded down. It is Hussain's to rule
(J5's bar, §46.3). J5 and its gate stay unchanged until he does; step 4 tests O3 on fresh repetitions with a trial
script beside the gate, not in it.

**Four-step: step 4 of 4**

## 4. Step 4a — pre-registration (committed before the gate script exists)

**Question.** On fresh repetitions on the busy machine, does O3 (section 3.4) stay quiet on the healthy build and go red
on both plants of "the fix undone"?

**The gate:** `scripts/mc_rcl1468_3_j5_absolute.py`, committed ALONE after this (no other file in its commit), run as
committed. It imports the three arms unedited (`mc_cl351_cache_pair_journal.arm_shared`;
`kill_trial.arm_contend_journal` with `"defer"` = P1 and `"in_place"` = P2), 15 s each, and for the run's duration
wraps `durable_replace.write_texts` and `locked_append.pair_lock` only, to read each publish's result code and its
latency (lock wait + write), as `research/cl1468/measure_r3.py` did. J5 and `scripts/mc_cl351_cache_pair_journal.py`
are not edited. Records: `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_seed1468.json` (fixed seed) and
`..._seed<N>.json` (one fresh seed), through `gate_report.write_record`.

**A repetition:** the three arms once each, in an order the seed shuffles (`random.Random(seed + rep)`), so no arm always
runs first or last; **30 repetitions per run** (step 1b's N, so the fresh readings match its count). The plain way's
publishes for a repetition are P1's in that repetition.

**O3 on one arm in one repetition (fixed now, section 3.4):** deferred == 0 AND fell back == 0 AND publishes >= 1 AND
slowest publish <= 90.0 s AND publishes >= 1.5 x max(1, P1's publishes). An arm that meets it is QUIET; one that misses
it is RED, with the clauses it missed named.

**Decision rule (fixed now), per run, and both runs must agree:**
- **VOID:** the run crashes, or any repetition has P1 publishes == 0 (no reference).
- **O3 HOLDS:** SHARED QUIET in 30 of 30 repetitions, AND P1 RED in 30 of 30, AND P2 RED in 30 of 30.
- **O3 FAILS:** any other outcome. A healthy SHARED repetition that goes RED is a false alarm on a busy night, and
  fails O3 (the ruling's "stays quiet on a normal busy night"); a plant that goes QUIET is a miss.
- **Reported, deciding nothing:** per arm, the lowest and median ratio to P1, the slowest publish, the deferred and
  fell-back totals, and the busy share per arm; the clauses each RED arm missed (P1 is expected on deferred and 1.5x,
  P2 on fell back).

**Materiality.** No figure in a live decision path moves in this step. 90 s and 1.5x are proposed numbers for J5's bar,
going to Hussain with the ask; J5 changes only on his ruling.

**Prediction, written now:** O3 HOLDS in both runs. SHARED lowest ratio between 2 and 4 (tonight's 2.71), slowest
publish under 3 s; P1 RED on deferred in every repetition; P2 RED on fell back in every repetition and passing 1.5x in
most. The risk, carried: a heavier machine than step 1b's pushes a healthy SHARED repetition under 1.5x, which fails
O3 and is reported as it lands.

## 5. Step 4 results (2026-12-24 00:10Z to 00:55Z), against the pre-registration 42ea6eca, gate 1cfe5b35

**Verdict, by the rule fixed in advance: O3 HOLDS, in both runs.** Not VOID: every repetition published on P1.

| Run (seed) | Window (UTC) | Busy share over SHARED (median; min-max) | SHARED quiet | P1 red | P2 red |
|---|---|---|---|---|---|
| fixed (1468) | 00:10:28-00:32:34 | 0.838; 0.624-0.923 | **30 of 30** | **30 of 30** | **30 of 30** |
| fresh (20261224) | 00:33:20-00:55:34 | 0.619; 0.388-0.890 | **30 of 30** | **30 of 30** | **30 of 30** |

Reported, deciding nothing:

| Arm | Ratio to P1, lowest / median (fixed; fresh) | Slowest publish (fixed; fresh) | Deferred total (fixed; fresh) | Fell back total (fixed; fresh) | Clauses missed |
|---|---|---|---|---|---|
| SHARED | 5.00 / 6.62; 3.41 / 7.50 | 1.427 s; 1.214 s | 0; 0 | 0; 0 | none |
| P1 | 1.00 / 1.00; 1.00 / 1.00 | 2.818 s; 4.943 s | 257; 238 (every repetition) | 0; 0 | deferred, relative |
| P2 | 1.39 / 1.85; 1.29 / 2.00 | 1.345 s; 1.991 s | 0; 0 | 521; 500 (every repetition) | fell_back (all); relative also in 1 and 3 reps |

- **Today's J5 (10x) on the same healthy SHARED readings:** quiet in 1 of 30 (fixed) and 4 of 30 (fresh). O3 was
  quiet in 60 of 60.
- **The relative leg alone would have passed P2** in 29 of 30 and 27 of 30 repetitions. P2 is caught by fell_back,
  as section 3.2 found in-sample.
- **The latency leg caught nothing.** It is idle, as section 3.2 said: every arm's slowest publish was under 5 s
  against 90 s.
- **Prediction, against the result.** O3 held in both runs: TRUE. SHARED's lowest ratio fell between 2 and 4 in the
  fresh run (3.41) but not in the fixed one (5.00). Slowest publish under 3 s: TRUE for SHARED. P1 was red on deferred
  in every repetition: TRUE. P2 was red on fell back in every repetition and passed 1.5x in most: TRUE. The carried
  risk, a healthy repetition under 1.5x, did not land; the lowest healthy ratio in 120 busy readings is now 2.71
  (step 1b).
- **Records:** `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_seed1468.json` (sha256 d79c3c586bcb) and
  `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_seed20261224.json` (cff6a7aa80b9). Consoles:
  `research/cl1468/gate_run_r3_seed1468.txt` and `research/cl1468/gate_run_r3_seed20261224.txt`.

**What this finds.** On the busy machine, a J5 re-based on what the estate needs (nothing lost, nothing written in
place, the slowest publish well inside the tightest reader's poll) told the build from both ways of undoing the fix
in every one of 180 arm readings. The 10x bar it replaces was quiet on 5 of 60 healthy readings.

**Recommendation for Hussain's ask (R-CL1468-3): O3.** J5 becomes "SHARED defers 0 and falls back 0, lands at least 1
publish, its slowest publish lands within 90 s, and it lands at least 1.5x the plain way's publishes". 90 s is the
900 s cross-asset cadence divided by 10, a margin chosen a priori. 1.5x is derived from data: the lowest of 120 busy
readings is 2.71, and the fix undone reads 1.00; 1.5 is that rounded down.

On his ruling, the build is:
- J5's line in `scripts/mc_cl351_cache_pair_journal.py`;
- a fell-back count in `arm_shared`;
- P2 scored against J5 beside its J4 use.

Kept out of this ask: whether J5 leaves `release_gates.SOLO_GATES`. That is a separate step after the ruling
(section 3.3).

**Simulation leg:** scripts/mc_rcl1468_3_j5_absolute.py

**Agreement:** the three legs agree, and the runs bore out the step-3 analysis.
- The code (step 1: the estate publishes about once per series per day and reads at 900 s at the tightest) puts the
  need three orders of magnitude below what any arm achieves.
- The measurements (step 1b, and both runs here) show that loss and in-place writes, not speed, separate the build
  from the fix undone.
- The sources favour a bar from need over one taken from current performance (step 2, sources 1-3). The one source
  that argues the other way (Daly, source 5: any fixed bar on a noisy reading misfires) bears on the relative leg. That
  is why the leg stays light and never decides alone: on its own it passed P2 in 56 of 60 repetitions.

Two points of disagreement stay open:
- No source gives either margin. Both margins are ours, stated with their bases.
- The latency leg is need-derived but idle on every plant. It guards against a hang, which no plant produced.

### 5.1 The graded legs, in the grade-first form R-24 (c) reads (the sources of section 2, restated, none new)

| Grade | Source (read in full in section 2; bytes and sha256 there) | Bears on the result |
|---|---|---|
| A | Daly et al., change-point detection in CI, ICPE '20 (peer-reviewed, not replicated) | a fixed bar on a noisy reading misfires: the side that argued the other way; it is why the relative leg is light and never decides alone |
| B | Jones, Wilkes, Murphy & Smith, "Service Level Objectives", SRE book ch. 4 (Google, sells cloud services) | the bar from what readers need, read at the tail, not the mean |
| B | Alvidrez, "Embracing Risk", SRE book ch. 3 (Google, as above) | no more reliable than needed: J5's 10x measured far past the need |
| B | Thurgood & Ferguson, "Implementing SLOs", SRE Workbook ch. 2 (Google, as above) | against a bar from current performance, which the 10x ratio is |
| B | Tene, wrk2 README (Azul Systems, sells JVMs and latency tooling) | a closed-loop writer's latency is a floor; the 90 s bound sits 18x over the slowest reading (4.94 s, P1, fresh run) and 63x over SHARED's slowest (1.43 s) |
| C | bheisler, "Are Benchmarks From Cloud CI Services Reliable?" (sells nothing; one practitioner's runs) | relative comparisons on shared machines swing widely: not leaned on |

## 1c. Step 1 (returned to, dated addition 2026-12-24, session A4) — the order replayed, and every busy reading pooled

**Why this section exists.** `tools/ask_readiness.py` read this note NOT READY after section 5. Step 3 and the
pre-registration landed in one commit (42ea6eca), and step 1b and step 2 landed in one commit (614e753a); each step
is its own commit (O1, O3). It also held the J5 file `scripts/mc_cl351_cache_pair_journal.py` to G1. That file is
the gate UNDER TEST, imported unedited, and was never pinned by its blob. Nothing in sections 1-5 is struck; their
readings stand. The order is replayed:
- this step 1, in its own commit;
- a restated step 3 (section 3b);
- a re-registration that pins the J5 file at its blob (section 4b);
- the trial gate re-committed alone;
- one fresh run.

Section 5's run is kept as evidence, NOT as the test: it was scored against a pre-registration that did not land
after its own step 3.

**Every busy-machine reading of the healthy SHARED arm, pooled (derived from data; the stores named):**

| Reading | Store | N | SHARED / plain, lowest | Deferred | Fell back |
|---|---|---|---|---|---|
| R-CL1468-2 round 2 controls | `research/cl1468/census_window_r2_2026-12-23.jsonl` | 30 | 6.31 | 0 | not counted |
| step 1b | `research/cl1468/measure_r3_2026-12-24.json` | 30 | 2.71 | 0 | 0 |
| section 5, fixed seed | `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_seed1468.json` | 30 | 5.00 | 0 | 0 |
| section 5, fresh seed | `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_seed20261224.json` | 30 | 3.41 | 0 | 0 |

**120 healthy readings; the lowest ratio is 2.71; none deferred; none fell back where counted.** On the plant side,
P1's ratio is 1.00 by construction in all 90 of its readings, and P2 fell back in all 90 of its readings (1b plus
section 5). The J5 file stands at blob 294203ca107624ff094cb5cc15680994a8e04870, last changed in 9c06f151 (CL-981, a
UTF-8 console change, A5). The trial imports it at that blob.

## 3b. Step 3 (restated after step 1c, dated addition 2026-12-24, session A4) — the recommendation, unchanged in substance

Re-read against the pooled readings of step 1c, sections 3.1-3.3 stand, and every number holds:
- **90 s** = the 900 s cross-asset cadence / 10, a margin chosen a priori. The slowest publish of any arm in any
  reading was 4.943 s (P1, section 5 fresh run); SHARED's slowest was 1.578 s.
- **1.5x**, derived from data and rounded down a priori. The lowest healthy ratio in 120 busy readings is 2.71, and
  P1 reads 1.00 in all 90 of its readings. The geometric midpoint of 1 and 2.71 is 1.65; 1.5 is that rounded down,
  toward quiet.
- **fell back 0**, kept. P2 never deferred in 90 readings and fell back in all 90, so without this clause the in-place
  harm passes. On its own, the relative leg passed P2 in 79 of 90 readings: 23 in step 1b, 29 and 27 in section 5.

Break-test, as it changes. The **reused holdout** now covers all 120 readings: the re-registered run (section 4b) is
scored on fresh repetitions only. **Uncounted trials**: section 5's run is counted as a trial of O3, kept as evidence,
and NOT the test.

**Recommendation: O3**, as section 3.4 states it: SHARED defers 0, falls back 0, lands at least 1 publish, its slowest
publish lands within 90 s, and it lands at least 1.5x the plain way's publishes. It is Hussain's to rule (J5's bar,
§46.3). J5 stays unchanged until he does.

## 4b. Step 4a (round 2) — pre-registration, re-registered after steps 1c and 3b (committed before the round-2 gate commit)

Section 4 stands, word for word: the question, the repetition, O3's rule, the decision rule, materiality, and the
prediction. What is re-registered:

- **The gate under test, pinned:** `scripts/mc_cl351_cache_pair_journal.py` at blob 294203ca107624ff094cb5cc15680994a8e04870.
  Its arms are imported, never edited; it is the J5 file and it decides nothing in this test.
- **The test's own gate:** `scripts/mc_rcl1468_3_j5_absolute.py`, re-committed ALONE after this commit (its PREREG line
  is changed to cite this re-registration) and run as committed. O3's figures are unchanged: 90.0 s, 1.5x,
  30 repetitions, 15 s per arm.
- **Seeds:** fixed 1468; fresh **20261225**, a seed not used in section 5.
- **Records:** `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_r2_seed1468.json` and
  `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_r2_seed20261225.json`, through `gate_report.write_record`.
  Consoles: `research/cl1468/gate_run_r3b_seed1468.txt` and `research/cl1468/gate_run_r3b_seed20261225.txt`.
- **Decision rule, unchanged:** O3 HOLDS only if, in BOTH runs, SHARED is quiet in 30 of 30 repetitions, P1 is red in
  30 of 30, and P2 is red in 30 of 30. VOID if a run crashes or any repetition has no P1 publish.
- **Prediction, unchanged from section 4,** with one addition from section 5: SHARED's lowest ratio is between 2.5 and
  6.

## 6. Step 4 results, round 2 (2026-12-24 01:06Z to 01:51Z), against the re-registration 1ca5729a, gate 7a2163c5

**Verdict, by the rule fixed in advance: O3 FAILS.** Not VOID: every repetition published on P1. The fixed seed held.
The fresh seed did not: one healthy SHARED repetition went RED on the relative leg.

| Run (seed) | Window (UTC) | Busy share over SHARED (median; min-max) | SHARED quiet | P1 red | P2 red |
|---|---|---|---|---|---|
| fixed (1468) | 01:06:06-01:28:16 | 0.530; 0.367-0.695 | 30 of 30 | 30 of 30 | 30 of 30 |
| fresh (20261225) | 01:29:18-01:51:23 | 0.694; 0.283-0.933 | **29 of 30** | 30 of 30 | 30 of 30 |

**The false alarm, read whole.** Repetition 0 of the fresh run ran its arms in the order P2, SHARED, P1:

| Arm | Publishes | Ratio to P1 | Slowest publish | Deferred | Fell back | Busy share |
|---|---|---|---|---|---|---|
| SHARED | 19 | 0.613 | 11.522 s | 0 | 0 | 0.283 |
| P1 | 31 | 1.000 | 0.885 s | 3 | 0 | 0.544 |
| P2 | 12 | 0.387 | 7.155 s | 0 | 5 | 0.298 |

SHARED and P2 both stalled, for 11.5 s and 7.2 s, at a LOW CPU busy share: the machine stopped serving them for
several seconds, and it was not computing. P1 ran after them, unstalled, and landed 31 publishes against its usual
12. **So a healthy arm read 0.613x, below the 1.00x that the fix undone reads by construction.** The relative leg's
reference is the plain way in the same repetition, and it moves as much as the arm it judges. No single-run margin
above 0.613 separates healthy from undone. The loss legs (deferred 0, fell back 0) and the 90 s bound held on this
repetition.

Reported, deciding nothing:
- SHARED's lowest ratio: 3.85 (fixed); 0.613 (fresh). Without repetition 0, the fresh run's lowest was above 2.5.
- Slowest publish: SHARED 1.841 s and 11.522 s; P1 2.970 s and 5.054 s; P2 3.219 s and 7.155 s.
- Deferred: P1 246 and 247 (every repetition). Fell back: P2 506 and 544 (every repetition). SHARED 0 and 0 of each.
- Today's 10x J5 was quiet on 4 and 6 of these 60 healthy readings. The relative leg alone passed P2 in 28 and 29.
- **Prediction, against the result.** O3 holds: FALSE (fresh run). SHARED's lowest ratio between 2.5 and 6: TRUE for
  the fixed run (3.85), FALSE for the fresh one (0.613). P1 red on deferred and P2 red on fell back in every
  repetition: TRUE. The carried risk, a healthy repetition under 1.5x, landed once in 60.
- Records: `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_r2_seed1468.json` (sha256 453151fd55d1) and
  `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_r2_seed20261225.json` (0e84894aa7ed). Consoles:
  `research/cl1468/gate_run_r3b_seed1468.txt` and `research/cl1468/gate_run_r3b_seed20261225.txt`.

**What this finds.** The relative leg cannot be made honest as a single-run bar. Its reference is as noisy as the arm
it judges: in one healthy repetition in 180, the ratio fell below the plain way's own 1.00. That is Daly's objection
(step 2, source 5) measured on our machine. The step-3 reading that the relative leg was "light" was wrong. Its
in-sample floor of 2.71 came from 120 readings with no stall, and a stall of 11.5 s takes it below 1. By addendum
411, the fix is dropped where it cannot be made honest.

**Post hoc, NOT a test** (scored on these same readings after the fact, so it is a reused holdout). Without the
relative leg, O1's clauses held on every reading of all four runs: SHARED quiet 120 of 120, P1 red 120 of 120 (all
on deferred), P2 red 120 of 120 (all on fell back). SHARED's slowest publish was 11.522 s against the 90 s bound.
This shapes step 3c and is tested afresh in section 7 under its own pre-registration. It does not decide.

**Simulation leg:** scripts/mc_rcl1468_3_j5_absolute.py

**Agreement:** the code and the measurements agree on the absolute legs.
- The need is set by a 900 s poll and one publish per series per day (step 1).
- Loss and in-place writes separate the build from both plants in every one of 240 plant readings and 120 healthy
  readings.
- The longest stall seen, 11.5 s, is far inside 90 s.

They DISAGREE with step 3's relative leg. The sources argued that a relative bar on a noisy reading misfires (Daly);
step 3 kept it light anyway, and the run found the misfire. The ruling asked for that leg "only to catch the fix
being undone". The absolute legs caught both undo plants in every reading, so on this evidence the leg adds a false
alarm and no catch. That disagreement goes to Hussain with step 3c's recommendation; it is not resolved here.

## 3c. Step 3 (restated after section 6, dated addition 2026-12-24, session A4) — the recommendation moves from O3 to O1

**O3 is broken by its own pre-registered run.** In section 6, a healthy repetition read 0.613x the plain way, below
the 1.00x the fix undone reads, because the plain way's reference moves as much as the arm it judges. No 1.5x, and
no single-run margin above 0.613, can be made honest. By addendum 411 the relative leg is dropped.

**O1, restated with its figures and their bases (from section 3.1, unchanged):** SHARED defers 0 (the ruling's words),
falls back 0 (P2's harm, which never defers), lands at least 1 publish (no idle writer, a priori), and its slowest
publish lands within 90 s (the 900 s cross-asset cadence / 10, margin a priori). There is no ratio to the plain way.

**O1 broken again:**
- **Does it catch the fix undone?** Both plants, yes, and on a mechanism, not a speed. P1 deferred in every one of 120
  repetitions and P2 fell back in every one of 120 (sections 5 and 6), across busy shares from 0.28 to 0.93.
- **What it no longer catches.** In section 3.2, the relative leg was the guard against a SHARED arm that keeps 0
  deferred and 0 fell back but slows to the plain way's speed. Under O1 that case is caught only if it slows past
  90 s per publish. That is stated as O1's limit. The need (step 1: about one publish per series per day, polled at
  900 s) is met by any such arm under 90 s, so by the need it is not a harm.
- **A stall.** The longest seen, 11.5 s, sits 7.8x inside 90 s. A longer stall alarms, and should: a reader polling at
  900 s would then be at risk.
- **Break-test, as it changes.** Reused holdout: O1 has been scored only post hoc, on section 6's readings, so
  section 7 runs it fresh. Settled ruling: the ruling (addendum 1973) asked for a relative margin "only to catch the
  fix being undone". O1 drops that margin on the evidence that it misfires and that the absolute legs catch both
  undo plants. **That departs from part (2) of his yes and is put to him as the ask's choice, not decided here.**

**Recommendation: O1.** J5 becomes "SHARED defers 0 and falls back 0, lands at least 1 publish, and its slowest
publish lands within 90 s". The ratio to the plain way is recorded on every run, deciding nothing, as `j5_reading`
records it today. It is Hussain's to rule (J5's bar, §46.3); J5 stays unchanged until he does.

## 4c. Step 4a (round 3) — pre-registration of O1, after step 3c (committed before the round-3 gate commit)

**Question.** On fresh repetitions on the busy machine, does O1 (section 3c) stay quiet on the healthy build and go
red on both plants of the fix undone?

- **The gate under test, pinned:** `scripts/mc_cl351_cache_pair_journal.py` at blob 294203ca107624ff094cb5cc15680994a8e04870.
  It is imported, never edited.
- **The test's own gate:** `scripts/mc_rcl1468_3_j5_absolute.py`, re-committed ALONE after this commit and run as
  committed. The change: the bar is O1, with the relative clause removed. The ratio is still computed and reported,
  deciding nothing. PREREG cites this commit. The arms, repetition, order shuffling, 30 repetitions, 15 s per arm, the
  wrapper and the 90.0 s bound are all unchanged.
- **O1 on one arm in one repetition (fixed now):** deferred == 0 AND fell back == 0 AND publishes >= 1 AND slowest
  publish <= 90.0 s. An arm that meets it is QUIET; one that misses it is RED, with the clauses it missed named.
- **Seeds:** fixed 1468; fresh **20261226**, a seed not used before.
- **Records:** `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_r3_seed1468.json` and
  `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_r3_seed20261226.json`. Consoles:
  `research/cl1468/gate_run_r3c_seed1468.txt` and `research/cl1468/gate_run_r3c_seed20261226.txt`.
- **Decision rule (fixed now):** VOID if a run crashes or any repetition has no P1 publish. **O1 HOLDS** only if, in
  BOTH runs, SHARED is quiet in 30 of 30 repetitions, P1 is red in 30 of 30, and P2 is red in 30 of 30. **O1 FAILS**
  otherwise.
- **Reported, deciding nothing:** the ratio per arm (lowest and median), the slowest publish, the deferred and
  fell-back totals, the busy share, and the clauses missed.
- **Materiality.** No live figure moves; J5 changes only on Hussain's ruling.
- **Prediction, written now:** O1 HOLDS in both runs; P1 is red on deferred and P2 on fell back in every repetition;
  SHARED's slowest publish is under 15 s. **The risk, carried:** a stall longer than 90 s on SHARED, which none of the
  ~5,000 SHARED publishes seen so far reached.

## 7. Step 4 results, round 3 (2026-12-24 01:56Z to 02:41Z), against the pre-registration e1057069, gate f1edf89a

**Verdict, by the rule fixed in advance: O1 HOLDS, in both runs.** Not VOID: every repetition published on P1.

| Run (seed) | Window (UTC) | Busy share over SHARED (median; min-max) | SHARED quiet | P1 red | P2 red |
|---|---|---|---|---|---|
| fixed (1468) | 01:56:15-02:18:18 | 0.622; 0.538-0.797 | **30 of 30** | **30 of 30** (deferred) | **30 of 30** (fell back) |
| fresh (20261226) | 02:19:04-02:41:11 | 0.795; 0.546-0.998 | **30 of 30** | **30 of 30** (deferred) | **30 of 30** (fell back) |

Reported, deciding nothing:
- Slowest publish: SHARED 1.015 s and 1.516 s; P1 4.163 s and 3.060 s; P2 2.246 s and 1.494 s. All are under the
  90 s bound by at least 21x.
- Deferred: P1 275 and 251. Fell back: P2 569 and 566. SHARED 0 and 0 of each.
- SHARED's ratio to P1, lowest / median: 5.92 / 8.25 and 4.77 / 8.22. Today's 10x J5 was quiet on 2 and 8 of these
  60 healthy readings.
- **Prediction, against the result:**
  - O1 holds in both runs: TRUE.
  - P1 red on deferred and P2 red on fell back in every repetition: TRUE.
  - SHARED's slowest publish under 15 s: TRUE (1.516 s).
  - The carried risk, a stall past 90 s, did not land.
- Records: `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_r3_seed1468.json` (sha256 b03c670405b3) and
  `artifacts/mc_rcl1468_3_j5_absolute/run_2026-12-24_r3_seed20261226.json` (0f56080aeb7f). Consoles:
  `research/cl1468/gate_run_r3c_seed1468.txt` and `research/cl1468/gate_run_r3c_seed20261226.txt`.

**Across every trial run (rounds 1-3, six runs, 180 repetitions):**
- The O1 clauses were quiet on 180 of 180 healthy readings and red on 360 of 360 plant readings. Rounds 1-2 were
  scored on O1's clauses post hoc; round 3 was pre-registered.
- The longest SHARED stall was 11.522 s (round 2), against the 90 s bound.
- Today's 10x J5 was quiet on 25 of the 180 healthy readings.

**Recommendation for Hussain's ask (R-CL1468-3): O1.** J5 becomes "SHARED defers 0 and falls back 0, lands at least
1 publish, and its slowest publish lands within 90 s".
- 90 s is the 900 s cross-asset cadence (`cross_asset_loop.py:203`) divided by 10, a margin chosen a priori.
- The ratio to the plain way stays recorded on every run, as `j5_reading` records it, and decides nothing.

**The choice he is asked, plainly.** His yes of 2026-12-23 asked for an absolute bar AND a lighter relative margin,
kept only to catch the fix being undone. The relative margin was built (O3, 1.5x) and tested. Its own pre-registered
run failed: a healthy repetition read 0.613x, below the undone fix's 1.00x (section 6). The absolute legs caught both
ways of undoing the fix in every reading. So the recommendation is O1 without that margin. The alternative is O3,
knowing it alarms falsely about once in 60 runs on this machine.

On his ruling, the build is:
- J5's line in `scripts/mc_cl351_cache_pair_journal.py`;
- a fell-back count and a slowest-publish reading in `arm_shared`;
- J5 scored on P2 beside its J4 use.

Whether J5 can leave `release_gates.SOLO_GATES` is a separate step after the ruling (section 3.3).

**Simulation leg:** scripts/mc_rcl1468_3_j5_absolute.py

**Agreement:** the three legs agree.
- The code says what the estate needs: about one publish per series per day, read at 900 s at the tightest (step 1).
- The measurements show the build loses nothing and writes nothing in place, while each way of undoing the fix does
  one or the other in every repetition. The slowest publish stays two orders of magnitude inside the need (steps 1b
  and 1c, sections 5-7).
- The sources favour a bar from need over one from current performance (step 2, sources 1-3).

The one source that argued the other way (Daly, source 5) predicted the relative leg's misfire, and section 6
measured it. Where they disagree: no source gives the 10x margin under the cadence, which is ours and a priori; and
the latency leg has never fired on a plant, being a guard against a hang that no plant produced.

### 7.1 The graded legs, in the grade-first form R-24 (c) reads (the sources of section 2, restated, none new)

| Grade | Source (read in full in section 2; bytes and sha256 there) | Bears on the result |
|---|---|---|
| A | Daly et al., change-point detection in CI, ICPE '20 (peer-reviewed, not replicated) | a fixed bar on a noisy reading misfires: argued the other way, and section 6 measured the relative leg doing it; why O1 drops it |
| B | Jones, Wilkes, Murphy & Smith, "Service Level Objectives", SRE book ch. 4 (Google, sells cloud services) | the bar from what readers need: O1's 90 s is set by the 900 s reader |
| B | Alvidrez, "Embracing Risk", SRE book ch. 3 (Google, as above) | no more reliable than needed: the 10x throughput bar measured far past the need |
| B | Thurgood & Ferguson, "Implementing SLOs", SRE Workbook ch. 2 (Google, as above) | against a bar from current performance, which the ratio legs were |
| B | Tene, wrk2 README (Azul Systems, sells JVMs and latency tooling) | a closed-loop latency is a floor: the 90 s bound sits 7.8x over the longest stall seen (11.5 s) |
| C | bheisler, "Are Benchmarks From Cloud CI Services Reliable?" (sells nothing; one practitioner's runs) | relative comparisons on shared machines swing widely: not leaned on |
