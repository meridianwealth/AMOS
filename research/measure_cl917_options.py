r"""CL-917, step 1: each candidate option broken ALONE on our stores. READ ONLY
over the live tree's frozen cache; with --probe it also asks the price vendor
(reads only). It writes only --out.

    py -3.14 research/measure_cl917_options.py --out artifacts/cl917_reused_tickers/options_run1.json [--probe]

The options (research/R-CL917-reused-symbols.md, Step 1):
  A  GAP BY RULE     a cached series that begins after its ticker's last removal is a vendor gap
  B  DELISTED CODE   ask the vendor for the departed company's own bars under its delisted code
  C  CUT AT REMOVAL  every departed name's series ends at its removal day
  D  LABEL ONLY      the companion counts the reused symbols in its roster; figures unchanged

What each measurement is for:
  A.1  how many departed names' series the rule CANNOT see: a series that starts before the
       removal and has a hole of more than HOLE_DAYS calendar days after it (a symbol reused
       inside one file).
  A.2  what the rule costs: the roster members named as gaps, per window start.
  B.1  (--probe) does the vendor serve `<TICKER>_old` for the reused set, and do those bars end
       by the removal day?
  C.1  F199's own measurement with every departed series cut at its removal: how many more
       names take the delisting haircut, and how far PIT and NOW minus PIT move.
  D.1  how many roster members on LATER window starts (2019 to 2026) are reused symbols with
       enough bars to be averaged: the size of what a label would only describe.
"""
from __future__ import annotations

import argparse
import bisect
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "research"))
sys.path.insert(0, str(HERE))

import measure_f199_cl58_survivorship as F  # noqa: E402

HOLE_DAYS = 30      # the producer's own alive window (aux_feeds.ALIVE_WITHIN_DAYS), not a new number
LATER_STARTS = ("2019-01-02", "2020-01-02", "2021-01-04", "2022-01-03", "2023-01-03",
                "2024-01-02", "2025-01-02", "2026-01-02")


def removal_table(m):
    removed, added = {}, {}
    for c in m._changes:
        if c.removed:
            removed.setdefault(c.removed, []).append(c.effective)
        if c.added:
            added.setdefault(c.added, []).append(c.effective)
    out = {}
    for t, days in removed.items():
        last = max(days)
        if t in m._current or any(d > last for d in added.get(t, ())):
            continue
        out[t] = last
    return out


