# R-CL1015-1 — how a close should use an earlier close's located turn (a hint), four steps (F233 / CL-1015)

Session A5, worktree wt-A5, 2026-12-02. Companion to `research/R-CL987-CL1015-turn-persistence.md` (the build note:
route, graded research, the pre-registered gate `scripts/mc_cl1015_hint_persistence.py` and its four runs). This note
carries the ruling's four steps, each committed on its own, because the build note is not an ask.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 The claim and its route (R4)

FILE `adaptive_apex/governance/red_cause.py`, QUOTE (`find_turn`, the hinted branch at HEAD):
`if probe(hint - 1) is False and probe(hint) is True and probe(hint - 1) is False and probe(hint) is True:
return {"turn": hint, "probes": probes, "hinted": True}`. Nothing between the hint and the head is probed. Answered at
step 2 (the code's own text) and step 5 (the store): `close_runs/F122-20261118T185344Z-264-run1.txt` re-proved state 792
(vault a2502085, 2026-11-18) for an I30 red written 2026-11-29..12-01, with probes `1699:red, 1699:unlinked red,
0:green, 791:green, 792:red, 791:green, 792:red`. The row's evidence: its peer drafts were dropped by the assistant's
word. The settled record: CL-878 built the hint (A13, f22b377e, addendum 1353) with NO ruling on its acceptance rule;
"A localisation time budget is proposed to Hussain, not built" is the only ruling CL-878 raised.

### 1.1 What the stores show before any option is weighed

Derived from data: `research/measure_rcl1015_1_options.py` over the close record's 11 hinted causes, counting the
probes after the head and layout probes each option would spend, **on the best case for every option** (monotone above
the hint, which the record cannot refute because the hinted path probed nothing there):

| | B (no hint) | T (today) | S (narrowed) | G (gallop) |
|---|---|---|---|---|
| probes over the 11 causes | 149 | 55 | 140 | 151 |
| per cause | 12 to 14 | 5 | 9 to 14 | 10 to 15 |

A probe costs about 35 s of checkout and vault copy plus the node, 2 s to 285 s measured (CL-878's note, "Measured").
T's saving over B on the record is 94 probes: roughly 55 min at the cheapest node and over 7 h at the dearest, across
11 reds and about 2 weeks of closes. Of the 11, **2 are known wrong** (F122's two nodes); the other 9 are unknown,
because nothing above their hints was probed. The hint for state 792 was re-used on 3 closes (F48 -205, F150 -207,
F122 -264).

### 1.2 The options, each broken alone

**(T) keep today's hint.**
- Keeps CL-878's saving: 94 probes on the record.
- Broken by F122: the old turn was named for a new red, and peer drafts named the wrong commit and session. The gate:
  wrong in 100% of red-green-red worlds at flake 0 (run 1, every n).
- Variant (T') keeps T but states the limit: the cause's evidence says "pair re-proved only", and the peer draft
  holds rather than names. This does not stop the wrong commit being named in the cause line.

**(S) the hint narrows bisection to (hint-1, n].**
- Measured cost: 140 probes on the record, a saving of 9 over B (6%). CL-878's saving is almost all gone.
- Correctness, gate run 1: 43 to 56% wrong on re-turn worlds. That is bisection's own single-turn premise, better
  than B's 63 to 73% and far better than T's 100%.
- Breaks CL-878's pinned checks: 3 of 17 tests in its test file, and its gate's H2 and H4.

**(G) T, then gallop back from the head.**
- Measured cost: 151 probes on the record, MORE than B.
- Correctness: 6 to 26% wrong on re-turns, the best of all arms. Fails C3 on its worst case under flake (28 probes
  against a bound of 21).

**(B) drop the hint.**
- 149 probes on the record. Correctness as plain bisection: 63 to 73% wrong on re-turns, better than T.
- Undoes CL-878's mechanism and its saving entirely. No new code.

### 1.3 What step 1 leaves for steps 2 and 3

- **Q1 for step 2:** what do the sources say about trusting a prior culprit across RUNS (not within one search), and
  about how long such a prior stays valid? Leg 1 of the build note found no source that measures non-monotone
  histories, and FACF's priors are not earlier turns.
- **A candidate for step 3, not yet broken:** (R) a RECORD check that costs no probe. The close outputs cannot serve
  it: they name a node only when it is red (the 12 closes that mention F122's node all read it red). The suite's own
  store can. `data/governance/test_durations.jsonl` (`test_durations.RECORD_REL`, 7,614 runs) records each run's
  commit, files, `whole_files`, `clean` and `failed`, so a run that ran the node's whole file on a clean tree without
  failing it read the node GREEN.
- **Measured** (`research/measure_rcl1015_1_record_greens.py`, F122's node
  `test_the_written_column_matches_what_the_register_implies`, from 2026-11-18):

  | | 11-19 | 11-20 | 11-23 | 11-24 | 11-26 | 11-27 | 11-30 | 12-01 |
  |---|---|---|---|---|---|---|---|---|
  | GREEN | 0 | 3 | 1 | 1 | 3 | 1 | 1 | 4 |
  | RED | 4 | 5 | 0 | 0 | 0 | 0 | 0 | 1 |

  That is exactly the history the CL-1015 row reconstructs: red until the 11-20 regeneration, green for 11 days, red
  again on 12-01. A rule "drop the hint if the record shows the node GREEN after the hint's time" would have refused
  the 792 hint on F122 at no probe cost.
- What step 3 must break in (R):
  - the row carries the CODE commit only, not the vault commit the node read, so a green is dated, not placed on the
    merged timeline;
  - a green in a dirty or partial run is excluded (`clean`, `whole_files`);
  - a load flake's false GREEN is possible, but cannot name a wrong commit: it only sends the search to S or B.
- **The cost-against-correctness trade is the ruling.** None of T, S, G or B is both cheaper than B and safe on
  re-turns.

**Four-step: step 2 of 4**

## 2. Step 2 — the sources, fetched and quoted in full text

Research leg, 2026-12-02, on Q1: re-using a culprit located by an EARLIER run, how long it stays valid, and dropping
it when the test's stored history shows passes after it. The build note's legs (Henderson 2023, Saha and Gligoric 2017,
Najafi 2019, Couder 2009; Haben 2023, Gruber 2021, Lam 2020) are not repeated here. **Replication** is not met for any
source below: each is single-site, so none is a full A on addendum 411's scale.

### 2.1 What a located culprit is: one last-pass to first-fail range

**(S1) Ziftci and Reardon, *Who Broke the Build?*, ICSE-SEIP 2017 (Google), full text, A- (peer-reviewed, not
replicated).**
- Quote (Sec. II, Fig. 2): *"CLG denotes the version of HEAD when tests were passing. CLR denotes the version of HEAD
  when tests are failing. ... Any CL submitted within (CLG, CLR] can be the CL that caused the tests to fail, called
  the culprit CL."*
- A culprit is defined only inside one green-to-red window. A red after a later green is a new window. Nothing in the
  paper reuses a culprit across windows.

**(S2) Henderson, Kondareddy, Azad and Nickell, *SafeRevert* (Google), full text, A- (peer review stated; venue
unconfirmed in the fetched text).**
- Quote (Sec. II-B): *"culprit finding is performed on a test t when it has an observed failure at some version β when
  it was previously passing at a prior version α. The range (α, β] is referred to as the search-range and the key
  {t × (α, β]} is the search-key."*
- A located culprit belongs to its search-key. A red after a later pass has a new α, so a new key.

**(S6) Chromium Findit docs, B (the team's own description of its own tool, unmeasured, selling nothing).**
- Quotes: *"The regression range is narrowed down to the first red build since last known green"*; *"In a series of
  red builds, the culprit was likely introduced in the earliest one."*
- Re-use is scoped to one unbroken red series; a green ends it.

### 2.2 Dropping a culprit on stored passes, with no new runs

**(S4) LUCI Bisection (Chromium), source code, B (the vendor's own open-source tool, code not measurement; read at
refs/heads/main, a moving ref).**
- Quote (doc comment, `lucianalysis/client.go`): *"TestIsUnexpectedConsistently queries LUCI Analysis to see if a
  test is still unexpected deterministically since a commit position."* and *"This is to be called before we take a
  culprit action, in case a test status has changed."*
- Quote (SQL, `ReadTestFailures`): *"-- The passing tail is allowed to be slightly non-deterministic, with failure rate
  less than 0.5%."*
- **The one primary source that does exactly candidate (R):** stored verdicts after the culprit, no new runs, checked
  before acting. Note that it tests a SEGMENT with a failure-rate tolerance, not a single pass.
- Its windows (7 days, 24 hours, 3 days) are its own choices and give no figure for us.

### 2.3 The other way

**(S3) Memon et al., *Taming Google-Scale Continuous Testing*, ICSE-SEIP 2017, full text, A- (the authors: "supported by
our preliminary data but not yet fully tested").**
- Table II: of 115,160 targets that both passed and failed, 46,694 (about 41%) were flakes.
- Quote (Sec. I): *"we could not rely on regression test selection heuristics such as 'rerun tests that failed
  recently' [14] [15] as we would end up mostly re-running flaky tests"*.
- One recorded pass after a fail is often a flake, not a fix: a single green is weak evidence.

**(S9) An et al., *Just-in-Time Flaky Test Detection via Abstracted Failure Symptom Matching* (SAP HANA), arXiv
2310.06298, full text, B (a preprint; SAP sells HANA, though the paper is not marketing).**
- Quote (Abstract): *"we can identify recurring flaky failures, without rerunning the tests, by matching the failure
  symptoms to those of historical flaky runs."* Precision at least 0.958; about 62% of rerun time saved.
- Re-using a stored prior diagnosis without new runs paid off there. But it reuses flakiness labels, not culprit
  commits, and its section 5.3 relies on a later stage to catch errors: *"any false positives can be rectified through
  reruns in the post-submit testing."*

**(S7, S8) Mozilla's Treeherder docs (B) and bug 1301795 (C, one incident).**
- Quote (S7): *"It is easy to assume if there is a bug that the failure is an intermittent."*
- S8, titled *"Autoclassify calls 100% occurring failures on a push intermittent if it has ever seen a push where they
  were intermittent"*, records a reused earlier diagnosis for a later, differently caused red: our failure mode,
  in another tool.

### 2.4 What the sources do to the options of section 1.2

- **T is against every culprit-finding source.** S1, S2 and S6 define a culprit inside one last-pass to first-fail
  range; no source reuses one across an intervening green. S8 is a recorded failure of the same kind.
- **(R) has one primary precedent, S4**, and S4's form matters. It reads a passing segment with a failure-rate
  tolerance, not a single pass, because one pass is often a flake (S3: about 41%).
- **No source gives a validity period** for a located culprit. Any time bound would be a new number, and R1 would
  need its basis.
- **The cost argument (Najafi 2019; S9) survives only where errors are caught downstream.** In our close, a wrong
  culprit becomes a peer fault draft (F122 -264's), and nothing downstream re-checks it.
- No source measures how often an old culprit is wrongly re-blamed after a fix and re-break. Unsourced: nothing
  found measures it.

**Four-step: step 3 of 4**

## 3. Step 3 — the options refined from the sources, each broken again on our stores, and the recommendation

### 3.1 The refined option the sources point to

**(R) a stored-record check before the hint is tried.**
- Read the suite's own record (`test_durations.RECORD_REL`) for the node from the hint commit's time up to this close.
- If any clean, whole-file run read the node GREEN in that span, the hint is STALE and is not tried. The search falls
  back to S, bisection over the states after the hint. Otherwise today's hint stands (T).
- If the record is unreadable, today's hint stands, as now.
- Its basis: S1, S2 and S6 (a culprit belongs to one last-pass to first-fail range) and S4 (stored verdicts after
  the culprit, checked before acting).

### 3.2 R broken on the store (`research/measure_rcl1015_1_record_check.py`, the 11 hinted causes)

| close | node | span | GREEN after the hint | R |
|---|---|---|---|---|
| F122 -264 | written_column | 12.7 d | 10 runs, 6 days | DROPS the hint (the known re-turn) |
| F122 -264 | done_ness | 12.7 d | 11 runs, 6 days | DROPS (the known re-turn) |
| F45 -204 | status_column | 2.3 d | 7 runs, 2 days | DROPS |
| the other 8 | | 0.7 to 1.9 d | 0 | KEEPS today's hint |

- **Cost on the record:** about 80 probes (8 × 5, plus S's 14, 14 and 12 on the three dropped) against T's 55,
  S's 140, G's 151 and B's 149.
- **CL-878's checks stay green:** they pass no record, so T runs exactly as today. No S1 conflict, and no pinned check
  of another build is changed.
- **Correctness:** the two causes known to be wrong (F122) are dropped. F45's drop is unverified (its hint may have
  been right; the drop then costs 7 probes, never a wrong commit).

**Breaks, each stated:**
- **A single GREEN is weak evidence of a fix** (S3: about 41% of pass-and-fail targets were flakes). Here the
  asymmetry decides it. A false GREEN drops a right hint and costs probes, never a wrong commit, because S still
  finds the turn. So the rule takes ANY green (k = 1, chosen a priori on that asymmetry), not S4's segment with a
  tolerance. S4 guards an ACTION (a revert); this guards only a shortcut.
- **The record is dated, not placed.** A row carries the code commit only, and these register tests read the LIVE
  vault working copy, so a green says the node passed at that time on whatever vault was there. A green in a worktree
  whose base predates the hint commit would also be counted. Each of these can only drop a hint, never name a
  commit.
- **A hint with no runs since it** (F58: 0.7 days, 1 red run) is kept, as today. R cannot see a re-turn the suite
  never ran; that limit is stated, not closed.

### 3.3 S, G, B and T against R

- **T** stays only where the record shows no green. Everywhere else it is the F122 failure.
- **S alone** gives back CL-878's saving on every hint (140 against R's about 80). Under R it is the fallback only.
- **G** costs more than plain bisection (151) and fails C3 under flake.
- **B** throws the saving away (149).

### 3.4 Recommendation

**R, with S as its fallback,** built PROVISIONAL (ledger 0766b79b) as R-CL1015-1's recommendation. The only new number
is k = 1 GREEN, chosen a priori on the asymmetry above. Arm S's patches (`research/R-CL1015-S-arm-*.patch`) become R's
fallback branch rather than its whole rule. Step 4 pre-registers a gate extending `scripts/mc_cl1015_hint_persistence.py`'s
worlds with a sampled record (runs per day, a false-GREEN rate), before any code.

**Four-step: step 4 of 4**

## 4. Step 4a — pre-registration (committed before the gate script exists)

**Simulation leg:** scripts/mc_rcl1015_1_record_check.py

**Worlds.** The worlds are those of `scripts/mc_cl1015_hint_persistence.py`, at n = 200, 600 and 1200 and flake 0 and
0.10:
- W1: one turn; the hint is CORRECT, WRONG or NEAR.
- W2: a re-turn; the hint is the old turn.
- W2R: a recent re-turn.

Each world gains a RECORD. Every state after the hint is observed by one suite run with probability q. An observed
state reads GREEN if it is green. A red state reads GREEN with probability fg (a false green).
- **q ∈ {0, 0.016, 0.05}.** 0.016 is derived from data: F122's node had 24 clean whole-file runs over 12.7 days of a
  1,699-state window, so about 0.016 runs per state. 0.05 is a busier node. 0 is no record.
- **fg ∈ {0, 0.02}**, chosen a priori at the gates' flake level.

**Arms.**
- B, T and S, as in the earlier gate.
- **R**: when the record shows any GREEN after the hint, run S; otherwise run T.
- **SHIP**, after the build only: the shipped `find_turn` given the record's stale flag, which must equal R.

**Criteria (pre-registered; 2,000 worlds per cell).**
- **D1, the plant:** T's wrong rate on W2 at flake 0 is 1.0 at every n.
- **D2, R fixes CL-1015 where the record can see:**
  - At q = 0.05, R's wrong rate on W2 and on W2R is at most S's + 2 combined SE + 0.005, in every (n, flake, fg).
  - At q = 0.016, R's wrong rate on W2R is at most 0.5 × T's at flake 0, at every n.
- **D3, R never names a wrong commit more often than plain bisection:** on every W1 cell (all q, fg, hint kinds), R's
  wrong rate is at most B's + 2 combined SE + 0.005.
- **D4, R keeps CL-878's saving where the record is silent:**
  - At q = 0 and fg = 0, R's returns and probe counts equal T's on every world (identity).
  - On W1 CORRECT at fg = 0, every q and flake 0, R's mean probes are at most 0.6 × B's at n ≥ 200.
- **D5 (shipped leg, after the build):** SHIP equals R on every world of every cell.
- Seeds 1015 and 10151, then the run day as YYYYMMDD, run once.
- **Materiality:** D2's 0.5 × T bar is the least improvement worth a new branch; a smaller gain would not pay for
  reading the record. Each D's failure is a finding, written whichever way it goes.
- **Not missed:** the scenarios the sources covered:
  - a flake read as a fix (fg; S3);
  - a culprit reused across a later green (W2, W2R; S1, S2);
  - an unobserved re-turn (q = 0; the stated limit).

## 5. Step 4c — results, against the pre-registration at 22832726

**Every run counted.** One smoke run (10 worlds, seed 1, unscored) before bdbcf511. Then:
- Run 1, seeds 1015 and 10151 (`artifacts/mc_rcl1015_1_record_check/run1_fixed_seeds.json`).
- Run 2, fresh seed 20261202 (`run2_fresh_seed_20261202.json`).

**Verdict: RED** on every seed. Nothing in the gate or the criteria was changed after seeing it.

| | seed 1015 | seed 10151 | seed 20261202 |
|---|---|---|---|
| D1 the plant | PASS | PASS | PASS |
| D2 R fixes where the record sees | FAIL | FAIL | FAIL |
| D3 R never worse than bisection on W1 | FAIL | FAIL | PASS |
| D4 identity with T, CL-878's saving kept | PASS | PASS | PASS |

**Readings, seed 1015, flake 0, fg 0** (wrong turn rate):

| n, q | W2: T / S / R | W2R: T / S / R | W1 CORRECT probes: R / B |
|---|---|---|---|
| 200, 0.016 | 1.0 / 0.56 / 0.82 | 1.0 / 0.42 / 0.67 | 6.0 / 11.7 |
| 600, 0.016 | 1.0 / 0.57 / 0.71 | 1.0 / 0.44 / 0.51 | 6.0 / 13.3 |
| 1200, 0.016 | 1.0 / 0.54 / 0.62 | 1.0 / 0.41 / 0.45 | 6.0 / 14.3 |
| 1200, 0.05 | 1.0 / 0.57 / 0.59 | 1.0 / 0.43 / 0.44 | 6.0 / 14.3 |

### What the results say

- **D2 FAILS: R does not reach S.**
  - It cuts the wrong-blame rate on re-turns from today's 1.0 to between 0.44 and 0.82.
  - It reaches S only where the record is busy and the window long (n = 1200, q = 0.05).
  - On short windows the record misses short green spells, and R keeps the stale hint.
  - D2b's bar (at most half of T on W2R at q = 0.016) fails at n = 200 and 600 and passes at 1200.
- **D3's failures are not R's.** They fall only in q = 0 cells, where R equals T by D4's identity (seed 1015: n = 1200, flake 0.10, W1 WRONG). They are TODAY's hint naming a wrong commit slightly more often than bisection under flake on a wrong hint. That is a CL-878 finding, recorded here, outside this row.
- **D4 PASSES:** R is T exactly when the record is silent, and costs 6 to 9 probes on a correct hint against bisection's 11.7 to 14.3. CL-878's saving survives.
- **Scenario coverage:**
  - The unobserved re-turn (q = 0) is the stated limit: there R = T.
  - The flake read as a fix (fg = 0.02) costs probes (up to 9.1 against 6.0 on a correct hint) and moves no wrong rate up.

### The recommendation, as the results leave it

The pre-registered test of R FAILED, so R is **not** offered as a fix that reaches S. What the results support is a
choice between two honest options. Neither dominates:

- **R** strictly improves on today in every cell; it never names a wrong commit more often than T or B. It keeps
  CL-878's saving and its pinned checks, but leaves about half the re-turn blame in place on short or quiet windows.
- **S** reaches the correctness ceiling of bisection on every window, but gives back CL-878's saving (140 against
  about 80 probes on the record) and turns red CL-878's pinned checks.

**Recommended: R, built PROVISIONAL now** (it breaks nothing, and the live act is only the close's labels), **with the
choice of S raised to Hussain as R-CL1015-1.** The cost of a probe against a wrong blame is his trade.

**Agreement:** all three legs agree that today's hint is wrong on a red-green-red history: the code probes nothing
after it, the sources define a culprit inside one green range, and the store (test_durations) shows F122's 11 green
days. They DISAGREE on the remedy. The sources (S4) support a record check; the gate shows that our record is too
sparse for it to match a probe-based search (D2 FAILS). Resolved toward the measurement: the record check is adopted
only as the cheap improvement, and the probe-based remedy stays a ruling.

*(Appended 2026-12-02, same session, wording only:)* the gate these results score is scripts/mc_rcl1015_1_record_check.py,
committed alone at bdbcf511 after the pre-registration 22832726. The earlier gate step 4a names is the source of the
worlds, not the gate under test.
