"""R-CL1293-1 step 1: each J8 reading broken alone on the live cache.

Read-only on the live cache: every kept-on-_ohlcv stem is copied once
(scripts/mc_cl279_money_path_source._StemSnapshots, CL-631) and every option
is judged on that one copy. Plants alter the READER's output in memory only.

    py -3.14 research/cl1293/measure_options.py > research/cl1293/options_run1.json
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

import scripts.measure_cl279_before_after as ba                      # noqa: E402
import scripts.mc_cl279_money_path_source as g                       # noqa: E402
from adaptive_apex.series import adjusted_source as asrc            # noqa: E402
from adaptive_apex.series import vendor_non_trading as vnt          # noqa: E402

LIVE = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache")
NAMED = {"LRLCY_US", "SGLN_LSE"}


def o3_reasons(old, res, snap, stem):
    """The proposed J8: old == new except exactly the recorded drops, each
    re-derived from the snapshot's bytes without vendor_non_trading."""
    reasons = []
    ohlcv = pathlib.Path(snap) / f"{stem}_ohlcv.csv"
    vol = {}
    with ohlcv.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            vol[r["date"][:10]] = r.get("volume")
    sib_dates = set()
    for suffix in asrc.CANDIDATE_SUFFIXES:
        if suffix == "_ohlcv.csv":
            continue
        f = pathlib.Path(snap) / f"{stem}{suffix}"
        if f.is_file():
            with f.open(encoding="utf-8") as fh:
                sib_dates = {r["date"][:10] for r in csv.DictReader(fh)}
            if sib_dates:
                break
    olds = dict(old)
    rec = {d["date"]: d for d in ((res.non_trading or {}).get("dropped") or [])}
    new = dict(res.rows)
    for d, v in old:
        if d in rec:
            x = rec[d]
            try:
                zero = float(vol.get(d)) == 0.0
            except (TypeError, ValueError):
                zero = False
            if not zero:
                reasons.append(("drop_not_zero_volume", d))
            if d in sib_dates or not sib_dates or not (min(sib_dates) <= d <= max(sib_dates)):
                reasons.append(("drop_not_absent_from_sibling", d))
            if x.get("original") != v:
                reasons.append(("drop_original_differs", d))
            if d in new:
                reasons.append(("drop_still_served", d))
        elif new.get(d) != v:
            reasons.append(("unrecorded_change", d))
    for d in set(rec) - set(olds):
        reasons.append(("drop_of_absent_bar", d))
    for d in set(new) - set(olds):
        reasons.append(("bar_added", d))
    if [r for r in res.rows] != sorted(res.rows):
        reasons.append(("unsorted", ""))
    return reasons


def plant(res, kind, snap, stem):
    rows = list(res.rows)
    nt = dict(res.non_trading or {})
    if kind == "traded_day_dropped":         # a drop of a bar that traded, recorded
        vols = vnt.read_volumes(pathlib.Path(snap) / f"{stem}_ohlcv.csv")
        for i, (d, v) in enumerate(rows):
            if vols.get(d, 0.0) > 0.0:
                del rows[i]
                nt = {**nt, "state": vnt.DROPPED,
                      "dropped": list(nt.get("dropped", [])) + [{"date": d, "original": v, "volume": 0.0}]}
                break
    elif kind == "silent_gap":                 # a bar missing with no record
        if len(rows) > 2:
            del rows[len(rows) // 2]
    elif kind == "value_moved":
        if rows:
            d, v = rows[-1]
            rows[-1] = (d, v * 1.001)
    return res._replace(rows=rows, non_trading=nt) if hasattr(res, "_replace") else \
        type(res)(**{**res.__dict__, "rows": rows, "non_trading": nt})


def main():
    kept = ba.census(LIVE)["kept_on_ohlcv"]
    snaps = g._StemSnapshots(LIVE)
    out = {"kept": len(kept), "options": {k: [] for k in ("O0", "O1", "O2", "O3")},
           "dropped_state": {}, "plants": {}}
    plants = ("traded_day_dropped", "silent_gap", "value_moved")
    caught = {p: {"O0": 0, "O1": 0, "O2": 0, "O3": 0, "n": 0} for p in plants}
    for k in kept:
        stem = k["stem"]
        snap, _files = snaps.of(stem)
        res = asrc.resolve(stem, snap)
        if res.chosen is None or res.chosen.suffix != "_ohlcv.csv":
            continue
        sym = asrc.symbol_from_stem(stem)
        old = ba.old_load_adjusted_series(sym, snap)
        if res.non_trading and res.non_trading.get("state") == vnt.DROPPED:
            out["dropped_state"][stem] = len(res.non_trading["dropped"])

        def judge(r):
            sib = next((c for c in asrc.candidates(stem, snap)
                        if c.suffix != "_ohlcv.csv" and c.bars > 0), None)
            sib_dates = [d for d, _ in asrc._rows(pathlib.Path(sib.path), sib.column)] if sib else None
            redo, _ = vnt.drop(old, vnt.read_volumes(pathlib.Path(snap) / f"{stem}_ohlcv.csv"), sib_dates)
            return {"O0": not g._same(old, r.rows),
                    "O1": stem not in NAMED and not g._same(old, r.rows),
                    "O2": not g._same(redo, r.rows),
                    "O3": bool(o3_reasons(old, r, snap, stem))}
        for opt, bad in judge(res).items():
            if bad:
                out["options"][opt].append(stem)
        for p in plants:
            pr = plant(res, p, snap, stem)
            if pr.rows == res.rows and pr.non_trading == res.non_trading:
                continue
            caught[p]["n"] += 1
            for opt, bad in judge(pr).items():
                caught[p][opt] += int(bad)
    snaps.close(keep=False)
    out["plants"] = caught
    out["options"] = {k: {"fails": len(v), "stems": v} for k, v in out["options"].items()}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
