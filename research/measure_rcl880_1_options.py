"""R-CL880-1, step 1 of the four steps: each option broken ALONE on our stores (session A9, 2026-11-30).

    py -3.14 -W ignore research/measure_rcl880_1_options.py --live C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod \
        --as-of 2026-11-29 --record-out <scratchpad>/record.json

READ-ONLY on the live tree: it reads `data/loop_state/bg_failures.jsonl`, `bg_passes.jsonl` and
`data/cache/*_daily.csv` as files (never fetches) through the SHIPPED `forward_separation.build_record`,
and writes the full forward record only where `--record-out` says (never `data/health/forward_follow`,
which is the store whose absence the question is about). The summary goes to
`artifacts/rcl880_1_options/step1_<as-of>.json`.

The question (PROVISIONAL R-CL880-1, ledger addendum 1405): part A, what H45's live half reads from the
forward record; part B, what writes the record and when. Each option is read on the same record:

  A1  P  a per-cell forward label (lower 95% bound of the cell's Sharpe above zero, 20+ bars) fed to the
         shipped gate_measurement.measure_gate: the false-negative rate it reports, per gate, beside the
         gate's own refusal rate among the labelled cells, and the labelled positives against the
         2.5% a null record gives.
  A2  D  the shipped `forward_separation.separation` (as built): per gate, state, t, dates.
  A3  M  nothing until a cell matures: the cells at or past a MinTRL depth, and the first date one can.
  A4  S  a Storey (2002) share of non-null cells per side, from per-cell one-sided p-values, lambda 0.5;
         and the same estimator over a seeded bootstrap null (each cell's demeaned returns resampled,
         200 draws), which is what it reads where there is nothing to find.

`--record-in` reads a record an earlier run wrote (`--record-out`) instead of building it again.
  B   the cost of writing the record: wall time and bytes of one run (the schedule options are read
         from this and from the nightly H45.live receipts, counted by the caller).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.health import forward_separation as FS  # noqa: E402
from adaptive_apex.health import gate_measurement as GM  # noqa: E402

Z = 1.96                      # section 43 G6-2's 95% (cited)
MIN_BARS = GM.MEASUREMENT_FLOOR  # 20, H45's ruled floor, used as a per-cell minimum (the 976f85a5 reading)
# MinTRL (Bailey and Lopez de Prado 2012) for an annual Sharpe of 1.0 against 0 at one-sided 95%, normal
# returns: (1.645 * sqrt(252) / 1.0) ** 2 = 682 daily bars. Derived from the formula; the Sharpe of 1.0 is
# the earlier gate's MU_EDGE (scripts/mc_cl880_forward_label.py), chosen a priori there.
MINTRL = int(math.ceil((1.645 * math.sqrt(252.0)) ** 2))


def _cell_stats(fwd):
    xs = [x for _, x in fwd if x is not None and math.isfinite(x)]
    n = len(xs)
    if n < 2:
        return n, None, None
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    if v <= 0:
        return n, m, None
    return n, m, m / math.sqrt(v / n)          # t of the mean: sqrt(n) * Sharpe


def _phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def storey_pi1(pvals, lam=0.5):
    if not pvals:
        return None
    pi0 = sum(1 for p in pvals if p > lam) / ((1.0 - lam) * len(pvals))
    return 1.0 - min(1.0, pi0)


def option_p(cells, gate):
    obs, pos, lab_n, refused_lab = [], 0, 0, 0
    for c in cells:
        p = (c.get("passed") or {}).get(gate)
        if p is None:
            continue
        n, m, t = _cell_stats(c.get("forward") or [])
        if n < MIN_BARS or t is None:
            continue
        lab = (t - Z) > 0                       # lower 95% bound of the mean above zero
        lab_n += 1
        pos += lab
        refused_lab += (not p)
        obs.append(GM.GateObservation(gate=gate, truth_positive=bool(lab), gate_passed=bool(p),
                                      regime="live", source="counterfactual:forward_follow"))
    meas = GM.measure_gate(gate, obs)
    return {"labelled_cells": lab_n, "labelled_positive": pos,
            "null_expects_positive": round(0.025 * lab_n, 1),
            "refusal_rate_among_labelled": (refused_lab / lab_n) if lab_n else None,
            "fn_rate_reported": meas.false_negative_rate, "fp_rate_reported": meas.false_positive_rate}


def option_s(cells, gate):
    side = {True: [], False: []}
    for c in cells:
        p = (c.get("passed") or {}).get(gate)
        if p is None:
            continue
        n, m, t = _cell_stats(c.get("forward") or [])
        if n < MIN_BARS or t is None:
            continue
        side[bool(p)].append(1.0 - _phi(t))     # one-sided p, normal approximation
    r, s = storey_pi1(side[False]), storey_pi1(side[True])
    return {"refused_n": len(side[False]), "passed_n": len(side[True]),
            "pi1_refused": r, "pi1_passed": s}


# The null A4 reads where there is nothing to find. The first draft demeaned each cell and read it once:
# a demeaned cell's t is exactly 0, so every p is 0.5, none exceeds lambda 0.5 and pi1 reads 1.0 -- a
# null that is broken by construction, not a finding. Here each cell's DEMEANED forward returns are
# resampled with replacement (an iid bootstrap under a mean of zero; it keeps each cell's own spread and
# tails, and drops serial dependence -- stated as the limit) and the estimator is read on every draw.
R24 = 20261130        # seed, chosen a priori (the step's date); a fresh seed is the caller's --seed
NULL_DRAWS = 200      # chosen a priori: the 95th percentile of 200 draws is stable to about one draw


def _null_pvals(xs, rng):
    n = len(xs)
    mu = sum(xs) / n
    d = [x - mu for x in xs]
    b = [d[rng.randrange(n)] for _ in range(n)]
    m = sum(b) / n
    v = sum((x - m) ** 2 for x in b) / (n - 1)
    if v <= 0:
        return None
    return 1.0 - _phi(m / math.sqrt(v / n))


def option_s_null(cells, gate, *, seed, draws=NULL_DRAWS):
    import random
    rng = random.Random(seed)
    side = {True: [], False: []}
    for c in cells:
        p = (c.get("passed") or {}).get(gate)
        if p is None:
            continue
        xs = [x for _, x in (c.get("forward") or []) if x is not None and math.isfinite(x)]
        if len(xs) < MIN_BARS or _cell_stats(c.get("forward") or [])[2] is None:
            continue
        side[bool(p)].append(xs)
    out = {}
    for key, flag in (("refused", False), ("passed", True)):
        vals = []
        for _ in range(draws):
            ps = [q for q in (_null_pvals(xs, rng) for xs in side[flag]) if q is not None]
            v = storey_pi1(ps)
            if v is not None:
                vals.append(v)
        vals.sort()
        out[key] = ({"n": len(side[flag]), "draws": len(vals), "mean": sum(vals) / len(vals),
                     "p95": vals[min(len(vals) - 1, int(0.95 * len(vals)))],
                     "share_zero": sum(1 for v in vals if v == 0.0) / len(vals)}
                    if vals else {"n": len(side[flag]), "draws": 0})
    return out


def option_m(cells):
    depth = [len(c.get("forward") or []) for c in cells]
    on = sorted(str(c.get("data_last") or c.get("verdict_on")) for c in cells if c.get("forward"))
    return {"mintrl_bars": MINTRL, "cells_mature": sum(1 for d in depth if d >= MINTRL),
            "max_depth": max(depth) if depth else None,
            "earliest_data_last": on[0] if on else None,
            "first_maturity_bars_from_earliest": MINTRL}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--record-out", default=None)
    ap.add_argument("--record-in", default=None,
                    help="read a record an earlier run of this script wrote, instead of building it (3 h); "
                         "the build's cost is then carried from --cost-from")
    ap.add_argument("--cost-from", default=None, help="the earlier run's summary, for B_cost")
    ap.add_argument("--seed", type=int, default=R24)
    ap.add_argument("--tag", default="", help="CL-1016: a suffix for the summary's name (a corrected record)")
    a = ap.parse_args(argv)
    root = pathlib.Path(a.live)
    if a.record_in:
        body = pathlib.Path(a.record_in).read_text(encoding="utf-8")
        rec = json.loads(body)
        prior = json.loads(pathlib.Path(a.cost_from).read_text(encoding="utf-8")) if a.cost_from else {}
        cost = dict(prior.get("B_cost") or {}, carried_from=str(a.cost_from), record_in=str(a.record_in))
    else:
        if not a.record_out:
            ap.error("--record-out is required when the record is built")
        from adaptive_apex.testing import t0_parity as T0
        t0 = time.perf_counter()
        with T0.bound_aux(root):    # CL-1016: aux-fed rules read root's aux, not the hosting tree's frozen copy
            rec = FS.build_record(root, as_of=a.as_of, run_on=a.as_of)
        secs = time.perf_counter() - t0
        body = json.dumps(rec, sort_keys=True) + "\n"
        from adaptive_apex.governance.gate_report import write_record as _wr
        _wr(body, pathlib.Path(a.record_out))   # outside artifacts/: written plainly (its own docstring)
        cost = {"build_seconds": round(secs, 1), "record_bytes": len(body.encode("utf-8"))}
    cells = rec["cells"]
    depth = sorted(len(c["forward"]) for c in cells)
    q = lambda f: depth[min(len(depth) - 1, int(f * len(depth)))] if depth else None  # noqa: E731
    summary = {
        "question": "R-CL880-1", "step": 1, "as_of": a.as_of, "live_root": str(root),
        "record_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "B_cost": cost, "seed": a.seed, "null_draws": NULL_DRAWS,
        "cells_total": rec["cells_total"], "excluded_and_counted": rec["excluded_and_counted"],
        "depth": {"median": q(0.5), "p75": q(0.75), "p90": q(0.9), "max": depth[-1] if depth else None,
                  "at_least_20": sum(1 for d in depth if d >= 20),
                  "at_least_60": sum(1 for d in depth if d >= 60)},
        "candidate_from": {k: sum(1 for c in cells if c.get("candidate_from") == k)
                           for k in ("judged_object", "derived")},
        "A1_P": {g: option_p(cells, g) for g in FS.LIVE_GATES},
        "A2_D": {g: FS.separation(cells, g) for g in FS.LIVE_GATES},
        "A3_M": option_m(cells),
        "A4_S": {g: {"record": option_s(cells, g), "bootstrap_null": option_s_null(cells, g, seed=a.seed)}
                 for g in FS.LIVE_GATES},
    }
    tag = ("" if a.seed == R24 else f"_seed{a.seed}") + (f"_{a.tag}" if a.tag else "")
    out = REPO / "artifacts" / "rcl880_1_options" / f"step1_{a.as_of}{tag}.json"
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(summary, indent=1, sort_keys=True) + "\n", out)
    print(json.dumps({k: summary[k] for k in ("B_cost", "cells_total", "depth", "A3_M")}, indent=1))
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
