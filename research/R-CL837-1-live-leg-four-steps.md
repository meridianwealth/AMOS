# R-CL837-1 — which live-state tests a builder runs before landing, and what a red there does

F234-LIVE-LANE-UNCHECKED, row CL-837. Session A12, worktree wt-A12,
2026-11-20. Four steps, one commit each. amos-assistant, 2026-11-20 ~14:45Z,
on Hussain's word (ledger 6d451fde): R-CL837-1 stays in force as built but was
sent back for not running the four steps; run them in a new note.

## The question

R-CL837-1 is the PROVISIONAL self-resolved at the F234 build (3e4ef7b5,
addendum 1387), carried in `FIX_DRILL.md`'s dated addition of 2026-11-20:
*"the focused run now also runs the live-state tests of its own set, and the
hand-off reports them as a second count."* The build's research is
`research/R-CL837-live-lane-before-landing.md` (the gap, the route, the replay
on d6118f40 and c4767934).

**The question for Hussain:** before a change lands, which of the live-state
tests (`tests/live_state_tests.json`) should its builder run, where, and what
should a red there do?

What is not in question: §28.F (a worktree carries no link onto the live
stores), CL-378 (the live-state tests are kept and run in their own lane), and
the nightly promotion's whole live lane, which stays under every option.

**Four-step: step 1 of 4**

## 1. Step 1 — each option broken alone on the stores

### The options

| | Option |
|---|---|
| A | As before CL-837: the hermetic lane deselects the live-state tests by name and nothing runs them before landing; the nightly promotion's live lane is the first reader. |
| B | As built (provisional R-CL837-1): `focused --run` and `select --run` run the live-state nodes of their OWN set in the sealed live lane on a snapshot of the tree; a second count; a red is read again at the unchanged commit and labelled; blocks nothing; `--no-live` declines and names every node. |
| C | Run the WHOLE live lane (every declared node) before every landing. |
| D | B, and a red labelled as this change's (or an INCOMPLETE lane) REFUSES the landing in `tools/safe_commit.py`. |
| E | No builder leg: the close runs the live-state nodes of the cluster's paths. |
| F | Fewer live-state tests: rewrite them onto fixtures so the hermetic lane runs them. |
| G | B, but the live leg reads the live-state nodes of the CLOSURE set of the change's paths, while the hermetic count stays the focused set. |

### The store, and the measurement

Measured on this tree and the live stores, read-only, 2026-11-20, wt-A12 at
de0c324a, by `research/measure_r_cl837_1_options.py` (derived from data). The
store is `data/governance/promotion_acts.jsonl`: every promotion_fail row
carries the sealed record of the commit it read, and
`record.sealed.lanes.live.failing` names each live-state node red that night.
Fifteen rows, 2026-10-29 to 2026-11-18. The run logs
(`data/governance/promotion_runs/`) add 2026-11-19 (1 red) and 2026-11-20
(0 red), counts only.

* **Episodes:** a node red on consecutive recorded nights. There are **18**.
  Six were already red on the first recorded night (left-censored: no window
  to read). Twelve have a window, in **three files**:
  * `tests/test_cost_coverage.py` (1 node), red 2026-11-17 to 2026-11-19,
    *"assert 50 == 18"*. A CODE red: d6118f40 registered 32 schedules
    (CL-823). Window 633 commits.
  * `tests/test_f132_t2_reads_and_journal.py` (10 nodes), red 2026-11-10 and
    11-11, *"AttributeError: module 't2_head' has no attribute
    '_await_fill'"*. A LANE red: 117b3378 (2026-11-09) declared these nodes
    in `tests/live_state_tests.json`, which put them into a lane where they
    failed; 50873ba9 (*"the F132 gate runs in either sealed lane"*) cleared
    it. Window 47 commits.
  * `tests/test_availability_verdict.py` (1 node), red 2026-11-06 only,
    *"json.decoder.JSONDecodeError: Expecting value: line 1 column 1"*. A
    STORE red: an empty store file, cleared the next night with no code
    change bearing on it. Window 249 commits.
* **Reach, by today's index applied to each window** (LIMIT: today's index
  and manifest; reach is not proof of cause):

  | Episode file | window commits | focused set holds it | closure set holds it | the commit that caused it, and is it reached |
  |---|---|---|---|---|
  | test_cost_coverage | 633 | 12 | 45 | d6118f40: focused YES |
  | test_f132_t2_reads_and_journal | 47 | 0 | 1 | 117b3378: closure only |
  | test_availability_verdict | 249 | 0 | 3 | none (a store) |

