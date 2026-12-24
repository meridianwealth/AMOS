"""HC.replay.judged_rows — does tonight's replay of judged rows show a verdict the
code moved, or a replay that no longer runs? F01 / CL-1671 (session A12, 2026-12-24).
Note: research/R-CL1671-replay-reading.md.

THE GAP, NAMED (R3). `scripts/replay_nightly.py` (CL-1294 build 2) replays judged rows
each night and appends one row per replay to `data/loop_state/replay_nightly.jsonl`;
the `reading` function of `research/replay_record.py` is its declared reader. No health step asked it: a
code change that flipped recorded verdicts, or a replay that stopped running on
today's code (the d7cd61107 shape, unseen for a day for exactly this reason), turned
nothing AMBER. The record was written and read by no checker.

WHAT THIS DOES. It reads the record, grades the rows of the NEWEST release in it
(the release the loops run since the last adopt; older releases are named as
history, never graded), and classes each replay by the ladder's own cause
(`research/judged_replay.attribute`):

  AMBER (actionable, each row named):
    CODE              today's code on the RECORDED inputs flips the verdict
    NONDETERMINISTIC  every input recorded, and the recorded code does not
                      reproduce the row (a post-CL-1269 non-reproduction)
    TODAY_BROKEN      UNREPLAYABLE with an arm of TODAY's code (N or F) erroring:
                      the replay itself is broken on the code the loops run
  COUNTED APART, quiet (named, never raised):
    UNATTRIBUTABLE    the recorded code did not reproduce, but an input was never
                      recorded. Where the only unrecorded input is the reservation,
                      the manifest was written before CL-1269 and cannot reproduce
                      the door values: that is not a judge fault (R4 (c): an absent
                      measurement places no bound either way). Other unrecorded
                      inputs are named by input.
    DATA / INPUT      the bytes or the inputs moved since judgement; series/
                      fingerprint.py owns vendor moves, and an input that moved on
                      purpose is not a code fault
    UNREPLAYABLE      only the recorded code could not run (not on disk)
    REPRODUCES        agrees

Born in SHADOW (H68): an AMBER is capped to SKIPPED until the detector gate adopts it.
GATES is False: it files a receipt and decides nothing.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The row asked for pre-CL-1269 rows to
stay quiet and a post-CL-1269 non-reproduction to go AMBER. It also raises a CODE
flip (the reason the replay exists), raises the replay breaking on today's code,
names every other unrecorded input, counts DATA and INPUT moves, grades per release
so an adopt starts a fresh reading, and reads a row written before the record carried
`unrecorded_inputs` from the ladder's own reason text.

LIMITS, stated. Whether the job RUNS is not read here: the record's last date is
printed, and the loop's liveness is the daemon manager's (`LOOPS["replay_nightly"]`).
An AMBER row repeats nightly until the next release replays it (Ancker et al. 2017
measured repeats lowering acceptance; the receipt is one line a night, the rows named
once inside it). Rows replayed on reconstructed inputs are never selected by the job.
"""
from __future__ import annotations

import collections
import os
from typing import Iterable, List, Mapping, Optional, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.replay.judged_rows"
COMPONENT = (41, "Promotion judge")
GATES = False

#: the record, relative to the live root (its BASENAME in research/replay_record.py). Read
#: through governance/jsonl_rows, never by importing the writer: no door or library
#: module imports the record's writer (tests/test_cl1294_replay_nightly.py's twin).
RECORD_REL = os.path.join("data", "loop_state", "replay_nightly.jsonl")

ACTIONABLE = ("CODE", "NONDETERMINISTIC", "TODAY_BROKEN")
TODAY_ARMS = ("N", "F")
_RECON = "RECONSTRUCTED, not read: "


def unrecorded(row: Mapping) -> List[str]:
    """The inputs the replayed row never recorded: the record's field, or, for a
    row written before the field, the ladder's own reason text."""
    if isinstance(row.get("unrecorded_inputs"), list):
        return sorted(str(x) for x in row["unrecorded_inputs"])
    reason = str(row.get("reason") or "")
    if _RECON in reason:
        return sorted(s.strip() for s in reason.split(_RECON, 1)[1].split(",") if s.strip())
    return []