def days_between(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def all_series():
    """Every cached series, including those too short for F199's loader."""
    sys.path.insert(0, str(F.LIVE / "scripts"))
    import rebuild_breadth_pit as rb
    return {s: sorted((d, float(v)) for d, v in px.items() if v is not None and float(v) > 0)
            for s, px in rb.load_prices().items()}


def headline(res):
    d = f"S1|{F.DECISION_DELTA}"
    return {f: {k: float(r[k]) for k in ("PIT", "NOW", "NOW_minus_PIT", "ALIVE_minus_PIT")}
            | {"H1": r["H1"]} for f, r in res[d]["families"].items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()
    series_by, m = F.load()
    every = all_series()
    gone = removal_table(m)
    reused = {t for t, last in gone.items() if t in every and every[t][0][0] > last}
    out = {"departed_not_member_again": len(gone), "reused_by_rule": sorted(reused),
           "hole_days": HOLE_DAYS}

    # A.1: what the rule cannot see
    holes = {}
    for t, last in gone.items():
        ser = every.get(t)
        if not ser or t in reused or ser[0][0] > last:
            continue
        days = [d for d, _ in ser]
        i = bisect.bisect_right(days, last)
        prev = days[i - 1] if i else None
        for d in days[i:]:
            if prev is not None and days_between(prev, d) > HOLE_DAYS:
                holes[t] = {"removed": last, "hole_from": prev, "hole_to": d,
                            "bars_after": len(days) - days.index(d)}
                break
            prev = d
    out["A1_reused_inside_one_file"] = holes

    # A.2 and D.1: roster members that are reused symbols, per window start
    per_start = {}
    for t0 in F.TS + LATER_STARTS:
        roster = m.members_on(t0)
        in_roster = sorted(s for s in roster if s in reused)
        averaged = [s for s in in_roster if s in series_by]
        per_start[t0] = {"roster": len(roster), "reused_in_roster": in_roster,
                         "of_which_long_enough_to_load": averaged}
    out["A2_D1_reused_in_roster_by_start"] = per_start

    # C.1: F199 with every departed series cut at its removal day
    base = F.measure(series_by, m)
    res_base = F.analyse(base)
    cut = {}
    for s, ser in series_by.items():
        if s in gone:
            kept = [x for x in ser if x[0] <= gone[s]]
            if len(kept) > F.WARM + 2:
                cut[s] = kept
        else:
            cut[s] = ser
    cutm = F.measure(cut, m)
    res_cut = F.analyse(cutm)
    hb, hc = headline(res_base), headline(res_cut)
    out["C1_cut_at_removal"] = {
        "departed_in_pit_as_measured": {t: sum(base[t]["rec"][s]["departed"] for s in base[t]["pit"])
                                        for t in F.TS},
        "departed_in_pit_cut": {t: sum(cutm[t]["rec"][s]["departed"] for s in cutm[t]["pit"])
                                for t in F.TS},
        "pit_names_as_measured": {t: len(base[t]["pit"]) for t in F.TS},
        "pit_names_cut": {t: len(cutm[t]["pit"]) for t in F.TS},
        "AS_MEASURED": hb, "CUT": hc,
        "moves": {f: {"PIT": hc[f]["PIT"] - hb[f]["PIT"],
                      "NOW_minus_PIT": hc[f]["NOW_minus_PIT"] - hb[f]["NOW_minus_PIT"],
                      "H1": f"{hb[f]['H1']} -> {hc[f]['H1']}"} for f in hb}}

    # B.1: the vendor's delisted code
    if a.probe:
        from adaptive_apex.data_vendors import aux_feeds as AF
        ad = AF._eodhd()
        probe = {}
        for t in sorted(reused):
            row = {"removed": gone[t]}
            for code in (f"{t}_old",):
                try:
                    bars = ad.fetch_ohlcv(code, date(2010, 1, 1), date(2026, 11, 19),
                                          expect_delisting=True)
                    row[code] = ({"bars": len(bars), "first": bars[0].date.isoformat(),
                                  "last": bars[-1].date.isoformat(),
                                  "ends_by_removal": days_between(gone[t], bars[-1].date.isoformat())
                                  <= HOLE_DAYS} if bars else {"bars": 0})
                except Exception as exc:                # noqa: BLE001
                    row[code] = {"error": f"{type(exc).__name__}: {str(exc)[:60]}"}
            probe[t] = row
        out["B1_vendor_delisted_code"] = probe

    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, default=float), a.out)
    print("departed", len(gone), "reused by rule", len(reused), "A1 holes", len(holes), sorted(holes))
    for t0, r in per_start.items():
        print(t0, "reused in roster", len(r["reused_in_roster"]), "loadable",
              len(r["of_which_long_enough_to_load"]), r["reused_in_roster"])
    c = out["C1_cut_at_removal"]
    print("C1 departed in PIT", c["departed_in_pit_as_measured"], "->", c["departed_in_pit_cut"])
    for f, r in c["moves"].items():
        print(f"C1 {f:18s} PIT {r['PIT']:+.4f} NOW-PIT {r['NOW_minus_PIT']:+.4f} H1 {r['H1']}")
    if a.probe:
        served = {t: r for t, r in out["B1_vendor_delisted_code"].items()
                  if r.get(f"{t}_old", {}).get("bars")}
        print("B1 served under _old:", len(served), "of", len(reused),
              "ending by removal:", sum(1 for t, r in served.items() if r[f"{t}_old"]["ends_by_removal"]))
        for t, r in sorted(out["B1_vendor_delisted_code"].items())[:40]:
            print("B1", t, r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
