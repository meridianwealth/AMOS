"""Measure a bar source's PUBLICATION LAG: when each CLOSED bar first appears.

    py -3.14 scripts/measure_publication_lag.py --source kraken_ohlc --minutes 40 --out PATH

F131 / CL-521, R-CL521-1 (ii): a bar module is due at its bar close plus the
MEASURED publication lag of its source. This polls one source every
`--every` seconds and records each poll's CLOSED bars as a
`publication_lag.Sighting` (the in-progress last candle dropped: Kraken
returns it last, the CL-83 shape), then summarises through the shipped
`publication_lag.summarise`. Read-only, public endpoints, no key.

Sources: `kraken_ohlc` (Kraken REST OHLC, XBTUSD, 1-minute bars) and, since
F153 / CL-629 (R-CL629-1 (iii): IBKR's FX bars are measured on the first
logged-in gateway session), `ibkr_history` (the gateway's own
/iserver/marketdata/history, EURUSD 1-minute bars), both read through
`adaptive_apex/runtime/broker_bars.py`, the reader the live bar loop decides
on, so the lag measured is the lag of what is consumed. EODHD's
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
    # Our clock and Kraken's differ by about a second: on 2026-11-10 a bar
    # closing 11:50:00 came back finished at 11:49:59.15 by our clock, and the
    # reader rightly refused it. A row is counted closed only once its close
    # is at or before OUR poll instant; an early one is seen at the next poll,
    # which overstates the lag by at most the skew (the safe direction).
    closes = tuple(c for c in closes if c <= now)
    return pl.Sighting("kraken_ohlc", "XBTUSD", "1m", now, closes[-30:])


def poll_ibkr(now: _dt.datetime, base: str) -> pl.Sighting:
    import warnings
    import requests
    # the local gateway's self-signed certificate; quiet its warning without
    # importing an undeclared package (the environment census, F108)
    warnings.filterwarnings("ignore", message="Unverified HTTPS request")
    from adaptive_apex.runtime import broker_bars as bb
    s = requests.Session()
    s.verify = False                 # the local gateway's self-signed certificate

    def fetch(url, params):
        r = s.get(url, params=params, timeout=15)
        r.raise_for_status()
        return r.json()
    return bb.sighting(bb.ibkr_bars("EURUSD.FOREX", "1m", now, fetch, base=base))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="kraken_ohlc", choices=["kraken_ohlc", "ibkr_history"])
    ap.add_argument("--gateway", default="https://localhost:5000")
    ap.add_argument("--minutes", type=float, default=40.0)
    ap.add_argument("--every", type=float, default=2.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sightings, errors = [], []
    end = time.time() + a.minutes * 60
    while time.time() < end:
        now = _dt.datetime.now(UTC)      # a measurement script, not a decision path
        try:
            sightings.append(poll_kraken(now) if a.source == "kraken_ohlc"
                             else poll_ibkr(now, a.gateway))
        except Exception as e:           # recorded, never silent
            errors.append({"at": now.isoformat(), "error": repr(e)[:200]})
        time.sleep(a.every)
    # the raw sightings first, so a failed summary cannot lose the run
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps([{"polled_at": s.polled_at.isoformat(),
                              "closes": [c.isoformat() for c in s.closes]}
                             for s in sightings]) + "\n", a.out + ".raw.json")
    summ = pl.summarise(sightings)
    lags = pl.observed_lags(sightings)
    out = {"source": a.source, "polls": len(sightings), "errors": errors,
           "every_s": a.every, "minutes": a.minutes,
           "first_poll": sightings[0].polled_at.isoformat() if sightings else None,
           "last_poll": sightings[-1].polled_at.isoformat() if sightings else None,
           "observed_lags_s": lags.get(a.source, []),
           "summary": {k: v.as_dict() for k, v in summ.items()}}
    write_record(json.dumps(out, indent=1) + "\n", a.out)
    print(json.dumps(out["summary"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
