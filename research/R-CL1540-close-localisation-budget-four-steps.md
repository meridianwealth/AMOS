# R-CL1540 — should a close's red-cause localisation have a wall-time budget? (F360 / CL-1540, carrier of CL-878's remaining work; session A13, 2026-12-23)

**Four-step: step 1 of 4**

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
