# R-CL958-2 — the nine default-budget gates that have never read GREEN at the promotion: budgets, owners or neither? (four steps)

Session A6, F74-STANDING-REDS-UNOWNED / CL-958, 2026-12-01.
- **Where the question comes from:** it is Q2 of `research/R-CL958-promotion-reds-owners.md`, owed
  after CL-958's build (96d55447, ledger addendum 1449).
- **Who ordered it:** amos-assistant, as item 3 of its order of 2026-11-30.
- **Why it is an ask:** a gate's budget is a ruled number.
  - Addendum 950 set the per-gate budgets at twice the measured runtime.
  - Addendum 984 (CL-423, RULED, option (C)) changed them: *"each declared budget becomes THREE
    times its measured solo runtime; 900 s stays the default and TIMEOUT still reads"*.
  - A dated note under 984 raised the budgeted cap to 4.
  - Whether a gate's red is a budget or an owner's defect is not a call a session makes alone (S10).


## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.1 The claim, with its file and its quote (R4)

**The claim:** nine `scripts/mc_*.py` gates time out at the release's default budget on every
promotion run, so each is a standing red. Nothing says whether that red is a slow gate, a loaded
machine, or a defect.

- **File:** `adaptive_apex/governance/release_gates.py`.
  - `TIMEOUT_S = 900` is the default.
  - `GATE_BUDGETS_S` lists the gates with a declared budget, *"measured 2739.4 s, recorded
    2026-10-28"* and so on. None of the nine is in it.
- **The routing:**
  - **Step 1, our cached data:** `gate_verdicts.jsonl`, where the release_gate rows for each gate
    are all TIMEOUT, except cl245 (14 RED and 11 TIMEOUT), cl490 (13 RED and 11 TIMEOUT) and cl616
    (1 RED and 14 TIMEOUT).
  - **Step 5, the store of what happened:** the solo runs below.
- **The step that answered:** step 5. The record holds no solo measurement for any of the nine, and
  the 984 rule asks for exactly that measurement.

### 1.2 Measured: each gate run SOLO (derived from data)

**How it was measured:**
- Each gate ran once, serially, through `release_gates._default_runner`.
- The argv was the release's own: `--run-on` only where the gate declares it.
- The cap was 10,800 s.
- Tree: wt-A6 at 29be24a8, from 2026-11-30 19:54Z to 2026-12-01 04:13Z.
- Records: `C:/t/a6q2/solo.jsonl` and `solo2.jsonl`, quoted here in full, since the scratch copies
  are not durable.

| Gate | Solo verdict | Solo seconds | Faithful to the release? | Its own last words |
|---|---|---|---|---|
| mc_cl245_weekly_cadence | RED | 810.5 | yes (reads no store) | *"'broke': 'I3' ... 'I3': False"*; I3 is the clause R-CL245-1 ACCEPTS (`accepted_reds`) |
| mc_cl490_whole_window | RED | 1,331.3 | yes | *"J5 hermetic ... True \| RED — 3 seed(s), 3 plant(s) run"* |
| mc_cl616_robust_szz | GREEN | 6,970.6 | yes | *"every clause HOLDS"* |
| mc_cl880_forward_label | RED | 908.9 | yes | *"C5 D better [2, 0, 0] M unmeasured [200, 10, 5]"* |
| mc_cl894_world_inputs | GREEN | 6,145.3 | **no**: reads `data/cache` relative to its repo, and wt-A6 has none | *"verdict": "PASS"* |
| mc_f12_station_four_step | GREEN | 869.9 | yes, with `--cache-dir` the live cache (read-only) | *"GREEN: I1-I4 OK"* |
| mc_f12_station_refined | GREEN | 843.5 | yes, the same | *"GREEN: I1, I2 OK; R8 FAIL"* (R8 a reported decision, not an invariant) |
| mc_f12_station_rejudge | GREEN | 507.1 | **no**: reads `data/loop_state/bg_failures.jsonl` relative to its repo | the record's `plant: null` |
| mc_meta_plants_fire | TIMEOUT | > 10,845.5 | yes | none: killed at the cap |

