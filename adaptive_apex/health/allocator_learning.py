"""H32 for the ALLOCATOR's learner - "allocator slot-score weights" - from
the scheduler's own records (charter build order addendum 21, row F4, first
of the five spec learners with no analyzer; 2026-09-20).

What the learner IS (testing/scheduler.py, T-R16 / P5 fix 1): the slot
score E x W x D / F adds no estimator; the RESEARCH-LANE inputs the
allocator learns by are FILE VERSIONS - the envelope
(``config/slot_envelope.yaml``, T-R18, "version history is git") and the
thresholds version every batch records - and they may change only at
batch / phase boundaries. Every allocation run writes a full candidate
table to the tester's telemetry as a ``shape: batch`` row (``ALLOC-<day>-
<trigger>``). Those two records are what this analyzer reads:

* disciplined - an envelope version dated strictly BETWEEN two allocation
  batches on a day that is neither a batch day nor a phase start is an
  off-boundary update (chasing, RED with the count). With no batch on
  record no update can sit between batches: GREEN, with the counts stated.
* not_frozen - only gradable once evidence is PENDING (a candidate in the
  paper book past the matured floor, or promoted): then an envelope
  unchanged across two or more phases is AMBER (frozen). With nothing
  pending it is SKIPPED and says what it waits on - never a vacuous GREEN
  (the B-053 class: a tick no evidence earned).
* improving / not_overfitting / forgets_correctly - SKIPPED, named, until
  the first batch exists (0 today); a card must say which.
* revocable (H58) - GREEN when the versions are git history (a version
  reverts by a commit); SKIPPED when the history cannot be read.

No clock: the day is threaded in; every other date is a record's own.
Research: charter ``research/R-F4-allocator-learner.md``.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from typing import Dict, List, Optional, Sequence, Tuple

from adaptive_apex.health.ledger import CheckReceipt
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

LEARNER = "allocator slot-score weights"
COMPONENT_NO = 43
COMPONENT_LABEL = "Deployment scheduler"
ENVELOPE = "config/slot_envelope.yaml"
TELEMETRY = "data/tester/telemetry.jsonl"
T2_STATUS = "data/tester/t2_status.json"
#: The matured-evidence floor the tester's own analyzer uses (M-R2/M-R3:
#: n below 20 is not matured) - the same bar, not a new one.
MATURED_FLOOR = 20
#: Phases unchanged with evidence pending that reads frozen (the estate's
#: own rule in learning_health.learner_receipts: 2+).
FROZEN_PHASES = 2


def envelope_versions(root: str) -> Optional[List[str]]:
    """The envelope file's version DAYS from git history (oldest first);
    None when git or the history cannot be read; [] when the file has no
    history."""
    if not os.path.exists(os.path.join(root, ENVELOPE)):
        return None
    try:
        out = subprocess.run(["git", "log", "--format=%ad", "--date=short",
                              "--", ENVELOPE], cwd=root, capture_output=True,
                             text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    days = [d.strip() for d in out.stdout.splitlines() if d.strip()]
    return sorted(days)


def allocation_batches(rows: Sequence[dict]) -> List[str]:
    """The decided_on days of the allocator's batch rows, sorted."""
    return sorted(str(r.get("decided_on") or "") for r in rows
                  if r.get("shape") == "batch"
                  and str(r.get("batch_id") or "").startswith("ALLOC-"))


def off_boundary_updates(versions: Sequence[str], batches: Sequence[str]) -> List[str]:
    """Version days strictly between two batch days that are neither a batch
    day nor a phase start."""
    from adaptive_apex.prospecting.phase_calendar import phase_started_on
    if len(batches) < 2:
        return []
    first, last = batches[0], batches[-1]
    bad = []
    for v in versions:
        if first < v < last and v not in batches:
            try:
                if phase_started_on(v) != v:
                    bad.append(v)
            except Exception:
                bad.append(v)
    return bad


def evidence_pending(t2: Optional[dict]) -> Tuple[bool, dict]:
    """Is there matured evidence the weights could move on? From the
    paper book's own states and n's (the tester analyzer's reading)."""
    if not t2:
        return False, {"states": {}, "max_n": 0}
    states: Dict[str, int] = {}
    ns = []
    for st in (t2.get("status") or {}).values():
        s = str((st or {}).get("state") or "?")
        states[s] = states.get(s, 0) + 1
        m = re.search(r"n=(\d+)", str((st or {}).get("why", "")))
        if m:
            ns.append(int(m.group(1)))
    max_n = max(ns) if ns else 0
    promoted = any(k in ("PROMOTED", "LIVE", "RAMPING") for k in states)
    return (promoted or max_n >= MATURED_FLOOR), {"states": states, "max_n": max_n}


