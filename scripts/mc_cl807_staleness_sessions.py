r"""mc_cl807_staleness_sessions — is the staleness line right in SESSIONS at the judging day? (F103 / CL-807, L06.c)

Pre-registered in `research/R-CL807-cache-readers-and-staleness.md` section 11 (commit cb700c59) BEFORE this
script existed. Read-only over a tree's live stores: `data/cache/*.provenance.json` and the CSVs beside them,
`data/loop_state/bg_data_gate.json`, `data/loop_state/bg_progress.jsonl`. Writes one record through
`gate_report.write_record` with `--write`, and nothing else.

Arms (the shipped readers, no new figure):
  O1  stale_age_days: sentinel._age_days(last, J) > sentinel.STALE_MAX_AGE_DAYS (30)
  O4  data_defects.staleness(sidecar) excess > 0  (at FETCH, as shipped)
  O5  O1 OR freshness.assess(sidecar, as_of=J) excess over its own tolerance > 0

    py -3.14 scripts/mc_cl807_staleness_sessions.py --root <live tree> [--seed N] [--write]
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import os
import random
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import freshness as FR                  # noqa: E402
from adaptive_apex.prospecting.sentinel import STALE_MAX_AGE_DAYS, _age_days  # noqa: E402
from adaptive_apex.research import data_defects as DD                   # noqa: E402
from adaptive_apex.runtime.durable_replace import read_shared_text      # noqa: E402
from adaptive_apex.runtime.session_calendar import (                    # noqa: E402
    build_default_session_calendar, is_tradeable)

R24 = {
    "red": [
        "--plant-never-refetched: 50 drawn sidecars with fetched_on = J - 40 days and last = that day; I5 "
        "('a never-refetched cache is refused') evaluated on O4 must FAIL, while O5 refuses every copy.",
        "--plant-day-line: the evaluated arm swapped for O2 (an intraday line of 3 calendar days) on the "
        "healthy population at J; its false-alarm count on healthy files must be above zero.",
        "--plant-dead-tail: 50 drawn sidecars with last = J - 20 days and fetched_on = J; I6 ('a dead tail is "
        "refused') evaluated on O1 must FAIL, while O5 refuses every copy.",
    ],
    "green": [
        "each plant's twin: the same drawn sidecars with fetched_on = J and last = J - 1 day, refused by no arm; "
        "P2's twin: the same healthy files under O5, 0 refusals.",
        "the clean census: I1-I4 PASS on the live record.",
    ],
    "same_path": ("plant and twin are the same real sidecar dicts, copied in memory with only last and "
                  "fetched_on changed, read by the same shipped readers (freshness.assess, "
                  "data_defects.staleness, sentinel._age_days) at the same judging day J."),
    "seeds": {"fixed": [20261129, 7], "fresh": "--seed (the run day)"},
}

PREREG = "cb700c59"
STEP1_16 = [
    "AHCHY.US@15m", "ANPDY.US@15m", "JUNO-USD.CC@1d", "KVUE.US@15m", "KVUE.US@1d", "KVUE.US@1h", "KVUE.US@4h",
    "KVUE.US@8h", "LAYER-USD.CC@1d", "MULTI-USD.CC@1d", "NCLTY.US@15m", "SHZHY.US@15m",
    "VELODROME-USD.CC@15m", "VELODROME-USD.CC@1h", "VELODROME-USD.CC@4h", "VELODROME-USD.CC@8h",
]
#: which declared sidecar interval a gate record's interval reads (the record's own tolerance text shows 4h and
#: 8h judged on the 1h file: "tolerance 24")
SIDECAR_IV = {"15m": ("15m",), "1h": ("1h",), "4h": ("1h",), "8h": ("1h",), "1d": ("1d", "daily")}
FLOOR_POPULATION = 4000
I3_BAR = 0.01
THIN_LEVEL = 0.05
HISTORY_DAYS = 60
N_PLANT = 50

_CAL = build_default_session_calendar()


def _d(v):
    try:
        return _dt.date.fromisoformat(str(v)[:10])
    except Exception:
        return None


def venue_of(sc: dict) -> str:
    sym = str(sc.get("symbol", "")).upper()
    return str(sc.get("venue") or ("kraken" if sym.endswith((".CC", "-USD.CC")) else "ibkr"))


def venue_open(venue: str, day: _dt.date) -> bool:
    """freshness.assess's own rule, restated over one venue (its nested function is not importable)."""
    try:
        for hour in (2, 8, 12, 14, 16, 20):
            moment = _dt.datetime.combine(day, _dt.time(hour, 0), tzinfo=_dt.timezone.utc)
            if is_tradeable(_CAL.state_for(venue, moment)):
                return True
        return False
    except Exception:
        return day.weekday() < 5


def open_days(venue: str, after: _dt.date, through: _dt.date) -> int:
    n, c = 0, after + _dt.timedelta(days=1)
    while c <= through:
        n += venue_open(venue, c)
        c += _dt.timedelta(days=1)
    return n


