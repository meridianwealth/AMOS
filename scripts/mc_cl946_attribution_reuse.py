"""Analysis gate for H of R-CL946 cycle 3 (F257 / CL-946, PROVISIONAL R-CL946-3): would attribution reading a usable
same-day GREEN from the gate-verdict record, instead of re-running, save material gate-hours and hide no RED?

Pre-registered in research/R-CL946-close-queue-backlog.md section 23 (commit 407457e7), before this file existed.

THE RULE H APPLIES (imported, not copied): `gate_verdicts.find_closure(prior, gate, digest, date, on, "head",
commit, python)` over the rows that precede the attribution row in record order; `CROSS_DAY_REUSE` applied on top
(False: the GREEN's `on` must equal the row's `on`, R-CL604-1); a gate declared in the commit's
`scripts/gate_state_manifest.json` is never read (unreadable manifest: treated as declared); a row with no closure
digest cannot be keyed and is never read (as `GV.split` runs a gate it cannot key).

METRICS per window (HOLD-OUT 2026-11-10..20, IN-SAMPLE 2026-11-21..29), over rows with source "attribution":
  M1 gate-hours saved a day: sum of `seconds` of rows H reads a GREEN for / calendar days in the window.
  M2 hidden REDs: rows H reads a GREEN for whose own verdict is RED (each listed).
  M3 (reported) the same for TIMEOUT or ERROR.  M4 (reported) reach against section 17's ceiling.
  Day-block bootstrap of M1, 10,000 draws, seeds 946, 20261129 and one fresh YYYYMMDDHH: reported, decides nothing.
ADOPT iff M2 == 0 in both windows AND M1 >= 3.0 in HOLD-OUT AND M1 >= 3.0 in IN-SAMPLE.

PLANTS P1-P6 with healthy twins run first, through the same replay(); one wrong outcome stops the gate (exit 3).

Run: py -3.14 scripts/mc_cl946_attribution_reuse.py [--plants-only] [--json]
Reads the live record and git; writes nothing.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_verdicts as GV  # noqa: E402

R24 = {
    "red": [
        "P1 order: a GREEN written AFTER the attribution row on the same key is not read.",
        "P2 key: a GREEN on another closure digest, date or python is not read.",
        "P3 live state: a GREEN for a gate the commit's manifest declares is not read.",
        "P4 day: a GREEN from an earlier day is not read (CROSS_DAY_REUSE False).",
        "P5 hidden RED: a RED attribution row preceded by a usable same-day GREEN is counted in M2.",
        "P6 cancel: a GREEN then a TIMEOUT on the same key, before the row, is not read.",
    ],
    "green": [
        "Each plant's twin: a usable same-day earlier GREEN on the same key, undeclared gate, is read; P5's twin "
        "(the row's own verdict GREEN) is read and not counted in M2.",
    ],
    "same_path": "Plants, twins and both windows all go through replay(), which calls GV.find_closure unchanged.",
    "seeds": {"fixed": [946, 20261129], "fresh": "one YYYYMMDDHH at the run, for the bootstrap only"},
}

HOLD_OUT = ("2026-11-10", "2026-11-20")
IN_SAMPLE = ("2026-11-21", "2026-11-29")
CUT_ON = "2026-11-29"
M1_BAR = 3.0
BOOT = 10_000
CEILING_IN_SAMPLE = {"rows": 161, "hours": 50.1}       # section 17
MANIFEST = "scripts/gate_state_manifest.json"


def declared_at(commit: str, cache: dict, show=None) -> object:
    """The set of gates the commit's manifest declares, or None when it cannot be read (treated as declared)."""
    if commit in cache:
        return cache[commit]
    try:
        raw = show(commit) if show else subprocess.run(
            ["git", "show", f"{commit}:{MANIFEST}"], cwd=str(REPO), capture_output=True, timeout=60).stdout
        out = {e["gate"] for e in json.loads(raw)["entries"]} if raw else None
    except Exception:                                   # noqa: BLE001
        out = None
    cache[commit] = out
    return out


