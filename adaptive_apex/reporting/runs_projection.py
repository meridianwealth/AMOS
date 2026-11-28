"""The run store, READ — what the emitter carries as `runs` (CR-031).

Split out of runtime/command_executor.py on 2026-09-19, the same day it
was built, for a reason the loop-stage derivation found: the emitter
imported the executor for its projection, and the executor's runner table
names four scripts as strings, which the closure walker (rightly) follows
as subprocess reach — so the TESTER loop's derived closure suddenly
"ran" the daily screen, the data pull, the backtest sweep and the nightly,
and its observer read of the creation loop's progress store was
reclassified as learning (tests/test_health_loop_stages.py went RED). A
projection is observation; it lives under reporting/ (an OBSERVER prefix
to loop_stages) and reads STORES only: the event rows, the heartbeat, and
the declared map the executor WRITES as data/runs/command_map.json. The
emitter never imports the executor; the executor imports this.

Never invents: an absent store is a stated absence, an absent heartbeat
is 'not reporting', an absent map is an empty map with the reason.
`now` is threaded (staleness is a comparison; the caller owns the clock).
"""

from __future__ import annotations

import json
import os
from typing import Optional
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

RUNS_DIRNAME = "runs"
RUNS_BASENAME = "runs.jsonl"
HEARTBEAT_BASENAME = "executor_heartbeat.json"
MAP_BASENAME = "command_map.json"

#: The design's lifecycle, verbatim (#apex-spec.command_schema.lifecycle).
LIFECYCLE = ("requested", "authorised", "queued", "executing", "executed",
             "verified", "failed", "expired")
TERMINAL = ("executed", "verified", "failed", "expired")

#: A priori, UNRULED (charter research/R-C1-executor.md §rulings): the
#: loop's poll interval; the page reads the heartbeat as alive while
#: younger than this many intervals (the emitter's own 3x for daemons).
POLL_INTERVAL_S = 5
HEARTBEAT_STALE_MULT = 3


def runs_dir(root: str) -> str:
    return os.path.join(root, "data", RUNS_DIRNAME)


def runs_path(root: str) -> str:
    return os.path.join(runs_dir(root), RUNS_BASENAME)


def heartbeat_path(root: str) -> str:
    return os.path.join(runs_dir(root), HEARTBEAT_BASENAME)


def map_path(root: str) -> str:
    return os.path.join(runs_dir(root), MAP_BASENAME)


def read_rows(path: str):
    """All rows plus a torn flag. A line that does not parse is reported,
    never treated as a row (and never as an envelope)."""
    rows, torn = [], False
    try:
        with open(path, encoding="utf-8") as fh:
            lines = [l for l in fh.read().split("\n") if l != ""]
    except OSError:
        return [], False
    for line in _jsonl_rows.lines(lines):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            torn = True
    return rows, torn


def fold(rows: list) -> dict:
    """run_id -> the run's CURRENT picture: the latest state row's fields
    merged over every earlier row's (started_at from the executing row,
    rc from the terminal one). A function of the rows alone, ordered by
    `seq` — deterministic (MC invariant 6)."""
    out: dict = {}
    for r in sorted((r for r in rows if isinstance(r, dict)),
                    key=lambda r: (r.get("seq", 0))):
        rid = r.get("id")
        if not rid:
            continue
        cur = dict(out.get(rid) or {})
        for k, v in r.items():
            if v is not None:
                cur[k] = v
        cur["events"] = int(cur.get("events", 0)) + 1
        out[rid] = cur
    return out


def read_heartbeat(root: str) -> Optional[dict]:
    # F52 / CL-153: opened SHARING DELETE so the executor's replace never
    # collides with this read (a plain open() blocked it; measured)
    from adaptive_apex.runtime.durable_replace import open_shared
    try:
        with open_shared(heartbeat_path(root)) as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def read_map(root: str) -> Optional[dict]:
    from adaptive_apex.runtime.durable_replace import open_shared
    try:
        with open_shared(map_path(root)) as fh:
            m = json.load(fh)
        return m if isinstance(m, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def project(root: str, *, now: float, n: int = 8) -> dict:
    """What the emitter carries as `runs` (CR-031)."""
    path = runs_path(root)
    hb = read_heartbeat(root)
    if hb and isinstance(hb.get("epoch"), (int, float)):
        age = now - float(hb["epoch"])
        stale_after = HEARTBEAT_STALE_MULT * int(hb.get("interval_s")
                                                or POLL_INTERVAL_S)
        alive = age <= stale_after
        # FOUND 2026-09-19 (tests/test_l_metamorphic byte-identical): the
        # heartbeat store is rewritten every poll, and printing its stamp
        # made two builds seconds apart differ one time in three. The emit
        # carries the WINDOW, never the stamp: a function of the alive
        # window and the run store alone.
        # no pid on the emit: the daemon manager restarts the executor on
        # every source change (the scheduled `ensure`), and a pid is a
        # debugging fact the heartbeat file keeps, not a decision anyone
        # makes from the page — it churned the metamorphic build.
        executor = {"alive": alive,
                    "state": hb.get("state"), "run_id": hb.get("run_id"),
                    "note": (f"{hb.get('state')}"
                             + (f" · {hb.get('run_id')}" if hb.get("run_id") else "")
                             + (f" · alive (heartbeat within {stale_after}s)"
                                if alive else
                                f" · NOT REPORTING — heartbeat older than "
                                f"{stale_after}s"))}
    else:
        executor = {"alive": False, "state": None, "run_id": None,
                    "note": "not reporting — no executor heartbeat on disk "
                            "(scripts/loop_executor.py has not run)"}
    m = read_map(root)
    cmap = m if m is not None else {}
    if not os.path.exists(path):
        return {"store": "absent — no command has run through the executor "
                         "(MX-04)",
                "executor": executor, "count": 0, "recent": [], "map": cmap}
    rows, torn = read_rows(path)
    folded = fold(rows)
    recent = sorted(folded.values(), key=lambda r: -int(r.get("seq", 0)))[:n]
    keep = ("id", "cmd", "topic", "title", "input_id", "nonce", "state",
            "t", "detail", "dur_s", "rc", "artefact", "receipt", "sim",
            "started_at", "events", "args")   # args: C2, validated values only
    out = []
    for r in recent:
        o = {k: r.get(k) for k in keep}
        o["detail"] = str(o.get("detail") or "")[:300]
        o["sim"] = bool(o.get("sim"))
        o["state"] = str(o.get("state") or "")
        out.append(o)
    return {"store": "present" + (" — torn tail line, reported" if torn
                                  else ""),
            "executor": executor, "count": len(folded), "recent": out,
            "map": cmap}