def classify(row: Mapping) -> str:
    cause = row.get("cause")
    if cause == "UNREPLAYABLE":
        errs = row.get("errors") or {}
        return "TODAY_BROKEN" if any(a in errs for a in TODAY_ARMS) else "UNREPLAYABLE"
    if cause == "UNATTRIBUTABLE":
        return "PRE_CL1269" if unrecorded(row) == ["reservation"] else "UNRECORDED_OTHER"
    if cause == "NONDETERMINISTIC" and unrecorded(row):
        return "UNRECORDED_OTHER"          # cannot happen on the ladder; read safely
    return str(cause or "UNKNOWN")


def judge(record: Iterable[Mapping]) -> Optional[dict]:
    """The reading of the newest release in the record; None when it holds no
    replay row. Pure: no clock, no file."""
    rows = [r for r in record if r.get("strategy_id")]
    if not rows:
        return None
    newest = max(rows, key=lambda r: str(r.get("on") or ""))
    rel = newest.get("today_release") or "unknown"
    cur = [r for r in rows if (r.get("today_release") or "unknown") == rel]
    counts = collections.Counter(classify(r) for r in cur)
    other = collections.Counter(i for r in cur if classify(r) == "UNRECORDED_OTHER"
                                for i in unrecorded(r))
    raised = [(r.get("strategy_id"), classify(r), str(r.get("reason") or "")[:160],
               "; ".join(f"{k}: {str(v)[-120:]}" for k, v in (r.get("errors") or {}).items()
                         if k in TODAY_ARMS))
              for r in cur if classify(r) in ACTIONABLE]
    history = sorted({r.get("today_release") or "unknown" for r in rows} - {rel})
    return {"release": rel, "replays": len(cur), "counts": dict(counts),
            "other_unrecorded": dict(other), "raised": raised, "history": history,
            "last_on": newest.get("on"),
            "values_reproduced": sum(bool(r.get("reproduces_values")) for r in cur)}


def detail_of(m: Mapping) -> Tuple[str, str]:
    c = m["counts"]
    tail = (f" || release {m['release']}: {m['replays']} replay(s), last {m['last_on']}; "
            f"agree {c.get('REPRODUCES', 0)}; values reproduced {m['values_reproduced']}; "
            f"{c.get('PRE_CL1269', 0)} written before CL-1269 (no reservation recorded: "
            f"the values cannot reproduce, not a judge fault); unrecorded other "
            f"{c.get('UNRECORDED_OTHER', 0)} {m['other_unrecorded'] or ''}; "
            f"DATA {c.get('DATA', 0)}; INPUT {c.get('INPUT', 0)}; "
            f"recorded code could not be run {c.get('UNREPLAYABLE', 0)}"
            + (f"; earlier releases, not graded: {', '.join(m['history'])}" if m["history"] else ""))
    if m["raised"]:
        return "AMBER", ("a replay on the current release moved a verdict or failed on today's code: "
                         + " | ".join(f"{sid} {k}: {why}" + (f" [{err}]" if err else "")
                                      for sid, k, why, err in m["raised"]) + tail)
    return "GREEN", "no replay on the current release flips a verdict or fails on today's code" + tail


def _receipt(run_on, outcome, detail, shadow) -> CheckReceipt:
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW - not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    note = RECORD_REL.replace(os.sep, "/") + " replay rows (written by research/replay_record.py)"
    return CheckReceipt(run_on=run_on, checker="CORRECT", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note + ("; shadow" if shadow else ""),
                        detail=detail)


def replay_reading_receipt(run_on: str, root: str = ".", shadow: bool = False) -> CheckReceipt:
    """The nightly's receipt. `run_on` only dates it (S8)."""
    from adaptive_apex.governance import jsonl_rows as JR
    path = os.path.join(root, RECORD_REL)
    rel = RECORD_REL.replace(os.sep, "/")
    if not os.path.isfile(path):
        return _receipt(run_on, "SKIPPED", f"UNMEASURED - waiting on: {rel} (absent: no release "
                                           "running scripts/replay_nightly.py has written it)", shadow)
    got = JR.read_rows(path)
    m = judge(got.rows)
    if m is None:
        return _receipt(run_on, "SKIPPED", f"UNMEASURED - waiting on: a replay row in {rel} "
                                           "(only job rows so far)", shadow)
    outcome, detail = detail_of(m)
    if got.unreadable:
        detail += f"; unreadable pieces named: {got.describe()}"
    return _receipt(run_on, outcome, detail, shadow)
