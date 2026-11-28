# R-CL952 — a submitted hand's joined rows, read against the register (F160, session A5, 2026-11-20)

The research for this row is `research/R-CL911-CL897-four-step-redo.md` (steps 1 to 4c, commits 2fc79990 to
a93cb878). This note carries only what the build owes on top of it, and is written before the code.

## Route

The claim, with its file and quote: `adaptive_apex/governance/dispatcher.py`, `start_lines`, docstring: *"a hand
whose own close is QUEUED, RUNNING or CLOSED is not a cluster to begin; all of them go on ONE closing line, unless a
row joined the hand after the submit, when the hand is printed with those rows"*. The joined rows are never read
against the register. R4 step 5 (the store that records what happened) answered: on 2026-11-20, 9 of 14 joined-row
start lines named only rows folded DONE in `CL_DISPOSITION` (the four-step note, step 1, M7).

## Differential

1. The line is wrong because the joined-row reading is a view never maintained after its base (the register)
   changed (Gupta and Mumick 1995, quoted in the four-step note section 3). Separated by: the 9 lines name rows
   whose fold landed AFTER the row joined.
2. The line is right and the rows were folded early, before their builds. Ruled out: each of the 9 has a build
   commit and a FIXED Status cell at vault HEAD (M7).

## Gap

Missing: a reading of whether a row that joined a submitted hand is still open. Today, in its absence, every
joined row is printed as work for ever, so a hand whose late rows are all built is printed as YOUR NEXT CLUSTER at
every start, and the session is told to begin a finished cluster.

## Classification

Inside the delegation interval: no money, order, universe, compliance, amendment, append-only rewrite or external
send, and no new number. Built PROVISIONALLY under ledger 0766b79b's direction on the four-step note (R-CL897-1
amended to C7, with Hussain via amos-assistant).

## Pre-mortem

Assume it failed in a month. (a) The register read made every session start slower or fail: a failure returns
None and the line prints as C1. The cost, MEASURED on the build (this tree, live stores, 2026-11-20): 5.7 s for
`open_rows_now` (open_rows 1.08 s, the vault-HEAD copy 4.89 s), the whole start hook's `compose` 6.1 to 6.8 s
against its 30 s timeout. The four-step note's 0.92 s was `open_rows` alone, without the second copy; corrected
here. Stated as a limit, not cured. (b) A row open at vault HEAD but closed in the working
copy dropped off: both copies are unioned, and one copy unread reads as None (nothing read as closed).
(c) A row folded into ANOTHER register's row reads closed here: a stated limit, no worse than C1.
(d) A third caller of `start_lines` forgets the parameter: it prints as C1, never worse.

## Research (graded; read in full text in the four-step note, section 3, and quoted there)

| grade | source | finding | bearing |
|---|---|---|---|
| B | Gupta and Mumick, *Maintenance of Materialized Views*, IEEE Data Engineering Bulletin 18(2), 1995 (invited survey, editor-reviewed; the authors sell nothing) | *"a materialized view gets dirty whenever the underlying base relations are modified"*; *"In most cases it is wasteful to maintain a view by recomputing it from scratch."* | C1's joined-row reading is a view never maintained; C7 recomputes from the base at print time. Argues the other way on cost, weighed under Agreement |
| A | Saltzer and Schroeder, *The Protection of Information in Computer Systems*, Proc. IEEE 63(9), 1975 | (c) *"Every access to every object must be checked for authority."* | Shapes only: the reading is made at the one place both printers go through (`start_lines`), not at each caller |

## Reconciliation

Code: `start_lines` is pure and both callers already read the close queue and pass it in. Vault: the register's
open rows are `fold_clusters.open_rows()` unioned with `register_copies().open_committed` (CL-890), which
`read_world` already uses. Research: C7 recomputes the view from its base at read time. They agree; the one
design rule the code adds is CL-731 (no register read inside `start_lines`): the read is `open_rows_now`, called
by the two printers and passed as `open_rows`.

## Own measurement

Measured on this tree against the live stores (four-step note, M7 and M9, 2026-11-20): C1 9 of 14 lines false; C7
keeps 3 as work and moves 11 to the closing line; `open_rows` 0.92 s with 116 open rows.

## Simulation

**Simulation leg:** scripts/mc_cl911_897_redo.py

The pre-registered gate `scripts/mc_cl911_897_redo.py` (prereg c1ef3e0f, results a93cb878) ran C7 as a wrapper.
Its pre-registration says the build must pass K1 to K4 through the shipped path; the gate gains a C7S leg calling
the shipped `start_lines(open_rows=...)`, scored by the same criteria, plus a count of readings where the shipped
lines and the wrapper put a hand in different places (required 0). The original legs are not changed.

**Result (2026-11-20, this tree):** `scripts/mc_cl911_897_redo.py --write --artifact
artifacts/mc_cl952_c7_shipped.json`, fixed seeds 20261121 + range(20) x 25 worlds and fresh seed 520236848: GREEN,
18 of 18 checks on both. The original legs read exactly as at a93cb878 (K1 plant C1 978, K2 open joined rows 3,654,
K3 compared 3,004). C7S, the shipped path: K1 0 of 4,248 submitted-and-joined readings, K2 0 of 3,654, K3 0
differences of 3,004, K4 0 of 58,576, K6 0 placements differing from the wrapper. Fresh seed: C1 76, C7S 0 on
every count. Plants: `tests/test_cl952_joined_rows_read_now.py`, 8 of 10 RED on d593b9e6 (the plant itself passes
by asserting HEAD's break; the purity test passes vacuously on HEAD), 10 of 10 after.

**Agreement:** the store measurement, the A/B-graded sources and the pre-registered gate agree on C7; the one
disagreement kept is the cost argument (recompute is "wasteful" where maintenance is cheaper): the build measured
~5.7 s once per session start (not the 0.92 s step 1b measured for one copy), inside the hook's 30 s timeout. If
that cost is judged too high, the maintained view (C3) is the alternative the note already broke on four write
routes; it is not built here.
