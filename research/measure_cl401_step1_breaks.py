"""CL-401 / R-CL401-1, step 1 of the four steps (session A1, 2026-12-03): break each option ALONE on our stores.

RESEARCH ONLY. Reads the live stores, writes one JSON record through the governed writer, decides nothing.

It reuses `scripts/measure_cl401_basket_conventions.py` (A10, 2026-11-16) for the members, the common dates,
the development split and the flat side cost, so the groups are the ones that note measured. What it adds,
one break per option, on the DEVELOPMENT window only (no holdout is read):

  (c)  BH, held           the largest member weight at the window end, as a multiple of 1/N
  (b)  M21, every 21 bars  TIMING LUCK: the net Sharpe of M21 on each of the 21 phase offsets (which bar of
                           the 21 is the rebalance day), so the spread a choice nothing justifies buys
  (b)  TR21, 21 tranches   its net Sharpe, total cost, tracking error to J and largest weight; the average of
                           the 21 phases by construction, so it should sit inside the M21 spread
  (a)  no paper route      read from bg_bucket_verdicts.jsonl: how many baskets were ever judged
  all  CROSS-SECTIONAL REVERSION, which A10's note left as "the build's first measurement": per member, the
       AR(1) persistence phi of its log price relative to the group's mean log price, and the variance ratio
       of that relative series at 21 bars (VR21 < 1 is reversion, Lo & MacKinlay's statistic on a spread)
  (b)(3) the membership clause: how many of the group's members today's data gate refuses (would have left)

Usage: py -3.14 research/measure_cl401_step1_breaks.py --live-root PATH [--out artifacts/...json]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import importlib.util
import json
import math
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

_spec = importlib.util.spec_from_file_location("m401", REPO / "scripts" / "measure_cl401_basket_conventions.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

from adaptive_apex.data_vendors.routing import asset_class_of  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated  # noqa: E402
from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS  # noqa: E402


def _sharpe(r, ann):
    sd = float(r.std(ddof=1))
    return float(r.mean()) / sd * math.sqrt(ann) if sd > 0 else None


def _m21_phase(S, side, phase, every=21):
    """1/N, rebalanced on bars where (j + 1 - phase) % every == 0; opening and closing side charged."""
    n, t = S.shape
    w = np.full(n, 1.0 / n)
    out, cost = [], side
    for j in range(t):
        g = w * (1.0 + S[:, j])
        p = g.sum()
        r = p - 1.0
        w = g / p
        if (j + 1 - phase) % every == 0 and j + 1 < t:
            tc = side * float(np.abs(w - 1.0 / n).sum())
            r = (1.0 + r) * (1.0 - tc) - 1.0
            cost += tc
            w = np.full(n, 1.0 / n)
        out.append(r)
    out[0] = (1.0 + out[0]) * (1.0 - side) - 1.0
    out[-1] = (1.0 + out[-1]) * (1.0 - side) - 1.0
    return np.array(out), cost + side


def _tr21(S, side, every=21):
    """21 tranches of 1/(21N) each; tranche k is rebalanced to equal weight on bars j with j % 21 == k."""
    n, t = S.shape
    tr = np.full((every, n), 1.0 / n / every)
    out, cost = [], side
    for j in range(t):
        before = tr.sum()
        tr = tr * (1.0 + S[:, j])[None, :]
        after = tr.sum()
        k = j % every
        if j + 1 < t:
            v = tr[k].sum()
            tc = side * float(np.abs(tr[k] - v / n).sum())
            tr[k] = (v - tc) / n
            after -= tc
            cost += tc / before
        out.append(after / before - 1.0)
    out[0] = (1.0 + out[0]) * (1.0 - side) - 1.0
    out[-1] = (1.0 + out[-1]) * (1.0 - side) - 1.0
    w = tr.sum(0)
    return np.array(out), cost + side, float((w / w.sum()).max())


def _reversion(S):
    """Per member: phi of x = log P_i - mean_i log P (AR(1) by OLS on demeaned x), and VR21 of x's changes."""
    L = np.log1p(S)
    X = np.cumsum(L, axis=1)
    x = X - X.mean(0, keepdims=True)
    phis, vrs = [], []
    for i in range(x.shape[0]):
        a = x[i, :-1] - x[i, :-1].mean()
        b = x[i, 1:] - x[i, 1:].mean()
        phis.append(float((a * b).sum() / (a * a).sum()))
        d1 = np.diff(x[i])
        d21 = x[i, 21:] - x[i, :-21]
        vrs.append(float(d21.var(ddof=1) / (21.0 * d1.var(ddof=1))))
    phis, vrs = np.array(phis), np.array(vrs)
    med = float(np.median(phis))
    return {"phi_median": med, "phi_q25": float(np.quantile(phis, 0.25)), "phi_q75": float(np.quantile(phis, 0.75)),
            "half_life_bars_at_median": (math.log(0.5) / math.log(med)) if 0 < med < 1 else None,
            "vr21_median": float(np.median(vrs)), "vr21_share_below_1": float((vrs < 1).mean()),
            "n_members": int(len(phis))}


def _s8(members):
    """How the measured crypto members sit against section 8's asset groups (`compliance/crypto_screening.py`
    `group_of`: "A" spot route, "B" research only, else not covered). A count, never a screening act."""
    from adaptive_apex.compliance.crypto_screening import AssetNotCoveredBySection8, group_of
    c = collections.Counter()
    for s in members:
        try:
            c[group_of(s.split("-")[0])] += 1
        except AssetNotCoveredBySection8:
            c["not covered"] += 1
    return dict(c)


