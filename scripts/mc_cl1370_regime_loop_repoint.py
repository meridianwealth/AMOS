"""Replay proof for F11 / CL-1370's re-point of `scripts/regime_loop.py` onto
`regime_forecast.RegimePredictor` (RULED by Hussain, "yes", 2026-12-10).

THE CLAIM UNDER TEST. Every field the loop recorded at HEAD (`declared_regime`,
`information_set`, `labeller_version`, `as_of_bar`) reads byte-identical when
the call comes from the predictor instead of `filtered_labels` read by hand.

THE THREE LEGS.
  A  every FILTERED-2 row of the LIVE log whose window is reconstructable
     (`bar_source` eodhd-eod: the window is the seed series through
     `seed_last_bar`), HEAD's call and the predictor's call on that window,
     compared as JSON bytes; and each against what the row recorded.
  B  every FILTERED-2 kraken-live bar-roll row, on the seed series through
     its `as_of_bar` (the live Kraken bars are not recorded, so the vendor's
     close stands in for them: HEAD-vs-new is exact on that window; the
     record comparison is informational, never scored).
  C  every prefix of every series the loop labels, over its last PREFIX_BARS
     bars: HEAD-vs-new compared as bytes. This is the leg that reaches the
     windows the record never wrote.

THE SERIES. Read from a SNAPSHOT of the live cache's daily files copied into
`--snapshot` (never the live cache itself: the cache reader can finish a
pending publish, which is a write). The loader is the loop's own
(`regime_loop.seed_history` -> `regime_proposals.load_series`).

PREFIX_BARS = 400 is CHOSEN A PRIORI: more than a year of daily bars per
series, about 8,000 windows across the twenty series, at ~0.03 s a call.

Usage:
    py -3.14 scripts/mc_cl1370_regime_loop_repoint.py LIVE_LOG LIVE_CACHE SNAPSHOT_DIR OUT_JSON
"""
from __future__ import annotations

import json
import pathlib
import shutil
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

R24 = "F11 / CL-1370 regime_loop re-point: HEAD fields byte-identical through the predictor"
PREFIX_BARS = 400


def head_call(window):
    """HEAD 615f153e's call, its four lines verbatim."""
    from adaptive_apex.runtime import regime_estimator as re_
    labels = re_.filtered_labels(window)
    if not labels:
        return None
    last_ts = max(labels)
    state, info_set = labels[last_ts]
    return last_ts, state, info_set


def new_call(window):
    import scripts.regime_loop as rl
    c = rl.label_call(window)
    if c is None:
        return None
    return c.computed_at, c.state, c.detection.information_set


def fields(call) -> str:
    from adaptive_apex.runtime import regime_estimator as re_
    if call is None:
        return "NO-CALL"
    last_ts, state, info_set = call
    return json.dumps({"declared_regime": state, "information_set": info_set,
                       "labeller_version": re_.LABELLER_VERSION,
                       "as_of_bar": last_ts})


def snapshot_loader(snapshot: pathlib.Path):
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.research.regime_proposals import load_series

    def get_bars(spec, *, interval, fetched_on, **_kw):
        sym = spec["symbol"]
        path = snapshot / f"{sym.replace('/', '-').replace('.', '_')}_daily.csv"
        if not path.exists():
            raise FileNotFoundError(path)
        return md._split_adjusted(sym, md._read_cached(
            path, lambda rows: [(r["date"], float(r["value"])) for r in rows]))

    def loader(instruments, *, fetched_on, refresh=False):
        return load_series(instruments, fetched_on=fetched_on, get_bars=get_bars)
    return loader


def main(argv) -> int:
    log, cache, snap, out = (pathlib.Path(a) for a in argv[1:5])
    import scripts.regime_loop as rl
    snap.mkdir(parents=True, exist_ok=True)
    for sym in list(rl.PAIRS.values()) + [rl.DEFLATOR_SYMBOL]:
        from adaptive_apex.research.regime_proposals import vendor_symbol
        safe = vendor_symbol(sym).replace("/", "-").replace(".", "_")
        for suffix in ("_daily.csv", "_daily.provenance.json"):
            src = cache / f"{safe}{suffix}"
            if src.exists():
                shutil.copyfile(src, snap / src.name)
    hist = rl.seed_history("2026-12-10", loader=snapshot_loader(snap))

    res = {"R24": R24, "head": None, "legs": {}}
    rows = [json.loads(line) for line in log.open(encoding="utf-8")]
    rows = [r for r in rows if r.get("labeller_version") == "FILTERED-2" and "instrument" in r]

    def leg(name, items):
        n = same = rec_n = rec_same = absent = 0
        diffs = []
        for inst, cut, recorded in items:
            series = hist.get(inst)
            if not series:
                absent += 1
                continue
            window = [b for b in series if b["ts"] <= cut]
            h, w = fields(head_call(window)), fields(new_call(window))
            n += 1
            same += h == w
            if h != w and len(diffs) < 20:
                diffs.append({"instrument": inst, "cut": cut, "head": h, "new": w})
            if recorded is not None:
                rec_n += 1
                rec_same += w == recorded
        res["legs"][name] = {"windows": n, "identical": same, "series_absent": absent,
                             "diffs": diffs, "vs_record": rec_n, "vs_record_same": rec_same}

    def recorded(r):
        return json.dumps({k: r[k] for k in ("declared_regime", "information_set",
                                              "labeller_version", "as_of_bar")})

    leg("A_eod_first_poll", [(r["instrument"], r["seed_last_bar"], recorded(r))
                             for r in rows if r["bar_source"] == "eodhd-eod"])
    leg("B_live_bar_roll", [(r["instrument"], r["as_of_bar"], recorded(r))
                            for r in rows if r["bar_source"] == "kraken-live"])
    leg("C_every_prefix", [(inst, b["ts"], None) for inst, s in sorted(hist.items())
                           for b in s[-PREFIX_BARS:]])
    res["series"] = {k: [len(v), v[-1]["ts"]] for k, v in sorted(hist.items())}
    from adaptive_apex.governance.gate_report import write_record
    out = write_record(json.dumps(res, indent=1), out)
    for k, v in res["legs"].items():
        print(f"{k}: {v['identical']}/{v['windows']} identical; "
              f"vs record {v['vs_record_same']}/{v['vs_record']}; absent {v['series_absent']}")
    return 0 if all(v["identical"] == v["windows"] for v in res["legs"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