def replay(rows: list, window: tuple, declared_f) -> dict:
    """H over `rows` (record order): for each attribution row in `window`, what would it have read?"""
    lo, hi = window
    by_gate = defaultdict(list)                         # rows seen so far, per gate (find_closure filters by gate)
    reads, m2, m3 = [], [], []
    for r in rows:
        on = r.get("on") or ""
        if r.get("source") == "attribution" and lo <= on <= hi:
            got = None
            if r.get("closure_digest"):
                got = GV.find_closure(by_gate[r["gate"]], r["gate"], r["closure_digest"], r.get("date"), on,
                                      "head", str(r.get("commit", "")), r.get("python"))
            if got is not None and not GV.CROSS_DAY_REUSE and got.get("on") != on:
                got = None
            if got is not None:
                dec = declared_f(str(r.get("commit", "")))
                if dec is None or r["gate"] in dec:
                    got = None
            if got is not None:
                reads.append(r)
                if r.get("verdict") == "RED":
                    m2.append({"gate": r["gate"], "commit": r.get("commit"), "on": on,
                               "read": {k: got.get(k) for k in ("commit", "source", "side", "on", "verdict")}})
                elif r.get("verdict") in ("TIMEOUT", "ERROR"):
                    m3.append(r["gate"])
        by_gate[r.get("gate")].append(r)
    days = (_dt.date.fromisoformat(hi) - _dt.date.fromisoformat(lo)).days + 1
    per_day = defaultdict(float)
    for r in reads:
        per_day[r["on"]] += (r.get("seconds") or 0) / 3600
    hours = sum(per_day.values())
    n_attr = sum(1 for r in rows if r.get("source") == "attribution" and lo <= (r.get("on") or "") <= hi)
    return {"window": window, "days": days, "attribution_rows": n_attr, "read_rows": len(reads),
            "hours_saved": round(hours, 2), "M1": round(hours / days, 3), "M2": len(m2), "M2_rows": m2,
            "M3": len(m3), "per_day": dict(per_day)}


def bootstrap(per_day: dict, window: tuple, seed: int) -> tuple:
    lo, hi = window
    d0 = _dt.date.fromisoformat(lo)
    days = [(d0 + _dt.timedelta(i)).isoformat() for i in range((_dt.date.fromisoformat(hi) - d0).days + 1)]
    vals = np.array([per_day.get(d, 0.0) for d in days])
    rng = np.random.default_rng(seed)
    draws = rng.choice(vals, size=(BOOT, len(vals)), replace=True).mean(axis=1)
    return round(float(np.percentile(draws, 2.5)), 3), round(float(np.percentile(draws, 97.5)), 3)


def _row(gate="scripts/mc_x.py", digest="d1", date=None, on="2026-11-15", python="3.14.3", verdict="GREEN",
         source="close", commit="c1", seconds=3600.0, side="head"):
    return {"gate": gate, "closure_digest": digest, "date": date, "on": on, "python": python, "verdict": verdict,
            "source": source, "commit": commit, "seconds": seconds, "side": side}


def plants() -> list:
    """(name, rows, declared, expect_reads, expect_m2). Each RED plant beside its twin, the same path."""
    att = dict(source="attribution", commit="c9")
    none = lambda c: set()                              # noqa: E731
    w = [("P1 order RED", [_row(verdict="GREEN", **att) | {"verdict": "RED"}, _row()], none, 0, 0),
         ("P1 twin", [_row(), _row(verdict="RED", **att)], none, 1, 1),
         ("P2 digest RED", [_row(digest="d2"), _row(**att)], none, 0, 0),
         ("P2 date RED", [_row(date="2026-11-15"), _row(**att)], none, 0, 0),
         ("P2 python RED", [_row(python="3.13.0"), _row(**att)], none, 0, 0),
         ("P2 twin", [_row(), _row(**att)], none, 1, 0),
         ("P3 declared RED", [_row(), _row(**att)], lambda c: {"scripts/mc_x.py"}, 0, 0),
         ("P3 unreadable RED", [_row(), _row(**att)], lambda c: None, 0, 0),
         ("P3 twin", [_row(), _row(**att)], none, 1, 0),
         ("P4 earlier day RED", [_row(on="2026-11-14"), _row(**att)], none, 0, 0),
         ("P4 twin", [_row(on="2026-11-15"), _row(**att)], none, 1, 0),
         ("P5 hidden RED", [_row(), _row(verdict="RED", **att)], none, 1, 1),
         ("P5 twin", [_row(), _row(verdict="GREEN", **att)], none, 1, 0),
         ("P6 cancel RED", [_row(), _row(verdict="TIMEOUT"), _row(**att)], none, 0, 0),
         ("P6 twin", [_row(verdict="TIMEOUT"), _row(), _row(**att)], none, 1, 0),
         ("no digest RED", [_row(digest=None), _row(digest=None, **att)], none, 0, 0)]
    return w


