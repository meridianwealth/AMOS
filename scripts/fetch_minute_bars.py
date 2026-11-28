"""Fetch 1-minute closes into the minute store, for pricing sub-hour fills.

CL-517 (F131). An ACT, run on demand: the creation loop never fetches minutes
itself, so the vendor's call budget is spent deliberately. Each window is
merged into `adaptive_apex/series/minute_bars.py`'s store; a window the store
does not cover makes the judge's fill fall back to the next close, named.

    py -3.14 scripts/fetch_minute_bars.py --symbol SPY.US --from 2026-10-01 \
        --to 2026-11-01 --fetched-on 2026-11-03

`--from` is inclusive and `--to` exclusive, both UTC days. Prints one JSON line
of counts per symbol. Writes nothing but the store.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--symbol", action="append", required=True)
    ap.add_argument("--from", dest="start", required=True)
    ap.add_argument("--to", dest="end", required=True)
    ap.add_argument("--fetched-on", required=True)
    a = ap.parse_args(argv)
    from adaptive_apex.series import minute_bars as mb
    utc = _dt.timezone.utc
    start = _dt.datetime.combine(_dt.date.fromisoformat(a.start), _dt.time(0), utc)
    end = _dt.datetime.combine(_dt.date.fromisoformat(a.end), _dt.time(0), utc)
    rc = 0
    for sym in a.symbol:
        try:
            got = mb.fetch_window(sym, start, end, fetched_on=a.fetched_on)
            got.update(symbol=sym, coverage=mb.coverage(mb.read(sym)))
        except Exception as exc:                        # noqa: BLE001
            got = {"symbol": sym, "error": f"{type(exc).__name__}: {str(exc)[:200]}"}
            rc = 1
        print(json.dumps(got, sort_keys=True))
    return rc


if __name__ == "__main__":
    sys.exit(main())
