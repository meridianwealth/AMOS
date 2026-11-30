"""F174-SWING-OVERLAY-SIZING / CL-695 -- station-1 re-verify and own measurement.

READ-ONLY over the live stores (nothing is written there). Re-measures the
CL-695 Evidence cell (paper capture of the instrument's rises and falls by the
long/flat S-BG timing strategies) and adds the statistics the research leg
says separate EDGE from an EXPOSURE CUT:

* per-day up-capture and down-capture (Henriksson-Merton's shape: a timer with
  skill captures more of up days than of down days; capture of both at the
  same rate is what a random exposure cut produces);
* time in market (the 'held' flag, last snapshot per bar date);
* the EXPOSURE-MATCHED benchmark: average exposure x the instrument's daily
  return, compounded -- what an exposure cut with no timing would have made;
* the core-plus-overlay forms w in {0.25, 0.5, 0.75}: daily return
  w*r_instrument + (1-w)*r_strategy (rebalanced daily, costs of the core
  ignored), shown so the linear identity is visible on our own numbers.

Usage:
    py -3.14 research/measure_f174_swing_overlay.py [--root LIVE_TREE] [--out JSON]

Inputs (named, R4 step 1): <root>/data/tester/t1_state.jsonl (paper equity,
one point per bar via forward_exposure.bar_path), <root>/data/tester/
telemetry.jsonl ('bucket_fields' rows: strategy -> instrument), and the
instrument's adjusted cached series via series/adjusted_source.resolve over
<root>/data/cache (the rule measure_strategy_metrics._source reads by).
No wall clock is read: the window is the store's own dates.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.testing.forward_exposure import bar_path  # noqa: E402
from adaptive_apex.series import adjusted_source  # noqa: E402

try:
    from adaptive_apex.data_vendors.market_data import research_symbol  # noqa: E402
except Exception:  # noqa: BLE001
    research_symbol = None

LIVE = pathlib.Path("C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
CORE_WEIGHTS = (0.25, 0.5, 0.75)   # chosen a priori: quartiles of the core share

#: Paper records excluded, each with its recorded reason (never silently).
#: S-BG-7900: its equity steps 0.958 -> 959.1 on 2026-10-10, the MXNZAR 1000x
#: re-scale (fault CL-308); MILESTONE_LEDGER.md line ~82628: "VOID under
#: addendum 665, its act owed there".
EXCLUDE = {"S-BG-7900": "VOID: MXNZAR 1000x re-scale in the paper equity (CL-308; addendum 665's owed void act)"}


def _symbol(inst: str) -> str:
    if research_symbol is not None:
        try:
            return research_symbol(inst)[0]
        except Exception:  # noqa: BLE001
            pass
    return inst


def load(root: pathlib.Path):
    state = [json.loads(l) for l in open(root / "data/tester/t1_state.jsonl",
                                         encoding="utf-8") if l.strip()]
    inst = {}
    with open(root / "data/tester/telemetry.jsonl", encoding="utf-8") as fh:
        for l in fh:
            if '"bucket_fields"' not in l:
                continue
            r = json.loads(l)
            inst[r["strategy_id"]] = r["instrument"]
    return state, inst


def held_by_date(state, sid):
    out = {}
    for r in state:
        if r["strategy_id"] != sid:
            continue
        for d, _ in (r.get("bar_equity") or [[r.get("last_date"), None]]):
            if d:
                out[d] = bool(r.get("held"))
    return out


def closes(root, instrument):
    sym = _symbol(instrument)
    safe = sym.replace("/", "-").replace(".", "_")
    src = adjusted_source.resolve(safe, root / "data" / "cache")
    return {str(d)[:10]: float(c) for d, c in src.rows}


def comp(rs):
    e = 1.0
    for r in rs:
        e *= 1.0 + r
    return e - 1.0


def measure_one(state, sid, instrument, root):
    path = bar_path(state, sid)
    if len(path) < 3:
        return {"strategy_id": sid, "skipped": "fewer than 3 bar points"}
    px = closes(root, instrument)
    dates = [d for d, _ in path if d in px]
    eq = dict(path)
    held = held_by_date(state, sid)
    rs, rb, ex = [], [], []
    for d0, d1 in zip(dates, dates[1:]):
        rs.append(eq[d1] / eq[d0] - 1.0)
        rb.append(px[d1] / px[d0] - 1.0)
        ex.append(1.0 if held.get(d0, False) else 0.0)
    if not rb:
        return {"strategy_id": sid, "skipped": "no aligned instrument closes"}
    up = [(s, b) for s, b in zip(rs, rb) if b > 0]
    dn = [(s, b) for s, b in zip(rs, rb) if b < 0]
    upc = sum(s for s, _ in up) / sum(b for _, b in up) if up else None
    dnc = sum(s for s, _ in dn) / sum(b for _, b in dn) if dn else None
    tim = sum(ex) / len(ex)
    out = {
        "strategy_id": sid, "instrument": instrument,
        "first": dates[0], "last": dates[-1], "n_days": len(rb),
        "strategy_ret": comp(rs), "instrument_ret": comp(rb),
        "time_in_market": tim,
        "exposure_matched_ret": comp([tim * b for b in rb]),
        "up_capture": upc, "down_capture": dnc,
        "capture_spread": (upc - dnc) if (upc is not None and dnc is not None) else None,
        "n_up": len(up), "n_down": len(dn),
    }
    for w in CORE_WEIGHTS:
        out[f"overlay_w{w}_ret"] = comp([w * b + (1 - w) * s for s, b in zip(rs, rb)])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(LIVE))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    root = pathlib.Path(a.root)
    state, inst = load(root)
    sids = sorted({r["strategy_id"] for r in state if r["strategy_id"].startswith("S-BG")})
    rows = []
    for sid in sids:
        if sid in EXCLUDE:
            rows.append({"strategy_id": sid, "skipped": EXCLUDE[sid]})
            continue
        try:
            rows.append(measure_one(state, sid, inst.get(sid, "?"), root))
        except Exception as exc:  # noqa: BLE001
            rows.append({"strategy_id": sid, "skipped": f"{type(exc).__name__}: {exc}"[:200]})
    ok = [r for r in rows if "skipped" not in r]
    rose = [r for r in ok if r["instrument_ret"] > 0]
    fell = [r for r in ok if r["instrument_ret"] < 0]
    mean = lambda xs: sum(xs) / len(xs) if xs else None  # noqa: E731
    summ = {
        "n_strategies": len(ok), "n_skipped": len(rows) - len(ok),
        "rose": {"n": len(rose), "strategy_mean": mean([r["strategy_ret"] for r in rose]),
                 "instrument_mean": mean([r["instrument_ret"] for r in rose])},
        "fell": {"n": len(fell), "strategy_mean": mean([r["strategy_ret"] for r in fell]),
                 "instrument_mean": mean([r["instrument_ret"] for r in fell])},
        "equal_weight": {k: mean([r[k] for r in ok]) for k in
                         ("strategy_ret", "instrument_ret", "exposure_matched_ret",
                          "time_in_market", "overlay_w0.5_ret")},
        "never_held": [r["strategy_id"] for r in ok if r["time_in_market"] == 0],
        "capture_spread_mean_held": mean([r["capture_spread"] for r in ok
                                          if r["capture_spread"] is not None and r["time_in_market"] > 0]),
        "capture_spread_by_strategy": {r["strategy_id"]: r["capture_spread"] for r in ok
                                       if r["time_in_market"] > 0},
        "capture_spread_positive_held": sum(1 for r in ok if r["time_in_market"] > 0 and (r["capture_spread"] or 0) > 0),
        "beats_exposure_matched_held": sum(1 for r in ok if r["time_in_market"] > 0 and r["strategy_ret"] > r["exposure_matched_ret"]),
    }
    for g in ("rose", "fell"):
        s = summ[g]
        if s["n"]:
            s["capture"] = s["strategy_mean"] / s["instrument_mean"]
    rec = {"root": str(root), "summary": summ, "rows": rows}
    txt = json.dumps(rec, indent=1, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(txt + "\n", a.out)
    print(json.dumps(summ, indent=1, sort_keys=True))
    for r in rows:
        if "skipped" in r:
            print(r["strategy_id"], "SKIPPED", r["skipped"])
        else:
            print(f"{r['strategy_id']:<11} {r['instrument']:<10} {r['first']}..{r['last']} n={r['n_days']:>3} "
                  f"S={r['strategy_ret']:+.3f} I={r['instrument_ret']:+.3f} TIM={r['time_in_market']:.2f} "
                  f"EM={r['exposure_matched_ret']:+.3f} up={r['up_capture'] if r['up_capture'] is None else round(r['up_capture'],2)} "
                  f"dn={r['down_capture'] if r['down_capture'] is None else round(r['down_capture'],2)} "
                  f"OV50={r['overlay_w0.5_ret']:+.3f}")


if __name__ == "__main__":
    main()
