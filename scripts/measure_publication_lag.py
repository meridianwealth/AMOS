"""Measure a bar source's PUBLICATION LAG: when each CLOSED bar first appears.

    py -3.14 scripts/measure_publication_lag.py --source kraken_ohlc --minutes 40 --out PATH

F131 / CL-521, R-CL521-1 (ii): a bar module is due at its bar close plus the
MEASURED publication lag of its source. This polls one source every
`--every` seconds and records each poll's CLOSED bars as a
`publication_lag.Sighting` (the in-progress last candle dropped: Kraken
returns it last, the CL-83 shape), then summarises through the shipped
`publication_lag.summarise`. Read-only, public endpoints, no key.

Sources: `kraken_ohlc` (Kraken REST OHLC, XBTUSD, 1-minute bars). EODHD's
intraday is not polled here: prod-8a's probe (C:/t/br/lag_probe.jsonl,
2026-11-04/05) already shows it is published once a day, hours after the
bar; the research note section 2 carries it.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.runtime import publication_lag as pl  # noqa: E402

UTC = _dt.timezone.utc
KRAKEN = "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1"


def poll_kraken(now: _dt.datetime) -> pl.Sighting:
    req = urllib.request.Request(KRAKEN, headers={"User-Agent": "amos-lag-probe"})
    with urllib.request.urlopen(req, timeout=10) as r:
        body = json.loads(r.read().decode())
    rows = next(v for k, v in body["result"].items() if k != "last")
    # each row: [time (bar START, s), o, h, l, c, vwap, volume, count]; the
    # last row is the candle still forming, so it is not a closed bar
    closes = tuple(_dt.datetime.fromtimestamp(int(x[0]) + 60, UTC) for x in rows[:-1])
    return pl.Sighting("kraken_ohlc", "XBTUSD", "1m", now, closes[-30:])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="kraken_ohlc", choices=["kraken_ohlc"])
    ap.add_argument("--minutes", type=float, default=40.0)
    ap.add_argument("--every", type=float, default=2.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sightings, errors = [], []
    end = time.time() + a.minutes * 60
    while time.time() < end:
        now = _dt.datetime.now(UTC)      # a measurement script, not a decision path
        try:
            sightings.append(poll_kraken(now))
        except Exception as e:           # recorded, never silent
            errors.append({"at": now.isoformat(), "error": repr(e)[:200]})
        time.sleep(a.every)
    summ = pl.summarise(sightings)
    lags = pl.observed_lags(sightings)
    out = {"source": a.source, "polls": len(sightings), "errors": errors,
           "every_s": a.every, "minutes": a.minutes,
           "first_poll": sightings[0].polled_at.isoformat() if sightings else None,
           "last_poll": sightings[-1].polled_at.isoformat() if sightings else None,
           "observed_lags_s": lags.get(a.source, []),
           "summary": {k: v.as_dict() for k, v in summ.items()}}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1) + "\n", a.out)
    print(json.dumps(out["summary"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
