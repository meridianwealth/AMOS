"""How the close queue's told wait (F257 / CL-946, option O6) would have erred on the record. Read-only.

For every close submitted since --since, the estimate `close_queue.wait_figures` would have printed at its submit
(the record up to that row, its own row included) is set against what happened: the time to the row that ended it
(a verdict, or its last death), or CANCELED, or still open (censored at the record's last row). Prints the
ratio realised / estimated for the ended closes, by quartile, and the share within a factor of 2.

Writes nothing. Run: py -3.14 research/measure_cl946_wait_estimate.py [--since 2026-11-10] [--window 7] [--json]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.governance import close_queue as CQ  # noqa: E402


def backtest(rows, since: str, window: int):
    ends = dict(CQ._verdict_ends(rows))          # first end per job is the one fold keeps (re-runs are new ids)
    canceled = {r["id"] for r in rows if r.get("event") == "canceled"}
    last_t = max(r.get("t", "") for r in rows)
    out = []
    for i, r in enumerate(rows):
        if r.get("event") != "submitted" or r.get("t", "") < since:
            continue
        fig = CQ.wait_figures(rows[:i + 1], now_t=r["t"], job_id=r["id"], window_days=window)
        est_h = fig["estimate_days"] * 24 if fig["estimate_days"] is not None else None
        jid = r["id"]
        if jid in ends:
            fate, real_h = "ENDED", (CQ._epoch(ends[jid]) - CQ._epoch(r["t"])) / 3600
        elif jid in canceled:
            fate, real_h = "CANCELED", None
        else:
            fate, real_h = "OPEN", (CQ._epoch(last_t) - CQ._epoch(r["t"])) / 3600
        out.append({"id": jid, "t": r["t"], "est_h": est_h, "fate": fate, "real_h": real_h,
                    "ahead": fig["ahead"], "rate": fig["ended_per_day"]})
    return out, last_t


def summary(items):
    ended = [x for x in items if x["fate"] == "ENDED" and x["est_h"]]
    ratios = sorted(x["real_h"] / x["est_h"] for x in ended)
    q = statistics.quantiles(ratios, n=4) if len(ratios) >= 4 else None
    within2 = sum(1 for z in ratios if 0.5 <= z <= 2) / len(ratios) if ratios else None
    open_ = [x for x in items if x["fate"] == "OPEN" and x["est_h"]]
    open_over = sum(1 for x in open_ if x["real_h"] > x["est_h"])
    return {"submitted": len(items), "ended": len(ended),
            "canceled": sum(1 for x in items if x["fate"] == "CANCELED"),
            "open": len(open_), "no_estimate": sum(1 for x in items if x["est_h"] is None),
            "ratio_quartiles": q, "ratio_median": statistics.median(ratios) if ratios else None,
            "within_2x": within2, "open_already_past_estimate": open_over}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-11-10")
    ap.add_argument("--window", type=int, default=CQ.WAIT_WINDOW_DAYS)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    from adaptive_apex.governance.live_root import live_root
    p = Path(live_root()) / CQ.RECORD_REL
    rows = CQ.read(p)
    items, last_t = backtest(rows, a.since, a.window)
    s = summary(items)
    s.update({"rows": len(rows), "last_t": last_t, "window": a.window, "since": a.since})
    if a.json:
        print(json.dumps({"summary": s, "items": items}, indent=1))
    else:
        print(json.dumps(s, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
