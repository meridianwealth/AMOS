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

F235 / CL-869 (2026-11-20): that file is a hand-run RECEIPT and decides
nothing. Every decision reader derives the same record from the journal at
read time through `runtime/execution_delay.reading`, which this script also
calls, so the printed reading and the readers' reading are one computation.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.runtime import execution_delay as ed      # noqa: E402
from adaptive_apex.runtime import order_event_log as oel     # noqa: E402

PROBES = ed.PROBES


def probe_venue_legs(repo: str = REPO) -> list:
    """The venue side only: `execution_delay.venue_side_probes` (one owner)."""
    return ed.venue_side_probes(repo)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True, help="YYYY-MM-DD (UTC); the reading's day")
    ap.add_argument("--journal", default=os.path.join(REPO, oel.DEFAULT_PATH))
    ap.add_argument("--window-days", type=float, default=ed.WINDOW_DAYS)
    ap.add_argument("--out", default=os.path.join(REPO, "data", "live", "execution_delay.json"))
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    rep = ed.reading(os.path.join(REPO, "data", "live"), as_of=a.as_of,
                     window_days=a.window_days, journal=a.journal)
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
