# R-F257 vote reference — the machine probe's MACHINE/GATE vote compares two reference machines (four steps)

**Four-step: step 2 of 4**

Session A12, worktree wt-A12, F257-CLOSE-QUEUE-BACKLOG hand #12. The row is drafted for the door at
`research/data/R-F257-reclose/fault_draft_vote_reference.json` (provisional id CL-1634; the door issues the real id
when it writes the row). The finding that raised it is section 6 of `research/R-CL1087-machine-speed-baseline.md`
(commit 4b16a7dae). This is research only: no code has changed.

## 1. Step 1 — route, what exists, the gap, measured on our stores (2026-12-23)

**The claim, with its file and quote (R4 form).** `adaptive_apex/health/machine_probe.py` `vote`: *"MACHINE when
either part slowed at least as much as the breach overran, else GATE"*, coded as
`MACHINE if max(r["cpu"], r["file"]) >= overrun else GATE`. The vote reads wrong on the live record (the receipts
are quoted below).

**Route (R4, in order).**
1. Our cached data. `data/health/harness_ledger.jsonl` holds the `HC.gates.budget_breach` receipts for 2026-12-18..23,
   and every one carries the vote tail. `data/health/machine_probe.jsonl` holds 13 probe lines.
2. The failing thing's own docstring: quoted above. "Slowed" is measured against the probe's own baseline
   (`baseline`: the median of the first 7 readings, i.e. 2026-12-08..14).
3. Provenance and its scope. The overrun is computed in `gate_budgets.machine_vote_tail` as
   `x.min_after / x.entry.measured`, and `entry.measured` is the budget comment's "measured N s, recorded DATE".
   Its scope is the machine on that date: 2026-10-28 for mc_f12_station, mc_f21_commit_route, mc_f46_register_shape
   and mc_f56_done_credit, and 2026-11-18 for mc_f91_session_accountability (`release_gates.GATE_BUDGETS_S`,
   lines 242-251). So the two operands are taken on different reference machines, and the probe's reference is
   the one CL-1087 measured as about 2x slower.
4. Who consumes the value: a person reading the receipt. By design no verdict, budget or alarm reads the vote
   (note section 5).
5. The store of what happened: step 1 above. The receipts read GATE for mc_f12_station (1.87x), MACHINE for
   mc_f21_commit_route (0.35x), mc_f56_done_credit (0.01x) and mc_f91_session_accountability (0.37x).
6. The ledger. Addendum 1648 records R-CL1087-1 as PROVISIONAL, with the trial as a by-design LIMIT. No later
   addendum reads the vote.
- **Answered at step 3, under clause (a):** two owners contradict. CL-1087's evidence cell says mc_f12_station is
  2.44x on unchanged gate code, i.e. the machine; the vote says GATE every night. That contradiction is the finding.

**A second cause, found reading `gate_budgets.read` (not in the draft; it goes into the differential).**
`min_after` is the minimum over EVERY finished run after the first TIMEOUT. A RED that fails fast, or a smoke run,
also counts as finished. So an overrun of 0.01x (mc_f56_done_credit: about 19 s against a measured 1,898 s) is not
the gate running faster. It is a short run that is not comparable with the measurement. The same `min_after` feeds
the receipt's own "after = N x the recorded measurement" text, which predates CL-1087.

**What exists (S3).** `tools/capability_inventory.py --check "machine vote"` and `--check "rebaseline"` both
return no module. The vote lives only in `machine_probe.vote` and `gate_budgets.machine_vote_tail`. No other
module attributes a budget breach to the machine.

**The gap (R3, named before any build).** What is missing: a vote whose two operands share one reference. Either
the overrun is restated against the probe's own baseline period (the gate's run time on the baseline nights), or
the probe is tied to each budget's recorded date. And the vote must have a comparable-run filter, so that a fast
RED is not read as a speed. What the system does today without it: it prints, every night, a MACHINE or GATE
attribution that is wrong in both directions on the live record. No decision reads it, so the harm is a misled
reader, which is exactly the misreading CL-1087 was logged to stop.

**Measured on this tree.** The figures are derived from data, from the live stores named in step 1. The trial
reader is `research/data/R-F257-reclose/read_cl1087_trial.py`, and its output is
`research/data/R-F257-reclose/cl1087_trial_read.txt`.

Steps 2 (graded sources), 3 (options broken, recommendation) and 4 (pre-registration, then the gate) are owed.

## 2. Step 2 — graded sources (2026-12-23)

**No new external source was fetched.** The question is the one `research/R-CL1087-machine-speed-baseline.md`
section 2 graded: how a fixed probe may attribute a slowdown. That note's rows were re-read in FULL TEXT on
2026-12-22 under addendum 1833 (its dated note, with sha256 prefixes). They are cited here by that note's row number
and depth, and they are not re-graded. Where a row was not read in full, it is marked so here.

| # (CL-1087 s2) | Source | Depth (per the 12-22 re-read) | What it says about THIS gap | Grade |
|---|---|---|---|---|
| 2 | Georges, Buytaert, Eeckhout, OOPSLA 2007 | full text (`3b8c18d3fc1e`) | without rigour, "prevalent methods ... can even lead to incorrect conclusions"; a comparison is only as sound as the like-for-like of its two sides | A |
| 3 | Kalibera & Jones, ISMM 2013 | full text (`b50fb85079cb`) | repeat where the uncertainty arises, and compare like runs. A single minimum mixes run kinds; a fast RED is not a repetition of the measured run | A |
| 4 | Bulej et al., Duet Benchmarking, ICPE 2020 | primary | the reference and the measured run must share one time and one machine for the ratio to cancel the machine's noise; it fails when the two stress different resources | A |
| 6 | Ingo & Daly, MongoDB blog | primary | the canary runs BESIDE every task, so canary and task share one reference; a moved canary triggers a rerun, not a correction | B (MongoDB sells the database the tests serve, and the post markets its CI) |
| 7 | Vuetify PR #749 | primary | **argues the other way:** 87 to 99.9% of noise is per-benchmark, so no single machine scalar can attribute a per-gate slowdown, whatever its reference | B (Vuetify sells a UI framework; the PR tunes its own CI) |
| 9 | load conditioning | none found | E: our own measurement (CL-1087 s6) shows the FILE part tracking gate slots held (0.83x at 0 slots, 1.12x at 4) | E |

**Graded leg.** Rows 2, 3 and 4 are A and were read in full. Row 6 is B and shapes the design. Row 7 is B and
argues the other way.

**What they settle.**
- **Decide on A (2, 4):** the vote is unsound as built, because its two operands are not taken on a shared
  reference. A canary is read against a measured run from the SAME time window (4, and 6 as B), never against a
  measurement from another machine state.
- **Decide on A (3):** the overrun must come from runs comparable to the measurement. A finished GREEN of the same
  gate is comparable; a RED that stopped early is not.
- **Arguing the other way (7):** even with one reference, a single probe ratio may not attribute a per-gate
  slowdown, because most noise is per gate. So a fixed vote may be the wrong form, and a "no vote" option must be
  broken in step 3.
- **E, own measurement:** the FILE part is load-confounded (CL-1087 s6). Any vote that uses FILE must carry the
  load beside it, or leave FILE out.
