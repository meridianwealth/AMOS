# R-CL1468-2 — J5 on a machine whose level moves: what moves it, and what J5 should do (F118, session A4, 2026-12-22)

F118-RELEASE-GATE-CLEARING, row CL-1468. The second ask on this row. R-CL1468-1 was RULED in `MILESTONE_LEDGER.md`
addendum 1845 item (11), "yes": neither CPU-quiet form; option (ii), the lower bound over N pairs, to be tested before
it is built. Option (ii) was tested and FAILS by its own pre-registered rule
(`research/R-CL1468-1-j5-on-a-shared-machine-four-steps.md` section 8, b6f9642f). amos-assistant, 2026-12-22: four-step
the finding into an ask; building a disk-load reading is engineering and is step 1's own measurement. Research only:
nothing is built and nothing about the gate is changed (R3).

~~Four-step: step 1 of 4~~ (struck 2026-12-22 at step 2)

~~Four-step: step 2 of 4~~ (struck 2026-12-22 at step 3)

~~Four-step: step 3 of 4~~ (struck 2026-12-23 at step 4: all four steps done; see section 6)

## 1. Step 1 — the claim routed, measured on our stores, and every option broken alone

### 1.1 The claim, with its file and its quote (R4)

`scripts/mc_cl351_cache_pair_journal.py:200`: `inv["J5"] = res["shared"]["deferred"] == 0 and res["shared"]["publishes"] >= 10 * max(1, b["publishes"])`.
CL-469's ruling (ledger note ab0249f8 under addendum 1258, "yes for 469"): *"(1) J5's bar of 10x stays exactly as fixed
before the first run ... (2) It is READ SOLO"*. The claim: on this machine as it runs, J5 reads RED in every form tried,
and no form tried can tell a CL-351 regression from the machine's level.

Routing: step 5, the store that records what happened, answers it. The three CPU rounds (R-CL1468-1 sections 5 and 6),
the ratio-bound round (section 8) and this note's sampler agree that the level moves and CPU busy share does not explain
it. Clause (b): the steps do not explain what does, so the claim survives.

### 1.2 Measured: a disk-load reading that works, and what it shows (derived from data)

**The reading.** psutil's `disk_io_counters` read and write times barely move on this machine (1 ms over 3 s of
activity; R-CL1468-1 section 8). The Windows counters `\PhysicalDisk(_Total)\% Idle Time` and `Avg. Disk Queue Length`,
read with `typeperf` once a second, DO move: 2.9 to 14.3 % disk time over six idle-machine seconds (checked by hand,
2026-12-22).

**The sampler** `research/cl1468/disk_j5_sampler.py`, record `research/cl1468/disk_j5_samples_2026-12-22.jsonl`: 12
cycles, each one J5 pair of the shipped arms (15 s each, ABBA) on the machine as found (NATURAL) and one with an
injected disk load (DISK: two processes rewriting 64 MB with fsync and reading it back). Disk busy = 1 - mean % Idle Time
over each arm. 24 pairs, nothing deferred, no burner left. This session's own `mc_cl409_g4_intraday.py` run and other
sessions' work ran throughout.

| Pairs | Geometric-mean ratio | Median disk busy | Median SHARED publishes | Median CONTEND build publishes |
|---|---|---|---|---|
| NATURAL (12) | 8.29 (range 5.79-11.36) | 0.062 | 92.5 | 11.0 |
| DISK (12) | 5.42 (range 3.78-9.60) | 0.147 | 93.0 | 16.5 |

Three things are measured, not argued:
- **The disk reading moves** with disk load: median 0.062 natural, 0.147 injected.
- **Injected disk load lowers the ratio, but through the DENOMINATOR.** SHARED's publishes do not change (92.5 against
  93.0); the contended build arm publishes MORE (11.0 to 16.5), plausibly because slower I/O shifts the contention's
  timing. The two arms answer the same load differently: the different-bottleneck case Bulej et al. s.4.5 name.
- **The natural level is NOT explained by disk busy.** Across the 12 natural pairs the ratio rises with disk busy
  (correlation of log ratio with disk busy +0.44, the wrong sign for the hypothesis). And the arm that moved from the
  quiet-day readings is SHARED: 73-126 publishes today against 150-225 in the 2026-10-22 record and addendum 1015's solo
  runs, while the build arm sits at 10-13 as it did then.

