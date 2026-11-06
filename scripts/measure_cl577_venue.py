"""The venue comparison a range family owes on its own names (addenda 1083, 1085), for `nr7_close`.

    py -3.14 scripts/measure_cl577_venue.py --out artifacts/<folder>/venue_nr7_close.json

Entry days decided on our range reader against the same arithmetic on the venue's own bars, as days that differ
over the venue's entry days: the form of R-CL473's cutoff measurement, read against the precedent's bar (worst
admitted family 14.2%, the refused range rule 35.4%).

  * crypto: Kraken's public daily OHLC (the last 720 candles, the newest dropped as forming), against the rule's
    own read of the Binance day. A GET of public data, no key.
  * equities: IBKR's regular-hours daily bars as saved on 2026-11-06 in the range-input folder under `artifacts/`,
    no login. Each side on its own scale: the rule's reader carries the raw bar to the adjusted close, and a range
    compared with a range on one bar's scale is unmoved by that.

Reads no return. Not a decision path.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

KRAKEN_BASE = {"BTC": "XBT"}
CRYPTO = 20          # the first names of the universe's crypto list, the estate's own order
PRECEDENT = {"worst_admitted": 0.142, "refused_range_rule": 0.354}
IBKR_DIR = os.path.join(REPO, "artifacts", "range_input_equities_2026-11-06", "ibkr_raw")
EQUITY = ("SPY", "AAPL", "MSFT", "AMD", "JPM", "XOM", "KO", "CHRW", "SONY", "UL", "AZN")
#: The window the broker comparison read in addendum 1085.
EQUITY_CUT = "2025-02-01"


def entries(bars, dates, *, n=7, cut=""):
    """The rule's entry condition on (o, h, l, c) by date. A date with no bar, or a window with one, is no entry."""
    out = set()
    for i in range(n, len(dates)):
        d = dates[i]
        if d < cut or d not in bars or dates[i - 1] not in bars:
            continue
        o, h, l, c = bars[d]
        if not c > bars[dates[i - 1]][3]:
            continue
        span = h - l
        ok = True
        for j in range(i - n + 1, i):
            other = bars.get(dates[j])
            if other is None or other[1] - other[2] <= span:
                ok = False
                break
        if ok:
            out.add(d)
    return out


def our_bars(sym, interval="1d"):
    """{date: (o, h, l, c)} through the ruled reader, on the series' own closes."""
    import scripts.run_rule_bench as b
    from adaptive_apex.series import range_input as ri
    s = b.read_rows(sym, interval)
    p = {"symbol": sym, "interval": interval}
    out = {}
    for i, (d, c) in enumerate(s):
        got = ri.bar_range(s, i, p)
        if got is not None:
            out[d[:10]] = (got.open, got.high, got.low, c)
    return out


def kraken_daily(base):
    pair = KRAKEN_BASE.get(base, base) + "USD"
    url = f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=1440"
    req = urllib.request.Request(url, headers={"User-Agent": "apex-research-readonly"})
    with urllib.request.urlopen(req, timeout=60) as r:
        doc = json.loads(r.read())
    if doc.get("error"):
        raise RuntimeError(str(doc["error"]))
    rows = [v for k, v in doc["result"].items() if k != "last"][0]
    out = {}
    for t, o, h, l, c, *_ in rows[:-1]:
        d = dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%Y-%m-%d")
        out[d] = (float(o), float(h), float(l), float(c))
    return out


def ibkr_daily(name):
    with open(os.path.join(IBKR_DIR, f"ibkr_{name}_1d.json"), encoding="utf-8") as fh:
        doc = json.load(fh)
    return {dt.datetime.fromtimestamp(b["t"] / 1000, dt.timezone.utc).strftime("%Y-%m-%d"):
            (b["o"], b["h"], b["l"], b["c"]) for b in doc.get("data", [])}


def compare(ours, venue, cut=""):
    dates = sorted(set(ours) & set(venue))
    a, b = entries(venue, dates, cut=cut), entries(ours, dates, cut=cut)
    return {"days": len(dates), "first": dates[0] if dates else None, "last": dates[-1] if dates else None,
            "venue_entries": len(a), "our_entries": len(b), "differ": len(a ^ b)}


def pooled(rows):
    differ = sum(r["differ"] for r in rows.values() if "differ" in r)
    base = sum(r["venue_entries"] for r in rows.values() if "differ" in r)
    return {"differ": differ, "venue_entries": base, "share": round(differ / base, 4) if base else None}


def universe_crypto():
    import yaml
    with open(os.path.join(REPO, "config", "instrument_universe.yaml"), encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    return [x["symbol"] for x in doc["crypto"]][:CRYPTO]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    crypto, equity = {}, {}
    for sym in universe_crypto():
        base = sym.split("-")[0]
        try:
            crypto[sym] = compare(our_bars(sym), kraken_daily(base))
        except Exception as exc:                        # noqa: BLE001
            crypto[sym] = {"not_compared": f"{type(exc).__name__}: {str(exc)[:100]}"}
        print(sym, crypto[sym], flush=True)
        time.sleep(1.5)
    for name in EQUITY:
        equity[name] = compare(our_bars(f"{name}.US"), ibkr_daily(name), cut=EQUITY_CUT)
        print(name, equity[name], flush=True)
    res = {"rule": "nr7_close", "precedent": PRECEDENT, "crypto": crypto, "crypto_pooled": pooled(crypto),
           "equity": equity, "equity_pooled": pooled(equity)}
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(res, indent=1, sort_keys=True), os.path.join(REPO, a.out))
    print("CRYPTO", res["crypto_pooled"], "EQUITY", res["equity_pooled"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
