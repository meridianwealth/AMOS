"""CL-87 — the FULL judgement record of the creation loop, from one reader.

THE GAP, NAMED BEFORE THE BUILD (R3). The judged-row files
(`bg_passes.jsonl`, `bg_failures.jsonl`) are not the judgement record, and
every count quoted from them alone was a count of a subset. Measured
2026-10-13: the trial pool holds 5,932 held-out batches the loop registered
(`BG-` ids); 5,895 are resolved and 37 are not; the files hold 5,472 rows, so
423 resolved judgements have no row — every one registered 2026-08-28..30,
before the loop wrote failures at all (the failures file's first commit is
2026-09-01), and every one a FAIL by its own pool summary. Faults CL-02, CL-15
and CL-36 quoted counts from the files.

WHAT THIS DOES. It reads the three owners and never edits any of them:

  the pool       which batches were registered, which were answered, and the
                 one-line answer (`state; SPA p=...; g2=...; final PASS|no`)
  the rows       the full judged row, where one was written
  the journal    `loop_record`'s events: why an open batch is open

and gives each batch ONE status:

  ROW            the full row exists
  SUMMARY_ONLY   answered in the pool, no row; the verdict is read from the
                 pool's own summary and from nothing else
  OPEN_RAISED    the judge raised; the journal carries the exception
  OPEN_ABANDONED the run ended mid-judge (recovered by the next run)
  OPEN_RECONSTRUCTED  ended mid-judge by a RETROSPECTIVE reading of the prose
                 log, written once by `tools/judgement_record.py`, its basis
                 quoted on the row — weaker evidence, named as weaker
  OPEN_INTENT    an intent with no end yet: a run still judging, or a dead
                 one the next run's recovery has not yet read (this reader
                 does not test liveness; recovery does, at run start)
  OPEN_UNEXPLAINED  registered, unanswered, and no record says why

`counts` is the only place a "N failed in M judgements" figure should come
from: M is every ANSWERED batch, and the share carried only by a summary is
printed beside it, never folded in silently.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE (R3). CL-87 asked for the 423
and the 29 to be explained. This explains every batch, now and tomorrow:
a batch opened by a raise or a kill after today carries its own cause from
the moment it happens, so the next reconciliation is a read, not a forensic
reconstruction.

Read-only; no clock; no randomness.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Dict, List, Mapping, Optional

from adaptive_apex.research.loop_record import read_events
from adaptive_apex.research.trial_registry import TrialType, read

PREFIX = "BG-"

ROW = "ROW"
SUMMARY_ONLY = "SUMMARY_ONLY"
OPEN_RAISED = "OPEN_RAISED"
OPEN_ABANDONED = "OPEN_ABANDONED"
OPEN_RECONSTRUCTED = "OPEN_RECONSTRUCTED"
OPEN_INTENT = "OPEN_INTENT"
OPEN_UNEXPLAINED = "OPEN_UNEXPLAINED"
STATUSES = (ROW, SUMMARY_ONLY, OPEN_RAISED, OPEN_ABANDONED,
            OPEN_RECONSTRUCTED, OPEN_INTENT, OPEN_UNEXPLAINED)


def _rows(paths) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for p in paths:
        p = Path(p)
        if not p.exists():
            continue
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    r = json.loads(line)
                    out[r["batch_id"]] = r
    return out


def summary_verdict(summary: Optional[str]) -> Dict[str, object]:
    """What the pool's one-line answer says, and nothing more. The judge
    writes `f"{state}; SPA p=...; g2=...; final PASS|no"`."""
    s = summary or ""
    state = s.split(";", 1)[0].strip() or None
    final = None
    if "final PASS" in s:
        final = True
    elif "final no" in s:
        final = False
    return {"judgement": state, "final_pass": final}


def reconcile(*, pool, passes, failures, events) -> Dict[str, dict]:
    """batch id -> {status, ...}. Every BG batch the pool holds, once."""
    trials = [t for t in read(pool)
              if t.trial_type is TrialType.HELD_OUT_BATCH
              and t.trial_id.startswith(PREFIX)]
    rows = _rows([passes, failures])
    ev = read_events(events)
    raised, abandoned, recon, open_intent = {}, {}, {}, {}
    for r in ev:
        b = r.get("batch_id")
        if not b:
            continue
        kind = r.get("event")
        if kind == "judge_raised":
            raised[b] = r
        elif kind == "judge_abandoned":
            (recon if r.get("retrospective") else abandoned)[b] = r
        elif kind == "judge_start":
            open_intent[b] = r
        elif kind == "judge_end":
            open_intent.pop(b, None)
    out: Dict[str, dict] = {}
    for t in trials:
        b = t.trial_id
        rec = {"registered": t.date, "resolved": t.is_resolved}
        if b in rows:
            r = rows[b]
            rec.update(status=ROW, judgement=r.get("judgement"),
                       final_pass=bool(r.get("final_pass")))
        elif t.is_resolved:
            rec.update(status=SUMMARY_ONLY, **summary_verdict(t.result_summary))
        elif b in raised:
            rec.update(status=OPEN_RAISED,
                       cause=raised[b].get("exception.type"))
        elif b in abandoned:
            rec.update(status=OPEN_ABANDONED,
                       bounded_between=abandoned[b].get("bounded_between"))
        elif b in recon:
            rec.update(status=OPEN_RECONSTRUCTED,
                       basis=recon[b].get("basis"))
        elif b in open_intent:
            rec.update(status=OPEN_INTENT)
        else:
            rec.update(status=OPEN_UNEXPLAINED)
        out[b] = rec
    for b, r in rows.items():
        if b not in out:            # a row the pool never registered
            out[b] = {"status": ROW, "registered": None, "resolved": None,
                      "unregistered": True,
                      "judgement": r.get("judgement"),
                      "final_pass": bool(r.get("final_pass"))}
    return out


def counts(record: Mapping[str, Mapping]) -> Dict[str, object]:
    """THE count. `answered` is every batch the judge answered — a full row
    or a pool summary — and `failed`/`passed` are over that whole set, with
    the summary-only share beside them."""
    status = Counter(r["status"] for r in record.values())
    answered = [r for r in record.values()
                if r["status"] in (ROW, SUMMARY_ONLY)]
    passed = sum(1 for r in answered if r.get("final_pass") is True)
    failed = sum(1 for r in answered if r.get("final_pass") is False)
    unknown = len(answered) - passed - failed
    return {
        "registered": sum(1 for r in record.values()
                          if r.get("registered") is not None),
        "answered": len(answered),
        "passed": passed, "failed": failed,
        "verdict_unreadable": unknown,
        "with_row": status[ROW],
        "summary_only": status[SUMMARY_ONLY],
        "open": {s: status[s] for s in STATUSES[2:]},
        "unregistered_rows": sum(1 for r in record.values()
                                 if r.get("unregistered")),
        "sentence": (f"{failed} FAILED and {passed} PASSED in "
                     f"{len(answered)} judgements ({status[SUMMARY_ONLY]} "
                     f"carried only by the pool's summary); "
                     f"{sum(status[s] for s in STATUSES[2:])} registered "
                     "batches unanswered"),
    }


#: The first line a fresh process of the loop prints, as read in
#: `bg_run.log` on 2026-10-13: an import-time library warning (its path
#: carries `site-packages`) or `main()`'s first prologue line. Used ONLY by
#: the one retrospective reconstruction, never by the live record.
STARTUP_MARKS = ("attention handoff:", "site-packages", "stamp priors",
                 "hunt allocation", "cell predictions (item 5)")


def reconstruct_from_log(log_lines: List[str],
                         open_batches: List[str]) -> List[dict]:
    """For each open batch with no journal record, the prose-log reading:
    its "pilot survivor ... judging" line followed DIRECTLY by a new
    process's startup line means the loop was killed mid-judge. Any other
    successor leaves the batch UNEXPLAINED — this reads adjacency, which is
    weak evidence, and claims nothing it cannot quote."""
    where: Dict[str, int] = {}
    for i, line in enumerate(log_lines):
        if "pilot survivor S-BG-" in line and line.rstrip().endswith("judging"):
            sid = line.split("pilot survivor ", 1)[1].split()[0]
            where[sid] = i               # the LAST judging line for the id
    out = []
    for b in open_batches:
        sid = b[len(PREFIX):]
        i = where.get(sid)
        if i is None or i + 1 >= len(log_lines):
            continue
        nxt = log_lines[i + 1]
        if any(m in nxt for m in STARTUP_MARKS):
            out.append({"batch_id": b, "strategy_id": sid,
                        "retrospective": True,
                        "evidence": [log_lines[i].strip()[:300],
                                     nxt.strip()[:300]],
                        "basis": ("bg_run.log adjacency: this batch's judging "
                                  "line is followed directly by a new "
                                  "process's startup line, so the process "
                                  "ended mid-judge; read retrospectively "
                                  "from untimed prose, so its time is unknown "
                                  "and unbounded")})
    return out