def phases_spanned(versions: Sequence[str]) -> int:
    from adaptive_apex.prospecting.phase_calendar import phase_of
    return len({phase_of(v) for v in versions if len(v) >= 7})


def analyze_allocator_learning(run_on: str, root: str = ".",
                               ) -> Tuple[List[CheckReceipt], Dict[str, object]]:
    receipts: List[CheckReceipt] = []
    stats: Dict[str, object] = {}

    def r(q, outcome, detail, note):
        receipts.append(CheckReceipt(
            run_on=run_on, checker="DOUBLE_LOOP", component_no=COMPONENT_NO,
            component_label=COMPONENT_LABEL,
            question_id=f"H32.allocator.{q}", outcome=outcome, seed=None,
            inputs_note=note, detail=detail))

    versions = envelope_versions(root)
    rows: List[dict] = []
    tpath = os.path.join(root, TELEMETRY)
    if os.path.exists(tpath):
        with open(tpath, encoding="utf-8", errors="replace") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        continue
    batches = allocation_batches(rows)
    t2 = None
    t2p = os.path.join(root, T2_STATUS)
    if os.path.exists(t2p):
        with open(t2p, encoding="utf-8") as fh:
            t2 = json.load(fh)
    pending, ev = evidence_pending(t2)
    stats.update({"envelope_versions": versions, "allocation_batches": len(batches),
                  "evidence_pending": pending, **ev})

    # disciplined
    if versions is None:
        r("disciplined", "SKIPPED",
          "UNMEASURED — waiting on: the envelope's git history (unreadable here)", "named")
    else:
        bad = off_boundary_updates(versions, batches)
        if bad:
            r("disciplined", "RED",
              f"{len(bad)} envelope version(s) dated between allocation batches off any "
              f"boundary ({', '.join(bad)}) = chasing (P5 fix 1)", f"versions={versions}")
        else:
            r("disciplined", "GREEN",
              f"{len(versions)} envelope version(s) on record, {len(batches)} allocation "
              "batch(es): no version sits between batches off a boundary"
              + (" (no batch yet — nothing a version could chase)" if not batches else ""),
              f"versions={versions} batches={batches}")

    for q, waiting in (("improving", f"allocation batches ({len(batches)} ALLOC batches in "
                                     "the telemetry store) — no candidate table to score "
                                     "against a no-learning counterfactual"),
                       ("not_overfitting", "a planted-world allocation series beside live "
                                           "batches (none exists)"),
                       ("forgets_correctly", "version history across phases (versions "
                                             f"{len(versions or [])}, phases spanned "
                                             f"{phases_spanned(versions or [])}) and a "
                                             "measured input rotation")):
        r(q, "SKIPPED", f"UNMEASURED — waiting on: {waiting}", "named")

    # not_frozen: gradable only with evidence pending
    if not pending:
        r("not_frozen", "SKIPPED",
          "UNMEASURED — waiting on: a candidate meeting the T2 gate (paper book states "
          f"{ev['states']}; max matured n={ev['max_n']} vs floor {MATURED_FLOOR}) — "
          "nothing to move on, so an unchanged envelope is not frozen", "named")
    elif versions is None:
        r("not_frozen", "SKIPPED", "UNMEASURED — evidence pending but the version history "
                                   "is unreadable", "named")
    else:
        span = phases_spanned(versions)
        unchanged = phases_spanned([run_on] + versions[-1:]) if versions else 0
        # phases since the newest version, with evidence pending
        from adaptive_apex.prospecting.phase_calendar import phase_of
        try:
            since = (int(phase_of(run_on)[:4]) * 4 + int(phase_of(run_on)[-1])) - \
                    (int(phase_of(versions[-1])[:4]) * 4 + int(phase_of(versions[-1])[-1])) \
                if versions else FROZEN_PHASES
        except Exception:
            since = 0
        if since >= FROZEN_PHASES:
            r("not_frozen", "AMBER",
              f"envelope unchanged {since} phase(s) with evidence pending (states "
              f"{ev['states']}, max n={ev['max_n']}) = frozen", f"versions={versions}")
        else:
            r("not_frozen", "GREEN",
              f"envelope moved within the last {FROZEN_PHASES} phases while evidence is "
              f"pending (newest version {versions[-1] if versions else '?'}; spans {span})",
              f"versions={versions}")

    if versions is None:
        r("revocable", "SKIPPED", "UNMEASURED — the version history could not be read", "named")
    else:
        r("revocable", "GREEN",
          f"the envelope's {len(versions)} version(s) are git history — a version reverts "
          "by a commit (T-R18: version history is git)", f"versions={versions}")
    return receipts, stats
