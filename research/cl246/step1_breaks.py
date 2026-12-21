"""R-CL246-1 step 1: every week-anchor option broken ALONE on our store (F76 / CL-246, session A4, 2026-12-21).

Research only. Reads the live KC4 trial pool read-only (the store `tools/breadth.py admit` reads); prints JSON.

    py -3.14 research/cl246/step1_breaks.py

The options (research/R-CL246-1-week-anchor-four-steps.md section 1), each a rule for which looks a reading on
day `as_of` counts:
  O1  ISO Monday mark (shipped, ed6aa38e): looks dated before the Monday of as_of's week
  O2  Saturday mark (the trading week ends at Friday's close): looks dated before the last Saturday <= as_of
  O3  Sunday mark (the US calendar week): looks dated before the last Sunday <= as_of
  O4  no mark, read daily (the state before ed6aa38e): looks dated before as_of
  O5  a 7-day lag, read daily: looks dated before as_of - 6 days

Measured per option, over the store's own look dates:
  * latency: days from a look's date to the first reading day whose rule counts it, weighted by the store's looks
  * changes a week: how often the counted set changes from one reading day to the next, per 7 reading days,
    over every day of the store's span (1.0 means one answer a week; 7.0 means a new answer every day)
  * the weekday shape of the store (which day the looks fall on), and how many looks carry a p-value today
No clock: the reading days are the store's own dates. No randomness.
"""
from __future__ import annotations

import collections
import json
import pathlib
import statistics as st
import sys
from datetime import date, timedelta

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance.live_root import live_root           # noqa: E402
from adaptive_apex.research.breadth_admission import look_date      # noqa: E402


def mark(option: str, as_of: date) -> date:
    """The exclusive cut: looks dated strictly before it are counted by a reading on `as_of`."""
    if option == "O1":
        return as_of - timedelta(days=as_of.weekday())
    if option == "O2":
        return as_of - timedelta(days=(as_of.weekday() - 5) % 7)
    if option == "O3":
        return as_of - timedelta(days=(as_of.weekday() - 6) % 7)
    if option == "O4":
        return as_of
    if option == "O5":
        return as_of - timedelta(days=6)
    raise ValueError(option)


def latency(option: str, d: date) -> int:
    k = 0
    while not mark(option, d + timedelta(days=k)) > d:
        k += 1
    return k


def main() -> None:
    pool = live_root(REPO) / "data" / "trials" / "kc4_pool.jsonl"
    days, with_p, n = collections.Counter(), 0, 0
    for line in pool.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        tid = str(r.get("trial_id") or "")
        if not tid.startswith("SCREEN"):
            continue
        n += 1
        if r.get("p") is not None or r.get("p_value") is not None:
            with_p += 1
        ld = look_date(tid)
        if ld:
            days[date.fromisoformat(ld)] += 1
    out = {"store": str(pool), "screen_looks": n, "dated": sum(days.values()), "with_p": with_p,
           "first": min(days).isoformat(), "last": max(days).isoformat(),
           "by_weekday": {d: sum(c for x, c in days.items() if x.weekday() == i)
                          for i, d in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"))},
           "options": {}}
    span = [min(days) + timedelta(days=k) for k in range((max(days) - min(days)).days + 1)]
    for opt in ("O1", "O2", "O3", "O4", "O5"):
        lat = []
        for d, c in days.items():
            lat.extend([latency(opt, d)] * c)
        changes = sum(mark(opt, a) != mark(opt, b) for a, b in zip(span, span[1:]))
        out["options"][opt] = {"latency_mean_days": round(st.mean(lat), 3), "latency_median_days": st.median(lat),
                               "latency_max_days": max(lat),
                               "share_read_within_2_days": round(sum(x <= 2 for x in lat) / len(lat), 3),
                               "changes_per_week": round(7 * changes / (len(span) - 1), 3)}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