* **Repeat readings** (the same commit read on more than one night): 760a4ae2
  three nights, 694423ee three nights. **0 nodes differed** across the 4
  repeat pairs (183 to 184 nodes a reading, about 735 node-pair readings, a
  day apart).
* **Red nights per episode:** 1, 2 (x11), 6, 7, 14 (x4). The four 14-night
  episodes are left-censored, so their start is unknown.
* **Cost, measured today on this tree** (`live_lane_check.run`, sandbox off):
  * the whole live lane (67 files, 137 declared ids, 186 collected): GREEN,
    **360 s wall** (lane 246 s, the rest the snapshot and export);
  * a median closure-set leg (7563a569's paths: 7 files, 12 nodes): GREEN,
    **90 s wall** (lane 6.8 s);
  * the F234 note's one-file leg: 81 s. The export is a fixed ~80 s.
* **How often a set holds a live-state node** (last 300 commits): focused 33%
  (the F234 note), closure 50% (150 of 300 today; median 7 files, max 61).
* **Landings per day** (non-merge commits on this branch's history): 171,
  9, 235, 246, 214, 285, 300 for 2026-11-13 to 11-20 (11-15 none).
* **Close lag** (`data/governance/close_queue.jsonl`, 112 closes with a
  submit and a finish): median **10.0 h**, p90 71.4 h, max 85.5 h. F128's
  close, the cluster of d6118f40, was submitted at 19:26Z on 11-16, cancelled
  twice and has not finished.

### Each option broken

| Option | What breaks it, measured |
|---|---|
| A | All 18 episodes landed. Median 2 red nights, up to 14. The cost_coverage red (d6118f40) hid every assert after its first, so its meeting set did not run while it was red (CL-823, carried from the F234 note's Gap). The red is carried by whoever lands next and is not theirs. |
| B | Reaches **1 of the 3** windowed episode files (cost_coverage, at d6118f40, which the F234 replay read RED WITH THIS CHANGE). It misses f132: the change that caused it changed only the MANIFEST, and a manifest change selects no test in the focused set. It misses availability, which no pre-landing leg prevents. Cost: ~80-90 s on 33% of landings, about 70-100 runs a day at today's rate. Carried from the F234 note's Pre-mortem: `--no-live` returns state A with the nodes named; a store moving between the two readings mislabels a red (0 flips in ~735 day-apart node-pair readings, so the rate is small but unmeasured at a two-minute gap); ten sessions exporting at once is unmeasured. |
| C | Reaches all three episode files at the first landing after the break, whoever makes it. Cost: **360 s on every landing**, 210-300 a day: 21 to 30 machine-hours a day on one machine already running ten sessions. A red found at another builder's landing is labelled carried by the second reading, so it reaches no one who owns it. |
| D | Reach as B (1 of 3). It adds a REFUSAL to the commit route on a lane that reads stores the builder does not own. An INCOMPLETE lane (export failure, timeout) would block every landing in the set; no export failure rate is measured. It turns the focused set, a check under the 2026-11-13 ruling ("RECOMMENDATION TAKEN"), into a gate, which re-opens that ruling: the close is the full gate. |
| E | Finds a red only after it has landed, a median 10 h later and in the worst case never: the cluster of d6118f40 has not closed in four days. The close's check T records these tests as not run by design (CL-648), and `handoff_check.verify` is under another session's claim (the F234 note). It is B moved to after the harm. |
| F | Re-opens CL-378 (*"kept, never deleted or rewritten onto fixtures"*). The cost_coverage red WAS a live-content mismatch (50 targeted names against 18): on a fixture it reads whatever the fixture says. 137 declared ids in 67 files would each need a fixture that tracks a live store. |
| G | Reaches **2 of the 3** episode files: cost_coverage (focused and closure), and f132 at 117b3378, because the closure of a manifest change holds the files it declares. Availability is still not prevented (a store). Cost: ~90 s at the median on 50% of landings; the widest closure (61 files) costs about the whole lane. Breaks: closure reach is broad and mostly not cause (cost_coverage in 45 window commits, 12 focused); and it ADDS tests to what a builder runs, which the 2026-11-13 ruling's set does not hold, so it touches that ruling where B does not. |

### What step 1 leaves for step 2

* Is a pre-landing run of tests that read live stores worth its cost, or is it
  the "unreliable tests presubmit" the F234 note's contrary sources warn
  against? (A, B, C, G)
* Does a refusal on such a lane help or harm (D)?
* Is re-reading at the parent a sound way to attribute a red (B, C, D, G)?
* Is a whole-suite run at a later point (E, the nightly) the known remedy?
