# R-CL1468-1 — J5 on a machine that is never quiet (four steps)

F118 / CL-1468, session A4, worktree wt-A4, 2026-12-18. Logged from CL-1095's routing (`research/R-CL1095-red-gates-routed.md`
section 2.7, addendum 1789). Four steps because the row needs a ruling (a 46.3 matter: J5's bar or its reading), and
Hussain's instruction of 2026-12-18, relayed by amos-assistant, is that a ruling never parks a build: four steps to
READY, the step-3 recommendation built PROVISIONAL.

~~Four-step: step 3 of 4~~ (struck 2026-12-18 at step 4; see the dated note at the end of section 5)

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.1 The claim, with its file and its quote (R4)

`scripts/mc_cl351_cache_pair_journal.py:200`: `inv["J5"] = res["shared"]["deferred"] == 0 and res["shared"]["publishes"] >= 10 * max(1, b["publishes"])`.
Its docstring, the CL-469 note: *"J5's 10x bar is unchanged and is READ SOLO: the release and promotion gates run this
gate on its own, never beside other gates of their batch (`release_gates.SOLO_GATES`)."*

The ruling, `MILESTONE_LEDGER.md`, dated note of 2026-11-16 under the CL-469 entries (*"yes for 469"*): *"(1) J5's bar
of 10x stays exactly as fixed before the first run ... (2) It is READ SOLO: the release and promotion gates run this
gate on its own, never in a batch beside other gates. (3) Every run also records the loaded ratio ... as a reading that
gates nothing ... (4) J1 to J4 and J6, J7, the safety invariants, keep holding in any condition."*

Routing (R4): step 2, the gate's own docstring, and step 6, the ledger, answer it. "Solo" was BUILT as solo within a
promotion batch. The ruling's own words ("on its own, never in a batch beside other gates") say the same. Neither says
anything of the rest of the machine: the standing loops, the close queue's two slots and the builders' own runs. That is
the gap, and it is a reading of a ruled bar, so it is a ruling.

### 1.2 Measured (derived from data; the stores named)

| Run | Where | SHARED publishes | CONTEND build publishes | Ratio | Busy share | J5 |
|---|---|---|---|---|---|---|
| 2026-10-22 record | `artifacts/mc_cl351_cache_pair_journal/run_2026-10-22.json` | 177 | 12 | 14.75 | not recorded | GREEN |
| Addendum 1015 SOLO (interleaved form, 3 runs) | `artifacts/mc_cl351_cache_pair_journal/j5_interleaved_measurement_2026-10-30.json` | 224-225 | 15-18 | median 13.18 | median 0.092 | (form not adopted) |
| Addendum 1015 LOADED, 64 burners | same | 131-167 | 20-22 | median 7.57 | 1.00 | (form not adopted) |
| 2026-12-18, alone in its batch, other sessions running | `research/cl1095/cl351_alone.txt` (b9d6feca) | 94 | 14 | 6.71 | 0.382 | RED |
| Promotions 2026-12-02 onward (rows 10-38) | promotion record `mc.runs` tails, 300 chars | 40-147 | not in the tail | — | not in the tail | RED |

Two things are measured, not argued:
- The ratio falls with the machine's load, by a factor of about 2 between busy share 0.09 and 0.38 on these runs. It
  has fallen below the 64-burner figure at a third of that load. So the shared-machine reading is not even a
  "loaded" reading in 1015's sense; the old, non-interleaved J5 is the noisier form.
- The same gate file on the same old code read GREEN through 2026-11-26 and RED from 2026-12-02
  (`data/governance/gate_verdicts.jsonl`, route note section 2.7). The input that moved is the machine.

### 1.3 The options, each broken alone

- **O1 — keep as built (batch-solo).** Breaks on the record: RED on every promotion since 2026-12-02, and nothing
  carries it. A gate that is always red cannot tell a CL-351 regression from a busy machine, which is the one thing
  J5 is for.
- **O2 — lower the bar** (to what the shared machine gives, around 5x). Breaks on a SETTLED RULING: CL-469 (1) is
  *"J5's bar of 10x stays exactly as fixed before the first run"*. Re-opening it is a 46.3 route of its own, with its own
  evidence. Dropped here; not re-asked.
- **O3 — machine-solo: before the SHARED and CONTEND arms run, wait (bounded) until the machine's busy share is at or
  under a solo ceiling, then read J5 as ruled.** Keeps the bar and the ruling's word "solo", read at the machine.
  Breaks if the machine is never that quiet within the bound: no store records the machine's busy share over a night
  (the gate records it only for its own arm). The waiting distribution is unmeasured. Owed in step 3.
- **O4 — read J5 only where the measured busy share is at or under the ceiling; otherwise J5 reads
  UNMEASURED-LOAD, a named state the promotion carries, never GREEN.** Keeps the bar. Breaks on clause (c) of R4 if it
  is allowed to stay unmeasured: J5 could go unread for ever and say nothing. It needs a count of consecutive
  UNMEASURED nights that pages once a bound is passed, or it is O1's silence under a new name.
- **O5 — O3 then O4:** wait a bounded time for quiet; if none comes, J5 reads UNMEASURED-LOAD with the busy share and
  the count. Inherits O3's unmeasured waiting distribution and O4's need for a bound on unread nights.

The ceiling is a new number in a decision path. Its basis is addendum 1015's solo median busy share of 0.092, measured.
The candidate 0.20 is about twice that, from the same counting-noise reasoning 1015 used for its 2.0 agreement
factor, and is a candidate only until step 3 measures the waiting distribution.

**Agreement:** the store and the ruling agree on the bar (10x holds solo: 13.18 and 14.75). They disagree on what
"solo" means: the ruling says "never in a batch beside other gates", and the store shows the machine itself is the
load (0.382 alone in its batch).

## 2. Step 2 — the sources, fetched and quoted in full text

Fetched by a research leg of this session on 2026-12-18. **Grading under addendum 411:** A needs peer-reviewed AND
replicated. No replication was checked here, so no peer-reviewed paper below is graded A; each is marked
"peer-reviewed, replication unchecked" and weighed below A. Four named sources could not be read (Georges 2007,
Mytkowicz 2009, Luo 2014, Kalibera & Jones 2013) and are NOT cited. Two (Laaber 2019, Abedi & Brecht 2017) are cited
at secondary depth only, from summaries, with their quotes unverified.

| Grade | # | Source | Quote (from the fetched text) | Bears on |
|---|---|---|---|---|
| peer-reviewed, replication unchecked | 1 | Bulej, Horky, Tuma, Farquet, Prokopec, "Duet Benchmarking", ICPE '20, arXiv 2001.05811 | s.3: "This setting ensures that any external interference on the virtual machine impacts both workloads simultaneously"; s.4.5: "the duet procedure may not improve accuracy when comparing workloads with very different bottleneck resources" | Supports pairing the arms (O-interleave); its own caveat fits a contention arm against a plain arm |
| secondary | 2 | Abedi & Brecht, ICPE 2017, pp. 287-292 (RMIT) | summary only: randomized multiple interleaved trials for "fair comparisons ... despite changing conditions" | Interleaving, randomized and repeated, not one burst |
| secondary | 3 | Laaber, Scheuner, Leitner, EMSE 24(4) 2019 | summary only: CoV 0.03% to over 100%; via Bulej s.5, "small slowdowns (less than 5%) cannot reliably be detected in the cloud" | Relative measures on one instance are workable with RMIT |
| arXiv, venue unconfirmed | 4 | Kalibera & Jones, "Quantifying Performance Changes with Effect Size Confidence Intervals", arXiv 2007.10899 | s.4.2: "We propose to construct a confidence interval for the ratio of mean execution times."; s.3.1: "Repetition of executions (and measurements) is not enough." | One measured ratio against a bar is weak evidence either way |
| B | 5 | Google Benchmark, "Reducing Variance" (the tool's own docs; free tool, sells nothing directly), https://github.com/google/benchmark/blob/main/docs/reducing_variance.md | "Measure whether the device is quiet rather than assuming it."; "6.35 GB/s while that job ran and 9.32 GB/s once it had finished" | Supports O3: measure quiet and wait for it. Gives no ceiling and no bound on the wait |
| B | 6 | pyperf, "Tune the system for benchmarks" (tool docs; sells nothing), https://pyperf.readthedocs.io/en/latest/system.html | "On Linux with a multicore CPU, isolating at least 1 core has a significant impact on the stability of benchmarks." | Isolation over after-the-fact correction |
| arXiv, venue unconfirmed — ARGUES THE OTHER WAY | 7 | Chen & Revels, "Robust benchmarking in noisy environments", arXiv 1608.04295 | s.I-B: "these methods often require administrative privileges and drastic modifications to the benchmarking environment, which are impractical to demand from ordinary users." | Against relying on isolation or quiet alone (O3 may not be enough) |
| peer-reviewed, replication unchecked | 8 | Eck, Palomba, Castelluccio, Bacchelli, "Understanding Flaky Tests", ESEC/FSE '19, arXiv 1907.01466 | s.3: "developers address this problem by fixing or adjusting the range of values the assertion refers to"; "16% of the times the corresponding tests were disabled" | Practice widens the bound (O2, dropped) or disables the test; a named, counted state (O4) is not common practice, which does not make it wrong |

### 2.1 What the sources add to step 1

- **Interleaving is already measured here, and it did not hold.** Addendum 1015 pre-registered and ran the ABBA
  interleaved J5 that sources 1-3 favour: 13.18x solo and 7.57x under 64 burners. Interleaving equalised the load on
  both arms and the ratio still followed the load. That is source 1's s.4.5 caveat on our store: the contention arm's
  work depends on the load, so pairing removes bias in WHEN load lands, not the load's effect on WHAT is measured. An
  interleave option is not added; 1015 already broke it.
- **"Measure quiet, then wait" is the one practitioner rule that fits** (source 5), and source 7 is the warning on it:
  quiet may not come. Neither gives a ceiling or a bound, so both are ours to measure (step 3).
- **One ratio is weak evidence** (source 4). A repeated reading inside the wait (O5) is closer to its advice than one
  shot, but a confidence interval on the ratio is a change to how J5 is scored, so it is a 46.3 matter of its own and
  is not taken here.

**Agreement:** the sources and the store agree that the load, not the code, moves J5, and that the cure is about when
it is measured. They disagree on interleaving: sources 1-3 hold it removes load bias, and 1015 measured that it does
not for this contention arm.

## 3. Step 3 — the options refined from the sources, broken again on our stores, and the recommendation

### 3.1 Measured: how often the machine is quiet (derived from data)

`research/cl1468/sample_busy_share.py` sampled the machine's busy share the way `j5_reading` does
(`psutil.cpu_percent` over 10 s), 720 samples, 2026-12-18 21:16Z to 23:16Z (`research/cl1468/busy_samples_2026-12-18.jsonl`,
summary `research/cl1468/busy_summary_2026-12-18.txt`):

- Quantiles: p05 0.051, p25 0.070, p50 0.093, p75 0.167, p95 0.231, max 0.269.
- Wait from any sample to the first 30 s of quiet (J5's two arms run about 15 s each):

| Ceiling | Share of samples under | Median wait | p90 wait | Never quiet before the window ended |
|---|---|---|---|---|
| 0.10 | 0.562 | 10 s | 430 s | 2/720 |
| 0.15 | 0.726 | 0 s | 150 s | 2/720 |
| 0.20 | 0.836 | 0 s | 60 s | 2/720 |
| 0.25 | 0.985 | 0 s | 0 s | 2/720 |

**Scope, stated with the figure:** one evening of two hours, with this session's own runs stopped. The 0.382 of section
1.2 came while heavy runs were going. A promotion night is not sampled; that is the small-N risk, and it is why the wait
is BOUNDED and the fallback is named (O5), not assumed away.

### 3.2 The options broken again

- **O3 alone (wait, no fallback):** on this record quiet comes fast, but source 7 and the 0.382 reading show a night can
  stay loaded. With no fallback the gate either hangs or reads RED, which is O1. Dropped alone.
- **O4 alone (no wait):** on this record J5 would read UNMEASURED on about one sample in six at 0.20 for no reason a
  short wait would not cure. Dropped alone.
- **O5 (bounded wait, then a named fallback):** survives. Each part's number:
  - **Ceiling:** the busy share at or under which J5 is read. Candidate 0.20, about twice 1015's solo median busy share
    (0.092). ~~Whether J5 holds 10x at 0.20 is NOT measured: section 1.2 has points at 0.09 and 0.38 only.~~ *(superseded by step 4; dated note of 2026-12-22, later)* ~~**Step 4 sets
    the ceiling by measurement:** the highest injected load at which every pre-registered run reads at least 10x.~~
    *(superseded: step 4's plant failed in all three rounds, no ceiling adopted; dated note of 2026-12-22, later)*
  - **Wait bound:** 600 s, chosen a priori above the p90 wait at the tightest ceiling measured (430 s at 0.10). It adds
    at most 10 minutes to a solo gate already budgeted.
  - **Fallback:** J5 reads UNMEASURED-LOAD, with the busy share and the wait. Never GREEN. The gate's verdict is then
    GREEN-BUT-J5-UNMEASURED, carried by this row's owner key, and J1-J4, J6 and J7 still gate (CL-469 (4)).
  - **Silence bound (R4 (c)):** after 3 consecutive promotions with J5 UNMEASURED-LOAD, the gate reads RED, naming the
    count. 3 is chosen a priori: one bad night is load, three in a row is a machine that no longer has a quiet window,
    which a person must see.

### 3.3 Break-test (addendum 411's seven)

- **Reused holdout / hindsight labels:** the ceiling is set in step 4 on runs pre-registered before they happen, not
  fitted to the RED nights.
- **Small N per cell:** the quiet record is one evening (named above); step 4 is 3 runs per load level, which is 1015's
  own N.
- **Uncounted trials:** the 1015 runs (6) and today's (1) are counted in section 1.2.
- **Cost differences:** at most 600 s added per promotion night.
- **A settled ruling it re-opens:** none. CL-469 (1) the bar stays 10x; (2) "read solo" is kept and made true at the
  machine; (3) the loaded reading still gates nothing; (4) the safety invariants still gate in any condition. The ASK is
  whether "solo" may be read at the machine, with the named fallback, and that is why this goes to Hussain.
- **An existing module it duplicates:** `j5_reading` already measures the busy share; O5 reads it before the arms
  rather than after. `release_gates.SOLO_GATES` stays as it is.

### 3.4 Recommendation

**O5**: wait up to 600 s for 30 s of machine quiet at or under the ceiling, then read J5 at 10x as ruled; if no quiet
comes, J5 reads UNMEASURED-LOAD, counted, and the third consecutive one reads RED. The ceiling is set in step 4 by
measurement (candidate 0.20).

**Agreement:** the quiet record, the sources (5: measure quiet and wait; 7: quiet may not come) and the ruling (bar and
"solo" kept) agree on O5's shape. They disagree on the ceiling: the store has no J5 reading between 0.09 and 0.38, so the
number is step 4's to measure, not this step's to choose. *(Dated note, 2026-12-21, session A4: true when step 3
was written; V1 read it STALE because step 4's three rounds have since read J5 at busy shares 0.199-0.804, in
`artifacts/mc_rcl1468_1_quiet_ceiling/run_2026-12-18*.json`.)*

## 4. Step 4a — pre-registration (committed before the gate script exists)

**What is measured:** J5's ratio against the machine's busy share at injected loads, so that the ceiling of section
3.4 is set by measurement.

- **Gate:** `scripts/mc_rcl1468_1_quiet_ceiling.py`, written after this commit, committed alone, run once as committed.
- **Arms:** the shipped gate's own functions, unchanged: `kill_trial.arm_contend_journal(d, 15.0, "defer")` (CONTEND
  build) and `mc_cl351_cache_pair_journal.arm_shared(d, 15.0)` (SHARED). J5's ratio R = SHARED publishes / max(1,
  CONTEND build publishes); deferred must be 0.
- **Busy share:** `psutil.cpu_percent` from just before the CONTEND arm to just after the SHARED arm, /100, as
  `j5_reading` reads it.
- **Load levels:** L burners in {0, 4, 8, 12, 16, 32}, each burner `python -c "while True: pass"`, started before the
  pair and killed by its own PID after it; none left running (checked).
- **Order:** three passes, ascending, descending, ascending (ABBA across levels against drift): 18 runs.
- **Per level:** the 3 ratios, the median busy share, deferred counts.
- **Decision rule, fixed now:**
  - A level PASSES if all 3 runs read R >= 10 and deferred 0.
  - CEILING = the median busy share of the highest level such that it and every lower level PASS.
  - If level 0 does not PASS: **ADOPT NEITHER.** No ceiling makes J5 readable on this machine, and that goes to
    Hussain as a finding about CL-351's fix, not a build.
  - If the ceiling is below 0.10, the wait bound of 600 s is re-read against section 3.1's p90 at 0.10 (430 s) and
    stated; the bound does not move in this step.
- **Validity:** VOID if level 32's median busy share is not at least 0.15 above level 0's (load not visibly
  injected), or if any burner survives the run.
- **R24 plant (must read RED):** level 32, the highest load: at least 2 of 3 runs read R < 10, so the measurement can
  see J5 fail. If level 32 passes, the plant has failed: the ceiling is reported, but the load sensitivity of section
  1.2 is not reproduced and the result is stated as such.
- **R24 twin (must read GREEN):** level 0 PASSES, as 1015's solo runs and the 2026-10-22 record did.
- **No seeds:** the arms are timed runs with no randomness. The order is fixed above. Nothing is compared for identity.
- **Materiality:** the ceiling is adopted as measured, rounded DOWN to the nearest 0.05. A ceiling under 0.10 is
  reported with the wait it implies.

## 4b. Step 4a (round 2) — pre-registration, re-registered for the gate's R24 literal form only (committed before the round-2 gate exists)

Round 1 ran as committed (83593239). Its record cannot land: the gate's R24 literal declares no fixed seed, which R-24
(c) requires (`tools/r24_conformance.py`, "no fixed seed (no ratchet)"). As in R-CL990-1 round 2 (ddec74fd), ONLY the
literal's form changes:
- `seeds.fixed` becomes `[1468]`. It is a run label: the arms have no randomness and the ABBA order is fixed, so a
  fixed run must reproduce the VERDICTS, not the figures.
- The levels, the order, the arms, the decision rule, the plant, the twin, the validity and the materiality of section
  4 are unchanged, word for word.
- Round 2 is run once as committed. Both rounds are reported. The decision rule is read on EACH round separately and
  on the pooled six runs per level. Where they differ, the difference is stated, never averaged away.

## 5. Step 4 results against the pre-registration at bcb04197, as re-registered at 9026d50b

**Simulation leg:** scripts/mc_rcl1468_1_quiet_ceiling.py

- **Round 1:** gate 83593239, run once as committed (`research/cl1468/gate_run_2026-12-18.txt`, record
  `artifacts/mc_rcl1468_1_quiet_ceiling/run_2026-12-18.json`).
- **Round 2:** gate 20ec5ba2, which changes only the R24 literal's form, run once as committed
  (`research/cl1468/gate_run_2026-12-18_r2.txt`, record `artifacts/mc_rcl1468_1_quiet_ceiling/run_2026-12-18_r2.json`).
- Both rounds: 18 runs each, no burner left, nothing deferred.

| Burners | Median busy (pooled) | Round 1 ratios | Round 2 ratios | R1 | R2 | Pooled (6) |
|---|---|---|---|---|---|---|
| 0 | 0.232 | 13.17, 11.0, 12.15 | 12.67, 12.42, 13.36 | pass | pass | pass |
| 4 | 0.303 | 15.7, **8.21**, 13.73 | 17.88, 11.33, 10.83 | FAIL | pass | FAIL |
| 8 | 0.349 | 15.3, 15.9, 14.09 | 13.82, 13.7, 13.9 | pass | pass | pass |
| 12 | 0.410 | 15.2, 13.17, 15.6 | 13.73, 11.83, 12.91 | pass | pass | pass |
| 16 | 0.483 | 15.2, 13.73, 14.4 | 14.1, 13.7, 12.64 | pass | pass | pass |
| 32 | 0.730 | 11.8, **9.5**, 13.0 | 11.5, 12.89, 10.8 | FAIL | pass | FAIL |

**Against the rule, read per round and pooled, as re-registered:**
- Twin GREEN in both rounds: level 0 passes.
- VOID in neither.
- CEILING: round 1 0.213 (adopt 0.20); round 2 0.733 (adopt 0.70); pooled 0.232 (adopt 0.20). **The rounds
  disagree by more than a factor of three.** The rule's ceiling is set by single scattered failures, not by a slope.
- **Plant FAILED in both rounds:** at 32 burners, 1 of 3 (round 1) and 0 of 3 (round 2) read below 10. Two are
  needed.

**The finding (R3: a build that would not move the verdict is the finding):**
- **CPU load does not move J5.** Pooled, 34 of 36 runs read 10.8x or more, at every busy share from ~~0.20 to 0.73~~ 0.20 to 0.74 *(corrected
  2026-12-21, session A4: the busy_share of rounds 1 and 2 spans 0.199-0.744 in their records)*.
  The two failures, 8.21 and 9.5, sit at 0.30 and 0.73 with passes around them. The ratio has no slope in CPU load.
- **So section 1's premise is refuted on this store, and O5 as specified is NOT built.** The 6.71 at 0.382 (section
  1.2) and the promotion reds came while OTHER sessions ran suites, gates, git and file copies: disk and file-handle
  load, not spin. J5's arms are file replace and share-delete reads, which source 1's caveat covers (*"workloads with
  very different bottleneck resources"*). A CPU ceiling would wait for the wrong quiet. **Hypothesis, grade E:** the
  load that moves J5 is disk and handle contention.
- **One 15 s ratio is noisy under any fixed load:** 8.21 to 17.88 at 4 burners. That is source 4's point. The 10x bar,
  read off one pair, cannot tell this noise from a regression.

**Recommendation, as revised by the result: ADOPT NEITHER of the specified forms.** What goes to Hussain is the
finding, with two options for a next round. Both are 46.3 matters on CL-469's reading. Neither is built:
- **(i) Disk-quiet:** the same bounded wait and named fallback, with "quiet" read from disk busy time and handle
  contention, pre-registered as a new step 4 that injects I/O load, not CPU burners.
- **(ii) Repeated reading:** J5 read as the lower bound of a confidence interval on the ratio over N pairs (source 4),
  against the same 10x bar. This keeps the bar and is robust to one bad pair; the 36 runs here give its noise.

Until one is ruled, CL-1468 stays OPEN with the measured red: J5 alone, every safety invariant holding.

**Agreement:** both rounds and the ruling agree that the 10x bar holds on this machine's arms (34 of 36). The rounds
and section 1's premise DISAGREE: CPU load is not what moved J5. The rounds and source 1 agree on why: different
bottleneck resources.

*Dated note, 2026-12-18 (session A4):* step 4 is done, so the step line near the top of this note is struck.

## 4c. Step 4a (round 3) — pre-registration, re-registered to name its gate script only (committed before the round-3 gate exists)

The round-2 re-registration (9026d50b) named no gate script, which `tools/ask_readiness.py` G1 requires.
amos-assistant chose a third, form-only re-registration and a re-run (2026-12-18). ONLY the form changes:
- **Gate:** `scripts/mc_rcl1468_1_quiet_ceiling.py`, its R24 literal as at 20ec5ba2 (`seeds.fixed` [1468], a run
  label). Re-committed alone after this commit with only its `prereg` field naming this re-registration, and run once
  as committed.
- The levels, the order, the arms, the decision rule, the plant, the twin, the validity and the materiality of section
  4 are unchanged, word for word.
- Round 3 is reported beside rounds 1 and 2. The rule is read on each round and on the pooled nine runs per level.
  Where they differ, the difference is stated, never averaged away.

## 6. Step 4 results, round 3, against the pre-registration as re-registered at c8de5d45 (dated addition, 2026-12-18, session A4)

Gate bfce56c7, the same gate with only its `prereg` field naming c8de5d45, run once as committed
(`research/cl1468/gate_run_2026-12-18_r3.txt`, record `artifacts/mc_rcl1468_1_quiet_ceiling/run_2026-12-18_r3.json`).
18 runs, no burner left, nothing deferred.

| Burners | Median busy (round 3) | Round 3 ratios | Round 3 | Pooled (9 runs) |
|---|---|---|---|---|
| 0 | 0.229 | 13.45, 12.0, 10.46 | pass | pass |
| 4 | 0.290 | 13.55, 11.0, 10.54 | pass | FAIL (8.21 in round 1) |
| 8 | 0.373 | 15.0, 11.75, 12.5 | pass | pass |
| 12 | 0.429 | 14.2, 13.09, 10.33 | pass | pass |
| 16 | 0.487 | 14.4, 13.8, 14.89 | pass | pass |
| 32 | 0.723 | **9.08**, 14.12, 10.64 | FAIL | FAIL |

- **Rule per round:** ceilings of 0.213, 0.733 and 0.487 (adopted 0.20, 0.70 and 0.45). Pooled over 9 runs, 0.229
  (adopted 0.20). The three rounds disagree, again because single scattered failures set the ceiling.
- **Plant: FAILED in all three rounds** (1, 0 and 1 of 3 below 10 at 32 burners).
- **Pooled, 51 of 54 runs read 10x or more** at busy shares from ~~0.20 to 0.73~~ 0.20 to 0.80 *(corrected 2026-12-21, session A4:
  V1 read it WRONG; the 54 runs' busy_share spans 0.199-0.804 in the three round records)*. The three failures (8.21, 9.5, 9.08) are
  scattered across levels.
- **The finding and the recommendation of section 5 stand unchanged:** CPU load does not move J5, so ADOPT NEITHER
  specified form. Two next-round options go to Hussain: (i) disk-quiet, (ii) a ratio lower bound over N pairs.
- **Spend for R1 and V1** (`research/cl1468/spend_estimate.py`, derived from the cost_usd of 72 committed refetch and
  77 verify records): about USD 0.74 at the median and 2.69 at the observed max per run. ~~Queued with Hussain by
  amos-assistant.~~ *(struck 2026-12-21, session A4: the verifier read this STALE. Hussain approved the spend on
  2026-12-21, "ys for both", in `MILESTONE_LEDGER.md` addendum 1798 (1c5c10c1). The R1 and V1 records were committed at
  cae3f906.)*

*Dated note, 2026-12-22 (session A4; Hussain's standing rule, addendum 1833: a source counts only on its FULL text).* The
re-fetch record read six sources SUMMARY-ONLY. Each was re-read IN FULL today (raw into the session scratchpad, never
committed); every quote below the step-2 table is exact in the full text. What the full texts change:
- Source 1, Bulej et al., ICPE '20 (arXiv 2001.05811, PDF sha256 0d444a081b0c): both quotes exact. PARTLY: Duet runs the
  two workloads IN PARALLEL on two virtual cores at a barrier (s.3), not sequential ABBA, so ~~the ABBA interleaved J5 that
  sources 1-3 favour~~ reads "the interleaving Abedi & Brecht propose, as Bulej reports it"; and its s.4.5 caveat is about
  two compared workloads with different bottleneck resources: applying it to "a CPU ceiling waits for the wrong quiet" is
  this note's extension.
- Sources 2 (Abedi & Brecht, ICPE 2017) and 3 (Laaber et al.): read only as Bulej reports them, never in their own text.
  **NOT USED** until read in full (listed to amos-assistant); the interleaving and the "less than 5%" figure stand here
  only as Bulej's report of them, which source 1 carries.
- Source 4, Kalibera & Jones (arXiv 2007.10899, sha256 5f3e5519a1bc): both quotes exact; option (ii)'s ratio interval is
  s.4.2's proposal (its model is multi-level random effects, not bare pairs). No venue in the text; grade unchanged.
- Source 5, Google Benchmark reducing_variance.md (sha256 73cb866a043c): both quotes exact but both from its ANDROID
  section. ~~Gives no ceiling~~: its example script waits for busy <= 10% over three 3 s windows (an example in code, no
  bound on the wait). It also says a nice'd compiler job "looks harmless, but a nice'd process does not yield memory
  bandwidth or cache": practitioner support (B) for this note's finding that CPU-quiet is the wrong quiet, and so for
  next-round option (i), disk/memory quiet.
- Source 6, pyperf system.html (sha256 146b3595fd38): quote exact, Linux-scoped (isolcpus); ~~isolation over after-the-fact
  correction~~ is not on the page.
- Source 7, Chen & Revels (arXiv 1608.04295, sha256 bff7960511b9): the s.I-B quote is exact and is about modifying the
  environment (custom kernels, compilers, GCs). ~~quiet may not come~~ (section 2.1, 3.2 and the Agreement line) is NOT in
  the paper: its remedy is the minimum estimator. That a night can stay loaded rests on OUR measurement alone (busy share
  0.382, ~~research/cl1468/busy_samples_2026-12-18.jsonl~~ research/cl1095/cl351_alone.txt, the J5 run alone in its batch; the
  busy-sample record's maximum is 0.269).
- Source 8, Eck et al., ESEC/FSE '19 (arXiv 1907.01466, sha256 1eb761c061cd): both quotes exact. PARTLY: of the 65%, 45%
  fix the cause and 20% widen the range (Table 1); 16% disable. ~~Practice widens the bound or disables the test~~ reads
  "practice mostly fixes the cause; widening (20%) and disabling (16%) follow".
- **What moves:** no verdict. ADOPT NEITHER stands on the three rounds' measurement (plant failed 3/3; pooled 51/54 >= 10x).
  The case for option (i) gains a B source; option (ii) keeps its A-pending source 4. No claim now rests on sources 2, 3
  or source 7's misread.

*Dated note, 2026-12-22, later (session A4; the V1 re-run at 05a6e0a8):* (1) the 0.382 above is corrected in place by strike:
it is recorded in `research/cl1095/cl351_alone.txt`, not in the busy-sample record (max 0.269). (2) Two step-3 sentences are
SUPERSEDED by step 4 and are read as history, not as the current state: ~~"Whether J5 holds 10x at 0.20 is NOT measured:
section 1.2 has points at 0.09 and 0.38 only."~~ The step-4 rounds measured J5 at busy 0.20-0.73 (34 of 36 at or above
10.8x in rounds 1-2; pooled 51 of 54 at or above 10x, section 5). ~~"Step 4 sets the ceiling by measurement: the highest
injected load at which every pre-registered run reads at least 10x."~~ Step 4 ran and its plant failed in all three
rounds, so no ceiling was adopted and O5 was not built (section 5). No verdict moves.

## 7. Option (ii), RULED for a test: pre-registration (committed before its gate script exists) (dated addition, 2026-12-22, session A4)

**The ruling.** `MILESTONE_LEDGER.md` addendum 1845 item (11), Hussain, verbatim *"yes"*: adopt neither CPU form; the next
round is option (ii), J5 read as the lower confidence bound of the ratio over N pairs against the same 10x bar,
pre-registered and tested before it is built (§46.3 route on CL-469's reading). Option (i), disk-quiet, is not taken.

**Question.** Read as a one-sided 95% lower bound over N pairs, does J5 (a) hold 10x on this machine as it is found,
with other sessions running, and (b) still fall below 10x on a planted SHARED arm that publishes at about half its rate?

**The form under test (fixed now).**
- **A pair** is the shipped gate's two arms, unchanged and 15 s each: CONTEND build
  (`kill_trial.arm_contend_journal(d, 15.0, "defer")`) and SHARED (`mc_cl351_cache_pair_journal.arm_shared(d, 15.0)`).
  Pair i runs CONTEND first for even i and SHARED first for odd i (addendum 1015's ABBA order, so a linear drift in load
  falls on both arms). Its ratio is SHARED publishes over max(1, CONTEND publishes).
- **N = 10 pairs.** Derived from data: the 54 single-pair ratios of rounds 1-3 (the three round records under
  `artifacts/mc_rcl1468_1_quiet_ceiling/`) have a geometric mean of 12.8 and a log standard deviation of 0.152. Bootstrapped
  from those 54 (seed 1468, 10,000 draws per N): a healthy run reads a bound below 10 with probability 0.32 at N = 4,
  0.090 at N = 6, 0.019 at N = 8, 0.003 at N = 10 and 0.001 at N = 12, against 0.055 for today's single-pair reading.
  N = 10 is the smallest with a false-RED rate below 1%. A shift to 0.52 of the level (the 6.71 of section 1.2) is read
  below 10 in every draw at every N from 4, and a shift to 0.75 in 0.985 at N = 10.
- **The bound** (chosen a priori; Kalibera & Jones s.4.2 propose a confidence interval for a ratio, here in its plainest
  one-level form because a pair is the only level of repetition): exp(mean(ln r) - t(0.95, N-1) x sd(ln r) / sqrt(N)) over
  the N pair ratios r.
- **J5 under (ii):** the bound is at least 10, AND no SHARED publish defers in any pair (the deferral clause is
  unchanged).

**The gate:** `scripts/mc_rcl1468_1_ratio_bound.py`, committed alone after this and run once as committed. Its record
goes to `artifacts/mc_rcl1468_1_ratio_bound/run_2026-12-22.json`.
- **Twin:** 4 trials of the form above, on the machine as found (no injected load). Each trial records its pairs, its
  CPU busy share, and its disk busy time (psutil `disk_io_counters` read and write time over the trial).
- **Plant:** 4 trials of the same form with the SHARED arm's writer slowed to about half its rate: each publish is
  followed by a sleep equal to its own duration, patched onto `durable_replace.write_texts` for the SHARED arm only.
- Order: twin, plant, plant, twin, twin, plant, plant, twin.

**Decision rule (fixed now).**
- **VOID:** any pair whose CONTEND arm published 0 times, or any twin pair that deferred. Then no verdict.
- **Plant FAILED:** fewer than 4 of 4 plant trials read a bound below 10. Then no verdict: the form cannot see the shift
  J5 exists to catch.
- **(ii) HOLDS:** the plant holds AND 4 of 4 twin trials read a bound at least 10 with nothing deferred. Then the
  recommendation is to build J5 in this form in `scripts/mc_cl351_cache_pair_journal.py`, the 10x bar unchanged.
- **(ii) FAILS:** the plant holds AND some twin trial reads a bound below 10. Then (ii) is not built. The finding is that
  the level itself moves on this machine as found, which no interval cures; it goes back to Hussain with the disk-busy
  readings beside each trial.
- **Reported, deciding nothing:** every pair ratio; how many single pairs read below 10 (today's form's false-RED rate);
  each trial's geometric mean, CPU busy share and disk busy time.

**Materiality.** The bar (10x) and the deferral clause do not move. What moves is the reading: from one pair to the lower
bound of ten. The gate's run grows from one pair (about 30 s) to ten (about 5 minutes).

**Prediction, written now:** the plant holds (every plant trial below 10). The twin holds in at least 3 of 4 trials;
whether it holds in all 4 depends on the estate's disk load during the run, which this round records but does not
control. Section 1.2's 6.71 came while other sessions ran; if a twin trial lands in such a window, (ii) FAILS.

## 8. Option (ii) results against the pre-registration at 8ac17dba (dated addition, 2026-12-22, session A4)

Gate `scripts/mc_rcl1468_1_ratio_bound.py` at 885151bd, committed alone after the pre-registration and run once as
committed (`research/cl1468/gate_run_ratio_bound_2026-12-22.txt`, record
`artifacts/mc_rcl1468_1_ratio_bound/run_2026-12-22.json`). 8 trials of 10 ABBA pairs, about 305 s each; nothing deferred;
every CONTEND arm published.

| Trial | Kind | Lower bound | Geometric mean | Single pairs below 10 | CPU busy |
|---|---|---|---|---|---|
| 1 | twin | **10.18** | 12.06 | 1 of 10 | 0.437 |
| 2 | plant | 3.19 | 3.83 | 10 | 0.490 |
| 3 | plant | 1.32 | 1.52 | 10 | 0.689 |
| 4 | twin | **5.93** | 6.87 | 10 | 0.506 |
| 5 | twin | **7.02** | 7.39 | 10 | 0.461 |
| 6 | plant | 1.76 | 2.29 | 10 | 0.660 |
| 7 | plant | 1.72 | 2.17 | 10 | 0.542 |
| 8 | twin | **7.39** | 8.48 | 8 of 10 | 0.448 |

**Verdict, by the rule fixed at 8ac17dba: (ii) FAILS.** Not VOID, and the plant held (4 of 4 below 10), but only 1 of 4
twin trials read a bound of at least 10. **Option (ii) is not built.**

**The finding.** The twin's LEVEL moved within the hour: geometric mean 12.1 in trial 1, then 6.9, 7.4 and 8.5, with 10
of 10 single pairs below 10 in two trials. An interval over ten pairs cures scatter around a level (the bootstrap of
section 7 holds for that), but it cannot cure a level that moves from trial to trial; it reads a moved level as faithfully
as one pair does. CPU busy share sat between 0.44 and 0.51 in every twin trial, the high and the low alike, so CPU does not
separate them, as rounds 1-3 found. Section 1.2's 6.71 and these 5.9-7.4 bounds are the same phenomenon. On the machine
as found today, J5 at 10x reads RED in either form.

**What the run could not measure (R4 clause (c): a missing measurement, not a bound).** The pre-registered disk busy
reading read 0.0 in every trial: on this machine psutil's `disk_io_counters` read and write times barely move (1 ms over
3 s of activity, checked by hand before the run), so the counter is dead and the disk hypothesis of section 5 is neither
supported nor refuted by this round. What else ran: this session's own `mc_cl409_g4_intraday.py` run (CL-1470's proof)
for the whole of the gate's run, and other sessions' work; neither is a controlled load.

**The prediction, checked.** The plant held, as predicted. **Wrong:** I predicted the twin would hold in at least 3 of 4;
it held in 1. **Also not as designed:** the plant was meant to halve the SHARED arm's rate and so read about 6x; it read
1.5-3.8x, because each slowed publish also holds the pair lock while it sleeps, which stalls the readers' contention as
well. The plant is stronger than registered, so it shows the form can see a large shift; it does not show it sees one of
0.5.

**What goes back to Hussain (a finding, no option recommended here):** neither the CPU-quiet forms nor the ratio
interval can make J5's 10x read green on this machine as it runs, because the level moves with load that CPU does not
measure and the disk counter here cannot. The routes left are the ones already named: (i) disk-quiet, which needs a
working disk-load reading first (the Windows performance counter `PhysicalDisk % Disk Time`, not psutil, is the
candidate; untested), or keeping J5 RED with its record, as now (CL-469's bar stands). CL-1468 stays OPEN.

**Simulation leg:** scripts/mc_rcl1468_1_ratio_bound.py

**Agreement:** the bootstrap (section 7) and the plant agree that ten pairs see a large shift every time. The twin and
the bootstrap DISAGREE: the bootstrap drew from rounds 1-3, whose level sat near 12.8; today's twin level moved to 6.9-8.5
within an hour. The disagreement is the finding: the noise J5 suffers on this machine is a moving level, not scatter.