So R-CL1468-1 section 5's grade-E hypothesis (disk is the mover) is **refuted for the natural level** on this store: a
disk-quiet wait would wait for a quiet that does not bring the level back. Neither CPU busy nor disk busy names the
load that slows SHARED. **New hypothesis, grade E, unmeasured:** memory bandwidth or cache contention. SHARED rewrites a
120,000-line file under three readers, and CPU busy share cannot see a neighbour that eats memory bandwidth. This
session's own cl409 run (numpy worlds) is such a neighbour, and the CPU burners of rounds 1-3 (`while True: pass`) were
not. Google Benchmark's practitioner note (R-CL1468-1 source 5) says the same of a nice'd process.

### 1.3 The options, each broken alone

- **O1 — keep J5 RED on its record, CL-469's bar standing.** True to two rulings. Breaks on what J5 is for: a gate that is
  red on every promotion cannot tell a CL-351 regression from the machine. It is also what happens today, so it costs no
  build.
- **O2 — disk-quiet:** a bounded wait for low disk busy, then J5 as ruled; else UNMEASURED-LOAD. **Broken by 1.2:** disk
  busy does not predict the natural level, and injected disk load moves the denominator, not SHARED. It would wait for
  the wrong quiet, exactly as the CPU forms did.
- **O3 — a scheduled idle window:** read J5 only when the estate is idle (no other session running suites, gates or
  copies), checked by a census of the estate's own processes, not by a load counter; else UNMEASURED-LOAD with a count
  that pages after a bound. The quiet-day readings (13-15x) came from exactly such windows. Unmeasured: whether such a
  window exists on a typical night, and how often. Leitner & Cito (source 3 of the leg) found no time-of-day effect, but
  their load was other tenants'; ours is our own sessions', whose schedule is knowable.
