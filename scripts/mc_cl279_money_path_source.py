"""CL-279's gate: the two MONEY-PATH readers carry CL-259's rule exactly
(ruled by Hussain 2026-10-16, ledger addendum 751: *"switch to option a"*).

The rule itself is `adaptive_apex/series/adjusted_source.py` `resolve`, gated
by `scripts/mc_cl259_adjusted_source.py`. This gate asks the question that gate
cannot: do `held_book.load_adjusted_series` (g4's held book, T-R14, the
forward-regime weights) and `measure_strategy_metrics._series` (T2's published
metrics) READ through it, agree with each other, keep a tie byte-identical to
the old order, and does `cache_provenance.data_file_for` name the file they
actually read? The invariants J1-J8 and the four plants were PRE-REGISTERED
in `research/R-CL279-money-path-source.md` §0 before the first run; read that
before changing one.

WORLDS. `mc_cl259_adjusted_source.draw_world` / `write_world` (imported, not
copied), plus three kinds that generator lacks: a TIE whose daily file the
vendor re-adjusted on earlier bars (so a tie read from the daily file is NOT
byte-identical), an `_ohlcv`-only stem, a raw-only stem and an absent stem.

THE OLD READERS are `scripts/measure_cl279_before_after.py`'s verbatim
copies of HEAD 49e7983's two functions — one copy, imported.

Run on HEAD before the switch, the gate goes RED on J1/J4/J5/J8: the defect,
reproduced (FIX_DRILL station 1). After it, GREEN on every seed.

Usage:  python scripts/mc_cl279_money_path_source.py [--seed N] [--worlds 400]
            [--plant-raw-preferred | --plant-tie-daily | --plant-legacy |
             --plant-provenance-old-order] [--no-real] [--out PATH]
DETERMINISM: seeded worlds; no clock; every seed is named on the command line
or in SEEDS.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_cl259_adjusted_source as w259             # noqa: E402
import scripts.measure_cl279_before_after as ba             # noqa: E402
import scripts.measure_strategy_metrics as msm              # noqa: E402
from adaptive_apex.governance import gate_report            # noqa: E402
from adaptive_apex.research import held_book as hb          # noqa: E402
from adaptive_apex.series import adjusted_source as asrc    # noqa: E402
from adaptive_apex.series import cache_provenance as cp     # noqa: E402

#: Fixed in §0: two seeds the CL-259 gate used and one it never did.
SEEDS = (11, 7, 20261017)
INVARIANTS = ("J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8")
PLANTS = {"raw_preferred": "J2", "tie_daily": "J3", "legacy": "J1",
          "provenance_old_order": "J5"}


# ----------------------------------------------------------------- the readers under test
def shipped():
    """The three functions the build ships, as the money path calls them."""
    def hb_read(symbol, cache):
        return hb.load_adjusted_series(symbol, cache)

    def msm_read(symbol, cache):
        saved = msm.CACHE
        msm.CACHE = pathlib.Path(cache)
        try:
            return msm._series(symbol)
        finally:
            msm.CACHE = saved

    def prov(symbol, cache):
        p = cp.data_file_for(symbol, cache)
        return p.name if p else None
    return {"hb": hb_read, "msm": msm_read, "prov": prov}


def _newest_any(symbol, cache):
    cands = [c for c in asrc.candidates(ba.stem_of(symbol), cache) if c.bars]
    if not cands:
        return []
    c = max(cands, key=lambda c: c.data_through or "")
    return asrc._rows(pathlib.Path(c.path), c.column)


def _tie_daily(symbol, cache):
    cands = asrc.candidates(ba.stem_of(symbol), cache)
    elig = [c for c in cands if c.eligible]
    if not elig:
        return asrc.resolve(ba.stem_of(symbol), cache).rows
    order = {s: i for i, s in enumerate(asrc.CANDIDATE_SUFFIXES)}
    c = max(elig, key=lambda c: (c.data_through or "", order[c.suffix]))   # tie -> _daily
    return asrc._rows(pathlib.Path(c.path), c.column)


def _old_order_file(symbol, cache):
    for suffix in asrc.CANDIDATE_SUFFIXES:
        p = pathlib.Path(cache) / f"{ba.stem_of(symbol)}{suffix}"
        if p.exists():
            return p.name
    return None


def planted(plant):
    r = shipped()
    if plant == "raw_preferred":
        r["hb"] = r["msm"] = _newest_any
    elif plant == "tie_daily":
        r["hb"] = r["msm"] = _tie_daily
    elif plant == "legacy":
        r["hb"] = ba.old_load_adjusted_series
        r["msm"] = lambda s, c: ba.old_series(s, pathlib.Path(c))
    elif plant == "provenance_old_order":
        r["prov"] = _old_order_file
    return r


# ----------------------------------------------------------------- worlds
def draw(rng, i):
    """A CL-259 world, or one of the kinds it lacks."""
    u = rng.random()
    w = w259.draw_world(rng, i)
    if u < 0.10:
        w["extra"] = "tie_readjusted"
        w["tie"], w["freeze"] = True, w["n"] - 1
        w["kind"] = "US_adj"
        w["stem"] = f"W{i}_US"
        w["symbol"] = asrc.symbol_from_stem(w["stem"])
        w["splits"] = {}
        w["raw"] = list(w["daily_adj"])
        w["ohlcv_adj"] = list(w["daily_adj"])
        cut = rng.randint(10, w["n"] - 10)
        w["daily_adj"] = [v * 0.9993 if t < cut else v for t, v in enumerate(w["daily_adj"])]
        w["readjusted_before"] = w["dates"][cut]
    elif u < 0.15:
        w["extra"] = "ohlcv_only"
    elif u < 0.20:
        w["extra"] = "raw_only"
        w["kind"] = "US_raw"
        w["stem"] = f"W{i}_US"
        w["symbol"] = asrc.symbol_from_stem(w["stem"])
    elif u < 0.23:
        w["extra"] = "absent"
    else:
        w["extra"] = None
    return w


def write(w, cache):
    w259.write_world(w, cache)
    stem = w["stem"]
    if w["extra"] == "ohlcv_only":
        for f in (f"{stem}_daily.csv", f"{stem}_daily.provenance.json"):
            os.remove(os.path.join(cache, f))
    elif w["extra"] == "raw_only":
        for f in (f"{stem}_ohlcv.csv", f"{stem}_ohlcv.provenance.json"):
            os.remove(os.path.join(cache, f))
    elif w["extra"] == "absent":
        for f in os.listdir(cache):
            if f.startswith(stem + "_"):
                os.remove(os.path.join(cache, f))


def truth(w):
    """What the RULE requires, from the world, never from the resolver."""
    equity = w["kind"].startswith("US")
    daily_adjusted = (w["kind"] == "US_adj") or not equity
    has_ohlcv = w["extra"] not in ("raw_only", "absent")
    has_daily = w["extra"] not in ("ohlcv_only", "absent")
    ends = {}
    if has_ohlcv:
        ends["_ohlcv.csv"] = w["dates"][w["freeze"]]
    if has_daily and daily_adjusted:
        ends["_daily.csv"] = w["dates"][-1]
    if not ends:
        if has_daily:
            return {"file": f"{w['stem']}_daily.csv", "end": w["dates"][-1], "adjusted": False}
        return {"file": None, "end": None, "adjusted": None}
    best = max(ends.values())
    file_ = "_ohlcv.csv" if ends.get("_ohlcv.csv") == best else "_daily.csv"   # tie -> _ohlcv
    return {"file": f"{w['stem']}{file_}", "end": best, "adjusted": True,
            "raw_daily_exists": has_daily and not daily_adjusted}


def check_world(w, cache, readers):
    t = truth(w)
    sym = w["symbol"]
    fails = []
    out = {}
    for name in ("hb", "msm"):
        try:
            out[name] = readers[name](sym, cache)
        except OSError:
            out[name] = OSError
    file_ = readers["prov"](sym, cache)
    res = asrc.resolve(w["stem"], cache)
    if t["file"] is None:                                         # J7
        if out["hb"] != [] or out["msm"] is not OSError:
            fails.append("J7")
        return fails, t
    old_hb = ba.old_load_adjusted_series(sym, cache)
    for name in ("hb", "msm"):
        rows = out[name]
        if rows is OSError or not rows:
            fails.append("J1")
            continue
        if t["adjusted"]:
            if rows[-1][0] != t["end"]:                           # J1
                fails.append("J1")
            if t.get("raw_daily_exists"):                         # J2
                # Against the rows of the file the RULE requires, never "equals
                # the raw file": with no split, raw and adjusted values coincide
                # and that test fired on 4 correct reads on HEAD (seed 11,
                # worlds 102/142/195/218) — a check defect found by running it.
                want = asrc._rows(pathlib.Path(cache) / t["file"], "adjusted_close")
                if rows != want:
                    fails.append("J2")
            if w["tie"] and w["extra"] != "ohlcv_only" and rows != old_hb:   # J3
                fails.append("J3")
        else:                                                     # J6: raw only, old fallback
            if rows != old_hb:
                fails.append("J6")
    if out["hb"] is not OSError and out["msm"] is not OSError:    # J4
        if not (out["hb"] == out["msm"] == res.rows):
            fails.append("J4")
    else:
        fails.append("J4")
    chosen = pathlib.Path(res.chosen.path).name if res.chosen else None
    if file_ != chosen or file_ != t["file"]:                     # J5
        fails.append("J5")
    return sorted(set(fails)), t


def run_seed(readers, seed, n):
    rng = random.Random(seed)
    counts, fails, examples = {}, {k: 0 for k in INVARIANTS}, []
    with tempfile.TemporaryDirectory() as cache:
        for i in range(n):
            w = draw(rng, i)
            write(w, cache)
            kind = w["extra"] or ("tie" if w["tie"] else w["kind"])
            counts[kind] = counts.get(kind, 0) + 1
            f, t = check_world(w, cache, readers)
            for k in f:
                fails[k] += 1
            if f and len(examples) < 5:
                examples.append({"world": i, "stem": w["stem"], "kind": kind, "fails": f,
                                 "truth": t})
    return {"seed": seed, "worlds": n, "counts": dict(sorted(counts.items())),
            "n_fails": fails, "examples": examples}


# ----------------------------------------------------------------- J8: the live cache
def real_leg(readers, cache=REPO / "data" / "cache"):
    from adaptive_apex.testing.t0_parity import research_symbol
    reg = ba.jsonl(REPO / "data" / "tester" / "registry.jsonl")
    fails, rows = [], {}
    for r in reg:
        inst = r["instrument"]
        sym = research_symbol(inst)[0]
        res = asrc.resolve(ba.stem_of(sym), cache)
        a = readers["hb"](sym, cache)
        b = readers["msm"](inst, cache)
        ok = a == b == res.rows
        rows[r["strategy_id"]] = {"instrument": inst, "series_symbol": sym, "state": res.state,
                                  "file": pathlib.Path(res.chosen.path).name if res.chosen else None,
                                  "through": res.data_through, "agree": ok}
        if not ok:
            fails.append(("registry", r["strategy_id"]))
        if readers["prov"](sym, cache) != rows[r["strategy_id"]]["file"]:
            fails.append(("provenance", r["strategy_id"]))
    kept = ba.census()["kept_on_ohlcv"]
    tie_rows = {}
    for k in kept:
        sym = asrc.symbol_from_stem(k["stem"])
        old = ba.old_load_adjusted_series(sym, cache)
        new = readers["hb"](sym, cache)
        same = old == new and ba.digest(old) == ba.digest(new)
        tie_rows[k["stem"]] = {"why": k["why"], "through": k["data_through"],
                               "byte_identical": same, "bars": len(new)}
        if not same:
            fails.append(("kept_on_ohlcv", k["stem"]))
    return {"registry": rows, "kept_on_ohlcv": tie_rows, "fails": fails,
            "J8": "PASS" if not fails else "FAIL"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--no-real", action="store_true")
    ap.add_argument("--out", default=None)
    for p in PLANTS:
        ap.add_argument("--plant-" + p.replace("_", "-"), action="store_true")
    a = ap.parse_args()
    plant = next((p for p in PLANTS if getattr(a, "plant_" + p)), None)
    readers = planted(plant)
    seeds = [a.seed] if a.seed is not None else list(SEEDS)
    runs = [run_seed(readers, s, a.worlds) for s in seeds]
    report = {"gate": "mc_cl279_money_path_source", "plant": plant, "seeds": seeds,
              "preregistered": "research/R-CL279-money-path-source.md §0", "runs": runs}
    total = {k: sum(r["n_fails"][k] for r in runs) for k in INVARIANTS}
    if not a.no_real:
        report["real"] = real_leg(readers)
        total["J8"] += len(report["real"]["fails"])
    report["fails_total"] = total
    red = any(total.values())
    if plant:
        own = PLANTS[plant]
        report["verdict"] = ("RED on its own invariant " + own if total[own]
                             else "NOT RED ON ITS OWN INVARIANT " + own +
                             (" (RED elsewhere: a finding about the gate)" if red else " (GREEN: the plant is not caught)"))
    else:
        report["verdict"] = "RED" if red else "GREEN"
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    if a.out:
        print("written:", gate_report.write_record(text, a.out))
    print(report["verdict"], json.dumps(total))
    for r in runs:
        print(json.dumps({"seed": r["seed"], "counts": r["counts"], "n_fails": r["n_fails"]}))
    if "real" in report:
        print("J8", report["real"]["J8"], report["real"]["fails"][:6])
    if plant:
        return 0 if total[PLANTS[plant]] else 1
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
