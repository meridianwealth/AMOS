"""F101 / CL-1039 gate: the T2 sizer's deployed flat, replayed into each fill's charge, equals the REAL engine
charging rate + flat; the additive netting it replaces does not.

Pre-registration: `research/R-CL1039-sizer-flat-cross-term.md`, section 10 (sha1 87e2a9d3 of the note as first
written, before any gate or build code). Every path is the REAL `t1_paper.step_paper` (family breakout, N=20,
M=10) on a drawn GBM close series; the replay is the REAL `paper_rate.restated_bar_path`; the sizer is the REAL
`evidence_sizing`. Nothing in the estate is read or written: each world's stores are in a temporary folder.

    py -3.14 scripts/mc_cl1039_flat_replay.py [--seed N] [--worlds 1000] [--plant additive|buys_only|double]
"""
from __future__ import annotations

import argparse, json, math, pathlib, random, sys, tempfile
from datetime import date, timedelta

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "--plant additive: the sizer series is HEAD's (rate replay less fixed_fee_series); I1 must fail",
        "--plant buys_only: the flat is replayed on entries only; I1 must fail",
        "--plant double: the flat is replayed AND netted again; I1 must fail",
    ],
    "green": ["no plant: I1 and I3 hold on every seed; I2 and I4 reported"],
    "same_path": "the same drawn worlds under every plant, plant or not",
    "seeds": {"fixed": [1039, 20261204], "fresh": "--seed, drawn at run time and recorded"},
}
PREREG = "research/R-CL1039-sizer-flat-cross-term.md section 10 (sha1 87e2a9d3), amended 10.1 after void run 1"
BARS = 252 + 160              # amendment 10.1: the rules' WARMUP (scripts/run_specifications.py) plus 160 a-priori trading bars
SIGMA = 0.015                 # a priori: CL-801's daily scale
RATES = (5e-4, 12e-4, 30e-4)  # a priori: a side, spanning the live dials
FLAT_LO, FLAT_HI = 1e-4, 200e-4   # derived from data: live flats 0 to 165.05 bps a side (t2_status 2026-12-04)
TOL_EXACT = 1e-9
TOL_SIZER = 0.5 / 1e4         # a priori, CL-801's sizer tolerance, for the reported I2
JUDGE = "2026-12-04"
SID = "S-1039"
KEY = SID + "|X.US"


def _world(rng):
    p, px = 100.0, []
    for _ in range(BARS):
        p *= math.exp(rng.gauss(0.0, SIGMA) - SIGMA * SIGMA / 2)
        px.append(p)
    d0 = date(2024, 1, 1)
    series = [(str(d0 + timedelta(days=i)), x) for i, x in enumerate(px)]
    rate = rng.choice(RATES)
    flat = math.exp(rng.uniform(math.log(FLAT_LO), math.log(FLAT_HI)))
    return series, rate, flat


def _run(folder, name, series, side_rate):
    from adaptive_apex.testing.t1_paper import step_paper
    s, t = folder / f"{name}_s.jsonl", folder / f"{name}_t.jsonl"
    step_paper(s, t, strategy_id=KEY, family="breakout", instrument="X.US",
               params={"N": 20, "M": 10}, cost_side=5.51 / 1e4,
               start_after="2000-01-01", series=series, side_rate=side_rate)
    return s, t


def _rows(p):
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _rets(path):
    eq = [e for _, e in path]
    return [b / a - 1 for a, b in zip(eq, eq[1:]) if a > 0]


def _additive(PR, ES, state, trades, flat, fill_days):
    path = PR.restated_bar_path(state, trades, SID, judge_day=JUDGE)
    eq = [e for _, e in path]
    fees = ES.fixed_fee_series([d for d, _ in path], fill_days, flat_per_side=flat)
    fees = [f for (a, _b), f in zip(zip(eq, eq[1:]), fees) if a > 0]
    return ES.net_of_fixed_fees(_rets(path), fees), fees


def run_seed(seed, n_worlds, plant):
    """F101 / CL-1384: every world's forward leg runs inside `t0_parity.hermetic_aux`, so the gate reads no
    aux input from the tree it sits beside (CL-699's census). Its one family, breakout, reads none today; the
    seam makes that hold by mechanism, and the verdict was re-run unchanged (research/R-CL1384-gate-aux-pin.md)."""
    from adaptive_apex.testing.t0_parity import hermetic_aux
    with hermetic_aux():
        return _run_seed(seed, n_worlds, plant)


