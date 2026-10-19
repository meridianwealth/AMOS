# HANDOVER — amos-assistant, end of 2026-10-19

*Written by the assistant session so a new assistant can resume from this file, ledger addendum 718 and
`research/R-ASSISTANT-PRESENTATION-LIST.md`. State here is a VIEW; the ledger is the record.*

## What Hussain decided on 2026-10-19 (all recorded in the ledger)

- GO on the release cutover (R-CL244-10) and the weekly GBP 10 probe armed after it (R-CL244-9): addendum 791.
  **The adopt landed at 10:20; the scheduled-task re-point was DENIED unelevated and is still not done.**
- D7 section 3.2 adopt-under-cooldown ratified (796); R-F67-1 martingale parked, FX aligned-candle brief
  approved (797); R-F14-2 history floor (798); R-CC-1 record-now-gate-later (799); R-F86-A and R-F86-1..7 (804
  and dated notes); R-F74-1/2/3/4 (802, 808, 809, 815); CL-334 workbook retired and R-F97-1/3 (810, 816);
  R-F91-7 (note under 785); R-F92-1 (813); F12 / CL-326 / CL-45 / CL-51 (814); R-F14-1 (818).
- Standing instructions given today: provisional rulings reach him via the assistant, solved first (research
  and break-test, no known gap); sessions under a "one cluster only" brief stay stopped until HE names them;
  after this round, generate build orders (`tools/gen_build_orders.py`) and he delegates to fresh sessions;
  **tree hygiene is build order number one**.

## Verifier closes today
F47, F22, F20, F05, F14 (twice), F35, F82, F10, F97, F21 (close-only), F86. Pending: F67, F88, F92 (prod-7a
re-running); F91 waits on R-CL335-1; F74 waits on R-F74-5 and R-F74-4b.

## Waiting on Hussain, in the order I would take them
1. R-CL335-1 (pin the ratchet tests to a saved vault commit): unblocks F91 and most red closes.
2. The elevated task re-point (the one action only he can do; PowerShell as administrator).
3. FX: use the aligned candle as the single FX daily series for creation, testing and live? (my revised
   recommendation yes); the margin-or-cash question for the IBKR account (F93 / CL-330, R-CL282-2).
4. R-F74-5 (R-24 notes; Sharia note separately), R-F74-4b (8 sibling floors).
5. The recurrence marker (n = 7 provisional, agent research in the scratchpad), CL-308, R-ADOPT-1..5,
   R-F12-1..3, R-CL282-1/2, R-F86-8, the close-only hand design, R-F88/F91 provisionals.

## Build orders to write after this round (tools/gen_build_orders.py)
Number one: tree hygiene (move fault-door rows out of code literals into one append-only data file; a rule
for gate and nightly output; a nightly tree-hygiene reading). Then: F12-ENSEMBLE-STATION (ruled, startable,
rows unassigned in the vault), F87 + D7 3.2 build (needs a cleared window), F94, F95, F96, F98 census, F07,
the FX single-series build, CL-335's build once ruled. Only READY clusters; ruling-blocked ones listed
separately; each block carries the current brief (rulings via the assistant, hand-off report, release model
live, one cluster then stop).

## Things I got wrong today (so a successor does not repeat them)
- Told him five days of paper evidence were lost, then withdrew it, then prod-7a showed 14 of 15 strategies
  HAD stalled. Check the store before stating impact.
- Gave a cost of 2 to 3 hours for FX rule (a) that was true for majors only. Check which pairs a figure covers.
- Presented R-F74-4 and R-F74-5 before their break-tests had been run; sent back. Check the proposal's own
  "break-test to run" wording before presenting.
- Handed work to sessions under a one-cluster brief; they correctly held (memory:
  feedback_one_cluster_briefs_are_per_session).
- A ledger note appended at the file end is not "under" an earlier addendum for the record tool; write a new
  addendum, or have the owner write the RULINGS line.

## Open mechanics
- Ledger commits go through `tools/safe_commit.py --session amos-assistant --mine N` (dry-run first, then the
  same bytes); a cited live store needs `tools/evidence_snapshot.py take --addendum N`.
- `tools/assignments.py`: hand, release, report, status, ruled, `--close-only`.
- The build watch (cron job, 20 minutes) lives only in the session that created it.
