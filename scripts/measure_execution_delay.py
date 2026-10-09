"""How long the estate takes to trade, read from its own records (CL-197).

    python scripts/measure_execution_delay.py --as-of 2026-10-09 [--journal PATH]
           [--window-days 30] [--out PATH] [--no-write]

Reads the live order-event journal (`data/live/order_events.jsonl`) through
`runtime/execution_delay.py` and prints, per venue and leg, the bar-close-to-
fill delay, its distribution-free bounds, and what the ratified declared-
horizon rule (ledger addendum 665) reads from them. Also reads the venue's OWN
accept-to-fill stamps from the operator's Kraken probe records under
`data/tester/` — evidence about the VENUE's part of the delay only, never
about ours, and said so on the line.

`--as-of` is the end of that UTC day: it censors an order still open then. No
clock is read; the date is the caller's.

Writes `data/live/execution_delay.json` (the latest reading; the journal is
the record) unless `--no-write`.
"""
from __future__ import annotations

import argparse
import calendar
import json
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.runtime import execution_delay as ed      # noqa: E402
from adaptive_apex.runtime import order_event_log as oel     # noqa: E402

PROBES = ("data/tester/probe_sell_leg.json", "data/tester/probe2_sell_leg.json")


def probe_venue_legs(repo: str = REPO) -> list:
    """Kraken's own `opentm` (placed) and `closetm` (closed) for each probe
    order on record: the VENUE's accept-to-fill time. Our send time is on no
    record for these orders, so this is not our delay."""
    out = []
    for rel in PROBES:
        p = os.path.join(repo, rel)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as fh:
            doc = json.load(fh)
        for v in doc.values():
            if isinstance(v, dict) and "opentm" in v and "closetm" in v:
                out.append({"file": rel, "ordertype": (v.get("descr") or {}).get("ordertype"),
                            "accept_to_fill_s": round(float(v["closetm"]) - float(v["opentm"]), 6)})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True, help="YYYY-MM-DD (UTC); the reading's day")
    ap.add_argument("--journal", default=os.path.join(REPO, oel.DEFAULT_PATH))
    ap.add_argument("--window-days", type=float, default=ed.WINDOW_DAYS)
    ap.add_argument("--out", default=os.path.join(REPO, "data", "live", "execution_delay.json"))
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    as_of_s = calendar.timegm(time.strptime(a.as_of, "%Y-%m-%d")) + 86400.0
    read = oel.read(a.journal)
    rep = ed.report(read.rows, as_of_s=as_of_s, window_days=a.window_days)
    rep["as_of"] = a.as_of
    rep["journal"] = {"path": os.path.relpath(a.journal, REPO),
                      "exists": os.path.exists(a.journal), "rows": len(read.rows),
                      "torn_tail": read.torn_tail, "corrupt_lines": read.corrupt_lines}
    rep["venue_side_probes"] = probe_venue_legs()
    print(f"EXECUTION DELAY (as of {a.as_of}, window {a.window_days:g} d): "
          f"journal {'present' if rep['journal']['exists'] else 'ABSENT'}, "
          f"{rep['journal']['rows']} rows, {rep['n_legs']} orders")
    for key, s in rep["summaries"].items():
        print(f"  {key}: {s['n_filled']} filled, {s['n_censored']} censored, "
              f"median {s['median_s']}, p90 {s['p90_s']}, "
              f"p90 upper {s['p90_upper_s']}, median lower {s['median_lower_s']} -> {s['state']}")
    for venue, h in rep["horizon_rule"].items():
        print(f"  declared-horizon rule, {venue}: {h['verdict']} "
              f"(entry {h['legs']['ENTRY']}, exit {h['legs']['EXIT']})")
    for p in rep["venue_side_probes"]:
        print(f"  venue side only ({p['file']}, {p['ordertype']}): "
              f"Kraken accept-to-fill {p['accept_to_fill_s']} s")
    if not a.no_write:
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=1, sort_keys=True, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
