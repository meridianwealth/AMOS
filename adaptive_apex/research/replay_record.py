"""F01 / CL-1294 component 6 — the NIGHTLY REPLAY of judged rows, and its
agreement rate over time (research/R-CL1294-testing-components-unreached.md
s4 (c), s5, s10 item 2, s12).

THE GAP (R3, named before the build). `scripts/replay_judged_row.py` (CL-827)
replays ONE judged row on the code that judged it and on today's code, and
attributes a disagreement to DATA, CODE, INPUT or nondeterminism. Nothing ran
it: a code change that silently moved verdicts was seen only when a person
thought to replay a row. And because nothing ran it, nothing noticed when it
stopped working: from F17 / CL-1625 (d7cd61107, 2026-12-23) every arm of every
replay raised AttributeError on every release on disk (measured 2026-12-24,
research/cl1294/replay/).

WHAT THIS DOES.
* `select(...)` picks the night's rows: judged rows carrying an inputs
  manifest (a row without one replays on RECONSTRUCTED inputs, which the
  script itself calls evidence, not proof), newest first, skipping every row
  already replayed against TODAY's release. So after an adopt the whole
  manifest book is walked again, `NIGHTLY_ROWS` a night, newest first, and on
  a night with nothing new the job replays nothing.
* `row_for(...)` is the record of one replay, compact: the ladder's cause,
  the verdict of each arm, whether today's code on today's inputs reaches the
  RECORDED verdict, whether the recorded code reproduces the door VALUES,
  each arm's error and its hermetic flag.
* `reading(rows)` is the declared reader: per release, how many replays,
  how many agree on the verdict, how many reproduce the values, the causes.
  A replay whose arms could not run is counted apart (`unreplayable`): it is
  the replay failing, never a verdict disagreeing (R4 (c): an absence of a
  measurement says nothing of its value).

RECORDED, NEVER GATING. `GATES` is False. No door, promotion, retirement or
verdict reads this record; a disagreement is a finding for a person, never a
verdict reversal (note s5's STOP line: that would be a new number in a
decision path).
"""
from __future__ import annotations

import collections
import json
import pathlib
from typing import Iterable, List, Mapping, Optional, Sequence

from adaptive_apex.governance import jsonl_rows as JR

#: recorded only: nothing reads this record to decide (note s5)
GATES = False

#: rows replayed a night. R1: CHOSEN A PRIORI (note s5): each replay is three
#: fenced processes, measured 2026-12-24 at 4 min 31 s and 4 min 33 s a row on
#: this machine (research/cl1294/replay/*.time), so 3 is about 14 minutes a
#: night. A cost bound on a record, outside every decision path; not a threshold.
NIGHTLY_ROWS = 3

#: the record, under the live root's data/loop_state
BASENAME = "replay_nightly.jsonl"

#: the judged-row stores the replay script reads (its own STORES)
STORES = ("data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl")

#: a cause the ladder gives when an arm could not run, or nothing compared
UNREPLAYED = frozenset({"UNREPLAYABLE"})


def manifest_rows(live_root) -> List[dict]:
    """Every judged row carrying an inputs manifest, in store order (the
    failures store, then the passes store), the LAST row per strategy id
    kept (the script replays `rows[-1]`)."""
    out: "collections.OrderedDict[str, dict]" = collections.OrderedDict()
    for rel in STORES:
        p = pathlib.Path(live_root) / rel
        if not p.is_file():
            continue
        with p.open(encoding="utf-8", errors="replace") as fh:
            for line in JR.lines(fh, str(p)):      # CL-672: a NUL run split off
                if '"inputs"' not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r.get("inputs"), dict) and r.get("strategy_id"):
                    out.pop(r["strategy_id"], None)
                    out[r["strategy_id"]] = r
    return list(out.values())


def replayed_on(record: Iterable[Mapping], today_release: str) -> set:
    """Strategy ids already replayed against `today_release` (any outcome:
    a row whose arms errored is not retried each night on the same code)."""
    return {r.get("strategy_id") for r in record
            if r.get("today_release") == today_release and r.get("strategy_id")}