**What else the runs found, each logged or routed:**
- `mc_f12_station_four_step` with no cache crashes on KeyError instead of refusing by name. That
  void reading led to the 5.1 s crash. The door draft is held by amos-assistant, and its owner is
  with Hussain.
- `mc_meta_plants_fire` rewrote 9 tracked `artifacts/` files in place. This is CL-1010 (F22, A5).

**The nine sort into four groups by what the solo measurement says:**
- **Load only. Finishes alone under 900 s, so it times out only beside other work:**
  - cl245 (810.5, and its RED is the ACCEPTED clause);
  - f12_station_four_step (869.9);
  - f12_station_refined (843.5).
  - f12_station_rejudge (507.1) would join them, but its reading is not faithful.
  - All of them are within 10% of the default except rejudge, so a small slowdown times them out.
    The GREEN p90 across all gates went from about 470 s to 800 to 1,400 s after 2026-11-20 (CL-958
    note, G-c).
- **A budget would turn TIMEOUT into RED, because the gate is red on its own:**
  - cl490 (RED, 1,331 s);
  - cl880 (RED, 909 s).
  - A budget exposes the red. It does not clear it, and neither gate has an OPEN row.
- **Slow and GREEN:**
  - cl616_robust_szz (6,971 s; by the 984 rule its budget would be 20,912 s, 5.8 hours);
  - cl894_world_inputs (6,145 s, not faithful).
- **No finite solo time:** meta_plants_fire, killed at 3 hours, and found rewriting live artifacts
  (CL-1010).

### 1.3 Every option, broken alone on those stores

**(a) Leave all nine at the 900 s default.**
- **Breaks:** all nine stay red on every promotion they are selected for. That includes four that
  pass, or read an accepted red, when given the machine to themselves.
- TIMEOUT tells nobody which group a gate is in, and the record has said nothing for 10 to 25
  promotions each.
- **Holds where:** it re-opens nothing.

**(b) Give every one a budget by addendum 984's rule (three times its solo runtime).**
- **Breaks (1): cl490 and cl880 would read RED, not GREEN.** It changes the kind of red and clears
  none.
- **Breaks (2): cl616 would hold a budgeted slot for up to 5.8 hours.**
  - The cap is 4 budgeted gates at once, and 2 per run.
  - A 5.8-hour gate holds a slot for most of a nightly promotion.
- **Breaks (3): meta_plants_fire has no solo figure to triple.** It is also the gate CL-1010 found
  rewriting live artifacts, and a longer budget means more rewriting.
- **Breaks (4): two of the nine (cl894, f12_rejudge) have no faithful solo figure yet.** A budget
  on an unfaithful figure is a number with no basis (R1).
- **Holds where:** the rule is already ruled. Applying it to measured gates is the ruled method.