def tol_of(sc: dict) -> int:
    secs = FR.INTERVAL_SECONDS.get(str(sc.get("interval") or "1d"), 86400)
    return max(FR.IN_PROGRESS_BARS, max(1, 86400 // secs))


def o1(sc, J) -> bool:
    a = _age_days(sc.get("last"), J)
    return a is not None and a > STALE_MAX_AGE_DAYS


def o4(sc) -> bool:
    r = DD.staleness(sc)
    return r.value is not None and r.value > 0


def o5_session(sc, J):
    f = FR.assess(dict(sc), as_of=J)
    if f.missing_bars is None:
        return None
    return max(0, int(f.missing_bars) - tol_of(sc))


def o5(sc, J) -> bool:
    ex = o5_session(sc, J)
    return o1(sc, J) or bool(ex and ex > 0)


def o2(sc, J, line=3) -> bool:
    iv = str(sc.get("interval") or "1d")
    a = _age_days(sc.get("last"), J)
    return a is not None and a > (STALE_MAX_AGE_DAYS if iv in ("1d", "daily") else line)


def load_sidecars(root: Path):
    out = {}
    for p in sorted((root / "data" / "cache").glob("*.provenance.json")):
        try:
            sc = json.loads(read_shared_text(p, encoding="utf-8"))
        except Exception:
            continue
        if FR.not_a_series(sc) is not None or "fetched_on" not in sc or "last" not in sc:
            continue
        sc["_path"] = str(p)
        out.setdefault((str(sc.get("symbol")), str(sc.get("interval"))), []).append(sc)
    return out


def match(sidecars, sym, iv, vendor):
    for want in SIDECAR_IV.get(iv, (iv,)):
        cands = sidecars.get((sym, want), [])
        pick = [c for c in cands if str(c.get("vendor", "")).startswith(vendor)] or cands
        if pick:
            return pick[0]
    return None


def csv_days(sc) -> set:
    p = sc["_path"].replace(".provenance.json", ".csv")
    try:
        text = read_shared_text(p, encoding="utf-8")
    except Exception:
        return set()
    days = set()
    for row in csv.reader(text.splitlines()[1:]):
        if row:
            d = _d(row[0])
            if d:
                days.add(d)
    return days


def adjudicate(sc, J, sidecars, dead_syms):
    sym = str(sc.get("symbol"))
    last = str(sc.get("last"))
    for (s2, _iv), lst in sidecars.items():
        if s2 != sym:
            continue
        for o in lst:
            if o is not sc and str(o.get("last")) > last:
                return "DEFECT_LAG", f"{o.get('interval')} file ends {o.get('last')} after {last}"
    if sym in dead_syms:
        return "DEFECT_DEAD", "a 404/NotFound no-data outcome on record"
    ven, lastd = venue_of(sc), _d(last)
    k = open_days(ven, lastd, _d(J)) if lastd else 0
    days, hist, c = csv_days(sc), [], lastd
    while lastd and len(hist) < HISTORY_DAYS and c > lastd - _dt.timedelta(days=400):
        if venue_open(ven, c):
            hist.append(c)
        c -= _dt.timedelta(days=1)
    if not hist:
        return "UNDETERMINED", "no venue-open history"
    p = sum(1 for d in hist if d not in days) / len(hist)
    if k > 0 and p ** k >= THIN_LEVEL:
        return "CLEAN_FALSE_ALARM", f"p={p:.3f} k={k} p^k={p ** k:.3g}"
    return "UNDETERMINED", f"p={p:.3f} k={k} p^k={p ** k:.3g}"


def census(root: Path, J: str, records: dict, sidecars, dead_syms, pass_syms):
    judged, nomatch, unreg, rows = 0, 0, 0, []
    known = set(_CAL.venues)
    for key in sorted(records):
        parts = key.split("@")
        if len(parts) < 3:
            continue
        sym, iv, vendor = parts[0], parts[1], parts[2]
        sc = match(sidecars, sym, iv, vendor)
        if sc is None:
            nomatch += 1
            continue
        if venue_of(sc) not in known:
            unreg += 1
        judged += 1
        rows.append((f"{sym}@{iv}", sc, o1(sc, J), o4(sc), o5(sc, J)))
    by = {r[0]: r for r in rows}
    i1_o1 = [k for k, _, a1, _, a5 in rows if a1 and not a5]
    i1_16 = [k for k in STEP1_16 if k in by and not by[k][4]]
    new = [(k, sc) for k, sc, a1, _, a5 in rows if a5 and not a1]
    adj = {k: adjudicate(sc, J, sidecars, dead_syms) for k, sc in new}
    cfa = [k for k, (v, _) in adj.items() if v == "CLEAN_FALSE_ALARM"]
    gap = []
    for k, sc in new:
        if o4(sc):
            continue
        fd, ld = _d(sc.get("fetched_on")), _d(sc.get("last"))
        if fd and ld and open_days(venue_of(sc), ld, fd - _dt.timedelta(days=1)) == 0:
            gap.append(k)
    passes = sorted({k for k, _ in new if k.split("@")[0] in pass_syms})
    inv = {
        "I1": not i1_o1 and not i1_16,
        "I2": not cfa,
        "I3": judged > 0 and len(gap) / judged <= I3_BAR,
        "I4": not passes,
    }
    return {"J": J, "judged": judged, "no_sidecar": nomatch, "unregistered_venue": unreg,
            "o1_refused": sum(r[2] for r in rows), "o4_refused": sum(r[3] for r in rows),
            "o5_refused": sum(r[4] for r in rows), "o5_new": len(new),
            "i1_o1_missed": i1_o1, "i1_16_missed": i1_16, "step1_16_in_record": [k for k in STEP1_16 if k in by],
            "adjudication": {k: list(v) for k, v in sorted(adj.items())},
            "clean_false_alarms": cfa, "gap_only": gap, "gap_rate": (len(gap) / judged) if judged else None,
            "passes_on_new": passes, "invariants": inv,
            "void": judged < FLOOR_POPULATION}, [r for r in rows]


def plants(rows, J, seed):
    rng = random.Random(seed)
    Jd = _d(J)
    healthy = [sc for _, sc, a1, a4, a5 in rows if not a1 and not a4 and not a5
               and open_days(venue_of(sc), _d(sc.get("last")), Jd) <= 1]
    draw = rng.sample(healthy, min(N_PLANT, len(healthy)))

    def cp(sc, last, fetched):
        c = dict(sc)
        c["last"], c["fetched_on"] = last.isoformat(), fetched.isoformat()
        return c
    twin = [cp(sc, Jd - _dt.timedelta(days=1), Jd) for sc in draw]
    p1 = [cp(sc, Jd - _dt.timedelta(days=40), Jd - _dt.timedelta(days=40)) for sc in draw]
    p3 = [cp(sc, Jd - _dt.timedelta(days=20), Jd) for sc in draw]
    out = {
        "n_drawn": len(draw), "n_healthy": len(healthy),
        "P1_I5_on_O4": all(o4(s) for s in p1), "P1_O5_refuses_all": all(o5(s, J) for s in p1),
        "P2_O2_false_alarms": sum(o2(s, J) for s in healthy), "P2_twin_O5_refusals": sum(o5(s, J) for s in healthy),
        "P3_I6_on_O1": all(o1(s, J) for s in p3), "P3_O5_refuses_all": all(o5(s, J) for s in p3),
        "twin_refusals": sum(o1(s, J) or o4(s) or o5(s, J) for s in twin),
    }
    out["plants_red"] = (not out["P1_I5_on_O4"] and out["P1_O5_refuses_all"]
                         and out["P2_O2_false_alarms"] > 0
                         and not out["P3_I6_on_O1"] and out["P3_O5_refuses_all"])
    out["twins_green"] = out["twin_refusals"] == 0 and out["P2_twin_O5_refusals"] == 0
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", required=True)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root)
    gate = json.loads(read_shared_text(root / "data/loop_state/bg_data_gate.json", encoding="utf-8"))
    J = str(gate["run_on"])
    dead, passes = set(), set()
    with open(root / "data/loop_state/bg_progress.jsonl", encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"no data:' in line and ("404" in line or "NotFound" in line):
                m = re.search(r'"cell": "([^"|@]+)', line)
                if m:
                    dead.add(m.group(1))
            elif "judged: PASSED" in line or "FINAL PASS" in line:
                m = re.search(r'"cell": "([^"|@]+)', line)
                if m:
                    passes.add(m.group(1))
    sidecars = load_sidecars(root)
    summary, rows = census(root, J, gate["records"], sidecars, dead, passes)
    seeds = a.seed or R24["seeds"]["fixed"]
    pl = {str(s): plants(rows, J, s) for s in seeds}
    ok_inv = all(summary["invariants"].values())
    void = summary["void"] or not all(p["plants_red"] and p["twins_green"] for p in pl.values())
    verdict = "VOID" if void else ("GREEN" if ok_inv else "RED")
    print(json.dumps({k: v for k, v in summary.items() if k != "adjudication"}, indent=1, default=str))
    for k, v in summary["adjudication"].items():
        print("ADJ", k, v[0], v[1])
    print(json.dumps(pl, indent=1))
    print("VERDICT", verdict)
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        tag = "_".join(str(s) for s in seeds)
        path = REPO / "artifacts" / "mc_cl807_staleness_sessions" / f"run_{J}_seeds_{tag}.json"
        held = write_record(json.dumps({"R24": R24, "prereg": PREREG, "summary": summary, "plants": pl,
                                        "verdict": verdict}, indent=1, default=str), path)
        print("wrote", held)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
