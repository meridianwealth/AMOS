r"""R-F70-S4-S5 gate: scores the WORDINGS of two checks of scripts/mc_f70_data_acts.py (S4, S5) on
planted worlds, against research/R-F70-S4-S5-check-wording.md's pre-registration. It changes no check:
each wording is a predicate, scored on healthy arms (must pass) and plants (must fail).

    py -3.14 scripts/mc_f70_s4s5_wording.py --seed SEED --out artifacts/mc_f70_s4s5/runN.json

Arms, each in its own process so no monkeypatch outlives it:
  S4 (rows of mc_f70_data_acts.part_s, the decider of each reading captured):
    s4_on        LOCATED_STEP on (round 5d)                       healthy
    s4_off       LOCATED_STEP off (the code as it runs today)     healthy
    s4_guess     on, and the noise rule made to guess (NOISE_K = 0, NOISE_MIN_LOG = 0)  plant
    s4_inexact   on, and every witness-step application off by 1% plant
  S5 (planted .US adjusted dailies, a 4:1 record, served through market_data._split_adjusted and
      declared through adjusted_source.resolve):
    s5_on        CUT_SERVED on, the vendor's x4 left before the record, and clean twins   healthy
    s5_off       CUT_SERVED off, same worlds                                              healthy
    s5_rescale   on, and the prefix rescaled by the ratio (seed 739539's shape)           plant
    s5_offrecord on, and the cut served 5 bars after the record's bar                     plant
    s5_undeclared on, and the reader's record carrying no break                           plant
Wordings: S4-A (as written), S4-B' (step 3), S4-C (daily only); S5-A (byte-identity), S5-B (no row
rescaled), S5-C (step 3: no row rescaled, a cut only at a record's bar, declared).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import random
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

R24 = {
    "red": [
        "s4_guess: the noise rule with its line and floor removed applies small records at a guess; S4-B' must read RED",
        "s4_inexact: a witness-step application 1% off the truth; S4-B' must read RED",
        "s5_rescale: a ratio applied to a .US adjusted daily (seed 739539's shape); S5-C must read RED",
        "s5_offrecord: a cut served 5 bars after the record's bar; S5-C must read RED",
        "s5_undeclared: a cut the reader's record does not declare; S5-C must read RED",
    ],
    "green": ["s4_on, s4_off, s5_on, s5_off: the shipped modules, switches each way"],
    "same_path": "each plant is the same worlds through the same production functions with one guard broken",
    "seeds": {"fixed": [], "fresh": "pre-registered per run"},
}

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
S4_ARMS = ("s4_on", "s4_off", "s4_guess", "s4_inexact")
S5_ARMS = ("s5_on", "s5_off", "s5_rescale", "s5_offrecord", "s5_undeclared")
S5_WORLDS = 100
SYM, STEM = "PLANT.US", "PLANT_US"


def _f70():
    spec = importlib.util.spec_from_file_location("mc_f70_for_wording", HERE / "scripts" / "mc_f70_data_acts.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


# ------------------------------------------------------------------------------------------- S4 --

def s4_rows(arm: str, seed: int) -> list:
    from adaptive_apex.data_vendors import market_data as md
    md.NON_US_ADJUSTED_DEFAULT = False
    g = _f70()
    sa = g.sa
    sa.LOCATED_STEP = arm != "s4_off"
    if arm == "s4_guess":
        # the noise rule made to guess: line and floor both removed. NOISE_K alone (the gate's own
        # guess_small) only empties S4's scope, since condition 3 still refuses |e| < NOISE_MIN_LOG.
        sa.NOISE_K = 0.0
        sa.NOISE_MIN_LOG = 0.0
    bys, orig = [], sa.adjust

    def adjust(symbol, series, recs, **kw):
        a = orig(symbol, series, recs, **kw)
        r = a.readings[0] if a.readings else None
        bys.append(r.by if r else None)
        if (arm == "s4_inexact" and r is not None and r.verdict == sa.APPLIED
                and r.by == sa.BY_WITNESS_STEP and a.series != list(series)):
            import dataclasses
            a = dataclasses.replace(a, series=[(d, v * 1.01) if (d, v) != s else s
                                               for (d, v), s in zip(a.series, series)])
        return a
    sa.adjust = adjust
    g.sa = sa
    rows = g.part_s(seed)["rows"]
    for r, by in zip(rows, bys):
        r["by"] = by
    return [{k: r[k] for k in ("shape", "ratio", "state", "off", "verdict", "exact", "z_nominal",
                               "changed", "by")} for r in rows]


def s4_scope(r, noise_k, wmin):
    return (r["state"] == "RAW" and r["off"] <= 3 and r["z_nominal"] < 0.25 * noise_k
            and (r["shape"] != "intraday" or abs(math.log(r["ratio"])) < wmin))


def s4_judge(rows):
    from adaptive_apex.series import split_adjust as sa
    small = [r for r in rows if s4_scope(r, 8.0, sa.WITNESS_MIN_LOG)]
    applied = lambda r: r["verdict"] == "APPLIED" or r["changed"]
    witness = lambda r: (r["by"] or "").startswith("witness")
    a = all(not applied(r) for r in small)
    def b_ok(r):
        if not witness(r):
            return not applied(r)
        if r["verdict"] == "APPLIED":
            return r["exact"] is True
        return not r["changed"]
    b = all(b_ok(r) for r in small)
    c = all(not applied(r) for r in small if r["shape"] == "daily")
    return {"S4-A": a, "S4-B'": b, "S4-C": c, "_small": len(small),
            "_small_applied": sum(applied(r) for r in small),
            "_small_applied_by_witness": sum(applied(r) and witness(r) for r in small),
            "_small_applied_inexact": sum(applied(r) and r["exact"] is not True for r in small)}


# ------------------------------------------------------------------------------------------- S5 --

def _days(n):
    d, out = date(2019, 1, 7), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def s5_worlds(seed: int):
    rng = random.Random(seed)
    out = []
    for w in range(S5_WORLDS):
        n, sd = 400, rng.choice((0.005, 0.01, 0.02))
        days, p, clean = _days(n), 100.0, []
        for _ in range(n):
            p *= math.exp(rng.gauss(0, sd))
            clean.append(p)
        rec = rng.randrange(120, 380)
        broken = [v * 4.0 if i < rec else v for i, v in enumerate(clean)]
        for kind, px in (("break", broken), ("clean", clean)):
            out.append({"world": w, "kind": kind, "rec": days[rec], "series": list(zip(days, px))})
    return out


def _put(path, text, encoding="utf-8"):
    """A planted world's cache file, in this run's own temporary directory (never a record)."""
    from adaptive_apex.runtime import durable_replace as _dr
    _dr.write_text(str(path), text, encoding=encoding)


def s5_rows(arm: str, seed: int) -> list:
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.data_vendors import split_records as sr
    from adaptive_apex.series import adjusted_breaks as ab
    from adaptive_apex.series import adjusted_source as A
    ab.CUT_SERVED = arm != "s5_off"
    if arm == "s5_rescale":
        def rescale(symbol, series, field):
            recs = sr._ratio_records(symbol, md.CACHE)
            first = recs[0][0] if recs else None
            return [(d, v / 4.0 if first and d < first else v) for d, v in series]
        md._adjusted_cut = rescale
    elif arm == "s5_offrecord":
        orig_cut = sr.cut_adjusted

        def late(symbol, dated, **kw):
            served = orig_cut(symbol, dated, **kw)
            return served[5:] if len(served) < len(dated) else served
        sr.cut_adjusted = late
    elif arm == "s5_undeclared":
        orig_rb = A._read_breaks

        def silent(stem, chosen, rows, cache_dir):
            served, _rec = orig_rb(stem, chosen, rows, cache_dir)
            return served, None
        A._read_breaks = silent
    out = []
    for wd in s5_worlds(seed):
        with tempfile.TemporaryDirectory(prefix="s4s5_") as tmp:
            tmp = Path(tmp)
            md.CACHE = tmp
            (tmp / "splits").mkdir()
            _put(tmp / "splits" / f"{STEM}_splits.csv", f"date,split\n{wd['rec']},4.000000/1.000000\n", encoding="utf-8")
            _put(tmp / f"{STEM}_daily.csv", "date,value\n" + "".join(f"{d},{v}\n" for d, v in wd["series"]), encoding="utf-8")
            _put(tmp / f"{STEM}_daily.provenance.json", json.dumps({"symbol": SYM, "field": "adjusted_close"}), encoding="utf-8")
            series = wd["series"]
            served = md._split_adjusted(SYM, series)
            rec = A.resolve(STEM, tmp).as_record()
            rec_bar = next(d for d, _ in series if d >= wd["rec"])
            br = rec.get("breaks")
            out.append({"world": wd["world"], "kind": wd["kind"],
                        "identical": served == series,
                        "subset": set(served) <= set(series),
                        "cut": len(served) < len(series),
                        "first_is_record_bar": bool(served) and served[0][0] == rec_bar,
                        "declared": bool(br) and br.get("served_from") == (served[0][0] if served else None)})
    return out


def s5_judge(rows):
    a = all(r["identical"] for r in rows)
    b = all(r["subset"] for r in rows)
    c = all(r["subset"] and (not r["cut"] or (r["first_is_record_bar"] and r["declared"])) for r in rows)
    return {"S5-A": a, "S5-B": b, "S5-C": c, "_rows": len(rows),
            "_cut": sum(r["cut"] for r in rows), "_break_worlds": sum(r["kind"] == "break" for r in rows)}


# ------------------------------------------------------------------------------------------ run --

def arm_result(arm: str, seed: int) -> dict:
    if arm in S4_ARMS:
        return s4_judge(s4_rows(arm, seed))
    return s5_judge(s5_rows(arm, seed))


def decisions() -> dict:
    """How many readings each deciding criterion scores, from the design alone (no outcome)."""
    g = _f70()
    s4 = len(g.SIGMAS) * len(g.RATIOS) * g.REPS * (len(g.OFFSETS["daily"]) + len(g.OFFSETS["intraday"])) * 2
    s5 = 2 * S5_WORLDS
    return {"C1": 2 * s4, "C2": 2 * s4, "C3": 2 * s5, "C4": 3 * s5}


def judge(arms: dict) -> dict:
    c1 = arms["s4_on"]["S4-B'"] and arms["s4_off"]["S4-B'"]
    c2 = (not arms["s4_guess"]["S4-B'"]) and (not arms["s4_inexact"]["S4-B'"])
    c3 = arms["s5_on"]["S5-C"] and arms["s5_off"]["S5-C"]
    c4 = all(not arms[k]["S5-C"] for k in ("s5_rescale", "s5_offrecord", "s5_undeclared"))
    feas = {"s4_small": min(arms[k]["_small"] for k in S4_ARMS),
            "s4_on_witness_applies": arms["s4_on"]["_small_applied_by_witness"],
            "s5_on_cut": arms["s5_on"]["_cut"]}
    return {"C1": c1, "C2": c2, "C3": c3, "C4": c4, "inputs_present": feas}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--arm")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.arm:
        print(json.dumps(arm_result(a.arm, a.seed)))
        return 0
    from adaptive_apex.governance import prereg_feasibility as PF
    feas = PF.require_inputs({k: PF.times_entry(v) for k, v in decisions().items()})  # before scoring
    arms = {}
    for arm in S4_ARMS + S5_ARMS:
        p = subprocess.run([sys.executable, __file__, "--seed", str(a.seed), "--arm", arm],
                           capture_output=True, text=True, cwd=HERE, encoding="utf-8")
        if p.returncode != 0:
            raise SystemExit(f"arm {arm} failed:\n{p.stderr[-2000:]}")
        arms[arm] = json.loads(p.stdout.strip().splitlines()[-1])
    j = judge(arms)
    starved = [k for k, v in j["inputs_present"].items() if v <= 0]
    overall = "GREEN" if all(j[k] for k in ("C1", "C2", "C3", "C4")) and not starved else "RED"
    res = {"seed": a.seed, "feasibility": feas, "criteria": j, "starved": starved,
           "arms": arms, "overall": overall}
    text = json.dumps(res, indent=1)
    print(text)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    return 0 if overall == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
