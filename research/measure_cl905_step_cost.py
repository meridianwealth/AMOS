r"""CL-905 — what one stepped decision of `intraday_momentum` costs, by COUNT.

    py -3.14 research/measure_cl905_step_cost.py --json artifacts/cl905_step_cost/run1.json

Reads nothing from the stores: the series are built here (15m bars on the clock, a crypto
venue's shape; symbol BTC-USD.CC, open_min 30, hold_min 60), because the question is the cost
of the memo under the stepping view, which depends on the number of bars and not on prices.

Two paths, each walked bar by bar through `stepping_view.StepView`:

  OLD   `intraday_session.roles_for(view)` then `.role.get(i)`: what `r_intraday_momentum`
        called until CL-905. Its memo is keyed on the prefix's length.
  NEW   `intraday_session.role_at(view, i)`: one decision.

Counted per length: whole-prefix role builds (`decision_roles` calls), close instants
computed, and stamps read off the series. Wall time is recorded as information only (the
machine runs other sessions); the counts are the measurement. The two paths' answers are
compared at every bar.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.research import intraday_session as isn  # noqa: E402
from adaptive_apex.research.stepping_view import StepView  # noqa: E402

SYMBOL, INTERVAL, OPEN_MIN, HOLD_MIN = "BTC-USD.CC", "15m", 30, 60
LENGTHS = (250, 500, 1000, 2000)
NEW_ONLY_LENGTHS = (4000, 8000, 16000)


class Counting(list):
    """A series that counts every bar read off it."""
    reads = 0

    def __getitem__(self, k):
        Counting.reads += 1
        return list.__getitem__(self, k)


def series(n):
    t0 = _dt.datetime(2026, 1, 5, 0, 0)
    return Counting(((t0 + _dt.timedelta(minutes=15 * k)).strftime("%Y-%m-%d %H:%M:%S"), 100.0 + k % 7)
                    for k in range(n))


def _counted(name, box):
    orig = getattr(isn, name)

    def f(*a, **k):
        box[name] = box.get(name, 0) + 1
        return orig(*a, **k)

    setattr(isn, name, f)
    return orig


def walk(s, path):
    box = {}
    restore = {n: _counted(n, box) for n in ("decision_roles", "close_instant")}
    isn._ROLES.clear()
    isn._STAMP_ROWS.clear()
    Counting.reads = 0
    out, t = [], time.perf_counter()
    try:
        for i in range(len(s)):
            v = StepView(s, i)
            if path == "old":
                roles = isn.roles_for(SYMBOL, INTERVAL, v, open_min=OPEN_MIN, hold_min=HOLD_MIN)
                r = roles.role.get(i)
                out.append((r, roles.entries[i] if r == isn.ENTRY else None))
            else:
                out.append(isn.role_at(SYMBOL, INTERVAL, v, i, open_min=OPEN_MIN, hold_min=HOLD_MIN))
    finally:
        for n, f in restore.items():
            setattr(isn, n, f)
    return out, {"bars": len(s), "prefix_role_builds": box.get("decision_roles", 0),
                 "close_instants_computed": box.get("close_instant", 0),
                 "stamps_read": Counting.reads, "seconds_information_only": round(time.perf_counter() - t, 3)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    rows, differ = [], 0
    for n in LENGTHS:
        s = series(n)
        old, co = walk(s, "old")
        new, cn = walk(s, "new")
        differ += sum(1 for x, y in zip(old, new) if x != y)
        rows.append({"old": co, "new": cn})
    for n in NEW_ONLY_LENGTHS:
        _new, cn = walk(series(n), "new")
        rows.append({"new": cn})
    per_bar = [r["new"]["stamps_read"] / r["new"]["bars"] for r in rows]
    res = {"what": "CL-905: cost of one stepped intraday decision, old memo path against role_at",
           "symbol": SYMBOL, "interval": INTERVAL, "open_min": OPEN_MIN, "hold_min": HOLD_MIN,
           "rows": rows, "answers_that_differ_between_the_paths": differ,
           "new_stamps_read_per_bar": [round(x, 2) for x in per_bar],
           "old_close_instants_per_bar_at_2000": rows[3]["old"]["close_instants_computed"] / 2000}
    text = json.dumps(res, indent=1, sort_keys=True)
    print(text)
    print(gate_report.write_record(text, Path(a.json)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
