# R-CL1540 — should a close's red-cause localisation have a wall-time budget? (F360 / CL-1540, carrier of CL-878's remaining work; session A13, 2026-12-23)

**Four-step: step 4 of 4**

The question. CL-878's build (addendum 1353, session A13) timed localisation, memoised selection and added turn hints. It left this for Hussain: *"PROPOSED to Hussain through amos-assistant, not built: a wall-time budget on a close's localisation. Beyond a set time, no new red is started and the rest read 'not located: over the time budget'."* Its LEFTOVERS: *"a new number gating CL-611's re-run is Hussain's to set"*, waiting on *"a week of phase lines"*. Those lines now exist: five weeks of them.

## 1. Step 1 — each option broken ALONE on our stores

Measured on the live store, 2026-12-23, read-only. Derived from data: every `data/governance/close_runs/*run*.txt` dated 2026-11-19 or later, their `red cause: <node> finished in N s, P probe(s): VERDICT` lines (CL-878's own timing). The script is `research/data/R-CL1540/localisation_time.py` and its output `research/data/R-CL1540/localisation_time_2026-12-23.txt`.

- **The cost.** 70 closes localised 230 reds.
  - Per red: median 361 s, p90 7,476 s, max 16,611 s.
  - Per close: median 6,904 s (1.9 h), p90 11,083 s, max 17,513 s.
- **What it buys.** Verdicts: ENV 150, UNKNOWN 65, PEER 15. **No red was located to its own cluster on this record.** The 65 UNKNOWN reds took 149,088 s, **29.7% of all localisation time, for no attribution**.
- **Where the time goes. It is not bisection.**
  - The 60 reds over an hour have a median of **2 probes**: 25 had 2 probes, 24 had 1. Their median is **3,964 s a probe**, against 71 s a probe for the 170 reds under an hour.
  - The long tail is single probes that each run about an hour, not many probes.
  - Each probe already runs under `test_deadline`'s per-test limit (`adaptive_apex/governance/handoff_check.py` `run_pytest`, F140), so a single hung test is cut. **Where an hour inside one probe goes is NOT located**: the worktree, the vault copy, collection or contention for the machine are all candidates. R4 clause (b): silence is not an explanation.

- **O1, no budget (today).**
  - BREAKS: a close spends a median of 1.9 h localising, and 30% of that time ends UNKNOWN. The close slot is held throughout (CL-878's row).

- **O2, a wall-time budget on the whole localisation (the proposal).**
  - BREAKS:
    - **(a) a new number in a decision path** (it decides labels), so it is Hussain's (step 6).
    - **(b) it cuts the wrong thing.** The long reds are one or two hour-long probes, so a budget stops the NEXT red, not the slow probe, and a red already running past it still runs to the end.
    - (c) A red not started reads "not located", which is the same information UNKNOWN gives today, so the label loss is small. The time saved depends on red ORDER.
  - (b) is the load-bearing break.

- **O3, a wall-time bound per PROBE.**
  - Its target is where the time measurably is.
  - BREAKS: also a new number. A probe cut short reads UNKNOWN or ENV, which is honest (CL-878's classes). A real slow test that legitimately takes an hour would never be localised, but the record shows none located that way anyway.

- **O4, locate where a probe's hour goes before setting any number** (engineering, no number).
  - BREAKS: it defers the saving. But step 1 says the gap may be misidentified: the proposal targets localisation length, while the record points to individual probe cost (R3: "where a build does not move the verdict, that is the finding").

Steps 2 to 4 follow in their own commits. **Step 3 must come in its own commit, before the step-4 pre-registration**, the ordering slip CL-1535 made.

## 2. Step 2 — sources, quoted from full text

Read in full in this session by a read-only research leg (2026-12-23; rule 1833). "A, unreplicated" means peer-reviewed at one site and not independently replicated. The R1/V1 refetch runs before this note is presented. Store checked first: `research/R-CL878-close-localisation-cost.md` cites Henderson et al. 2023 and Najafi et al. 2019 without quotes; both are re-read or listed below.

| Grade | Source | Verbatim, scope | Bears on |
|---|---|---|---|
| A | (unreplicated) Henderson, Dorward, Nickell, Johnston and Kondareddy, "Flake Aware Culprit Finding", ICST 2023 (Google), https://hackthology.com/flake-aware-culprit-finding.html | "when using k-reruns to deflake the search accuracy plateaus while build cost continues to increase linearly" and a flake cause, "resource exhaustion due to a noisy neighbor resulting in a test exceeding its time limit". 13,600 breakages; cost counted in executions, not wall time | More probes buy little accuracy (O2, O3). A time limit is itself named as a cause of flakes |
| A | (unreplicated) Henderson, Kondareddy, Azad and Nickell, "SafeRevert", ICST 2024 (Google), https://hackthology.com/saferevert-when-can-breaking-changes-be-automatically-reverted.html | "All tests on TAP are required to run in under 15 minutes and exceeding that limit is considered a test failure." A policy, not a measurement | A per-run bound exists in production (O3's form), but there a timeout reads as a FAILURE. Here it would have to read UNKNOWN or ENV, never red |
| A | (unreplicated) Berndt, Baltes and Bach, "Taming Timeout Flakiness: An Empirical Study of SAP HANA", ICSE-SEIP 2024, https://arxiv.org/html/2402.05223. **ARGUES THE OTHER WAY** | "Test timeouts account for 70% of flaky test failures." and "tight timeout values that are too close to the average test execution time may cause timeout flakiness". SAP HANA system tests, not bisection probes | Against a tight O3: a bound near typical runtime manufactures false failures. A loose bound wastes compute |
| A | (workshop preprint, unreplicated) Berndt, Bach and Baltes, "Flaky Tests in a Large Industrial Database Management System", FTW 2026, arXiv 2602.03556v1 (workshop preprint) | "sharp drop after the architectural change towards a global timeout value". Issue reports, not runtime | For a coarse global bound over per-test bounds set near typical runtime |
| A | (unreplicated; simulation) Fallahzadeh, Bavand and Rigby, "Accelerating Continuous Integration with Parallel Batch Testing", ESEC/FSE 2023, https://ar5iv.labs.arxiv.org/html/2308.13129 | "The total executions range from 2log(n) to 2n+1 when all batch changes are culprits." Simulated; no timeouts | Cost scales with the number of culprits, not with one probe's tail |
| spec | git-bisect documentation, https://git-scm.com/docs/git-bisect (the tool's own spec; the git project sells nothing) | "if you skip a commit adjacent to the one you are looking for, Git will be unable to tell exactly which of those commits was the first bad one." | A bounded probe with no verdict widens the culprit range. A timed-out probe must read skip or UNKNOWN, never bad |

**No source measures the per-probe wall-time tail in bisection**, our 70 s median against single probes of about an hour. O4's question has no external answer (grade E: worth measuring on our own record).

NOT USED (full text not readable this session): Lampel et al., "When Life Gives You Oranges", ESEC/FSE 2021 (Mozilla; PDF undecodable); Lam et al., ICSE 2020 (undecodable; cited only second-hand through Berndt et al.); Ziftci and Reardon, "Who Broke the Build?", ICSE-SEIP 2017 (not fetched); Najafi, Rigby and Shang, FSE 2019 (not re-fetched); the Henderson PDFs (the HTML versions were used).

## 3. Step 3 — options refined, and the recommendation

**Recommendation: O4 first, with no new number now. Locate where an hour-long probe's time goes, on the record, before any budget is set. Neither O2 nor O3 is built until that reading exists.**

Reasons:
- **O2 is mis-aimed.** The long tail is one or two hour-long probes per red (step 1), so a budget on the whole localisation stops the NEXT red, not the slow probe. The time it saves depends on red order. A red not started reads the same as UNKNOWN today, which costs no information, but it also saves little where a single probe is the cost.
- **O3 is aimed right, but a number set now would be set blind.** The sources say a bound near typical runtime MANUFACTURES failures (Berndt et al.: timeouts are 70% of flaky failures; Henderson et al. name a time limit as a cause of flakes). Our record has no measured distribution of where an hour goes: worktree, vault copy, collection, the test or contention. R1 requires the basis of a number at the moment it is proposed, and none exists yet.
- **O4 is the gap as measured (R3).** The proposal named the gap as "localisation is long". The record says "single probes are long, for an unlocated reason". Building O2 on the first reading would be building the check, not the gap.

Refinements:
1. **The ruling asked of Hussain is narrow:** decline the whole-localisation budget (O2) as mis-aimed by the record; no number is asked now.
2. **Engineering's O4 is a measurement, not a build of a gate:** time each probe's phases (worktree made, vault copy, pytest start, the node itself) on the existing `Cause.seconds` path, for one week of closes. If one phase dominates, the fix is to THAT phase, for example a worktree pool. If the node itself dominates, a per-probe bound becomes a numbered proposal with its basis, read as UNKNOWN or ENV and never red (git-bisect's spec; SafeRevert's reading as failure is the case to avoid).
3. **Whatever bound comes later, a timed-out probe never reads RED** (step 2, the git-bisect skip semantics).

## 4. Step 4 — pre-registration (committed before any gate code)

The gate is `scripts/mc_cl1540_budget_replay.py`, committed ALONE after this section and before its results. It replays O2 (a whole-localisation budget B) over the record's reds, in each close's own log order (`data/governance/close_runs/*run*.txt` since 2026-11-19, the per-red `finished in N s` lines), and changes nothing. It tests step 3's load-bearing claim: that O2 saves little, because the time is inside single running reds.

- **For each budget B in {1800, 3600, 7200} s** (candidate values only, never adopted here), O2 lets a red start while the close's cumulative localisation is under B. A red started under B runs to its end, as today; a red not started reads "not located".
- **K1 (O2's saving):** total seconds O2 removes (reds not started), as a share of all localisation seconds beyond B.
- **K2 (the unsaveable share):** seconds beyond B spent inside reds ALREADY RUNNING when B was crossed, as a share of all seconds beyond B. **Step 3's claim holds when K2 exceeds 0.5 at B = 3600.**
- **K3 (information lost):** reds O2 would not start, by today's verdict. Reds that read ENV or UNKNOWN cost no attribution; any that read PEER cost one.
- **P1 (plant):** a synthetic close of one 4-hour red then three 60 s reds: at B = 3600, K2 = 1.0 (only the 180 s of the three short reds is saveable, and they start after B is crossed). The gate must read this case as unsaveable.
- **T1 (twin):** a synthetic close of forty 300 s reds: at B = 3600, K2 is at most 300 / 8,400 (the one red running at the crossing), and nearly all the excess is saveable.
- **Seeds:** the replay is deterministic. A bootstrap over closes reports K2 at B = 3600 with a 95% interval on fixed seeds 1540 and 15401 and one fresh `--seed`, and decides nothing.
- **Materiality:** if K2 at B = 3600 is at most 0.5, step 3's "mis-aimed" reading fails and O2 returns as a live option at step 3.

## 5. Results (gate c7323cef, pre-registration 3d7ba96c)

**Simulation leg:** scripts/mc_cl1540_budget_replay.py

`py -3.14 scripts/mc_cl1540_budget_replay.py --seed 23122035` gave **VERDICT GREEN**. Record: `artifacts/mc_cl1540_budget_replay/run_2026-12-23.json`. Derived from data: the record's reds in each close's own log order, since 2026-11-19.

**Deviation, disclosed:** the pre-registration said P1's K2 is 1.0, but its own text makes the three short reds (180 s) saveable, so the exact value is 10,800 / 10,980 = 0.984. The gate checks the exact value.

| Budget B | Seconds beyond B | K1, saved by O2 | K2, unsaveable (inside a running red) | K3, reds not started (ENV / UNKNOWN / PEER) |
|---|---|---|---|---|
| 1,800 s | 376,606 | 13.6% | 86.4% | 99 / 48 / 10 |
| 3,600 s | 254,220 | 17.3% | **82.7%** | 87 / 43 / 8 |
| 7,200 s | 76,489 | 21.8% | 78.2% | 42 / 21 / 2 |

- **P1** reads 0.984 (exact). **T1** reads 0.0.
- **K2 at B = 3,600 is 0.827, above 0.5, so step 3's claim holds:** 95% interval 0.778 to 0.866 on every seed.
- **K3:** at one hour, O2 would leave 8 reds unstarted that today read PEER. Those are the only verdicts that name a cause, so O2 also loses real attribution.

**What the results add.** A whole-localisation budget saves 14 to 22% of the time beyond it, at any budget tried, and costs up to 10 PEER attributions. Four-fifths of the excess is inside single reds already running. The recommendation stands: O4 first (time each probe's phases for a week), and no number now.

**Agreement:** the three legs agree that the long tail is single slow probes, not long bisections. The code: CL-878's per-red timing. The record: median 3,964 s a probe on the long reds, and K2 of 0.83. The research: reruns plateau, and timeouts set near typical runtime manufacture failures. They DISAGREE on the remedy's form: the literature's per-test bounds (Google's 15 minutes, read as failure) against our need for a bound that reads UNKNOWN. That is settled by step 3's refinement 3. No source measures the per-probe tail, so O4 is our own measurement to make.

**READY state:** read by `tools/ask_readiness.py` on this note at its results commit.
