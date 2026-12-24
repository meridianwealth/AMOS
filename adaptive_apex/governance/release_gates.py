r"""RELEASE GATES — ruling 1's owed clause (ledger addendum 717, CL-244; R-CL244-7
sent back by amos-assistant 2026-10-20): a release is adoptable only with
*"each changed module's simulation gate passing"*.

WHAT IS A CHANGED MODULE. A path under `adaptive_apex/` ending `.py` that differs
between the previous release's commit and the candidate's (`git diff
--name-only`). The previous release is the CURRENT one in the live tree's
release state; with none (the first release) nothing is selected and the
reading is NONE, the same rule the suite gate uses.

WHAT IS ITS GATE. No registry maps a gate to the modules it gates (surveyed
2026-10-20 over the 277 `scripts/mc_*.py`: R24 literals carry no module field,
the detector register cites gates in prose). So the link is READ from the
code: a gate gates every `adaptive_apex` module it reaches through static
imports, TRANSITIVELY — `import adaptive_apex.x.y`, `from adaptive_apex.x
import y` (y a module or a name in x), `from adaptive_apex import x`, or a
dotted `adaptive_apex.x.y` string literal that resolves to a module file (the
importlib route), followed through each imported module's own imports.
Transitive, because file-dependency regression test selection is SAFE only
over every dependency (Gligoric et al., ISSTA 2015; Google's TAP, Memon et
al., ICSE-SEIP 2017): a direct-only reading misses a gate whose subject calls
the changed module. Measured 2026-10-20 on 556c49d..2cda514: direct selects
80 gates, transitive 131; the median closure is 6 modules per gate. A gate
whose OWN file changed is selected too. Dynamic imports a string does not
name, and modules reached only through `scripts/`, are not seen.

`HARNESS` is excluded as a trigger: `adaptive_apex/governance/gate_report.py`
is the record writer 82 of 277 gates import (measured 2026-10-20), not a
subject any of them gates; its change is covered by its own tests in the
suite gate. Chosen a priori with that measurement, provisional (R-CL244-11).

WHAT A RUN READS.
  GREEN       exit 0.
  RED         any other exit code — the gate's own verdict. (`r24_run_gates`'s
              plant-seen words are NOT read here: on an unplanted run a gate
              that prints "RED (plant seen)" is reporting its internal plants
              caught, which is its healthy state.)
  TIMEOUT     no exit within `TIMEOUT_S` (900 s, `tools/r24_run_gates.py`'s
              own default for the same population).
  ERROR       could not be started.
              *(Dated note, 2026-10-29, F118 / CL-449, session prod-07: also
              exit `HARNESS_ERROR_RC`, the one code a gate returns when its OWN
              harness failed before any check was evaluated, with the cause
              printed. Every other non-zero exit, an uncaught exception
              included, still reads RED; ERROR is in `FAILING` like RED.)*
  NO_SIGNAL   not run: the gate has no `exit(main())` or every `return` in its
              `main` is a literal 0 or None, so its exit code says nothing
              (40 of 277 on 2026-10-20). Named, never a pass.
  NEEDS_ARGS  not run: `main` declares a required argument this module cannot
              supply. `--run-on`, `--recorded-on`, `--on` and `--as-of` ARE
              supplied, with the build's date (the edge's one clock read).

THE READING. ~~FAIL when any selected gate reads RED, TIMEOUT or ERROR; PASS
otherwise, with every NO_SIGNAL, NEEDS_ARGS and UNGATED module (changed and
imported by no gate) listed beside it — a name, not a pass.~~ *(struck
2026-10-23, CL-365 and CL-366: "PASS otherwise" counted failures, never
completions — 13 selected gates with no result read PASS, and a change no gate
imports read PASS with nothing named.)* Read in this order, the first that
holds:
  FAIL        a selected gate reads RED, TIMEOUT or ERROR.
  INCOMPLETE  a selected gate has NO result, or a verdict this module does not
              know (a killed runner, a crash before writing, a lost map): the
              selection is the plan, and a run short of its plan is not a
              pass (TAP: *"a TAP stream lacking a plan"* is *"a failed
              test"*). The missing gates are named.
  NONE        nothing changed that a gate is owed for: no changed code but the
              harness (R-CL244-11), docs, config or records.
  UNGATED     code changed and NO gate ran to a verdict on it: the selection
              is empty, or every selected gate is NO_SIGNAL or NEEDS_ARGS. An
              empty selection is SAFE for regression-test selection (no test
              reaches the change, Rothermel and Harrold 1997) and for exactly
              that reason it says nothing about the change: a vacuous PASS is
              indistinguishable from a real one. (R-SP-5 criterion 3, ruled
              addendum 853: *"an empty selection reads UNGATED, missing
              results INCOMPLETE"*.)
  PASS        at least one selected gate ran GREEN, every selected gate has a
              result, and none failed. Changed code no gate reaches is still
              LISTED beside it (`ungated`, with `coverage`) — a name, not a
              block: partial coverage is surfaced, never thresholded
              (Ivankovic et al., FSE 2019: Google *"does not enforce any code
              coverage thresholds"*).
Gates run INSIDE the release (its own code, its junctioned `data/` and
`artifacts/`), so a record a gate writes lands in the one record folder
(R-CL244-2).

CHANGED CODE (2026-10-23, CL-365). Besides the `adaptive_apex/` modules, a
changed `scripts/*.py` that is not itself a gate is loop or tool code the
release runs: it is counted, and listed UNGATED unless a gate reaches it (a
gate that imports `scripts/x.py` by its top-level name, after putting
`scripts/` on its path, reaches it). A changed package `__init__.py` is
listed like any module (it was silently dropped before), and a gate that
imports `a.b.c` reaches `a/b/__init__.py` too, because Python runs it.
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Set

from adaptive_apex.governance import accepted_reds as AR
from adaptive_apex.governance import git_env, repo_watch
# F139 / CL-554: the pure import reader moved to its own small module, and these
# names stay here: a test selector needs it without this module's gate names
from adaptive_apex.governance.import_graph import (  # noqa: F401
    _DOTTED, _parents, closure, gate_modules, module_file)
# CL-423 (C): the cross-session slots, in their own module
from adaptive_apex.governance.gate_slots import gate_slot, slot_dir  # noqa: F401

GATE_GLOB = "mc_*.py"
HARNESS = frozenset({"adaptive_apex/governance/gate_report.py"})
TIMEOUT_S = 900
WORKERS = 4
# F118 / CL-423 (RULED by Hussain, ledger addendum 950): a declared, dated
# per-gate budget for the nine gates that outran TIMEOUT_S, each TWICE the
# runtime measured 2026-10-28 by session prod-07 (no timeout, four workers,
# the release gate's estate copy at 0e2b34a8; seconds, rounded up). Every
# other gate keeps TIMEOUT_S, and a gate past its budget still reads TIMEOUT,
# which FAILS. mc_f46_register_shape is budgeted and stays RED under CL-432.
# mc_cl242_sitting_reach and mc_f56_done_credit were added the same day by
# session prod-49 under the same rule (Hussain, "yes", relayed by
# amos-assistant), measured the same way at 225bed62. mc_cl430_daily_join
# took a cheaper default run instead of a budget (298 s, under TIMEOUT_S).
# mc_f21_commit_route was added the same day by session prod-07 under the same
# rule, on session prod-18's measurement for F91's close (no timeout, a scratch
# clone at 20b9ff48^ and 20b9ff48: GREEN both times, 5 of 5 plants RED, 754 s
# and 867 s); the budget is the slower of the two, doubled.
# mc_cl410_series_clock added 2026-10-28 by session prod-07 so the gate reaches
# the RED that R-CL410-1 (addendum 952) accepts under CL-444 (addendum 979):
# run alone with no limit in the inventory copy of r20261028-c10a975, RED on
# I4b alone (4 seeds, 20 of 20 plants RED, live leg RAN), 4374 s, while one
# release build ran beside it; series_clock.py's change since c10a975 (CL-416's
# `exclude`, empty by default) is not on the gate's path.
# mc_cl415_sibling_identity added 2026-10-29 by session prod-07: it read TIMEOUT
# at the 900 s default in both release builds of 2026-10-28 and in F03's close,
# where CL-445 now blocks a TIMEOUT under its R-CL415-1 entry. Run alone with no
# limit on HEAD 77ae5af5's code in a hermetic estate copy, GREEN (4 seeds, 20 of
# 20 plants RED, live leg RAN), 2113.5 s, while two of this session's solo gate
# timings and a peer's hand-off close ran beside it.
# mc_uu_finder added 2026-11-10 by session prod-21 (F118) under addendum 984's rule: it read
# TIMEOUT at the 900 s default on the promote dry-runs of 9bc9a793 and 0dd3c2c4; run alone with
# no limit in a hermetic estate copy of 906ad2af with history carried, GREEN (exit 0), 1160 s.
# Five other gates that timed out on the same dry-run ran alone well under 900 s (mc_f45 131 s,
# mc_commit_route 166 s, mc_f48 220 s, mc_s28f_worktree_tool 277 s, mc_cl594_cl605 499 s): their
# TIMEOUT was load, and they keep the default.
# mc_cl404_receipt_chain_anchor and mc_cl409_g4_intraday added 2026-10-29 by
# session prod-07 under addendum 984's rule: each read TIMEOUT at the 900 s
# default in release build r20261029-dad8600. Run alone, serially, with no
# limit on HEAD 5d7cc394's code in a hermetic export (history carried):
# mc_cl404 RED as built (H1 FAIL, its own record's reading), 1010.5 s;
# mc_cl409 GREEN, 3134.1 s. Other sessions' work ran on the machine meanwhile.
# F118 / CL-423 option (C) (RULED by Hussain under load, ledger addendum 984,
# 2026-10-29; built by session prod-07): each budget is THREE times its recorded
# measurement, rounded up, and the measurement and its date stay on the entry.
# The budgeted gates run at most `BUDGETED_CONCURRENCY` at a time ACROSS
# sessions (`gate_slot`, taken in `run_gates`, so a release build and a
# hand-off close share it); every other gate keeps TIMEOUT_S, and a TIMEOUT
# still FAILS. Three is a ceiling from loaded measurements (some ran beside
# other work): the first TIMEOUT under a three-times budget re-opens CL-423.
# A budget is never widened to pass one run.
# mc_cl416_clock_joins, ~~mc_f100_vault_readers,~~ mc_f109_adopt_authority and
# mc_f36_stage_report_notes added 2026-11-04 by session prod-f7 under addendum
# 984's rule: each read TIMEOUT at the default in the promotion's run, and each
# ran past it with no limit in a hermetic export of 1b1ddb4e, history carried,
# four gates at once while several peers' closes and suites ran. These are loaded
# measurements, so generous rather than solo. mc_f50_forward_judge (811 s and
# 875 s) and mc_f98_store_writes (597 s) also read TIMEOUT there but finished
# under the default when timed, so they keep it: no budget is widened to pass one run.
# mc_f66b_scratch_and_sites added the same day on the same footing: GREEN, 2346.2 s, in a
# hermetic export of 78e15506, eight gates at once. mc_hunt_by_shape ran 6316.7 s in that run,
# past its 5170 s budget, and mc_f56_done_credit 5443.0 s against 5694 s: that run took no slots,
# so it ran ~~eight~~ several budgeted gates beside each other, which the two-slot cap forbids. Neither budget moved.
# mc_f100_vault_readers STRUCK the same day: its 1467.5 s was the run that aborted at collection and tested
# nothing, so that was no measurement of the gate. Repaired, it reached state S3 of its states and was stopped at
# 14000 s under load, so its real runtime is unmeasured (CL-562's row) and it keeps the default, reading TIMEOUT.
# mc_f100_vault_readers BUDGETED 2026-11-16 (F118 / CL-562, session A7): run to the end on HEAD 990db074 with no
# limit, GREEN (7 of 7 invariants, 3 of 3 plants red), 2409.8 s. Not on a quiet machine: one sealed lane, two other
# gates and peers' sessions ran beside it, so this is generous rather than solo, like the 2026-11-04 entries.
# mc_f91_session_accountability BUDGETED 2026-11-18 (F74 / CL-832, session A6): it read TIMEOUT at the 900 s
# default at base and head on close F35-20261117T004621Z-196 and on this session's run at e1000271. Run to the end
# with no limit on e1000271's code in worktree wt-A6, it was GREEN (every plant as registered, every mutant caught,
# both real-record predictions held), 936.2 s. That is loaded, not solo: the other CL-832 gates and peers' sessions
# ran beside it. Its time is the real-record leg, `HC.verify` on every cluster the live assignments ledger holds
# (171 at the time; about 6.4 s each on OPEN ones), so it GROWS with the ledger. That growth is CL-832's stated
# limit, and the first TIMEOUT under this budget re-opens it, as for every entry here.
# mc_cl460_label_drift, mc_cl686_vintage_residue and mc_f87_occasion_window BUDGETED 2026-11-19 (F74 / CL-855, session
# A6): each read TIMEOUT at the 900 s default in promotion seq 14 and at d1a92fb1. Run to the end with no limit on
# d1a92fb1's code in a fresh estate copy through gate_copy and run_gates, all three GREEN: 1891.7 s, 3819.2 s and
# 1088.4 s. Loaded, not solo: the three ran beside each other and beside peers' sessions and gate copies, so these
# are generous. cl686's 3.2 h budget is the largest here; its first TIMEOUT re-opens it, as for every entry.
# mc_f109_adopt_authority and mc_f36_stage_report_notes RE-MEASURED 2026-12-02 (F118 / CL-990, session A7,
# R-CL990-1 item 1, research/R-CL990-1-breach-cures-four-steps.md section 6): each run ALONE through
# gate_copy.run at 065d11ec with ZERO gate-slot waits, both GREEN, 1690.2 s and 2590.8 s; 984 applied as written
# (three times a fresh measurement), each budget WIDER than before. Their earlier 11-04 figures were loaded.
#: the first measurement day; each entry now carries its own date
GATE_BUDGETS_MEASURED_ON = "2026-10-28"
#: CL-423 (C): the multiple of the recorded measurement each budget is
BUDGET_MULTIPLE = 3
#: CL-423 (C): at most this many BUDGETED gates run at once, across sessions.
#: The cap governs the gates' own load only: suites and builds beside them are
#: outside it.
#: ~~BUDGETED_CONCURRENCY = 2~~ raised 2026-11-06 by Hussain at prod-18's terminal, "yes" to 2 to 4, a dated note
#: under ledger addendum 984 (F140). Chosen a priori from one reading: 64 logical cores at about 56% CPU and 37% of
#: 127 GB in use, with at least eight closes running. Not measured under four budgeted gates, and the budgets are
#: three times a SOLO run, so a timeout under this load is what to watch for. 2 reverts it.
BUDGETED_CONCURRENCY = 4
#: F140: how many budgeted gates ONE run may hold at once. Separate from the cap because the budgeted pool is taken
#: out of `WORKERS`: at the cap's new value it would leave one worker for a close's other gates and slow them.
BUDGETED_PER_RUN = 2
#: seconds between attempts to take a free slot (chosen a priori: the shortest
#: budgeted gate ran about 14 minutes, so a 2 s poll adds nothing material)
SLOT_POLL_S = 2.0
#: F118 / CL-469 (RULED by Hussain, "yes for 469", ledger note ab0249f8 under addendum 1258): gates whose
#: verdict is READ SOLO. `run_gates` runs each after every other gate of its batch has finished, one at a time,
#: so nothing of the release's or the promotion's own batch runs beside it. Peers' sessions are outside this
#: rule (the gate records the machine's busy share each run). Basis: addendum 1015, J5 at 13.18x solo and 7.57x
#: under 64 burners against its 10x bar.
SOLO_GATES = {
    "scripts/mc_cl351_cache_pair_journal.py": "J5's 10x shared-publish bar is read solo (CL-469)",
}
GATE_BUDGETS_S = {
    "scripts/mc_adopt_under_cooldown.py": 8219,     # measured 2739.4 s, recorded 2026-10-28
    "scripts/mc_cl172_retire_option.py": 10996,     # measured 3665.2 s, recorded 2026-10-28
    "scripts/mc_cl242_sitting_reach.py": 3065,      # measured 1021.4 s, recorded 2026-10-28
    "scripts/mc_cl416_clock_joins.py": 3020,        # measured 1006.5 s, recorded 2026-11-04
    "scripts/mc_cl460_label_drift.py": 5676,        # measured 1891.7 s, recorded 2026-11-19
    "scripts/mc_cl686_vintage_residue.py": 11458,   # measured 3819.2 s, recorded 2026-11-19
    # F118 / CL-1093 (session A4, 2026-12-18): ~~3032 on 1010.5 s, 2026-10-29~~ -> re-measured alone, uncapped
    # (research/measure_cl1093_solo_2026-12-18_uncapped.out.jsonl, GREEN), 984 as written
    "scripts/mc_cl404_receipt_chain_anchor.py": 15179,  # measured 5059.4 s, recorded 2026-12-18
    "scripts/mc_cl409_g4_intraday.py": 9403,        # measured 3134.1 s, recorded 2026-10-29
    "scripts/mc_cl410_series_clock.py": 13122,      # measured 4374 s, recorded 2026-10-28
    "scripts/mc_cl415_sibling_identity.py": 6341,   # measured 2113.5 s, recorded 2026-10-29
    "scripts/mc_executor.py": 3349,                 # measured 1116.1 s, recorded 2026-10-28
    "scripts/mc_f100_vault_readers.py": 7230,      # measured 2409.8 s, recorded 2026-11-16
    "scripts/mc_f102_averaged_trading.py": 13005,   # measured 4334.8 s, recorded 2026-10-28
    "scripts/mc_f109_adopt_authority.py": 5071,     # measured 1690.2 s, recorded 2026-12-02
    "scripts/mc_f12_station.py": 9427,              # measured 3142.1 s, recorded 2026-10-28
    "scripts/mc_f13_breadth.py": 3042,              # measured 1013.7 s, recorded 2026-10-28
    "scripts/mc_f21_commit_route.py": 2601,         # measured 867 s, recorded 2026-10-28
    "scripts/mc_f29_restated_caches.py": 6337,      # measured 2112.2 s, recorded 2026-10-28
    "scripts/mc_f36_stage_report_notes.py": 7773,   # measured 2590.8 s, recorded 2026-12-02
    "scripts/mc_f46_register_shape.py": 3218,       # measured 1072.5 s, recorded 2026-10-28
    "scripts/mc_f56_done_credit.py": 5694,          # measured 1898.0 s, recorded 2026-10-28
    "scripts/mc_f66b_scratch_and_sites.py": 7039,   # measured 2346.2 s, recorded 2026-11-04
    "scripts/mc_f87_occasion_window.py": 3266,      # measured 1088.4 s, recorded 2026-11-19
    "scripts/mc_f91_session_accountability.py": 2809,  # measured 936.2 s, recorded 2026-11-18
    "scripts/mc_hunt_by_shape.py": 5170,            # measured 1723.3 s, recorded 2026-10-28
    "scripts/mc_uu_finder.py": 3480,                # measured 1160 s, recorded 2026-11-10
    # F118 / CL-1093 (session A4, 2026-12-14; research/R-CL1093-solo-budgets.md): 984 applied as written to
    # the 19 gates that read GREEN ALONE in A7's solo record (gate_copy.run at 0ba5bb7e, serially, cap 3600 s,
    # research/measure_cl1093_solo_2026-12-07.out.jsonl, c516476e) and whose 3x is above the default.
    "scripts/mc_cl368_nightly_backup.py": 2627,        # measured 875.4 s, recorded 2026-12-07
    "scripts/mc_cl405_receipt_chain_watch.py": 3045,   # measured 1014.7 s, recorded 2026-12-07
    "scripts/mc_cl412_carried_decisions.py": 3768,     # measured 1255.7 s, recorded 2026-12-07
    "scripts/mc_cl482_forward_trusted_prefix.py": 7737, # measured 2578.8 s, recorded 2026-12-07
    "scripts/mc_cl486_forward_aux_replay.py": 4260,    # measured 1420.0 s, recorded 2026-12-07
    "scripts/mc_cl496_wilder_seed.py": 2826,           # measured 941.9 s, recorded 2026-12-07
    "scripts/mc_cl584_one_point_station.py": 3671,     # measured 1223.4 s, recorded 2026-12-07
    "scripts/mc_cl594_cl605_tree_lifecycle.py": 2011,  # measured 670.1 s, recorded 2026-12-07
    "scripts/mc_cl607_heavy_gates.py": 4810,           # measured 1603.2 s, recorded 2026-12-07
    "scripts/mc_cl701_waiting_alone.py": 3349,         # measured 1116.2 s, recorded 2026-12-07
    "scripts/mc_f151_hook_upkeep.py": 2547,            # measured 849.0 s, recorded 2026-12-07
    "scripts/mc_f21_ninth_fold.py": 1297,              # measured 432.2 s, recorded 2026-12-07
    "scripts/mc_f247_wait_reserves.py": 4205,          # measured 1401.6 s, recorded 2026-12-07
    "scripts/mc_f45_citation_paths.py": 1000,          # measured 333.3 s, recorded 2026-12-07
    "scripts/mc_f48_cited_evidence.py": 1278,          # measured 425.8 s, recorded 2026-12-07
    "scripts/mc_f50_forward_judge.py": 2840,           # measured 946.4 s, recorded 2026-12-07
    "scripts/mc_f87_arm_blocking.py": 1833,            # measured 611.0 s, recorded 2026-12-07
    "scripts/mc_f98_store_writes.py": 2057,            # measured 685.4 s, recorded 2026-12-07
    "scripts/mc_s28f_worktree_tool.py": 1246,          # measured 415.1 s, recorded 2026-12-07
    # F118 / CL-1093 (session A4, 2026-12-18): cap reached on 2026-12-07; measured alone, uncapped
    # (research/measure_cl1093_solo_2026-12-18_uncapped.out.jsonl, GREEN), 984 as written
    "scripts/mc_cl226_inflight_poll.py": 12300,        # measured 4100.0 s, recorded 2026-12-18
    # F118 / CL-1093 (session A4, 2026-12-18): RED alone on 2026-12-07 on a stale mutant, not time; repaired and
    # run alone to its end (research/measure_cl1093_solo_2026-12-18_cl730.out.jsonl, GREEN), 984 as written
    "scripts/mc_cl730_one_hand.py": 1768,              # measured 589.1 s, recorded 2026-12-18
    # F118 / CL-1094 + CL-1148 (session A4, 2026-12-22): 984 applied as written to the 8 gates that read GREEN
    # ALONE in research/cl1094/solo_2026-12-21.out.jsonl (gate_copy.run at 172322399, serially, cap 3600 s; the
    # record committed at 779402845). cl880 read RED alone and meta_plants_fire and cl245 reached the cap: not budgeted here.
    "scripts/mc_cl1035_parked_release.py": 8025,       # measured 2674.7 s, recorded 2026-12-21
    "scripts/mc_cl22_fold_screen.py": 3574,            # measured 1191.1 s, recorded 2026-12-21
    "scripts/mc_cl490_whole_window.py": 8982,          # measured 2993.7 s, recorded 2026-12-21
    "scripts/mc_f12_station_four_step.py": 3342,       # measured 1114.0 s, recorded 2026-12-21
    "scripts/mc_f12_station_refined.py": 3406,         # measured 1135.2 s, recorded 2026-12-21
    "scripts/mc_f12_station_rejudge.py": 2095,         # measured 698.3 s, recorded 2026-12-21
    "scripts/mc_r_cl881_1_lens_record.py": 8510,       # measured 2836.4 s, recorded 2026-12-21
    "scripts/mc_rcl958_1_result_gate_detection.py": 4256,  # measured 1418.6 s, recorded 2026-12-21
    # R-CL958-2, RATIFIED in addendum 1542 (F120, session A6, 2026-12-03): 984's rule on one SOLO run each
    "scripts/mc_cl616_robust_szz.py": 20912,     # measured 6970.6 s, recorded 2026-12-01
    "scripts/mc_cl894_world_inputs.py": 18436,   # measured 6145.3 s, recorded 2026-12-01
    # F118 / CL-1148 (session A4, 2026-12-24): alone at fcbad6b2, cap 14,400 s (research/cl1094/solo_2026-12-24.out.jsonl),
    # RED on I3 alone (whole output research/cl1094/cl245_full_2026-12-24.txt) = R-CL245-1's accepted set (add. 981);
    # 984 as written on an accepted RED, cl410's precedent above (research/R-CL1094-never-green-gates.md s. 9.2)
    "scripts/mc_cl245_weekly_cadence.py": 11469,  # measured 3823.0 s, recorded 2026-12-24
}
#: F74 / CL-958, R-CL958-2, PROVISIONAL (session A6, 2026-12-02; Hussain's standing rule, ledger 0766b79b:
#: a ruling never parks a build, only the live act waits). The two never-GREEN default-budget gates that
#: read GREEN alone, budgeted by addendum 984's rule (BUDGET_MULTIPLE times one solo measurement): each
#: ran once, serially, through `_default_runner` with the release's argv, in wt-A6 at 29be24a8 between
#: 2026-11-30 19:54Z and 2026-12-01 04:13Z (research/R-CL958-2-never-green-timeouts-four-steps.md
#: section 1.2, derived from data). gate -> (budget s, solo s). The live act is giving each a budgeted
#: slot of five to six hours, and that waits on the ruling: while `R_CL958_2_ADDENDUM` is None they are
#: NOT in GATE_BUDGETS_S. On the ruling: set it, and move each into GATE_BUDGETS_S in that table's own
#: "measured ... s, recorded ..." form, which `tests/test_release_gate_budgets.py` reads.
#: RATIFIED by Hussain in ledger addendum 1542 (item 17); both budgets are in GATE_BUDGETS_S above.
R_CL958_2_ADDENDUM = 1542
PROVISIONAL_BUDGETS_S = {
    "scripts/mc_cl616_robust_szz.py": (20912, 6970.6),      # solo GREEN, "every clause HOLDS"
    "scripts/mc_cl894_world_inputs.py": (18436, 6145.3),    # solo GREEN, "verdict": "PASS"
}
if R_CL958_2_ADDENDUM is not None:                          # pragma: no cover - off until ruled
    GATE_BUDGETS_S.update({g: b for g, (b, _s) in PROVISIONAL_BUDGETS_S.items()})
DATE_FLAGS = ("--run-on", "--recorded-on", "--on", "--as-of")

GREEN, RED, TIMEOUT, ERROR = "GREEN", "RED", "TIMEOUT", "ERROR"
NO_SIGNAL, NEEDS_ARGS = "NO_SIGNAL", "NEEDS_ARGS"
#: F118 / CL-424 (RULED by Hussain, ledger addendum 951): a gate failing
#: while a live-state file it DECLARES is absent from the copy it ran on
#: reads STATE with the file named, never FAIL; the release reads STATE
#: (never PASS). The declarations are `GATE_STATE_MANIFEST`, shrink-only.
STATE = "STATE"
GATE_STATE_MANIFEST = "scripts/gate_state_manifest.json"
FAILING = frozenset({RED, TIMEOUT, ERROR})
#: F118 / CL-474 (RULED, R-CL474-1, addendum 1010): how much of a gate's output the runner keeps
#: for an accepted gate's clause reader (chosen a priori: the longest accepted gate's whole output,
#: mc_cl410's, is ~25 KB; 4 MB holds any gate's output while staying a transient in memory)
OUT_KEEP_BYTES = 4 * 1024 * 1024
#: F118 / CL-449: the exit a gate returns when its own harness (a scratch
#: repository, a temp tree) failed before any check ran; read as ERROR, never
#: RED. 70 is sysexits EX_SOFTWARE, and no gate returned it on 2026-10-29.
HARNESS_ERROR_RC = 70
KNOWN = frozenset({GREEN, RED, TIMEOUT, ERROR, NO_SIGNAL, NEEDS_ARGS})
#: The reading's words (CL-365 / CL-366). Only PASS and NONE adopt plainly.
PASS, FAIL, INCOMPLETE, UNGATED, NONE = "PASS", "FAIL", "INCOMPLETE", "UNGATED", "NONE"

_EXIT_MAIN = re.compile(r"(?:sys\.exit|SystemExit|exit)\(\s*main\(")


def _is_gate(path: str) -> bool:
    return path.startswith("scripts/") and Path(path).match(GATE_GLOB)


def module_graph(root: Path) -> Dict[str, Set[str]]:
    """{module file: {module files it imports directly}}, over adaptive_apex/
    and the non-gate scripts/*.py (CL-365)."""
    graph = {}
    files = list((root / "adaptive_apex").rglob("*.py"))
    if (root / "scripts").is_dir():
        files += [f for f in (root / "scripts").glob("*.py") if not f.match(GATE_GLOB)]
    for f in sorted(files):
        graph[f.relative_to(root).as_posix()] = gate_modules(root, f.read_text(encoding="utf-8", errors="replace"))
    return graph


def gate_index(root: Path) -> Dict[str, Set[str]]:
    """{scripts/mc_x.py: {module files it reaches, transitively}}.

    F140 / CL-591 (R-CL591-1, self-resolved): the closure is `gate_closure`'s import closure, which reads
    `import scripts.x`, `from scripts import x`, `tools.x`, a sibling gate and a relative import as edges;
    `gate_closure.SELECTION = "legacy"` reverts it to the reader below.

    F118 / CL-1218: a gate on `gate_retirement.RETIRED` leaves the index on both paths, so no selector (the
    release build, the promotion, the close, the batch close, the red-cause probe) selects it; its file stays."""
    from adaptive_apex.governance import gate_closure as GC
    from adaptive_apex.governance import gate_retirement as GR
    if GC.SELECTION == "imports":
        return GR.retire(_with_boot(root, GC.gate_indices(root)["imports"]))
    graph = module_graph(root)
    idx = {}
    for p in sorted((root / "scripts").glob(GATE_GLOB)):
        idx[f"scripts/{p.name}"] = closure(gate_modules(root, p.read_text(encoding="utf-8", errors="replace")), graph)
    return GR.retire(_with_boot(root, idx))


#: F139 / CL-1504: the package's root marker, which `gate_modules` drops from every closure.
ROOT_INIT = "adaptive_apex/__init__.py"


def _with_boot(root: Path, idx: Dict[str, Set[str]]) -> Dict[str, Set[str]]:
    """F139 / CL-1504: a gate whose closure holds any `adaptive_apex/` file imports the package, so its process
    runs the root `__init__` and what that imports at import (`test_select.boot`, seeded with the root marker
    alone): both join its closure. Before this, a change to `token_owner.py` or to the root `__init__` selected
    0 of 795 gates, while 725 import the package. A gate that never imports the package is left as it was."""
    if not (Path(root) / ROOT_INIT).is_file():
        return idx
    from adaptive_apex.governance import test_select as TS
    boot = TS.boot(Path(root), {}, seeds=[ROOT_INIT])
    out: Dict[str, Set[str]] = {}
    for g, reach in idx.items():
        out[g] = set(reach) | boot if any(m.startswith("adaptive_apex/") for m in reach) else reach
    return out


# ------------------------------------------------------------ selection
def select(changed: Iterable[str], index: Dict[str, Set[str]]) -> dict:
    """Which gates a change selects, and which changed modules no gate covers.
    Pure: the changed paths and the gate index."""
    changed = sorted(set(changed))
    mods = [c for c in changed if c.endswith(".py") and (
        c.startswith("adaptive_apex/") or (c.startswith("scripts/") and "/" not in c[8:] and not _is_gate(c)))]
    triggers = [m for m in mods if m not in HARNESS]
    # F140 / CL-591: any changed .py a gate's closure holds selects it (a tool, a sibling gate, a test
    # helper), not only the listed modules; what is LISTED as ungated stays `triggers`
    reach = {c for c in changed if c.endswith(".py") and c not in HARNESS} | set(triggers)
    gates: Dict[str, List[str]] = {}
    for g, imported in index.items():
        why = sorted(reach & imported)
        if g in changed:
            why = ["(the gate itself changed)"] + why
        if why:
            gates[g] = why
    covered = set().union(*index.values()) if index else set()
    return {"changed_modules": mods,
            "harness_changed": sorted(set(mods) & HARNESS),
            "gates": dict(sorted(gates.items())),
            # CL-365: a changed __init__.py is listed like any module (it was
            # dropped here, so a change to one was covered by nothing AND
            # named by nothing)
            "ungated": sorted(m for m in triggers if m not in covered),
            "gated": sorted(m for m in triggers if m in covered)}


# ------------------------------------------------------------ how a gate signals
def _main_returns_only_zero(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "main":
            rets = [n for n in ast.walk(node) if isinstance(n, ast.Return)]
            return all(r.value is None or (isinstance(r.value, ast.Constant) and r.value.value in (0, None))
                       for r in rets)
    return False


def _declared_flags(tree: ast.AST) -> Dict[str, bool]:
    """{flag: required} for every `add_argument` the gate itself declares."""
    out: Dict[str, bool] = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument"
                and node.args and isinstance(node.args[0], ast.Constant)):
            req = any(k.arg == "required" and isinstance(k.value, ast.Constant) and k.value.value is True
                      for k in node.keywords)
            for a in node.args:
                if isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.startswith("-"):
                    out[a.value] = out.get(a.value, False) or req
    return out


def _required_flags(tree: ast.AST) -> List[str]:
    return [f for f, req in _declared_flags(tree).items() if req]


def _module_names(tree: ast.AST) -> Set[str]:
    """Names bound at module level by a plain assignment (constants such as `FIXED`, `R24`)."""
    out: Set[str] = set()
    for node in getattr(tree, "body", ()):
        targets = node.targets if isinstance(node, ast.Assign) else (
            [node.target] if isinstance(node, ast.AnnAssign) else [])
        for t in targets:
            for n in ast.walk(t):
                if isinstance(n, ast.Name):
                    out.add(n.id)
    return out


def _argv_locals(fn: ast.FunctionDef, args: str, consts: Set[str]) -> Set[str]:
    """Locals of `main` fixed by argv alone: bound EXACTLY ONCE in `main`, by a plain `name = expr` whose expr
    reads only the arguments, module constants and other such locals (`planted = a.plant_x or a.plant_y`)."""
    stores: Dict[str, int] = {}
    for n in ast.walk(fn):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            stores[n.id] = stores.get(n.id, 0) + 1
    single = {n.targets[0].id: n.value for n in ast.walk(fn)
              if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
              and stores.get(n.targets[0].id) == 1 and n.targets[0].id != args}
    out: Set[str] = set()
    grew = True
    while grew:
        grew = False
        for name, value in single.items():
            if name not in out and _reads_only_arguments(value, args, consts, out):
                out.add(name)
                grew = True
    return out


def _reads_only_arguments(test: ast.AST, args: str, consts: Set[str], argv_locals: Set[str] = frozenset()) -> bool:
    """True when `test` reads nothing but the parsed-arguments namespace `args`, locals fixed by argv alone,
    module constants and literals, and reads at least one argument: its value is fixed by argv. A call, any other
    local, or anything the run computed makes it False."""
    for n in ast.walk(test):
        if isinstance(n, ast.Name):
            if n.id != args and n.id not in consts and n.id not in argv_locals:
                return False
        elif not isinstance(n, (ast.BoolOp, ast.UnaryOp, ast.Compare, ast.Attribute, ast.Constant,
                                ast.Subscript, ast.Tuple, ast.List, ast.Set, ast.Load, ast.boolop, ast.unaryop,
                                ast.cmpop, ast.expr_context, ast.Slice)):
            return False
    return any(isinstance(n, ast.Name) and (n.id == args or n.id in argv_locals) for n in ast.walk(test))


def _message_pattern(arg: ast.AST) -> Optional[str]:
    """A whole-line regex for what `print(arg)` writes: a literal exactly, an f-string with each formatted part
    matching any text on the line. Anything else gives no pattern (the refusal is then not recognised)."""
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        return re.escape(arg.value)
    if isinstance(arg, ast.JoinedStr):
        parts = []
        for v in arg.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                parts.append(re.escape(v.value))
            elif isinstance(v, ast.FormattedValue):
                parts.append(r"[^\n]*?")
            else:
                return None
        return "".join(parts)
    return None


def _arg_refusals(tree: ast.AST) -> List[str]:
    """F118 / CL-956: the messages `main` prints when it REFUSES ON ITS OWN ARGUMENTS, as whole-line regexes.

    A branch counts only when (1) its condition reads nothing but the parsed arguments (and module constants), so
    argv alone decides it, and (2) its body is print calls and then `return 2`. A refusal on a value the run
    computed (a pre-registration hash, a blob pin, a missing store) has a condition reading a local and is never
    listed: it stays a failing RED (CL-997). Only the first line of each printed message is kept."""
    consts = _module_names(tree)
    out: List[str] = []
    for fn in ast.walk(tree):
        if not (isinstance(fn, ast.FunctionDef) and fn.name == "main"):
            continue
        args = None
        for node in ast.walk(fn):
            if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                    and isinstance(node.value, ast.Call) and getattr(node.value.func, "attr", "") == "parse_args"):
                args = node.targets[0].id
        if args is None:
            continue
        derived = _argv_locals(fn, args, consts)
        for node in ast.walk(fn):
            if not (isinstance(node, ast.If) and node.body
                    and _reads_only_arguments(node.test, args, consts, derived)):
                continue
            *prints, last = node.body
            if not (isinstance(last, ast.Return) and isinstance(last.value, ast.Constant) and last.value.value == 2):
                continue
            if not prints or not all(isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)
                                     and getattr(s.value.func, "id", "") == "print" and s.value.args
                                     for s in prints):
                continue
            pat = _message_pattern(prints[0].value.args[0])
            if pat is not None:
                out.append(pat.split(re.escape("\n"))[0])
    return out



def _string_exit(stmt: ast.AST) -> Optional[ast.AST]:
    """The message of `raise SystemExit(<msg>)` or `sys.exit(<msg>)` / `exit(<msg>)`, else None. Only a STRING
    message counts (a literal or an f-string): Python writes it to stderr and exits 1. A number is an exit code."""
    call = None
    if isinstance(stmt, ast.Raise) and isinstance(stmt.exc, ast.Call) and getattr(stmt.exc.func, "id", "") == "SystemExit":
        call = stmt.exc
    elif (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
          and ast.unparse(stmt.value.func) in ("sys.exit", "exit")):
        call = stmt.value
    if call is None or len(call.args) != 1 or call.keywords:
        return None
    arg = call.args[0]
    if isinstance(arg, ast.JoinedStr) or (isinstance(arg, ast.Constant) and isinstance(arg.value, str)):
        return arg
    return None


def _exit_refusals(tree: ast.AST) -> List[str]:
    """F118 / CL-1094 D4: the messages `main` EXITS WITH (exit 1) when it refuses on its own arguments, as whole-line
    regexes: the `raise SystemExit("<message>")` idiom `_arg_refusals` (print, then `return 2`) does not read.

    The same two conditions as CL-956: the branch's condition reads nothing but the parsed arguments, argv-fixed
    locals and module constants, and its body is print calls and then a string exit. A refusal on a value the run
    computed stays a failing RED (CL-997); an exit with a number or no message is never listed. Only the first line
    of each message is kept, and the list is read only on exit 1 (`refused_on_arguments`)."""
    consts = _module_names(tree)
    out: List[str] = []
    for fn in ast.walk(tree):
        if not (isinstance(fn, ast.FunctionDef) and fn.name == "main"):
            continue
        args = None
        for node in ast.walk(fn):
            if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                    and isinstance(node.value, ast.Call) and getattr(node.value.func, "attr", "") == "parse_args"):
                args = node.targets[0].id
        if args is None:
            continue
        derived = _argv_locals(fn, args, consts)
        for node in ast.walk(fn):
            if not (isinstance(node, ast.If) and node.body
                    and _reads_only_arguments(node.test, args, consts, derived)):
                continue
            *prints, last = node.body
            msg = _string_exit(last)
            if msg is None:
                continue
            if not all(isinstance(st, ast.Expr) and isinstance(st.value, ast.Call)
                       and getattr(st.value.func, "id", "") == "print" for st in prints):
                continue
            pat = _message_pattern(msg)
            if pat is not None:
                out.append(pat.split(re.escape("\n"))[0])
    return out

def signal_of(src: str) -> dict:
    """Static: can this gate's exit code carry a verdict, and with what argv?"""
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        return {"kind": ERROR, "why": f"does not parse: {exc.msg}"}
    if not _EXIT_MAIN.search(src):
        return {"kind": NO_SIGNAL, "why": "no exit(main()): the exit code is not the gate's verdict"}
    if _main_returns_only_zero(tree):
        return {"kind": NO_SIGNAL, "why": "every return in main is 0 or None: it cannot exit RED"}
    unmet = [f for f in _required_flags(tree) if f not in DATE_FLAGS]
    if unmet:
        return {"kind": NEEDS_ARGS, "why": f"requires {', '.join(unmet)}"}
    # Only flags the gate DECLARES (measured 2026-10-20: two gates name
    # "--run-on" in a CHILD's argv, and passing it to them read RED on an
    # argparse error, which is not their verdict).
    declared = _declared_flags(tree)
    dates = [f for f in DATE_FLAGS if f in declared]
    return {"kind": "RUN", "date_flags": dates, "arg_refusals": _arg_refusals(tree),
            "exit_refusals": _exit_refusals(tree)}


# ------------------------------------------------------------ running
def kill_tree(pid: int) -> None:
    """End a process AND its descendants, by PID (never by image name)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
    else:
        import signal
        try:
            os.killpg(os.getpgid(pid), signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


def _default_runner(argv: Sequence[str], cwd: str, timeout: int) -> dict:
    """Output to a FILE, never a pipe, and the whole tree killed at the
    timeout: measured 2026-10-20, a gate that leaves a child holding its
    output pipe hung `subprocess.run(timeout=...)` for three days, because the
    timeout kills only the direct child and then waits on the pipe."""
    import tempfile
    from adaptive_apex.governance import scratch
    # CL-358: a gate never inherits a repository-locating git variable
    env = git_env.scrubbed(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    t0 = time.monotonic()
    # CL-664 (F161): the gate and every child it spawns make their scratch under
    # ONE root this run owns, removed when the run ends, killed or not; a root
    # whose runner died is swept by the next run (scratch.scoped_root)
    with scratch.scoped_root(scratch.GATE_PREFIX) as root, tempfile.TemporaryFile() as out:
        env = scratch.child_env(env, root)
        # F22 / CL-1010: the gate and its descendants never replace an existing record under
        # `artifacts/` or `data/runs/` of the tree they run in; their bytes go to this run's scratch
        from adaptive_apex.governance import record_shield
        env = record_shield.child_env(env, Path(root) / "record_shield", cwd)
        try:
            kw = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt"
                  else {"start_new_session": True})
            p = subprocess.Popen(list(argv), cwd=cwd, stdout=out, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, env=env, **kw)
        except OSError as exc:
            return {"rc": "error", "seconds": 0, "tail": f"{type(exc).__name__}: {exc}"}
        try:
            rc = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            kill_tree(p.pid)
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
            rc = None
        out.seek(0)
        whole = out.read()[-OUT_KEEP_BYTES:].decode("utf-8", errors="replace")
        tail = whole[-1200:].strip()
    # CL-474: `out` is the whole output (its last OUT_KEEP_BYTES), read by `run_gates` for an
    # accepted gate's RED clauses and never kept on the result
    return {"rc": rc, "seconds": round(time.monotonic() - t0, 1),
            "tail": "TIMEOUT; " + tail[-500:] if rc is None else tail[-600:], "out": whole}


def refused_on_arguments(r: dict, arg_refusals: Sequence[str] = (),
                         exit_refusals: Sequence[str] = ()) -> Optional[str]:
    """F118 / CL-956: the line of an exit-2 tail that IS one of the gate's own argument refusals (`signal_of`'s
    `arg_refusals`, whole-line match), else None. F118 / CL-1094 D4: likewise the line of an exit-1 tail that IS one
    of its `exit_refusals` (`raise SystemExit("<message>")`); each list is read only on its own exit code."""
    pats = arg_refusals if r.get("rc") == 2 else exit_refusals if r.get("rc") == 1 else ()
    if not pats:
        return None
    for line in str(r.get("tail") or "").splitlines():
        s = line.strip()
        if any(re.fullmatch(p, s) for p in pats):
            return s
    return None


def read_run(r: dict, arg_refusals: Sequence[str] = (), exit_refusals: Sequence[str] = ()) -> str:
    if r.get("rc") is None:
        return TIMEOUT
    # F118 / CL-543: an argparse usage exit gave no verdict, so it is NEEDS_ARGS and never a RED. A gate
    # that checks its own arguments after parsing (`ap.error`) is invisible to `signal_of`, which reads
    # only `required=True`: mc_cl172_frozen_stop and mc_cl199_forward_stopout read RED that way.
    if r.get("rc") == 2 and "usage:" in str(r.get("tail") or ""):
        return NEEDS_ARGS
    # F118 / CL-956: a gate that refuses on its OWN ARGUMENTS after parsing (a branch of main reading only the
    # parsed arguments, printing, then `return 2`) gave no verdict either. Only a line that IS one of those
    # messages counts; a refusal on anything the run computed has no such branch and stays RED (CL-997).
    # F118 / CL-1094 D4: the same for an exit 1 whose tail line IS one of its `raise SystemExit("...")` refusals
    if refused_on_arguments(r, arg_refusals, exit_refusals) is not None:
        return NEEDS_ARGS
    if r.get("rc") == "error" or r.get("rc") == HARNESS_ERROR_RC:
        return ERROR
    return GREEN if r["rc"] == 0 else RED


def run_gates(release_root: Path, selection: dict, *, python: str, on: str,
              runner: Optional[Callable] = None, timeout: int = TIMEOUT_S, workers: int = WORKERS,
              slots=None, cap: int = BUDGETED_CONCURRENCY,
              on_result: Optional[Callable[[str, dict], None]] = None,
              guard: Optional[Callable[[str], object]] = None,
              before: Optional[Callable[[str], Optional[dict]]] = None) -> dict:
    """Run each selected gate INSIDE the release and read the result.

    CL-423 (C): a BUDGETED gate runs only while it holds a cross-session slot
    (`gate_slot` in `slots`, default `slot_dir()`), and the budgeted gates
    have their own pool of at most `cap` workers, so a budgeted gate waiting
    for a slot never holds up the other gates; the total stays `workers`.
    With an injected `runner` and no `slots`, no slot is taken (a test seam,
    like `attr_f`).

    F140 / CL-573: `on_result(gate, result)` is told each result as it is known, so the
    caller can keep it past a kill. It may be called from a worker thread and it never
    breaks the run.

    F140 / CL-592 (c): `guard(gate)` is a context manager held around a gate's run (the
    close passes `gate_verdicts.in_flight`, one run per closure key across sessions), and
    `before(gate)`, asked inside it, may return a result read from the record, which is
    then used instead of running: a peer that ran the same bytes meanwhile is believed."""
    run = runner or _default_runner
    if slots is None and runner is None:
        slots = slot_dir()
    results: Dict[str, dict] = {}
    collapsed: Dict[str, str] = {}                      # F236 / CL-1004: gate -> why its fresh leg collapsed
    refusals: Dict[str, tuple] = {}                     # F118 / CL-956: gate -> its argument-refusal patterns

    def tell(gate: str, result: dict) -> None:
        if on_result is not None:
            try:
                on_result(gate, result)
            except Exception as exc:                    # noqa: BLE001 - a record never stops a gate
                print(f"  gate record: {gate} not written ({type(exc).__name__}: {exc})", flush=True)

    todo = []
    for g, why in selection["gates"].items():
        src_path = release_root / g
        if not src_path.is_file():
            results[g] = {"verdict": ERROR, "why": "selected but absent from the release", "selected_for": why}
            tell(g, results[g])
            continue
        sig = signal_of(src_path.read_text(encoding="utf-8", errors="replace"))
        if sig["kind"] != "RUN":
            results[g] = {"verdict": sig["kind"], "why": sig["why"], "selected_for": why}
            tell(g, results[g])
            continue
        argv = [python, g]
        for f in sig["date_flags"]:
            argv += [f, on]
        # F236 / CL-1004: a run day that collapses the gate's fresh seed into a fixed one is NAMED on its
        # result (no verdict changes; a missing fresh leg is recorded, not failed)
        if sig["date_flags"]:
            from adaptive_apex.governance import r24_seeds as _rs
            _col = _rs.collision_on(_rs.r24_of_source(src_path.read_text(encoding="utf-8", errors="replace")), on)
            if _col:
                collapsed[g] = _col
        refusals[g] = (tuple(sig.get("arg_refusals") or ()),     # F118 / CL-956
                       tuple(sig.get("exit_refusals") or ()))    # F118 / CL-1094 D4
        todo.append((g, argv, why))

    def one(item):
        import contextlib as _cl
        cm = _cl.nullcontext()
        if guard is not None:
            try:
                cm = guard(item[0])
            except Exception as exc:                    # noqa: BLE001 - a guard never stops a gate
                print(f"  gate guard: {item[0]} not held ({type(exc).__name__}: {exc})", flush=True)
        with cm:
            if before is not None:
                try:
                    hit = before(item[0])
                except Exception:                       # noqa: BLE001 - a record read never stops a gate
                    hit = None
                if hit is not None:
                    print(f"  gate {item[0]}: {hit.get('verdict')} read from the record (same bytes ran meanwhile)",
                          flush=True)
                    return item[0], {**hit, "selected_for": item[2]}
            return _run_one(item)

    def _run_one(item):
        g, argv, why = item
        budget = GATE_BUDGETS_S.get(g, timeout)     # CL-423: the declared budget, else the default
        extra = {}
        if g in GATE_BUDGETS_S and slots is not None:
            t0 = time.monotonic()
            with gate_slot(slots, cap=cap, label=g, poll=SLOT_POLL_S) as slot:
                extra = {"slot": slot, "slot_wait_s": round(time.monotonic() - t0, 1)}
                r = run(argv, str(release_root), budget)
        else:
            r = run(argv, str(release_root), budget)
        r = dict(r)
        out = r.pop("out", None)
        verdict = read_run(r, *refusals.get(g, ((), ())))
        refused = refused_on_arguments(r, *refusals.get(g, ((), ())))
        if verdict == NEEDS_ARGS and refused is not None:
            extra["why"] = f"refused on its own arguments: {refused}"
        if g in AR.ACCEPTED and verdict == RED:
            # CL-474: which clauses an accepted gate's RED is on, by its entry's own reader;
            # a runner that kept no output reads no clause, so the gate is not accepted
            extra["red_clauses"] = AR.red_clauses(g, out) if out is not None else None
        # F118 / CL-535: one flushed line per finished gate, so a working close is told from a dead one
        print(f"  gate {g}: {verdict} rc {r.get('rc')} in {r.get('seconds')} s", flush=True)
        res = {"verdict": verdict, "argv": argv[1:], "selected_for": why,
               "budget_s": budget, **extra, **r}
        if g in collapsed:
            res["fresh_collapsed"] = collapsed[g]
        tell(g, res)
        return g, res

    # F118 / CL-469: a SOLO gate never runs beside another gate of this batch; it waits
    # for the pools below to finish, then the solo gates run one at a time
    solo = [t for t in todo if t[0] in SOLO_GATES]
    todo = [t for t in todo if t[0] not in SOLO_GATES]
    budgeted = [t for t in todo if t[0] in GATE_BUDGETS_S]
    plain = [t for t in todo if t[0] not in GATE_BUDGETS_S]
    workers = max(1, workers)
    if budgeted and plain and workers > 1:
        # CL-423 (C): the budgeted gates' own pool; the rest share what is left
        nb = max(1, min(cap, BUDGETED_PER_RUN, workers - 1, len(budgeted)))
        with ThreadPoolExecutor(max_workers=nb) as eb, \
                ThreadPoolExecutor(max_workers=workers - nb) as ep:
            futs = [eb.submit(one, t) for t in budgeted] + [ep.submit(one, t) for t in plain]
            for f in futs:
                g, res = f.result()
                results[g] = res
    else:
        n = min(workers, max(1, cap)) if budgeted else workers
        with ThreadPoolExecutor(max_workers=n) as ex:
            for g, res in ex.map(one, todo):
                results[g] = res
    for t_ in solo:
        g, res = one(t_)
        results[g] = {**res, "scheduled": "SOLO"}
    # F118 / CL-1099, R-CL1099-1 (PROVISIONAL, O3b): a gate that died on a MemoryError gave no verdict on its code.
    # It is rerun ONCE, alone, after every pool (at most MEMORY_RERUNS a release run, in gate-name order); the
    # rerun's verdict stands, the first death recorded beside it. A second memory death, or one past the cap,
    # reads ERROR: it fails as TIMEOUT does, and is never GREEN and never a code RED.
    by_item = {t[0]: t for t in todo + solo}
    budget_left = MEMORY_RERUNS
    for g in sorted(results):
        res = results[g]
        if res.get("verdict") != RED or not died_on_memory(res.get("rc"), res.get("tail")):
            continue
        first = {"first_last_line": _last_line(res.get("tail")), "first_seconds": res.get("seconds")}
        if budget_left <= 0 or g not in by_item:
            results[g] = {**res, "verdict": ERROR, "memory_rerun": first,
                          "why": f"died on memory; the release run's rerun budget ({MEMORY_RERUNS}) was spent"}
            print(f"  gate {g}: ERROR (died on memory; rerun budget spent)", flush=True)
            tell(g, results[g])
            continue
        budget_left -= 1
        print(f"  gate {g}: died on memory; rerun once, alone (CL-1099)", flush=True)
        _g, again = _run_one(by_item[g])
        again = {**again, "memory_rerun": first}
        if again.get("verdict") == RED and died_on_memory(again.get("rc"), again.get("tail")):
            again = {**again, "verdict": ERROR,
                     "why": "died on memory twice (machine commit exhausted, or a leak: unread)"}
            tell(g, again)
        results[g] = {**again, **({"scheduled": "SOLO"} if res.get("scheduled") == "SOLO" else {})}
    return dict(sorted(results.items()))


#: F118 / CL-1099, R-CL1099-1 (O3b): reruns of memory deaths per release run. Chosen a priori: the promotion
#: record holds 5 memory deaths in 22 attempts, at most 2 in one (2026-11-10, 2026-12-04), so 2 is reached
#: and never exceeded on the record; the cap bounds a leaking gate's cost whatever leaks.
MEMORY_RERUNS = 2

_MEMORY_LAST = re.compile(r"(?:^|[.\s])_?(?:Array)?MemoryError\b|\bUnable to allocate\b")


def _last_line(tail) -> str:
    lines = [ln for ln in str(tail or "").strip().splitlines() if ln.strip()]
    return lines[-1].strip()[-200:] if lines else ""


def died_on_memory(rc, tail) -> bool:
    """A non-zero exit whose LAST line is a MemoryError: CPython's `MemoryError` or numpy's
    `_ArrayMemoryError: Unable to allocate ...` (a MemoryError subclass). Any other last line is not."""
    if rc in (0, None, "error", HARNESS_ERROR_RC):
        return False
    return bool(_MEMORY_LAST.search(_last_line(tail)))


def declared_state(root: Path) -> Dict[str, List[str]]:
    """{gate: [path, ...]} from the commit's own gate-state manifest (CL-424);
    an absent manifest declares nothing."""
    import json
    p = Path(root) / GATE_STATE_MANIFEST
    if not p.is_file():
        return {}
    out: Dict[str, List[str]] = {}
    for e in json.loads(p.read_text(encoding="utf-8"))["entries"]:
        out.setdefault(e["gate"], []).append(e["path"])
    return out


def state_missing(root: Path, declared: Dict[str, List[str]]) -> Dict[str, List[str]]:
    """The declared files the copy the gates ran on does not hold."""
    out = {g: sorted(p for p in ps if not (Path(root) / p).exists()) for g, ps in declared.items()}
    return {g: ps for g, ps in out.items() if ps}


def reading(selection: dict, results: Dict[str, dict],
            missing_state: Optional[Dict[str, List[str]]] = None) -> dict:
    """The verdict on one candidate: FAIL, INCOMPLETE, NONE, UNGATED or PASS,
    in that order (the module docstring says why each). The SELECTION is the
    plan: a result for a gate it did not select is named and never counted.

    F118 / CL-474 (RULED by Hussain, R-CL474-1, ledger addendum 1010): a gate RED by ruling
    reads ACCEPTED, never failing, only when `accepted_reds.judge` accepts its RED clauses
    against its entry in the ONE list the close reads too; the reading names every ACCEPTED gate
    with its ruling id (`accepted`, the stamp's 28.B carried nodes) and keeps the list it applied
    (`accepted_entries`). An entry's gate RED on a clause outside its set stays failing, and the
    clause is named under `accepted_refused`."""
    planned = sorted(selection["gates"])
    verdict = {g: (results.get(g) or {}).get("verdict") for g in planned}
    lacks = missing_state or {}
    state = {g: lacks[g] for g, v in verdict.items() if v in FAILING and lacks.get(g)}
    acc, refused = [], {}
    for g in planned:
        if g in AR.ACCEPTED and verdict[g] in FAILING and g not in state:
            ok, why = AR.judge(g, results.get(g))
            if ok:
                e = AR.ACCEPTED[g]
                acc.append({"gate": g, "ruling": e.ruling, "addendum": e.addendum,
                            "clauses": sorted((results.get(g) or {}).get("red_clauses") or [])})
            else:
                refused[g] = why
    accepted_names = {a["gate"] for a in acc}
    failing = sorted(g for g, v in verdict.items() if v in FAILING and g not in state
                     and g not in accepted_names)
    missing = sorted(g for g, v in verdict.items() if v not in KNOWN)
    by = lambda k: sorted(g for g, v in verdict.items() if v == k)  # noqa: E731
    green = by(GREEN)
    triggers = [m for m in selection["changed_modules"] if m not in HARNESS]
    if failing:
        status = FAIL
    elif missing:
        status = INCOMPLETE
    elif state:
        status = STATE
    elif not triggers and not planned:
        status = NONE
    elif not green:
        status = UNGATED
    else:
        status = PASS
    gated = selection.get("gated", [])
    return {"status": status, "state": state,
            "failing": failing, "accepted": acc, "accepted_refused": refused,
            "accepted_entries": AR.entries_view(),
            "missing": missing, "green": green, "no_signal": by(NO_SIGNAL),
            "needs_args": by(NEEDS_ARGS), "ungated": selection["ungated"],
            "coverage": {"gated": len(gated), "ungated": len(selection["ungated"])},
            "harness_changed": selection["harness_changed"],
            "unplanned": sorted(set(results) - set(planned)),
            "changed_modules": len(selection["changed_modules"]), "selected": len(planned)}


def changed_paths(live: Path, base: str, head: str) -> List[str]:
    out = subprocess.run(["git", "-C", str(live), "diff", "--name-only", f"{base}..{head}"],
                         capture_output=True, text=True, check=True, env=git_env.scrubbed()).stdout
    return [l.strip() for l in out.splitlines() if l.strip()]


def _record_writer(live: Path, release_root: Path, commit: str, on: str, python: str,
                   source: str = "release_gate"):
    """F140 / CL-592 (c): what the release gate and the nightly promotion run is written to the gate-verdict
    record with its closure key, as each gate ends. Write-only: these runs never READ the record, so a
    promotion stays a run on its own commit's bytes (ARCH-06 28.B). Never raises: None when the key cannot be
    computed, and the run goes on unrecorded, as before."""
    try:
        from adaptive_apex.governance import gate_closure as GC
        from adaptive_apex.governance import gate_verdicts as GV
        keys = GC.keys_at(commit, live, root=release_root)
        pid = subprocess.run([python, "-c", "import sys;print('.'.join(map(str,sys.version_info[:3])))"],
                             capture_output=True, text=True, timeout=60).stdout.strip() or None

        def read_blob(c: str, g: str) -> Optional[bytes]:
            r = subprocess.run(["git", "-C", str(live), "show", f"{c}:{g}"], capture_output=True,
                               env=git_env.scrubbed())
            return r.stdout if r.returncode == 0 else None

        def write_one(gate: str, result: dict) -> None:
            GV.write(GV.rows_for({gate: result}, commit=commit, on=on, side="head", read_blob=read_blob,
                                 signal=signal_of, python=pid, keys=keys, source=source))
        return write_one
    except Exception as exc:                            # noqa: BLE001 - a record never stops a release gate
        print(f"  gate record: not kept for this run ({type(exc).__name__}: {exc})", flush=True)
        return None


def gate_release(live: Path, release_root: Path, *, base_commit: Optional[str], head_commit: str,
                 python: str, on: str, runner: Optional[Callable] = None) -> dict:
    """Ruling 1's clause for one candidate. No base (the first release): NONE."""
    if not base_commit:
        return {"status": "NONE", "note": "first release: no previous release to diff against"}
    sel = select(changed_paths(live, base_commit, head_commit), gate_index(release_root))
    write_one = None if runner is not None else _record_writer(live, release_root, head_commit, on, python)
    with repo_watch.watched("release_gates", live):      # CL-358: report mode
        res = run_gates(release_root, sel, python=python, on=on, runner=runner, on_result=write_one)
    lacks = state_missing(release_root, declared_state(release_root))   # CL-424
    return {**reading(sel, res, lacks), "base": base_commit, "head": head_commit,
            "selection": sel, "results": res}
