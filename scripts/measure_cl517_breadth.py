"""CL-517 (F131) — addendum 533 R2's breadth conjunct for a 15m family.

`tools/breadth.py admit` measures a family on each reference series' DAILY
streams, where a 15m family has no exposure at all. This measures it where it
is hunted, on the same five reference instruments (`mc_family_collinearity.
CL18_STEMS`) and the same ruled functions: `breadth_admission.instrument_delta`
over the last `RULED_WINDOW` 15m bars of each series, the book being every
family the plan admits that is not scope-bound (the scope-bound F04 families
read daily feeds and are out of scope at 15m), each at its candidate, gross
(cost 0, as `tools/breadth.py` streams are). The verdict is `assess`'s.

    py -3.14 scripts/measure_cl517_breadth.py --fetched-on 2026-11-03

Reads returns for their CORRELATION only, as R2 requires; nothing is judged.
Writes `artifacts/cl517_intraday_2026-11-03/r2_breadth_intraday_momentum.json`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

OUT = os.path.join(REPO, "artifacts", "cl517_intraday_2026-11-03")
FAM = "intraday_momentum"


def measure(fetched_on: str) -> dict:
    import scripts.run_specifications as rs
    import scripts.mc_family_collinearity as mfc
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.research import breadth_admission as ba
    from adaptive_apex.research import family_scope as fs
    from adaptive_apex.research import theme_variants as tv
    from adaptive_apex.research import trial_registry as tr
    from scripts.loop_background import EFFECTS
    plan = tv.load(REPO)
    book = [f for _e, f in EFFECTS
            if f not in fs.F04_FAMILIES and plan.allowed(f).allowed]
    deltas, notes = [], {}
    for label, stem in sorted(mfc.CL18_STEMS.items()):
        sym = stem.replace("_", ".", 1) if stem.count("_") == 1 else stem
        try:
            s = md.get_bars({"symbol": sym}, interval="15m", fetched_on=fetched_on)
        except Exception as exc:                        # noqa: BLE001
            notes[label] = f"no 15m series: {type(exc).__name__}: {str(exc)[:120]}"
            continue
        s = s[-(ba.RULED_WINDOW + rs.WARMUP):]
        sc = fs.ScopeContext(root=REPO, pass_equities=(), aux={}, vix={}).decide(
            FAM, sym, "15m", fetched_on)
        if not sc.applies:
            notes[label] = f"out of scope: {sc.reason}"
            continue
        st = {}
        for f in book:
            try:
                st[f] = rs.single_returns({stem: s}, f, dict(rs.GRIDS[f][1]), 0.0)
            except Exception as exc:                    # noqa: BLE001
                notes[f"{label}/{f}"] = f"{type(exc).__name__}: {exc}"[:160]
        cand = {**rs.GRIDS[FAM][1], **dict(sc.params)}
        mine = rs.single_returns({stem: s}, FAM, cand, 0.0)
        try:
            deltas.append(ba.instrument_delta(label, st, FAM, mine))
        except ba.BreadthMisuse as exc:
            notes[label] = str(exc)
    looks = ba.family_looks(tr.read(os.path.join(REPO, "data", "trials", "kc4_pool.jsonl")), FAM)
    out = ba.assess(FAM, deltas, ba.screen_leg(looks, family=FAM)).as_dict()
    out["unmeasured_instruments"] = notes
    out["interval"] = "15m"
    out["book_at_15m"] = book
    out["fetched_on"] = fetched_on
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetched-on", required=True)
    a = ap.parse_args(argv)
    from adaptive_apex.governance import gate_report
    res = measure(a.fetched_on)
    path = os.path.join(OUT, f"r2_breadth_{FAM}.json")
    got = gate_report.write_record(json.dumps(res, indent=1, sort_keys=True), path)
    print(json.dumps({k: res.get(k) for k in ("state", "median_delta", "reason")}))
    print("record:", got)
    return 0


if __name__ == "__main__":
    sys.exit(main())