**(c) Budget by group:**
- the load-only group gets the 984 budget from its solo figure;
- the RED-on-its-own pair go to owners as door rows;
- meta_plants_fire goes to its owner;
- the unfaithful two are re-measured before anything.
- **Breaks:** it still budgets the load-only three at about 2,500 s each (810.5, 869.9 and 843.5,
  times three). That treats contention as slowness:
  - their solo times are under the default;
  - the 984 budget was ruled for gates that OUTRUN 900 s solo (950's heading: *"the nine
    release-gate simulation gates that outrun the 900 s budget"*);
  - so applying it here stretches the ruling's own scope.
- **Holds where:** it never turns a timeout into a hidden red, and it sends every defect to an owner.

**(d) The load-only group runs SOLO, not budgeted.**
- The release already has the mechanism: `release_gates.SOLO_GATES`, CL-469, RULED. *"`run_gates`
  runs each after every other gate of its batch has finished, one at a time"*.
- The load-only gates would be added there, with the default budget kept.
- **Breaks (1): SOLO_GATES was ruled for ONE gate whose verdict is a timing ratio** (*"J5's 10x
  shared-publish bar is read solo"*). Adding gates because they are slow under load stretches that
  ruling too.
- **Breaks (2):** each solo gate runs after the batch, so it lengthens the promotion by its own
  runtime. That is about 2,200 s for the three, measured solo.
- **Breaks (3):** solo inside the release's own batch does not exclude peers' sessions (*"Peers'
  sessions are outside this rule"*), so a loaded machine can still time them out.
- **Holds where:** it treats contention as contention and adds no number.

**What none of the four settles:**
- the two unfaithful figures (cl894, f12_rejudge);
- whether the machine's load since 2026-11-20 (CL-946's trial E, three-wide closes) is the real
  cause of the load-only group. If it is, every option here treats a symptom.
- CL-946 owns that question. It is not re-opened here.

*Dated correction to step 1, 2026-12-01 (session A6, the same day, before step 2):* two rows of the
1.2 table said "**no**" under "Faithful to the release?". On reading the gates, both runs reached
their stores:
- **mc_f12_station_rejudge** reads `live_root() / "data" / "loop_state" / "bg_failures.jsonl"`
  (its line 243, *"read-only"*). `governance/live_root.live_root()` resolves to the LIVE tree even
  from wt-A6: run in wt-A6 it printed `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`. So its
  507.1 s GREEN read the live store, and it is faithful.
- **mc_cl894_world_inputs** drives `scripts/mc_loop_stage_noop.py`, and its run reported *"the
  extraction is a no-op on 234 recorded calls and 60 ledgers"*. Its world was built from recorded
  inputs it found, not from an empty cache. So its 6,145.3 s GREEN stands as faithful, and the
  grep hit on `"data" / "cache"` was the gate's own planted world (*"option E"*).

**What this changes:**
- Every figure in 1.2 is now faithful.
- f12_rejudge joins the load-only group: it is GREEN in 507 s alone.
- 1.3's "breaks (4)" of option (b) falls away. The breaks that remain stand.

**The step skipped:** I read the store paths by grep before reading how each path is rooted.

## 2. Step 2 — the sources, fetched and quoted in full text

**How the sources were read.**
- A research leg of session A6 fetched them on 2026-12-01.
- Luo 2014 and Shaker 2020 were read from their full PDFs.
- The rest were read through the fetch tool's extraction of the full page. Its quoted spans are
  short, and each is quoted as given.
- Grades follow addendum 411.

| Grade | Source | Used |
|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014 (huang.isis.vanderbilt.edu, flakytest.pdf) | yes |
| A | Silva, Teixeira, d'Amorim, "Shake It! Detecting Flaky Tests Caused by Concurrency with Shaker", ICSME 2020 (cin.ufpe.br) | yes (direction; counts single-study) |
| A | Eck, Palomba, Castelluccio, Bacchelli, "Understanding Flaky Tests: The Developer's Perspective", arXiv 1907.01466 (FSE 2019 as reported) | yes |
| A | Silva, Gruber, Gokhale et al., "The Effects of Computational Resources on Flaky Tests", arXiv 2310.12132 | yes (direction; the 46.5% share is single-study) |
| B | Berndt, Baltes, Bach, "Taming Timeout Flakiness: An Empirical Study of SAP HANA", arXiv 2402.05223 (single company; SAP sells HANA, and the study measures its own tests) | yes |
| B | Berndt, Bach, Baltes et al., "Do Test and Environmental Complexity Increase Flakiness? An Empirical Study of SAP HANA", arXiv 2409.10062 (as above) | yes, argues the other way |
| C | Bazel test encyclopedia and common definitions, bazel.build (Google publishes Bazel; a specification, no measurement) | yes, for the mechanism only |
| C | Winters, Manshreck, Wright, *Software Engineering at Google*, ch. 11 (abseil.io) | yes |
| C | Fowler, "Eradicating Non-Determinism in Tests" (Thoughtworks sells delivery services) | yes, argues the other way |
| — | Leal, Silva, Teixeira, arXiv 2609.25528, 2026 | **NOT USED** (abstract only) |
| — | Ghaleb, da Costa, Zou, EMSE 2019 | **NOT USED** (abstract only) |
| — | Google Testing Blog 2017; the Chromium test launcher review | **NOT USED** (no body rendered, or no rationale stated) |

### 2.1 How often contention, not code, is the cause (bears on the load-only group)

- **Silva et al. 2023 (A, direction):**
  - *"We find that 46.5% of the flaky tests in our dataset are RAFTs"*
  - *"We find that CPU availability has higher importance compared to memory"*
  - *"reducing resources available to a test suite increases the number of flaky tests detected."*
  - Scope: unit-scale suites under container throttling, with flaky tests as the denominator.
- **Shaker 2020 (A, direction):**
  - *"The average rate of failures in a noisy execution is 0.37. In contrast, regular executions
    have average failure rate of 0.09"*
  - *"If the machine running the test is heavy-loaded, the 1 second limit may not be reached."*
  - One test's slowdown under load: *"11.08s whereas ... under SHAKER's noisy environment takes
    20.2s"*.
- **Berndt et al. 2024a (B):**
  - *"Test timeouts account for 70% of flaky test failures."*
  - Scope: industrial C++ tests with a median timeout of 15 minutes, the scale closest to our gates.
- **The other way: Berndt et al. 2024b (B):**
  - *"Interestingly, the load on the testing infrastructure was not correlated with test
    flakiness."* (r = 0.08)
  - Scope: infrastructure-wide load, not one machine's co-scheduling, over 12 bins.
- **Luo et al. 2014 (A)**, warning that a timing failure can be real:
  - *"Some fixes to flaky tests (24%) modify the CUT, and most of these cases (94%) fix a bug in
    the CUT."*
  - *"Flaky tests should not simply be removed or disabled because they can help uncover bugs in
    the CUT."*

### 2.2 How a budget is set (bears on the 984 multiple)

- **No source studies a k × solo-runtime rule.**
- **Berndt et al. 2024a (B):**
  - Developers raise timeouts with a *"median value of 1.67"*, *"increases of 33 % to 100 % are
    common"*.
  - Their own optimiser caps the budget: *"the new max duration cannot be larger than twice the
    value of the highest previous execution time."*
  - Against generous budgets: *"increasing timeout values to tackle test flakiness results in cost
    increases"*, and *"if a test execution is stuck, it is interrupted later, and therefore more
    resources are consumed."*
- **Bazel (C, mechanism):**
  - *"you should generally set your timeout as tight as you can without incurring any
    flakiness."*
  - The tiers are short 60, moderate 300, long 900 and eternal 3,600 s.
- **The other way: Fowler (C):** *"however long you sleep, sometimes it won't be enough."*

### 2.3 A larger budget, isolation, or less load (bears on options (b), (c) and (d))

- **Eck et al. 2019 (A):**
  - *"The increase of the timeout time is, obviously, the most frequent solution to this type of
    flakiness (85%)"*.
  - For suite timeouts, developers *"take actions able to fasten the execution of the test suite
    (75% of the cases)"*.
- **Bazel ships serial isolation as a first-class option:** *"exclusive will force the test to be
  run in the "exclusive" mode, ensuring that no other tests are running at the same time."*
- **No source compares a larger budget, isolation and load reduction head to head.** That is grade
  E, and step 4 is owed it.

## 3. Step 3 — the options refined from the sources, each broken again on our stores, and the recommendation

### 3.1 A measurement that breaks the "load only" reading (derived from data)

**What was measured.** How much slower a gate runs in the release than alone, from:
- `release_gates.GATE_BUDGETS_S`: 26 budgeted gates, each with a recorded solo runtime (*"measured
  ... s"*);
- their `source == "release_gate"` rows in `gate_verdicts.jsonl`.

The ratio is release seconds over solo seconds. A TIMEOUT counts as a ratio above 3.

| Period | Runs | Ratio median | Ratio p90 | Timed out, even at three times solo |
|---|---|---|---|---|
| through 2026-11-19 | 209 | 1.00 | 1.73 | 11 of 209 |
| from 2026-11-20 | 160 | 1.27 | 2.69 | 32 of 160 (20%) |

**Applied to the load-only group** (finishes alone under 900 s), the share of release runs expected to
finish inside the default 900 s from 2026-11-20:
- cl245: 0.29
- f12_station_four_step: 0.28
- f12_station_refined: 0.29
- f12_station_rejudge: 0.58

**Observed:** 0 of 14, 15, 14 and 14 release runs finished, so 0 of 57 in all.

**The odds of that under this distribution:**
- 0.71^14 ≈ 0.008 for each of the first three;
- 0.42^14 ≈ 5 × 10^-6 for rejudge.

**So the budgeted pool's slowdown does not explain these four.** Either:
- the unbudgeted pool, which runs `WORKERS` wide beside the budgeted cap of 4, is far more loaded
  than the budgeted gates' own runs show; or
- the release lane differs from wt-A6 in a way that slows these gates, for example store size,
  the junctioned `data/` or the export.

The solo figure measured in a worktree **does not transfer** to the release lane for them.

**This is also a finding about the 984 rule.** 20% of budgeted runs time out at three times solo
since 2026-11-20. The rule's own LEFTOVERS line reads *"the first TIMEOUT under a three-times
budget re-opens this"*. That has happened 32 times. Re-opening it is CL-423's route, not this note's,
and it is carried as a LEFTOVER.

### 3.2 The options, refined and broken again

**(a) Status quo.** Broken in step 1, and unchanged.

**(b) The 984 rule for every gate.**
- Broken in step 1.
- Now also broken by 3.1: for the load-only group, a budget built from a non-transferring solo
  figure is a number with no basis.

**(c) By group.** Restated with 3.1:
- **cl490 and cl880:** owners, no budget.
  - cl490's red is owned by OPEN CL-588: *"`scripts/mc_cl490_whole_window.py` reads RED or GREEN
    by the day's fresh seed"*.
  - cl880 is A9's step-4 gate, with R-CL880-1 in round 3 under F230 (OPEN). Its red is a
    pre-registered result in progress, which is Q1's class (R-CL958-1), not a budget question.
- **cl616 and cl894:** they OUTRUN 900 s solo (6,971 and 6,145 s), which is exactly the scope of
  950 and 984 (*"gates that outrun the 900 s budget"*). Their budgets by the ruled rule are 20,912
  and 18,436 s.
  - **Broken where:** a 5 to 6 hour budgeted slot, with 2 per run and 4 across sessions. On 3.1,
    20% of three-times budgets still time out.
- **meta_plants_fire:** no finite solo time, and it rewrites live artifacts (CL-1010). It goes to
  its owner: A5 holds CL-1010.
  - A gate that runs every gate is selected by every changed module, so it can never fit a budget.
    Whether it belongs in the release lane at all is its owner's question.
- **The load-only four:** no budget, until 3.1's mismatch is explained.

**(d) The load-only group to SOLO_GATES.**
- Broken in step 1, since the ruling's scope is a timing-ratio gate.
- Now broken again: SOLO_GATES removes only the release's own batch. If 3.1's cause is the lane
  itself, solo does not fix it.

**(e) New, from 3.1: measure the load-only four IN the release lane before any budget.** The
measurement is the release's own record:
- the four's per-run start times against the concurrent gates;
- or one promotion run with them selected solo.
- **Breaks:** a promotion run is the line's act, not a session's. The first form needs no run.
- **Holds where:** it is the only option that answers 3.1 rather than guessing past it.

### 3.3 The recommendation

**By gate:**

| Gate(s) | Recommendation |
|---|---|
| cl490, cl880 | Route to their owners (CL-588 OPEN; A9's R-CL880-1 under F230). No budget. |
| meta_plants_fire | Route to CL-1010's holder (A5). Its place in the release lane is that owner's question. No budget. |
| cl616, cl894 | Budget by the ruled 984 rule (three times solo: 20,912 and 18,436 s). They are inside the ruling's scope. **This is the ruling asked of Hussain**, because the slots are 5 to 6 hours. |
| the load-only four (cl245, f12_station_four_step, _refined, _rejudge) | No budget. Step 4 tests whether 3.1's mismatch is the unbudgeted pool's load or something in the lane, using the record alone. |

**LEFTOVER:** 984's own re-open condition has fired 32 times since 2026-11-20. That goes to
CL-423's route via amos-assistant.

**What step 4 decides.** It is a replay on `gate_verdicts.jsonl`, with no new gate runs. Take every
unbudgeted gate with at least 5 finished release runs through 2026-11-19:
- each gate's own pre-11-20 median release runtime is its baseline;
- the post-11-20 ratio over that baseline is the unbudgeted pool's slowdown;
- that slowdown is applied to the four's solo figures.

The four go to **CL-946's contention row** if their 0 of 57 is probable under that pool's slowdown,
at a pre-registered bar. If it is improbable, they go to their **owners**, because something
specific to them differs in the lane.

## 4. Step 4a — pre-registration (committed before the gate script exists)

**The question.** Is the load-only four's 0 of 57 release finishes probable under the slowdown that
UNBUDGETED gates have suffered in the release lane since 2026-11-20?
- If it is, their timeouts are pool contention, and they go to CL-946.
- If it is not, something specific to these four differs in the lane, and they go to their owners.

**The gate:** `scripts/mc_rcl958_2_unbudgeted_slowdown.py`. It is committed alone after this
section. It is a replay of `data/governance/gate_verdicts.jsonl`, read only, with no randomness and
no gate run.

**Snapshot:** only rows dated through 2026-11-30 are read, so the result is reproducible as the
store grows.

**The population U (the pool's slowdown):**
- every gate NOT in `release_gates.GATE_BUDGETS_S`, and not one of R-CL958-2's nine;
- with at least 5 finished (GREEN or RED) `source == "release_gate"` runs dated through 2026-11-19.

The figures:
- Each gate's **baseline** is the median seconds of those pre-period finished runs.
- Each of its release runs dated 2026-11-20 to 2026-11-30 gives a **ratio**: its seconds over that
  baseline. A TIMEOUT is a ratio of infinity.
- The pooled post-period ratios are the pool's slowdown distribution R.

**For each of the four:**

| Gate | Solo (s, measured in step 1) | Release runs on record (n_g) |
|---|---|---|
| cl245 | 810.5 | 14 |
| f12_station_four_step | 869.9 | 15 |
| f12_station_refined | 843.5 | 14 |
| f12_station_rejudge | 507.1 | 14 |

The gate recounts n_g from the snapshot, using all its release runs dated 2026-11-20 to 2026-11-30
(the 1.1 counts span the whole record), and prints both counts.
- p_g = the share of R at or below 900 / solo_g, which is the chance one run finishes in the
  default budget.
- The probability of the observed 0 finishes is (1 - p_g)^n_g, and the joint P is the product over
  the four.

**The decision (read once):**
- **joint P ≥ 0.05:** CONTENTION. The four go to CL-946 with this record, and no budget is asked.
- **joint P < 0.05:** LANE-SPECIFIC. The four go to their owners as door rows, with this record:
  - cl245 to R-CL245-1's carrier;
  - the f12 three to F12-ENSEMBLE-STATION, whose owner is with Hussain.

**The basis of the 0.05 (chosen a priori):** the conventional bar for calling an observation
improbable under a model. The two outcomes route to different owners and are reversible, so a
stricter bar buys nothing.

**The plants.** Each must read as stated, or no verdict is read:
- **P-FAST (RED):** a synthetic gate with solo 100 s and 14 runs, all unfinished. Its P must be
  below 0.05. That proves the replay can call an observation improbable.
- **P-SLOW (the green twin):** a synthetic gate with solo 5,000 s and 14 runs, all unfinished. Its
  P must be at least 0.95. That proves a gate that cannot finish in 900 s is read as consistent.
- **P-EXCLUDED:** none of the nine R-CL958-2 gates, and no budgeted gate, is in U.
- **P-POPULATED:** U holds at least 30 gates and R at least 300 post-period runs. Otherwise the
  replay has too little to stand on, and no verdict is read.

**R24 literal:** the gate carries the red (P-FAST), the green (P-SLOW), the decision and *"seeds:
none; a deterministic replay of a snapshot"*.

**The limits, stated before the run:**
- The baseline is each gate's own pre-period RELEASE median. Before 11-20 that ran at about solo
  speed: the budgeted pool's median ratio was 1.00 then (3.1).
- The four's solo figures come from wt-A6. A CONTENTION reading says the pool's load is enough. A
  LANE-SPECIFIC reading says it is not, and does not say what else it is.

## 4b. Step 4a (round 2) — pre-registration, re-registered for the gate's R24 literal form only (committed before the round-2 gate exists)

*Dated 2026-12-01, session A6.*

**Why there is a round 2.** The round-1 gate `scripts/mc_rcl958_2_unbudgeted_slowdown.py` (af6ba8f0)
declared `"seeds"` as a plain string: *"none: a deterministic replay of a snapshot"*.
`tools/r24_conformance.py` reads `seeds` as a dict, so the commit route's admission check could not
admit this note.
- It crashed with *"AttributeError: 'str' object has no attribute 'get'"*. That is a separate defect
  in that tool: it should name the malformed field, not crash.
- The estate's other replay gates declare a dict:
  - `scripts/mc_cl834_k17_door.py`: *"fixed": "none: a deterministic replay of git history up to
    PIN", "fresh": "not applicable"*;
  - likewise `mc_cl939` and `mc_cl942`.
- A gate may not be edited between its commit and its results (`ask_readiness` G1), so the fix is a
  NEW gate file under this re-registration.

**The round-1 run is declared, not hidden.** It was run once and printed *"VERDICT: LANE-SPECIFIC
(route to owners) (joint P 0.000412 vs 0.05)"*. Its results were never committed. The replay is
deterministic on a fixed snapshot, so round 2 cannot differ unless the code differs, and the gate
checks that.

**Re-registered, unchanged except as stated:**
- Every clause of section 4 stands: the population, baseline, ratio, decision, bar, plants and
  limits.
- **The gate is** `scripts/mc_rcl958_2_unbudgeted_slowdown_r2.py`. It is round 1's file with two
  changes only:
  - its R24 `"seeds"` becomes `{"fixed": "none: a deterministic replay of gate_verdicts.jsonl rows
    through 2026-11-30", "fresh": "not applicable: a later snapshot is the fresh leg"}`;
  - its docstring cites this section.
- **One added check, which reads nothing new:** the gate prints the joint P and the per-gate P of
  round 1's printed run. It then states whether the two runs are equal, so a difference between
  the rounds would be visible.

## 5. Step 4c — results, against the pre-registration at 5b4b27ed as re-registered at 272bda6f

**The run:**
- `scripts/mc_rcl958_2_unbudgeted_slowdown_r2.py`, committed alone at 939e45cc after the
  re-registration 272bda6f.
- It is round 1's replay (af6ba8f0), with the R24 literal's form corrected (section 4b).
- It printed *"round 1 compared: EQUAL (round 1 joint P 0.000412)"*.
- Read only, on the live `gate_verdicts.jsonl`, rows through 2026-11-30.
- One run, deterministic, so a re-run reads the same figures.

**The gate's own words, in full:**
- *"U 402 gates; R 1611 post-period runs (70 TIMEOUT); finished-ratio median 1.82 p90 4.42"*
- *"mc_cl245_weekly_cadence: solo 810.5 s, post-period release runs 0 (finished 0; all release
  runs 25); p(finish <= 900 s) 0.119; P(0 of 0) 1"*
- *"mc_f12_station_four_step: solo 869.9 s, post-period release runs 10 (finished 0; all release
  runs 15); p(finish <= 900 s) 0.062; P(0 of 10) 0.527"*
- *"mc_f12_station_refined: solo 843.5 s, post-period release runs 10 (finished 0; all release
  runs 14); p(finish <= 900 s) 0.085; P(0 of 10) 0.411"*
- *"mc_f12_station_rejudge: solo 507.1 s, post-period release runs 10 (finished 0; all release
  runs 14); p(finish <= 900 s) 0.466; P(0 of 10) 0.0019"*
- *"plants {'P-FAST': True, 'P-SLOW': True, 'P-EXCLUDED': True, 'P-POPULATED': True}"*
- *"VERDICT: LANE-SPECIFIC (route to owners) (joint P 0.000412 vs 0.05)"*

**Read against the rule:** the plants held, and the joint P is 0.000412, below 0.05. So the verdict
is **LANE-SPECIFIC**, read once, and nothing was re-run.

**Reported, not decided** (the joint rule decides; this is what it is made of):
- **The unbudgeted pool slowed far more than the budgeted pool.** Its median ratio is 1.82 and its
  p90 4.42, against 1.27 and 2.69 (3.1). So 3.1's mismatch is mostly that the budgeted gates'
  slowdown understated the pool's.
- **f12_station_four_step and f12_station_refined ARE consistent with contention** under the pool's
  own slowdown (P 0.53 and 0.41).
- **The joint verdict is carried by f12_station_rejudge alone.** It should finish about half the
  time, and it finished 0 of 10 (P 0.0019). Something about rejudge in the lane differs from its
  wt-A6 solo run.
  - Its own docstring reads the live `bg_failures.jsonl`.
  - That store is 47 MB and growing, which is one candidate. It is not tested here.
- **cl245** has no release run dated in the period: its 25 release rows carry no date. So it adds
  nothing to the verdict, and its 810.5 s solo figure stands untested against the lane.

**Agreement:**
- The record leg, the research leg and the code leg agree that contention is real and measured
  here: the pool's p90 is 4.42 times its own pre-period median, the RAFT and Shaker direction (A),
  and the cap at 4 budgeted gates.
- They disagree only on f12_station_rejudge. The pool's load does not explain its timeouts, and
  Luo (A) warns that such a timing failure is sometimes a real defect.

**Simulation leg:** scripts/mc_rcl958_2_unbudgeted_slowdown_r2.py

### 5.1 The ask, as it goes to Hussain (R-CL958-2)

**Question.** Nine simulation gates have never passed at the nightly promotion. Each times out at
the 900 s default. Do they get time budgets, owners, or neither? Your rule (addendum 984) gives a
gate that outruns 900 s alone a budget of three times its solo runtime.

**Recommendation, per gate:**

| Gate(s) | Recommendation |
|---|---|
| cl616_robust_szz, cl894_world_inputs | **Budget by your 984 rule**: 20,912 s and 18,436 s (three times solo 6,970.6 s and 6,145.3 s, both GREEN alone). They are exactly the rule's scope, gates that outrun 900 s solo. **This is the ruling asked**, because each holds a budgeted slot for 5 to 6 hours. |
| cl490_whole_window | Route to its owner, OPEN CL-588 (it reads RED by the day's seed). No budget: a budget would only turn its timeout into its own red. |
| cl880_forward_label | Route to its owner, A9's R-CL880-1 under F230 (a step-4 result in progress). No budget, for the same reason. |
| meta_plants_fire | Route to CL-1010's holder (A5). It has no finite solo time (3 h and more), and it rewrites tracked artifacts in place. No budget. |
| f12_station_rejudge | Route to its owner (F12-ENSEMBLE-STATION, owner with you): the lane slows it beyond what the machine's load explains. No budget. |
| f12_station_four_step, f12_station_refined | No budget. Their timeouts are consistent with the machine's contention since 2026-11-20, which is CL-946's. The step-4 verdict routes the four as a group to owners, and that is carried as written; it is reported here that for these two the per-gate figures point at contention. |
| cl245_weekly_cadence | No budget. No release run is dated in the period, so its solo 810.5 s is untested against the lane. Its RED is your accepted R-CL245-1 clause. |

**A LEFTOVER for your attention.** The 984 rule's own re-open condition (*"the first TIMEOUT under
a three-times budget re-opens this"*) has fired 32 times since 2026-11-20: 20% of budgeted release
runs. Re-opening it is CL-423's route, not this ask's.

**Why not the others:**
- **Budgets for all nine:** two would only turn their timeouts into their own reds. One has no
  finite time, and four have solo figures that do not predict the lane.
- **The status quo:** nobody can tell a slow gate from a loaded machine from a defect.
- **Running the slow-under-load group solo (SOLO_GATES):** your ruling for SOLO_GATES covers one
  timing-ratio gate. Running them solo also removes only the release's own batch, not peers.
