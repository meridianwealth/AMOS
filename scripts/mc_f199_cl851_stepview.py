"""F199 / CL-851 step 4: the gate pre-registered in research/R-F199-pit-replay-proofs.md, Part 5,
step 4a (commit bae1fd7b). The engine that hides future candles: O7, a stepping view, with the
two declared whole-series readers proven by O4/O5.

    py -3.14 scripts/mc_f199_cl851_stepview.py --seed 851      --out artifacts/f199_cl851/gate_seed851.json
    py -3.14 scripts/mc_f199_cl851_stepview.py --seed 20261118 --out artifacts/f199_cl851/gate_seed20261118.json

The view under test is `research/measure_f199_cl851_options.py`'s StepView, carried here
because scripts/ may not import research/ (CL-533). The build replaces it with the shipped engine and re-points this gate.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                      # noqa: E402
from adaptive_apex.research import rule_bench as rb           # noqa: E402
import types                                                  # noqa: E402
import numpy as np                                            # noqa: E402


# ---- the view under test, carried from research/measure_f199_cl851_options.py (byte for byte;
# scripts/ may not import research/, CL-533). The build ships it in adaptive_apex and re-points both.
class FutureRead(Exception):
    pass



class StepView:
    """O7 (step 3's refinement): `s` as it stood at bar i, WITHOUT a copy. len() is i+1,
    a negative index counts from bar i, an index past i raises, and a slice is clipped to bar i.
    `_base` is the whole series, read ONLY by the two cached causal paths (the hybrid the B
    sources describe: compute the whole path once, reveal it bar by bar)."""

    def __init__(self, s, i):
        self._base, self._i = s, i

    def __len__(self):
        return self._i + 1

    def __getitem__(self, k):
        if isinstance(k, slice):
            return [self._base[j] for j in range(*k.indices(self._i + 1))]
        if k < 0:
            k += self._i + 1
            if k < 0:
                raise IndexError("before the first bar")
        if k > self._i:
            raise FutureRead(f"index {k} at bar {self._i}")
        return self._base[k]

    def __iter__(self):
        return (self._base[j] for j in range(self._i + 1))



def _base(s):
    return getattr(s, "_base", s)



def walk(n, seed):
    rng = np.random.default_rng(seed)
    px = 100.0 * np.exp(np.cumsum(rng.normal(0.0003, 0.012, n)))
    import datetime as dt
    d0 = dt.date(2000, 1, 3)
    out, d = [], d0
    for v in px:
        while d.weekday() >= 5:
            d += dt.timedelta(days=1)
        out.append((d.isoformat(), float(v)))
        d += dt.timedelta(days=1)
    return out




# RE-POINTED at the build (F199 / CL-851, as bae1fd7b pre-registered): the view under test is the
# SHIPPED adaptive_apex/research/stepping_view.py; the carried copy above stays for the record of
# the runs made on blob ef4d4278 (d4ae7816, bc40ad9a).
from adaptive_apex.research import stepping_view as _sv          # noqa: E402
m = types.SimpleNamespace(FutureRead=_sv.FutureRead, StepView=_sv.StepView, _base=_sv.base_of, walk=walk)

R24 = {
    "question": ("CL-851: does a stepping view (O7) hide future candles from every shipped family at "
                 "linear cost, and do O4/O5 prove the two declared whole-series readers and aux reads"),
    "plants": [
        "P1 next-bar read s[i+1]", "P2 end read s[-1]", "P3 full-series max normalisation",
        "P4 rare peek at s[i+1] after a >2 sigma past move", "P5 declared whole-series cache that "
        "peeks (centred MA): O4 proof must read moved>0", "P6 future aux row: O5 aux-aware cut must "
        "read moved>0, a price-only cut shown to miss", "P7 second-series (leader) peek",
        "I3 an undeclared whole-series reader: the census must refuse it",
    ],
    "green": ["each plant's honest twin: no raise, identical positions, proof moved=0",
              "I1 every shipped family at every grid point identical under O7"],
    "same_path": ("I1 and I2 run the shipped rs.SINGLE rules; plants run through the same view, the "
                  "same rule_bench.causal and the same rs._aux_at the shipped rules read"),
    "prereg": "bae1fd7b",
}

WORLDS, WORLD_BARS, LEAD = 20, 800, 60
DECLARED = ("_ema", "_vrp_path")      # the two whole-series causal readers (step 3)
AUX_NAME = "f199_cl851_planted_aux"


# ------------------------------------------------------------------ engines
def whole(fn, s, p):
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = fn(s, i, p, pos)
        out.append(pos)
    return out


def sliced(fn, s, p):
    """The causal REFERENCE: the rule handed s[:i+1] (O2), slow and unarguable."""
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s)):
        pos = fn(s[:i + 1], i, p, pos)
        out.append(pos)
    return out


def viewed(fn, s, p, *, lead=None):
    pos, out = 0, []
    for i in range(rs.WARMUP, len(s)):
        if lead is not None:
            p = dict(p, _leader=m.StepView(lead, i))
        pos = fn(m.StepView(s, i), i, p, pos)
        out.append(pos)
    return out


class unwrapped:
    """The declared readers compute on the underlying series (step 3's one unwrap)."""

    def __enter__(self):
        self.e, self.v = rs._ema, rs._vrp_path
        oe, ov = self.e, self.v
        rs._ema = lambda ss, i, n, cache=None: (oe(m._base(ss), i, n) if cache is None
                                                 else oe(m._base(ss), i, n, cache))
        rs._vrp_path = lambda ss, pp: ov(m._base(ss), pp)
        return self

    def __exit__(self, *a):
        rs._ema, rs._vrp_path = self.e, self.v


# ------------------------------------------------------------------ I1, I2
def i1_identity(series_set):
    bad, checked = [], 0
    with unwrapped():
        for fam in sorted(rs.SINGLE):
            fn, g = rs.SINGLE[fam], rs.GRIDS.get(fam)
            grid = list(g[0]) if g else [{}]
            for p in grid:
                for name, s in series_set.items():
                    a = whole(fn, s, dict(p))
                    try:
                        b = viewed(fn, s, dict(p))
                    except Exception as exc:  # noqa: BLE001
                        bad.append({"family": fam, "params": p, "series": name,
                                    "error": f"{type(exc).__name__}: {exc}"})
                        continue
                    d = sum(1 for x, y in zip(a, b) if x != y)
                    checked += 1
                    if d:
                        bad.append({"family": fam, "params": p, "series": name, "differ": d})
    return {"checked": checked, "bad": bad, "pass": not bad}


def i2_cost(s_long):
    rows, bad = {}, []
    half = s_long[:len(s_long) // 2 + rs.WARMUP // 2]
    with unwrapped():
        for fam in sorted(rs.SINGLE):
            fn, g = rs.SINGLE[fam], rs.GRIDS.get(fam)
            p = dict(g[1]) if g else {}
            r = {}
            for tag, s in (("long", s_long), ("half", half)):
                t0 = time.perf_counter(); whole(fn, s, p); tw = time.perf_counter() - t0
                t1 = time.perf_counter(); viewed(fn, s, p); tv = time.perf_counter() - t1
                r[tag] = {"whole_s": round(tw, 4), "view_s": round(tv, 4),
                          "ratio": round(tv / tw, 2) if tw > 0 else None}
            ok_ratio = r["long"]["view_s"] <= max(4 * r["long"]["whole_s"], 0.05)
            lr, hr = r["long"]["ratio"] or 0, r["half"]["ratio"] or 0
            ok_lin = (r["long"]["view_s"] < 0.05) or hr <= 0 or lr <= 1.5 * hr
            r["pass"] = ok_ratio and ok_lin
            rows[fam] = r
            if not r["pass"]:
                bad.append(fam)
    return {"families": rows, "bad": bad, "pass": not bad}


# ------------------------------------------------------------------ I3 census
_DEF = re.compile(r"^def (\w+)\(", re.M)


def census(source: str, declared=DECLARED):
    """Every function that reads the unwrap (`_base(`) must be declared."""
    found, cur = set(), None
    for line in source.splitlines():
        md = _DEF.match(line)
        if md:
            cur = md.group(1)
        if "_base(" in line and cur and not line.lstrip().startswith("def "):
            found.add(cur)
    undeclared = sorted(found - set(declared))
    return {"readers": sorted(found), "undeclared": undeclared, "refused": bool(undeclared)}


# ------------------------------------------------------------------ plants
def _closes(s, i):
    return s[i][1]


def p1(s, i, p, pos):
    return 1 if i + 1 < len(s) and s[i + 1][1] > s[i][1] else 0


def t1(s, i, p, pos):
    return 1 if s[i][1] > s[i - 1][1] else 0


def p2(s, i, p, pos):
    return 1 if s[-1][1] > s[i][1] else 0


def t2(s, i, p, pos):
    return 1 if s[i][1] > s[i - 20][1] else 0


def p3(s, i, p, pos):
    hi = max(v for _, v in s)
    return 1 if s[i][1] / hi > 0.8 else 0


def t3(s, i, p, pos):
    hi = max(s[j][1] for j in range(i - 60, i + 1))
    return 1 if s[i][1] / hi > 0.97 else 0


def _sig(s, i, n=60):
    r = [math.log(s[j][1] / s[j - 1][1]) for j in range(i - n + 1, i + 1)]
    mu = sum(r) / n
    return math.sqrt(sum((x - mu) ** 2 for x in r) / (n - 1)), r[-1]


FIRED = {"n": 0}


def p4(s, i, p, pos):
    sd, last = _sig(s, i)
    if abs(last) > 2 * sd:
        FIRED["n"] += 1
        return 1 if i + 1 < len(s) and s[i + 1][1] > s[i][1] else 0
    return pos


def t4(s, i, p, pos):
    sd, last = _sig(s, i)
    if abs(last) > 2 * sd:
        return 1 if last > 0 else 0
    return pos


def _centred(base, i, k=10):
    w = [base[j][1] for j in range(max(0, i - k), min(len(base), i + k + 1))]
    return sum(w) / len(w)


def _trailing(base, i, k=10):
    w = [base[j][1] for j in range(max(0, i - k), i + 1)]
    return sum(w) / len(w)


def p5(s, i, p, pos):
    return 1 if s[i][1] > _centred(m._base(s), i) else 0


def t5(s, i, p, pos):
    return 1 if s[i][1] > _trailing(m._base(s), i) else 0


def p6(s, i, p, pos):
    aux = rs.load_aux()
    d = s[i + 1][0] if i + 1 < len(s) else s[i][0]
    v, v0 = rs._aux_at(AUX_NAME, d, aux), rs._aux_at(AUX_NAME, s[i - 1][0], aux)
    return 1 if v is not None and v0 is not None and v > v0 else 0


def t6(s, i, p, pos):
    aux = rs.load_aux()
    v, v0 = rs._aux_at(AUX_NAME, s[i][0], aux), rs._aux_at(AUX_NAME, s[i - 1][0], aux)
    return 1 if v is not None and v0 is not None and v > v0 else 0


def p7(s, i, p, pos):
    L = p["_leader"]
    return 1 if i + 1 < len(L) and L[i + 1][1] > L[i][1] else 0


def t7(s, i, p, pos):
    L = p["_leader"]
    return 1 if L[i][1] > L[i - 5][1] else 0


def causal_aux(fn, s, p, *, cuts=20):
    """O5: rule_bench.causal's cut, extended to the planted aux store: every aux row after the
    cut date is moved as the closes are."""
    store = rs.load_aux()
    orig = dict(store[AUX_NAME])
    full = rb.positions(fn, s, p, warmup=rs.WARMUP)
    bars = rb.decision_bars(full, rs.WARMUP, len(s))
    used = bars if len(bars) <= cuts else bars[:: max(1, len(bars) // cuts)]
    moved = 0
    try:
        for cut in used:
            cd = s[cut][0]
            store[AUX_NAME] = {d: (v if d <= cd else v * (0.5 if k % 2 else 1.7))
                               for k, (d, v) in enumerate(sorted(orig.items()))}
            got = rb.positions(fn, rb._changed_future(s, cut), p, warmup=rs.WARMUP, upto=cut + 1)
            if (got[-1] if got else 0) != full[cut - rs.WARMUP]:
                moved += 1
    finally:
        store[AUX_NAME] = orig
    return {"checked": len(used), "moved": moved}


def judge_view_plant(fn, s, p):
    """RED when the view raises FutureRead or neutralises a leak the whole loop shows."""
    a, ref = whole(fn, s, p), sliced(fn, s, p)
    leaks = a != ref
    try:
        b = viewed(fn, s, p)
        raised = None
    except m.FutureRead as fr:
        b, raised = None, str(fr)
    neutral = b is not None and b == ref
    return {"leaks_under_whole": leaks, "raised": raised, "neutralised": neutral,
            "red": leaks and (raised is not None or neutral)}


def judge_view_twin(fn, s, p):
    a = whole(fn, s, p)
    try:
        b = viewed(fn, s, p)
    except Exception as exc:  # noqa: BLE001
        return {"green": False, "error": f"{type(exc).__name__}: {exc}"}
    return {"green": a == b, "differ": sum(1 for x, y in zip(a, b) if x != y)}


def plants(seed):
    worlds = [m.walk(WORLD_BARS, [seed, w]) for w in range(WORLDS)]
    out = {}
    for name, fn, tw in (("P1", p1, t1), ("P2", p2, t2), ("P3", p3, t3), ("P4", p4, t4)):
        rows = []
        for s in worlds:
            FIRED["n"] = 0
            r = judge_view_plant(fn, s, {})
            r["fired"] = FIRED["n"] if name == "P4" else None
            r["twin"] = judge_view_twin(tw, s, {})
            rows.append(r)
        voids = sum(1 for r in rows if not r["leaks_under_whole"])
        out[name] = {"worlds": len(rows), "void": voids,
                     "red": sum(1 for r in rows if r["red"]),
                     "twin_green": sum(1 for r in rows if r["twin"]["green"]),
                     "pass": all(r["red"] for r in rows if r["leaks_under_whole"])
                     and all(r["twin"]["green"] for r in rows) and voids < len(rows),
                     "fired_per_world": [r["fired"] for r in rows] if name == "P4" else None}
    # P5: declared whole-series cache that peeks; the view cannot see it, the O4 proof must
    rows = []
    for s in worlds:
        rows.append({"view_sees": whole(p5, s, {}) != viewed(p5, s, {}),
                     "proof": rb.causal(p5, s, {}, warmup=rs.WARMUP, max_cuts=20),
                     "twin_proof": rb.causal(t5, s, {}, warmup=rs.WARMUP, max_cuts=20)})
    out["P5"] = {"worlds": len(rows), "red": sum(1 for r in rows if r["proof"]["moved"] > 0),
                 "twin_green": sum(1 for r in rows if r["twin_proof"]["moved"] == 0),
                 "view_saw_it": sum(1 for r in rows if r["view_sees"])}
    out["P5"]["pass"] = out["P5"]["red"] == len(rows) and out["P5"]["twin_green"] == len(rows)
    # P6: a future aux row; O5 must catch it, a price-only cut is shown to miss
    rows = []
    store = rs.load_aux()
    try:
        for w, s in enumerate(worlds):
            import numpy as np
            rng = np.random.default_rng([seed, 6, w])
            store[AUX_NAME] = {d: float(v) for (d, _), v in
                               zip(s, np.exp(np.cumsum(rng.normal(0, 0.02, len(s)))))}
            rows.append({"price_only": rb.causal(p6, s, {}, warmup=rs.WARMUP, max_cuts=20),
                         "aux_cut": causal_aux(p6, s, {}),
                         "twin_aux_cut": causal_aux(t6, s, {})})
    finally:
        store.pop(AUX_NAME, None)
    out["P6"] = {"worlds": len(rows),
                 "red": sum(1 for r in rows if r["aux_cut"]["moved"] > 0),
                 "price_only_missed": sum(1 for r in rows if r["price_only"]["moved"] == 0),
                 "twin_green": sum(1 for r in rows if r["twin_aux_cut"]["moved"] == 0)}
    out["P6"]["pass"] = out["P6"]["red"] == len(rows) and out["P6"]["twin_green"] == len(rows)
    # P7: second-series peek, leader passed WHOLE (the engine as recommended) and VIEWED
    rows = []
    for w, s in enumerate(worlds):
        lead = m.walk(WORLD_BARS, [seed, 7, w])
        a = whole(p7, s, {"_leader": lead})
        try:
            b = viewed(p7, s, {"_leader": lead})        # leader whole inside the rule
        except m.FutureRead:
            b = None
        # the causal reference: the leader as it stood at bar i (sliced, O2)
        ref, pos = [], 0
        for i in range(rs.WARMUP, len(s)):
            pos = p7(s[:i + 1], i, {"_leader": lead[:i + 1]}, pos)
            ref.append(pos)
        try:
            vl = viewed(p7, s, {}, lead=lead)
            raised = vl == ref and a != ref          # neutralised (pre-registered RED form)
        except m.FutureRead:
            raised = True
        tw_ok = whole(t7, s, {"_leader": lead}) == viewed(t7, s, {}, lead=lead)
        rows.append({"whole_leader_missed": b is not None and a == b,
                     "viewed_leader_raised": raised, "twin_green": tw_ok})
    out["P7"] = {"worlds": len(rows),
                 "missed_with_whole_leader": sum(1 for r in rows if r["whole_leader_missed"]),
                 "red_with_viewed_leader": sum(1 for r in rows if r["viewed_leader_raised"]),
                 "twin_green": sum(1 for r in rows if r["twin_green"])}
    out["P7"]["pass"] = (out["P7"]["red_with_viewed_leader"] == len(rows)
                         and out["P7"]["twin_green"] == len(rows))
    out["P7"]["overturn_applies"] = out["P7"]["missed_with_whole_leader"] > 0
    return out


def i3_census():
    src = (REPO / "scripts" / "run_specifications.py").read_text(encoding="utf-8")
    shipped = census(src + "\ndef _ema(s, i, n):\n    s = _base(s)\n"
                     "def _vrp_path(s, p):\n    s = _base(s)\n")
    planted = census(src + "\ndef _new_cache(s):\n    return _base(s)\n")
    return {"declared_pass": not shipped["refused"], "plant_refused": planted["refused"],
            "plant_undeclared": planted["undeclared"],
            "pass": (not shipped["refused"]) and planted["refused"]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--bars", type=int, default=2500)
    a = ap.parse_args(argv)
    prices = rs.load_prices()
    real = sorted(prices.get("SPY", {}).items())[-a.bars:]
    walk = m.walk(a.bars, a.seed)
    t = time.perf_counter()
    res = {"R24": R24, "seed": a.seed, "bars": a.bars,
           "real_span": [real[0][0], real[-1][0]],
           "I1": i1_identity({"walk": walk, "spy": real}),
           "I2": i2_cost(walk), "I3": i3_census(), "plants": plants(a.seed)}
    res["green"] = (res["I1"]["pass"] and res["I2"]["pass"] and res["I3"]["pass"]
                    and all(v["pass"] for v in res["plants"].values()))
    res["seconds"] = round(time.perf_counter() - t, 1)
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(res, indent=1, default=str), a.out)
    print(json.dumps({"green": res["green"], "I1": {k: res["I1"][k] for k in ("checked", "pass")},
                      "I1_bad": res["I1"]["bad"][:5], "I2_bad": res["I2"]["bad"],
                      "I3": res["I3"], "plants": {k: {kk: vv for kk, vv in v.items()
                                                       if kk != "fired_per_world"}
                                                  for k, v in res["plants"].items()},
                      "P4_fired": res["plants"]["P4"]["fired_per_world"],
                      "seconds": res["seconds"]}, indent=1, default=str))


if __name__ == "__main__":
    main()