def select(rows: Sequence[Mapping], record: Iterable[Mapping], today_release: str,
           n: int = NIGHTLY_ROWS) -> List[dict]:
    """The night's rows: newest `run_on` first (store order breaks a tie, the
    later first), none already replayed on `today_release`, at most `n`."""
    done = replayed_on(record, today_release)
    order = sorted(enumerate(rows), key=lambda ir: (str(ir[1].get("run_on") or ""), ir[0]),
                   reverse=True)
    return [dict(r) for _, r in order if r.get("strategy_id") not in done][:max(0, int(n))]


def _verdict(arm: Optional[Mapping]) -> Optional[str]:
    if not arm or "doors" not in arm:
        return None
    from adaptive_apex.research import judged_replay as jr
    return jr.verdict_of(jr.door_view(arm["doors"]))


def row_for(result: Mapping, *, on: str, today_release: Optional[str],
            seconds: Optional[float] = None) -> dict:
    """The record of one replay (`replay_judged_row.replay`'s result)."""
    att = result.get("attribution") or {}
    arms = result.get("arms") or {}
    recorded = att.get("recorded_g1")
    verdicts = {k: _verdict(v) for k, v in arms.items()}
    f = verdicts.get("F")
    cause = att.get("cause")
    return {
        "on": on, "strategy_id": result.get("strategy_id"),
        "recorded_release": (result.get("code") or {}).get("release_id"),
        "today_release": today_release,
        "cause": cause, "reason": att.get("reason"),
        "recorded_verdict": recorded, "arm_verdicts": verdicts,
        "verdict_agrees": (None if f is None or recorded is None else f == recorded),
        "reproduces_values": bool(att.get("reproduces_on_recorded_code")),
        "replayed": cause not in UNREPLAYED,
        "hermetic": {k: v.get("hermetic") for k, v in arms.items()},
        "errors": {k: str(v["error"])[-400:] for k, v in arms.items() if v.get("error")},
        "reconstructed": list(result.get("reconstructed") or []),
        # F01 / CL-1671: the manifest fields the row never recorded, as the ladder
        # read them; the health reading counts a non-reproduction on them apart
        "unrecorded_inputs": list(att.get("unrecorded_inputs") or []),
        "seconds": seconds, "gates": GATES,
    }


def read(path) -> List[dict]:
    p = pathlib.Path(path)
    if not p.is_file():
        return []
    out = []
    with p.open(encoding="utf-8", errors="replace") as fh:
        for line in JR.lines(fh, str(p)):          # CL-672: a NUL run split off
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def reading(record: Iterable[Mapping]) -> dict:
    """THE DECLARED READER: the agreement rate, per today's release, over the
    record's replay rows (job rows without a strategy id are skipped).
    `verdict_agreement` is agreed / compared, where compared counts only
    replays whose F arm and recorded verdict both exist; `unreplayable` is
    counted apart and never in the denominator. `gates` is False."""
    per = collections.OrderedDict()
    for r in record:
        if not r.get("strategy_id"):
            continue
        rel = r.get("today_release") or "unknown"
        s = per.setdefault(rel, {"replays": 0, "unreplayable": 0, "compared": 0,
                                 "agreed": 0, "values_reproduced": 0,
                                 "causes": collections.Counter(), "last_on": None})
        s["replays"] += 1
        s["causes"][r.get("cause")] += 1
        s["last_on"] = max(filter(None, (s["last_on"], r.get("on"))), default=None)
        if not r.get("replayed"):
            s["unreplayable"] += 1
        if r.get("verdict_agrees") is not None:
            s["compared"] += 1
            s["agreed"] += bool(r["verdict_agrees"])
        s["values_reproduced"] += bool(r.get("reproduces_values"))
    for s in per.values():
        s["verdict_agreement"] = (s["agreed"] / s["compared"]) if s["compared"] else None
        s["causes"] = dict(s["causes"])
    return {"per_release": dict(per), "gates": GATES}