def run_plants() -> list:
    bad = []
    for name, rows, dec, exp_reads, exp_m2 in plants():
        res = replay(rows, ("2026-11-14", "2026-11-16"), dec)
        ok = res["read_rows"] == exp_reads and res["M2"] == exp_m2
        print(f"  plant {name:22s} reads {res['read_rows']} (want {exp_reads}), M2 {res['M2']} (want {exp_m2}): "
              f"{'ok' if ok else 'WRONG'}")
        if not ok:
            bad.append(name)
    return bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plants-only", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    print(f"GV.MAX_AGE_DAYS['head'] = {GV.MAX_AGE_DAYS['head']}; GV.CROSS_DAY_REUSE = {GV.CROSS_DAY_REUSE}")
    print("PLANTS")
    bad = run_plants()
    if bad:
        print(f"PLANTS FAILED: {bad}; the gate's figures are not read")
        return 3
    print("PLANTS: every plant and twin as registered")
    if a.plants_only:
        return 0
    path = GV.record_path()
    raw = path.read_bytes()
    print(f"RECORD {path} bytes {len(raw)} sha256 {hashlib.sha256(raw).hexdigest()[:16]}")
    rows = [r for r in GV.read(path)]
    last = max(i for i, r in enumerate(rows) if (r.get("on") or "") <= CUT_ON)
    rows = rows[:last + 1]
    print(f"rows used {len(rows)} (cut after the last row with on <= {CUT_ON})")
    cache: dict = {}
    dec = lambda c: declared_at(c, cache)               # noqa: E731
    fresh = int(_dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%d%H"))
    out = {}
    for name, win in (("HOLD-OUT", HOLD_OUT), ("IN-SAMPLE", IN_SAMPLE)):
        res = replay(rows, win, dec)
        res["bootstrap95"] = {s: bootstrap(res["per_day"], win, s) for s in (946, 20261129, fresh)}
        out[name] = res
        print(f"{name} {win}: attribution rows {res['attribution_rows']}, read {res['read_rows']}, "
              f"saved {res['hours_saved']} h, M1 {res['M1']} h/day (95% by seed {res['bootstrap95']}), "
              f"M2 {res['M2']}, M3 {res['M3']}")
        for m in res["M2_rows"]:
            print(f"   HIDDEN RED {m}")
    m4 = out["IN-SAMPLE"]["hours_saved"] / CEILING_IN_SAMPLE["hours"]
    print(f"M4 reach: {out['IN-SAMPLE']['read_rows']} of {CEILING_IN_SAMPLE['rows']} ceiling rows, "
          f"{round(m4 * 100, 1)}% of its {CEILING_IN_SAMPLE['hours']} h")
    adopt = (out["HOLD-OUT"]["M2"] == 0 and out["IN-SAMPLE"]["M2"] == 0
             and out["HOLD-OUT"]["M1"] >= M1_BAR and out["IN-SAMPLE"]["M1"] >= M1_BAR)
    print(f"VERDICT: {'ADOPT H' if adopt else 'DO NOT ADOPT H'} (rule: M2 == 0 both windows, M1 >= {M1_BAR} both)")
    if a.json:
        print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "per_day"} for k, v in out.items()},
                         default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
