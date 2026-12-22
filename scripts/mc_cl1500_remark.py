"""THE GATE FOR R-CL1500-1 — a T1 leg's drift from the vendor's closes, and its re-mark.

Pre-registered in `research/R-CL1500-1-booked-on-restated-closes.md` section 4
(commit 16da5fa9), and committed ALONE after the function it scores, before any
run. TRIAL 2 (section 7, commit 04471621): C3 draws a fill only on a one-bar
step and must score every path (`c3_scored_paths`, minimum 200 per seed). It imports the SHIPPED `holder_restatement.leg_drift`; nothing is copied.

    py -3.14 scripts/mc_cl1500_remark.py <live root> [--out artifacts/mc_cl1500_remark.json]

ORDER, as pre-registered. (1) Count the deciding inputs `c1_steps` and
`c3_paths` with no equity compared, and write the feasibility block. (2) C1:
HOLD-BTC-USD.CC-1d's re-marked equity on the live store from the 2026-11-10
base. (3) C2: plants P1-P5 through the shipped function. (4) C3: seeded
simulation, seeds 20261222 (fixed) and 20261223 (fresh). Reads the live store
read-only; no clock; the only randomness is the two pre-registered seeds.

Exit code 0 GREEN, 1 RED, 2 misuse or infeasible.
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import prereg_feasibility as PF  # noqa: E402
from adaptive_apex.testing import holder_restatement as hr  # noqa: E402

R24 = "R-CL1500-1 trial 4, pre-registration a5710f3a (trial 3: e9e72fc7 GREEN; trial 2: 04471621 GREEN; trial 1: 16da5fa9 RED)"
SID = "HOLD-BTC-USD.CC-1d"
SER = "BTC-USD.CC|1d"
CACHE = "data/cache/BTC-USD_CC_daily.csv"
#: Pre-registered: the last step of the pre-CL-482 release.
BASE = "2026-11-10"
#: Pre-registered, chosen a priori (section 4).
MIN_C1_STEPS = 20
C3_PATHS = 200
C3_BARS = 60
SEEDS = (20261222, 20261223)
TOL = 1e-9


def _rows(p: pathlib.Path, key: str):
    out = []
    with p.open(encoding="utf-8") as f:
        for line in f:
            if key not in line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue                       # a torn line from a live append
    return out


def _series(p: pathlib.Path):
    pts = []
    for line in p.read_text(encoding="utf-8").splitlines()[1:]:
        d, _, v = line.partition(",")
        try:
            pts.append((d[:10], float(v.split(",")[0])))
        except ValueError:
            continue
    return pts


def live(root: pathlib.Path):
    cons = [r for r in _rows(root / "data/tester/consumed_bars.jsonl", SER)
            if r.get("series") == SER]
    state = [s for s in _rows(root / "data/tester/t1_state.jsonl", SID)
             if s.get("strategy_id") == SID]
    series = _series(root / CACHE)
    return cons, state, series


def c1(cons, state, series):
    now = dict(series)
    base_i = max(i for i, s in enumerate(state) if s.get("last_date") == BASE)
    base_eq = float(state[base_i]["equity"])
    after = state[base_i:]                 # the base row carries the held state in
    booked = {}
    for s in after[1:]:
        for d, e in s.get("bar_equity") or []:
            booked[str(d)] = float(e)
    dates = sorted(d for d in booked if d in now and d > BASE)
    return base_eq, after, booked, dates, now


def c1_score(cons, after, booked, dates, now, base_eq):
    worst, rows = 0.0, []
    for d in dates:
        upto = [s for s in after if (s.get("last_date") or "") <= d]
        g = hr.leg_drift(cons, upto, [(k, v) for k, v in sorted(now.items()) if k <= d])
        rem = booked[d] * math.exp(-g["drift"])
        want = base_eq * now[d] / now[BASE]
        dev = abs(rem / want - 1.0)
        worst = max(worst, dev)
        rows.append({"date": d, "booked": booked[d], "remarked": rem, "final": want,
                     "rel_dev": dev})
    return worst <= TOL, worst, rows


# ------------------------------------------------------------------ C2 plants

def _c(rows):
    return [{"series": "P|1d", "date": d, "prev_date": p, "prev_value": pv, "value": v,
             "trusted": True, "consumed_on": d} for d, p, pv, v in rows]


def _s(last, held, bars, trades=0):
    return {"held": held, "last_date": last, "trades_this_step": trades,
            "bar_equity": [[b, 1.0] for b in bars]}


NOW = [("d1", 100.0), ("d2", 101.0), ("d3", 99.0), ("d4", 102.0)]
HELD = [_s("d1", True, ["d1"]), _s("d2", True, ["d2"]), _s("d3", True, ["d3"]),
        _s("d4", True, ["d4"])]
STALE = _c([("d2", "d1", 100.0, 104.0), ("d3", "d2", 101.0, 99.0), ("d4", "d3", 99.0, 102.0)])
CLEAN = _c([("d2", "d1", 100.0, 101.0), ("d3", "d2", 101.0, 99.0), ("d4", "d3", 99.0, 102.0)])


def c2():
    out = {}
    g = hr.leg_drift(STALE, HELD, NOW)
    out["P1"] = abs(g["drift"] - math.log(104.0 / 101.0)) <= 1e-12
    g = hr.leg_drift(CLEAN, HELD, NOW)
    out["P2"] = g["drift"] == 0.0
    adj = [(d, v * 0.97 if d < "d4" else v) for d, v in NOW]
    g = hr.leg_drift(CLEAN, HELD, adj)
    out["P3"] = g["restated"] == ["d4"] and abs(
        g["drift"] - (math.log(102.0 / 99.0) - math.log(102.0 / (99.0 * 0.97)))) <= 1e-12
    flat = [_s("d1", False, ["d1"]), _s("d2", False, ["d2"]), _s("d3", True, ["d3"], 1),
            _s("d4", True, ["d4"])]
    g = hr.leg_drift(STALE, flat, NOW)
    out["P4"] = g["drift"] == 0.0
    multi = [_s("d1", True, ["d1"]), _s("d3", False, ["d2", "d3"], 1), _s("d4", False, ["d4"])]
    g = hr.leg_drift(STALE, multi, NOW)
    out["P5"] = g["unattributed"] == ["d2", "d3"] and g["drift"] == 0.0
    return all(out.values()), out


# ------------------------------------------------------------------ C3 simulation

def one_path(rng: random.Random, k: int):
    dates = [f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(C3_BARS)]
    px = [100.0]
    for _ in dates[1:]:
        px.append(px[-1] * math.exp(rng.gauss(0.0, 0.03)))
    final = dict(zip(dates, px))
    first = {d: px[i - 1] * (px[i] / px[i - 1]) ** rng.random() if i else px[0]
             for i, d in enumerate(dates)}         # a stale first print
    held, equity, i = rng.random() < 0.5, 1.0, 1
    steps = [{"held": held, "last_date": dates[0], "trades_this_step": 0,
              "bar_equity": [[dates[0], equity]]}]
    cons, exposed_final = [], 1.0
    while i < len(dates):
        n = 1 if rng.random() < 0.7 else min(2, len(dates) - i)
        bars = dates[i:i + n]
        trades, bar_eq = 0, []
        for j, d in enumerate(bars):
            newest = j == n - 1
            v = first[d] if newest else final[d]
            pv = final[dates[i + j - 1]]
            cons.append({"series": "S|1d", "date": d, "prev_date": dates[i + j - 1],
                         "prev_value": pv, "value": v, "trusted": True,
                         "consumed_on": bars[-1]})
            if held:
                equity *= v / pv
                exposed_final *= final[d] / pv
            if n == 1 and rng.random() < 0.2:      # trial 2: fills on one-bar steps only
                held, trades = not held, trades + 1
            bar_eq.append([d, equity])
        steps.append({"held": held, "last_date": bars[-1], "trades_this_step": trades,
                      "bar_equity": bar_eq})
        i += n
    g = hr.leg_drift(cons, steps, sorted(final.items()))
    return g, equity, exposed_final


def c3_paths():
    """Every path per seed, generated before any equity is compared."""
    out = {}
    for seed in SEEDS:
        rng = random.Random(seed)
        out[seed] = [one_path(rng, k) for k in range(C3_PATHS)]
    return out


def c3(paths):
    out = {}
    ok = True
    for seed in SEEDS:
        scored = skipped = 0
        worst, drifts = 0.0, []
        for g, booked, want in paths[seed]:
            if g["unattributed"]:
                skipped += 1
                continue
            scored += 1
            dev = abs(booked * math.exp(-g["drift"]) / want - 1.0)
            worst = max(worst, dev)
            drifts.append(g["drift"])
        holds = scored == C3_PATHS and worst <= TOL
        ok = ok and holds
        out[str(seed)] = {"paths": C3_PATHS, "scored": scored, "unattributed_paths": skipped,
                          "worst_rel_dev": worst, "holds": holds,
                          "booked_drift_mean": sum(drifts) / len(drifts) if drifts else None}
    return ok, out


def run(root: pathlib.Path) -> dict:
    cons, state, series = live(root)
    base_eq, after, booked, dates, now = c1(cons, state, series)
    rec = {"R24": R24, "base": BASE}
    paths = c3_paths()
    scorable = min(sum(1 for g, _b, _w in paths[s] if not g["unattributed"]) for s in SEEDS)
    rec[PF.BLOCK] = PF.require_inputs({
        "c1_steps": PF.times_entry(len(dates), MIN_C1_STEPS),
        "c3_scored_paths": PF.times_entry(scorable, C3_PATHS)})
    ok1, worst1, rows = c1_score(cons, after, booked, dates, now, base_eq)
    rec["C1"] = {"holds": ok1, "worst_rel_dev": worst1, "steps": len(dates),
                 "first": rows[0] if rows else None, "last": rows[-1] if rows else None}
    ok2, plants = c2()
    rec["C2"] = {"holds": ok2, "plants": plants}
    ok3, sims = c3(paths)
    rec["C3"] = {"holds": ok3, "seeds": sims}
    rec["verdict"] = "GREEN" if (ok1 and ok2 and ok3) else "RED"
    return rec


def main(argv):
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    root = pathlib.Path(argv[0])
    out = pathlib.Path(argv[argv.index("--out") + 1]) if "--out" in argv else None
    try:
        rec = run(root)
    except PF.Infeasible as e:
        rec = {"R24": R24, PF.BLOCK: e.block, "verdict": "INFEASIBLE", "why": str(e)}
    text = json.dumps(rec, indent=2, sort_keys=True, default=str)
    print(text)
    if out is not None:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", out)
    return {"GREEN": 0, "RED": 1}.get(rec["verdict"], 2)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