- **O4 — a timescale that matches the moving level:** read J5's pairs interleaved with a REFERENCE arm that suffers the
  same load as SHARED (for example, SHARED's own writer with no readers), and gate on SHARED relative to that reference.
  It changes what "10x" is measured against. **Breaks on a settled ruling:** CL-469 (1) fixes the 10x bar against the
  CONTEND build arm; this is a 46.3 route of its own, and it is a new measurement design that would need its own
  validation that the reference moves with the level.
- **O5 — measure the mover first (memory bandwidth), then choose:** a step that adds a memory-bandwidth neighbour
  (a numpy copy loop) to the sampler, as the disk load was added, and reads whether SHARED falls. Engineering, no
  ruling; it decides between O3 (if the mover is our own heavy jobs) and O1.

**Agreement (step 1):** the store and the three earlier rounds agree that the level moves and CPU does not explain it;
this round adds that disk does not either. They disagree with R-CL1468-1's grade-E hypothesis (disk), which this store
refutes for the natural level.

## 1b. Step 1 (returned to) — the memory-bandwidth mover, measured (dated addition, 2026-12-22, session A4)

O5 is engineering and was run. The sampler gained two load kinds (`research/cl1468/disk_j5_sampler.py`, KINDS
argument): `mem`, two numpy processes copying 256 MB arrays back and forth (memory bandwidth, far beyond any cache), and
`cpu`, two spin loops (the CPU control). 8 cycles of natural, mem and cpu pairs in rotating order; record
`research/cl1468/mem_j5_samples_2026-12-22.jsonl`. 24 pairs, nothing deferred, no burner left. This session's cl409 run
(numpy worlds) and other sessions' work ran throughout, so "natural" is the machine as found.

| Pairs | Geometric-mean ratio | Ratios | Median SHARED | Median build | Median CPU busy | Median disk busy |
|---|---|---|---|---|---|---|
| natural (8) | 9.59 | 12.9, 11.8, 9.0, 8.1, 6.2, 10.1, 8.8, 11.5 | 112.5 | 12.0 | 0.505 | 0.108 |
| mem (8) | **7.67** | 10.3, 6.4, 6.0, 7.2, 8.7, 8.1, 8.8, 6.8 | **87.0** | 11.5 | 0.508 | 0.084 |
| cpu (8) | 9.51 | 13.2, 10.1, 6.9, 8.5, 10.8, 8.9, 9.3, 9.7 | 113.5 | 12.0 | 0.503 | 0.099 |

**Measured:** a memory-bandwidth neighbour lowers SHARED (112.5 to 87.0 publishes, about a quarter) and leaves the build
arm where it was (12.0 to 11.5); two spin loops at the same CPU busy share move neither. So memory bandwidth is a mover
of J5's numerator, measured here (no longer grade E), and CPU busy share is blind to it: all three kinds read 0.50.
**Not shown:** that memory bandwidth is the WHOLE of the natural level's movement. The natural pairs still range
6.2-12.9 with no injected load, and nothing in this record measures memory traffic directly (Windows has no stock
per-machine memory-bandwidth counter; this note did not find one).

**What this does to the options:** O2 (disk-quiet) stays broken. O3 (a scheduled window when the estate is idle) gains
ground: the mover is other work's memory traffic, which a load counter cannot see but a census of the estate's own heavy
jobs (suites, gates, numpy worlds) can. O1 stays the fallback. O4 still re-opens CL-469 (1).

**Agreement (step 1b):** the CPU rounds of R-CL1468-1, today's cpu pairs and the mem pairs agree that CPU busy share
cannot see what moves J5; the mem pairs add that memory bandwidth does move it, through SHARED. Disk load moves the
OTHER arm (step 1.2). The two loads disagree on which arm they move, which is Bulej s.4.5's different-bottleneck case.

## 2. Step 2 — the sources, fetched and quoted in full text

Found by a research-leg agent (its return kept as `research/cl1468/sources_leg_r2_2026-12-22.md`), then **each re-read
from its raw bytes** in the session scratchpad on 2026-12-22 (addendum 1833), never committed. Every quote below was
found exactly in the raw text with tags stripped; the one exception is noted. Grades: A peer-reviewed and replicated;
B practitioner-measured, self-published (seller named); C marketing or anecdote; E worth pre-registering.

| # | Grade | Source | Raw read (bytes, sha256) | Quote, exact | Bears on |
|---|---|---|---|---|---|
| 1 | A (peer-reviewed, NOT replicated) | Bulej et al., "Duet Benchmarking", ICPE '20, https://ar5iv.labs.arxiv.org/html/2001.05811 | 247,816, 910b004acca2 | s.4.5: "may not improve accuracy when comparing workloads with very different bottleneck resources"; "no reason to expect any resource sharing interference to impact most different resources equally" | J5's two arms answer different loads (step 1.2 and 1b measured it): pairing them does not cancel the load |
| 2 | A (peer-reviewed, NOT replicated) | Daly et al., change-point detection in CI, ICPE '20, https://ar5iv.labs.arxiv.org/html/2003.00584 | 135,492, ed6d9b43593a | "Using a static threshold (e.g., 10%) led to a lot of alerts for changes on noisy tests" (exact but for the page's maths rendering of "10%"); canaries "tell us nothing about the software we are testing, but a lot about the test system"; false positives "between 40% and 80%" | **argues the other way** on one-shot static bars; its canary is a reading of the test system's own state, the shape of O3's census |
| 3 | A (peer-reviewed, NOT replicated) | Leitner & Cito, "Patterns in the Chaos", TOIT 2016, https://ar5iv.labs.arxiv.org/html/1411.2429 | 340,276, 888fe07d2673 | "performance in EC2, as well as IO in Azure, seems almost chaotic"; "not able to observe any strong indication that would support an impact of the time of the day" | **argues the other way** on a scheduled window, in a cloud whose load is other tenants'; ours is our own sessions' |
| 4 | B (a self-published preprint as read; sells nothing; venue not shown on the page) | Duplyakin, Uta, Maricq & Ricci, "In Datacenter Performance, The Only Constant Is Change", https://ar5iv.labs.arxiv.org/html/2003.04824 | 154,897, 02709a35ba1f | "performance change is the norm rather than the exception"; "checking stationarity across the sampled states or time intervals" | **argues the other way** on any quiet window restoring a level: I/O levels shift with nothing co-located |
| 5 | C (the vendor's own description of its counters; no threshold) | Microsoft, "Windows Performance Monitor Disk Counters Explained", https://learn.microsoft.com/en-us/archive/blogs/askcore/windows-performance-monitor-disk-counters-explained | 57,927, 31cde8eb0c0b | % Idle Time ranges "(meaning always Idle) to 0 (meaning always busy)"; Avg. Disk Queue Length "is a derived value and not a direct measurement" | the reading step 1.2 used, and why queue length is read beside it, never alone |
| 6 | C (one practitioner's single run) | bheisler, "Are Benchmarks From Cloud CI Services Reliable?", https://bheisler.github.io/post/benchmarking-in-the-cloud | 31,171, 0606fdea0ff1 | "differences of as much as 50% are fairly common with no change in the code at all" | against wall-clock gates on shared machines; not leaned on |
| 7 | B (sells performance training and a paid newsletter) | Turner-Trauring, pythonspeed, https://pythonspeed.com/articles/consistent-benchmarking-in-ci | 31,200, 0d7f269940fc | "in the end you're sharing resources with other users" | against timing gates; its remedy (instruction counts) excludes I/O-bound code such as J5 |

Carried from R-CL1468-1 (read in full there, 2026-12-22): Google Benchmark's reducing_variance.md, B, that a nice'd job
"does not yield memory bandwidth or cache" (now measured on our store, step 1b); Kalibera & Jones, the ratio interval
(option (ii), tested and failed).

**NOT USED** (full text not reached as text): Laaber, Scheuner & Leitner, EMSE 2019 (PDF only; the leg saw a search
snippet on randomized multiple interleaved trials, secondary); Maricq et al., "Taming Performance Variability", OSDI '18
(PDF only).

### 2.1 What the sources add to step 1

- Source 1 explains step 1's two loads moving different arms: the ratio of two different-bottleneck arms is not
  protected by being read in one run.
- Sources 3 and 4 argue AGAINST O3: in clouds, time of day did not predict performance, and I/O levels shift with
  nothing co-located. Neither measured a machine whose load is its owner's own scheduled jobs; that is our case, and
  it is unmeasured whether the level returns to 13-15x when our heavy jobs stop.
- Source 2 argues against any one-shot static bar on a noisy measurement, which is O1's state and CL-469's bar; its
  remedy (a series with triage) is not a gate.
- No source gives a threshold for an idle reading; any census or counter bound is ours to derive from data.

## 3. Step 3 — the options refined from the sources, broken again, and the recommendation

### 3.1 Measured: is the estate ever free of heavy work? (derived from data)

`research/cl1468/estate_census_sampler.py`, record `research/cl1468/estate_census_2026-12-22.jsonl`: every 30 s for an
hour (2026-12-22 16:59-17:59Z), the python processes whose command line names a heavy job (pytest, a `scripts/mc_` gate,
a close or release build, `run_specifications`), with their summed CPU over 1 s. 120 samples.
- **Heavy jobs never stopped:** 11-25 heavy processes in every sample; their summed CPU never fell below 173% (deciles
  264-911%); machine busy share deciles 0.52-0.93. No idle window this afternoon.
- **But the night of 2026-12-18 was quiet:** `research/cl1468/busy_samples_2026-12-18.jsonl`, 21:16-23:16Z, busy share
  deciles 0.054-0.216 (median 0.093). R-CL1468-1's three CPU rounds ran that night, and pooled 51 of 54 pairs read at
  least 10x even with up to 32 CPU burners added. The quiet-day records (2026-10-22: 14.75x; addendum 1015's solo runs:
  13.18x) are of the same kind.
- So the level returns when the estate's own heavy work stops; CPU burners alone do not move it (rounds 1-3, step 1b);
  memory bandwidth does (step 1b). How often, and for how long, the estate is free of heavy work on a typical night is
  NOT measured: one quiet two-hour record and one busy hour.

### 3.2 The options broken again with the sources

| Option | Our stores (steps 1, 1b, 3.1) | Sources (step 2) | Standing |
|---|---|---|---|
| O1 keep J5 RED, CL-469's bar standing | RED on every promotion since 2026-12-02 | Daly: a static bar on a noisy measurement floods alerts | the fallback |
| O2 disk-quiet wait | disk load moves the OTHER arm; the natural level does not follow disk busy | Bulej s.4.5: different-bottleneck arms | **broken** |
| O3 census window: read J5 only when the estate's own heavy jobs are below a bound, with a bounded wait; else UNMEASURED-LOAD, with a count that pages | the level is near 13x when the estate is quiet (12-18 night, 10-22, 1015) and falls when heavy jobs run; a census sees heavy jobs, which CPU busy share cannot weigh by kind | Daly's canary reads the test system's own state; Leitner & Cito and Duplyakin argue that time-of-day or quiet need not bring a level back (in clouds with other tenants' load, or no load) | **stands**, unmeasured on how often the window comes |
| O4 a reference arm measured beside SHARED | — | Bulej: a same-run reference cancels only same-bottleneck load | broken on CL-469 (1), a settled ruling |
| O6 (new) read J5 with the ESTATE paused: the gate takes an estate-wide lock that heavy jobs wait on for J5's 30 s | would make its own window | none | **refuted:** a gate that stops every session's work reaches outside its own run; a governance act far beyond CL-469's "solo" |

### 3.3 Break-test (addendum 411's seven), on O3

- **Reused holdout:** the quiet-night readings were not read under a census; step 4 reads J5 fresh, inside and outside
  census windows, on runs it pre-registers.
- **Hindsight labels:** "heavy" is a list of command-line kinds fixed in the sampler before step 4; the bound on their CPU
  is fixed in the pre-registration before any step-4 run.
- **Small N per cell:** one quiet record and one busy hour. Step 4 must run over a whole night.
- **Uncounted trials:** every J5 read so far is listed in R-CL1468-1 and here (3 CPU rounds, the ratio-bound round, the
  disk and mem samplers); none is scored by O3.
- **Cost differences:** none; it is a gate's reading.
- **A settled ruling it re-opens:** CL-469 (2) READ SOLO, read as "solo on the machine". That is the ask (46.3 route on
  CL-469's reading); the 10x bar of CL-469 (1) does not move.
- **An existing module it duplicates:** the release gate's `SOLO_GATES` and `gate_slot` serialise gates within the
  estate's gate runs; neither sees pytest runs, closes or other sessions' work. The census would sit beside them, not
  replace them.

### 3.4 Recommendation

**O3: J5 is read when a census of the estate's own heavy jobs shows their summed CPU at or under a bound, waiting at most
a bound for such a window; if none comes, J5 reads UNMEASURED-LOAD (a named state the promotion carries, never GREEN) and
a count of consecutive unmeasured nights pages after a bound. The 10x bar stands.** Reason: the level holds near 13x when
the estate is quiet and falls when its own heavy work runs (steps 1b and 3.1); neither CPU busy share nor disk busy can
see that work, and a census can. O1 (keep RED) is the fallback if step 4 finds no window or finds J5 below 10x inside
windows. The three bounds (heavy CPU, wait, unmeasured nights) are new numbers in a decision path; step 4 fixes the first
two from a night's census before any scored run, and they go to Hussain with the ask.

## 4. Step 4a — pre-registration (committed before the gate script exists)

**Question.** Over a night, (a) does the estate's heavy work fall to a census window, and how long is the wait for one;
(b) inside a window, does J5 hold its 10x bar; (c) does the census separate J5's level, in-window from out-of-window?

**The gate:** `scripts/mc_rcl1468_2_census_window.py`, committed alone after this and run once as committed, starting the
evening it is committed, for 10 hours. Record `artifacts/mc_rcl1468_2_census_window/run_2026-12-22.json`.

**The census (fixed now):** `research/cl1468/estate_census_sampler.py`'s `census()` as committed at e406d02f, unchanged:
the summed 1-second CPU percent of python processes whose command line names pytest, a `scripts/mc_` gate, a close or
release build, or `run_specifications`, excluding the gate's own process tree.
- **Heavy bound H = 100%** (one core's worth). Chosen a priori: the 2026-12-22 afternoon's minimum was 173%, so the bound
  excludes every sample of a busy hour, and J5's own two arms use about one to two cores; no night-time census exists to
  derive it from, which is why it is a priori.
- **A window** opens after 5 consecutive census samples, one a minute, at or under H.

**The J5 reading (unchanged from CL-469):** one pair of the shipped arms, 15 s each; J5 holds on a pair iff SHARED
publishes at least 10 x max(1, build publishes) and nothing defers. A trial is 10 pairs in ABBA order.
- **In-window trials:** each time a window opens, one trial; then the census restarts its count of 5 (so trials in
  one long window are spaced at least 5 minutes apart). The census reading just after the trial is recorded, and a
  trial whose after-reading is above H is reported as "window broken", still scored.
- **Out-of-window controls:** at 1, 4 and 7 hours after the start, one trial whatever the census reads; its census
  reading at its start is recorded.

**Decision rule (fixed now).**
- **VOID:** any pair with 0 build publishes, or the gate's own run crashes.
- **NO WINDOW:** no window opens in the 10 hours. Then O3 FAILS for want of a window (the wait is longer than a night),
  and the recommendation falls back to O1.
- **O3 HOLDS:** at least 2 in-window trials, and pooled over every in-window pair, at least 90% of pairs hold J5 AND the
  geometric-mean ratio is at least 12 (the quiet-day level, about 12.8, less its spread).
- **O3 FAILS:** windows come but the in-window pairs miss either clause. Then the census does not find the quiet J5
  needs; fall back to O1.
- **Reported, deciding nothing:** the time to the first window from the start (the wait bound's evidence) and the share of
  census minutes at or under H; each trial's pairs, geometric mean and census; the out-of-window controls' pooled share
  and geometric mean beside the in-window ones (the separation, (c)).

**Materiality.** Nothing about J5's bar or reading moves; the test is WHEN it is read. H and the wait bound are new
numbers in a decision path; if O3 holds they go to Hussain with the ask, the wait bound set from this run's time to the
first window.

**Prediction, written now:** at least one window opens after midnight UTC, when the builders' sessions are quieter; the
in-window pairs hold (90%+ at or above 10x, geometric mean near 13); the controls read lower when they land on heavy
work. The risk, carried: the nightly promotion and the close queue run at night, so the estate may never fall under H.

## 5. Step 4 results, round 1 (2026-12-22 19:19Z to 2026-12-23 05:19Z): VOID — the gate crashed

**VOID by the pre-registration's own rule** (*"VOID: any pair with 0 build publishes, or the gate's own run crashes"*).
The gate ran its full 10 hours and then raised in `decide` (`TypeError: 'int' object is not iterable`): `{**_summary(pairs)}`
overwrote each trial's `"pairs"` list with its count, so `decide` iterated an int and no record was written. My defect,
in the gate's harness, not in its decision rule. Console: `research/cl1468/gate_run_census_window_2026-12-22.txt`.

**What survived, reported and deciding nothing** (the console prints each trial's summary as it ends):
- **No census window opened in 10 hours**: no in-window trial was ever printed, and a window depends on the census
  alone, not on the lost pair lists. The prediction (*"at least one window opens after midnight UTC"*) was FALSE; the
  carried risk (*"the estate may never fall under H"*) is what happened.
- The three controls: at 1.0 h census 152.9% -> 267.2%, 0 of 10 pairs holding, geomean 4.514; at 4.0 h 330.9% -> 480.9%,
  0 holding, 2.833; at 7.0 h 619.1% -> 761.2%, 0 holding, 5.071. Every census reading printed is above H = 100%, and the
  heavy load ROSE through the night (the nightly promotion and the close queue).
- Not recoverable: the per-minute census (so the share of minutes at or under H) and the per-pair readings (so the VOID
  clause on build publishes cannot be evaluated either way).

**Repair (harness only):** `scripts/mc_rcl1468_2_census_window.py` keeps the count as `n_pairs` beside the list and, with
`--stream PATH`, appends every census sample and trial (pairs included) to a JSONL as it happens, so a crash cannot lose
the evidence again. The pre-registration, H, the window, the arms, the controls and `decide` are unchanged. Smoke-checked
unscored: `decide` reads a built trial, a zero-build pair reads VOID, no trials reads NO WINDOW; a 2-minute run streams.
**Round 2:** the repaired gate re-run once as committed, 10 hours, from 2026-12-23; record
`artifacts/mc_rcl1468_2_census_window/run_2026-12-23_r2.json`, stream `research/cl1468/census_window_r2_2026-12-23.jsonl`,
console `research/cl1468/gate_run_census_window_2026-12-23_r2.txt`. Its result is section 6.

## 6. Step 4 results, round 2 (2026-12-23 05:35Z to 15:25Z), against the pre-registration bf201b6d, gate as repaired 86bb2c5c

**Verdict, by the rule fixed in advance: NO WINDOW. O3 FAILS for want of a window; the recommendation falls back to O1
(keep J5 RED, CL-469's bar standing).** Not VOID: every pair published on its build arm.

- **Census** (`research/cl1468/census_window_r2_2026-12-23.jsonl`, 588 samples, one a minute): the estate's heavy work
  never fell to H = 100%. Minimum 115.2%, 10th percentile 254.6%, median 398.0%, maximum 2,263.6%; only 4 minutes at or
  under 150%, none at or under 100%. Share of minutes at or under H: 0.0. First window: none.
- **Controls** (deciding nothing): 1.0 h census 331.4% -> 380.9%, 4 of 10 pairs holding, geomean 8.41; 4.0 h 486.7% ->
  400.1%, 8 of 10, 11.53; 7.0 h 189.7% -> 375.9%, 8 of 10, 11.03. Pooled 30 pairs: 66.7% holding, geomean 10.23. In-window
  pairs: none, so the separation (c) cannot be read.
- Round 1 (section 5, VOID) said the same of the night: no window in 10 hours, every printed census above H. **Over 20
  hours, night and day, the estate's own heavy jobs never once left a 5-minute gap under one core.**
- Record `artifacts/mc_rcl1468_2_census_window/run_2026-12-23_r2.json`; console
  `research/cl1468/gate_run_census_window_2026-12-23_r2.txt`.

**What this finds.** O3's premise holds (J5's level rides on the estate's own load, and a census can see that load), but
its remedy needs quiet that this estate does not have: a wait bound would have to be longer than a day, so
UNMEASURED-LOAD would be J5's state almost always, which is O1 under another name. The prediction (a window after midnight)
was false both times; the carried risk is what happened.

**Recommendation for Hussain's ask: O1, keep J5 RED with CL-469's 10x bar standing.** No new number enters a decision
path (H and the wait bound are not proposed). The finding that stays open and is NOT this ask: the estate is never quiet
for 5 minutes, so any gate that needs an unloaded machine cannot get one in-tree; that is CL-1218's estate-cost row
(the release gate's own ~46 gate-hours a night are part of the load), routed there, not built here.

**Simulation leg:** scripts/mc_rcl1468_2_census_window.py

**Agreement:** the census (20 hours, no window), the controls (J5 between 2.8x and 11.5x as the load moved) and the
sources (step 2: measure quiet and wait; and the one that argued the other way, that quiet may never come) agree that J5's
level is set by the estate's own load and that the estate does not go quiet. They disagree only with the step-3
prediction, which the run refuted. The ruled bar (10x, CL-469) is not moved by anything here.

### 6.1 The graded legs, in the grade-first form R-24 (c) reads (dated addition, 2026-12-23; the sources of section 2, restated, none new)

| Grade | Source (read in full in section 2; bytes and sha256 there) | Bears on the result |
|---|---|---|
| A | Bulej et al., "Duet Benchmarking", ICPE '20 (peer-reviewed, not replicated) | running both arms together cancels shared noise only when their bottlenecks match; J5's two arms do not, so the census route was tried instead |
| A | Daly et al., change-point detection in CI, ICPE '20 (peer-reviewed, not replicated) | a static bar on a noisy reading floods alerts: the cost O1 carries, stated with the recommendation |
| A | Leitner & Cito, "Patterns in the Chaos", TOIT 2016 (peer-reviewed, not replicated) | shared machines show no stable quiet period to wait for: the side that argued the other way, and what the 20 hours found |
| B | Duplyakin, Uta, Maricq & Ricci, "In Datacenter Performance, The Only Constant Is Change" (self-published preprint as read; sells nothing) | the level itself moves over time on shared hardware |
| B | Google Benchmark, "Reducing Variance" (the tool's own docs, carried from R-CL1468-1) | measure whether the machine is quiet rather than assume it: the census, which found it never is |

### 6.2 Round 3 stopped as unneeded (dated addition, 2026-12-23, session A4)

Round 3 (gate c5213cd7, the same pre-registration bf201b6d) was started at ~~16:36Z~~ 15:31Z (its stream's first row is 15:31:42Z; corrected after V1 read it WRONG) only to give ask_readiness G1 a
gate commit that carried no other file. It is not needed: A11's CL-1602 fix (9647b333, F249) makes G1 admit a gate
commit's own message file, and on that code `tools/ask_readiness.py` reads this note READY on the round-2 results
cccd34fd (re-run by A4 at 18:03Z on 86c21ef7). The round-3 process was no longer running when this was checked: its
stream `research/cl1468/census_window_r3_2026-12-23.jsonl` ends at 17:23:55Z (110 rows, ~~two control rows~~ one control row, corrected after V1 read it WRONG, no window
trial), the moment the session that started it cleared, and it wrote no record. It is VOID, never read as a result,
and its partial stream is kept as evidence only. Section 6's result (NO WINDOW; recommendation O1) stands unchanged.
