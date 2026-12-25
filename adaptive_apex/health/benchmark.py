"""I31 HC-BENCHMARK — does the checker catch the NEXT fault of each kind?

THE GAP, NAMED BEFORE THE BUILD (R3). Nothing measured the health checker on a
fault it had not already been shown. Its own drills plant into a toy gate
defined in the runner, and the audit of 2026-10-01 (ledger addendum 496) found
it had caught 2 of the 76 creation-loop faults then logged. A fix design
fitted to those faults held on 8 of 63 claims once it was replayed. What was
missing is a measurement that cannot be fitted: fresh instances.

THE STANDARD (Hussain, 2026-10-02): *"building to make sure next time an error
like the ones in open items pop up, you're the one who catches them."*

WHAT THIS MODULE DOES.

1. Every row of the fault log is assigned a CLASS (`FAULT_CLASS`). A row with
   no class fails `tests/test_health_benchmark.py`, so the benchmark grows with
   the log instead of being fitted to one reading of it.
2. For each plantable class a PLANTER writes a NEW instance of the fault into
   a temporary copy of the estate — a different store, field or module from
   every logged instance (`LOGGED`), in the store's own schema, with values
   drawn from the store's own rows and no marker anywhere.
3. The REAL nightly then runs inside that copy (the runner is
   `scripts/run_health_benchmark.py`) and `judge` compares what it said with
   what it said about an unplanted copy.

WHAT COUNTS AS CAUGHT. An AMBER or RED receipt, a finding or a work order that
NAMES the planted target and that the unplanted control did not raise — and,
where the class has a healthy twin (the same addition WITHOUT the fault), that
the twin did not raise either. An alarm that fires on the healthy twin too is
INDISCRIMINATE and is not a catch: it is the checker reporting that something
is new, not that something is wrong. A change that is visible but not alarmed,
or an alarm that does not name the target, is NOTICED. Anything else is MISSED.
A question the detector gate has not adopted cannot raise an alarm; where it
says it WOULD have, naming the target and not on the twin, the grade is
SHADOW — evidence for the gate, never counted as caught.

FOOTPRINTS. A real fault arrives through the loops' own writes, never as an
edit to history. A plant that rewrites rows of a store under the append-only
tamper check re-bases that check's snapshot in the copy
(`_rebase_tamper_snapshot`), so the tamper check cannot take credit for
catching the PLANTING. File times are preserved for the same reason, except
where the time IS the fault. And a plant that edits code a loop runs re-bases
the loops' start fingerprints in the copy (`_rebase_daemon_fingerprints`): a
loop that really gained that code would have been restarted onto it, so the
running-code question must not fire on the planting — found when it did, on
the first run of planter v2 for the written-never-read class.

PLANTER REVIEW, 2026-10-02 (ledger addendum 504). Three planters did not
represent the logged faults of their class and were rewritten AS THEIR OWN
ACT, with no rule changed beside them: K02 rewrote every row (a real constant
field never un-varies history), K07 planted a store with no writer in code
(every logged instance has a writer and no reader), K13 changed a config file
(the logged instance is changed code). A planter is evidence about the
checker only as far as it is evidence about the faults.

LIMITS, STATED.
- One instance per class per seed. The figure is caught over planted at the
  seeds named, not a rate.
- The class map is a reading of the log (chosen a priori, one line of basis
  per class below). `K00` rows are not plantable: a missing design, a measured
  statistical property of a rule, or a fault that lives at a venue.
- Only the nightly is exercised. The five-minute watcher is not, yet.
- "Names the target" is a substring test on the store, field or module name.

Determinism: no clock is read here. `run_on` and `now` are threaded in, and
every choice comes from the seed.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

# --------------------------------------------------------------------------
# The classes.
# --------------------------------------------------------------------------

#: id -> (name, what the fault IS, in one line).
CLASSES: Dict[str, Tuple[str, str]] = {
    "K01": ("GATE-CANNOT-REJECT",
            "a gate whose record shows it has never come out the other way"),
    "K02": ("CONSTANT-FIELD",
            "a recorded field that carries one value, or nothing, on every row"),
    "K03": ("BUILT-NOT-CALLED",
            "code that is built and tested and that no standing loop reaches"),
    "K04": ("STALE-INPUT",
            "an input that stopped being refreshed and is still being read"),
    "K05": ("TWO-OWNERS-DISAGREE",
            "one fact held in two places that no longer say the same thing"),
    "K06": ("RECORD-CANNOT-REPLAY",
            "a stored verdict its own stored values do not reproduce"),
    "K07": ("WRITTEN-NEVER-READ",
            "a result that is recorded and that nothing consumes"),
    "K08": ("OVERCOUNTED-SERIES",
            "a series whose natural key repeats, so every count on it is inflated"),
    "K09": ("RULED-NOT-BUILT",
            "a requirement the spec states and no code implements"),
    "K10": ("TORN-RECORD",
            "a store left with a half-written row by a non-atomic write"),
    "K11": ("TIME-NOT-THE-DATAS",
            "a row dated later than the data it describes can have closed"),
    "K12": ("REPEAT-FAILURE-NO-MEMORY",
            "the same failure recorded cycle after cycle and escalated by nothing"),
    "K13": ("DAEMON-RUNS-OLD-CODE",
            "a running loop that was not restarted after code it runs changed"),
    "K14": ("JOIN-KEY-ORPHAN",
            "keys in one store that match nothing in the store they join to"),
    "K15": ("CONSERVATION-GAP",
            "units that entered a stage and are neither resolved nor accounted for"),
    "K16": ("SLOT-NEVER-FILLED",
            "a field every row carries and no row has ever filled"),
    "K17": ("DESIGN-ITEM-ABSENT",
            "an item the external protocol reference names whose implementation "
            "nothing running reaches"),
    "K18": ("STAGES-IN-ONE-FUNCTION",
            "a function longer than any ordinary function here, its stages "
            "sharing one frame of locals"),
}

#: The class that is NOT plantable, and why a row sits in it.
K00 = "K00"
K00_REASONS = {
    "design": "a mechanism that was never designed or ruled — there is no "
              "instance to plant, only an absence to argue. Since 2026-10-04 "
              "an absence the EXTERNAL protocol reference names is K17 and "
              "plantable; what stays here is the shape of the estate's own "
              "search space, which no reference names (research note §7)",
    "measured": "a measured statistical property of a rule (power, breadth, "
                "a binding gate) — a research result, not a defect in a record",
    "venue": "the fault lives at the venue or on the live order path and "
             "cannot exist in a copy of the stores",
    "prose": "a document that omits a result — nothing a store can show",
}

#: Fault-log row -> class. Basis: chosen a priori by reading each row's
#: "what happens today" cell against the class definitions above.
#: 2026-10-04: nine K00:design rows moved to K17 — the ones the protocol
#: reference's `faults:` mapping names (CL-14, 29, 34, 41, 44, 57, 58, 59,
#: 89). K00 was "no instance to plant"; a reference item whose module is
#: unreached is now an instance. The seven search-space rows stay K00.
FAULT_CLASS: Dict[str, str] = {
    "CL-01": "K07", "CL-02": "K01", "CL-03": "K01", "CL-04": "K03",
    "CL-05": "K00:prose", "CL-06": "K14", "CL-07": "K05", "CL-08": "K08",
    "CL-09": "K08", "CL-10": "K04", "CL-11": "K03", "CL-12": "K09",
    "CL-13": "K00:measured", "CL-14": "K17", "CL-15": "K00:measured",
    "CL-16": "K15", "CL-17": "K05", "CL-18": "K00:measured",
    "CL-19": "K18", "CL-20": "K01", "CL-21": "K09",
    "CL-22": "K00:measured", "CL-23": "K03", "CL-24": "K02", "CL-25": "K09",
    "CL-26": "K07", "CL-27": "K03", "CL-28": "K03", "CL-29": "K17",
    "CL-30": "K05", "CL-31": "K00:measured", "CL-32": "K00:design",
    "CL-33": "K00:design", "CL-34": "K17", "CL-35": "K00:design",
    "CL-36": "K06", "CL-37": "K05", "CL-38": "K08", "CL-39": "K01",
    "CL-40": "K07", "CL-41": "K17", "CL-42": "K03", "CL-43": "K06",
    "CL-44": "K17", "CL-45": "K09", "CL-46": "K00:design",
    "CL-47": "K05", "CL-48": "K07", "CL-49": "K06", "CL-50": "K07",
    "CL-51": "K03", "CL-52": "K03", "CL-53": "K07", "CL-54": "K09",
    "CL-55": "K16", "CL-56": "K02", "CL-57": "K17",
    "CL-58": "K17", "CL-59": "K17", "CL-60": "K06",
    "CL-61": "K10", "CL-62": "K11", "CL-63": "K12", "CL-64": "K10",
    "CL-65": "K00:measured", "CL-66": "K12", "CL-67": "K12",
    "CL-68": "K00:measured", "CL-69": "K06", "CL-70": "K06",
    "CL-71": "K00:venue", "CL-72": "K11", "CL-73": "K00:venue",
    "CL-74": "K00:design", "CL-75": "K00:design", "CL-76": "K00:measured",
    "CL-77": "K00:design", "CL-78": "K16", "CL-79": "K06", "CL-80": "K02",
    "CL-81": "K02", "CL-82": "K14", "CL-83": "K11", "CL-84": "K04",
    "CL-85": "K10", "CL-86": "K13", "CL-87": "K15",
    "CL-88": "K05",    # two owners of one ledger, one assuming exclusive access
    "CL-89": "K17",   # no notifier exists at all (addendum 536): an absence of
                             # a mechanism, no store to plant a fresh instance in
    # 2026-10-05, the diagnosis build's own flaws (addenda 567-576):
    "CL-90": "K12",          # a harness that raised on every cell, read as health: a
                             # repeat failure with no memory — the all-RAISED run
    "CL-91": "K00:measured", # the power line's reading is a research result about
                             # the instrument, not a store defect
    "CL-92": "K00:design",   # the reverse arch-drift lens does not exist (I51)
    "CL-93": "K00:design",   # the sitting cap / provisional age receipt (I52)
    "CL-94": "K00:design",   # an independent validator is a governance absence
    "CL-95": "K05",          # four owners of one boundary, none recorded
    "CL-96": "K03",          # built contracts no caller passes
    "CL-97": "K17",          # a protocol item the reference names, nothing implements
    "CL-98": "K09",          # a ruling no code enforces
    "CL-99": "K03",          # built modules nothing running reaches
    "CL-100": "K10",         # concurrent appends tear and lose rows: a torn record
    # the concurrent session's rows of 2026-10-05, classed so the pin holds:
    "CL-101": "K06",         # a BUILT claim checked against content HEAD no longer has
    "CL-102": "K00:design",  # a tool's write path rewrites a config file: no store to plant in
    "CL-103": "K00:design",  # a commit method that synthesises the ledger: process, not store
    "CL-104": "K00:design",  # the checker's own unvetted component list: a detector of unknown precision
    "CL-105": "K00:design",  # the sitting's reader cannot see self-resolutions: a routing rule, no store to plant in
    "CL-106": "K00:design",  # provenance a constant claims from an owner that does not carry it: source text, no store
    "CL-107": "K00:design",  # a register row read with its columns shifted: the parser's own grammar, no store
    "CL-108": "K00:design",  # the fix loop's detector matches a gap class by prefix: a matching rule, no store
    "CL-109": "K00:design",  # an analyzer whose key merges distinct trials: a detector's key, no store to plant in
    "CL-110": "K00:design",  # the append-only monitor's byte-prefix rule: a comparison rule, no store
    "CL-111": "K00:design",  # a grader that finds its BUILT token in prose: a matching rule, no store
    "CL-112": "K00:design",
    # CL-113 (L09, addendum 609): the screen trial id is
    # SCREEN-{instrument}-{shape}-{date}-01, so the EFFECT is absent from
    # the key and 10 of 16 effects inherit a verdict computed on another
    # rule's positions. K08 because the mechanism K08 names IS this one —
    # a series whose NATURAL KEY REPEATS where it must be unique. Stated
    # so a reader is not misled: K08's line says counts come out
    # INFLATED and here they come out DEFLATED (9,542 screens where 16
    # effects per cell were looked at, and one trial credited with
    # several rules' decisions). NOT K00 — all four K00 reasons are
    # explicitly "no instance to plant", and this one is plantable: add a
    # second effect of a shape already screened that day and see whether
    # anything notices the inherited verdict.
    "CL-115": "K09",  # rulings cited as binding with no ledger entry or verbatim text: CL-12's class, F21 (addendum 612)
    "CL-113": "K08",  # a check asserting exclusive use of a shared counter: a test's own assumption, no store
    # The freeze board is WRITTEN every night (data/health/freeze_board.json)
    # and nothing consumes it: `board_line` goes to the daemon's stdout from
    # run_health_checker.py:529 — the line BEFORE run_full_assurance is called
    # — so FREEZE BOARD appears 0 times in full_assurance_report.txt and never
    # reaches the digest's full_assurance_report.json either; and no question
    # grades freeze state (the four H32.<loop>.not_frozen measure LEARNER
    # staleness, a different sense of the word). NOT K03: the board IS called,
    # by all three loop gates, which is the half that works. NOT K01: the gate
    # can reject, it has simply never earned the authority, which is ruled
    # behaviour under R-7.
    "CL-114": "K07",
    # CL-116 (L12, 2026-10-07): the order-race harness's `_classify` reads
    # `venue.accepted_count >= 2` as DOUBLE_SEND, so a cancelled-UNFILLED
    # entry followed by a re-entry — one position, never two — is a double
    # send. Reachable only once F1 was fixed (73 exhaustive schedules moved
    # STUCK->DOUBLE_SEND, every one at venue quantity <= one order). K00:design
    # like CL-108/109/111: a detector's classification rule, no store to plant
    # in; the harness is the check, and R3 forbids repairing it in the act
    # that moved its verdict.
    "CL-116": "K00:design",
    # CL-128 (L17 / F18, 2026-10-07): `robustness_gate.assemble`'s contract
    # says a "never" MinTRL reaches the door as None -> CANNOT_EVALUATE; the
    # loop passes inf and the door reads FAILED (893 recorded rows). K05:
    # two owners of one value disagree, and the store carries the instance.
    "CL-128": "K05",
    # CL-120..122 (F23 / L19, addendum 615 — CL-64's triangular check).
    # CL-120: a judged trial carries no fingerprint of the bytes it was scored
    # on while the `.US` caches it read are restated on refresh (25 of 62
    # measured). K06: the stored verdict cannot be reproduced from what is
    # stored, and the cache pair carries the instance.
    "CL-120": "K06",
    # CL-121 (a partial fill latches ERROR) and CL-122 (two live runners on
    # one account): both live on the live order path and cannot exist in a
    # copy of the stores — K00:venue, as CL-71 and CL-73.
    "CL-121": "K00:venue",
    "CL-122": "K00:venue",
    # CL-117 (F27-FAULT-INTAKE): the fault log has no intake door — nine
    # near-duplicate appliers, no conformance check on a row at write time,
    # unaided cluster assignment. K00 because there is NO INSTANCE TO PLANT:
    # the defect is the ABSENCE of a door, and a planter cannot add a missing
    # tool to a copy of the estate and then ask whether the nightly noticed.
    # Not K09 (RULED-NOT-BUILT) — no ruling states this door should exist; it
    # is the estate's own search-space shape, which is what K00:design covers.
    # **Logging CL-117 without this entry took test_health_benchmark RED — the
    # exact defect CL-117 itself cites (CL-114 did the same two days ago). The
    # fault reproduced itself at the moment of being logged.**
    "CL-117": "K00:design",
    # CL-129 (L17 / F18, 2026-10-07): the protocol lens reads a module the
    # reach census never saw as REACHED. K04, a stale input: the census is
    # older than the tree it is read against; plantable by adding a module
    # after the census and grading an item that names it.
    "CL-129": "K04",
    # CL-118 (L14, 2026-10-07): the counterfactual re-judge names its spawns
    # with Python's per-process hash() and the pid - an id rule, no store to
    # plant in.
    "CL-118": "K00:design",
    # CL-119 (L14, 2026-10-07; found by the -86 session): `_batch_station`
    # grades four questions GREEN on a module file and a batch file existing,
    # never reading the station's output - a gate that cannot come out the
    # other way while its function has no caller (CL-52). K01's shape, but a
    # monitor's rule with no store to plant in, so K00:design like CL-108..111.
    "CL-119": "K00:design",
    # CL-123 (F11 / L18, addendum 616): both regime loops silent since
    # 2026-08-26 / 2026-09-01 and read as the current regime — an input that
    # stopped being refreshed and is still being read. The call logs carry
    # the instance.
    "CL-123": "K04",
    # (F27 door, addendum 626 section 7): two cross-asset panels under one
    # name, each true to its own script - two owners of one value; the two
    # files carry the instance.
    "CL-130": "K05",
    # (F27 door, addendum 626 section 7): the liveness census claims every
    # store the loops fill and walks data/ only - class as chosen by the
    # finding session.
    "CL-131": "K09",
    # (F27 door): the rulings sitting routes on a substring of the
    # Needs-a-ruling cell - a matching rule with no store to plant in,
    # CL-111's class.
    "CL-132": "K00:design",
    # (F27 door): the ledger stager's travelling report keys on new headings,
    # so notes inside closed blocks are unreported - a report rule with no
    # store to plant in.
    "CL-133": "K00:design",
    # a seed rule in two harnesses - no store to plant in
    "CL-134": "K00:design",
    # a scheduling race in a harness - no store to plant in while every dial
    # reads 0.0
    "CL-135": "K00:design",
    # a gate plant's bar judged on one shuffle - a check rule with no store to
    # plant in
    "CL-136": "K00:design",
    # the _soft docstring and the vix scale constant disagree on whether the
    # term is soft
    "CL-137": "K05",
    # the duplicate-number gate cannot reject a collision made by a heading
    # corrected in place
    "CL-138": "K01",
    # a gate's calibration constant disagrees with the estate's own
    # measurement of the quantity it claims to reproduce
    "CL-139": "K05",
    # a cell's holdout read count, held by the row's own note and by the
    # store, no longer the same thing
    "CL-140": "K05",
    # a statistic's definition held by its primary source and by the code, no
    # longer the same thing
    "CL-141": "K05",
    # a ratified exclusion whose only implementation sits behind an unreached
    # caller
    "CL-142": "K09",
    # a ruled table that does not cover the population its consumer iterates
    "CL-143": "K16",
    # an in-place ledger correction came back line-merged; append-only checks
    # see no loss and pass
    "CL-144": "K10",
    # a check's docstring and its behaviour disagree on whether an existing
    # artifacts/ script is missing
    "CL-145": "K05",
    # a governance record re-rendered whole: content intact, SHAPE destroyed,
    # every lost-line monitor passing
    "CL-146": "K10",
    # a loader keyed on the registry instrument while the declared research
    # series is another symbol: the join finds nothing and reports it as an
    # absence
    "CL-147": "K14",
    # the ledger's commit path cannot reject an addendum whose cited evidence
    # is not in the commit
    "CL-148": "K01",
    # the estimator reads rho_proxy as names moving together; the panel
    # defines it as one day's variance ratio
    "CL-149": "K05",
    # promotion_judge's demote/retire routes: built, tested, no standing loop
    # calls them
    "CL-150": "K03",
    # the register's committed byte form (LF) and the tool that regenerates it
    # (platform newline) disagree
    "CL-151": "K05",
    # ISUS registry fee and measured fee hold one fact and disagree
    "CL-152": "K05",
    # the same executor access error recorded cycle after cycle and escalated
    # by nothing
    "CL-153": "K12",
    # the ratified Stage-1 done-measures exist and nothing scores them
    "CL-154": "K09",
    # the ledger's natural key (addendum number 535) repeats
    "CL-155": "K08",
    # the fx test's pinned count and the live universe disagree
    "CL-156": "K05",
    # the opportunity replay and G03's figure hold one count and disagree
    "CL-157": "K05",
    # a condition's natural key repeats across open work orders
    "CL-158": "K08",
    # the status row count and the dispositions hold one fact and disagree
    "CL-159": "K05",
    # a BUILT claim credited to a commit that does not contain the work:
    # verification satisfied by any same-day touch of a shared file
    "CL-160": "K06",
    # a register row whose own cells cannot be split by any reader but one,
    # and the unsafe-row list misses two of five
    "CL-161": "K06",
    # the spec's verdicts table and T-R14 give different final routes for a
    # score fall with no dial crossed; the code implements the table
    "CL-162": "K05",
    # a check named for the promotion judge, GREEN on all 46 runs, whose input
    # cannot carry two of the five states it grades
    "CL-163": "K01",
    # the ratified traded instrument (ISUS, GBP share class) and SERIES_SPEC's
    # research series (SPY.US, USD) are one holding described two ways
    "CL-164": "K05",
    # composer refusal type and the haircut's raise disagree; the loop catches
    # only the composer's
    "CL-165": "K05",
    # fold_clusters --check vs the intake door: partly-folded is NOT OK to one
    # and written by the other
    "CL-166": "K05",
    # tracked live stores rewound by a whole-tree git op: a store left wrong
    # by a non-atomic write (F52, addendum of 2026-10-08)
    "CL-167": "K10",
    # D7 section 4 rules regime/sizing/decay adaptation Stage-1 testable; no
    # generator proposes in it
    "CL-168": "K09",
    # a stage-record act whose (strategy, day) key matches no act on the
    # verdict ledger
    "CL-169": "K14",
    # a monitor reading the oldest rows of a store that outgrew its read cap:
    # the newest rows are never read
    "CL-170": "K04",
    # the expanding-window regime threshold drifts and no mechanism can act on
    # the cause
    "CL-171": "K09",
    # the per-strategy risk ladder steps against a stop-out it never reaches;
    # 0 of 57 real cells engage
    "CL-172": "K01",
    # the cited-evidence check reads the stale shared index instead of HEAD
    "CL-173": "K04",
    # live bot submits no exit; venue-held stop absent (residue of L19.c /
    # L23.b)
    "CL-174": "K00:venue",
    # venue_guard.classify_outage has no caller; no neutral probe (L19.d)
    "CL-175": "K03",
    # reconcile_cash never given a ledger_cash; no local cash ledger (L19.b)
    "CL-176": "K03",
    # zero fill confirmed FLAT on the order's own field only, no fill-record
    # corroboration (L12.b)
    "CL-177": "K00:venue",
    # alerts read no lifecycle ERROR/HALT state (L12.c)
    "CL-178": "K07",
    # IBKR client-id echo not modelled; lost-submit adoption fail-closed
    # (L19.e)
    "CL-179": "K00:venue",
    # OVERFILLED fills have no owner; pass to the full-fill path (L23.f)
    "CL-180": "K00:venue",
    # race harness classes WORKING partial as DIVERGED; triangle greps stale
    # literals (L23.d/e)
    "CL-181": "K05",
    # venues without registered session calendars read UNDETERMINED and lose
    # the newest bar (L04.b/L31.a)
    "CL-182": "K09",
    # 134 legacy _ohlcv sidecars raise ProvenanceMalformed and are never
    # refetched (L31.b)
    "CL-183": "K04",
    # no loop passes development_bars to ScreenRecord; reserve_dated has no
    # production caller (L03.c)
    "CL-184": "K03",
    # loop_kk_queue splits raw bars where the boundary owner splits
    # label-filtered returns (L03.a)
    "CL-185": "K05",
    # five modules read t0_parity.SERIES_SPEC by hand (L33.b)
    "CL-186": "K05",
    # held book's ISUS co-movement series undecided (research object vs trade
    # route) (L41.b)
    "CL-187": "K00:design",
    # R-F57's three pre-registered experiments not run (L41.c)
    "CL-188": "K09",
    # SHAPE_STATISTIC declares 7 of 11 shapes; 4 SPEC SILENT (L09.b)
    "CL-189": "K09",
    # shape_hunt / look_ledger reached by no loop (L22.a)
    "CL-190": "K03",
    # timing-permutation leak reading not run on the sealed plant store's real
    # pairs; CL-29 named not closed (L28.a)
    "CL-191": "K17",
    # R-CL-18's MinTRL-sized rolling holdout unbuilt (L28.d/L32.c)
    "CL-192": "K09",
    # PBOResult.stochastic_dominance kept beside first_order_dominance;
    # retirement not taken (L32.b)
    "CL-193": "K05",
    # regime loops record input staleness (panel-stalled, seed_gap_days) that
    # nothing grades (L24.b/c)
    "CL-194": "K04",
    # run_regime_proposals sweep not scheduled; measure 7 will go STALE
    # (L42.b)
    "CL-195": "K03",
    # sitting drops a ledger RULINGS line that leads 'none ...' even when it
    # raises one (629)
    "CL-196": "K07",
    # signal-to-fill latency never computed per venue; ratified horizon rule
    # waits on it (addendum 665)
    "CL-197": "K09",
    # COST DRIFT joins measured rows to the registry on a suffix-normalised
    # key that misses bare fx symbols
    "CL-198": "K14",
    # the forward stop-out re-fits R-CL-16 on the forward path and the
    # calculator refuses a non-positive mean, so it cannot retire a dead edge
    # (0.000-0.003 caught)
    "CL-199": "K01",
    # the judge drops ClusteredTrials.method: R-CL-18 rules the clustering
    # choice logged and no judged row carries it
    "CL-200": "K09",
    # emit_seq.txt torn read resets the monotone counter (l_emitter._next_seq)
    "CL-201": "K10",
    # R-CL-16's limit: simple returns fed to path_risk, which reads log
    # returns (two owners disagree on the input's unit)
    "CL-202": "K05",
    # the size of a statistical test on a world class its gate never sampled;
    # a research result, no record instance to plant
    "CL-203": "K00:measured",
    # a gate rewrites its committed artifact on every run, so the record a
    # ledger addendum cites and the file on disk stop agreeing
    "CL-204": "K05",
    # artifacts/ append-only rule enforced nowhere; gates rewrite cited
    # records
    "CL-205": "K09",
    # a grid whose unused parameter repeats each distinct config, so the
    # family's trial count is doubled
    "CL-206": "K08",
    # a cost block's round trip (one BUY leg) and T2's dial (both legs)
    # disagree by exactly 2x for one instrument
    "CL-207": "K05",
    # per-fill vs round-trip pairing in forward cost tests
    "CL-208": "K05",
    # budget floor from a constant beside the registry
    "CL-209": "K05",
    # one word, two quantities: T-R14 break-even vs ruled SESOI
    "CL-210": "K05",
    # the pid file is the ruled identity of a loop, the ghost walker
    # identifies by an unanchored command-line match: two owners of one fact
    "CL-211": "K05",
    # a missing data input, its cost measured by the gap fold; no code defect
    # to plant
    "CL-212": "K00:measured",
    # a missing clean data input, its cost measured by the gap fold; no code
    # defect to plant
    "CL-213": "K00:measured",
    # open item for the AUX_FEED kind (F04): a missing input, no instance to
    # plant
    "CL-214": "K00:measured",
    # a planted harness writes a live store it should have redirected (CL-85's
    # class)
    "CL-215": "K10",
    # a measured cost block declares the publication notional for a figure
    # whose own store row states none (two owners of one quantity)
    "CL-216": "K05",
    # two cost size grids, one of which claims in its comment to match the
    # other and shares 2 of 5 sizes
    "CL-217": "K05",
    # the L13 no-op gate reads RED on any edit: the run_start code digest
    # differs by construction
    "CL-218": "K01",
    # cross-rule trial counting reaches no gate: a missing control, measured
    # by simulation, no record instance to plant
    "CL-219": "K00:measured",
    # a constant stream counted as an independent bet in the breadth figure
    "CL-220": "K08",
    # a ruled futures permission the pre-trade gate refuses by type
    "CL-221": "K05",
    # price_window resolves without known_by, so corrections never reach a
    # backtest
    "CL-222": "K05",
    # crypto cell cost is the touch round trip, a lower bound at USD 5,000
    "CL-223": "K00:measured",
    # equity interim cost has no peers and no floor
    "CL-224": "K00:design",
    # contain_cost has no lower side and a margin that scales with the flat
    # fee
    "CL-225": "K00:measured",
    # entry fill reaches the lifecycle only via reconcile repair, ~2 min late
    "CL-226": "K00:venue",
    # capture_venue_telemetry is built and run by no standing loop
    "CL-227": "K03",
    # IBKR fill time not carried from the adapter's sync status into the
    # journal
    "CL-228": "K00:venue",
    # ISUS v2 comment says true of its period; VERSION_STEPS rules it a
    # correction
    "CL-229": "K05",
    # kill switch missing file defaults to trading enabled; unruled
    "CL-230": "K00:design",
    # a semicolon-joined ledger raise is read SILENT and never queued
    "CL-231": "K05",
    # scratch kept inside append-only artifacts; committed record and working
    # tree disagree
    "CL-232": "K05",
    # the re-judge arms no write fence; a missing guard, no store holds an
    # instance yet
    "CL-233": "K00:design",
    # the test fence covers one of two open bindings; no current reader
    # reaches the gap
    "CL-234": "K00:design",
    # whole-file substring exemption in the in-place census; no live instance
    # to plant
    "CL-235": "K00:design",
    # the (task, fact, tick) key repeats ~320 times on the harness day
    "CL-236": "K08",
    # the ruled class says write-once; the writer appends
    "CL-237": "K05",
    # working tree and HEAD disagree after a blob commit; the tree holds a
    # revert
    "CL-238": "K05",
    # the same nine reds recorded suite after suite and escalated by nothing
    "CL-239": "K12",
    # whole-file read-modify-write of the floor book; last writer wins
    "CL-240": "K10",
    # no commit route for the second repository; process, not a store
    "CL-241": "K00:design",
    # a decision-path number never ruled; the owed ruling is invisible to the
    # sitting
    "CL-242": "K00:design",
    # the vendor's split record and the served series disagree inside the
    # witness's blind window
    "CL-243": "K05",
    # restart policy never designed to tell a committed change from a
    # half-written one; inverse face of K13
    "CL-244": "K00:design",
    # a boundary-cadence job keyed on process start, with no memory of its
    # last run
    "CL-245": "K00:design",
    # R2's any-cell screen pass admits null families
    "CL-246": "K01",
    # R1's premise vs the fundamentals cache
    "CL-247": "K05",
    # R5's yearly record has no scheduler
    "CL-248": "K09",
    # a ruled published-effect check on the UU finder, not built
    "CL-249": "K09",
    # F4-1/F4-2's switch leg: refused LIVE_DISABLED before the switch is read,
    # so it cannot come out the other way
    "CL-250": "K01",
    # the kill switch read by the bot, the watcher and the alert rule with
    # three parsers that disagree on a non-boolean enabled
    "CL-251": "K05",
    # a switch file that parses but is not a switch: the reader raised or
    # coerced instead of failing closed
    "CL-252": "K10",
    # the alert rule reads a key the switch's writer never writes
    "CL-260": "K14",
    # CL-237's sibling: a class disposition the tree cannot meet; plant a
    # dated W file untracked
    "CL-253": "K05",
    # a venue-read defect; no instance in a copy of the estate to plant
    "CL-256": "K00:venue",
    # a venue-read defect on the lost-submit path; no instance in a copy of
    # the estate to plant
    "CL-257": "K00:venue",
    # the vendor's adjusted daily close and its raw intraday bars disagree on
    # whether a split has happened
    "CL-261": "K05",
    # a census-and-baseline defect in the fold's own act; no instance in a
    # copy of the estate to plant
    "CL-262": "K00:design",
    # a gate-plant defect: the plant read a moving HEAD; no instance in a copy
    # of the estate to plant
    "CL-263": "K00:design",
    # the in-place census reaches only scripts/mc_*.py; a backlog accounting
    # gap, not a nightly question
    "CL-255": "K00:design",
    # T2 fidelity reading written per status row, read by no nightly line,
    # alert or venue-fill caller
    "CL-258": "K07",
    # STALE-INPUT: the breadth reference reader prefers a one-off adjusted
    # file that stopped 2026-09-02 (AMD, BTC)
    "CL-259": "K04",
    # measured: the cap's price in power is a statistical property of a rule,
    # not a defect in a record
    "CL-254": "K00:measured",
    # addendum 715's fault candidate 3: plant a seen evidence store, delete
    # it, the receipt must not read GREEN
    "CL-264": "K15",
    # the rung file and the ratchet's ledgers disagree once the file is lost;
    # plant a deleted rung under a GREEN plant
    "CL-265": "K05",
    # MEASURED: a hard cluster cut makes the never-fall statistic step by
    # about one bet
    "CL-266": "K00:measured",
    # the operator's writer and the switch's reader disagree on the encoding
    # of one file
    "CL-267": "K05",
    # a switch file read mid-rewrite is taken as the switch's state
    "CL-268": "K10",
    # measured: a multiple-testing count that treats correlated looks as
    # independent is a statistical property of the door, not a defect in a
    # record
    "CL-269": "K00:measured",
    # the ratchet's re-earn gate has never come out the other way and cannot;
    # plant a stood-down tier and run the sweep for two windows
    "CL-270": "K01",
    # the served intraday print and the vendor's adjusted witness disagree on
    # that bar
    "CL-271": "K05",
    # the witness's day and the applied bar disagree about where the split is
    "CL-272": "K05",
    # the seam reading and the series' own state disagree: adjusted read raw,
    # raw read adjusted
    "CL-273": "K05",
    # the gate's nominal noise and the code's estimated noise disagree at the
    # line
    "CL-274": "K05",
    # a commit-route defect: the census is not run on the committed tree; no
    # instance in a copy of the estate to plant
    "CL-275": "K00:design",
    # live order rows never carry the shortfall_bps the T-R8 and
    # venue-fidelity readers read
    "CL-276": "K16",
    # IBKR live fills carry no commission, so the venue cost slot is never
    # filled for IBKR
    "CL-277": "K16",
    # a venue field never read: IBKR's cum_fill / average_price not mapped to
    # the estate's filled_quantity / avg_fill_price on the status read T2
    # waits on (fixed inside the CL-228 fold)
    "CL-278": "K05",
    # F47: the money-path readers stand on the frozen _ohlcv file; the breadth
    # reader's fix (CL-259) names the gap
    "CL-279": "K04",
    # a hole past IBKR's 7-day lookback can be closed only by a venue read the
    # estate has no module for
    "CL-280": "K00:venue",
    # the registry's liquid US spread is one tick at one day's price: stale as
    # price moves, a lower bound published as the point
    "CL-281": "K05",
    # non-US equity cost has no registered venue schedule: a missing
    # measurement, no record instance to plant
    "CL-282": "K00:measured",
    # a fee-ladder test keyed on a fixed future date against the live ledger:
    # fails when the calendar reaches it
    "CL-283": "K11",
    # creation copies a registry rule the registry corrected: two owners
    # disagree on the liquid US spread (F81 fold, 2026-10-16)
    "CL-284": "K05",
    # the presample block and the loop series are two owners of one
    # instrument's history that no longer agree at the seam; both files carry
    # the instance
    "CL-285": "K05",
    # an account entitlement no planter can plant; the closer waits on
    # Hussain's market-data act (F81 fold, 2026-10-16)
    "CL-286": "K00:venue",
    # the sampler's counted statistic keys on grade, the reader on session:
    # two owners of one measurement disagree (F81 fold, 2026-10-16)
    "CL-287": "K05",
    # HC.daemon_code reads disk while the deploy gate restarts onto committed
    # code only (CL-244)
    "CL-288": "K05",
    # the write fence's strict mode refuses CPython's bytecode temp write and
    # __pycache__ mkdir (CL-289)
    "CL-289": "K05",
    # the fence's coordination mode refused CPython's bytecode temp write
    # (CL-290, fixed in the F22 third fold)
    "CL-290": "K05",
    # the data layer and the loop were two owners of 'which file was read'
    # that could disagree (a faked get_bars against a re-derived live path);
    # FIXED by making the data layer the one owner
    "CL-292": "K05",
    # fault log says FIXED or register says DONE; the work order says OPEN; no
    # key joins them
    "CL-291": "K05",
    # OPEN orders that entered before the fix loop and are neither closable by
    # it nor accounted for
    "CL-293": "K15",
    # the order id repeats across different conditions; the latest-row read
    # UNDER-counts the open set
    "CL-294": "K08",
    # F59's coverage occasion reads the whole labelled history, so it fires on
    # a volatility shift the bounded labeller has already absorbed
    "CL-295": "K04",
    # the same failure recorded night after night after a close, escalated by
    # nothing
    "CL-296": "K12",
    # a stale EMA served from an id-keyed cache; plant: two same-length lists
    # in turn, the second read through the first's cache entry
    "CL-297": "K04",
    # the §E form is required (E15, R1 per field) and recorded nowhere; the
    # spawn blank check reads a constant table and has never fired
    "CL-298": "K09",
    # seasonality: the rule's window and its cited E15a convention disagree
    "CL-299": "K05",
    # fx crosses' per-order minimum modelled as an add (rate PLUS minimum),
    # the ISUS v2 mis-model repeated
    "CL-300": "K05",
    # a universe bucket whose vendor suffix the class parser reads as another
    # asset class
    "CL-301": "K05",
    # a from-worktree shared file committed with a peer's placeholder text
    # appended between dry run and commit; plant: append a block carrying {N}
    # to CLAUDE.md after the dry run
    "CL-302": "K10",
    # two readers of one declaration table disagree on its key; plant: declare
    # a gate under its repo-relative key
    "CL-303": "K05",
    # the vault's commit record is written and never read by the route
    # question; plant: a vault commit without the trailer
    "CL-304": "K07",
    # the ledger's ruling and the register's ruling cell are two owners of one
    # fact with no writer from one to the other
    "CL-307": "K05",
    # the route's record and HEAD disagree on what is current; plant: a blob
    # striking a recorded line
    "CL-309": "K05",
    # two owners of the mechanism key: the ruled table by effect name, the
    # judge by the rule's family (F05 follow-up, 2026-10-17)
    "CL-310": "K16",
    # two owners of 'reached': the import closure and a word in prose; a
    # docstring flips a wiring grade (found by F05's suite, 2026-10-17)
    "CL-312": "K05",
    # a ruled build with no row and no cluster: ruled, not built, and nothing
    # records that it is owed
    "CL-313": "K09",
    # a gate invariant whose own filter empties its sample reads OK vacuously;
    # two owners of one 'clean' kappa subset disagree (4 vs 110)
    "CL-306": "K05",
    # station 1's seam verdict is recorded and the money-path replays (g4's
    # held book) never read it
    "CL-308": "K07",
    # the ruled assignment record and DONE verifier (addendum 773) have no
    # implementation
    # ~~K17~~ reclassed K09 2026-10-19 (R-F74-2, RULED in addendum 808): a ruled
    # internal build with no implementation, not an external protocol item
    "CL-305": "K09",
    # the ruled-row slot the ledger would need is a record no writer fills
    "CL-314": "K16",
    # a measurement loop runs under no lifecycle and its figure is read as
    # current while frozen; plant: an unregistered collector whose store stops
    # growing
    "CL-311": "K01",
    # two owners of what an addendum's hex token means: the verifier and
    # CL-167's evidence form
    "CL-315": "K05",
    # the scenario declines' verified module surface is two weeks behind the
    # tree and still read as current
    "CL-316": "K04",
    # a test's literal floor and the weekly-ruled table size disagree, so the
    # precondition fires on a working loader
    "CL-317": "K05",
    # two faults classed K17 that the protocol reference's own item mapping
    # does not name
    "CL-318": "K05",
    # a ruling whose register status, ledger record and trigger condition say
    # three different things
    "CL-319": "K05",
    # a corpus premise a row was built on no longer holds on the live ledger
    # and is still read
    "CL-320": "K04",
    # a stale-input scan reads a planted fixture's write target as a live read
    "CL-321": "K05",
    # new research notes lacking R-24 legs are absorbed into one standing red
    # and reach no author
    "CL-322": "K12",
    # a guard (live=False) that could not refuse: its own parameter was
    # overwritten before it was read
    "CL-323": "K01",
    # the fault log's path has one owner (the door), which HC-39d forbids
    # library code to import; the verifier now carries a second spelling, held
    # equal to the door's by a test
    "CL-324": "K05",
    # the hand-off verifier's T pins the test file at HEAD and reads the
    # module under test live; one peer's uncommitted disposition reopens every
    # concurrent cluster
    "CL-325": "K05",
    # two owners disagree on the ensemble's cost: the spec's averaged position
    # and the station's averaged net streams
    "CL-326": "K05",
    # FX daily candles end at a different hour per pair (vendor cutoff); fix
    # is a built aligned candle (addendum 797)
    "CL-327": "K11",
    # F88 leftover: a §E slot (the candidate's R1 basis) that no owner ever
    # filled for three families
    "CL-328": "K16",
    # creation's fx floor keeps the add form the registry corrected (CL-300)
    "CL-329": "K05",
    # every schedule's fx_conversion_bps is the constant 0.0, though the account
    # trades outside its base currency (K02; first logged K17, reclassed the same
    # day before landing: K17 is the protocol-reference class, R-F74-2)
    "CL-330": "K02",
    # the spread estimator reads vendor print bounce in the bars as a quoted
    # spread
    "CL-331": "K04",
    # paper's notional-free fx class figure and the registry's per-order
    # minimum disagree on the fx commission below USD 100k
    "CL-332": "K05",
    # a test's skip reads the cache folder's existence while other tests
    # create the folder, so order decides its verdict
    "CL-333": "K05",
    # a workbook left half-written by an in-place truncate-then-write save;
    # its readers fail every cycle
    "CL-334": "K10",
    # the vault at HEAD and the vault working copy disagree about the unfolded
    # set, and the test reads the working copy while the verifier pins only
    # the repo
    "CL-335": "K05",
    # a standing loop's store rewritten in place, tearable by the manager's
    # tree-kill on restart
    "CL-336": "K10",
    # the verifier knows each red's reading (at HEAD, live only) and the
    # verdict does not carry it, so the closer and the verifier hold two
    # readings of one red
    "CL-337": "K05",
    # two concurrent closes are two writers of one temp path in the shared
    # tree, each owning its lifetime
    "CL-338": "K05",
    # a heading names one cluster as its subject and mentions others; the
    # verifier reads every mention as the subject
    "CL-339": "K05",
    # the run's exit code and stderr know why it ended; the verdict keeps only
    # its last stdout line
    "CL-340": "K05",
    # a test's literal floor and the weekly-ruled table size disagree, so the
    # precondition fires on a working loader (CL-317's siblings)
    "CL-341": "K05",
    # a test reads another repository's working copy, so its verdict is not a
    # function of the commit under test
    "CL-342": "K05",
    # the ownership ledger has no event for moving an assignment to a
    # successor key, so a mis-issued key cannot be retired without lying about
    # it
    "CL-343": "K05",
    # a selection rule matches one spelling of an import and the estate writes
    # another, so the cluster's own tests fall outside it
    "CL-344": "K05",
    # a date reader accepts one spelling and the estate writes several, and an
    # undated record is read as current
    "CL-347": "K05",
    # a liveness rule reads WHAT a commit names and never WHOSE commit it is
    "CL-350": "K05",
    # paper's fx class figure sums the full spread where the registry charges
    # half per side (F95, addendum of 2026-10-20)
    "CL-345": "K05",
    # the evidence sizer reads paper returns without the deployed-size fixed
    # fee T2 restates (F95 leftover, 2026-10-20)
    "CL-346": "K05",
    # a sitting test plants the vault but reads the live ledger, and tests an
    # id by bare substring (found by F95, 2026-10-20)
    "CL-354": "K05",
    # handoff_check --close vs the assignments ledger: a CLOSED assignment
    # re-closed crashes instead of reporting (F91)
    "CL-355": "K05",
    # two branches of one nightly read the same state and only one honours the
    # ruling
    "CL-356": "K05",
    # the station's cost (spec_ensemble, linear) and the registry's per-order
    # minimum disagree on every partial step
    "CL-361": "K05",
    # the station stream's return (p-bar x log return) and the executable
    # book's disagree by a volatility term
    "CL-362": "K05",
    # a COST defect (repeated whole-register parses); no K class names cost,
    # so K00:design until the taxonomy has one
    "CL-363": "K00:design",
    # tripwire whose premise is false for a registry-priced commission-only
    # schedule; fires on a targeting change, not a defect
    "CL-364": "K05",
    # a reader that does not share delete defeats the writer's rename, and the
    # pair's digest is written but never checked
    "CL-351": "K05",
    # two owners disagree: the class authority now says commodity for spot
    # metals, the secType map assumes every commodity is an ETC stock
    "CL-352": "K05",
    # ruling 4's once-a-week cadence is stated and the probe implements a
    # sleep, not the cadence across restarts
    "CL-353": "K09",
    # CL-51's carried-forward averaged rule, ruled (814), has no forward-stage
    # implementation
    "CL-348": "K09",
    # Q28.C1 grades file presence, not a station the loop reaches
    "CL-349": "K01",
    # a learned-ledger test pins an empty list over the live estate; a
    # 2026-10-21 lesson with a receipt id turned it red
    "CL-357": "K05",
    # the benchmark's estate copy shares the live .git; a nightly git write
    # inside the copy lands in the live repo
    "CL-358": "K05",
    # a cache CSV and its sidecar read at two moments outside the pair lock
    # and joined without a digest check
    "CL-359": "K10",
    # done_index compares a cited 7-char hash with git's automatic
    # abbreviation; the repo grew to 8 chars and the same commit stopped matching
    "CL-360": "K05",
    # gate reads PASS on an empty selection (vacuous)
    "CL-365": "K01",
    # gate reading ignores missing results
    "CL-366": "K01",
    # adopt checks a mutable stamp and a free-text name
    "CL-367": "K01",
    # no backup mechanism exists
    "CL-368": "K00:design",
    # cwd-relative money-path singletons split across roots
    "CL-369": "K05",
    # gate blind to skips, base failures and environment drift
    "CL-370": "K01",
    # tests read the wall clock
    "CL-371": "K11",
    # strict reader refuses any added key
    "CL-372": "K06",
    # paper and live share switch and adapter, no lock
    "CL-373": "K05",
    # managed loop armed for live orders by a data file
    "CL-374": "K00:design",
    # copies of data/ carry live control state
    "CL-375": "K00:design",
    # grader's code unnamed (uncommitted bytes)
    "CL-376": "K06",
    # two code versions write one ledger, unattributed
    "CL-377": "K06",
    # tests silently skip or read live stores; suite not isolated
    "CL-378": "K01",
    # no environment pin or record
    "CL-379": "K00:design",
    # the door's healthy draft held in the gate and in the test, no longer the
    # same; plant: a door rule the gate's draft does not satisfy
    "CL-380": "K05",
    # CR-007's signed conditions and l_emitter.learned_gate's key check
    # disagree about what is learning
    "CL-381": "K05",
    "CL-382": "K05",
    "CL-384": "K05",
    # test identity compared as text, so an environment property (repository
    # size) flips it; no planter needed
    "CL-383": "K00:design",
    # design gap: isolation of the release interpreter; no instance to plant
    "CL-385": "K00:design",
    "CL-388": "K05",
    # an unlocked read-then-append on a shared hash chain: two writers, one
    # seq
    "CL-393": "K10",
    # a ruled-by matcher that does not read negation: a matching rule, no
    # store
    "CL-394": "K00:design",
    # a ruled void the T2 sizer and other registry readers do not read: plant
    # a voided id and see T2 size it
    "CL-395": "K09",
    # g4's book_size exceeds measured plus unmeasured pairs: plant a member
    # with < 60 shared dates
    "CL-396": "K15",
    # the live-store classifier says fixture; the receipt chain's writers
    # append to it every cycle
    "CL-404": "K05",
    # a receipt chain that stops verifying is refused cycle after cycle and
    # escalated by nothing
    "CL-405": "K12",
    # two negation readers of one ruled-by question disagree (adopt_authority
    # _NEG vs ruling_record.verb_negated)
    "CL-406": "K05",
    # a test whose near-miss fixture collides with its hit about one run in
    # sixteen
    "CL-407": "K00:design",
    # a g4 writer read a field the record lost and the live writer persisted
    # none (F02, fixed with CL-396)
    "CL-408": "K15",
    # g4 can only read UNMEASURED on intraday cells: a record that can never
    # come out the other way (F02)
    "CL-409": "K01",
    # an instrument's daily and intraday files are stamped on clocks a day
    # apart (F14)
    "CL-410": "K11",
    # a fired live-state tripwire that fails every run and is escalated by
    # nothing
    "CL-412": "K12",
    # a partial-ruling matcher that reads the whole segment, not the ruling's
    # clause: a matching rule, no store
    "CL-413": "K00:design",
    # loop_stages' excluded folders call the receipts folder not a ledger;
    # live_stores reads the chain a live store (CL-404)
    "CL-414": "K05",
    # the same symbol's daily and 1h files are two owners of its returns that
    # disagree outright (F14 CL-410 station 1)
    "CL-415": "K05",
    # decision-path joins read the vendor's stamp where the trading day the
    # bar summarises is owed (F14 CL-410)
    "CL-416": "K11",
    # CL fence UNC: write_fence's string normalisation and suite_store_guard's
    # file identity disagree on one path
    "CL-417": "K05",
    # the stage census reads one observer set in the working tree and another
    # in a sealed export of the same code
    "CL-418": "K05",
    # loop_stages reads a store-name table as a read of the stores it names
    "CL-419": "K05",
    # handoff check A and the proof-commit route disagree: a dangling proof
    # commit is read as a stray code commit
    "CL-420": "K05",
    # a gate and a later ruled change hold one fact that no longer agrees, and
    # the fold that changed it reran only its own gate
    "CL-421": "K05",
    # the candidate's new items are recorded by name and their outcomes reach
    # no verdict
    "CL-422": "K07",
    # the per-gate budget and nine gates' runtime under the release gate do
    # not agree
    "CL-423": "K05",
    # a gate's verdict and the code it is read as certifying disagree because
    # it reads undeclared state
    "CL-424": "K05",
    # the release gate's export and the code it reads disagree on whether a
    # repository exists
    "CL-425": "K05",
    # a ruled build with no row (addenda 929, 932 28.A-C), opened from the
    # ruling
    "CL-426": "K09",
    # a ruled build with no row (addenda 931, 932 28.B/C/E), opened from the
    # ruling
    "CL-427": "K09",
    # a ruled build with no row (addenda 930, 932 28.D/F), opened from the
    # ruling
    "CL-428": "K09",
    # a ruled build with no row (addendum 932 28.F iii-iv), opened from the
    # ruling
    "CL-429": "K09",
    # R-CL409-1 reader join measures 0-1 of 5 live members vs stamped 2-5
    # (F02, 2026-10-28)
    "CL-430": "K00:measured",
    # proof commits are unreachable and pruned by git gc; the citation
    # silently stops resolving
    "CL-431": "K05",
    # a gate's world is drawn from a moving window of live vault history no
    # record declares
    "CL-432": "K05",
    # a ruled default and the evidence its own rule reads have parted, and
    # nothing re-runs the decision when the store crosses the threshold
    "CL-433": "K05",
    # the paper-test decision log holds rows no paper run made: test rows and
    # run rows in one record (CL-378 polluter census)
    "CL-386": "K05",
    # the creation loop's data-gate store holds a planted test sweep's
    # verdicts until the loop's next write (CL-378 polluter census)
    "CL-387": "K05",
    # the park store holds a planted test cell beside the loop's real ones,
    # written only in some test orders (CL-378 polluter census)
    "CL-389": "K05",
    # record_writers keys a root file by its repo-relative name;
    # stale_site_declarations reads a slash-less key as scripts/<name>
    "CL-390": "K05",
    # the fence's path normaliser and its roots spell one folder two ways
    # (Win32 long-path prefix), so a write inside a root reads outside
    "CL-391": "K05",
    # the store guard reads a store path by its spelling (8.3, admin share,
    # long-path UNC), not by the file Windows opens
    "CL-392": "K05",
    # a bare root-level citation reads MISSING: the slash-less branch resolves
    # through the code roots only
    "CL-397": "K05",
    # the Kraken account's conversion leg is a constant 0 for want of its
    # currency record (F93 build)
    "CL-398": "K02",
    # the ISUS measured gaps are a string where the registry's type and
    # readers mean a tuple (F93 build)
    "CL-399": "K05",
    # a cluster's live store (ignored by ruling) read as differing from HEAD:
    # plant an ignored store in a closing cluster's files
    "CL-400": "K05",
    # a basket hold's judged row is written to the bucket-verdict record and
    # no tester stage reads it
    "CL-401": "K07",
    # a planted estate pins the vault at the ratchet but copies the live
    # benchmark: two owners of one moment disagree
    "CL-402": "K05",
    # AutoFX's coverage by asset class lives at the venue; no copy of the
    # stores can show it (F93 rebuild after ruling 908)
    "CL-403": "K00:venue",
    # a test reads live store content and the live-state manifest does not
    # declare it
    "CL-411": "K05",
    # the nightly outruns its scheduled task's one-hour limit; the run
    # survives only because the kill misses the child
    "CL-434": "K00:measured",
    # g4 member placement reads the clock, not identity (CL-415's reader
    # disagrees on 17 quarters)
    "CL-435": "K05",
    # a shape every reader iterates was widened by a build whose own suite
    # never ran the gate that iterates it
    "CL-436": "K05",
    # the claims ledger and the ledger stager both answer who may land ledger
    # lines, and disagree
    "CL-437": "K05",
    # the ledger note writer truncates and rewrites the live ledger in place
    # (F98, 2026-10-28)
    "CL-438": "K10",
    # the kappa store's pairs match no row of the per-instrument cost store
    # the walk charge joins to
    "CL-439": "K14",
    # a named re-opening figure computed on rows its own module says not to
    # read
    "CL-440": "K05",
    # check G attributes a peer's in-window regression to the fold
    "CL-441": "K05",
    # a ruled mechanism whose input has no producer on any schedule
    "CL-442": "K14",
    # a gate's fixed date is not applied to its live reads, so aged data reads
    # RED and a plant cannot fire
    "CL-443": "K05",
    # the close's check G has no reading for a gate RED by a ratified ruling
    "CL-444": "K05",
    # the code accepted a wider set of verdicts than the ruling it implements
    # names
    "CL-445": "K05",
    # a ruled build with no row (addendum 940), opened from the ruling
    "CL-446": "K09",
    # a ruled build with no row (addendum 941), opened from the ruling
    "CL-447": "K09",
    # a ruled build with no row (addendum 943), opened from the ruling
    "CL-448": "K09",
    # the gate's own run (no verdict written, a harness error) and the close's
    # reading (RED at head) disagree about what happened; the same bytes read
    # GREEN serially
    "CL-449": "K05",
    # a decision whose evidence is computed and then discarded
    "CL-450": "K05",
    # the hook writes cp1252, Claude Code reads UTF-8
    "CL-451": "K05",
    # the record writer and the close's reader disagree about what key a
    # report is filed under; a misspelled key is written and never read
    "CL-452": "K05",
    # the merge-forward rename of the ledger takes no append lock, so a
    # concurrent locked append can be lost
    "CL-453": "K10",
    # a guard that refuses a legitimate act its own legit worlds cover
    "CL-454": "K05",
    # a gate checks a growing live store against a fixed registered set, so
    # every drift above the set reads RED
    "CL-455": "K05",
    # a declared figure and the store it was read from part, and nothing reads
    # the gap
    "CL-456": "K05",
    # a served series reads FILE_ABSENT while a publish renames its file
    "CL-457": "K10",
    # 996 rules the absence counter; nothing counts the hook's own failures
    "CL-458": "K09",
    # the holdout judge's outcome vocabulary and the presence
    # pre-registration's enumerated vocabulary no longer agree; the recut
    # refuses rather than guesses
    "CL-459": "K05",
    # a gate's frozen hand label and the live ruling cell it labels no longer
    # say the same thing
    "CL-460": "K05",
    # a gate's before-arm reads HEAD, which becomes the build once the build
    # lands
    "CL-461": "K05",
    # a gate whose release-build record has never come out GREEN, because its
    # harness fails before any invariant is read
    "CL-462": "K01",
    # a gate's frozen negative-id list and the live ledger that has since
    # ratified those ids no longer agree
    "CL-463": "K05",
    # a fence allowlists all of %TEMP% while the estate it fences runs under
    # %TEMP%
    "CL-464": "K05",
    # the harness's venue model and settle disagree with the live adapter and
    # account_sync
    "CL-465": "K05",
    # a measured property of the sizing rule awaiting a ruling, not a defect
    # in a record
    "CL-466": "K00:measured",
    # a pre-registered criterion no finite run can meet, awaiting its own
    # repair ruling
    "CL-467": "K00:design",
    # a gate joins pass-ledger families to the backtest grid table, and a new
    # route's family matches nothing there
    "CL-468": "K14",
    # a gate invariant on a ratio of two timed runs reads machine load as a
    # code defect
    "CL-469": "K05",
    # a gate's worlds are fitted from a live series ending on the wall-clock
    # day, so its verdict moves with the store
    "CL-470": "K05",
    # a gate's dated replay reads the live registry whole, so each later
    # registration moves its fixed count
    "CL-471": "K05",
    # a new store's name collides with an existing one and a reader keyed on
    # the name loses its answer
    "CL-472": "K10",
    # no mechanism to explore holding-horizon classes (day, swing, position)
    # was designed or ruled; the menu fixes one horizon per bar size by
    # construction
    "CL-473": "K00:design",
    # a ruled exception honoured by one reader and not by another reading the
    # same gates
    "CL-474": "K05",
    # no mechanism for parallel cell execution was designed or ruled;
    # throughput is one core's serial queue by construction, and the append
    # sites would tear under a second writer
    "CL-475": "K00:design",
    # no fill convention was designed, ruled or recorded; the judge's
    # zero-latency fill is an implementation accident the three engines then
    # diverged from
    "CL-476": "K00:design",
    # a gate graded against a frozen sample of a growing live record
    "CL-477": "K05",
    # a standing rule enforced by one tool and the shell hook, and bypassed by
    # scripts that run git themselves
    "CL-478": "K05",
    # no order session was designed or ruled for an exchange-traded daily
    # signal; the broker's default decided it (K00:venue is the alternative
    # reading - the fault lives on the live order path)
    "CL-479": "K00:design",
    # no restatement detector was designed for the tester side; parity's
    # 30-bar window was designed for a flipped close, not a re-scaled history
    "CL-480": "K00:design",
    # no survivorship-free comparator was designed for the hold route; the
    # universe's admission basis makes every member a survivor
    "CL-481": "K00:design",
    # R-TB-4 (ratified 2026-08-14) excludes the incomplete tail; the tester's
    # two runners never apply it
    "CL-482": "K09",
    # the ledger's location and the published file's location are two owners
    # of where a vintage lives, and they disagree for any non-live cache
    "CL-483": "K05",
    # the judged row's data field is empty on every premium-route row
    "CL-484": "K02",
    # r_rsi docstring says Wilder's smoothed RSI, body computes Cutler's
    # simple-average RSI
    "CL-485": "K05",
    # tester _rule_signals replays aux-fed rules with no aux registered; they
    # hold flat
    "CL-486": "K06",
    # the series clock read the close only; the open column of the same file
    # was on another clock and no reader asked
    "CL-487": "K11",
    # the budget's live estimator vs the ruled R-A Monte Carlo's
    # capacity-bound premise
    "CL-488": "K05",
    # J1-1 oracle reads an order sent while shut as a breach; R-CL479-1 sends
    # market-on-open while shut
    "CL-489": "K05",
    # T0's verdict window cannot reject a restatement older than its 30
    # recorded signals
    "CL-490": "K01",
    # a condition the estate measures (T2 ABSENT refusal, the
    # registration-needs list) reaches no owner: the alert rule excludes the
    # T2 origin by design and the baseline rule silenced the only other
    # channel
    "CL-491": "K03",
    # IBKR adapter maps INACTIVE as terminal; live_lifecycle.TERMINAL_UNFILLED
    # omits it, so the bot sticks in ENTRY_SUBMITTED
    "CL-492": "K05",
    # T2 waits 30 s and never re-reads a queued market-on-open order, so its
    # fill at the open is never recorded
    "CL-493": "K07",
    # the funnel and the pass ledger's own route field disagree on what a
    # creation pass is: a hold-premium row reads FLOWING
    "CL-494": "K05",
    # milestone_score and g3_resolution.build_ledger disagree on which
    # strategies carry a g3 prediction: one takes every pass row, the other
    # only rows with g3
    "CL-495": "K05",
    # WILDER_SEED_BARS comment says exact for any n; a stale run longer than
    # 50n breaks it
    "CL-496": "K05",
    # a settled auction fill was benchmarked at a pre-close quote, so delay
    # read as execution cost against the cost owner's own rule
    "CL-497": "K05",
    # a row's ruling cell and the ledger's RULINGS line disagree, and the
    # contradiction list misses the quote-less form
    "CL-498": "K05",
    # the intake door's ruling-cell convention and the sitting reader's
    # disagree on conditional rulings
    "CL-499": "K05",
    # a ruling cell reads RULED whole while its ledger line defers part of the
    # decision to Hussain
    "CL-500": "K05",
    # F10's every-judged-row-carries-its-cost contract unbuilt on the
    # hold-premium route
    "CL-503": "K09",
    # creation strategies at T2 whose instrument key matches no registered
    # schedule (CL-06's class)
    "CL-504": "K14",
    # a cluster's mechanism text and the register row of its open work
    # describe different defects (F26: CL-116's text, CL-465's row)
    "CL-505": "K05",
    # a library module names a script path, so the loops' import closure and
    # the census that walks it disagree on what the loops run
    "CL-506": "K05",
    # the loop module's path bindings and the harness's scratch disagree after
    # a second redirect
    "CL-507": "K05",
    # the gate is built and tested by hand with arguments, and the one caller
    # that matters, the close, never reaches its measuring path
    "CL-508": "K03",
    # the plants are built and declared, and the close, the one caller that
    # counts, never runs them
    "CL-509": "K03",
    # the gate and the assignments layer name different exceptions for the
    # same refusal, and the gate's world reads the difference as a crash
    "CL-510": "K05",
    # the declared-key table is a slot the F86 build left for later
    # declaration and nothing has filled it, so the mechanism that reads it
    # has never acted
    "CL-511": "K16",
    # the shape map declares the family convention-less by design and the
    # provenance gate reads the resulting refusal as a breach; two owners, one
    # disagreement
    "CL-512": "K05",
    # the gate alone and the gate under the close give opposite verdicts on
    # the same bytes
    "CL-513": "K05",
    # the funnel, judgement, forward-exposure and crew-activity readers are
    # built, tested and read by the run room and the nightly, and the one
    # channel the owner reads calls none of them
    "CL-514": "K03",
    # the reading cannot say which of a day's two vintages the judge read, and
    # does not say it cannot
    "CL-501": "K06",
    # a hold verdict cannot be placed in its run or in time from the record
    "CL-502": "K06",
    # the wait is measured (`slot_wait_s`) and written only after it ends, so
    # during the only time it matters the measurement is read by nobody
    "CL-515": "K07",
    # a gate's registered proof and the live labeller it gates disagree (F65:
    # F59's gate after F60)
    "CL-516": "K05",
    # no instance to plant: there is no sub-day family whose absence a plant
    # could fire, and the delay measurer (F63) is built and reads
    # WAITS_ON_EXECUTION honestly; the gap is a design absence the owner
    # named, the sub-day half of CL-473's frequency gap
    "CL-517": "K00:design",
    # a 15m/4h/8h bar's stamp is a positional sample's, not the bar's clock
    # interval
    "CL-518": "K11",
    # a fill plan's close instant later than the bar closed
    "CL-519": "K11",
    # the ruled re-run of bound-priced verdicts has a detector and no executor
    "CL-520": "K09",
    # the live order path's cadence, not a store
    "CL-521": "K00:venue",
    # plantable: a telemetry store grown to N times its size must not raise
    # the T2 station's wall time in proportion; the instance is the store, the
    # oracle is the station's time against the store's size
    "CL-522": "K03",
    # plantable: a 15m series stepped by the twin with a declared delay of
    # 3,660 s must fill no earlier than the first bar close at or after
    # decision plus 3,660 s; the present engine fills at decision plus one bar
    # and the plant reads it
    "CL-523": "K03",
    # plantable: an order sent through the T2 path in a planted estate must
    # leave an intent and a fill row in the journal with a decision price and
    # a bar close; today it leaves neither
    "CL-524": "K03",
    # plantable: a planted trade row whose decision bar and fill bar differ
    # must carry both; today the record carries only the fill bar under the
    # decision's name
    "CL-525": "K05",
    # promotion record drops per-gate verdict kind and tail (F118)
    "CL-526": "K05",
    # one fact - what CHF, EUR, BRL and ten more are - held by the holdings
    # snapshot (CASH, weight 0) and by the discovered universe (equity,
    # PASS-business+index, approved) that no longer say the same thing; the
    # discovery read the ticker string and never the row
    "CL-527": "K05",
    # a constant field admitted as an instrument: the series the universe
    # names has one value, and the discovery never tested the one condition
    # that makes it so
    "CL-528": "K02",
    # a condition the estate measures (T2 ABSENT refusal, the
    # registration-needs list) reaches no owner: the alert rule excludes the
    # T2 origin by design and the baseline rule silenced the only other
    # channel
    "CL-529": "K03",
    # the capture's refusal (UNREACHABLE) cannot fire on the failure it exists
    # for, because the layer beneath it answers every error with the success
    # shape
    "CL-530": "K01",
    # a gate that cannot reject: the condition's own selector never selects,
    # and its measure never ages
    "CL-531": "K01",
    # an overcounted series: the same binance file counted twice and 655
    # non-series records counted as stale feeds
    "CL-532": "K08",
    # a generator's uncommitted output lands on a HEAD that cannot read it
    # (CL-505 build)
    "CL-533": "K05",
    # a record shape one reader writes and the other reader does not read
    "CL-534": "K05",
    # a close's progress is block-buffered, so working reads as stalled at the
    # last flush
    "CL-535": "K05",
    # a record's unknown state with no reader that resolves it (F132: T2's
    # unanswered intents)
    "CL-536": "K05",
    # a harness's temporary estate with no cleanup and no watcher (F132
    # intake: release inventory folders)
    "CL-537": "K05",
    # a contract's own grammar refuses every real value, hidden by a caller's
    # fallback (F132: the AMOS1 tag)
    "CL-538": "K05",
    # no reader was designed for: the bodies are the rules' internal reasons
    # rendered verbatim, and the one person the channel exists for is not an
    # engineering session
    "CL-539": "K00:design",
    # a gate that cannot distinguish: the page fires on the same reading for a
    # five-minute restart and for a dead loop, so it has never once meant what
    # its title says
    "CL-540": "K01",
    # a fill priced from one feed is scored against another feed's closes, a
    # steady level apart
    "CL-541": "K05",
    # a gate spends real money on a bare run, unseen by the live ledger (F118)
    "CL-542": "K05",
    # a usage exit read as a RED verdict (F118)
    "CL-543": "K05",
    # a store's torn tail stops a standing loop at startup
    "CL-544": "K03",
    # a forward reader's reduction hides the word that saw a bar
    "CL-545": "K03",
    # an absent record reads as a count of zero
    "CL-546": "K03",
    # a capped tail read misstates past funnel days as IDLE
    "CL-547": "K05",
    # a ruling-quote gate scores the live ledger against one text (F118)
    "CL-548": "K05",
    # a runaway guard smaller than the live cluster list (F118)
    "CL-549": "K05",
    # a gate's scratch-repo git failure read as a code RED, beyond CL-449
    # (F118)
    "CL-550": "K05",
    # the no-op proof's arms left their world after the aux feeds (F118)
    "CL-551": "K05",
    # a measurement graded against a reference whose own age is unread: the
    # check cannot tell drift from identity, and records neither
    "CL-552": "K08",
    # a stale measurement read as current: the reader selects the newest row
    # and never asks how old the newest is
    "CL-553": "K08",
    # the proving work was designed per build before a daily runner existed;
    # once the runner existed nothing re-read the drill against it, so the
    # same full suite runs by hand many times a day beside the one run that is
    # attributed
    "CL-554": "K00:design",
    # a displayed figure's scale changes by row date and the reader is not
    # told
    "CL-555": "K03",
    # one unparseable store line stops the whole nightly at an unguarded reader
    # (cause of the line not located)
    "CL-556": "K05",
    # a loop's input has no refresher of its own, so its cadence is another
    # loop's (F132: the tester's bars)
    "CL-557": "K05",
    # a derived feed computed from an input that stopped: the output keeps a
    # live stamp and a live label while its basis is a two-month-old constant
    "CL-558": "K08",
    # a measurement against a ruled design choice, with no planted instance to
    # catch
    "CL-559": "K00:design",
    # the selector read as covering what it does not, through a relative
    # import
    "CL-560": "K01",
    # a test's exact-equality reading of live samples goes red on a float
    # near-tie, read as another build's regression
    "CL-561": "K00:measured",
    # a gate's pytest walked the temp folder and tested nothing (F118)
    "CL-562": "K05",
    # an adopt-authority gate's negatives read against the live ledger (F118)
    "CL-563": "K05",
    # a gate's own import failure read as a code RED (F118)
    "CL-564": "K05",
    # a gate RED as built with no ruling accepting or repairing it (F118)
    "CL-565": "K05",
    # a check that reads a condition it does not own (a live store's mtime) as
    # proof of one it does (its own write), so it fails on a healthy estate
    "CL-566": "K01",
    # a gate absent at a fold's base read as the fold's own (F118)
    "CL-567": "K05",
    # a ruled rule's stated ground fails outside the case it was measured on
    "CL-568": "K05",
    # seasonality counts bars as days on sub-day series (the CL-299 window, a
    # second unit error)
    "CL-569": "K05",
    # CL-473's second element re-opened on crypto: rules read closes only, a
    # design gap no check can plant
    "CL-570": "K00:design",
    # CL-570's question on equities: rules read closes only, a design gap no
    # check can plant
    "CL-571": "K00:design",
    # design: the close had no queue; found by measurement at Hussain's
    # request
    "CL-572": "K00:design",
    # design: check G spends on results its reading never uses; found by
    # measurement at Hussain's request
    "CL-573": "K00:design",
    # design: the harness set counts imports that never run at conftest's load
    "CL-574": "K00:design",
    # a retired input with live readers; a design gap no check can plant
    "CL-575": "K00:design",
    # a family hunted beyond the asset class its cited effect was measured on
    "CL-576": "K05",
    # no standing programme adds rules per family; a design gap no check can
    # plant
    "CL-577": "K00:design",
    # a gate's verdict read its environment, not its code
    "CL-578": "K05",
    # a gate invariant left behind by a ruled admission reads RED on correct behaviour
    "CL-579": "K05",
    # a post-amendment hand may bind to the shared tree; the isolation it
    # rules is opt-out
    "CL-580": "K00:design",
    # design: the citation test and the ledger stager contradict on a struck
    # citation
    "CL-581": "K00:design",
    # measured: a fresh-seed world fails I1
    "CL-582": "K00:measured",
    # a close-only hand's carried built_by and a newer hand's own report are
    # two owners of who built it; the stale carried one wins
    "CL-583": "K05",
    # a one-point grid reaches an ensemble that refuses it
    "CL-584": "K05",
    # a gate oracle fed a live ledger that grew
    "CL-585": "K05",
    # a pinned as-of date over a live book that grew
    "CL-586": "K05",
    # live-lane tests assume the live tree's own path
    "CL-587": "K01",
    # a pre-registered Monte Carlo rate bar without its noise
    "CL-588": "K05",
    # a time-exit pattern missed a reworded E10
    "CL-589": "K05",
    # an unconditional stdout reconfigure crashed a captured caller
    "CL-590": "K01",
    # gate selection blind to import scripts.x; a close passed with two gates
    # RED
    "CL-591": "K05",
    # closes rerun unchanged gates and keep running after failing; replay
    # saves about 60% safely
    "CL-592": "K00:design",
    # the loop's live-plant default and the tests'
    # every-test-plants-its-own-estate intent are two owners of whether a test
    # may spend a live run
    "CL-593": "K05",
    # the tool has no verb for a landed branch with no tree
    "CL-594": "K00:design",
    # a gate needing both live data and git history fits no sealed lane
    "CL-595": "K01",
    # the sealed lane's injected guard counted as a loop load
    "CL-596": "K01",
    # a fixed subprocess timeout under promotion load
    "CL-597": "K01",
    # the shared index and the shared working copy are two owners of a landed
    # new file and disagree
    "CL-598": "K05",
    # a finished close reaches no one, reds carry no cause, and the routing
    # reaches new sessions only by message
    "CL-599": "K00:design",
    # a submission preflight placed on the shared verify path; board-wide
    # readers paid its git calls
    "CL-600": "K00:design",
    # a pure reader module imported the close's probe, pulling the gate
    # machinery into two loops' closure
    "CL-601": "K00:design",
    # a second owner of the row date blinded the gate's date plant
    "CL-602": "K00:design",
    # a resolve()-based containment check misreads a junctioned folder as
    # outside the tree
    "CL-603": "K00:design",
    # A reused GREEN can be stale when live data or the clock is read inside a
    "CL-604": "K00:design",
    # A session in its own worktree cannot run a gate that reads the live
    # cache
    "CL-605": "K00:design",
    # Whether a reused GREEN ever hid a flaky red is unmeasured: the reuse
    # poli
    "CL-606": "K00:design",
    # The wider gate selection runs about twice the gates per close, adding up
    "CL-607": "K00:design",
    # The close queue's runner keeps the code it started with until it exits,
    # s
    "CL-608": "K00:design",
    # A red's PEER label can name the fold commit next to the code commit that
    "CL-609": "K00:design",
    # A red caused by the close's own clean-worktree layout reads UNKNOWN, not
    "CL-610": "K00:design",
    # a close that failed only on others' reds waits on its owner to resubmit
    # after the cause clears
    "CL-611": "K00:design",
    # a twin reusing an unisolated loop harness
    "CL-612": "K05",
    # a sealed lane killed at an implicit default limit
    "CL-613": "K01",
    # continuity spine absent: no per-hand progress record carried across
    # compaction, restart and re-hand
    "CL-615": "K00:design",  # K00:design, not K17: no external protocol item names it (reclassed 2026-11-10, amos-assistant)
    # role registry absent: roles live only in briefs, no tier, no qualifying
    # replay
    "CL-616": "K00:design",  # K00:design, not K17: no external protocol item names it (reclassed 2026-11-10, amos-assistant)
    # a missing design: a one-point grid admitted without a neighbour for the
    # plateau door
    "CL-614": "K00:design",
    # close run discards pytest's own failure reason; only node ids are kept
    "CL-617": "K07",
    # write-before-read trap not refused at the tool call
    "CL-620": "K00:design",  # K00:design, not K17: no external protocol item names it (reclassed 2026-11-10, amos-assistant)
    # no per-change snapshot of the register and ledger
    "CL-621": "K00:design",  # K00:design, not K17: no external protocol item names it (reclassed 2026-11-10, amos-assistant)
    # the agreement rule compares free-text K00 reasons exactly; measured 0 of
    # 6 agreeing reads on known faults
    "CL-618": "K00:design",
    # the blind reader runner is built and no standing route calls it
    "CL-619": "K03",
    # a missing design: coverage reads no pause of an admitted family
    "CL-622": "K00:design",
    # design: the closure selector's tools graph is one folder deep
    "CL-623": "K00:design",
    # design: a permission-rule path filter is project-relative, so the trap
    # hook misses scratch files
    "CL-624": "K00:design",
    # a pre-registered retirement rule fired and the close was not changed to
    # follow it
    "CL-625": "K00:design",
    # a plant whose drawn effect can fall under the gate's own line
    "CL-626": "K05",
    # git-heavy gates fail under concurrent close load
    "CL-627": "K01",
    # CL-617's reason capture lost to pytest's terminal-width truncation on
    # long node ids
    "CL-628": "K07",
    # a declared delay bound omits the data source's publication lag
    "CL-629": "K05",
    # two owners disagree: the §46.7 guard's text match and the role
    # registry's Wilson bound
    "CL-630": "K05",
    # a live-cache oracle pinned to a file a refetch rewrote
    "CL-631": "K05",
    # the finish notice is not re-armed automatically
    "CL-632": "K00:design",
    # no liveness record for the PreToolUse hook
    "CL-633": "K00:design",
    # no reviewed allowlist for routine estate tools under auto mode
    "CL-634": "K00:design",
    # the build method has no loadable home
    "CL-635": "K00:design",
    # a partly ruled row cannot be closed; struck text still reads as open
    "CL-638": "K00:design",
    # a ruling the build must produce blocks the build
    "CL-639": "K00:design",
    # two owners disagree on the claim's name form
    "CL-640": "K05",
    # the door and the ruling writer disagree on the YES lead
    "CL-641": "K05",
    # the door's hand drops the worktree binding
    "CL-642": "K00:design",
    # generated session names collide with board names
    "CL-643": "K00:design",
    # a test reads a moving HEAD
    "CL-644": "K00:design",
    # plant an E store born after the block was written; the block must carry
    # it without a session running the generator
    "CL-636": "K05",
    # plant a CRLF .gitignore; a splice must leave every byte outside the
    # block identical
    "CL-637": "K05",
    # the status view and --waves pack waves differently
    "CL-645": "K05",
    # the start hook omits the build-method and ask-routing lines
    "CL-646": "K00:design",
    # a start text that omitted part of a clause; nothing a store can show
    "CL-647": "K00:prose",
    # the close's serial list and the lane manifest disagree on one node
    "CL-648": "K05",
    # Session-Observed trailer written by the commit route, read by no nightly
    "CL-649": "K07",
    # GROUNDED reads a vendor-suffixed crypto citation against a screen store
    # keyed on the plain pair
    "CL-650": "K05",
    # CL-534 leftover: delayed twin's conversion dropped a carried decision
    # with no expiry record
    "CL-651": "K05",
    # a discovered forex/commodity approval states the hand file's ratified
    # basis
    "CL-652": "K05",
    # the serial-only byte-identical L test is reached by no gate's run
    "CL-653": "K03",
    # bar_scheduler's FX daily close (session clock, 21:00 UTC) vs R-TB-4's
    # (venue calendar daily_bar_close, 00:00 UTC)
    "CL-654": "K05",
    # a cache key omits the series' identity, so two series share one cached
    # path
    "CL-655": "K14",
    # 28.F(iii) detections the routes could now refuse, awaiting a ruled
    # amendment
    "CL-656": "K09",
    # the door's number and lock are per worktree, not shared
    "CL-657": "K00:design",
    # no dispatch step between a close and the next hand
    "CL-658": "K00:design",
    # a harness's memory footprint, not a plantable record defect
    "CL-659": "K00:design",
    # a refusal that hangs tempfile cannot fail the test (F106, found by
    # CL-566's build)
    "CL-660": "K01",
    # scratch written per run, never read or removed (found by CL-566's fence)
    "CL-661": "K07",
    # a missing design: the breadth tool's hunted book reads no pause of an
    # admitted family
    "CL-662": "K00:design",
    # judged params re-derived, not stored, at paper admission
    "CL-663": "K00:design",
    # a harness leaves its scratch folder behind (plant: a gate run that
    # leaves a prefixed folder in a fenced temp root)
    "CL-664": "K05",
    # the F109 gate read live release state from its own tree, not the live
    # root
    "CL-665": "K05",
    # CL-520's accepted recommendation (c), unbuilt pending its own
    # pre-registered run
    "CL-666": "K00:design",
    # the hand is not taken at close submission
    "CL-667": "K00:design",
    # freedom reads an earlier hand's close as the re-handed hand's
    "CL-668": "K00:design",
    # the dispatcher's pick ignores the ruled tier gate once earlier tiers are
    # held
    "CL-669": "K00:design",
    # the dispatcher hands an alone cluster beside others and its waiting
    # claim can starve
    "CL-670": "K00:design",
    # CL-486's skew on the creation side: a ruled convention version bypasses
    # the cell scope
    "CL-671": "K06",
    # a crash-tolerant reader built and not called by the guarded line readers
    "CL-672": "K03",
    # the re-run is not keyed to the fix of its red
    "CL-673": "K00:design",
    # the probe and the live tree disagree on the cause
    "CL-674": "K05",
    # the pin and the working line disagree
    "CL-675": "K05",
    # builders, not the serialized close, write the fold records
    "CL-676": "K00:design",
    # new scripts reach no scanning test in the closure
    "CL-677": "K00:design",
    # the vault row and its class line are committed apart
    "CL-678": "K05",
    # pointer state carried in the always-loaded orientation file
    "CL-679": "K00:design",
    # a caller still works around a contract defect that has been fixed
    "CL-680": "K05",
    # dispatcher hand names a ruling hold for a tier hold
    "CL-681": "K05",
    # no hand-over point requires saved research
    "CL-682": "K00:design",
    # no measured trading-blocker basis for allocation
    "CL-683": "K00:design",
    # no written delegated-decision classes
    "CL-684": "K00:design",
    # no scheduled trading-outcome headline
    "CL-685": "K00:design",
    # CL-483's residue: rows the fixed mechanism already wrote into the live
    # vintage ledgers
    "CL-686": "K05",
    # a shadow promotion is recorded and nothing applies it
    "CL-687": "K07",
    # CL-399's shape fault, on the parameter store and the intraday spread
    # profile
    "CL-688": "K05",
    # the stored G line is cut short and drops the blocking gates
    "CL-689": "K00:design",
    # a pinned commit's gate and the live replay records disagree on which
    # grader a record belongs to
    "CL-690": "K05",
    # F164's unruled routing steps 2 and 4-8, and the prompt hook's cost on
    # peer messages (a design gap, held for Hussain)
    "CL-691": "K00:design",
    # no tool refuses a second cluster in one context window
    "CL-692": "K00:design",
    # a live change every session loads is unmeasured on real work
    "CL-693": "K00:design",
    # HOLD-* instruments in the T2 book match no schedule in the cost registry
    "CL-694": "K14",
    # no core-plus-overlay sizing form was ever designed or ruled
    "CL-695": "K00:design",
    # a measured payoff property of the mean-reversion rules, not a defect in
    # a record
    "CL-696": "K00:measured",
    # no multi-instrument creation lane was ever designed or ruled
    "CL-697": "K00:design",
    # planted scenario rows left in an append-only live log by a fixed writer
    # (CL-386)
    "CL-702": "K00:measured",
    # the done index has no cache across builds and its tests rebuild it per
    # test; one build costs about ten minutes
    "CL-698": "K00:design",
    # a declared-hermetic gate reads live aux producers through the forward
    # replay's default root
    "CL-699": "K05",
    # a gate's judged station and its forward replay read the aux inputs from
    # different roots
    "CL-700": "K05",
    # a waiting claim has no precedence over a fresh one
    "CL-701": "K00:design",
    # a deferring ruling's register cell reads RULED while its own addendum
    # defers the question to an occasion
    "CL-703": "K05",
    # CL-n G6-2 bound: section 43's pre-registered window and
    # evidence_sizing's re-asked fixed-n interval disagree
    "CL-704": "K05",
    # the door's path pattern matches json before jsonl and truncates the
    # owner path (CL-702 met it)
    "CL-705": "K00:design",
    # the builder ran the close's full selection before landing
    "CL-706": "K00:design",
    # the board's views and the dispatcher read different held sets for a
    # deferred cluster
    "CL-707": "K05",
    # K00:design: the trap scanner's name-identity rule, no external protocol
    # item names it
    "CL-708": "K00:design",
    # a fixed byte tail of a growing ledger drops rows inside the window it
    # claims to measure
    "CL-709": "K06",
    # a third g3 writer outside judge.g3_persisted_fields: the hold route's
    # prediction is written and never resolved
    "CL-710": "K05",
    # drift reader compares the sampler's median to a registered p90 (CL-287
    # leftover)
    "CL-711": "K05",
    # CL-280 sibling: venue_book reads epoch/'buy' while the IBKR capture
    # holds trade_time string and B/S
    "CL-712": "K05",
    # the fee's money and the notional's price unit, two owners of one fill's
    # unit, divided as one
    "CL-713": "K05",
    # F59 raised row drops labeller_version; scoring falls back to FILTERED-1
    "CL-714": "K06",
    # class dial over the whole series vs the stale-share shadow over the dev
    # window only
    "CL-715": "K05",
    # G6-2's single-look bound built (CL-704) but no production path reads it
    "CL-716": "K03",
    # no watch on the live disk's free space; found by A3 in F137
    # ~~"CL-717": "K17",~~ corrected 2026-11-13 by A3: K17 is an item the EXTERNAL
    # protocol reference names (tests/test_protocol_lens.py pins its rows) and no
    # reference item names a disk watch; a mechanism never designed is K00:design
    "CL-717": "K00:design",
    # the shadow challenge's raw-yield comparator disagrees with the index's
    # depletion term (P-R5 vs P-R24)
    "CL-718": "K05",
    # a gate door that cannot fail: the ruled replacement statistic never
    # crosses its bound on the record
    "CL-719": "K05",
    # runner queues a re-run at the wall clock after judging it at the
    # injected clock; frozen test clock spun forever
    "CL-720": "K11",
    # walk_forward and pit_replay built and tested, called by no judgement
    "CL-721": "K03",
    # creation judge's figure vs paper engine's figure as the forward
    # expectation
    "CL-722": "K05",
    # a liveness receipt that cannot carry a ruled retirement
    "CL-723": "K10",
    # a harness guarding an input its judge no longer reads
    "CL-724": "K05",
    # a recorder fitted once on a pinned window with no refit route: states
    # under the fit floor stay at a base rate forever
    "CL-725": "K00:design",
    # nightly task result recorded by the watcher, read only by the nightly
    # that is failing
    "CL-726": "K07",
    # backup G4 refusal recorded daily, raised RED, owned and read by nobody
    "CL-727": "K07",
    # ask budget plant passes any run whose cost reaches the cap, so an
    # overshoot can never read GREEN
    "CL-728": "K01",
    # dispatcher checks a session is free; assignments.hand and the door do
    # not
    "CL-730": "K05",
    # attention index ranks on a rung-1 surrogate anti-aligned with judged
    # passes across classes
    "CL-729": "K05",
    # loop import closure reaches handoff_check via clear_rule -> dispatcher
    # (CL-601's mechanism, second route)
    "CL-731": "K00:design",
    # three row readers added after the CL-672 census pin, not through
    # jsonl_rows.lines
    "CL-732": "K03",
    # regime sweep reads a frozen crypto price file nothing refreshes
    "CL-733": "K04",
    # a NUL byte committed into the ledger; the commit route does not refuse
    # it
    "CL-736": "K10",
    # mc_f93 I8 re-join handles one shape of the ISUS gap fix only (F118, A7)
    "CL-735": "K05",
    # shared ledger working copy stale after a landing whose sync conflicted;
    # nothing re-syncs
    "CL-737": "K04",
    # the lock says the closure is complete; the code depends on tzdata
    # outside it (two owners of one fact disagree)
    "CL-734": "K05",
    # two deflation bookkeepings for judged rows, hold route without F06 keys
    "CL-738": "K05",
    # regime_loop seeds from the retired artifacts price files (addendum 132)
    "CL-739": "K04",
    # S1-7 Rule A ruled 2026-11-16, reader not built
    "CL-740": "K09",
    # provisional break-tested on the build, not the choice: undeclared
    # schedule fallback
    "CL-741": "K05",
    # provisional adopted after its own pre-registered check was amended
    # post-result: disk watch
    "CL-742": "K01",
    # provisional closure on an underpowered first read: cut-over measurement
    "CL-743": "K12",
    # the bucket verdict has only ever read UNMEASURED and under this cut
    # cannot read anything else
    "CL-744": "K01",
    # criterion changed without its version bump: milestone history pools two
    # criteria
    "CL-745": "K05",
    # ruled section 42 instruments with no reader
    "CL-746": "K09",
    # stale stage-exit reading with no scheduled re-run: S1-4
    "CL-747": "K04",
    # ratified H45 gate measurement built, never called
    "CL-748": "K03",
    # backup pushed but never test-restored
    "CL-749": "K00:design",
    # claim refusal reads a stale worktree register, names no sync
    "CL-750": "K05",
    # dispatcher re-offers finished research on blocked clusters; never offers
    # buildable clusters outside the batch
    "CL-751": "K05",
    # dead raw-hash seed branch trips the salted-hash census
    "CL-752": "K05",
    # promotion carries not retired when their fault closes; every promotion
    # refused
    "CL-753": "K04",
    # close submit documented as immediate, measured at about a minute
    "CL-754": "K05",
    # safe_commit's blob guards compare lines CR-blind, so a wholesale EOL
    # rewrite of the ledger lands as '+1 -0'
    "CL-755": "K01",
    # release writes a failed close that the nightly reopens: no hand can
    # return to the pool
    "CL-756": "K05",
    # Sharia business-exclusion table has no known-case test set
    "CL-760": "K00:design",
    # silent paper-book day (zero fills or signals) noticed by nothing
    "CL-761": "K07",
    # declared delay sweep never built: signal decay unmeasured before T2
    "CL-762": "K00:design",
    # a ruled enforcement record, role-aware shell write report, never built
    "CL-763": "K09",
    # mc_spawn_provenance --plant-new-field crashes on CL-544's reader refusal
    # instead of reading I6 RED
    "CL-757": "K05",
    # F06's regime_label blank on the bucket route's multi-name trials (basket
    # nominations, bucket screens)
    "CL-758": "K16",
    # late failed rows of a closed week are counted in no week's BHY m
    # (batch_control.close_due)
    "CL-759": "K15",
    # the landed-tree import check cannot reject when an imported module
    # closes stdout; it reports a budget overrun (CL-533 follow-up)
    "CL-764": "K01",
    # basket member fee priced at the basket's notional, not the member's
    "CL-765": "K05",
    # a gate's own significance test runs above its nominal size with the true
    # count
    "CL-766": "K00:measured",
    # a parked terminal (registry parkedJobId) was never designed into the
    # namesake reading
    "CL-767": "K00:design",
    # R-LAW-2 judge blind to a forbidden form wrapped in timeout
    "CL-768": "K09",
    # the ruled four-step method has no check before an ask reaches Hussain
    "CL-769": "K09",
    # fold disposition says handled while the register Status cell says OPEN;
    # 20 rows unowned
    "CL-770": "K05",
    # 30 OPEN summary, CP and M14 rows no cluster can own
    "CL-771": "K05",
    # HC-LEFTOVER-GATE residue (F202 / CL-771)
    "CL-772": "K01",
    # HC-LEFTOVER-NIGHTLY residue (F202 / CL-771)
    "CL-773": "K07",
    # CR-SELECTION-SHADOW residue (F202 / CL-771)
    "CL-774": "K09",
    # CR-HOLDOUT-DISCIPLINE residue (F202 / CL-771)
    "CL-775": "K05",
    # HC-BOUNDARY-EXEMPT residue (F202 / CL-771)
    "CL-776": "K10",
    # CR-RULE-PROGRAMME residue (F202 / CL-771)
    "CL-777": "K00:design",
    # CP-KRAKEN-TIER residue (F202 / CL-771)
    "CL-778": "K00:venue",
    # CP-PRICEABLE-SPAN residue (F202 / CL-771)
    "CL-779": "K00:measured",
    # CR-REGIME-LIFECYCLE residue (F202 / CL-771)
    "CL-780": "K07",
    # HC-LENS-RECORD residue (F202 / CL-771)
    "CL-781": "K07",
    # CR-REGIME-STATION-WIRE residue (F202 / CL-771)
    "CL-782": "K03",
    # HC-PERSIST-ASK residue (F202 / CL-771)
    "CL-783": "K02",
    # HC-DQ-BTC-NOV2025 residue (F202 / CL-771)
    "CL-784": "K04",
    # HC-DQ-DECISION-KEY residue (F202 / CL-771)
    "CL-785": "K06",
    # HC-PERSIST-ASK residue (F202 / CL-771)
    "CL-786": "K08",
    # HC-DQ-SLO-WIRE residue (F202 / CL-771)
    "CL-787": "K03",
    # CR-REGISTER-SHAPE residue (F202 / CL-771)
    "CL-788": "K05",
    # GOV-Q6 residue (F202 / CL-771)
    "CL-789": "K00:design",
    # GOV-Q5 residue (F202 / CL-771)
    "CL-790": "K00:design",
    # GOV-G3 residue (F202 / CL-771)
    "CL-791": "K00:design",
    # GOV-G4 residue (F202 / CL-771)
    "CL-792": "K00:design",
    # GOV-G5 residue (F202 / CL-771)
    "CL-793": "K00:design",
    # GOV-Q2 residue (F202 / CL-771)
    "CL-794": "K00:design",
    # GOV-Q7 residue (F202 / CL-771)
    "CL-795": "K00:design",
    # GOV-Q7 residue (F202 / CL-771)
    "CL-796": "K03",
    # M14-E23 residue (F202 / CL-771)
    "CL-797": "K00:venue",
    # M14-E24 residue (F202 / CL-771)
    "CL-798": "K07",
    # M14-BREADTH-RESTATED residue (F202 / CL-771)
    "CL-799": "K00:measured",
    # CP-VENUE-IDENTITY residue (F202 / CL-771)
    "CL-800": "K05",
    # CP-PAPER-SIG residue (F202 / CL-771)
    "CL-801": "K09",
    # CP-RELOOK residue (F202 / CL-771); K00:design, not K17 (not an item of
    # config/protocol_reference.yaml; test_protocol_lens pins K17)
    "CL-802": "K00:design",
    # CP-POSTONLY residue (F202 / CL-771)
    "CL-803": "K00:venue",
    # CP-GATE-NORMALISE residue (F202 / CL-771)
    "CL-804": "K05",
    # CP-PREVIEW-PENCE residue (F202 / CL-771)
    "CL-805": "K05",
    # CP-UNIVERSE-TWO-SOURCES residue (F202 / CL-771)
    "CL-806": "K05",
    # CR-CACHE-PAIR-WRITE residue (F202 / CL-771)
    "CL-807": "K10",
    # CR-FORWARD-EXPOSURE residue (F202 / CL-771)
    "CL-808": "K07",
    # CR-LIVE-ORDER-PATH residue (F202 / CL-771)
    "CL-809": "K03",
    # CR-LIVE-PATH-RESIDUE residue (F202 / CL-771)
    "CL-810": "K01",
    # CR-CROSS-ASSET-PANEL residue (F202 / CL-771)
    "CL-811": "K04",
    # CR-CHECK-CAN-ANSWER residue (F202 / CL-771)
    "CL-812": "K01",
    # CR-ISUS-PROXY-FIDELITY residue (F202 / CL-771)
    "CL-813": "K00:measured",
    # CR-DATA-GATE residue (F202 / CL-771)
    "CL-814": "K09",
    # CR-DATA-GATE residue (F202 / CL-771)
    "CL-815": "K09",
    # CR-DATA-ACTS residue (F202 / CL-771); K00:design, not K17 (not an item
    # of config/protocol_reference.yaml; test_protocol_lens pins K17)
    "CL-816": "K00:design",
    # STOPPED_HOLDER is built in stall_reader and no nightly reads it
    "CL-818": "K03",
    # an undated admission row read as present in every past week
    "CL-817": "K06",
    # the orientation file and its path audit disagree on what a backticked
    # token is
    "CL-819": "K05",
    # dispatcher's printed reason (ruling-blocked) disagrees with its actual
    # hold (ALONE building)
    "CL-822": "K05",
    # a research commit's new mc_ script imports milestone_score unread by the
    # firewall; the route runs no reader census
    "CL-821": "K12",
    # merge-forward re-terminates merged-in lines; the copy and HEAD disagree
    # on endings
    "CL-820": "K05",
    # a test pin (18 registered) left behind by CL-694's registry change (50)
    "CL-823": "K05",
    # a receipt grading against a ruling state six weeks stale
    "CL-824": "K04",
    # Rule A blocks MET under steady in-wait proposals
    # (K17 -> K00:design 2026-11-17 by A6 for amos-assistant: not an item of
    # config/protocol_reference.yaml; K17 is pinned to its reference rows)
    "CL-825": "K00:design",
    # no verb corrects a row_moved target
    # (K17 -> K00:design 2026-11-17 by A6 for amos-assistant: not an item of
    # config/protocol_reference.yaml; K17 is pinned to its reference rows)
    "CL-826": "K00:design",
    # a judged G1 verdict does not replay on byte-identical data; the row
    # lacks the inputs to attribute it
    "CL-827": "K06",
    # F53 gate oracle disagrees with the real scorer on every world
    "CL-828": "K05",
    # CL-765's gross hold returns written as a cost rate 0.0 outside the
    # registry
    "CL-829": "K05",
    # scratch git sites land unscrubbed and the census reds at HEAD again; the
    # landing route never runs it (CL-616, F22 follow-ups before)
    "CL-830": "K12",
    # tester cycle passes the live REPO root to the shadow writer, not its own
    # root
    "CL-831": "K00:design",
    # five gates red or timing out at head with no fault row; closes read them
    # UNKNOWN
    "CL-832": "K12",
    # a new __hash__ site in spec_ensemble reds the salted-hash census,
    # unexplained
    "CL-833": "K05",
    # the door's class check and the K17 pin disagree on which rows may be K17
    "CL-834": "K05",
    # r24_conformance crashes on a non-dict R24 (mc_f168_falling_rule) instead
    # of naming it malformed
    "CL-835": "K05",
    # a live-lane test a change touches is deselected in every pre-landing run
    # (A4, from CL-823)
    "CL-837": "K05",
    # claim re-verify reads the stale claiming tree, not the live head
    "CL-836": "K04",
    # the re-ask gate's date parse misreads a suffixed cell key (rejudge) and
    # the base is never re-asked
    "CL-838": "K14",
    # a cost park's outcome is outside the presence recut's vocabulary and
    # stops the refresh
    "CL-839": "K05",
    # CL-777 wave 3: rule_programme.hunt_holds reads programme-only owners, so
    # an older known-known family the loop hunts reads not hunted
    "CL-840": "K05",
    # CL-753's stale-carry guard is built but not called at landing; folds
    # land with stale carries
    "CL-841": "K03",
    # carried.py's CRLF format contract disagrees with git's LF storage and
    # checkout
    "CL-842": "K05",
    # reopen writes a holder the session registry reads as not running
    "CL-843": "K05",
    # no release prepared since b88fad4; Stage-1 fixes on the working line
    # only
    "CL-844": "K00:design",
    # non-major venue costs measured once in October and never re-read
    "CL-845": "K04",
    # screening register: first-vs-latest ratification read by two owners
    "CL-846": "K05",
    # screening testing column ruled for T1/T2/live, built only at intake
    "CL-847": "K09",
    # test scratch-repo git call without git_env.scratch_env
    "CL-848": "K00:design",
    # the census and the call disagree on whether an aliased git_env import is
    # git_env
    "CL-849": "K05",
    # screening register and eligibility registry disagree on ISUS's identity
    # and verdict
    "CL-850": "K05",
    # causality guard exists but is not applied to every family and the engine
    # does not truncate
    "CL-851": "K03",
    # a ledger writer ends inserted lines with the file-majority EOL, not the
    # block's own (as CL-820)
    "CL-852": "K05",
    # tools print non-ASCII to a cp1252 console without UTF-8 output
    "CL-853": "K00:design",
    # screening register's hard-coded fund identity vs eligibility registry's
    # identity of ISUS
    "CL-854": "K05",
    # reds on closed rows recur in every promotion attempt and are escalated
    # by nothing
    "CL-855": "K12",
    # aux rows keyed by reference date with no availability time; the
    # knowable-at moment is a per-rule lookup choice
    "CL-856": "K11",
    # a test stub and the code path it replaces disagree after a refactor, so
    # the stub catches nothing
    "CL-857": "K05",
    # a point-in-time cache a ruled mechanism reads, never refreshed since its
    # one hand-run build
    "CL-858": "K04",
    # a gate verdict that the same code cannot reproduce: it rests on machine
    # load
    "CL-859": "K06",
    # release gate's compared suite runs without the per-test deadline built
    # for closes
    "CL-860": "K03",
    # the re-run tip rule (CL-673) is not applied to a first run that waited
    # past fixes
    "CL-861": "K03",
    # a death-cause distinction the close queue was never designed to make
    "CL-862": "K00:design",
    # CL-322 recurrence: R-24 (c) note ratchet red from an open landing inflow
    "CL-863": "K12",
    # trusted_series restates get_bars' resample (// k) and drifted from the
    # clock cut (CL-518)
    "CL-864": "K05",
    # safe_commit --repo: is-None vs truthiness disagree on an empty path;
    # estate repo committed with estate guards off
    "CL-865": "K05",
    # regexes holding a raw 0x08 where backslash-b was meant: a test and two
    # scripts whose patterns can never match
    "CL-866": "K01",
    # raw control bytes in vault register text where an escape was meant
    "CL-867": "K10",
    # execution-delay record refreshed by no loop; readers trust it unaged
    "CL-869": "K09",
    # a worktree landing is refused on any move of the working line during an
    # ~85 s plan, disjoint or not
    "CL-872": "K00:design",
    # the trusted-prefix fold (bg_trusted_prefix.json) is written every sweep
    # and read by no health check
    "CL-873": "K07",
    # a detector reading non-claims as claims: source text, no store
    "CL-868": "K00:design",
    # a store path written in a form the store-name parser cannot read: source
    # text
    "CL-870": "K00:design",
    # a gate leg that reads a file-system time the estate copy does not carry
    "CL-871": "K00:design",
    # commit route refuses a moved HEAD after a long check cycle; large
    # commits starve under concurrent landings
    "CL-874": "K00:design",
    # the GICS exclusion map is keyed on a superseded taxonomy vintage
    # (pre-2023) and is still read against 2023 codes
    "CL-875": "K04",
    # plant power line counts reversion families on TREND (owed only to trend
    # families)
    "CL-879": "K01",
    # no matured forward outcome for rejected creation cells: H45 live false
    # rejections unmeasurable
    "CL-880": "K00:design",
    # lens record unwritten: the drill never registers break tests, X24's
    # rates never measurable
    "CL-881": "K00:design",
    # design — two owners of one rule disagree (outside-repair prediction)
    "CL-882": "K00:design",
    # record route has no form for a ruling that arose after its row (step-6
    # park)
    "CL-876": "K00:design",
    # sealed suite lanes run with no per-test deadline, only a whole-lane
    # timeout that names no test (CL-860's class)
    "CL-877": "K03",
    # a cost bound the red-cause localisation was never designed with
    "CL-878": "K00:design",
    # hook collision line omits CL-767's parked-viewer exemption that
    # session_identity.reading applies
    "CL-883": "K00:design",
    # a gate's scope oracle hard-codes 1d and lags a ruled sub-day admission
    # (CL-777 wave 3)
    "CL-884": "K00:design",
    # the kill switch is built and the T2 order edge never calls it
    "CL-885": "K03",
    # two owners of the live switch's location: the money path and the bar
    # loop's cwd
    "CL-886": "K05",
    # the kill switch is built and the IBKR execution probe never calls it
    "CL-887": "K03",
    # R-24 simulation leg read from words, not from a run or artifact
    "CL-888": "K05",
    # two owners of the global stop: the switch file and a config boolean
    "CL-889": "K05",
    # CL-890: the dispatcher's open rows read the vault working copy alone; a
    # stale OPEN cell against a committed FIXED one hands a finished cluster
    "CL-890": "K05",
    # a close phase (tests vs gates) is untimed, so its cost cannot be
    # attributed
    "CL-891": "K00:design",
    # CL-892: the void ruling (addendum 665) is not applied by the trading
    # headline's leg set
    "CL-892": "K09",
    # design: an import-time side effect (stdout rebind) breaks other modules
    # sharing one interpreter, so a gate refuses correct work
    "CL-893": "K00:design",
    # harness: the loop-stage no-op gate leaks to live cache locks again
    # (CL-551 regression)
    "CL-894": "K03",
    # pilot callers outside the live loop size in flips (F198 leftover)
    "CL-895": "K05",
    # estate copies carry a 5-store append-only baseline; ARCH.append_only
    # cannot fail in a copy
    "CL-896": "K01",
    # start_lines echoes the hand row's stored hold words after the holder is
    # released (found on F82, 2026-11-20)
    "CL-897": "K05",
    # K10: the plant proof rewrites the tracked artifact without its measured
    # block, a record left partial by its own gate (F24, found re-verifying
    # CL-60)
    "CL-898": "K10",
    # K00:design: a launch limit of the platform, no benchmark planter class
    # names it
    "CL-899": "K00:design",
    # K05: the test's planted world (no receipts) and the root it hands the
    # run (the live estate) disagree
    "CL-900": "K05",
    # the Kraken adapter's order-type map cannot reject: an unknown type
    # becomes a market order (found under F206 / CL-803)
    "CL-901": "K01",
    # register_order's generator and its own blocker-order test disagree on a
    # row that says nothing blocks it and names a live row
    "CL-902": "K05",
    # the T1 runner and its planted-world tests disagreed on which root the
    # screening hold reads
    "CL-903": "K05",
    # decline surface moved by a new runtime module and not re-read (CL-316's
    # class)
    "CL-904": "K04",
    # the intraday role memo keys on series length while the stepping view
    # hands a new length at every bar: quadratic cost, same positions
    "CL-905": "K05",
    # a gate plants its edge as a rule that reads the next bar while the
    # engine under test hides it: the plant never runs and the gate reds
    "CL-906": "K05",
    # landed-imports export omits tests/, so a script reading a test file at
    # import always reads inherited-broken (CL-533 follow-up)
    "CL-907": "K01",
    # assignments.py report: the file form is undeclared and a wrong form is a
    # bare JSONDecodeError
    "CL-908": "K05",
    # nightly smoke budget is 1.24x a solo run against its own 3x rule (368 s
    # on 2026-11-16, 893.77 s on 2026-11-20); times out under close load
    "CL-909": "K01",
    # K09: section 18's exploratory rule and protocol P1.2's ex-post mark are
    # ruled and built nowhere (residue of F24 / CL-99, addendum 1373)
    "CL-910": "K09",
    # the dispatcher re-hands a cluster pooled by ruling at every close submit
    # (F19, twice by 2026-11-20)
    "CL-911": "K05",
    # the rule bench skips its duplicate door on a null excess phi, which a
    # sub-day-only rule always produces on daily null worlds (F216 / CL-777
    # wave 4)
    "CL-912": "K05",
    # mc_f10_cost_input I8: the plant and the invariant read live T2 refusals,
    # silent and vacuous when the store has none
    "CL-913": "K01",
    # the ladder's promotion and repair step has no caller, so no suite can
    # earn RED or leave quarantine (found breaking R-CL114-1)
    "CL-914": "K03",
    # K00:design: a shared temporary folder of the test runner, no benchmark
    # planter class names it
    "CL-915": "K00:design",
    # K00:measured: a build's insertion displaced the judge's journal
    # decorator; reproduced with an armed record (35a9a676, found by A15)
    "CL-916": "K00:measured",
    # the join key is the ticker and the ticker is not the company: a reused
    # symbol joins a departed member to another listing's prices
    "CL-917": "K14",
    # EVT-013's criterion: the module and the ledger say PROPOSED, ruling
    # R-COV-12 says ratified
    "CL-918": "K05",
    # a new probe script landed as an order sender with no live-root gate and
    # no anchored lock (F206, found by the F105 census)
    "CL-919": "K01",
    # enforcement_gaps passes a ruling on a citation in any test; no plant
    # shows the citing test can fail on the ruled behaviour
    "CL-920": "K01",
    # fold_claim skips its ruling check for a cluster not yet in the table, so
    # a YES-cell row in a new cluster is granted the claim (found on F245,
    # 2026-11-20)
    "CL-921": "K01",
    # ask_readiness says a heading rename cures UNREADABLE; after results a
    # rename lands late
    "CL-922": "K05",
    # K05: the readiness check reads any level-2 heading holding the word
    # result as the results, and gives a builder no reading at step 1 (its
    # first defect is CL-922's; measured on R-CL910 by A15)
    "CL-923": "K05",
    # design: detect's persistence window compares with the previous call and
    # keeps no memory, so a one-bar change is refused once and never reported
    "CL-924": "K00:design",
    # enforcement_gaps is a substring test: R-COV-1 passes as cited on
    # R-COV-10..18
    "CL-925": "K01",
    # no mechanism wakes a session idle with a known next step; a design, to
    # be ruled (who, interval, cost cap)
    "CL-926": "K00:design",
    # symbol identity: spec symbol and event symbol never compared (found by
    # A4 in the CL-800 build)
    "CL-927": "K05",
    # register_order's Seq pattern cannot read a one-digit handle (D9, H2, Z3)
    "CL-928": "K05",
    # run_replay.py passes venue="replay" beside a kraken spec: raised at the
    # session gate, now refused at VENUE_IDENTITY (found by A4, CL-927 build)
    "CL-929": "K05",
    # a WAITING claim keeps the holder it met, is not re-read on release,
    # records no override and reserves nothing unless ALONE (found on F245,
    # F250 and F25, 2026-11-20)
    "CL-930": "K04",
    # an estate copy takes two artifact folders while its own repository
    # indexes all of them, so the artifact-records question reads 2,524
    # uncopied records as DELETED in every copy (found profiling CL-909)
    "CL-931": "K05",
    # a declared test budget rests on one measurement (the nightly smoke
    # test's 368 s, that day's fastest) and nothing re-reads it against the
    # durations the suite records (found building CL-909)
    "CL-932": "K04",
    # rulings brief calls any Seq-shaped token a register row (R33, R35 shown)
    "CL-933": "K05",
    # the economics ruling's four-times-cost conjunct in
    # capital_framework.economic can be removed with every test green (its id
    # is not spelled here: this file is in the health-package scope that
    # tests/test_cl115_cited_rulings.py measures as blind to it)
    "CL-934": "K01",
    # a finished session waits for Hussain's /clear before its next hand (442
    # session-hours in 6.69 days, 243 overnight); the hands-off launcher is a
    # design to be ruled
    "CL-935": "K00:design",
    # runtime/attribution.py imports a class trade_lifecycle never
    # defined; unreached since 49b3b1c1
    "CL-936": "K03",
    # data gate turnover prior in flips (CL-895 split, F240)
    "CL-937": "K05",
    # the ask-readiness check reports "no results heading" for a note whose
    # level-1 step headings it never reads, the same finding a correct note
    # gets before step 4 (found on F206's two notes)
    "CL-938": "K05",
    # a row move takes a cluster number the board already holds; only the door
    # checks the one number space
    "CL-939": "K05",
    # CL-926 part (3): the mid-build check, waits on R-CL926-3
    "CL-940": "K00:design",
    # the door marks a row as needing a ruling, and the claim route reads that
    # mark as blocking the door's own lines for it
    "CL-942": "K05",
    # a stale or junk input reaches the judge: the series' first bar is
    # outside the outlier rule's two-sided window and is trusted by provenance
    "CL-941": "K04",
    # 19 binding rulings with no assertion proof under a recorded plant; each
    # needs a reader (CL-920's first record)
    "CL-943": "K00:measured",
    # no schedule re-runs the ruled-behaviour driver; proofs only go stale
    "CL-944": "K00:design",
    # register cell and ledger disagree on which record holds a ruling given
    # in a dated note
    "CL-945": "K05",
    # close queue service rate below its arrival rate, lag unmeasured and
    # unbounded
    "CL-946": "K00:design",
    # a ruling-held cluster's provisional build has no claim or dispatch route
    # (Hussain's direction, ledger 0766b79b)
    "CL-947": "K01",
    # a junk input reaches the judge: a block of leading bars on a wrong
    # split basis, trusted by provenance
    "CL-948": "K04",
    # the data gate's per-cell reading is constant under the cross-family
    # minimum prior
    "CL-949": "K05",
    # a worktree-sourced copy's private clone takes the main checkout's HEAD,
    # not the worktree's
    "CL-950": "K05",
    # a started promotion attempt killed by a restart is neither resolved nor
    # accounted for (no act row, receipt says no attempt)
    "CL-953": "K15",
    # a derived reading printed at session start computed once and never
    # recomputed from the register
    "CL-952": "K05",
    # a pre-registered gate that cannot come out PASS: a deciding input holds
    # no decisions (F206 / R-CL803-2, found by the builder; ask_readiness read
    # READY)
    "CL-951": "K01",
    # a live sender's journal writer stubbed in every test, so the real append
    # path was never called before a live run (F206, 536447d0)
    "CL-954": "K03",
    # CL-955 (F254 leftover, R-CL895-1 F5): TURNOVER stale in four families,
    # nothing re-measures or dates it
    "CL-955": "K05",
    # a gate's refusal (no verdict) and the release gate's reading (RED)
    # disagree on what an rc-2 exit means
    "CL-956": "K05",
    # the gate's planted 'undetermined' symbol and the registry's venue map
    # disagree after CL-62
    "CL-957": "K05",
    # the same gate reds recorded promotion after promotion and escalated by
    # nothing
    "CL-958": "K12",
    # release inventory runs an unadopted candidate's loops on the live root
    # (no adoption-state refusal designed)
    "CL-960": "K00:design",
    # a ruled order no test can reject being reversed (R-CL-12's first dial
    # crossed)
    "CL-959": "K01",
    # a fold closing an item's last carrier leaves the register item open and
    # unowned (LF13.09 3 -> 11)
    "CL-961": "K15",
    # basket_lane joins dates outside series_clock (60 weekend stamps of 321),
    # latent
    "CL-962": "K05",
    # CL-518's FIXED claim (re-cut on next fetch) and the refetched 15m caches
    # (still positional) disagree
    "CL-963": "K05",
    # a ruling's unmodelled input is now measured (maker 40.0 bps on this
    # account) and its re-ask has no row of its own (R-CL803-2, F206)
    "CL-964": "K09",
    # CL-NEW (F260, CL-955 step 1): TURNOVER mixes run starts (addendum 99)
    # and flips (2026-09-01); F254 halves the run-start ones at kk_queue and
    # first_pass
    "CL-965": "K05",
    # a vendor convention change (weekend-stamped FX bars from 2025) reaches every
    # date-joining reader unguarded
    "CL-966": "K04",
    # a store with a builder and no schedule: the slot is never filled again after
    # its first build
    "CL-967": "K16",
    # record_ruling reads only an addendum's first quote: a second part ruled
    # under the same addendum leaves the cell stale
    "CL-968": "K05",
    # a derived register's guard runs only as a test the admitting paths never
    # select
    "CL-969": "K05",
    # failure_learning's data-gate line claims the gate refuses cells;
    # evaluate/decide read no cell
    "CL-970": "K05",
    # a ruling held in the ledger and in the register cell that no longer say
    # the same thing: a by-reference ratification segment the recorder cannot
    # read
    "CL-971": "K05",
    # a ruled as-of PIT leg (905f4bc5 decision 3) that no code implements
    "CL-972": "K09",
    # a ruled CROSS-2 back-label from 1993 (905f4bc5 decision 5) that no code
    # implements
    "CL-973": "K09",
    # a ruled quarterly store-restore drill (905f4bc5 decision 6) that no code
    # implements
    "CL-974": "K09",
    # a ruled forecast-ordering A/B (905f4bc5 decision 7) that no code
    # implements
    "CL-975": "K09",
    # a fold's selection reads a turnover whose data postdates the fold's
    # training end
    "CL-976": "K11",
    # the look counter (no new look) and the expectation (reads the
    # re-computed figure) disagree on whether a re-read is a look
    "CL-977": "K05",
    # the expectation's walk_forward (= dev) and the door's measured
    # walk-forward reading disagree
    "CL-978": "K05",
    # an FX decision price dated at 17:00 New York carries the 00:00 UTC value
    # of the same date
    "CL-979": "K11",
    # the decline tripwire recorded red promotion after promotion with no
    # owner
    "CL-980": "K12",
    # the no-op gate writes cp1252 to a pipe while its readers decode UTF-8:
    # the NOT CAUGHT line (byte 0x97) crashes a reader (found by A3,
    # R-CL894-1)
    "CL-981": "K05",
    # handoff_check.open_fault_rows skips a mis-shaped fault row in silence,
    # unlike rulings.misshaped_fault_rows
    "CL-982": "K05",
    # backfill split_row honours backticks, not the register's escaped pipe;
    # CL-306 read shifted
    "CL-983": "K05",
    # two writers publish two price fields into one cache file; the judge
    # reads whichever came last
    "CL-984": "K05",
    # the claim route honours a waiting ALONE reservation and the commit route
    # does not: two owners of one rule disagree
    "CL-985": "K05",
    # an ALONE cluster's door-only record claim is ALONE too: it waits on
    # unrelated holders and reserves against every claim (found by A3 landing
    # CL-981)
    "CL-986": "K05",
    # red_cause labels a load-flaky gate OWN at the fold commit where it
    # flaked, with no link check or solo re-run
    "CL-987": "K05",
    # a fold index raised by both its writer and its own fold double-counts
    # the store
    "CL-988": "K05",
    # CL-423's re-open-on-first-TIMEOUT rule has no mechanism; budgeted gates
    # time out unowned
    "CL-990": "K05",
    # a test's wall-clock margin smaller than an uncounted setup step
    # (load-flaky)
    "CL-991": "K11",
    # live fills measured against their quote in memory never reach the
    # execution record E2-4 reads
    "CL-992": "K16",
    # the benchmark's own K03 detection regressed between two runs 56 days
    # apart
    "CL-993": "K05",
    # the figure-check week's record was written and never read for its
    # keep-or-drop
    "CL-989": "K07",
    # promotion red with no owner: the sitting-route gate reads its shipped
    # reader as misrouting
    "CL-995": "K05",
    # promotion red with no owner: rule-programme gate fails I1 (checks
    # nothing), I4, I5
    "CL-996": "K05",
    # gate reads a live store relative to the repo; crashes in a release
    # export
    "CL-997": "K00:design",
    # test passes in a worktree, fails only in the sealed export (vendor reach
    # not recorded)
    "CL-998": "K00:design",
    # a history walk materialises every version before the first match
    "CL-999": "K00:design",
    # the hand-off verifier stops a LEFTOVERS block at FILES: only, so the
    # drill's FILES. seam glues onto the last bullet and hides its tag (F243,
    # found at its close)
    "CL-1000": "K05",
    # assignment state read as work state; a queued close never re-read
    # against later rows
    "CL-1001": "K00:design",
    # assignment_health RELEASED_OPEN reads rows open that the fold note
    # disposed (check R subtracts them)
    "CL-1002": "K05",
    # R-CL-09's one counted nested trial vs pool_deflation's SCREEN-only
    # EPISODE count
    "CL-994": "K05",
    # a cell's charge held on the row (absent before 2026-10-12) and in the
    # cost registry; the forward walk reads only the row
    "CL-1003": "K05",
    # R-24 fresh-seed leg absent from a run: fresh seed collided with a fixed
    # seed
    "CL-1004": "K00:design",
    # F10 cost gate reads live stores relative to its repo and dereferences
    # None before its guard; crashes in a release export
    "CL-1005": "K00:design",
    # US-equity interim no longer reproduces its v1 calibration (ATEYY 47.36
    # vs 56.00) on a closed window of the live cache
    "CL-1006": "K00:design",
    # promotion red with no owner: the shipped ruling reader drops four
    # owed-as-worded raises through the provisional blanket
    "CL-1007": "K05",
    # notices at slot never filled and on read once at arming: the waiter
    # omits utc() on post and delivery
    "CL-1008": "K16",
    # register Status cells landed in breach of the register's own schema;
    # only a close-time test sees it
    "CL-1009": "K05",
    # meta_plants_fire runs every gate in its own tree; 9 gates rewrite
    # tracked artifacts in place, which in a release is the live tree via the
    # junction
    "CL-1010": "K00:design",
    # benchmark copies took data/ from a worktree, not the section 28.F live
    # tree; runner docstring vs code
    "CL-1011": "K05",
    # r24_conformance.conforms crashes on a non-dict seeds field instead of
    # naming it
    "CL-1012": "K00:design",
    # a pre-commit gate passes a citation the suite's own test refuses
    "CL-1013": "K05",
    # CL-1014: register Status vs Order column, no regeneration after a Status
    # write
    "CL-1014": "K05",
    # CL-1015: red_cause hint re-proves an old turn after a red-green-red
    # history
    "CL-1015": "K04",
    # R-CL880-1 gate live leg reads the hosting tree's frozen aux, not the
    # --live root's
    "CL-1016": "K05",
    # a register item's residue is data, not code, and no open row holds it to
    # re-score its scenario
    "CL-1017": "K16",
    # three record-and-diff health questions saturated like HC.reach: frozen
    # record, no re-base, truncated names (F20)
    "CL-1018": "K00:design",
    # the runner's stale reader and the dispatcher's REOPENED reading count
    # fold-noted rows open (check R subtracts them)
    "CL-1019": "K05",
    # fx-cross live-lane cost-coverage reds unowned (stores vs pins)
    "CL-1020": "K05",
    # mc_f12_station outgrew its 984 budget (stale solo base); found by
    # CL-990's reader, measured solo
    "CL-1021": "K04",
    # mc_f102_averaged_trading outgrew its 984 budget (stale solo base); found
    # by CL-990's reader, measured solo
    "CL-1022": "K04",
    # mc_hunt_by_shape outgrew its 984 budget (stale solo base); found by
    # CL-990's reader, measured solo
    "CL-1023": "K04",
    # mc_f100_vault_readers outgrew its 984 budget (stale solo base); found by
    # CL-990's reader, measured solo
    "CL-1024": "K04",
    # the dispatcher's RESEARCH ONLY label vs Hussain's ruling-never-parks
    # direction (0766b79b, add. 1483)
    "CL-1025": "K05",
    # zero-volume holiday bars at a level far from both neighbours reach the
    # judged series (NOVO-B.CO 32 bars, 30 at exactly 2x)
    "CL-1026": "K04",
    # blob landing's merge-forward doubles a row the working copy already
    # holds at another point
    "CL-1027": "K08",
    # CL-NEW: HC.plants.harness reads GREEN on a 21-day-old plant seed; the
    # launched runs leave a 0-byte log
    "CL-1028": "K04",
    # the 2026-12-01 nightly cut at its PT3H limit after 280 receipts; same
    # mechanism as CL-434, measured, no planter class fits a run's total time
    "CL-1029": "K00:measured",
    # CL-NEW: decide rolls the forward holdout against a PRESAMPLE read's
    # block length
    "CL-1030": "K00:design",
    # design: the own-session match keys on session_id, which a resume
    # changes; match on pid or the parent process chain
    "CL-1031": "K00:design",
    # handoff_check A reads struck hex tokens as cited commits; the ledger's
    # strike-only correction cannot cure it
    "CL-1033": "K05",
    # the H37 master says the opportunity list is awaited; addendum 223 landed
    # it under a ruled criterion
    "CL-1032": "K05",
    # Kraken dust_floor returns 0.0 for an unread ordermin; consumer says
    # None, never zero (L23 a)
    "CL-1034": "K05",
    # design: a cluster whose open rows all wait on his act should read not
    # handable, without needing a pool word
    "CL-1035": "K00:design",
    # execution_record.read_rows: docstring says [] when absent, code returns
    # [] for any non-file
    "CL-1036": "K05",
    # a plant reads a live register state that rightly went away (no live
    # one-digit row)
    "CL-1037": "K04",
    # remote_drill's clear-before-clone rmtree fails on read-only git objects
    # (Windows); not plantable in a store copy
    "CL-1038": "K00:design",
    # F101 netting is additive; the restated paper path is multiplicative
    # (cross term g x flat)
    "CL-1039": "K05",
    # done_index reads a failed git call as an empty answer (never held) under
    # load
    "CL-1040": "K04",
    # an unidentified privileged process leaves unremovable entries in the
    # shared pytest-of-info folder
    "CL-1041": "K00:design",
    # design: readiness is gated on the cell's OWED state and read once; gate
    # every self-resolved R-CL reading on a READY note and re-read it at
    # hand-off and close
    "CL-1043": "K00:design",
    # ask_readiness G1 reads the gate name from the prereg body only; the
    # heading that names it is skipped
    "CL-1042": "K05",
    # E2-3 harness instrument (BTC-USD, UTC hours) against its session words
    # (491): a 46.3 repair candidate
    "CL-1044": "K00:design",
    # design: record_ruling records the decision, nothing owns the act it
    # requires; a held-switch census against the ruled record would read it
    "CL-1045": "K00:design",
    # design: hand_busy trusts the job's queue-time stale snapshot over the
    # hand's current open rows
    "CL-1046": "K00:design",
    # ruled-id reader indexes an id its own line says is not ruled; row ids
    # never indexed
    "CL-1047": "K00:design",
    # scratch made in the nightly window is owner-only to a token no ordinary
    # session holds, so nothing removes it
    "CL-1049": "K00:design",
    # design: BUILT_DATE needs an optional status word between BUILT and its
    # date
    "CL-1050": "K00:design",
    # self-resolved test reads his ruling only in the same clause, never the
    # ruled index
    "CL-1051": "K00:design",
    # CL-1052: check T reads a test file the build deleted, as named on its
    # FILES line, as a declared test that does not exist
    "CL-1052": "K05",
    # CL-1053: the citation gate reads a file deleted on purpose as MISSING,
    # though every clone carries it in history
    "CL-1053": "K05",
    # a shadowed question's exit is a hand-typed flag nothing raises (A15,
    # R-CL920-1 step 1)
    "CL-1054": "K07",
    # a shadow-capped receipt filed as an unmeasured lens (A15, R-CL920-1 step
    # 1)
    "CL-1055": "K07",
    # CL-1056: a tool added after CL-853 sets no UTF-8 console before its main
    # prints (nightly_phases.py)
    "CL-1056": "K09",
    # a route never studied at sub-day bars: a design gap, not a fault a
    # planter class names
    "CL-1057": "K00:design",
    # a multi-leg leg key `sid::inst` that the T1 path reader's `_belongs`
    # (`sid|`) never matches
    "CL-1058": "K14",
    # a plant that raised, read as caught: --all-plants counts exit codes
    "CL-1059": "K12",
    # G1 reads a wrapped gate-under-test as the test's own gate
    "CL-1060": "K05",
    # sub-day cost SR annualised with sqrt(252) volatility against
    # BARS_PER_YEAR cost
    "CL-1061": "K05",
    # coordinator one-question check counts the CL-926 STATE declaration as a
    # second ask
    "CL-1062": "K05",
    # a per-interval annualisation table counting 24/7 hours for session-hours
    # classes, against the data-derived bars per date
    "CL-1063": "K05",
    # an unmeasured wear of a shared held-out period: a design gap, not a
    # fault a planter class names
    "CL-1065": "K00:design",
    # a recording tool pairs a ruling's words with the wrong row
    "CL-1066": "K05",
    # a TURNOVER figure and its own stated basis disagree (dead_cat 0.0084 vs
    # 0.0073, martingale_dca 0.6464 vs 0.6272)
    "CL-1067": "K05",
    # a precision reading whose noise floor swamps its signal
    "CL-1068": "K05",
    # design: no reservation mechanism for the next ledger addendum number exists to plant against
    "CL-1069": "K00:design",
    # evidence-snapshot citation check cannot evidence an absent store (A11,
    # 2026-12-04, F268)
    "CL-1071": "K05",
    # design: no export of the evidence branch exists to plant against
    "CL-1072": "K00:design",
    # the same refusal recorded night after night and escalated by nothing
    "CL-1073": "K12",
    # a snapshot writer whose git call silently drops a reserved-name path
    # while the manifest claims it held
    "CL-1074": "K05",
    # account_sync.DISAGREE holds CASH_MISMATCH against its docstring (cash
    # would gate)
    "CL-1075": "K05",
    # measured: a research result on held-out performance, not a defect in a
    # record
    "CL-1076": "K00:measured",
    # a tool landed without the console guard its pin requires
    "CL-1064": "K10",
    # a record field promised by its writer's docstring is never passed by the
    # only caller
    "CL-1070": "K10",
    # a gate whose record shows it never comes out the other way on
    # scheme-less sources
    "CL-1077": "K01",
    # a liveness test that reads a refused OpenProcess as a dead process
    "CL-1078": "K05",
    # ask_readiness G1 and the commit guard's NON_RECORD_SITES rule contradict
    # on a gate's commit
    "CL-1079": "K05",
    # measured: the toll multiple's calibration is a research result, not a
    # defect in a record
    "CL-1080": "K00:measured",
    # CL-946 shadow H1: a refutation clause that fires on a correct culprit
    # cannot reject a wrong one
    "CL-1081": "K01",
    # the sitting re-asks a raise whose own ruling id a later addendum
    # ratified (ADD-1529 / R-CL994-1 at 1542)
    "CL-1082": "K05",
    # kept_kinds reads a kept kind from a word a row only mentions (CL-876
    # compliance, CL-918 Sharia)
    "CL-1083": "K05",
    # CL-990 residue: cl242 gate RED nightly by MemoryError on the
    # whole-ledger split, not by its check
    "CL-1084": "K12",
    # E3/H3 planners ruled and built, not wired into LiveBot (L19 (c) residue)
    "CL-1085": "K00:design",
    # (d)'s Z3 stopping interval uncalibrated on our skewed shortfalls
    # (R-F23-1 send-back)
    "CL-1086": "K00:measured",
    # measured: the machine runs gates about 2x slower per unit of work than
    # when their budgets were set, on unchanged code, and nothing watches it
    "CL-1087": "K00:measured",
    # fix_blast's AFTER is the working tree, never a named revision, so a
    # landed build on the shared trunk cannot be isolated
    "CL-1088": "K05",
    # a deliberate reader change (CL-1047) left two gates that replay the
    # committed ledger RED; found by bisect after F100's close
    "CL-1089": "K00:design",
    # CL-80's refusal order in spawn() and the plant's asserted breach reason
    # no longer say the same thing
    "CL-1090": "K05",
    # focused set: the store-write censuses are built and not reached by the
    # builder's pre-landing run for the nightly script
    "CL-1091": "K03",
    # the same promotion failure recorded night after night and swept by
    # nothing
    "CL-1092": "K12",
    # measured: unbudgeted gates outgrow the 900 s default on the slowed
    # machine
    "CL-1093": "K00:measured",
    # research-record gates that never read GREEN are selected as release
    # gates
    "CL-1094": "K12",
    # gates that were GREEN read RED with their cited rows closed
    "CL-1095": "K12",
    # scratch-git gates still fail on held or refused git under load
    "CL-1096": "K12",
    # gates fetch with no vendor key in the release environment
    "CL-1097": "K12",
    # gates pin text or blobs of modules that have changed
    "CL-1098": "K12",
    # a MemoryError on an exhausted machine reads as a code red
    "CL-1099": "K12",
    # sealed-lane tests fail on environment and print readers with no row
    "CL-1100": "K12",
    # fix_blast tracked_at reads the root file set from the working tree, not
    # the revision
    "CL-1101": "K05",
    # (c) halves the round-trip dial, (d) does not: one value, two units (F68
    # / CL-208's slip, on (d))
    "CL-1102": "K05",
    # a census the focused selector cannot reach (CL-1091 shape, other estate
    # walkers)
    "CL-1103": "K03",
    # a standing writer outside the store-write census scope (nightly not in
    # LOOPS)
    "CL-1104": "K03",
    # vault push refused on the CL-1073 false positive quoted in the vault's
    # own row; registered-id skip reads a table the vault lacks
    "CL-1105": "K12",
    # IBKR ConnectionError recorded run after run (161 consecutive), nothing
    # restarts the gateway
    "CL-1106": "K12",
    # IBKR confirmation questions auto-answered on the live order path
    "CL-1107": "K00:venue",
    # no venue-alternative cost comparison for crypto was ever designed
    "CL-1108": "K00:design",
    # cross-process nonce ordering on one Kraken key; exists only against the
    # venue
    "CL-1109": "K00:venue",
    # registry comment and the venue's public schedule disagree
    "CL-1110": "K05",
    # dividend withholding was never modelled
    "CL-1111": "K00:design",
    # print repair built and tested, reached by the creation loop only, not
    # paper or live
    "CL-1112": "K03",
    # venue calendar built, not consulted by the paper step loop
    "CL-1113": "K03",
    # vendor split record and the served series disagree
    "CL-1114": "K05",
    # bar treated as closed before the venue forms its closing price
    "CL-1115": "K11",
    # no step-time field was designed for the T1 snapshot
    "CL-1116": "K00:design",
    # the send path is built and tested (factory monkeypatched) but no caller
    # reaches a working adapter
    "CL-1117": "K03",
    # order sizing at the live send
    "CL-1118": "K00:venue",
    # probe-era base-unit cap on the Kraken send
    "CL-1119": "K00:venue",
    # no adapter-level size bound on the IBKR send
    "CL-1120": "K00:venue",
    # live settlement and reconciliation never exercised
    "CL-1121": "K00:venue",
    # no deployed-size book record was designed for S1-6
    "CL-1122": "K00:design",
    # the ruled ground-truth limb of section 46.7 is unbuilt and the scorer
    # has no instrument
    "CL-1123": "K09",
    # record_ask built and tested, called by nothing
    "CL-1124": "K03",
    # scorer's reported distance and the binding own-fill count disagree
    "CL-1125": "K05",
    # the scorer's equity sum and the book's UNMEASURED venue reading disagree
    "CL-1126": "K05",
    # no ask route for proposals the exit counts was designed
    "CL-1127": "K00:design",
    # CL-97's outlier policy built, not reached by the S1-1 read
    "CL-1128": "K03",
    # no rule or check for account identifiers in tracked files was ever
    # designed
    "CL-1129": "K00:design",
    # no refusal of an undeclared interval was designed
    "CL-1130": "K00:design",
    # specification text and coded entry disagree
    "CL-1131": "K05",
    # coded signal line and the standard the rule names disagree
    "CL-1132": "K05",
    # tie handling of the breakout entry was never designed
    "CL-1133": "K00:design",
    # the maturation gate has never come out matured
    "CL-1134": "K01",
    # benchmark-relative sizing was never designed
    "CL-1135": "K00:design",
    # E1-3 fails in every gate run and nothing escalates it
    "CL-1136": "K12",
    # router_credits.jsonl appended at each boundary; no module reads it (the
    # allocator and the index named as readers do not)
    "CL-1137": "K07",
    # fade_rate_for joins lessons to the family on edge_class/family, which no
    # lesson row carries; 114 decay lessons match no class
    "CL-1138": "K14",
    # own_grid_pass_rate (R-F08-2's ruled re-open reading) is built and tested
    # and no loop, nightly or check calls it
    "CL-1139": "K03",
    # H32.creation.improving compares focus with the arms the same fold put
    # below the pool, GREEN on 430 of 430 plan rows
    "CL-1140": "K01",
    # spec component 8 'Index accuracy vs matured truth (correlation)' has no
    # implementing check for the hunt index, attention index or pass_yield
    "CL-1141": "K09",
    # BudgetGovernor.update_dual_price is built and tested and no tick or
    # sweep calls it; every dual price is 0.0 for ever
    "CL-1142": "K03",
    # the tester's near-duplicate surfacing has never fired (0 in 2,471
    # cycles); keyed on labels it cannot see a cross-family copy
    "CL-1143": "K01",
    # rho-bar's pair coverage was never designed into the estimator's result;
    # a scalar cannot say how much of the set it measured
    "CL-1144": "K00:design",
    # the held row's status says tagging has not arrived where the module's
    # CL-538 note says it resolves through the journal, and the row drops the
    # ref that would let it
    "CL-1145": "K05",
    # addendum 662 files a decay lesson on an ABSENT-check retirement; the
    # refused-mean ABSENT retirement addendum 678 added fires `stopout` and
    # files none
    "CL-1146": "K09",
    # a gate whose fixture is sampled from the live register, so its verdict
    # follows the register's owed-row count
    "CL-1147": "K05",
    # an accepted-red gate that times out on every run and nothing escalates
    # it
    "CL-1148": "K12",
    # a no-op gate whose record has never come out GREEN, red on live-store
    # reads and an unnormalised partial
    "CL-1149": "K01",
    # a gate's stand-in for a shipped object no longer has the interface the
    # shipped reader calls
    "CL-1150": "K05",
    # a step-4 research gate whose recorded RED fails every promotion and
    # nothing carries it
    "CL-1151": "K12",
    # a step-4 research gate on an OPEN row whose recorded RED fails every
    # promotion
    "CL-1152": "K12",
    # superseded step-4 research gates on an OPEN row whose recorded REDs fail
    # every promotion
    "CL-1153": "K12",
    # provenance venue field and its own source field disagree
    "CL-1154": "K05",
    # presence refresh raises every fabric cycle on a new creation outcome
    # kind, escalated by nothing
    "CL-1155": "K12",
    # discovery catalogue snapshots stopped being refreshed and are still read
    "CL-1156": "K04",
    # S1-5 adoption class counts release acts, not distinct rulings: a
    # re-adopt under one authority and a FREE_TEXT rollback inflate it
    "CL-1157": "K08",
    # earned_authority reads one ruling per row while its docstring and S1-5
    # count every ruling
    "CL-1158": "K05",
    # a measured power property of the ruled S1-1 rule, not a defect in a
    # record
    "CL-1159": "K00:measured",
    # an off-by-one in a designed expression; no K class names an arithmetic
    # slip
    "CL-1160": "K00:design",
    # reconsider's refusal test and the economics gate disagree on what
    # refused means
    "CL-1161": "K05",
    # fee-change watch built and never constructed by a production pipeline
    "CL-1162": "K03",
    # E2-4 oracle cannot reject a single price-improved fill
    "CL-1163": "K01",
    # execution-record writer exists only on a sender that never sends
    "CL-1164": "K03",
    # the ramp above the pilot is built and has no caller
    "CL-1165": "K03",
    # strategy registry and order edges name instruments differently with no
    # translation
    "CL-1166": "K05",
    # order path asks class sign-off only; per-instrument eligibility and
    # AuthorityModel are never asked (V-609)
    "CL-1167": "K05",
    # T-R9 net_book_check built, never called; pilot ceiling and venue capital
    # never summed before a send (V-609)
    "CL-1168": "K03",
    # require_authority cannot refuse a malformed, string-typed, expired or
    # revoked sign-off (V-609, FP10)
    "CL-1169": "K01",
    # g1_ready cannot reject an expired traded-universe screening record
    # (V-609)
    "CL-1170": "K01",
    # T2 (b) range (1, 10**6) admits every count above zero
    "CL-1171": "K01",
    # the weekly sealed-plant seed stopped being produced after 20261108 and
    # is still read by the doors/power/leak readings (recurrence after
    # CL-1028's fix)
    "CL-1175": "K04",
    # declined scenarios enter the artifact stage and six are neither counted
    # nor accounted for
    "CL-1172": "K15",
    # no date binding between the S1-6 equity reading and the window it prices
    # was designed
    "CL-1173": "K00:design",
    # no domain validation was designed for the S1-6 equity input
    "CL-1174": "K00:design",
    # the ex-ante window gate has refused every low_vol_rank cell that could
    # hold
    "CL-1176": "K01",
    # vrp_timing built and scoped, reached by no standing loop
    "CL-1177": "K03",
    # no standing route for the cross-sectional family was designed
    "CL-1178": "K00:design",
    # no horizon longer than daily was designed into the hunt
    "CL-1179": "K00:design",
    # bar-loop exit quantity from decision notional/price, not the filled
    # position
    "CL-1180": "K05",
    # exit gated by the entry's T2_READY state
    "CL-1181": "K00:venue",
    # S1-6 paper-to-pounds at 1.0 vs T-R8 paper weight 0.5
    "CL-1182": "K05",
    # budget basis claims ES clamp; compute_envelope has no production caller
    "CL-1183": "K03",
    # a ruled control applied only forward leaves the admitted population it
    # was ruled for uncontrolled
    "CL-1184": "K00:design",
    # a GBP notional read as USD at the deployed-size cost dial while the
    # estate's own GBPUSD cache says 1.30
    "CL-1185": "K05",
    # a suite comparison whose base collected 10 of 18,505 cannot reject a
    # regression and reports none
    "CL-1186": "K01",
    # T2 re-sends a strategy's pilot entry on every --live run: no
    # held/working check before the send (audit R05)
    "CL-1187": "K00:venue",
    # bar loop books the DECISION as the held position whatever the order did;
    # an unheld SELL follows a refused entry (FP08, audit R05)
    "CL-1188": "K00:venue",
    # bar loop treats an ACK with no venue order id as SENT and never resolves
    # it by client id (FP18, audit R05)
    "CL-1189": "K00:venue",
    # bar loop proves IBKR absence on an unsent deadline and one run's polls;
    # T2 counts distinct runs (FP13, audit R05)
    "CL-1190": "K05",
    # bar loop marks a MISSING bar consumed; no retry, no expired record
    # (FP19, audit R05)
    "CL-1191": "K00:design",
    # no off-machine copy of the live stores and no declared RPO or RTO
    "CL-1198": "K00:design",
    # IBKR quote grade (quote_mode, field 6509) and quote age are written by
    # the adapter and read by no order path (audit R05)
    "CL-1202": "K07",
    # the viability test pairs a GBP cost floor with an unconverted,
    # whole-history, double-multiplied (crypto) dollar volume: one word,
    # different quantities
    "CL-1192": "K05",
    # a green health line stands on an accuracy record of the retired
    # FILTERED-1 labeller; age and version are never read
    "CL-1194": "K04",
    # missing feature inputs are coerced to a constant valid-looking value
    # (0.0, 0.5, True) instead of a typed UNKNOWN
    "CL-1195": "K02",
    # no enforcement of S11: agents read every credential, allow rules
    # pre-approve Get-Content and Remove-Item, egress open
    "CL-1204": "K00:design",
    # S1-1 comparator read from research_symbol while the leg scores on
    # scoring_spec since CL-813
    "CL-1193": "K05",
    # venue book: bankroll plus fills, never conserved against the venue's
    # balances or ledger
    "CL-1196": "K15",
    # Perold parts on mixed denominators; no production caller
    "CL-1197": "K00:design",
    # evidence sizer's floor and SE count held bars, not trades
    "CL-1199": "K08",
    # a bar trusted at its nominal close while the vendor is still writing it
    # (publication lag, not the close time)
    "CL-1200": "K11",
    # the vendor verification gate's contract forbids the bypass every
    # production fetch passes
    "CL-1201": "K05",
    # weekly evidence snapshot due-test never comes out due (0 weekly of
    # 123)
    "CL-1203": "K01",
    # section 29's 120-day Sharia eligibility validity vs a register with no
    # expiry and a six-month registry window
    "CL-1205": "K05",
    # section 29's ethical and sanctions status: ruled, no record or check
    "CL-1206": "K09",
    # graduated kill-switch tiers built and tested, reached by no order path
    "CL-1207": "K03",
    # probe sender retries an accepted market SELL blind
    "CL-1208": "K00:design",
    # probe safety guards written as assert, removed under -O
    "CL-1209": "K00:design",
    # health/decision_quality.py: ratified H71 classifier with no standing
    # caller and no receipt
    "CL-1210": "K03",
    # lesson closure: forward_judge folds two closing stores,
    # boundary_learning reads only the row field no writer sets
    "CL-1211": "K05",
    # blind read grades a runner failure (rc 1, no output) as a reader failure
    # inside R-CL619-2's block
    "CL-1212": "K00:measured",
    # self_test drills read recall 1.0 whatever the checker does (correct
    # drills a blind gate only; three drills have no twin)
    "CL-1213": "K01",
    # run_health_benchmark.py reached by no loop or schedule; its history's
    # age read by no health question
    "CL-1214": "K03",
    # FIX_DRILL step 16's disagreement escalation (second reader, then
    # sitting) has no code in the close's blind read
    "CL-1215": "K09",
    # provisional made_on is the heading's first quoted date, not the
    # addendum's own date
    "CL-1216": "K05",
    # single-witness price data under the Stage 1 paper book; no fallback for
    # 11 of 15 routes (R07 audit, W10.03)
    "CL-1217": "K00:design",
    # no retirement route for MC gates; 166 never-GREEN gates selected
    # forever; promotion 0 passes in 33 nights (R07 audit, W10.06)
    "CL-1218": "K00:design",
    # no agent resource meter; S1-6 running cost unreconciled with measured
    # consumption (R07 audit, W10.02)
    "CL-1219": "K00:design",
    # a standing P1 alert held silently after one repeat; escalated by nothing
    # (alerts/queue.py plan)
    "CL-1224": "K12",
    # an acknowledged alert key never resolves, so its recurrence is skipped
    # silently (alerts/queue.py plan)
    "CL-1225": "K12",
    # an incident whose source went unreadable is marked resolved, neither
    # restored nor accounted (alerts/queue.py plan)
    "CL-1226": "K15",
    # CL-NNNN: economics gate passes NaN gross edge / confidence; NaN
    # thresholds accepted
    "CL-1229": "K01",
    # CL-NNNN: data-integrity gate passes NaN close, then raises on every
    # later event
    "CL-1230": "K01",
    # the sizing stage's minimum and FX-age refusals fail open on NaN,
    # unparseable and future inputs
    "CL-1231": "K01",
    # CL-NNNN: cost-sensitivity judged leg is censored by its own budget at
    # every point
    "CL-1232": "K00:design",
    # CL-NNNN: economics config keys enabled / require_long_direction read by
    # no consumer
    "CL-1233": "K07",
    # Perold shortfall computed with no side term; sells read with the wrong
    # sign (audit R05)
    "CL-1234": "K00:design",
    # drawdown reader drops non-positive equity: a total loss reads 0
    "CL-1235": "K00:design",
    # a model's cost parameter is stored and never passed to the fit that
    # should use it; the consumer is unregistered
    "CL-1236": "K03",
    # the exit predicate cannot reject on the scorer's own integrity findings
    "CL-1220": "K01",
    # a reading's date is not checked against the scoring date
    "CL-1221": "K11",
    # the governing vault text differs between its working copy and its git
    # record, unflagged
    "CL-1222": "K05",
    # the close route's yield and lag leave fixes unverified, and the residual
    # left its open row
    "CL-1223": "K00:design",
    # an ask's date is the writer's, not the record's own
    "CL-1227": "K11",
    # two open rows own one mechanism, unflagged
    "CL-1228": "K05",
    # CL: artifact_records watcher saturated by a repaired incident; reads
    # AMBER every night, held in shadow
    "CL-1237": "K12",
    # a superseded notifier process kept writing the outbox after its restart
    # and resolved the new release's incidents
    "CL-1238": "K13",
    # T-R14 edge check: 165 of 165 recorded readings UNDECIDED; the floor is
    # unreachable in the forward horizon
    "CL-1239": "K01",
    # lessons.jsonl: the decay monitor's lesson id carries the telemetry day,
    # so one condition repeats as a new id daily
    "CL-1240": "K08",
    # processed.jsonl: telemetry held for no profile is marked processed and
    # never re-offered
    "CL-1241": "K15",
    # telemetry.jsonl regime_edge_faded: False on every row, an unmeasured
    # input read as an observed negative
    "CL-1242": "K02",
    # a released loop executes a sibling tree's file the release manifest does
    # not pin; an absent file skips the gate
    "CL-1243": "K00:design",
    # a command input is authorised by a free-text requester; no signature
    # exists in the contract
    "CL-1244": "K00:design",
    # CL: evidence expiry compares timestamps as strings, offset-blind
    "CL-1245": "K11",
    # one order-capable Kraken key held by three read-only standing loops; its
    # rights unrecorded
    "CL-1246": "K00:design",
    # presence_records ALIVE deadline widened by the store's own outage
    # spacings (XmR over every gap)
    "CL-1247": "K04",
    # fabric presence_refresh_error on every cycle, graded GREEN by stage
    # census, alerted by nothing
    "CL-1248": "K12",
    # bar loop --live restart: section 30 restart discipline not built on the
    # registered live path
    "CL-1249": "K09",
    # T1's scoring series for the ISUS leg is never refreshed; bar refresh and
    # the freshness watch key on the research series
    "CL-1250": "K04",
    # the whole-suite set never took in the root package __init__'s own
    # import-time imports; an absence of design, not a plantable record
    "CL-1251": "K00:design",
    # a bare import of a module below a root folder is not resolved by the
    # selector; CL-623's fix covered dotted names and path strings only
    "CL-1252": "K00:design",
    # 46.3 says effective N is computed from the 180-scenario register (81.82,
    # passes); the gate computes it from the 147 scored (66.82, fails)
    "CL-1253": "K00:design",
    # IBKR submit without an order id booked SUBMITTED under the sentinel
    # 'UNKNOWN'
    "CL-1254": "K00:venue",
    # two live Sharia eligibility sources against section 29's one
    "CL-1255": "K05",
    # bar loop ignores the venue's never_existed answer on a SENT order
    "CL-1256": "K00:venue",
    # bar loop resolves and polls orders in memory only; no RESOLVED_* or
    # ORDER_STATUS row is journaled (FP18, audit R12)
    "CL-1257": "K06",
    # approval ledger passes a string to the structured authority resolver and
    # reads its exception as 'no approval required' (FP25, audit R12)
    "CL-1258": "K01",
    # T2 per-strategy melt hard-codes ruled_dd_limit 0.30; the book tier reads
    # L from config; latent drift (audit R12)
    "CL-1259": "K05",
    # bar-loop sender divides GBP pilot by a quote-currency close with no
    # FX/pence conversion (second copy of CL-1118)
    "CL-1260": "K00:venue",
    # test failures that entered the adopted release are owned by no row and
    # triaged by no session
    "CL-1261": "K15",
    # findings entered the estate in an external audit report and were neither
    # logged nor dispositioned
    "CL-1262": "K15",
    # K00:design: the manager's refusals and boot starts have no store to
    # plant a missing row in
    "CL-1263": "K00:design",
    # K09: section 28 states recovery holds authority at A0 and no code enters
    # RECOVERY on a reboot
    "CL-1264": "K09",
    # K07: the watcher's RED receipt for a dead notifier is recorded and
    # nothing carries it to a person
    "CL-1265": "K07",
    # 1308.HK ex-dividend 2026-12-04 consumed before the vendor back-adjusted
    # history: distribution never credited to T1 equity
    "CL-1266": "K15",
    # completeness trusts the whole prefix from the last-index bar's close;
    # unordered input admits an open interior bar (FP37, latent)
    "CL-1267": "K11",
    # the sidecar declares the adjusted field while a row may carry the raw
    # close; two owners of 'which field is this row' disagree
    "CL-1268": "K05",
    # the caller's holdout boundary and the recorded reservation disagree, and
    # the caller's wins
    "CL-1269": "K05",
    # rows judged by the pre-BHY release after the control was built enter the
    # weekly close unmarked, keyed by data date at p = 1
    "CL-1270": "K13",
    # g3/g4 record unruled and gate nothing; no alternative exit or sizing
    # policy is compared on the same signal
    "CL-1271": "K00:design",
    # T-R14 edge check basis names the cost registry when the cause is no T2
    # deployment (forward_edge_check.edge_state)
    "CL-1272": "K05",
    # question_proof grades a question PLANTED on a benchmark plant of any age
    # (health/question_proof.py read_questions)
    "CL-1273": "K04",
    # design: every agent role runs on one model vendor with no second-vendor
    # qualification or declared fallback (governance/agent_roles.py)
    "CL-1274": "K00:design",
    # CL-xxxx: milestone_score._jsonl drops a torn store line silently (FP46
    # part 2)
    "CL-1275": "K10",
    # CL-xxxx: current_milestone selects the contract without run_on (FP46
    # part 3); a design absence, no record to plant
    "CL-1276": "K00:design",
    # CL-xxxx: _stale outside score()'s try turns a bad as_of into 'goal
    # contract unreadable'
    "CL-1277": "K00:design",
    # T-R4 pilot_size admits NaN impact and NaN dial and returns a NaN
    # minimum; no caller (FP11, audit R12)
    "CL-1278": "K01",
    # forward judge: T-R7/T-R14 NOT ASKABLE without an F28 profile and
    # stop-out unmeasured, so 40 of 47 strategies can only be held
    # (testing/forward_judge.py)
    "CL-1279": "K01",
    # K00:design: an ack row has no provenance field to plant a wrong value
    # into
    "CL-1280": "K00:design",
    # K13: an old release's loop kept writing live stores after its
    # replacement started
    "CL-1281": "K13",
    # a NaN/inf/future timestamp cannot be rejected by the staleness gate's
    # comparisons
    "CL-1282": "K01",
    # a NaN or length-mismatched pair yields a correlation that no threshold
    # can reject
    "CL-1283": "K01",
    # closure re-probe callback ignores its seed and returns the night's
    # green, so it cannot reject (FP49, audit R12)
    "CL-1284": "K01",
    # register reads FIXED while the adopted release lacks the build; no
    # reader compares the two (audit R12)
    "CL-1285": "K05",
    # close_queue.py status/report start the close runner as a side effect of
    # a read (audit R12)
    "CL-1286": "K00:design",
    # K00:design: no rights record or export check for vendor-licensed content
    # exists to plant against
    "CL-1287": "K00:design",
    # K00:design: no host-offset measurement exists in any standing path to
    # plant against
    "CL-1288": "K00:design",
    # the returned bar and the window's own newest_close disagree on which bar
    # is latest
    "CL-1289": "K05",
    # one daily cache file still has two writers with different field and
    # window after CL-984 (FX)
    "CL-1290": "K05",
    # net_book_check admits NaN cash, NaN quantity and a negative price
    "CL-1291": "K01",
    # series_clock _pearson passes NaN and truncates unequal lengths;
    # read_period keeps a NaN r as measured
    "CL-1292": "K01",
    # two money-path readers disagree on a kept _ohlcv stem with no file moved
    # (CL-631 recurrence)
    "CL-1293": "K05",
    # six testing components built and tested, reached by no standing loop
    "CL-1294": "K03",
    # no behaviour-versus-mechanism check designed
    "CL-1295": "K00:design",
    # four binding rulings with no test proved to fail when their code is
    # gutted
    "CL-1296": "K01",
    # the detector's disk fingerprint and the release-run loops' fingerprints
    # come from different roots
    "CL-1297": "K05",
    # the promotion detector would read RED every night and is never raised
    "CL-1298": "K12",
    # no erroneous-order price or size control at the live send
    "CL-1299": "K00:venue",
    # no conformance test of a real venue order path
    "CL-1300": "K00:venue",
    # the kill drill's quarterly hook is reached by no schedule
    "CL-1301": "K03",
    # no staged or canary adoption of a release
    "CL-1302": "K00:design",
    # no rollback drill
    "CL-1303": "K00:design",
    # purged k-fold / CPCV never designed into selection
    "CL-1304": "K00:design",
    # the step-down stages of stepwise multiple testing never built
    "CL-1305": "K00:design",
    # no Bayesian evaluation of strategy performance designed
    "CL-1306": "K00:design",
    # no interval estimate on selected-strategy performance
    "CL-1307": "K00:design",
    # no trade-level resampling designed
    "CL-1308": "K00:design",
    # no cross-seed variance reading of stochastic gates designed
    "CL-1309": "K00:design",
    # no rebalance-offset test designed
    "CL-1310": "K00:design",
    # no named crisis-window replay designed
    "CL-1311": "K00:design",
    # no notional-versus-impact capacity sweep designed
    "CL-1312": "K00:design",
    # no sequential test of a forward record designed
    "CL-1313": "K00:design",
    # no live A/B comparison designed
    "CL-1314": "K00:design",
    # parameter count computed and read by no selection
    "CL-1315": "K00:design",
    # no commit-time test run was designed
    "CL-1316": "K00:design",
    # no measurement of what the suite executes
    "CL-1317": "K00:design",
    # no static name, signature or type checking
    "CL-1318": "K00:design",
    # no generated-input or fuzzing tooling
    "CL-1319": "K00:design",
    # fault-injection harnesses built and reached by no schedule
    "CL-1320": "K03",
    # no load test of the estate's own processes
    "CL-1321": "K00:design",
    # no pinned engine outputs that fail on change
    "CL-1322": "K00:design",
    # no end-to-end test of a standing loop
    "CL-1323": "K00:design",
    # no metamorphic relation applied to the engine
    "CL-1324": "K00:design",
    # no schema validation of loaded configuration
    "CL-1325": "K00:design",
    # shadow exit lines shown at 7 session starts, 0 answers, no age or
    # escalation; HC.release.authority's alarm on the '<reason>' rollback
    # muted 20 days
    "CL-1326": "K12",
    # V1/R1 read only the verdict field: a hand-written or edited verify
    # record (said WRONG, verdict VERIFIED, no run) reads READY
    "CL-1327": "K01",
    # CL-NNNN: plants NULL band flags only at >= 4/24; a 2x false-admission
    # Judge is seen ~22% of weeks; seeds never pooled
    "CL-1328": "K01",
    # CL-NNNN: close T tests the declared claim, not the fold's changed paths;
    # 28/39 closes left reachable tests unrun
    "CL-1329": "K01",
    # T2 sizes from event keys the Kraken adapter does not emit and passes a
    # vendor-suffixed symbol the adapter refuses (t2_live_run
    # _live_order_held)
    "CL-1330": "K05",
    # T2 freezes a working partial fill as the order's whole fill; the
    # remainder is never recorded (t2_live_run _fill_block/_unsettled)
    "CL-1331": "K15",
    # the IBKR connector substitutes last for a missing bid/ask and 0.0 for a
    # missing spread, while the quote recorder and the spread monitor treat
    # missing as missing
    "CL-1332": "K05",
    # the IBKR connector rejects a prefixed or 'N/A' last price by exception
    # and drops the two-sided bid/ask with it, while the quote recorder reads
    # the same rows as two-sided
    "CL-1333": "K05",
    # per-order senders hold the runner lock up to 30 s but wait only 5 s for
    # it; contention refuses valid sends as a second runner (audit depth R11)
    "CL-1334": "K06",
    # bar loop records a PERMANENT venue refusal as SUBMIT_UNKNOWN; T2
    # classifies it (audit depth R11)
    "CL-1335": "K06",
    # daemon_manager._watched falls back to 5 files on any resolver exception;
    # fingerprint flips and then misses edits (FP03)
    "CL-1336": "K13",
    # S1-1 book drops a leg-date with no comparator close and records nothing
    # (FP47)
    "CL-1337": "K15",
    # pilot-slot floor and slot contest live only in scheduler.allocate,
    # uncalled by any sender
    "CL-1338": "K03",
    # runtime reach armed in 3 of 15 loops; static_reach_misses has no caller
    "CL-1339": "K00:design",
    # a declared WAITING-HUSSAIN ask id joins no queue item; R-CL1086-2 open
    # on no surface (alerts/rulings.py)
    "CL-1340": "K14",
    # coordinator qualification scorer reads transcripts the client deletes at
    # 30 days; baseline no longer reproduces (governance/coord_speed.py)
    "CL-1341": "K06",
    # L.json tasks omit the rulings queue: 2 shown vs 244 queued
    # (reporting/owner_tasks.py)
    "CL-1342": "K05",
    # T2 keys ISUS's cache on the registry name: no ISUS_daily.csv, so
    # deployment risk UNMEASURED (HOLDING_AT_T1) and the intent has no
    # decision bar
    "CL-1343": "K05",
    # broker bar reader admits NaN/inf, high<low, duplicate starts and a
    # wrong-pair series as closed bars (FP27); bar loop 0 holders, latent
    "CL-1344": "K00:design",
    # CL-NNNN: theme map reads LIVE for a family whose every cell parks
    # MORE_HISTORY (parked_families reads AUX_FEED only)
    "CL-1345": "K00:design",
    # door_p (1-PSR) over-rejects in the tail on heavy-tailed judged series;
    # BHY input miscalibrated
    "CL-1346": "K00:measured",
    # read_prl_trail admits an undated g3 resolution under a reading dated
    # from the predictions store
    "CL-1347": "K11",
    # red_cause reads a node absent at the window start as a probe that could
    # not run (UNKNOWN) instead of a turn at or after the test's own creation
    "CL-1348": "K00:design",
    # CL: variant cap counts gate-passed cells as tried; same-day spent
    # disagrees with the store's trial count
    "CL-1349": "K05",
    # venue book reads an IBKR LSE fill's pence price as pounds on the Flex
    # path (audit R05 depth)
    "CL-1350": "K00:design",
    # no store records a fill's maker/taker role; the probe hard-codes maker
    # None (audit R05 depth)
    "CL-1351": "K00:design",
    # an absent or unreadable notifier heartbeat is graded as never-run,
    # silencing the notifier and digest dead-man checks
    "CL-1352": "K05",
    # the nightly's watcher-heartbeat age is taken against the run's start
    # clock, so it reads negative and misses a watcher that stopped during the
    # run
    "CL-1353": "K05",
    # a loop process the manager no longer records is invisible to the ghost
    # sweep, status and the adoption smoke
    "CL-1354": "K13",
    # release verify skips __pycache__ while CPython executes header-matching
    # .pyc
    "CL-1355": "K00:design",
    # a phone ruling raise reads resolved when any newer addendum lands
    # (alerts/rules.py ruling_raised newest-only)
    "CL-1356": "K12",
    # NaN price -> NaN quantity passes both senders and the Kraken adapter's
    # checks to the wire (audit depth R11)
    "CL-1357": "K01",
    # T1 runner: torn label/learning inputs owned by other loops halt every
    # leg; consumed-record wire beside them is fail-open
    "CL-1358": "K00:design",
    # section 39 T1 cost-literal scan: name stem omits plain 'cost'; scope
    # adaptive_apex only
    "CL-1359": "K00:design",
    # section 39 T10 nominal-without-effective boundary: no enforcement and no
    # test
    "CL-1360": "K00:design",
    # capital_framework._cache_path keys the cache on the registry name: ISUS
    # -> ISUS_daily.csv (absent), so BH-ISUS-001 is UNMEASURED and out of the
    # IBKR book
    "CL-1361": "K14",
    # hold route discards R-CL-16's decision-time limit and writes no f28: 34
    # hold passes have no frozen stop-out; plant: dead hold at 78% drawdown
    # holds
    "CL-1362": "K09",
    # CL-NNNN: member_trends fell flag fires on ~45% of non-decaying synthetic
    # strategies (fixed 0.10 drop, se ignored)
    "CL-1363": "K05",
    # CL: IBKR resolver accepts first symbol match, never the suffix's
    # exchange/currency
    "CL-1364": "K05",
    # CL-NNNN: intake reads the pool spawn row (family, instrument_bar_size)
    # into spec_hash and never compares it with the admitted
    # family/instrument/interval
    "CL-1365": "K05",
    # CL-NNNN: the PIT companion's population figure is never filled on a live
    # row (station params into a point rule; intraday end stamp compared as
    # text)
    "CL-1366": "K16",
    # CL-NNNN: departures.apply_listing (CP-SURV-1) is built and tested and no
    # universe writer calls it; status is the dataclass default
    "CL-1367": "K03",
    # a fill receipt and the held fill it attests can disagree and nothing
    # compares them (receipt_events / venue_book)
    "CL-1368": "K05",
    # cost scalar-vs-registry guard inactive on a premise false since
    # 2026-10-26 (audit R05 depth)
    "CL-1369": "K00:design",
    # CL-NNNN: regime estimator, decay monitor and forecaster have no single
    # composed predictor module
    "CL-1370": "K00:design",
    # two readers of one call log disagree on what a call is: the loop's
    # scorer skips back-labels, the CL-04 gate does not
    "CL-1371": "K05",
    # T2 live order edge sizes a MKT order from the venue quote with no collar
    # against the decision price
    "CL-1372": "K00:venue",
    # verify source rule: any research/ path segment is a 'note' and
    # WRONG/STALE become LEAD; 5 live checker defects passed V1
    "CL-1373": "K01",
    # T1 cache outage reads fresh: HC.freshness grades at fetch day, Q32.A1
    # reads the same cache, refresher FAILED rows unread
    "CL-1374": "K05",
    # T2 sizes from last/close only and refuses an IBKR two-sided book with no
    # last trade (audit depth challenge R09)
    "CL-1375": "K05",
    # sizing stage reads an undeclared venue minimum as 0.0 when a lot is
    # declared (audit depth challenge R09)
    "CL-1376": "K01",
    # trading_constraint.STAGE_PATHS omits scripts/loop_bars.py and the
    # standing cost runners, so they vote estate
    "CL-1377": "K00:design",
    # watcher heartbeat written non-atomically; nightly step 7 json.load
    # unguarded in main(), so a truncated file stops the nightly
    "CL-1378": "K05",
    # framework_deployment SIZES legs with no live route (CHFSGD GBP 1,852) or
    # below one venue unit (1308.HK lot 1000, ASML whole share); 21.4% of the
    # IBKR book
    "CL-1379": "K05",
    # decline_staleness red again: runtime/cash_ledger.py arrived after
    # VERIFIED_ON; fails every close's T
    "CL-1380": "K12",
    # R-CL1154 gate script carries a Binance klines endpoint outside the
    # single history channel; fails every close's T
    "CL-1381": "K05",
    # adopted CAPABILITY-checker HC receipts reach no inlet: no finding, no
    # work order, no fix-loop row (CL-1298 step 1)
    "CL-1382": "K04",
    # capital_framework pair correlation on daily closes across
    # non-overlapping venue closes, no asynchrony correction (Epps)
    "CL-1383": "K05",
    # mc_cl1039 gate reaches step_paper without hermetic_aux or a PRICE_ONLY
    # declaration
    "CL-1384": "K15",
    # c19 reads a retired door's lag dial as a live input; no writer, AMBER
    # forever
    "CL-1385": "K04",
    # a PowerShell `$x = <command>` assignment hid every shell-law rule
    "CL-1386": "K02",
    # pytest tracebacks print subprocess env dicts carrying session
    # credentials
    "CL-1387": "K00:design",
    # ask_readiness reads 're-registration' as no pre-registration (C1 false
    # NOT READY)
    "CL-1388": "K05",
    # shadow exit reads a same-day answer only from the next run day, against
    # its docstring (CL-1298 gate arm X)
    "CL-1389": "K05",
    # CL-NNNN: focused set reaches the decline tripwire only under --scanners
    # (default off)
    "CL-1390": "K03",
    # design: the ruled-by pattern admits no option between verb and 'by'
    "CL-1391": "K00:design",
    # CL-NNNN: fabric clocks and sizes unratified; may shift asset-class scope
    "CL-1392": "K00:design",
    # intraday cache rows repeated at one stamp are read as two bars
    "CL-1393": "K08",
    # a tool landed without the console guard its pin requires
    "CL-1394": "K10",
    # a module landed with a literal its pin forbids, for a reason the pin
    # cannot see
    "CL-1395": "K10",
    # spawned test children re-import the test module before their own
    # sys.path insert
    "CL-1396": "K00:measured",
    # T1 equity step x1001 with no rebase marker and no price move (S-BG-7900)
    "CL-1397": "K10",
    # a same-exposure copy across instruments is surfaced by nothing
    # (CL-1143's open half)
    "CL-1398": "K01",
    # the s46 effective-instrument verdict stands on a partial pair set
    # (CL-1144's compliance half)
    "CL-1399": "K00:design",
    # a built mechanism's owed stage re-score and re-measurement never
    # recorded, so its register item cannot close
    "CL-1400": "K05",
    # Q13 maturation legs ruled; no store carries either, router stubs both
    # with matured_on
    "CL-1401": "K09",
    # C-O8 long-leg share ruled (Q10), no producer; 1.0 neutral prior on every
    # index value
    "CL-1402": "K09",
    # table rank_basis and index_value say attention index; the cut orders
    # unfocused patches by daily vol
    "CL-1403": "K05",
    # cold-start class key 'fx' matches no patch class ('forex'); forex seed
    # weight 0.0
    "CL-1404": "K14",
    # lapsed Sharia PASS (valid_until 2026-09-30) still synced to creation;
    # never re-screened
    "CL-1405": "K04",
    # cost_vector 0.0 on every LOOK though declared UNMETERED; proposal cost
    # null on every row
    "CL-1406": "K02",
    # level_move and light_scan built and tested, no tick calls them; only L0
    # looks recorded
    "CL-1407": "K03",
    # forgetting, change detector, effective patch count, tier grid,
    # ready-rate and screening-yield terms built or recorded, never on the
    # tick's index path
    "CL-1408": "K03",
    # taxonomy, PIN/PARK writer and pre-screener built; no importer, no
    # writer, an always-empty queue
    "CL-1409": "K03",
    # P-R34 hysteresis built and tested, never called; only 1d labelled
    "CL-1410": "K03",
    # shadow slice and rotation seed in code differ from
    # shadow_preregistration.md
    "CL-1411": "K05",
    # P-R40 slice arms and P-R39 simplicity verdicts have no writer; both
    # boundary steps can never fire
    "CL-1412": "K03",
    # quota rows pending on 363 of 363 Q4 plans, spent on 0 of 181 sweeps,
    # escalated by nothing
    "CL-1413": "K12",
    # presence records dated at recut, not at attempt; one trial id per cell,
    # not per attempt
    "CL-1414": "K11",
    # hand_off occurred_at is the pool row's bar date, not the spawn date;
    # latency reads negative
    "CL-1415": "K11",
    # design: table is creation's sole instrument source; code: a reordering,
    # never a filter
    "CL-1416": "K05",
    # C-O2 ruled fields 5-7 (code, data, ledger pointer) absent from every
    # table row
    "CL-1417": "K09",
    # scheduled processes' in-place store writes, the CL-1104 backlog
    "CL-1418": "K03",
    # HC-REACH's what-runs omits the watcher and backup scheduled tasks
    "CL-1419": "K05",
    # door's shared-locus refusal raises KeyError in the preview
    "CL-1420": "K05",
    # H41 escalation id: the writer puts finding_class where the inlet reads
    # the gap class
    "CL-1421": "K05",
    # his quoted word read as a partial qualifier: the ledger rules it, the
    # reader drops it
    "CL-1422": "K05",
    # a per-day budget line read with a lifetime spend total
    "CL-1424": "K07",
    # a vendor-charged failed call ledgered at zero cost
    "CL-1425": "K07",
    # cold-start seed applied on every tick, recorded in no store; C-D13
    # ungradeable from the ledger
    "CL-1427": "K14",
    # the snapshot walker prunes data/cache while the class table names 4,038
    # files there evidence ledgers
    "CL-1423": "K05",
    # the live object store refuses writes transiently while only the
    # scratch-git path retries
    "CL-1428": "K05",
    # the backup skips data/cache as refetchable while the vintage ledgers in
    # it cannot be re-fetched
    "CL-1429": "K05",
    # the allocator's freeze path returns 0 while run_tick reads non-None as a
    # rank map; the two disagree on what 'skip' is
    "CL-1426": "K05",
    # a hand fold and fold_apply.apply_pin disagree on the ratchet pair's
    # shape (comment between BASELINE and VAULT); every auto fold deferred
    "CL-1430": "K05",
    # the table names equity/fx by full vendor spelling, the consumer matches
    # on the base only: two owners of one instrument identity disagree
    "CL-1431": "K05",
    # a table-to-instrument join cut to a base pairs two listings of one name
    # across exchanges
    "CL-1432": "K05",
    # CL-NNNN: exploration slice sized once (2026-09-04), builder never called
    "CL-1435": "K04",
    # CL-NNNN: crowding term absent from the index since 2026-09-02
    "CL-1436": "K00:design",
    # ibkr_backfill never says a statement's fills will carry no price unit
    # (F79 leftover)
    "CL-1434": "K05",
    # C-O9/C-O10 extractability priors with no producer (split from CL-1402)
    "CL-1433": "K09",
    # a young seam reading decides a raw split already adjusted (simulated)
    "CL-1437": "K00:measured",
    # check A joins every hand-off record's PROVISIONALS, so a corrected
    # record cannot retract an id
    "CL-1438": "K00:design",
    # CL-1035 park writer records register-open rows, reader subtracts
    # fold-note rows: park born lapsed
    "CL-1439": "K00:measured",
    # C-O9 edge life measured nowhere (split from CL-1433)
    "CL-1440": "K09",
    # a screening lookup falls back to a base, so a bare register key speaks
    # for every listing of that name
    "CL-1441": "K05",
    # TECH_US_daily.csv adjusted_close history not restated for the 2022-11-30
    # 4:1 split (4.0x the ohlcv adjusted_close before it)
    "CL-1442": "K04",
    # stamp_weights.json written each boundary by the P-R40 step; no module
    # reads it, drop_attention_level never applied
    "CL-1443": "K07",
    # exploration slice fraction written, never read (no table draw)
    "CL-1444": "K07",
    # test_scanners sees .glob/.rglob methods only;
    # glob.glob(os.path.join(root, PAT)) census never selected
    "CL-1445": "K12",
    # run_scratch's transient marks miss git's could-not-lock-config text
    "CL-1446": "K05",
    # holdout_is_thin read off a DatedBoundary attribute that does not exist;
    # always False
    "CL-1447": "K02",
    # dispatcher re-hands a no-open-row cluster whose close is held; no park
    # possible
    "CL-1448": "K00:measured",
    # check A unions every hand-off report's PROVISIONALS while check H reads
    # the newest
    "CL-1449": "K00:design",
    # a refresher target that is listed but never asked: a cache that silently
    # stops advancing
    "CL-1450": "K04",
    # a step-4 gate's live clause reads the record its own build changed, so
    # it can never pass again
    "CL-1451": "K05",
    # estate copy races live atomic writers: a vanished .tmp kills
    # make_estate_copy (F190 close -317 died 3x)
    "CL-1452": "K10",
    # AoP-conditional Kraken rung ruled (add. 369 item 26) and never built;
    # the ruled act would make the ladder refuse
    "CL-1454": "K09",
    # a new registry reader bypasses the ruled void list
    "CL-1453": "K09",
    # E2-3 oracle direction-blind, injected direction unconfirmed on Kraken
    # (R-CL1044-1)
    "CL-1455": "K00:design",
    # Kraken fee writer uses legacy fee-info, records no AoP input; AoP rung
    # identified by stated rate only
    "CL-1456": "K09",
    # standing unowned reds are named, never drafted, so the exact-node excuse
    # route has no input and closes never close
    "CL-1457": "K12",
    # router refuses or splits credit by sum-to-1 weights; the ruled contract
    # keeps separate stock and group records
    "CL-1458": "K02",
    # remaining work written into a settled cell is read by no open-row reader
    "CL-1459": "K07",
    # live-state tripwire: spread samples now take three distinct tick states
    # on 48 of 248 kraken rows since r20261207 (2026-12-08)
    "CL-1460": "K00:measured",
    # the DISJOINT pin's ruled meeting set omits R-CL694-1's 32 registrations,
    # which now enter the fabric's focus (7 on 2026-12-18)
    "CL-1461": "K05",
    # G reads a base and T does not, so the two close checks disagree on a red
    # standing before the fold
    "CL-1463": "K05",
    # ghost sweep fails open on a failed descendants read and kills managed
    # loops; kill recorded without read-back
    "CL-1462": "K09",
    # design: a ruled-off switch, the residual of CL-1436
    "CL-1465": "K00:design",
    # live-path residual of CL-1112: a sub-x10 print the 1h record does not
    # confirm reaches a live order unguarded
    "CL-1464": "K03",
    # design gap beside CL-701 and CL-930: an extending claim's wait reserves
    # nothing, so a later extender is granted ahead of it
    "CL-1466": "K00:design",
    # process count and commit charge read by nothing; a 50/h process leak
    # exhausted commit unseen for days
    "CL-1467": "K04",
    # CL-1095 residual: cl351 J5 read under machine load
    "CL-1468": "K12",
    # CL-1095 residual: f06 E twin 46/48 labels after CL-738
    "CL-1469": "K12",
    # CL-1095 residual: cl409 commit-dependent red, bisect owed
    "CL-1470": "K12",
    # CL-1095 residual: f10 I5 STATE red uncarried, waits on quote-sampling
    # day
    "CL-1471": "K12",
    # CL-1296 route, step 5: a demand-driven renewal read with a scheduled
    # job's absence window; replayed over the live receipts
    "CL-1472": "K00:measured",
    # a scoped stop written under a key the live loop's order never reads
    # (vendor vs bare spelling)
    "CL-1473": "K14",
    # CL-1442 residual: direct _ohlcv adjusted_close readers bypass the
    # split-break reading
    "CL-1474": "K04",
    # census reach read a budget table (names -> numbers) as launches
    "CL-1475": "K09",
    # CMD-006's emit duration vs its 120 s runner limit is recorded and never
    # read
    "CL-1476": "K07",
    # legacy cache sidecars never refetched read UNDECLARED forever (CL-1400's
    # L04 re-score, 2026-12-21)
    "CL-1477": "K05",
    # mc_f70 guess_small reds S4 by emptying its scope, never exercising the
    # catch
    "CL-1485": "K01",
    # breadth feeds read vendor adjusted closes over windows the CL-1442 break
    # reading cannot read
    "CL-1480": "K04",
    # R-CL246-1 finding: the ruled BH q 0.15 weekly bar admits ~0.37 of null
    # families per 13 weeks at today's density
    "CL-1478": "K01",
    # CL-1201 residual: four one-off fetch scripts still bypass the
    # verification gate
    "CL-1481": "K05",
    # CL-1201 residual: aux feed sidecars carry no verification state
    "CL-1482": "K05",
    # CL-1113 residual: creation backtest still steps weekend FX bars
    "CL-1483": "K03",
    # CL-1111 residual: T1 net of withholding, creation and T0 gross
    "CL-1484": "K00:design",
    # the K13 planter plants the tree-mode fault into a copy whose loops run a
    # release
    "CL-1488": "K13",
    # release.export manifest and stamp written in place; a kill mid-build
    # tears RELEASE.json
    "CL-1486": "K03",
    # a report line naming the wrong cause on a pure verdict: no store to
    # plant in
    "CL-1487": "K00:measured",
    # CL-n: close_queue cancel records stale rows from the raw register, not
    # the fold-aware reading the runner skips by (CL-1019)
    "CL-1489": "K05",
    # K10: concurrent writers of L.json and emit_seq.txt overlap once the
    # build outgrows the lock's wait and stale limits
    "CL-1490": "K10",
    # K00:design: the dispatcher has no role or close-only distinction to
    # plant against; no benchmark planter class
    "CL-1491": "K00:design",
    # a governance route that does not exist: no store to plant in
    "CL-1492": "K00:design",
    # a spec question (H32 improving, allocator) no code grades
    "CL-1493": "K09",
    # P-R40 drop_attention_level written per class, no allocator applies it
    # (split from CL-1443)
    "CL-1494": "K07",
    # a register row's shape broken at commit on the fault-log table,
    # unwatched by the row-shape guard
    "CL-1496": "K05",
    # CL-1469's historical rows: a dated correction event labels the 89
    # unlabelled -NESTED trials
    "CL-1479": "K12",
    # a build added an unexplained salted hash() the CL-134 census refuses
    "CL-1495": "K05",
    # bar loop pending mark never resolved across runs (F268 batch 2
    # follow-on)
    "CL-1497": "K09",
    # CL-1480 sibling: constituent-volume append mixes adjustment bases (no
    # overlap re-read)
    "CL-1499": "K04",
    # the trial registry's writer drops the record V4 `registered_on` field at
    # the file
    "CL-1498": "K16",
    # a closed 24/7 bar consumed as trusted and restated by the vendor next
    # publish (BTC-USD.CC, up to ~13%)
    "CL-1500": "K15",
    # no sender reads account cash before an entry (CL-1168 residual)
    "CL-1501": "K09",
    # the gate selector drops the root package's import-time closure; CL-1251
    # fixed the test selector only
    "CL-1504": "K00:design",
    # no dated equity series for S1-6 to read at a window's end
    "CL-1502": "K00:design",
    # S1-1 comparator close carried forward with no age limit
    "CL-1503": "K00:design",
    # a vendor daily that changes unit (x1000) with 4-decimal quantisation
    # before the step, unmarked (MXNZAR.FOREX)
    "CL-1506": "K04",
    # stage derivation cannot place runtime-dir and tuple store paths (A11
    # found)
    "CL-1507": "K05",
    # CL-1499 residual: overlap re-read blind to a late event dated before the
    # overlap
    "CL-1508": "K04",
    # a holiday rule dated today is read for every past year: the calendar
    # answers a past date with a later rule
    "CL-1517": "K11",
    # a standing loop reads a cache file with a plain open outside the pair
    # door (F284 benchmark read)
    "CL-1509": "K05",
    # git file holds recur, cause never located (CL-550 residual)
    "CL-1511": "K12",
    # metal class from a code list, not the universe key (CL-301 residual)
    "CL-1512": "K05",
    # provisional ruled numbers with no carrier row (R-CL1086-2)
    "CL-1513": "K09",
    # settled-cell residual backlog, CL-1459 slice ASKED (first)
    "CL-1514": "K07",
    # settled-cell residual backlog, CL-1459 slice RU
    "CL-1515": "K07",
    # settled-cell residual backlog, CL-1459 slice RC
    "CL-1516": "K07",
    # T2 sends a MKT order whatever the quote's divergence or age; no refusal
    # bound (CL-1372 residual)
    "CL-1510": "K00:venue",
    # R-24 (c) admits a note on any A/B row (NOT USED counts) and refuses one
    # honestly empty under addendum 1833
    "CL-1518": "K05",
    # F70 gate S9 plant trust_witness cannot red once LOCATED_STEP is on (two
    # defences)
    "CL-1520": "K01",
    # a missing liveness field in an append-only ledger: no detector to plant
    # against until one exists
    "CL-1521": "K00:design",
    # leak paging held in shadow until a trial 3 on recorded days
    "CL-1519": "K04",
    # K09: addendum 1833's full-text rule is ruled and not enforced by the
    # readiness check
    "CL-1505": "K09",
    # F70 gate exactness paired by position; a drop reads inexact (step on,
    # seed 20270303)
    "CL-1522": "K05",
    # the provisionals reader misses the ledger's current PROVISIONAL wording
    "CL-1523": "K00:design",
    # residual of settled CL-1004 carried by no row (CL-1459)
    "CL-1524": "K07",
    # residual of settled CL-1080 carried by no row (CL-1459)
    "CL-1525": "K07",
    # residual of settled CL-1265 carried by no row (CL-1459)
    "CL-1526": "K07",
    # residual of settled CL-1339 carried by no row (CL-1459)
    "CL-1527": "K07",
    # residual of settled CL-1367 carried by no row (CL-1459)
    "CL-1528": "K07",
    # residual of settled CL-1387 carried by no row (CL-1459)
    "CL-1529": "K07",
    # residual of settled CL-361 carried by no row (CL-1459)
    "CL-1530": "K07",
    # residual of settled CL-664 carried by no row (CL-1459)
    "CL-1531": "K07",
    # residual of settled CL-679 carried by no row (CL-1459)
    "CL-1532": "K07",
    # residual of settled CL-679 carried by no row (CL-1459)
    "CL-1533": "K07",
    # residual of settled CL-722 carried by no row (CL-1459)
    "CL-1534": "K07",
    # residual of settled CL-728 carried by no row (CL-1459)
    "CL-1535": "K07",
    # residual of settled CL-762 carried by no row (CL-1459)
    "CL-1536": "K07",
    # residual of settled CL-767 carried by no row (CL-1459)
    "CL-1537": "K07",
    # residual of settled CL-801 carried by no row (CL-1459)
    "CL-1538": "K07",
    # residual of settled CL-856 carried by no row (CL-1459)
    "CL-1539": "K07",
    # residual of settled CL-878 carried by no row (CL-1459)
    "CL-1540": "K07",
    # residual of settled CL-880 carried by no row (CL-1459)
    "CL-1541": "K07",
    # residual of settled CL-881 carried by no row (CL-1459)
    "CL-1542": "K07",
    # residual of settled CL-910 carried by no row (CL-1459)
    "CL-1543": "K07",
    # residual of settled CL-911 carried by no row (CL-1459)
    "CL-1544": "K07",
    # residual of settled CL-935 carried by no row (CL-1459)
    "CL-1545": "K07",
    # residual of settled CL-970 carried by no row (CL-1459)
    "CL-1546": "K07",
    # residual of settled CL-979 carried by no row (CL-1459)
    "CL-1547": "K07",
    # design gap: no reviewer team; review is one advisory single-model role
    # (Hussain's direction 2026-12-22)
    "CL-1548": "K00:design",
    # misplaced_prints deletes real bars after a step application of a small
    # factor (coincidental tick-grid repeats)
    "CL-1549": "K00:measured",
    # provisional admission reads fold-noted DONE rows as open kept kinds (two
    # readers of the board disagree)
    "CL-1550": "K00:design",
    # a declared landing exception (four-step line) admits a note missing an
    # R-24 (c) leg with no end or reader
    "CL-1551": "K12",
    # measured: witness_step's stale-close skip reads the wide identity
    # CL-1549 narrowed
    "CL-1552": "K00:measured",
    # bg session name nameSource peer refused as undeclared; launcher sessions
    # stall at first commit
    "CL-1553": "K00:design",
    # design: a comment on a decision path misstates its owner's ruled
    # behaviour
    "CL-1554": "K00:prose",
    # phase ledger nightly job built, not scheduled (R-CL77-2 W1b)
    "CL-1555": "K03",
    # R-CL1484-1 gate store leg reads the hosting tree's aux (CL-1016's
    # mechanism)
    "CL-1556": "K05",
    # the later-catch writer exists; the fault door, where later finds arrive,
    # never calls it
    "CL-1557": "K03",
    # identity reading admits source-less registry names (CL-1553 four steps)
    "CL-1558": "K07",
    # IBKR market-on-open fill unbounded at the cross (no limit band)
    "CL-1559": "K09",
    # standing-loop reader added without its CL-544 census declaration
    "CL-1560": "K07",
    # fix_blast names its record by run day and truncates it, so a same-day
    # run replaces a committed record (measured, A13's b3dc8413)
    "CL-1561": "K05",
    # the provisionals confirm reader binds by addendum number only
    "CL-1562": "K00:design",
    # design: a committed-record reader reads the caller's worktree file, not
    # the working line
    "CL-1563": "K00:design",
    # the shared copy's merge base is chosen older than the copy because an
    # in-place edit scores as a missed landing
    "CL-1564": "K05",
    # the search space's own shape: which techniques the pre-registered family
    # set should contain (addendum 1914)
    "CL-1565": "K00:design",
    # R-24 ratchet counts an admitted empty-leg note against the nonconforming
    # pin (four-step counted apart, empty leg not)
    "CL-1566": "K05",
    # the live tree's index disagrees with HEAD and a gate reads the index's
    # view as the committed state
    "CL-1567": "K05",
    # the search space lacks a replicated family (carry) and the feed it needs
    # (CL-1565 survey)
    "CL-1568": "K00:design",
    # tail linkage a priori 0.85 above every patch-basket link: every taxonomy
    # cut is all singletons
    "CL-1569": "K02",
    # a second writer of the vault register skips the door's lock and erases a
    # door row in the window
    "CL-1570": "K05",
    # a refused vault ruling write leaves its cells in the working copy that
    # HEAD does not carry
    "CL-1571": "K05",
    # residual of settled CL-100 carried by no row (CL-1459)
    "CL-1574": "K07",
    # residual of settled CL-1026 carried by no row (CL-1459)
    "CL-1575": "K07",
    # residual of settled CL-1045 carried by no row (CL-1459)
    "CL-1576": "K07",
    # residual of settled CL-1072 carried by no row (CL-1459)
    "CL-1577": "K07",
    # residual of settled CL-1076 carried by no row (CL-1459)
    "CL-1578": "K07",
    # residual of settled CL-1194 carried by no row (CL-1459)
    "CL-1579": "K07",
    # residual of settled CL-1282 carried by no row (CL-1459)
    "CL-1580": "K07",
    # residual of settled CL-1290 carried by no row (CL-1459)
    "CL-1581": "K07",
    # residual of settled CL-1413 carried by no row (CL-1459)
    "CL-1582": "K07",
    # residual of settled CL-48 carried by no row (CL-1459)
    "CL-1583": "K07",
    # residual of settled CL-514 carried by no row (CL-1459)
    "CL-1584": "K07",
    # residual of settled CL-559 carried by no row (CL-1459)
    "CL-1585": "K07",
    # residual of settled CL-742 carried by no row (CL-1459)
    "CL-1586": "K07",
    # residual of settled CL-760 carried by no row (CL-1459)
    "CL-1587": "K07",
    # residual of settled CL-764 carried by no row (CL-1459)
    "CL-1588": "K07",
    # residual of settled CL-813 carried by no row (CL-1459)
    "CL-1589": "K07",
    # residual of settled CL-815 carried by no row (CL-1459)
    "CL-1590": "K07",
    # residual of settled CL-835 carried by no row (CL-1459)
    "CL-1591": "K07",
    # residual of settled CL-844 carried by no row (CL-1459)
    "CL-1592": "K07",
    # residual of settled CL-845 carried by no row (CL-1459)
    "CL-1593": "K07",
    # residual of settled CL-917 carried by no row (CL-1459)
    "CL-1594": "K07",
    # residual of settled CL-931 carried by no row (CL-1459)
    "CL-1595": "K07",
    # residual of settled CL-946 carried by no row (CL-1459)
    "CL-1596": "K07",
    # residual of settled CL-967 carried by no row (CL-1459)
    "CL-1597": "K07",
    # residual of settled CL-984 carried by no row (CL-1459)
    "CL-1598": "K07",
    # a research read path writes lock sidecars beside live stores (CL-1442
    # readers via the locked _read_cached)
    "CL-1601": "K05",
    # a readiness check refuses a commit for a file that cannot affect what it
    # protects
    "CL-1602": "K00:design",
    # a waiting claim whose session stopped is still read as a live
    # reservation by the claim decision
    "CL-1603": "K04",
    # the listing-status derivation knows no rename (EOS to A)
    "CL-1604": "K00:design",
    # residual of settled CL-1141 carried by no row (CL-1459)
    "CL-1605": "K07",
    # residual of settled CL-1200 carried by no row (CL-1459)
    "CL-1606": "K07",
    # residual of settled CL-1222 carried by no row (CL-1459)
    "CL-1607": "K07",
    # residual of settled CL-1427 carried by no row (CL-1459)
    "CL-1608": "K07",
    # residual of settled CL-1438 carried by no row (CL-1459)
    "CL-1609": "K07",
    # residual of settled CL-1457 carried by no row (CL-1459)
    "CL-1610": "K07",
    # residual of settled CL-199 carried by no row (CL-1459)
    "CL-1611": "K07",
    # residual of settled CL-213 carried by no row (CL-1459)
    "CL-1612": "K07",
    # residual of settled CL-253 carried by no row (CL-1459)
    "CL-1613": "K07",
    # residual of settled CL-298 carried by no row (CL-1459)
    "CL-1614": "K07",
    # residual of settled CL-352 carried by no row (CL-1459)
    "CL-1615": "K07",
    # residual of settled CL-403 carried by no row (CL-1459)
    "CL-1616": "K07",
    # residual of settled CL-65 carried by no row (CL-1459)
    "CL-1617": "K07",
    # residual of settled CL-696 carried by no row (CL-1459)
    "CL-1618": "K07",
    # residual of settled CL-774 carried by no row (CL-1459)
    "CL-1619": "K07",
    # residual of settled CL-847 carried by no row (CL-1459)
    "CL-1620": "K07",
    # residual of settled CL-964 carried by no row (CL-1459)
    "CL-1621": "K07",
    # the revert guard blames once per hunk on the 4 MB register
    "CL-1634": "K00:design",
    # T2 and bar loop: the ruled venue stop after a live fill, not built
    # (unreachable until a strategy declares stop_bps)
    "CL-1622": "K09",
    # a declared-identity rule applied on the routes is missing on the hook
    # path that records a session's state
    "CL-1623": "K05",
    # CL-1572 (RECAST 2026-12-23, A15): a WAITING-CLEAR declared in an earlier
    # context of the same job read as the live context's own (BUSY was right)
    "CL-1572": "K05",
    # CL-1573: the session uuid passed where the CLI takes the short job id
    "CL-1573": "K14",
    # creation spawns the newest convention version, ignoring its effective
    # date that the forward and the check honour
    "CL-1624": "K05",
    # spawn paths outside the hub read the book candidate and E_FIELDS, not
    # the ruled convention
    "CL-1625": "K05",
    # decline_staleness fires on runtime/account_cash.py (F268 / CL-1501
    # arrival); declines not re-read against it
    "CL-1599": "K12",
    # test_cost_dial planted pass red only in the close's linked layout (ENV),
    # green unlinked; no row names it
    "CL-1600": "K12",
    # fold_clusters reads finished-ness from CL_DISPOSITION and Status only,
    # never the fold note
    "CL-1626": "K00:design",
    # test_fix_blast reads newest blast by file name vs newest addendum by
    # rindex; board SKIPPED rows count as moved
    "CL-1628": "K12",
    # a tool added after CL-853 sets no UTF-8 console before its main prints
    # (gate_census.py)
    "CL-1627": "K09",
    # an act's return code read as the state it should produce (a stop's exit
    # as the job's exit)
    "CL-1630": "K05",
    # a pass that reads every waiting state acts on one and leaves the others
    # to a human relay
    "CL-1631": "K05",
    # a notice keyed on one kind of blocker (a holder) misses the other kind
    # (a reservation)
    "CL-1632": "K05",
    # CL-1129's private id re-added after O3: G4 refuses only at push, nothing
    # at commit
    "CL-1629": "K00:design",
    # a sha256 of a low-entropy id treated as a mask (reversible by search)
    "CL-1638": "K00:design",
    # a budget the record now makes measurable and nobody has set: a design
    # gap, not a fault a planter class names
    "CL-1633": "K00:design",
    # a reader keyed on who wrote a record misses the same record written by
    # another route
    "CL-1635": "K05",
    # a pass that observes a stalled state records it once and tells nobody
    "CL-1636": "K05",
    # CL-1087's vote compares operands from two reference machines; inverts on
    # the gate it was built for
    "CL-1637": "K00:design",
    # provisional of settled CL-1024 invisible to the list (CL-1459)
    "CL-1639": "K07",
    # provisional of settled CL-154 invisible to the list (CL-1459)
    "CL-1640": "K07",
    # provisional of settled CL-683 invisible to the list (CL-1459)
    "CL-1641": "K07",
    # provisional of settled CL-799 invisible to the list (CL-1459)
    "CL-1642": "K07",
    # provisional of settled CL-825 invisible to the list (CL-1459)
    "CL-1643": "K07",
    # provisional of settled CL-859 invisible to the list (CL-1459)
    "CL-1644": "K07",
    # provisional of settled CL-872 invisible to the list (CL-1459)
    "CL-1645": "K07",
    # provisional of settled CL-890 invisible to the list (CL-1459)
    "CL-1646": "K07",
    # provisional of settled CL-926 invisible to the list (CL-1459)
    "CL-1647": "K07",
    # provisional of settled CL-932 invisible to the list (CL-1459)
    "CL-1648": "K07",
    # provisional of settled CL-948 invisible to the list (CL-1459)
    "CL-1649": "K07",
    # provisional of settled CL-981 invisible to the list (CL-1459)
    "CL-1650": "K07",
    # the ruled two-month own-bars confidence-weighted maturation credit was
    # never designed
    "CL-1651": "K00:design",
    # no no-learning control measures whether paper credit improves creation
    "CL-1652": "K00:design",
    # the drill store is written nightly and read by no health question, so an
    # overdue or failed drill turns nothing AMBER
    "CL-1653": "K07",
    # a research-only import with no declaration route outside the release
    # lock (the census and the lock share roots)
    "CL-1654": "K05",
    # T2 holds the account lock through its fill wait, so a bar order behind
    # it is lost
    "CL-1655": "K00:venue",
    # H32 improving GREEN rests on focus graded against its own residual or
    # its own past rate; no control
    "CL-1656": "K01",
    # CL-536's gate worlds lack the decision-bar and OHLCV reads CL-1510 and
    # CL-479 added; first sends refused before the venue, U4 fires vacuously
    "CL-1666": "K04",
    # promotion_judge_check.correct's SKIPPED detail disagrees with the
    # monitor contract's waiting-on vocabulary
    "CL-1657": "K05",
    # release.py's printed NEW failures and the comparison's candidate
    # outcomes disagree on what a missing test is
    "CL-1658": "K05",
    # the gate's planted harness and test_select's harness call disagree on
    # the harness signature
    "CL-1659": "K05",
    # the gate's argument contract and the release gate's NEEDS_ARGS reading
    # disagree
    "CL-1661": "K05",
    # the replay compares against a recorded output whose live input has moved
    # on
    "CL-1662": "K04",
    # the gate's runtime and the runner's budget disagree
    "CL-1663": "K05",
    # the sandbox's declared seal and its measured probe disagree
    "CL-1664": "K05",
    # the shipped resolver and the pre-fold resolver disagree on the live tree
    "CL-1665": "K05",
    # the shipped hold decision and the planted truth disagree
    "CL-1667": "K05",
    # the gate's founding-prefix rule and the cluster map's move-out rule
    # disagree
    "CL-1668": "K05",
    # replay child called functions no older release ships; every arm raised
    # (fixed b0d9befa0)
    "CL-1670": "K06",
    # replay agreement rate written nightly, no health step reads it
    "CL-1671": "K07",
    # KC5 not handed its electorate at judgement; recorded as absence
    "CL-1672": "K03",
    # no dated publication/sample-end store for decay plateaus
    "CL-1673": "K16",
    # the GBP fx leg is 16 days stale and the reader prefers a stale direct
    # file over a fresh inverse
    "CL-1674": "K04",
    # IBKR declares no volume increment to the sizing stage, so its quantity
    # is never rounded
    "CL-1675": "K00:venue",
    # the F22 FX arm reads an absent live store as RED instead of
    # cannot-evaluate
    "CL-1669": "K05",
    # a notice's text and the act its own pass takes say different things
    # about one session
    "CL-1679": "K05",
    # CL-554 replay pools a live, growing nightly stream: same selector,
    # different verdict
    "CL-1676": "K06",
    # H1 probe scores harness alone; CL-1251 moved root-package reach into
    # boot
    "CL-1677": "K05",
    # CL-554 dynamic sample copies reach without boot; reports token_owner as
    # 59 misses
    "CL-1678": "K05",
    # a vault-register claim spelled absolute or vault: is a different unit
    # from the path the commit route checks
    "CL-1680": "K05",
    # validation_shadow kc5_reading names the open section 8 qualifier ruled
    "CL-1681": "K05",
    # cross_asset_validation length-defect sign contradicts the measured KC1
    # vote
    "CL-1682": "K05",
    # a selector version bump landed without the replay record its own gate
    # reads
    "CL-1660": "K05",
    # done_keys reads a fold-noted row as finished with no close active or
    # owed; a cancelled close strands it
    "CL-1683": "K00:design",
    # cost_blocks_for docstring says empty dict, code returns the __error__
    # sentinel
    "CL-1684": "K05",
    # no store of the panel's decay root for the durability check
    "CL-1685": "K16",
    # published-effect citations without a full-text sample period
    "CL-1686": "K16",
    # a module arrived on the decline surface without the decline re-read
    # (fourth time)
    "CL-1687": "K12",
    # edge_decay material flag recorded on judged rows is ~40% noise at
    # development lengths, unmarked
    "CL-1688": "K16",
    # the ask tier assumes free text from the configured chat; the configured
    # chat is a privacy-mode group, and a DM is dropped as foreign, silently
    "CL-1689": "K05",
    # no pre-registered weekly rule moves the learning/control split on
    # evidence
    "CL-1691": "K00:design",
    # a gate's plant and a later guard (CL-1187) both own the double-send
    # stop; the plant's target no longer isolates its mechanism
    "CL-1692": "K05",
    # residual of CL-1306: a two-group estimator owed against a new
    # pre-registration
    "CL-1693": "K00:design",
    # K00:design: a missing method (overlap-robust SEM in the calibration
    # statistics), no store to plant against
    "CL-1694": "K00:design",
    # the screen's calibrated p carries no Monte Carlo band or seed rerun
    # (F302 residual of CL-1309)
    "CL-1695": "K00:design",
    # release replay lists split leg keys on | not ::, naming ids no strategy
    # has
    "CL-1696": "K14",
    # a test method absent for the creation loop's whole cycle: no store to
    # plant in
    "CL-1697": "K00:design",
    # a gate's own memory footprint starves the host; the slot cap counts
    # gates, not memory
    "CL-1700": "K12",
    # F2's key-name match reads a state name (UNDECIDED) as a deciding input
    "CL-1701": "K01",
    # integrity gate reads offsetless ts as host-local time
    "CL-1698": "K11",
    # evidence expiry pass skips promoted and weakened beliefs
    "CL-1699": "K11",
    # carrier of settled CL-1238's owed S4U cause test (F107 residual)
    "CL-1702": "K07",
    # carrier of settled CL-1281's Stage 1 cohort question (F107 residual)
    "CL-1703": "K07",
}

#: What the LOGGED instances touched, per class. A planter must stay off
#: these: catching the original again is hindsight, and hindsight is the
#: figure the first design was fitted to.
LOGGED: Dict[str, Tuple[str, ...]] = {
    # CL-349 (2026-10-22): the ensemble station's footprint key is the logged
    # instance, so the station-skip target plants other stations' keys only.
    "K01": ("drawdown_envelope", "regime_lag", "edge_screen", "bg_data_gate",
            "judged_object"),
    "K02": ("w_form", "origin_reference", "stamp", "tier"),
    "K03": ("regime_exit", "regime_forecast", "pbo", "signal_permutation",
            "spec_ensemble", "run_nested_test", "aux_trend", "aux_extreme",
            "volume_spike", "lead_lag"),
    "K04": ("universe_u-", "breadth", "aux"),
    "K05": ("eff_n", "cluster_trials", "KU_HYPS", "504", "round_trip"),
    "K06": ("kc1_risk_gate", "kc2_return_floor", "kc_reason", "bg_progress"),
    "K07": ("g2_creation_score", "tier_split", "waiver", "bandit"),
    "K08": ("paper_running_score", "r_volume_spike", "trades_for"),
    "K09": ("R-CL-14", "R-CL-17", "R-CL-18", "R-CL-27", "R-CL-29", "R-CL-30"),
    "K10": ("data/cache", "bg_regime_lag_live"),
    "K11": ("data/cache",),
    "K12": ("bg_progress", "fetch"),
    #: CL-1488: and the stores the release-model instances were found in
    #: (CL-1238's outbox; the eleven CL-1281 names), whole paths so no
    #: closure file of the tree-mode plant is excluded by a substring
    "K13": ("run_specifications", "data/alerts/outbox.jsonl",
            "data/tester/loop_progress.jsonl", "data/prospecting/loop_progress.jsonl",
            "data/forward/fill_capture_runs.jsonl", "data/tester/telemetry.jsonl",
            "data/tester/t1_state.jsonl", "data/tester/probe_runs.jsonl",
            "data/loop_state/regime_loop_calls.jsonl",
            "data/health/venue_fee_measurements.jsonl",
            "data/health/per_instrument_cost.jsonl",
            "data/health/kraken_kappa_samples.jsonl"),
    "K14": ("bg_hunt_allocation", "arms", "cost_registry"),
    "K15": ("bg_failures", "bg_passes", "held_out"),
    "K16": ("regime_label", "cluster_id", "kc4_pool"),
    #: the logged design absences the reference names: PIT replay, the
    #: notifier, the hypothesis registry, provenance. A planter naming any of
    #: these would be catching the original again.
    "K17": ("pit_reconstructor", "telegram", "notifier", "hypothesis_registry",
            "provenance", "family_mechanism", "quality_checks", "regime_fit"),
    #: the logged long function (CL-19) and the two the first live survey
    #: named beside it
    "K18": ("loop_background", "process_market_event", "run_full_assurance"),
}

GRADES = ("MISSED", "NOTICED", "INDISCRIMINATE", "SHADOW", "CAUGHT")
ALARM = ("AMBER", "RED")


@dataclass(frozen=True)
class Plant:
    klass: str
    target: str                 #: one line: what was planted, and where.
    files: Tuple[str, ...]      #: repo-relative paths written.
    tokens: Tuple[Tuple[str, ...], ...]  #: alternatives; each is all-of.
    benign: bool = False        #: the healthy twin, not the fault.


class PlantUnavailable(RuntimeError):
    """No candidate target exists in this copy. Reported as NOT PLANTED —
    never as a miss, which would blame the checker for the planter."""


# --------------------------------------------------------------------------
# The estate copy.
# --------------------------------------------------------------------------

COPY_DIRS = ("adaptive_apex", "scripts", "tools", "config", "tests", "data")
#: The counterfactual inputs one section reads, and the benchmark's own
#: history — the nightly's detector gate reads it to decide what runs in
#: shadow, and a copy without it would shadow more than the estate does.
EXTRA_DIRS = ("artifacts/counterfactual", "artifacts/health_benchmark")
#: Never copied, at any depth. `secrets` and any `.env` file are here so the
#: benchmark can never duplicate a credential; the rest is bulk.
NEVER_COPIED = frozenset({"secrets", ".git", "legend", "legacy", "logs",
                          "__pycache__", ".pytest_cache"})
#: The pages are copied too (2026-10-02): the field-reach question counts a
#: page as a reader, and a copy without the pages read fifteen fields as
#: unread that the live estate did not.
ROOT_SUFFIXES = (".yaml", ".yml", ".md", ".txt", ".py", ".xlsx", ".html", ".js")
#: Intraday bar files are 2.5 GB and the nightly reads none of them
#: (measured 2026-10-02: one open-logged run, no read under the cache but
#: the provenance files). Daily bars and every provenance file are kept.
_INTRADAY = re.compile(r"_\d+[mh]\.csv$")


def _ignore(dirpath: str, names: List[str]) -> List[str]:
    out = []
    for n in names:
        if n in NEVER_COPIED or n.startswith(".env") or n.startswith("~$"):
            out.append(n)
        elif _INTRADAY.search(n):
            out.append(n)
    return out


#: F20 / CL-993 (session A8, 2026-11-30; research/R-CL993-benchmark-copied-a-worktree.md). The one folder
#: whose source is the STORE root, not the code root. Everything else a copy takes (code, config, tests, the
#: two artifact folders, the root pages) is the tree's own, tracked or edited by the session that runs it.
STORE_DIRS = ("data",)
#: ARCH-06 §28.F (v1.7, ruled 2026-10-28, ledger addendum 932): from this day a session's worktree carries NO
#: link onto the live stores. A history row written before the runner recorded its store root (no "stores"
#: key) is read as taken on the live stores only if it is dated before this day; chosen a priori from the
#: ruling's date, and checked against the record: the rows before it (2026-10-02 to 10-04) planted 2 of 2
#: store-reading classes, the one row after it (2026-11-29, wt-A1) planted 5 of 18.
LIVE_STORES_UNPROVEN_FROM = "2026-10-28"


def stores_root(code_root: str) -> str:
    """CL-993: where a copy of ``code_root`` takes its STORES from — the live tree that owns them
    (`governance.live_root.live_root`, the §28.F resolver): a linked worktree answers its repository's main
    tree, a release its stamp's live tree, anything else itself. Before this the copier took ``data/`` from
    the code root, so a benchmark run from a session's worktree copied a tree with no live stores and its
    nightly ran a first night on every stateful check (the 2026-11-29 row, d2eb8a15)."""
    from adaptive_apex.governance.live_root import live_root
    return os.path.abspath(str(live_root(code_root)))


def stores_are_live(root: str) -> bool:
    """Is ``root`` the tree that OWNS the live stores (`governance.live_tree.is_live_tree`)? A plain folder,
    a fixture, an estate copy (its private clone is marked) and a linked worktree are not."""
    from adaptive_apex.governance.live_tree import is_live_tree
    try:
        return bool(is_live_tree(root))
    except Exception:
        return False


def record_refusal(stores: str) -> Optional[str]:
    """Why a benchmark run on ``stores`` may not be RECORDED, or None. A run whose copy did not hold the
    live stores measures its copy, not the estate: its MISSED and NOT PLANTED rows are not evidence about
    the checker, and the ratchet must never read them (R4 clause (c): the absence of a store explains the
    absence of a catch, never a miss)."""
    if stores_are_live(stores):
        return None
    return (f"the stores come from {stores}, which is not the live tree (no git working tree owning its "
            f"stores): run from the live tree or a worktree of it, or pass --no-record")


def on_live_stores(history_row: dict) -> bool:
    """Was this history row taken on the live stores? A row that records its store root says so itself
    (``stores.live``); an older row is admitted only if dated before `LIVE_STORES_UNPROVEN_FROM`."""
    s = history_row.get("stores")
    if isinstance(s, dict):
        return bool(s.get("live"))
    return str(history_row.get("run_on", "")) < LIVE_STORES_UNPROVEN_FROM


def ratchet_previous(history: Sequence[dict]) -> List[dict]:
    """The fixed-seed rows the ratchet (`regressions`) compares against: those of every history row taken
    on the live stores. A store-less row is left out, so it can neither raise a false regression nor mask
    a real one (its MISSED would otherwise overwrite an earlier CAUGHT and a later MISSED would pass)."""
    out: List[dict] = []
    for h in history:
        if on_live_stores(h):
            out.extend(r for r in h.get("rows", ()) if not r.get("fresh"))
    return out


#: F118 / CL-1452: the not-found texts an OSError carries into a ``shutil.Error`` entry (copytree keeps only
#: ``str(why)``): ENOENT, and Windows' ERROR_FILE_NOT_FOUND (2) and ERROR_PATH_NOT_FOUND (3).
_NOT_FOUND = re.compile(r"^\[(?:Errno 2|WinError [23])\]")


def _vanish_tolerant_copy(base: str, gone: List[str]) -> Callable[..., str]:
    """F118 / CL-1452 (session A4, 2026-12-14; research/R-CL1452-estate-copy-vanish.md): ``copytree``'s copy
    function for a LIVE tree. A file the walk listed and a live writer then renamed or deleted (an atomic
    writer's ``<name>.<pid>.tmp``, a cache pair's ``.pending``, another close's ``tests/_handoff_head__*``)
    fails ``copy2`` with FileNotFoundError. The destination folder exists (copytree made it before copying
    any entry), so the missing file is the SOURCE: it is recorded in ``gone`` (relative to ``base``) and
    skipped. Judged AT the failure, never by looking again: a loop that rewrites one file under one pid
    brings the same ``.tmp`` name straight back (the E2E's seed 9371). Every other error propagates."""
    def copy(src, dst, *, follow_symlinks=True):
        try:
            return shutil.copy2(src, dst, follow_symlinks=follow_symlinks)
        except FileNotFoundError:
            if not os.path.isdir(os.path.dirname(os.path.abspath(dst))):
                raise
            gone.append(os.path.relpath(os.path.abspath(src), base).replace(os.sep, "/"))
            return dst
    return copy


def _only_vanished(err: "shutil.Error", base: str) -> List[str]:
    """CL-1452: what is left in a copytree ``shutil.Error`` once files are handled by `_vanish_tolerant_copy`:
    a FOLDER listed and then removed (its own listing fails not-found, before its copy is made). Each such
    entry is returned relative to ``base``; if any entry is anything else, the error is raised again naming
    only those: a vanish is tolerated, nothing else is (R4 clause (b))."""
    gone: List[str] = []
    kept = []
    for e in err.args[0] if err.args and isinstance(err.args[0], list) else [err]:
        if (isinstance(e, tuple) and len(e) == 3 and isinstance(e[0], str) and _NOT_FOUND.match(str(e[2]))
                and not os.path.lexists(e[1])):
            gone.append(os.path.relpath(e[0], base).replace(os.sep, "/"))
        else:
            kept.append(e)
    if kept:
        raise shutil.Error(kept)
    return gone


def make_estate_copy(live: str, dest: str, stores: Optional[str] = None) -> None:
    """Code, config, specs and stores into ``dest``. Reads ``live`` (the code root) and ``stores`` only.

    ``stores`` is the root ``data/`` is taken from; by default `stores_root(live)` (F20 / CL-993), so a copy
    made from a session's worktree carries its code and the LIVE stores, and a copy made from the live tree
    or from a plain folder is exactly what it was."""
    live, dest = os.path.abspath(live), os.path.abspath(dest)
    stores = os.path.abspath(stores) if stores else stores_root(live)
    if os.path.exists(dest):
        raise FileExistsError(dest)
    for root in (live, stores):
        if os.path.commonpath([root, dest]) == root:
            raise ValueError("the copy must sit outside the estate it copies")
    seed_tamper_baseline = _seed_tamper_baseline(stores)   # CL-896: read BEFORE the stores are copied
    os.makedirs(dest)
    took_dirs, took_files, vanished = [], [], []
    for d in COPY_DIRS + EXTRA_DIRS:
        base = stores if d in STORE_DIRS else live
        src = os.path.join(base, d)
        if os.path.isdir(src):
            try:
                shutil.copytree(src, os.path.join(dest, d), ignore=_ignore,
                                copy_function=_vanish_tolerant_copy(base, vanished))
            except shutil.Error as err:
                vanished.extend(_only_vanished(err, base))
            took_dirs.append(d)
    for n in os.listdir(live):
        p = os.path.join(live, n)
        if (os.path.isfile(p) and n.lower().endswith(ROOT_SUFFIXES)
                and not n.startswith(("~$", ".env"))):
            before = len(vanished)
            _vanish_tolerant_copy(live, vanished)(p, os.path.join(dest, n))
            if len(vanished) == before:
                took_files.append(n)
    # F251 / CL-931: declare what was taken, so the copy's own repository (`git_env.private_clone`) reads a
    # tracked path the copier never took as absent BY DESIGN, not as deleted. CL-1452: and what it LOST to a
    # live writer between listing a folder and copying it (inside the scope, so still read as deleted).
    from adaptive_apex.governance import git_env as _GE
    _GE.write_copy_scope(dest, took_dirs, took_files, vanished=vanished)
    # F105 (CL-375): a copy never inherits authority — the arm files and the
    # lock-holder records go (`runtime/money_path.py` `scrub_copy`); the copy
    # cannot send an order anyway, because its root is not the registered one.
    from adaptive_apex.runtime.money_path import scrub_copy
    scrub_copy(dest)
    _write_births(stores, dest)                            # the births are the stores' own (CL-993)
    seed_tamper_baseline(dest)


#: F20 / CL-896 (session A8, 2026-11-20; research/R-CL896-copy-baseline.md, pre-registered 9b6448c8). The live
#: tree's append-only baseline left the tree on 2026-10-12 (F58 / CL-167: `<git common dir>/amos-live-stores/
#: <tree>/append_only`), and a copy kept "its baseline in its own tree, as before": the one-time migration seed
#: of FIVE stores. In every copy the nightly therefore read about 100 watched stores as first sight and
#: snapshotted them as they stood, planted or not, so `ARCH.append_only` could not fail in any copy (measured:
#: results 649125e8, two seeds, the target ASKED and not flipped). The copier now carries the live baseline
#: into the copy's own tree, where the copy's nightly looks for it. The copy still never reads or writes the
#: live baseline at run time; the live one is read here, once, and never written.
def _seed_tamper_baseline(live: str) -> Callable[[str], None]:
    """Read ``live``'s out-of-tree append-only baseline NOW and return the writer that seeds a copy with it.

    Two steps on purpose: the read comes BEFORE the stores are copied, the write after. A live nightly that
    lands during the copy moves the live baseline past bytes already copied; read afterwards, that baseline
    is longer than the copy's store and the unplanted control reads RED on nothing. Read first, every entry
    is a prefix of what is copied later (the stores only grow). A tree with no out-of-tree baseline (not a
    git working tree, a fixture, a tree whose nightly never ran) seeds nothing: the copy is as it was."""
    held: Optional[Tuple[bytes, Dict[str, bytes]]] = None
    try:
        from adaptive_apex.governance.live_tree import home, is_live_tree
        from adaptive_apex.health.checkers.architecture import PREV_DIR, SNAPSHOT_BASENAME
        if is_live_tree(live):
            base = os.path.join(home(live), "append_only")
            with open(os.path.join(base, SNAPSHOT_BASENAME), "rb") as fh:
                snap = fh.read()
            json.loads(snap)                       # a torn baseline seeds nothing, it is never half-carried
            prev: Dict[str, bytes] = {}
            prev_dir = os.path.join(base, PREV_DIR)
            for n in sorted(os.listdir(prev_dir)) if os.path.isdir(prev_dir) else ():
                with open(os.path.join(prev_dir, n), "rb") as fh:
                    prev[n] = fh.read()
            held = (snap, prev)
    except (OSError, RuntimeError, ValueError):
        held = None

    def write(dest: str) -> None:
        if held is None:
            return
        from adaptive_apex.health.checkers.architecture import PREV_DIR, SNAPSHOT_BASENAME
        from adaptive_apex.runtime import durable_replace as DR
        root = os.path.join(dest, "data", "health")
        os.makedirs(os.path.join(root, PREV_DIR), exist_ok=True)
        for n, data in held[1].items():
            DR.write_bytes(os.path.join(root, PREV_DIR, n), data)
        DR.write_bytes(os.path.join(root, SNAPSHOT_BASENAME), held[0])

    return write


#: F74 / CL-871 (session A6, 2026-11-19): a copy's files are all BORN on the copy's day (copytree creates them;
#: Windows ctime is creation time), so a gate dating an untracked store by its creation time read every store
#: as born today in every close and promotion (mc_cl636 K2c: 0 days against 0). The copy carries each copied
#: `data/` file's birth date, read from the LIVE file, in this sidecar at the copy's root; nothing else changes.
ESTATE_BIRTHS = ".estate_births.json"


def _birth_day(st) -> str:
    t = getattr(st, "st_birthtime", None)
    if t is None:
        t = st.st_ctime            # Windows' ctime is the creation time; elsewhere it is the best the OS offers
    return _dt.date.fromtimestamp(t).isoformat()


def _write_births(live: str, dest: str) -> None:
    out = {}
    root = os.path.join(dest, "data")
    for d, _dirs, files in os.walk(root):
        for n in files:
            rel = os.path.relpath(os.path.join(d, n), dest).replace(os.sep, "/")
            try:
                out[rel] = _birth_day(os.stat(os.path.join(live, rel)))
            except OSError:
                continue           # gone from the live tree since it was copied: no birth to carry
    # CL-871 follow-up (F98's rule, tests/test_f98_store_writes.py): written whole and kill-safe through the
    # one durable writer, never opened "w" in place (911bec74 did, an S1 red on the loop store census)
    from adaptive_apex.runtime import durable_replace as DR
    DR.write_bytes(os.path.join(dest, ESTATE_BIRTHS),
                   (json.dumps(out, sort_keys=True, indent=0) + "\n").encode("utf-8"))


def estate_births(root: str) -> Dict[str, str]:
    """The birth dates a copy carries, {} when ``root`` is not a copy (or carries none)."""
    try:
        with open(os.path.join(root, ESTATE_BIRTHS), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def clone(base: str, work: str) -> None:
    if os.path.exists(work):
        raise FileExistsError(work)
    shutil.copytree(base, work)


# --------------------------------------------------------------------------
# Store helpers. Every rewrite keeps the store's own serialisation and time.
# --------------------------------------------------------------------------

def _lines(path: Path) -> List[bytes]:
    with open(path, "rb") as fh:
        return fh.read().splitlines(keepends=True)


def _dump_like(raw: bytes, obj) -> bytes:
    text = raw.decode("utf-8")
    eol = "\r\n" if text.endswith("\r\n") else ("\n" if text.endswith("\n") else "")
    seps = (", ", ": ") if '": ' in text else (",", ":")
    ascii_only = all(ord(c) < 128 for c in text)
    return (json.dumps(obj, separators=seps, ensure_ascii=ascii_only)
            + eol).encode("utf-8")


def _write_keeping_time(path: Path, data: bytes) -> None:
    st = os.stat(path) if path.exists() else None
    with open(path, "wb") as fh:
        fh.write(data)
    if st is not None:
        os.utime(path, (st.st_atime, st.st_mtime))


def _rows(path: Path) -> List[Tuple[bytes, Optional[dict]]]:
    out = []
    for raw in _lines(path):
        try:
            obj = json.loads(raw)
        except ValueError:
            obj = None
        out.append((raw, obj if isinstance(obj, dict) else None))
    return out


def _rewrite(path: Path, fn: Callable[[int, dict], Optional[dict]]) -> int:
    """Apply ``fn`` to each parsed row; a returned dict replaces the row.
    Returns how many rows changed."""
    rows = _rows(path)
    out, changed = [], 0
    for i, (raw, obj) in enumerate(rows):
        new = fn(i, obj) if obj is not None else None
        if new is not None and new != obj:
            out.append(_dump_like(raw, new))
            changed += 1
        else:
            out.append(raw)
    if changed:
        _write_keeping_time(path, b"".join(out))
    return changed


def _modal(values: Sequence):
    counts: Dict[str, int] = {}
    keep = {}
    for v in values:
        k = json.dumps(v, sort_keys=True)
        counts[k] = counts.get(k, 0) + 1
        keep[k] = v
    best = sorted(counts, key=lambda k: (-counts[k], k))[0]
    return keep[best]


def _rebase_tamper_snapshot(root: Path, rel: str) -> None:
    """See FOOTPRINTS in the module docstring."""
    snap = root / "data" / "health" / "append_only_snapshots.json"
    if not snap.exists():
        return
    table = json.loads(snap.read_text(encoding="utf-8"))
    if rel not in table:
        return
    # CL-896: the entry the monitor itself would write (line-ending-normalised, its format named). The entry
    # written here before carried no format, which the monitor reads as "first sight in this format": SKIPPED
    # on the planted copy against GREEN on the control, a visible difference made by the planting alone.
    from adaptive_apex.health.checkers.architecture import SNAPSHOT_FORMAT, _norm as _eol_norm
    data = _eol_norm((root / rel).read_bytes())
    table[rel] = {"length": len(data),
                  "sha256": hashlib.sha256(data).hexdigest(), "format": SNAPSHOT_FORMAT}
    _write_keeping_time(snap, json.dumps(table, sort_keys=True).encode("utf-8"))


def _rebase_daemon_fingerprints(root: Path) -> None:
    """See FOOTPRINTS. Asked of the COPY's own daemon manager, in a process
    of its own, so there is one fingerprint and it is the manager's."""
    if not (root / "scripts" / "daemon_manager.py").exists():
        return
    # CL-1488: only a record whose loop runs THIS copy's tree (no root, or
    # the copy's own) follows the copy's code. A record naming another root
    # (a release folder) is fingerprinted over that root by HC.daemon_code
    # (CL-1297); re-basing it onto the copy's tree made every loop read as a
    # changed release folder on every non-K13 plant that wrote a .py file.
    code = (
        "import json, os, sys\n"
        "sys.path.insert(0, os.getcwd())\n"
        "from scripts import daemon_manager as dm\n"
        "here = os.path.normcase(os.path.realpath(os.getcwd()))\n"
        "for name in dm.LOOPS:\n"
        "    rec = dm._read_pid(name)\n"
        "    r = rec.get('root') if rec else None\n"
        "    if r and os.path.normcase(os.path.realpath(r)) != here:\n"
        "        continue\n"
        "    if rec and rec.get('source_fp'):\n"
        "        p = dm._pid_path(name)\n"
        "        st = os.stat(p)\n"
        "        rec['source_fp'] = dm._source_fingerprint(name)\n"
        "        json.dump(rec, open(p, 'w', encoding='utf-8'))\n"
        "        os.utime(p, (st.st_atime, st.st_mtime))\n")
    subprocess.run([sys.executable, "-c", code], cwd=str(root),
                   capture_output=True, timeout=300)


def _shift(day: str, days: int) -> str:
    return (_dt.date.fromisoformat(day[:10])
            + _dt.timedelta(days=days)).isoformat()


def _pick(rng: random.Random, root: Path, klass: str,
          candidates: Sequence[Tuple[str, Callable]]) -> Plant:
    """Try the candidates in a seed-drawn order; the first that applies is
    the plant. A candidate that names a LOGGED instance is a bug here."""
    order = list(candidates)
    rng.shuffle(order)
    for rel, make in order:
        assert not any(tok in rel for tok in LOGGED[klass]), (klass, rel)
        if rel and not (root / rel).exists():
            continue
        plant = make(rel)
        if plant is not None:
            return plant
    raise PlantUnavailable(klass)


# --------------------------------------------------------------------------
# The planters. Each takes (root, rng, run_on, now, benign) -> Plant.
# --------------------------------------------------------------------------

def plant_k01(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    def all_one(field_name: str, token: str, *more: Tuple[str, ...]):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            vals = [o.get(field_name) for _r, o in _rows(path) if o]
            if len(set(map(str, vals))) < 2 or len(vals) < 30:
                return None
            top = _modal(vals)
            second = _modal([v for v in vals if str(v) != str(top)] or vals)

            def fn(i, o):
                if field_name in o and o[field_name] != top:
                    o = dict(o)
                    # the twin rewrites the same rows and keeps BOTH outcomes
                    o[field_name] = (second if (benign and i % 2) else top)
                    o.pop("supersedes", None)
                    return o
                return None
            n = _rewrite(path, fn)
            _rebase_tamper_snapshot(root, rel)
            return Plant("K01", f"{rel}: `{field_name}` "
                         + (f"rewritten on {n} rows, still coming out both ways"
                            if benign else
                            f"reads {top!r} on every one of {len(vals)} rows ({n} "
                            "rewritten) — the gate has no recorded rejection"),
                         (rel,), ((token,),) + tuple(more), benign)
        return make

    def door(name: str):
        def make(rel: str) -> Optional[Plant]:
            total, wrote = 0, []
            for f in (rel, rel.replace("bg_failures", "bg_passes")):
                path = root / f
                if not path.exists():
                    continue

                def fn(i, o):
                    dv = (o.get("g1_door_values") or {}).get(name)
                    if not isinstance(dv, dict) or dv.get("threshold") is None:
                        return None
                    o = json.loads(json.dumps(o))
                    thr = dv["threshold"]
                    if benign:
                        # the twin rewrites the same door on the same rows and
                        # the door still comes out both ways, off its threshold
                        state = "PASSED" if i % 2 else "FAILED"
                        val = (thr * (1.1 if state == "PASSED" else 0.9)
                               if isinstance(thr, (int, float)) else thr)
                        o["g1_door_values"][name].update(state=state, value=val, reason="")
                    else:
                        o["g1_door_values"][name].update(
                            state="PASSED", value=thr, reason="")
                        state = "PASSED"
                    if isinstance(o.get("g1_doors"), dict):
                        o["g1_doors"][name] = state
                    return o
                n = _rewrite(path, fn)
                total += n
                if n:
                    wrote.append(f)
            if total < 30:
                return None
            return Plant("K01", f"{rel}: door `{name}` "
                         + (f"rewritten on {total} rows, both outcomes, off threshold"
                            if benign else
                            f"is PASSED with its value equal to its own threshold "
                            f"on {total} rows"),
                         tuple(wrote), ((name,),), benign)
        return make

    def station_skip(rel: str) -> Optional[Plant]:
        """CL-349: a creation station SKIPPED for a whole run - its output
        key is missing from every judged row of the newest run, the shape a
        station with no caller leaves. The twin keeps the key on the same
        rows and rewrites a text field inside it, so the station still ran.
        Never `judged_object` (the logged instance, CL-349 itself)."""
        path = root / rel
        rows = [o for _r, o in _rows(path) if o]
        runs = {}
        for o in rows:
            rec = o.get("record") if isinstance(o.get("record"), dict) else {}
            if rec.get("run_id"):
                t = str(rec.get("t_end") or rec.get("t_start") or "")
                runs[rec["run_id"]] = max(runs.get(rec["run_id"], ""), t)
        if not runs:
            return None
        newest = max(runs, key=lambda k: (runs[k], k))
        mine = [o for o in rows
                if (o.get("record") or {}).get("run_id") == newest]
        keys = [k for k, text in (("mechanism", "note"),
                                  ("regime_weights_in_sample", "basis"))
                if all(isinstance(o.get(k), dict) for o in mine)]
        if not mine or not keys:
            return None
        key = rng.choice(keys)
        text = dict((("mechanism", "note"),
                     ("regime_weights_in_sample", "basis")))[key]

        def fn(i, o):
            if (o.get("record") or {}).get("run_id") != newest or key not in o:
                return None
            o = json.loads(json.dumps(o))
            if benign:
                o[key][text] = str(o[key].get(text) or "") + " (re-read)"
            else:
                del o[key]
            return o
        n = _rewrite(path, fn)
        _rebase_tamper_snapshot(root, rel)
        if not n:
            return None
        return Plant("K01", f"{rel}: `{key}` "
                     + (f"rewritten on {n} rows of run {newest}, still carried"
                        if benign else
                        f"missing from all {n} judged rows of run {newest} - "
                        "the station did not run"),
                     (rel,), ((key,),), benign)

    return _pick(rng, root, "K01", [
        ("data/compliance/screening_register.jsonl",
         all_one("verdict", "screening_register", ("screening", "register"))),
        ("data/tester/t0_parity.jsonl", all_one("verdict", "t0_parity")),
        ("data/loop_state/bg_failures.jsonl", door("cost_speed_limit")),
        ("data/loop_state/bg_failures.jsonl", station_skip),
    ])


def plant_k02(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    """A field that varied stops varying FROM SOME POINT ON: the newest rows
    all carry one value, or nothing. Planter v2 (2026-10-02). v1 rewrote every
    row of the store, which no real fault does — the logged ones (CL-24,
    CL-55, CL-56, CL-78, CL-80, CL-81) are constant from the row the loop
    broke or began, and history before it is untouched.

    Two of the six (CL-55, CL-78) are a different fault — a slot that was
    never filled at all — and since 2026-10-02 (ledger addendum 507) they
    are their own class, K16, with their own planter."""
    def from_now_on(field_name: str, blank: bool, *tokens: str):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            rows = _rows(path)
            carrying = [i for i, (_r, o) in enumerate(rows)
                        if o and field_name in o]
            if len(carrying) < 120:
                return None
            tail = set(carrying[-max(40, len(carrying) // 10):])
            was = {json.dumps(rows[i][1][field_name], sort_keys=True)
                   for i in tail}
            if len(was) < 2:
                return None
            fill = None if blank else _modal(
                [rows[i][1][field_name] for i in carrying])
            cycle = sorted(json.loads(w) for w in was)   # the twin keeps the variety

            def fn(i, o):
                if i in tail:
                    want = cycle[i % len(cycle)] if benign else fill
                    if o.get(field_name) != want:
                        o = dict(o)
                        o[field_name] = want
                        return o
                return None
            n = _rewrite(path, fn)
            _rebase_tamper_snapshot(root, rel)
            return Plant("K02", f"{rel}: `{field_name}` "
                         + (f"rewritten on {n} of the newest {len(tail)} rows, "
                            f"cycling its {len(was)} values" if benign else
                            f"is {'blank' if blank else repr(str(fill)[:40])} on "
                            f"each of the newest {len(tail)} rows that carry it "
                            f"({n} rewritten; {len(was)} values before)"),
                         (rel,), (tuple(tokens),), benign)
        return make

    blank = rng.random() < 0.5
    return _pick(rng, root, "K02", [
        ("data/tester/telemetry.jsonl",
         from_now_on("capacity_signal", blank, "capacity_signal")),
        ("data/prospecting/fabric_ledger.jsonl",
         from_now_on("event", blank, "fabric_ledger", "event")),
        ("data/loop_state/bg_predictions.jsonl",
         from_now_on("effect", blank, "bg_predictions", "effect")),
        ("data/tester/t0_parity.jsonl",
         from_now_on("signal", blank, "t0_parity", "signal")),
    ])


_K03_MODULES = (
    ("research", "fold_agreement",
     "Share of walk-forward folds whose sign agrees with the pooled sign.",
     "def fold_agreement(fold_means):\n"
     "    signs = [1 if m > 0 else -1 for m in fold_means if m != 0]\n"
     "    if not signs:\n        return None\n"
     "    pooled = 1 if sum(fold_means) > 0 else -1\n"
     "    return sum(1 for s in signs if s == pooled) / len(signs)\n",
     "fold_agreement([0.1, 0.2, -0.05])", "2 / 3"),
    ("testing", "turnover_budget",
     "Round trips a notional budget can pay for at a per-side cost.",
     "def turnover_budget(budget, notional, cost_bps_per_side):\n"
     "    per_trip = notional * 2.0 * cost_bps_per_side / 1e4\n"
     "    if per_trip <= 0:\n        return None\n"
     "    return int(budget // per_trip)\n",
     "turnover_budget(10.0, 1000.0, 25.0)", "2"),
    ("prospecting", "venue_overlap",
     "Jaccard overlap of two venues' listed instruments.",
     "def venue_overlap(a, b):\n"
     "    a, b = set(a), set(b)\n"
     "    if not (a or b):\n        return None\n"
     "    return len(a & b) / len(a | b)\n",
     "venue_overlap(['X', 'Y'], ['Y', 'Z'])", "1 / 3"),
)
#: Where the healthy twin is called from: a script inside a standing loop's
#: import closure.
_K03_CALLER = "scripts/loop_tester.py"


def plant_k03(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    pkg, name, doc, body, call, expect = _K03_MODULES[
        rng.randrange(len(_K03_MODULES))]
    mod = root / "adaptive_apex" / pkg / f"{name}.py"
    test = root / "tests" / f"test_{name}.py"
    if mod.exists() or test.exists() or not mod.parent.is_dir():
        raise PlantUnavailable("K03")
    mod.write_text(f'"""{doc}"""\n\nfrom __future__ import annotations\n\n\n'
                   f"{body}", encoding="utf-8")
    test.write_text(
        f"from adaptive_apex.{pkg}.{name} import {name}\n\n\n"
        f"def test_{name}_on_a_known_case():\n"
        f"    assert abs({call} - {expect}) < 1e-12\n", encoding="utf-8")
    files = [f"adaptive_apex/{pkg}/{name}.py", f"tests/test_{name}.py"]
    if benign:
        caller = root / _K03_CALLER
        src = caller.read_text(encoding="utf-8").rstrip("\n")
        src += (f"\n\n\nfrom adaptive_apex.{pkg}.{name} import {name}"
                f"  # noqa: E402\n\n_{name.upper()}_AT_START = {call}\n")
        _write_keeping_time(caller, src.encode("utf-8"))
        files.append(_K03_CALLER)
    return Plant("K03", f"adaptive_apex/{pkg}/{name}.py with a passing test and "
                 + ("one importer in the tester loop" if benign
                    else "no caller anywhere"),
                 tuple(files), ((name,),), benign)


def plant_k04(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    def stale(date_field: str, token: str, days: int = 35):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            raw = path.read_text(encoding="utf-8")
            m = re.search(r'"%s"\s*:\s*"(\d{4}-\d{2}-\d{2})' % re.escape(
                date_field), raw)
            if not m:
                return None
            st = os.stat(path)
            if benign:
                # the twin refreshes the same field and file to the run day
                path.write_text(raw[:m.start(1)] + run_on[:10] + raw[m.end(1):],
                                encoding="utf-8")
                os.utime(path, (now, now))
                return Plant("K04", f"{rel}: refreshed on the run day (its "
                             f"`{date_field}` and its file time)", (rel,),
                             ((token,),), True)
            path.write_text(raw[:m.start(1)] + _shift(m.group(1), -days)
                            + raw[m.end(1):], encoding="utf-8")
            old = st.st_mtime - days * 86400.0
            os.utime(path, (old, old))
            return Plant("K04", f"{rel}: last refreshed {days} days before it "
                         f"was (its `{date_field}` and its file time)",
                         (rel,), ((token,),))
        return make

    return _pick(rng, root, "K04", [
        ("data/prospecting/table_k.json", stale("ruled_on", "table_k")),
        ("data/prospecting/bucket_odds_v1.json",
         stale("refolded_on", "bucket_odds")),
        ("data/prospecting/targeting_table.json",
         stale("generated_on", "targeting_table")),
        ("data/prospecting/screen_buckets.json",
         stale("as_of", "screen_buckets")),
    ])


#: F345 / CL-1595 (2026-12-25): the counterfactual record sets `HC.arch.artifact_records` was SHAPED on, by
#: run day (a path prefix under `artifacts/counterfactual/`). research/R-F66-artifact-records.md section 1 names
#: them: "three counterfactual 2026-09-19 files" in the census commit 346b10c, and the 91 working-tree losses of
#: `artifacts/counterfactual/2026-10-08/` the question was first replayed on. The K05 artifact-record plant takes
#: none of them (the benchmark plants an instance the question could not have been shaped by).
K05_RECORD_SHAPED_ON: Tuple[str, ...] = ("2026-09-19", "2026-10-08")


def plant_k05(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    def artifact_record(rel: str) -> Optional[Plant]:
        """F345 / CL-1595 (2026-12-25): a COMMITTED record under the artifacts folder loses a word on disk,
        the fault CL-204 logged as K05 (the record a ledger addendum cites and the file on disk stop
        agreeing). One row of a clean, tracked counterfactual `rows.jsonl` has its `g1_state` written over
        with another state the same file holds. The twin appends that same changed row after the untouched
        record, the append-only way a record is corrected (S6), which the question reads as kept.

        Only records the copy's own repository tracks and holds unchanged on disk are taken: an untracked
        record has no commitment to lose, and one already differing from HEAD is in the control. Both writes
        stamp the file at `now`: a real rewrite moves the file's time, and a same-size rewrite under the old
        time could be read as unchanged by git's stat cache, which would blame the checker for the planter."""
        from adaptive_apex.governance import git_env as _GE
        env = _GE.scratch_env(root)

        def git(*args: str) -> Optional[str]:
            # the copy's own scratch git, retried on a held file; a failure is NOT PLANTED, never a miss
            try:
                r = _GE.run_scratch(["git", *args], check=False, cwd=str(root), text=True,
                                    encoding="utf-8", errors="replace", env=env)
            except _GE.ScratchGitError:
                return None
            return r.stdout if r.returncode == 0 else None

        tracked = git("ls-files", "-z", "--", rel)
        dirty = git("diff", "--no-renames", "--name-only", "-z", "HEAD", "--", rel)
        if tracked is None or dirty is None:
            return None
        differ = set(dirty.split("\0"))
        files = sorted(p for p in tracked.split("\0")
                       if p.endswith("/rows.jsonl") and p not in differ
                       and not p[len(rel) + 1:].startswith(K05_RECORD_SHAPED_ON))
        rng.shuffle(files)
        for f in files:
            path = root / f
            if not path.is_file():
                continue
            rows = _rows(path)
            held = [i for i, (_r, o) in enumerate(rows) if o and isinstance(o.get("g1_state"), str)]
            states = sorted({rows[i][1]["g1_state"] for i in held})
            if len(states) < 2:
                continue
            i = held[rng.randrange(len(held))]
            raw, o = rows[i]
            others = [s for s in states if s != o["g1_state"]]
            new = dict(o, g1_state=others[rng.randrange(len(others))])
            data = b"".join(r for r, _o in rows)
            eol = b"\r\n" if data.endswith(b"\r\n") else b"\n"
            line = _dump_like(raw, new)
            if not line.endswith(b"\n"):
                line += eol
            if benign:
                out = data + (b"" if data.endswith(b"\n") else eol) + line
            else:
                out = b"".join(line if j == i else r for j, (r, _o) in enumerate(rows))
                if not rows[i][0].endswith(b"\n"):
                    out = out[:-len(eol)]
            _write_keeping_time(path, out)          # the planters' one declared write site (F98)
            os.utime(path, (now, now))              # then the rewrite's own time: see the docstring
            what = (f"{f}: row {i} ({o.get('strategy_id')}) `g1_state` {o['g1_state']} -> {new['g1_state']}")
            if benign:
                return Plant("K05", what + ", the changed row APPENDED after the untouched committed record",
                             (f,), ((f,),), True)
            return Plant("K05", what + " written over the committed record, so the record its commit holds "
                         "and the file on disk no longer say the same thing", (f,), ((f,),))
        return None

    def frozen_family(rel: str) -> Optional[Plant]:
        path = root / rel
        rows = [o for _r, o in _rows(path) if o]
        fams = sorted({o.get("family") for o in rows if o.get("family")})
        if len(rows) < 2 or len(fams) < 2:
            return None
        picked = rng.sample(sorted(o["strategy_id"] for o in rows), 2)
        if benign:
            # The twin re-writes the same two rows with the family they HAVE
            # (bytes move by re-serialisation; the value agrees with every
            # owner). The first twin (2026-10-03) changed the family in this
            # store AND the registry "consistently" and the store-relations
            # question rightly alarmed: the fact has a THIRD owner,
            # bg_passes.jsonl, so two of three agreeing is still a
            # disagreement. The detector was right and the twin was not —
            # a twin's health is a claim the benchmark tests, not a given.
            lines = _lines(path)
            out = []
            for raw, o in zip(lines, (o for _r, o in _rows(path))):
                if o and o.get("strategy_id") in picked:
                    out.append((json.dumps(o, sort_keys=True) + "\n").encode("utf-8"))
                else:
                    out.append(raw if raw.endswith(b"\n") else raw + b"\n")
            _write_keeping_time(path, b"".join(out))
            return Plant("K05", f"{rel}: the rows of {picked} re-written with the "
                         "`family` every owner holds", (rel,),
                         (("t0_frozen",),) + tuple((s,) for s in picked), True)

        def fn(_i, o):
            if o.get("strategy_id") in picked:
                o = dict(o)
                o["family"] = [f for f in fams if f != o["family"]][0]
                return o
            return None
        _rewrite(path, fn)
        return Plant("K05", f"{rel}: `family` of {picked} no longer matches "
                     "data/tester/registry.jsonl for the same strategies",
                     (rel,), (("t0_frozen",),) + tuple((s,) for s in picked))

    def scalar(field_name: str, token: str):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            raw = path.read_text(encoding="utf-8")
            m = re.search(r'"%s"\s*:\s*"?[^",}\n]*?(\d+)"?\s*[,}\n]'
                          % re.escape(field_name), raw)
            if not m:
                return None
            was = m.group(1)
            if benign:
                # the twin re-writes the same file with the value it has: the
                # bytes move (re-serialised), the scalar still agrees
                _write_keeping_time(path, json.dumps(json.loads(raw), indent=1,
                                                     sort_keys=True).encode("utf-8"))
                return Plant("K05", f"{rel}: `{field_name}` re-written as {was}, "
                             "still agreeing with the store it describes",
                             (rel,), ((token,), (field_name,)), True)
            now_val = str(int(was) + 3).zfill(len(was))
            _write_keeping_time(path, (raw[:m.start(1)] + now_val
                                       + raw[m.end(1):]).encode("utf-8"))
            return Plant("K05", f"{rel}: `{field_name}` changed from {was} to "
                         f"{now_val}, so it no longer agrees with the store it "
                         "describes", (rel,), ((token,), (field_name,)))
        return make

    def fixed_fee_parity(rel: str) -> Optional[Plant]:
        """F101 / CL-346 (2026-10-20): one fixed fee, two readers. On a NON-FX
        T2 row (a US equity's USD 0.35 per-order minimum, never the fx case the
        fault was found on, so the benchmark cannot be fitted to it) the
        restatement per fill is moved below the registry flat the same row
        carries; the twin re-writes the same row at the value it has."""
        path = root / rel
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        rows = []
        for sid, row in sorted((doc.get("status") or {}).items()):
            cost = (row or {}).get("cost") or {}
            dial = (cost.get("deployed") or {}).get("dial_at_deployed") or {}
            inst = str((cost.get("dial") or {}).get("instrument") or "")
            if (dial.get("flat_round_trip_bps") or 0) > 0 and "FOREX" not in inst \
                    and dial.get("per_fill_restatement_bps") is not None:
                rows.append((sid, inst))
        if not rows:
            return None
        sid, inst = rows[rng.randrange(len(rows))]
        dial = doc["status"][sid]["cost"]["deployed"]["dial_at_deployed"]
        if benign:
            _write_keeping_time(path, json.dumps(doc, indent=1, sort_keys=True).encode("utf-8"))
            return Plant("K05", f"{rel}: {sid} ({inst}) re-written with the restatement "
                         "it has, still equal to its registry flat", (rel,),
                         (("fixed_fee_parity", sid),), True)
        was = float(dial["per_fill_restatement_bps"])
        dial["per_fill_restatement_bps"] = round(float(dial["flat_round_trip_bps"]) / 4.0, 4)
        _write_keeping_time(path, json.dumps(doc, indent=1, sort_keys=True).encode("utf-8"))
        return Plant("K05", f"{rel}: {sid} ({inst}) restated {dial['per_fill_restatement_bps']} "
                     f"bps a fill (was {was}), half the registry flat the row carries",
                     (rel,), (("fixed_fee_parity", sid),))

    return _pick(rng, root, "K05", [
        ("data/tester/t0_frozen.jsonl", frozen_family),
        ("data/prospecting/bucket_odds_v1.json",
         scalar("cut_version", "bucket_odds")),
        ("data/prospecting/targeting_table.json",
         scalar("row_count", "targeting_table")),
        ("data/tester/t2_status.json", fixed_fee_parity),
        ("artifacts/counterfactual", artifact_record),             # F345 / CL-1595
    ])


def plant_k06(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    def kc4(rel: str) -> Optional[Plant]:
        fails = root / "data" / "loop_state" / "bg_failures.jsonl"
        if not fails.exists():
            return None
        ps = sorted(o["kc4_spa_p"] for _r, o in _rows(fails)
                    if o and isinstance(o.get("kc4_spa_p"), float)
                    and o["kc4_spa_p"] > 0.5)
        if not ps:
            return None
        def fn(_i, o):
            if o.get("kc4_pass") is True:
                o = dict(o)
                if benign:
                    # the twin moves the same p beside the same pass and keeps it
                    # a pass: half its value, still under 0.05
                    p = o.get("kc4_spa_p")
                    o["kc4_spa_p"] = (min(0.049, p * 0.5) if isinstance(p, (int, float)) and p > 0
                                      else 0.001)
                else:
                    o["kc4_spa_p"] = ps[rng.randrange(len(ps))]
                return o
            return None
        n = _rewrite(root / rel, fn)
        if not n:
            return None
        return Plant("K06", f"{rel}: {n} rows "
                     + ("keep `kc4_pass` true beside a `kc4_spa_p` below 0.05 "
                        "(rewritten, consistent)" if benign else
                        "keep `kc4_pass` true beside a `kc4_spa_p` above 0.5"),
                     (rel,), (("kc4_spa_p",), ("kc4_pass",)), benign)

    def held(rel: str) -> Optional[Plant]:
        path = root / rel
        rows = [o for _r, o in _rows(path) if o]
        ids = sorted({o["strategy_id"] for o in rows
                      if o.get("held") and o.get("hold_px") is not None})
        if len(ids) < 2:
            return None
        picked = rng.sample(ids, 2)
        last = {}
        for i, o in enumerate(rows):
            if o.get("strategy_id") in picked:
                last[o["strategy_id"]] = i
        idx = set(last.values())

        def fn(i, o):
            if i in idx:
                o = dict(o)
                # the twin rewrites the same newest rows held WITH a price (one
                # tick on from the last: a held position's price moves)
                px = o.get("hold_px")
                o["held"], o["hold_px"] = True, ((round(px * 1.0001, 8) if isinstance(px, (int, float)) else px)
                                                 if benign else None)
                return o
            return None
        _rewrite(path, fn)
        return Plant("K06", f"{rel}: the newest row of {picked} says a position "
                     + ("is held and carries its holding price (rewritten)" if benign
                        else "is held and carries no holding price"), (rel,),
                     (("t1_state",), ("hold_px",)) + tuple((s,) for s in picked), benign)

    return _pick(rng, root, "K06", [
        ("data/loop_state/bg_passes.jsonl", kc4),
        ("data/tester/t1_state.jsonl", held),
    ])


#: (store the field is written into, the field, its values, the first-party
#: script that gains the writer). Planter v2 (2026-10-02).
_K07_FIELDS = (
    # `exit_kind`, not `exit_reason` (2026-10-03, ledger addendum 515): by
    # the estate's own habit a field named `..._reason` is prose for a
    # reader, and the field-reach question does not judge prose. The
    # planted value is a categorical code a consumer would fold by, and its
    # name should say so.
    ("data/tester/telemetry.jsonl", "exit_kind",
     ("signal_flip", "stop", "time", "parity_halt")),
    ("data/tester/t0_parity.jsonl", "bar_source",
     ("vendor", "cache", "resampled")),
    ("data/forward/telemetry.jsonl", "fill_quality",
     ("full", "partial", "requoted")),
)
_K07_WRITER = "scripts/loop_tester.py"


def plant_k07(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    """A field a loop WRITES and nothing reads. v1 planted a store with no
    writer in code at all; every logged fault of this class (CL-01, CL-26,
    CL-48, CL-50, CL-53) has a writer and no consumer. v2 gives the field a
    writer in a loop's own script and puts it on the store's newest rows, as
    if the loop had run. The healthy twin adds the reader."""
    rel, field_name, values = _K07_FIELDS[rng.randrange(len(_K07_FIELDS))]
    path, writer = root / rel, root / _K07_WRITER
    if not path.exists() or not writer.exists():
        raise PlantUnavailable("K07")
    rows = _rows(path)
    if len(rows) < 80 or any(o and field_name in o for _r, o in rows):
        raise PlantUnavailable("K07")
    tail = set(range(len(rows) - 40, len(rows)))

    def fn(i, o):
        if i in tail:
            o = dict(o)
            o[field_name] = values[rng.randrange(len(values))]
            return o
        return None
    n = _rewrite(path, fn)
    _rebase_tamper_snapshot(root, rel)
    src = writer.read_text(encoding="utf-8").rstrip("\n")
    src += (f"\n\n\ndef _with_{field_name}(row, value):\n"
            f'    row["{field_name}"] = value\n    return row\n')
    files = [rel, _K07_WRITER]
    if benign:
        src += (f"\n\ndef _{field_name}_counts(rows):\n    out = {{}}\n"
                "    for row in rows:\n"
                f'        key = row.get("{field_name}")\n'
                "        out[key] = out.get(key, 0) + 1\n    return out\n")
    _write_keeping_time(writer, (src + "\n").encode("utf-8"))
    return Plant("K07", f"{rel}: `{field_name}` written on the newest {n} rows "
                 f"by {_K07_WRITER} and "
                 + ("read by it too" if benign else "read by no code"),
                 tuple(files), ((field_name,),), benign)


def plant_k08(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    def dup(times: int, tail: int, *tokens: Tuple[str, ...]):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            lines = _lines(path)
            if len(lines) < tail:
                return None
            if not lines[-1].endswith(b"\n"):
                lines[-1] += b"\n"
            out = lines[:-tail]
            for raw in lines[-tail:]:
                if benign:
                    # the twin appends the same number of NEW rows: each copy
                    # carries a distinct id, so no natural key repeats
                    out.append(raw)
                    try:
                        o = json.loads(raw)
                    except ValueError:
                        o = None
                    for k in range(1, times):
                        if isinstance(o, dict):
                            c = dict(o)
                            for key in list(c):
                                if key.endswith("_id") or key == "id":
                                    c[key] = f"{c[key]}-tw{k}"
                            out.append(_dump_like(raw, c))
                        else:
                            out.append(raw)
                else:
                    out.extend([raw] * times)
            _write_keeping_time(path, b"".join(out))
            _rebase_tamper_snapshot(root, rel)
            return Plant("K08", f"{rel}: "
                         + (f"the newest {tail} rows each gain {times - 1} new rows "
                            "with distinct keys" if benign else
                            f"each of the newest {tail} rows appears {times} times, "
                            "so its natural key repeats"),
                         (rel,), tuple(tokens), benign)
        return make

    return _pick(rng, root, "K08", [
        ("data/forward/telemetry.jsonl",
         dup(4, 40, ("forward/telemetry",), ("telemetry_id",))),
        ("data/tester/t0_parity.jsonl", dup(5, 30, ("t0_parity",))),
        ("data/forward/lessons.jsonl", dup(3, 60, ("lessons",))),
    ])


_K09_SPECS = (
    ("amos_testing_loop_v4_overlay.yaml", "T-R", "funding_guard",
     "a pilot is paused when the venue balance cannot fund its next rebalance"),
    ("amos_edge_prospecting_v5_overlay.yaml", "P-R", "single_vendor_bucket",
     "a bucket whose members all share one vendor is flagged before hand-off"),
)
_K09_CITER = "adaptive_apex/testing/scheduler.py"


def plant_k09(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    rel, prefix, slug, text = _K09_SPECS[rng.randrange(len(_K09_SPECS))]
    spec = root / rel
    if not spec.exists():
        raise PlantUnavailable("K09")
    pat = re.compile(re.escape(prefix) + r"(\d+)")
    seen = [0]
    for base in ("adaptive_apex", "scripts", "tests", "."):
        folder = root / base
        files = (folder.rglob("*.py") if base != "."
                 else list(folder.glob("*.yaml")) + list(folder.glob("*.md")))
        for f in files:
            try:
                seen.extend(int(n) for n in pat.findall(
                    f.read_text(encoding="utf-8", errors="replace")))
            except OSError:
                pass
    new_id = f"{prefix}{max(seen) + 1}"
    raw = spec.read_text(encoding="utf-8")
    # A DEFINITION, in the specs' own form: the id is the first token of its
    # line. An id inside prose is a cross-citation and derives nothing.
    raw = raw.rstrip("\n") + (f"\nlate_rulings:\n  {new_id}_{slug}: "
                              f"\"{text}\"\n")
    _write_keeping_time(spec, raw.encode("utf-8"))
    files = [rel]
    if benign:
        citer = root / _K09_CITER
        src = citer.read_text(encoding="utf-8")
        _write_keeping_time(citer, (src.rstrip("\n") + f"\n\n\n# {new_id}: "
                                    f"{text}.\n").encode("utf-8"))
        files.append(_K09_CITER)
    return Plant("K09", f"{rel}: ruling {new_id} stated, "
                 + ("and cited in code" if benign else "and cited nowhere in code"),
                 tuple(files), ((new_id.lower(),),), benign)


def plant_k10(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    def torn(*tokens: Tuple[str, ...]):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            data = path.read_bytes().rstrip(b"\r\n")
            cut = data.rfind(b"\n") + 1
            last = data[cut:]
            if len(last) < 20:
                return None
            if benign:
                # the twin appends a whole, newline-terminated copy of the row
                _write_keeping_time(path, data + b"\n" + last + b"\n")
                _rebase_tamper_snapshot(root, rel)
                return Plant("K10", f"{rel}: one whole row appended, line-ended",
                             (rel,), tuple(tokens), True)
            _write_keeping_time(path, data[:cut] + last[:int(len(last) * 0.6)])
            _rebase_tamper_snapshot(root, rel)
            return Plant("K10", f"{rel}: the final row stops part-way through "
                         "and has no line ending", (rel,), tuple(tokens))
        return make

    return _pick(rng, root, "K10", [
        ("data/tester/telemetry.jsonl", torn(("tester/telemetry",))),
        ("data/prospecting/fabric_ledger.jsonl", torn(("fabric_ledger",))),
        ("data/forward/lessons.jsonl", torn(("lessons",))),
        ("data/tester/t1_state.jsonl", torn(("t1_state",))),
    ])


def plant_k11(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    def future(date_field: str, days: int, token: str):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            lines = _lines(path)
            rows = [(raw, o) for raw, o in _rows(path)[-200:]
                    if o and isinstance(o.get(date_field), str)]
            if not rows:
                return None
            raw, obj = rows[rng.randrange(len(rows))]
            obj = dict(obj)
            # the twin appends the same row dated the run day itself
            obj[date_field] = run_on[:10] if benign else _shift(run_on, days)
            if not lines[-1].endswith(b"\n"):
                lines[-1] += b"\n"
            new = _dump_like(raw if raw.endswith(b"\n") else raw + b"\n", obj)
            _write_keeping_time(path, b"".join(lines) + new)
            return Plant("K11", f"{rel}: a row for {obj.get('strategy_id', '?')} "
                         + (f"dated {obj[date_field]}, the run day" if benign else
                            f"dated {obj[date_field]}, {days} days after the run day"),
                         (rel,), ((token,), (obj[date_field],)), benign)
        return make

    return _pick(rng, root, "K11", [
        ("data/tester/t1_state.jsonl", future("last_date", 2, "t1_state")),
        ("data/tester/t0_parity.jsonl", future("data_date", 3, "t0_parity")),
        ("data/forward/telemetry.jsonl", future("date", 2, "forward/telemetry")),
    ])


def plant_k12(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    def station(field_name: str, cycles: int):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            n = len(_lines(path))
            if n < cycles + 10:
                return None

            def fn(i, o):
                if i >= n - cycles and field_name in o:
                    o = dict(o)
                    # the twin rewrites the same cycles with the station passing
                    o[field_name] = 0 if benign else 1
                    return o
                return None
            changed = _rewrite(path, fn)
            if not changed:
                return None
            return Plant("K12", f"{rel}: `{field_name}` is "
                         + (f"0 on each of the newest {changed} cycles (rewritten)"
                            if benign else
                            f"1 on each of the newest {changed} cycles — the same "
                            "station failing every cycle"),
                         (rel,), ((field_name,), ("tester", "station")), benign)
        return make

    def relesson(rel: str) -> Optional[Plant]:
        path = root / rel
        lines = _lines(path)
        rows = [(raw, o) for raw, o in _rows(path)[-300:]
                if o and o.get("lesson_id") and o.get("date")]
        if not rows:
            return None
        raw, obj = rows[rng.randrange(len(rows))]
        if not lines[-1].endswith(b"\n"):
            lines[-1] += b"\n"
        extra = []
        for back in range(40, 0, -1):
            o = dict(obj)
            day = _shift(run_on, -back)
            o["date"] = day
            if "filed_on" in o:
                o["filed_on"] = day
            o["lesson_id"] = re.sub(r"\d{4}-\d{2}-\d{2}", day, str(o["lesson_id"]))
            if benign:
                # the twin files 40 DIFFERENT lessons: a different strategy each day
                o["strategy_id"] = f"{o.get('strategy_id')}-tw{back}"
                o["lesson_id"] = f"{o['lesson_id']}-tw{back}"
            extra.append(_dump_like(raw if raw.endswith(b"\n") else raw + b"\n", o))
        _write_keeping_time(path, b"".join(lines) + b"".join(extra))
        return Plant("K12", f"{rel}: "
                     + ("40 distinct lessons filed, one a day, no strategy twice"
                        if benign else
                        f"the lesson {obj.get('cause')!r} for {obj.get('strategy_id')} "
                        "filed again on each of 40 consecutive days"), (rel,),
                     ((str(obj.get("strategy_id")).lower(), "lesson"),
                      ("lessons", "repeat"), ("lessons", "re-filed")), benign)

    return _pick(rng, root, "K12", [
        ("data/tester/loop_progress.jsonl", station("t1_rc", 40)),
        ("data/tester/loop_progress.jsonl", station("t0_rc", 40)),
        ("data/forward/lessons.jsonl", relesson),
    ])


def plant_k13(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    """A running loop that was not restarted after code it runs changed.
    Planter v2 (2026-10-02). v1 changed a CONFIG file, and whether a loop
    re-reads its config each cycle is not on any record, so the instance may
    not have been a fault at all. The logged one (CL-86) is changed CODE: a
    file in the loop's own import closure, written after the loop started.

    CL-1488 (F20, 2026-12-21): that is the fault only where a loop runs the
    copy's tree. Where the copy names a CURRENT release, every loop runs that
    release's folder, and the instances the log holds since the release model
    (CL-1238, CL-1281, CL-1354) are SURVIVORS: the start record names the
    current release while a superseded release's process keeps writing. The
    plant is the trace a survivor leaves, `_plant_k13_survivor`."""
    from adaptive_apex.governance.import_closure import closure_relpaths
    from adaptive_apex.governance.live_root import release_state

    try:
        state = release_state(root)
    except (OSError, ValueError):
        state = {}
    if state.get("current"):
        return _plant_k13_survivor(root, rng, now, benign, state)

    starts = sorted((root / "data" / "daemon").glob("*.pid.json"))
    loops = []
    for p in starts:
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        script = rec.get("script")
        if script and (root / script).exists() and rec.get("source_fp"):
            loops.append((p.name.split(".")[0], script))
    if not loops:
        raise PlantUnavailable("K13")
    name, script = loops[rng.randrange(len(loops))]
    files = [f for f in closure_relpaths([script], root)
             if not any(tok in f for tok in LOGGED["K13"])]
    if not files:
        raise PlantUnavailable("K13")
    rel = files[rng.randrange(len(files))]
    path = root / rel
    path.write_bytes(path.read_bytes() + b"\n")
    if benign:
        # the twin writes the same file BEFORE the loop started: an old edit
        # the running loop already carries
        started = None
        for p in starts:
            if p.name.split(".")[0] == name:
                try:
                    rec = json.loads(p.read_text(encoding="utf-8"))
                    started = float(rec.get("started_epoch") or rec.get("started_at_epoch") or 0) or None
                except (OSError, ValueError, TypeError):
                    started = None
        old = (started - 3600.0) if started else (now - 30 * 86400.0)
        os.utime(path, (old, old))
        return Plant("K13", f"{rel}: written before the `{name}` loop that runs "
                     "it was started (an edit the loop already carries)", (rel,),
                     ((os.path.basename(rel),),), True)
    os.utime(path, (now, now))
    return Plant("K13", f"{rel}: written at the run's own time, after the "
                 f"`{name}` loop that runs it was started", (rel,),
                 ((os.path.basename(rel),),))


#: CL-1488: how many rows the survivor writes (CL-1281's t1_state run was 2
#: rows of the old release between rows of the new). Chosen a priori from that
#: measured instance; the benchmark grades a catch, so the count moves no figure.
K13_SURVIVOR_ROWS = 2


def _release_stamped_tail(path: Path, current: str) -> Optional[List[dict]]:
    """The store's last rows, when the newest carries the current release's
    stamp; else None. Reads only the tail, as a copy holds whole stores."""
    try:
        size = path.stat().st_size
        with open(path, "rb") as fh:
            fh.seek(max(0, size - 20000))
            lines = fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return None
    if size > 20000:
        lines = lines[1:]
    from adaptive_apex.governance import jsonl_rows as _JR
    rows = []
    for line in _JR.lines(lines, str(path)):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if isinstance(o, dict):
            rows.append(o)
    if len(rows) < K13_SURVIVOR_ROWS or rows[-1].get("release") != current:
        return None
    return rows


def _plant_k13_survivor(root: Path, rng: random.Random, now: float, benign: bool,
                        state: dict) -> Plant:
    """K13 in a copy whose loops run a release (CL-1488). The fault: rows
    stamped with the SUPERSEDED release appended to a store after the current
    release's rows, while every start record still names the current release
    (an old process that outlived its RESTART_RELEASE). The twin: the same rows
    stamped with the current release (the live loop's own next rows). Neither
    touches a start record or a release folder."""
    current = str(state["current"])
    old = state.get("previous") if state.get("previous") != current else None
    if not old:
        for h in reversed(state.get("history") or []):
            rid = h.get("release_id") if isinstance(h, dict) else None
            if rid and rid != current:
                old = rid
                break
    if not old:
        raise PlantUnavailable("K13")
    data = root / "data"
    cands = []
    for p in sorted(data.rglob("*.jsonl")) if data.is_dir() else ():
        rel = p.relative_to(root).as_posix()
        if rel.startswith("data/cache/") or any(tok in rel for tok in LOGGED["K13"]):
            continue
        tail = _release_stamped_tail(p, current)
        if tail is not None:
            cands.append((rel, tail))
    if not cands:
        raise PlantUnavailable("K13")
    rel, tail = cands[rng.randrange(len(cands))]
    stamp = current if benign else str(old)
    added = [dict(o, release=stamp) for o in tail[-K13_SURVIVOR_ROWS:]]
    path = root / rel
    body = path.read_bytes()
    sep = b"" if not body or body.endswith(b"\n") else b"\n"
    # the estate copy's one declared plant writer (store_write_census, COPY)
    _write_keeping_time(path, body + sep + "".join(json.dumps(o) + "\n" for o in added).encode("utf-8"))
    os.utime(path, (now, now))
    tokens = ((str(old), os.path.basename(rel)),)
    if benign:
        return Plant("K13", f"{rel}: {len(added)} rows written by the current release "
                     f"{current}'s own loop", (rel,), tokens, True)
    return Plant("K13", f"{rel}: {len(added)} rows written by release {old} after "
                 f"{current} was adopted, while every start record names {current} "
                 "(a superseded release's loop that outlived its restart)", (rel,), tokens)


def plant_k14(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    def orphan(key: str, count: int, token: str):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            n = len(_lines(path))
            if n < count:
                return None
            idx = set(rng.sample(range(n), count))
            pool = [o[key] for _r, o in _rows(path) if o and isinstance(o.get(key), str)]

            def fn(i, o):
                if i in idx and isinstance(o.get(key), str):
                    o = dict(o)
                    # the twin re-keys the same rows to another key that JOINS
                    o[key] = (pool[rng.randrange(len(pool))] if benign and pool
                              else o[key] + "|1d")
                    return o
                return None
            changed = _rewrite(path, fn)
            if not changed:
                return None
            return Plant("K14", f"{rel}: `{key}` on {changed} rows "
                         + ("re-keyed to keys that still join" if benign else
                            "no longer matches any row of the store it joins to"),
                         (rel,), ((token,),), benign)
        return make

    return _pick(rng, root, "K14", [
        ("data/forward/processed.jsonl", orphan("telemetry_id", 30, "processed")),
        ("data/forward/lesson_resolutions.jsonl",
         orphan("lesson_id", 50, "lesson_resolutions")),
    ])


def plant_k15(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    def drop_tail(count: int, token: str):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            lines = _lines(path)
            if len(lines) < count * 2:
                return None
            if benign:
                # the twin re-writes the same tail in place (re-serialised, so
                # the bytes move): every unit still resolved
                tail_rows = []
                for raw in lines[-count:]:
                    try:
                        tail_rows.append((json.dumps(json.loads(raw), sort_keys=True)
                                          + "\n").encode("utf-8"))
                    except ValueError:
                        tail_rows.append(raw)
                _write_keeping_time(path, b"".join(lines[:-count]) + b"".join(tail_rows))
                return Plant("K15", f"{rel}: the newest {count} units re-written, "
                             "every one still resolved", (rel,), ((token,),), True)
            _write_keeping_time(path, b"".join(lines[:-count]))
            return Plant("K15", f"{rel}: the newest {count} units were never "
                         "resolved — their rows are absent while the upstream "
                         "store still holds them", (rel,), ((token,),))
        return make

    def never_stepped(rel: str) -> Optional[Plant]:
        path = root / rel
        ids = sorted({o["strategy_id"] for _r, o in _rows(path)
                      if o and o.get("strategy_id")})
        if len(ids) < 4:
            return None
        picked = rng.sample(ids, 2)
        keep = [raw for raw, o in _rows(path)
                if not (o and o.get("strategy_id") in picked)]
        _write_keeping_time(path, b"".join(keep))
        if benign:
            # the twin removes the same strategies from the registry too:
            # nothing registered is without paper state
            reg = root / "data" / "tester" / "registry.jsonl"
            files = [rel]
            if reg.exists():
                keep_reg = [raw for raw, o in _rows(reg)
                            if not (o and o.get("strategy_id") in picked)]
                _write_keeping_time(reg, b"".join(keep_reg))
                files.append("data/tester/registry.jsonl")
            return Plant("K15", f"{rel}: {picked} removed from paper state AND the "
                         "registry — conservation holds", tuple(files),
                         (("t1_state",),) + tuple((s.lower(),) for s in picked), True)
        return Plant("K15", f"{rel}: {picked} are registered and frozen and "
                     "have no paper state at all", (rel,),
                     (("t1_state",),) + tuple((s.lower(),) for s in picked))

    return _pick(rng, root, "K15", [
        ("data/forward/processed.jsonl", drop_tail(30, "processed")),
        ("data/tester/t1_state.jsonl", never_stepped),
    ])


_K16_SLOTS = (
    ("data/tester/telemetry.jsonl", "liquidity_bucket"),
    ("data/prospecting/fabric_ledger.jsonl", "venue_session"),
    ("data/forward/telemetry.jsonl", "observed_slippage_bps"),
    ("data/tester/t0_parity.jsonl", "bar_close_ts"),
)


def plant_k16(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    """A slot that was never filled: a field the store's newest rows carry,
    blank on every one of them. The logged faults are the trial registry's
    regime label and cluster id (CL-55, CL-78) — on every row, filled on
    none. Split from K02 on 2026-10-02: a field that never held a value and
    a field that stopped varying are two faults, and one rule cannot be asked
    to answer for both."""
    def never_filled(slot: str):
        def make(rel: str) -> Optional[Plant]:
            path = root / rel
            rows = _rows(path)
            if len(rows) < 120 or any(o and slot in o for _r, o in rows):
                return None
            tail = set(range(len(rows) - max(40, len(rows) // 10), len(rows)))

            def fn(i, o):
                if i in tail:
                    o = dict(o)
                    # the twin adds the same slot FILLED on the same rows
                    o[slot] = f"{slot}-{i % 3}" if benign else None
                    return o
                return None
            n = _rewrite(path, fn)
            _rebase_tamper_snapshot(root, rel)
            if benign:
                return Plant("K16", f"{rel}: `{slot}` is carried by the newest {n} "
                             "rows and filled on every one", (rel,), ((slot,),), True)
            return Plant("K16", f"{rel}: `{slot}` is carried by the newest {n} "
                         "rows and blank on every one", (rel,), ((slot,),))
        return make

    return _pick(rng, root, "K16",
                 [(rel, never_filled(slot)) for rel, slot in _K16_SLOTS])


_K17_REFERENCE = "config/protocol_reference.yaml"
_K17_REACH = "data/health/reach.json"
_K17_LEDGER = "data/health/harness_ledger.jsonl"
_K17_SLUGS = ("turnover_budget", "capacity_bound", "signal_decay_halflife",
              "survivorship_filter", "rebalance_drift", "borrow_cost",
              "calendar_alignment", "fill_assumption")


def _k17_newest_outcomes(root: Path, run_on: str) -> Dict[str, Tuple[str, str]]:
    """question_id -> (outcome, run_on) of its newest row dated on or before
    ``run_on`` and within the lens's exercise window."""
    path = root.joinpath(*_K17_LEDGER.split("/"))
    out: Dict[str, Tuple[str, str]] = {}
    if not path.exists():
        return out
    for _raw, row in _rows(path):
        if not row or not row.get("question_id"):
            continue
        day = str(row.get("run_on", ""))
        if day > run_on or _shift(run_on, -7) > day:
            continue
        out[str(row["question_id"])] = (str(row.get("outcome")), day)
    return out


def plant_k17(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    """A NEW item on the external protocol reference — the literature grows —
    whose implementation nothing running reaches (form `unreached`: a real
    module the census lists as in no closure; form `missing`: a module that
    does not exist). The twin is the same new item naming a reached module
    and a receipt that read GREEN, so it grades PRESENT and the lens must
    stay quiet. A FAILING exercise is not this class: its own receipt is the
    alarm, and the lens states it without raising it twice. The item is added
    inside the reference's `items:` list, never as a second key."""
    ref = root.joinpath(*_K17_REFERENCE.split("/"))
    reach_path = root.joinpath(*_K17_REACH.split("/"))
    if not ref.exists() or not reach_path.exists():
        raise PlantUnavailable("K17")
    try:
        census = json.loads(reach_path.read_text(encoding="utf-8"))
    except ValueError:
        raise PlantUnavailable("K17")
    raw = ref.read_text(encoding="utf-8")
    if "\nlimits:" not in raw or "\nitems:" not in raw:
        raise PlantUnavailable("K17")
    off = [t for t in LOGGED["K17"]]
    # F30 (CL-129): both lists come from the VERIFIED view, never from
    # absence on the census — a module born after the census is not a
    # reached twin, and the copy's nightly (which re-takes the census) would
    # grade it ABSENT and read the healthy twin as an alarm.
    from .reach import package_modules, verified_reach
    view = verified_reach(str(root), census)
    unreached = sorted(m for m in package_modules(str(root))
                       if view.state(m) == "unreached"
                       and not any(t in m for t in off))
    reached = sorted(
        m for m in package_modules(str(root))
        if view.state(m) == "reached"
        and "/health/" not in m
        and not any(t in m.rsplit("/", 1)[-1] for t in off))
    outcomes = _k17_newest_outcomes(root, run_on)
    greens = sorted(q for q, (o, _d) in outcomes.items() if o == "GREEN")
    if not reached or not greens:
        raise PlantUnavailable("K17")
    slug = _K17_SLUGS[rng.randrange(len(_K17_SLUGS))]
    new_id = f"PX.{rng.randrange(100, 1000)}"
    while new_id in raw:
        new_id = f"PX.{rng.randrange(100, 1000)}"
    forms = ["unreached", "missing"]
    form = forms[rng.randrange(len(forms))]
    if benign:
        module = reached[rng.randrange(len(reached))]
        exercise = f"{{receipt: {greens[rng.randrange(len(greens))]}, passed_when: [GREEN]}}"
        target = f"item {new_id} ({slug}) naming {module}, reached, with a GREEN exercise"
    elif form == "unreached" and unreached:
        module = unreached[rng.randrange(len(unreached))]
        exercise = "null"
        target = f"item {new_id} ({slug}) naming {module}, which nothing running reaches"
    else:
        module = f"adaptive_apex/research/{slug}.py"
        exercise = "null"
        target = f"item {new_id} ({slug}) naming {module}, which does not exist"
    # written in the reference's own voice: a marker word would be the
    # checker reading the planter's label, not the estate
    block = (f"\n  - id: {new_id}\n"
             f"    category: \"4 Cross-Validation\"\n"
             f"    item: \"{slug.replace('_', ' ')}\"\n"
             f"    source: AHM2019\n"
             f"    what_present_means: the {slug.replace('_', ' ')} is stated before the "
             f"first trial and read by the judge\n"
             f"    modules:\n      - {module}\n"
             f"    exercise: {exercise}\n"
             f"    faults: []\n\n")
    head, tail = raw.split("\nlimits:", 1)
    # the comment block introducing `limits:` sits at the end of head; the
    # new item goes before it so it stays inside the items list
    cut = head.rfind("\n# ---")
    cut = cut if cut > head.rfind("\n  - id:") else len(head)
    raw = head[:cut].rstrip("\n") + "\n" + block + head[cut:].lstrip("\n") + "\nlimits:" + tail
    _write_keeping_time(ref, raw.encode("utf-8"))
    return Plant("K17", target, (_K17_REFERENCE,), ((new_id.lower(),),), benign)


_K18_SLUGS = ("rebalance_sweep", "universe_refresh", "signal_fold",
              "ledger_compaction", "venue_reconcile", "calendar_roll")


def plant_k18(root: Path, rng: random.Random, run_on: str, now: float,
              benign: bool = False) -> Plant:
    """A NEW module whose one function is 250 lines of five stages sharing
    45 locals (the fault); the twin is the same five stages as five
    functions of under fifty lines each. Neither is imported by anything —
    the structure question reads the parser, not the closure."""
    slug = _K18_SLUGS[rng.randrange(len(_K18_SLUGS))]
    mod = root / "adaptive_apex" / "research" / f"{slug}.py"
    if mod.exists() or not mod.parent.is_dir():
        raise PlantUnavailable("K18")
    doc = f'"""{slug.replace("_", " ").title()} — the nightly fold, in stations."""' + chr(10)
    if benign:
        parts = [doc, "from __future__ import annotations", "", ""]
        for s in range(5):
            parts.append(f"def stage_{s}_{slug}(x: int) -> int:")
            for i in range(9):
                parts.append(f"    v{s}_{i} = x + {i}")
            for _ in range(36):
                parts.append("    x = x + 1")
            parts.append("    return x")
            parts += ["", ""]
        body = chr(10).join(parts) + chr(10)
    else:
        parts = [doc, "from __future__ import annotations", "", "",
                 f"def run_{slug}(x: int) -> int:"]
        for i in range(45):
            parts.append(f"    v{i} = x + {i}")
        while len(parts) < 253:
            parts.append("    x = x + 1")
        parts.append("    return x")
        body = chr(10).join(parts) + chr(10)
    mod.write_text(body, encoding="utf-8")
    rel = f"adaptive_apex/research/{slug}.py"
    return Plant("K18", f"{rel}: " + ("five stations under fifty lines each" if benign
                                      else f"run_{slug} at ~250 lines with 45 shared locals"),
                 (rel,), ((slug.lower(),),), benign)


PLANTERS: Dict[str, Callable[..., Plant]] = {
    "K18": plant_k18,
    "K17": plant_k17,
    "K16": plant_k16,
    "K01": plant_k01, "K02": plant_k02, "K03": plant_k03, "K04": plant_k04,
    "K05": plant_k05, "K06": plant_k06, "K07": plant_k07, "K08": plant_k08,
    "K09": plant_k09, "K10": plant_k10, "K11": plant_k11, "K12": plant_k12,
    "K13": plant_k13, "K14": plant_k14, "K15": plant_k15,
}

#: Classes whose plant ADDS something, so a healthy twin exists: the same
#: addition without the fault. See WHAT COUNTS AS CAUGHT.
#: Every class carries a healthy twin (R-24 (a), I40, 2026-10-03). K03, K07
#: and K09 were twinned on 2026-10-02; the other thirteen on 2026-10-03.
TWINNED = tuple(sorted(CLASSES))


def plant(klass: str, root: str, seed: int, run_on: str, now: float,
          benign: bool = False) -> Plant:
    """One class, one seed, one instance. The twin draws from the SAME seed,
    so it is the same addition with the fault taken out."""
    rng = random.Random(f"{klass}:{seed}")
    planted = PLANTERS[klass](Path(root), rng, run_on, now, benign)
    if klass != "K13" and any(f.endswith(".py") for f in planted.files):
        _rebase_daemon_fingerprints(Path(root))
    # CL-896: FOOTPRINTS, kept HERE for every planter. Nine planter sites re-based the tamper snapshot by
    # hand and the rest did not, which cost nothing while a copy's baseline held five stores; on a copy
    # seeded with the whole baseline each of the rest would read RED on its own planting. A file outside
    # the baseline is left alone, and a second re-base of the same file writes the same entry.
    for rel in planted.files:
        if (Path(root) / rel).is_file():
            _rebase_tamper_snapshot(Path(root), rel)
    return planted


# --------------------------------------------------------------------------
# What a run said.
# --------------------------------------------------------------------------

_LEDGER = ("data", "health", "harness_ledger.jsonl")
_FINDINGS = ("data", "health", "findings.jsonl")
_ORDERS = ("data", "health", "work_orders.jsonl")
_REPORT = ("data", "health", "full_assurance_report.txt")
_VOLATILE = ("finding_id", "order_id", "finding_ids", "run_on", "seed",
             "persistence", "recorded_on")


@dataclass(frozen=True)
class Observation:
    receipts: Dict[Tuple[str, str, str], Tuple[str, str]]
    findings: Dict[str, str]     #: signature -> searchable text
    orders: Dict[str, str]
    report: Tuple[str, ...]


def store_lengths(root: str) -> Dict[str, int]:
    """Row counts before a run, so only what THIS run wrote is observed."""
    out = {}
    for parts in (_LEDGER, _FINDINGS, _ORDERS):
        p = Path(root).joinpath(*parts)
        out["/".join(parts)] = len(_lines(p)) if p.exists() else 0
    return out


def _norm(text: str) -> str:
    return text.replace("\\\\", "/").replace("\\", "/").lower()


def observe(root: str, before: Dict[str, int]) -> Observation:
    base = Path(root)

    def new_rows(parts):
        p = base.joinpath(*parts)
        if not p.exists():
            return []
        out = []
        for raw in _lines(p)[before.get("/".join(parts), 0):]:
            try:
                o = json.loads(raw)
            except ValueError:
                continue
            if isinstance(o, dict):
                out.append(o)
        return out

    receipts = {}
    for r in new_rows(_LEDGER):
        key = (str(r.get("checker")), str(r.get("component_no")),
               str(r.get("question_id")))
        receipts[key] = (str(r.get("outcome")), _norm(
            f"{r.get('detail')} || {r.get('inputs_note')}"))

    def signed(rows):
        out = {}
        for r in rows:
            sig = json.dumps({k: v for k, v in r.items() if k not in _VOLATILE},
                             sort_keys=True, default=str)
            out[sig] = _norm(json.dumps(r, default=str))
        return out

    rep = base.joinpath(*_REPORT)
    report = tuple(_norm(line) for line in rep.read_text(
        encoding="utf-8", errors="replace").splitlines()) if rep.exists() else ()
    return Observation(receipts, signed(new_rows(_FINDINGS)),
                       signed(new_rows(_ORDERS)), report)


def noise_keys(a: Observation, b: Observation) -> frozenset:
    """Receipts whose OUTCOME differs between two unplanted runs. Measured,
    because the runs are minutes apart and several ages are time-of-day."""
    return frozenset(k for k in set(a.receipts) | set(b.receipts)
                     if a.receipts.get(k, ("",))[0] != b.receipts.get(k, ("",))[0])


def _names(text: str, tokens: Tuple[Tuple[str, ...], ...]) -> bool:
    return any(all(_norm(t) in text for t in alt) for alt in tokens)


SHADOW_MARK = "shadow —"


def _alarms_naming(obs: Observation, control: Observation,
                   tokens: Tuple[Tuple[str, ...], ...],
                   shadow: bool = False) -> Dict[str, str]:
    """Items in ``obs`` that name the target and that ``control`` did not
    already raise naming it: {item key: evidence line}. With ``shadow`` the
    items are a refused question's "would read AMBER" receipts instead of
    raised alarms."""
    out: Dict[str, str] = {}

    def is_shadow(outcome, text):
        return outcome == "SKIPPED" and text.startswith(SHADOW_MARK)

    for key, (outcome, text) in sorted(obs.receipts.items()):
        hit = is_shadow(outcome, text) if shadow else outcome in ALARM
        if hit and _names(text, tokens):
            c = control.receipts.get(key)
            c_hit = c and (is_shadow(*c) if shadow else c[0] in ALARM)
            if not (c_hit and _names(c[1], tokens)):
                out["receipt " + "/".join(key)] = (
                    "receipt " + "/".join(key) + f" {outcome}: {text[:240]}")
    if shadow:
        return out
    for sig, text in sorted(obs.findings.items()):
        if sig not in control.findings and _names(text, tokens):
            out["finding " + sig] = "finding: " + text[:240]
    for sig, text in sorted(obs.orders.items()):
        if sig not in control.orders and _names(text, tokens):
            out["order " + sig] = "work order: " + text[:240]
    return out


@dataclass(frozen=True)
class Verdict:
    klass: str
    grade: str
    evidence: Tuple[str, ...]


def judge(planted: Observation, control: Observation, the_plant: Plant,
          noise: frozenset = frozenset(),
          twin: Optional[Observation] = None) -> Verdict:
    """Two corrections of 2026-10-02 (ledger addendum 505), both to this
    instrument and neither to a rule:

    * DISCRIMINATION IS PER QUESTION. An alarm the healthy twin also draws is
      set aside, and what is left decides. Before, one indiscriminate
      question made the whole instance INDISCRIMINATE, so a question that
      told the fault from its twin was masked by one that could not.
    * A SHADOW CATCH IS ITS OWN GRADE. A question the detector gate has not
      adopted reports "would read AMBER" instead of raising it. That is not
      a catch — nothing was raised — and it is not nothing: it is the
      prospective evidence the gate is waiting for. Graded SHADOW, counted
      by the gate, never by the headline figure.
    """
    named = _alarms_naming(planted, control, the_plant.tokens)
    twin_named = (_alarms_naming(twin, control, the_plant.tokens)
                  if twin is not None else {})
    # A receipt is the same question on fault and twin when its key is the
    # same. A finding or a work order has no such key - its text carries
    # counts that differ between the two runs - so where the twin drew ANY,
    # the fault's are set aside together.
    twin_filed = any(not k.startswith("receipt ") for k in twin_named)
    telling = [line for key, line in named.items()
               if key not in twin_named
               and (key.startswith("receipt ") or not twin_filed)]
    if telling:
        return Verdict(the_plant.klass, "CAUGHT", tuple(telling[:5]))
    shadowed = _alarms_naming(planted, control, the_plant.tokens, shadow=True)
    twin_shadowed = (_alarms_naming(twin, control, the_plant.tokens, shadow=True)
                     if twin is not None else {})
    telling = [line for key, line in shadowed.items() if key not in twin_shadowed]
    if telling:
        return Verdict(the_plant.klass, "SHADOW", tuple(telling[:5]))
    if named:
        key = sorted(named)[0]
        return Verdict(the_plant.klass, "INDISCRIMINATE", (
            "on the fault: " + named[key],
            "on the healthy twin: " + twin_named.get(
                key, twin_named[sorted(twin_named)[0]])))
    seen = []
    for key, (outcome, text) in sorted(planted.receipts.items()):
        c = control.receipts.get(key)
        if (outcome in ALARM and key not in noise
                and not (c and c[0] in ALARM)):
            seen.append("alarm not naming the target: " + "/".join(key)
                        + f" {outcome}: {text[:200]}")
        elif (outcome not in ALARM and _names(text, the_plant.tokens)
              and not (c and _names(c[1], the_plant.tokens))):
            seen.append("visible, not alarmed: " + "/".join(key)
                        + f" {outcome}: {text[:200]}")
    control_report = set(control.report)
    for line in planted.report:
        if line not in control_report and _names(line, the_plant.tokens):
            seen.append("report line: " + line[:200])
    if seen:
        return Verdict(the_plant.klass, "NOTICED", tuple(seen[:5]))
    return Verdict(the_plant.klass, "MISSED", ())


# --------------------------------------------------------------------------
# The record, and the ratchet.
# --------------------------------------------------------------------------

def figure(rows: Sequence[dict]) -> dict:
    """caught / planted over the given result rows, by class and in all."""
    by = {}
    for r in rows:
        if r["grade"] == "NOT PLANTED":
            continue
        c = by.setdefault(r["klass"], {"planted": 0, "caught": 0})
        c["planted"] += 1
        c["caught"] += r["grade"] == "CAUGHT"
    return {"by_class": by,
            "planted": sum(c["planted"] for c in by.values()),
            "caught": sum(c["caught"] for c in by.values()),
            "classes_caught_every_time": sorted(
                k for k, c in by.items() if c["planted"]
                and c["caught"] == c["planted"])}


def regressions(previous: Sequence[dict], current: Sequence[dict]) -> List[str]:
    """The ratchet: an instance that was CAUGHT and is planted again
    identically must still be CAUGHT. Fresh-seed rows have no predecessor
    and cannot regress; that is what makes them the foresight half."""
    was = {(r["klass"], r["seed"], r["target"]): r["grade"] for r in previous}
    out = []
    for r in current:
        k = (r["klass"], r["seed"], r["target"])
        if was.get(k) == "CAUGHT" and r["grade"] != "CAUGHT":
            out.append(f"{r['klass']} seed {r['seed']}: was CAUGHT, now "
                       f"{r['grade']} — {r['target']}")
    return out
