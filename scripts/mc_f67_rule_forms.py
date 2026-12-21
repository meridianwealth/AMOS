"""MC gate for R-CL1131-1 (F67 / CL-1131, CL-1133, CL-1295): rule forms with a dated pin, and
properties written from each family's stated hypothesis.

Pre-registered in `research/R-CL1131-library-rule-fidelity.md` section 4 (f579c036), amended before any
run in 4a (fd95cbc6) and 4b (cb57e510). This gate PROTOTYPES the recommendation in its own process
(patched `GRIDS`, wrapped rules, `pin`, the legacy grid, six properties) and changes no repository
code. Reads the live tree's stores read-only.

    py -3.14 scripts/mc_f67_rule_forms.py [--seed-fresh YYYYMMDD] [--out PATH]

Invariants (per row, per family, per seed; zero tolerance; nothing pooled):
  I1 every registry / bg_passes row of stoch_rsi, breakout, macd: params and positions held
  I2 the corrected forms do what they say (cross_up entries are crosses up; strict never ties)
  I3 each property FAILS its planted mutant and PASSES the shipped rule
  I4 each property's condition is met >= 5 times per seed
  I5 pin's other doors: no strategy_id -> current form; strategy_id and no date -> refuses
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import json
import math
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

R24 = {
    "red": ["I3 plants: stoch_rsi legacy level entry, breakout >= entry on coarse-tick series, "
            "rsi_reversion / ma_cross / ma_crossover / bollinger_squeeze inverted triggers; each property "
            "must FAIL its plant on every seed"],
    "green": ["I3 twins: the rule as the build ships it passes its property on every seed",
              "I1: every live registry and bg_passes row of the three families, params and positions held"],
    "same_path": "scripts/run_specifications.py SINGLE rules and GRIDS; "
                 "adaptive_apex/testing/averaged_position.forward_params / derived_params; "
                 "adaptive_apex/testing/t0_parity._rule_signals",
    "seeds": {"fixed": [20261221, 20261222, 20261223, 20261224, 20261225, 20261226, 20261227, 20261228, 20261229, 20261230, 20261231, 20261232, 20261233, 20261234, 20261235, 20261236, 20261237, 20261238, 20261239, 20261240],
              "fresh": "the run day as YYYYMMDD"},
}

LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
CACHE = LIVE / "data" / "cache"
D = "2026-12-22"                      # 3a: the first day after the build lands (chosen a priori)
FAMILIES_I1 = ("stoch_rsi", "breakout", "macd")
VACUITY_FLOOR = 5                     # 4: fewer than 5 cannot tell a rule from a coin (a priori)

import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.testing import averaged_position as ap  # noqa: E402
from adaptive_apex.testing import t0_parity as t0  # noqa: E402

BASE_GRIDS = {f: rs.GRIDS[f] for f in rs.GRIDS}
BASE_SINGLE = dict(rs.SINGLE)
RULE_FORMS = {"stoch_rsi": {"key": "entry", "legacy": "level", "form": "cross_up"},
              "breakout": {"key": "tie", "legacy": "enter", "form": "strict"}}


class RuleFormUnpinned(Exception):
    pass


# ── the prototype rules ──────────────────────────────────────────────────────

def _stoch_k(s, i, n):
    def rsi_at(k):
        g = l = 0.0
        for j in range(k - n + 1, k + 1):
            d = s[j][1] - s[j - 1][1]
            g += max(d, 0.0)
            l += max(-d, 0.0)
        ag, al = g / n, l / n
        return 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    w = [rsi_at(k) for k in range(i - n + 1, i + 1)]
    lo, hi = min(w), max(w)
    return None if hi - lo < 1e-12 else (w[-1] - lo) / (hi - lo)


def proto_stoch(s, i, p, pos):
    if p.get("entry", "level") == "level":
        return BASE_SINGLE["stoch_rsi"](s, i, p, pos)
    n, lo, hi = p["n"], p["lower"], p["upper"]
    if i < 2 * n + 2:
        return 0
    k = _stoch_k(s, i, n)
    if k is None:
        return pos
    if not pos:
        kp = _stoch_k(s, i - 1, n)
        return 1 if (kp is not None and kp < lo <= k) else 0
    return 0 if k > hi else pos


def proto_breakout(s, i, p, pos):
    if p.get("tie", "enter") == "enter":
        return BASE_SINGLE["breakout"](s, i, p, pos)
    n, m = p["N"], p["M"]
    if i < max(n, m):
        return 0
    px = s[i][1]
    if not pos and px > max(v for _, v in s[i - n:i]):
        return 1
    if pos and px <= min(v for _, v in s[i - m:i]):
        return 0
    return pos


def _with_form(fam, block):
    spec = RULE_FORMS[fam]
    grid, cand = block
    return ([dict(g, **{spec["key"]: spec["form"]}) for g in grid], dict(cand, **{spec["key"]: spec["form"]}))


@contextlib.contextmanager
def grids(which):
    """which: 'base' or 'proto' (GRIDS and the family_scope pristine copy)."""
    from adaptive_apex.research import family_scope as fs
    saved = {f: rs.GRIDS[f] for f in RULE_FORMS}
    saved_p = {f: fs._PRISTINE[f] for f in RULE_FORMS if f in fs._PRISTINE}
    for f in RULE_FORMS:
        rs.GRIDS[f] = BASE_GRIDS[f] if which == "base" else _with_form(f, BASE_GRIDS[f])
        if f in fs._PRISTINE:
            fs._PRISTINE[f] = rs.GRIDS[f]
    try:
        yield
    finally:
        rs.GRIDS.update(saved)
        fs._PRISTINE.update(saved_p)


_ORIG_DERIVED = ap.derived_params


def form_date(row):
    if not row.get("strategy_id"):
        return None                                   # an intake question: the current form
    d = row.get("verified_on") or row.get("run_on")   # 4a
    if not d:
        raise RuleFormUnpinned(f"{row.get('strategy_id')}: no verified_on or run_on")
    return str(d)[:10]


def proto_derived(strategy, *, versions=None, on=None):
    fam = str(strategy.get("family") or "")
    if fam not in RULE_FORMS:
        return _ORIG_DERIVED(strategy, versions=versions, on=on)
    d = form_date(strategy)
    if d is not None and d < D:
        with grids("base"):                           # the legacy grid: no form key; default = legacy
            return _ORIG_DERIVED(strategy, versions=versions, on=on)
    return _ORIG_DERIVED(strategy, versions=versions, on=on)


@contextlib.contextmanager
def prototype():
    rs.SINGLE["stoch_rsi"], rs.SINGLE["breakout"] = proto_stoch, proto_breakout
    ap.derived_params = proto_derived
    try:
        with grids("proto"):
            yield
    finally:
        rs.SINGLE.update(BASE_SINGLE)
        ap.derived_params = _ORIG_DERIVED


# ── I1: live rows held ───────────────────────────────────────────────────────

def _jsonl(p):
    out = []
    with open(p, encoding="utf-8") as f:
        for ln in f:
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def _series(instrument):
    stem = instrument.replace("/", "-").replace(".", "_")
    fp = CACHE / f"{stem}_daily.csv"
    if not fp.exists():
        return None
    with open(fp, newline="") as f:
        rows = [(r["date"], float(r["value"])) for r in csv.DictReader(f) if r["value"] not in ("", "nan")]
    return rows[-3000:]


def _paths(fam, params, series):
    if ap.is_station(params):
        sk = ap.STATION_KEY
        return [t0._rule_signals(fam, mp, series) for mp in params[sk]["member_params"]]
    return [t0._rule_signals(fam, params, series)]


def i1_rows():
    rows = {}
    for r in _jsonl(LIVE / "data" / "tester" / "registry.jsonl"):
        if r.get("family") in FAMILIES_I1:
            rows[("registry", r["strategy_id"])] = r
    for r in _jsonl(LIVE / "data" / "loop_state" / "bg_passes.jsonl"):
        if r.get("family") in FAMILIES_I1:
            rows[("bg_passes", r["strategy_id"])] = r
    return rows


def run_i1():
    out = []
    for (src, sid), row in sorted(i1_rows().items()):
        rec = {"store": src, "strategy_id": sid, "family": row["family"], "instrument": row.get("instrument")}
        try:
            base = ap.forward_params(dict(row))
            hold_b = ap.params_hold(dict(row), frozen=base)
        except Exception as e:                                         # noqa: BLE001
            base, hold_b = ("ERR", f"{type(e).__name__}: {e}"[:200]), None
        try:
            with prototype():
                new = ap.forward_params(dict(row))
                hold_n = ap.params_hold(dict(row), frozen=base) if not isinstance(base, tuple) else None
        except Exception as e:                                         # noqa: BLE001
            new, hold_n = ("ERR", f"{type(e).__name__}: {e}"[:200]), None
        rec["params_same"] = ap._same(base, new)
        rec["params_hold_base"], rec["params_hold_proto"] = hold_b, hold_n
        series = _series(str(row.get("instrument") or ""))
        if series is None or isinstance(base, tuple) or isinstance(new, tuple):
            rec["paths_same"] = None if series is None else False
            rec["why"] = "no cached daily series" if series is None else f"base={base!r} proto={new!r}"[:300]
        else:
            pb = _paths(row["family"], base, series)
            with prototype():
                pn = _paths(row["family"], new, series)
            rec["paths_same"] = pb == pn
            rec["bars"] = len(series)
        rec["pass"] = bool(rec["params_same"]) and rec["paths_same"] is not False
        out.append(rec)
    return out


# ── synthetic series and the properties ──────────────────────────────────────

def walk(seed, n=1500):
    rng = random.Random(seed)
    px, out, mode = 100.0, [], 0
    for i in range(n):
        if i % 120 == 0:
            mode = 1 - mode
        shock = rng.gauss(0.0, 0.02)
        drift = (0.0015 if mode else -0.25 * math.log(px / 100.0))
        px = max(0.01, px * math.exp(drift + shock))
        out.append((f"d{i:05d}", px))
    return out


def stale(series, seed):
    rng = random.Random(seed * 7 + 1)
    v = [x for _, x in series]
    i = 1
    while i < len(v):
        if rng.random() < 0.05 / 2:                     # ~5% of bars repeated in runs of 1-3
            for j in range(i, min(len(v), i + rng.randint(1, 3))):
                v[j] = v[i - 1]
            i += 3
        i += 1
    return [(d, x) for (d, _), x in zip(series, v)]


def coarse(series):
    step = 0.01 * series[0][1]
    return [(d, round(x / step) * step) for d, x in series]


def run_rule(fn, s, p):
    pos, path = 0, []
    for i in range(len(s)):
        pos = fn(s, i, p, pos) if i >= rs.WARMUP else 0
        path.append(pos)
    return path


def entries(path):
    return [i for i in range(1, len(path)) if path[i] and not path[i - 1]]


def _sma_prior(s, i, n):
    return sum(v for _, v in s[i - n:i]) / n


def _rsi_cutler(s, i, n):
    g = l = 0.0
    for j in range(i - n + 1, i + 1):
        d = s[j][1] - s[j - 1][1]
        g += max(d, 0.0)
        l += max(-d, 0.0)
    return 100.0 if l == 0 else 100.0 - 100.0 / (1.0 + (g / n) / (l / n))


# each property: (words it is written from, params, fn(series, path) -> (violations, condition_count))

def prop_stoch(s, path, p):
    ent = entries(path)
    bad = sum(1 for i in ent
              if not ((lambda kp, k: kp is not None and k is not None and kp < p["lower"] <= k)
                      (_stoch_k(s, i - 1, p["n"]), _stoch_k(s, i, p["n"]))))
    return bad, len(ent)


def prop_breakout(s, path, p):
    ent = entries(path)
    bad = sum(1 for i in ent if not s[i][1] > max(v for _, v in s[i - p["N"]:i]))
    return bad, len(ent)


def prop_rsi(s, path, p):
    ent = entries(path)
    bad = sum(1 for i in ent if not _rsi_cutler(s, i, p["n"]) < p["lower"])
    return bad, len(ent)


def prop_ma_cross(s, path, p):
    idx = [i for i in range(rs.WARMUP, len(s))]
    bad = sum(1 for i in idx if path[i] != (1 if s[i][1] > _sma_prior(s, i, p["N"]) else 0))
    return bad, sum(1 for i in idx if path[i])


def prop_ma_crossover(s, path, p):
    idx = [i for i in range(rs.WARMUP, len(s))]
    bad = sum(1 for i in idx
              if path[i] != (1 if _sma_prior(s, i, p["fast"]) > _sma_prior(s, i, p["slow"]) else 0))
    return bad, sum(1 for i in idx if path[i])


def prop_bollinger(s, path, p):
    ent = entries(path)
    bad = 0
    for i in ent:
        w = [v for _, v in s[i - p["N"] + 1:i + 1]]
        ma = sum(w) / len(w)
        sd = math.sqrt(sum((x - ma) ** 2 for x in w) / len(w))     # population sd: <= sample sd
        if not s[i][1] > ma + p["k"] * sd:
            bad += 1
    return bad, len(ent)


def _inv_rsi(s, i, p, pos):
    n = p["n"]
    if i < n + 1:
        return 0
    r = _rsi_cutler(s, i, n)
    if not pos and r > p["upper"]:
        return 1
    if pos and r < p["lower"]:
        return 0
    return pos


def mut_ma_cross(s, i, p, pos):
    n = p["N"]
    return 0 if i < n else (1 if s[i][1] < _sma_prior(s, i, n) else 0)


def mut_ma_crossover(s, i, p, pos):
    if i < p["slow"]:
        return 0
    return 1 if _sma_prior(s, i, p["fast"]) < _sma_prior(s, i, p["slow"]) else 0


def mut_bollinger(s, i, p, pos):
    n, k = p["N"], p["k"]
    if i < n + 252:
        return 0
    w = [v for _, v in s[i - n + 1:i + 1]]
    ma = sum(w) / n
    sd = math.sqrt(sum((x - ma) ** 2 for x in w) / n)
    if not pos and s[i][1] < ma - k * sd:            # the stated trigger inverted: a LOWER-band break
        return 1
    if pos and s[i][1] > ma:
        return 0
    return pos


def properties():
    g = {f: BASE_GRIDS[f][1] for f in ("stoch_rsi", "breakout", "rsi_reversion", "ma_cross",
                                        "ma_crossover", "bollinger_squeeze")}
    return {
        "stoch_rsi": ("KU_HYPS: 'oversold cross-up as short-term reversal'", dict(g["stoch_rsi"], entry="cross_up"),
                      prop_stoch, proto_stoch, lambda s, i, p, pos: BASE_SINGLE["stoch_rsi"](s, i, p, pos)),
        "breakout": ("E15a cites Turtle (T8): 'the price exceeding the high'", dict(g["breakout"], tie="strict"),
                     prop_breakout, proto_breakout, lambda s, i, p, pos: BASE_SINGLE["breakout"](s, i, p, pos)),
        "rsi_reversion": ("E15a: entry RSI(n) < lower", g["rsi_reversion"], prop_rsi,
                          BASE_SINGLE["rsi_reversion"], _inv_rsi),
        "ma_cross": ("E15a: entry close > SMA(N), exit close <= SMA(N)", g["ma_cross"], prop_ma_cross,
                     BASE_SINGLE["ma_cross"], mut_ma_cross),
        "ma_crossover": ("KU_HYPS: 'fast average above slow'", g["ma_crossover"], prop_ma_crossover,
                         BASE_SINGLE["ma_crossover"], mut_ma_crossover),
        "bollinger_squeeze": ("KU_HYPS: 'trade the upper-band break'", g["bollinger_squeeze"], prop_bollinger,
                              BASE_SINGLE["bollinger_squeeze"], mut_bollinger),
    }


def run_seed(seed):
    plain = walk(seed)
    copies = {"plain": plain, "stale": stale(plain, seed), "coarse": coarse(plain)}
    res = {}
    for fam, (words, p, prop, twin, plant) in properties().items():
        use = ("stale", "coarse") if fam == "breakout" else ("plain", "stale")
        r = {"words": words, "params": p}
        for c in use:
            s = copies[c]
            if fam in ("ma_cross", "ma_crossover"):
                rs._ema.__defaults__[0].clear()
            tb, tn = prop(s, run_rule(twin, s, p), p)
            pb, pn = prop(s, run_rule(plant, s, p), p)
            r[c] = {"twin_violations": tb, "twin_condition": tn, "plant_violations": pb, "plant_condition": pn}
        plant_caught = any(r[c]["plant_violations"] > 0 for c in use)
        r["I3"] = all(r[c]["twin_violations"] == 0 for c in use) and plant_caught
        r["I4"] = all(r[c]["twin_condition"] >= VACUITY_FLOOR for c in use)
        res[fam] = r
    # I2: corrected forms on every copy they run on
    i2 = {}
    ps = dict(BASE_GRIDS["stoch_rsi"][1], entry="cross_up")
    pb = dict(BASE_GRIDS["breakout"][1], tie="strict")
    i2["stoch_cross_up"] = all(prop_stoch(copies[c], run_rule(proto_stoch, copies[c], ps), ps)[0] == 0
                               for c in ("plain", "stale"))
    i2["breakout_strict"] = all(prop_breakout(copies[c], run_rule(proto_breakout, copies[c], pb), pb)[0] == 0
                                for c in ("stale", "coarse"))
    reps = 0
    s = copies["stale"]
    for i in entries(run_rule(proto_breakout, s, pb)):
        reps += s[i][1] == s[i - 1][1]
    i2["strict_on_repeat"] = reps
    i2["pass"] = i2["stoch_cross_up"] and i2["breakout_strict"] and reps == 0
    return {"properties": res, "I2": i2}


def run_i5():
    out = {}
    with prototype():
        q = ap.derived_params({"family": "stoch_rsi", "instrument": "MCK.US", "interval": "1d"})
        out["intake_current_form"] = q.get("entry") == "cross_up"
        try:
            ap.derived_params({"family": "stoch_rsi", "instrument": "MCK.US", "interval": "1d",
                               "strategy_id": "S-PLANT-1"})
            out["undated_refuses"] = False
        except RuleFormUnpinned:
            out["undated_refuses"] = True
    out["pass"] = out["intake_current_form"] and out["undated_refuses"]
    return out


def main(argv=None):
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--seed-fresh", type=int, default=None)
    ap_.add_argument("--out", default=None)
    a = ap_.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"]) + ([a.seed_fresh] if a.seed_fresh else [])
    i1 = run_i1()
    per_seed = {}
    for sd in seeds:
        per_seed[sd] = run_seed(sd)
        print(sd, {f: (r["I3"], r["I4"]) for f, r in per_seed[sd]["properties"].items()},
              "I2", per_seed[sd]["I2"]["pass"], flush=True)
    i5 = run_i5()
    fams = list(properties())
    verdict = {
        "I1": all(r["pass"] for r in i1),
        "I2": all(per_seed[s]["I2"]["pass"] for s in seeds),
        "I3": {f: all(per_seed[s]["properties"][f]["I3"] for s in seeds) for f in fams},
        "I4": {f: all(per_seed[s]["properties"][f]["I4"] for s in seeds) for f in fams},
        "I5": i5["pass"],
    }
    verdict["PASS"] = (verdict["I1"] and verdict["I2"] and all(verdict["I3"].values())
                       and all(verdict["I4"].values()) and verdict["I5"])
    rep = {"R24": R24, "D": D, "seeds": seeds, "I1_rows": i1, "per_seed": per_seed, "I5": i5,
           "verdict": verdict}
    for r in i1:
        print("I1", r["store"], r["strategy_id"], r["family"], "params_same", r["params_same"],
              "paths_same", r["paths_same"], "hold", r["params_hold_base"], "->", r["params_hold_proto"])
    print("VERDICT", json.dumps(verdict))
    if a.out:
        from adaptive_apex.governance import gate_report
        print("record:", gate_report.write_record(json.dumps(rep, indent=1, default=str) + chr(10), a.out))
    return 0 if verdict["PASS"] else 1


if __name__ == "__main__":
    sys.exit(main())