def _run_seed(seed, n_worlds, plant):
    from adaptive_apex.testing import paper_rate as PR
    from adaptive_apex.testing import evidence_sizing as ES
    from adaptive_apex.testing.forward_exposure import bar_path
    from adaptive_apex.testing.telemetry_store import read_shape
    rng = random.Random(seed)
    saved = PR.side_rate_on
    res = {"seed": seed, "worlds": 0, "with_fill": 0, "i1_bad": 0, "i1_max": 0.0, "i3_bad": 0,
           "i2_max_bps": 0.0, "i2_over_tol": 0, "i4_status_moves": 0}
    try:
        for _ in range(n_worlds):
            series, rate, flat = _world(rng)

            def side_rate_on(instrument, day, price, *, known_by=None, registry=None, _r=rate):
                return PR.SideRate(_r, {"status": PR.PRICED, "instrument": instrument, "on": str(day)[:10]})
            PR.side_rate_on = side_rate_on

            def fixed(r):
                return lambda day, price: PR.SideRate(r, {"status": PR.PRICED})
            with tempfile.TemporaryDirectory() as tmp:
                f = pathlib.Path(tmp)
                s, t = _run(f, "store", series, fixed(rate))
                rs, _rt = _run(f, "ref", series, fixed(rate + flat))
                state, trades = _rows(s), read_shape(t, "trade") if t.exists() else []
                ref = _rets(bar_path(_rows(rs), SID))
            res["worlds"] += 1
            if not trades:
                continue
            res["with_fill"] += 1
            days = [r["decided_on"] for r in trades]
            additive, fees = _additive(PR, ES, state, trades, flat, days)
            if plant == "additive":
                got = additive
            elif plant == "buys_only":
                buys = [r for r in trades if (r.get("cost") or {}).get("side") == "buy"]
                # the rate replay, then the flat on entries only: each buy at rate + flat, each sell at the rate
                eqs = dict(PR.restated_bar_path(state, trades, SID, judge_day=JUDGE))
                for r in buys:
                    d = str(r["decided_on"])[:10]
                    fct = (1.0 + rate) / (1.0 + rate + flat)
                    for k in eqs:
                        if k >= d:
                            eqs[k] *= fct
                got = _rets(sorted(eqs.items()))
            else:
                path = PR.restated_bar_path(state, trades, SID, judge_day=JUDGE, flat_per_side=flat)
                got = _rets(path)
                if plant == "double":
                    got = ES.net_of_fixed_fees(got, fees)
            n = min(len(got), len(ref))
            err = max((abs(a - b) for a, b in zip(got[:n], ref[:n])), default=0.0)
            if len(got) != len(ref) or err > TOL_EXACT:
                res["i1_bad"] += 1
            res["i1_max"] = max(res["i1_max"], err)
            e2 = max((abs(a - b) for a, b in zip(additive, ref)), default=0.0)
            res["i2_max_bps"] = max(res["i2_max_bps"], e2 * 1e4)
            res["i2_over_tol"] += e2 > TOL_SIZER
            if plant is None:
                zero = PR.restated_bar_path(state, trades, SID, judge_day=JUDGE, flat_per_side=0.0)
                res["i3_bad"] += zero != PR.restated_bar_path(state, trades, SID, judge_day=JUDGE)
                a = ES.evidence_sizing(additive)
                b = ES.evidence_sizing(got)
                res["i4_status_moves"] += a.status != b.status
    finally:
        PR.side_rate_on = saved
    res["i1_holds"] = res["i1_bad"] == 0
    res["i3_holds"] = res["i3_bad"] == 0
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=1000)
    ap.add_argument("--plant", choices=("additive", "buys_only", "double"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1, 2**32)
    res = dict(run_seed(seed, a.worlds, a.plant), plant=a.plant, prereg=PREREG)
    if a.plant is None:
        res["verdict"] = ("PASS" if res["i1_holds"] and res["i3_holds"] and res["with_fill"] > 0
                          else "FAIL")
    else:
        res["verdict"] = "RED (plant caught)" if not res["i1_holds"] else "GREEN (plant MISSED)"
    text = json.dumps(res, indent=2, sort_keys=True)
    print(text)
    if a.out:
        from adaptive_apex.runtime.durable_replace import write_text
        write_text(pathlib.Path(a.out), text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