NULL_SHUFFLES, NULL_SEED = 200, 20261203


def _null(S):
    """The same two statistics with the BARS shuffled jointly (every member's bar j moves together): the
    cross-section of each bar is kept, any dependence through time is destroyed. A phi estimated on a
    demeaned near-unit-root series is biased below 1 in a finite sample (Dickey & Fuller), so the reading is
    the observed median against this null's distribution, not against 1. Seed and count chosen a priori."""
    rng = np.random.default_rng(NULL_SEED)
    phi, vr = [], []
    for _ in range(NULL_SHUFFLES):
        r = _reversion(S[:, rng.permutation(S.shape[1])])
        phi.append(r["phi_median"])
        vr.append(r["vr21_median"])
    phi, vr = np.array(phi), np.array(vr)
    return {"shuffles": NULL_SHUFFLES, "seed": NULL_SEED,
            "phi_median_null_q05": float(np.quantile(phi, 0.05)), "phi_median_null_q50": float(np.median(phi)),
            "vr21_median_null_q05": float(np.quantile(vr, 0.05)), "vr21_median_null_q50": float(np.median(vr))}


def groups_for(live_root: pathlib.Path) -> dict:
    """The measured groups, {(bucket, class): {syms, refused, mem, dates, dev_n, S}}: the cut's members of a
    class that today's gate reads ready, current and 3 years deep, on their common dates, dev window only.
    Hoisted out of `measure` (step 3 reads the same groups); the rule is unchanged."""
    cut = json.loads((live_root / "data/prospecting/bucket_cut_v1.json").read_text(encoding="utf-8"))
    cache = live_root / "data/cache"
    gate = json.loads((live_root / "data/loop_state/bg_data_gate.json").read_text(encoding="utf-8"))["records"]
    groups = {}
    for sym, b in sorted(cut["bucket_of"].items()):
        cls = asset_class_of(sym)
        if cls in M.ANNUAL:
            groups.setdefault((b, cls), []).append(sym)
    out = {}
    for (b, cls), syms in sorted(groups.items()):
        refused = sorted(s for s in syms if not any(
            v.get("ready") for k, v in gate.items() if k.startswith(f"{s}@1d@")))
        data = {s: M._series(cache, s) for s in syms if s not in refused}
        data = {s: d for s, d in data.items() if len(d) >= 61}
        newest = max(max(d) for d in data.values()) if data else ""

        def _days(a, z):
            return (dt.date.fromisoformat(z) - dt.date.fromisoformat(a)).days
        data = {s: d for s, d in data.items() if _days(max(d), newest) <= 10 and _days(min(d), newest) >= 1095}
        if len(data) < 3:
            continue
        dates = sorted(set.intersection(*(set(d) for d in data.values())))
        if len(dates) < 61:
            continue
        mem = sorted(data)
        P = np.array([[data[m][d] for d in dates] for m in mem])
        S = P[:, 1:] / P[:, :-1] - 1.0
        dev_n = boundary_for_dated([(d, 0.0) for d in dates[1:]]).index
        S = S[:, :dev_n]
        out[(b, cls)] = {"syms": syms, "refused": refused, "mem": mem, "dates": dates, "dev_n": dev_n, "S": S}
    return out


def measure(live_root: pathlib.Path) -> dict:
    cut = json.loads((live_root / "data/prospecting/bucket_cut_v1.json").read_text(encoding="utf-8"))
    cache = live_root / "data/cache"
    gate_doc = json.loads((live_root / "data/loop_state/bg_data_gate.json").read_text(encoding="utf-8"))
    gate = gate_doc["records"]
    verdicts = collections.Counter()
    for ln in (live_root / "data/loop_state/bg_bucket_verdicts.jsonl").read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            verdicts[f"{r.get('kind')}:{r.get('verdict')}"] += 1
    rec = {"cut_version": cut.get("version"), "data_gate_run_on": gate_doc.get("run_on"),
           "bucket_verdicts_by_kind": dict(verdicts), "groups": {}}
    for (b, cls), g in groups_for(live_root).items():
        syms, refused, mem, dates, dev_n, S = (g["syms"], g["refused"], g["mem"], g["dates"], g["dev_n"], g["S"])
        side, ann = SIDE_COST_BY_CLASS[cls], M.ANNUAL[cls]
        L = np.log1p(S)
        j = np.expm1(L.mean(0))
        phases = [_sharpe(_m21_phase(S, side, ph)[0], ann) for ph in range(21)]
        tr, tr_cost, tr_maxw = _tr21(S, side)
        wend = np.cumprod(1 + S, axis=1)[:, -1]
        rec["groups"][f"{b}:{cls}"] = {
            "n_members": len(mem), "refused_by_data_gate_today": len(refused), "cut_members": len(syms),
            "dev_bars": int(dev_n), "dev_first": dates[1], "dev_last": dates[dev_n], "side_cost": side,
            "BH_max_weight_x_1_over_N": float((wend / wend.sum()).max() * len(mem)),
            "M21_phase_sharpe": {"min": min(phases), "max": max(phases), "spread": max(phases) - min(phases),
                                 "phase0": phases[0], "all": phases},
            "TR21": {"sharpe": _sharpe(tr, ann), "cost_total": tr_cost, "max_weight_x_1_over_N": tr_maxw * len(mem),
                     "te_vs_J_ann": float((tr - j).std(ddof=1) * math.sqrt(ann))},
            "reversion": _reversion(S),
            "reversion_null": _null(S),
            "section8_groups_of_members": _s8(mem) if cls == "crypto" else None,
        }
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    text = json.dumps(measure(pathlib.Path(a.live_root)), indent=2, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
