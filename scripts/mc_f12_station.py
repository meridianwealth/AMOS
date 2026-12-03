"""The F12 station gate: the ensemble station as RULED (ledger addendum 814).

Pre-registration: `research/R-F12-station-build.md` §0, committed (cf839b3)
before this gate first ran. Invariants S0-S5, D0, G1 and the B2 decision rule
are read from there; the plants are §0.3's.

AMENDED 2026-11-10 (F147 / CL-584, session adaptive-apex-oneclick-prod-3c,
stated, not silent): F142 put a one-point family (`nr7_close`) into
`EFFECTS`, and the gate raised `EnsembleMisuse` before any verdict on every
promotion since. Its builds now vouch the family's registered grid
(`registered=`, as the judge does), its hand-built B2 ensemble carries the
station's own one-point statement, and a one-member station contributes no
B2 row: the two weightings are one object there, so its difference is zero
by construction and is not evidence. No invariant, threshold or plant moved.

AMENDED 2026-12-03 (F118 / CL-1021, session A7, stated, not silent): S1
reads the station's RULED return form. CL-362 (RATIFIED, ledger 8e7c4dc9;
built 2a3f3a9c, addendum 1291) made the station earn the constant mix
``ln(1 + p(e^r - 1))``, and that build restated S1 in
`tests/test_f12_station.py` as "an inequality plus the form" but left this
gate asserting the superseded identity, so every finished run on a commit
carrying 2a3f3a9c read RED on S1 (research/R-CL990-1-breach-cures-four-steps.md
section 9). S1 is now that same restatement: on every bar the station's gross
is the constant mix of the previous p-bar, computed here from its own formula
(never through `spec_ensemble.constant_mix`), and is never below the weighted
sum of the members' gross streams; the 1e-12 tolerance is 0.2's, carried. A
plant, `--plant-linear-mix`, reverts the station to ``p * r`` and must read S1
RED. No other invariant, threshold or plant moved.

AMENDED 2026-12-03 (F118 / CL-1059, session A7, stated, not silent):
`--plant-overcharged` takes CL-361's `charge` (it raised TypeError from
2026-11-17 on), and `--all-plants` counts a plant as caught only on its RED
verdict line (`_plant_caught`), never on a bare non-zero exit. No invariant
or threshold moved.

    py -3.14 scripts/mc_f12_station.py --run-on 2026-10-20            # gate
    py -3.14 scripts/mc_f12_station.py --run-on 2026-10-20 --twice    # determinism
    py -3.14 scripts/mc_f12_station.py --run-on 2026-10-20 --all-plants
    py -3.14 scripts/mc_f12_station.py --run-on 2026-10-20 --replay   # the live judge, both objects

The real cells are 803's: the 22 `EFFECTS` families on CL-18's five cached
series, every grid member, at each instrument's REGISTERED round trip
(`mc_fit_arms.registered_round_trip`). The merge, the station and the doors
come from their shipped owners (`spec_ensemble`, `station_doors`,
`kill_criteria`); a plant rebinds exactly one of them and restores it.

THE REPLAY (`--replay`) calls `loop_background.judge_survivor` on each real
cell twice — once per judged object — with the trial pool and the loop-state
folder pointed at a scratch directory, so no live store is written. The
holdout discipline and the cross-rule pool are NOT consulted (the judge records
both as such), so the replay measures the OBJECT's effect and nothing else.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import random
import sys
import tempfile
from typing import Dict, List

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.mc_fit_arms as mfa                               # noqa: E402
import scripts.run_specifications as rs                         # noqa: E402
from adaptive_apex.research import spec_ensemble as se          # noqa: E402
from adaptive_apex.research import station_doors as sd          # noqa: E402
from adaptive_apex.research.pbo import sharpe as _sharpe_pb     # noqa: E402
from adaptive_apex.research.trial_clustering import cluster_trials  # noqa: E402
from adaptive_apex.research import trial_registry as tr         # noqa: E402
from adaptive_apex.strategy_testing import kill_criteria as kc  # noqa: E402
from adaptive_apex.testing import forward_holds as fh           # noqa: E402

R24 = {
    "red": [
        "--plant-overcharged: the station's net stream is replaced by the "
        "average of the members' net streams (the pre-CL-326 arithmetic). S2 "
        "still holds (equality), and S2b RED: no real cell is strictly cheaper.",
        "--plant-merge-on-holdout: the merge reads the whole span, holdout "
        "included. S3 RED: perturbing the holdout moves the bets.",
        "--plant-single-linkage: the merge chains. S4 RED: a merged member holds "
        "a pair below the line (the planted chain always, real cells where one "
        "exists).",
        "--plant-ledger-drops-exit-cost: the exposure curve does not charge a "
        "decrease. D0 RED: the curve leaves the ledger's on a 0/1 path.",
        "--plant-intake-blind: the forward hold ignores the judged object. G1 "
        "RED: a station pass is not held.",
        "--plant-linear-mix: the station earns p * r, the arithmetic CL-362 "
        "superseded (F118 / CL-1021). S1 RED: its gross leaves the constant "
        "mix on every bar where 0 < p < 1.",
    ],
    "green": ["the same cells, the same seed, no flag: S0-S5, D0, G1 OK, exit 0."],
    "same_path": (
        "`se.ensemble`, `sd.build`, `se.merge_members`, `kc.build_exposure_curve` "
        "and `fh.hold_reason` are the shipped owners; each plant rebinds ONE of "
        "them at module level and restores it in a finally block, and plant and "
        "twin read the identical real cells at the identical seed."
    ),
    "seeds": {"fixed": [20261020], "fresh": "--seed, run on the day"},
}

FIT_SHARE = 2.0 / 3.0          # 803 §0.1's nested split, fixed there
PERIODS = 252

_ORIG = {"ensemble": se.ensemble, "build": sd.build,
         "merge": se.merge_members, "expo": kc.build_exposure_curve,
         "hold": fh.hold_reason, "mix": se.constant_mix}


def _mix_reference(p: float, r: float) -> float:
    """S1's own statement of CL-362's constant mix, exact at 0 and 1. Written
    here, not read from `spec_ensemble`, so a plant on the shipped function
    cannot move the reference it is checked against (F118 / CL-1021)."""
    if p == 0:
        return 0.0
    if p == 1:
        return r
    return math.log1p(p * math.expm1(r))


def s1_bad_bars(st, logret, member_gross, tol: float = 1e-12) -> int:
    """S1, as restated under CL-362 (F118 / CL-1021): the bars on which the
    station's gross is not the constant mix of the previous p-bar, or falls
    below the weighted sum of its members' gross streams (concavity of the
    log). `member_gross[k][i]` is member k's gross log return on bar i, in
    `single_returns`' alignment; `st.weights` weighs them."""
    bad, prev = 0, 0.0
    for i, g in enumerate(st.gross):
        avg = sum(st.weights[k] * member_gross[k][i] for k in st.members)
        if abs(g - _mix_reference(prev, logret[i])) > tol or g < avg - tol:
            bad += 1
        prev = st.positions[i]
    return bad


# --------------------------------------------------------------- the plants
def _plant_overcharged(member_positions, *, dates, logret, cost, bets=None,
                       weighting=se.WEIGHTING, omitted=(), charge=None):
    # *(2026-12-03, F118 / CL-1059:)* takes and passes `charge`, which CL-361
    # (a+) (2a3f3a9c) added to `se.ensemble`; without it the plant raised
    # TypeError on the first cell and `--all-plants` read the crash as caught.
    st = _ORIG["ensemble"](member_positions, dates=dates, logret=logret,
                           cost=cost, bets=bets, weighting=weighting,
                           omitted=omitted, charge=charge)
    singles = [_ORIG["ensemble"]({k: v}, dates=dates, logret=logret,
                                 cost=cost, omitted={"_": "plant"}, charge=charge).net
               for k, v in member_positions.items()]
    w = [st.weights[k] for k in member_positions]
    net = tuple(sum(wi * s[i] for wi, s in zip(w, singles))
                for i in range(len(dates)))
    return dataclasses.replace(st, net=net)


def _plant_caught(rc: int, stdout: str) -> bool:
    """F118 / CL-1059: a planted run is CAUGHT only when it exited non-zero AND
    printed the gate's RED verdict line. A run that died without a verdict (a
    crash) proves nothing about any invariant, whatever its exit code."""
    lines = [ln.strip() for ln in (stdout or "").splitlines() if ln.strip()]
    verdicts = [ln for ln in lines if ln.startswith(("GREEN:", "RED:"))]
    return rc != 0 and bool(verdicts) and verdicts[-1].startswith("RED:")


def _plant_merge_on_holdout(*a, **k):
    k["merge_span"] = "full"
    return _ORIG["build"](*a, **k)


def _plant_single_linkage(gross, *, line=se.MERGE_LINE, linkage="complete"):
    return _ORIG["merge"](gross, line=line, linkage="single")


def _plant_drops_exit_cost(exposure, closes, cost, force_long_bars=None):
    curve, n = [1.0], 0
    eq = 1.0
    for b in range(1, len(closes)):
        held, new = float(exposure[b - 1]), float(exposure[b])
        move = closes[b] / closes[b - 1] - 1.0 if closes[b - 1] else 0.0
        eq *= 1.0 + held * move
        if new > held:
            eq /= 1.0 + cost / 2.0 * (new - held)
        if held or new:
            n += 1
        curve.append(eq)
    return curve, n


def _plant_linear_mix(p, r):
    return p * r


def _plant_intake_blind(row, **k):
    row = {x: y for x, y in row.items() if x != "judged_object"}
    return _ORIG["hold"](row, **k)


PLANTS = {
    "--plant-overcharged": (se, "ensemble", _plant_overcharged),
    "--plant-merge-on-holdout": (sd, "build", _plant_merge_on_holdout),
    "--plant-single-linkage": (se, "merge_members", _plant_single_linkage),
    "--plant-ledger-drops-exit-cost": (kc, "build_exposure_curve", _plant_drops_exit_cost),
    "--plant-intake-blind": (fh, "hold_reason", _plant_intake_blind),
    "--plant-linear-mix": (se, "constant_mix", _plant_linear_mix),
}


# --------------------------------------------------------------- real cells
def real_cells(run_on: str, cache_dir: str):
    """(label, rule, series, labels, cost, grid, candidate) per real cell."""
    from scripts.loop_background import EFFECTS
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    registered = mfa.registered_round_trip(run_on)
    out, skipped = [], []
    for label in sorted(mfa.CL18_STEMS):
        reg = registered.get(label, {})
        if reg.get("state") != "REGISTERED":
            skipped.append((label, "no registered cost"))
            continue
        series = mfa._cached_series(mfa.CL18_STEMS[label], cache_dir)
        if len(series) < rs.WARMUP + 400:
            skipped.append((label, f"{len(series)} bars"))
            continue
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
        for _fam, rule in EFFECTS:
            grid, candidate = rs.GRIDS[rule]
            out.append((label, rule, series, labels, reg["round_trip"],
                        list(grid), dict(candidate)))
    return out, skipped


def _sharpe(xs):
    return _sharpe_pb(list(xs)) * math.sqrt(PERIODS)


def _paired(diffs):
    n = len(diffs)
    m = sum(diffs) / n
    sd_ = math.sqrt(sum((x - m) ** 2 for x in diffs) / (n - 1)) if n > 1 else 0.0
    se_ = sd_ / math.sqrt(n) if n else 0.0
    return {"n": n, "mean": round(m, 5), "se": round(se_, 5),
            "t": round(m / se_, 2) if se_ else None}


def _chain_world():
    """A planted chained triple: a~b and b~c above the line, a~c below."""
    rng = random.Random(7)
    n = 4000
    z = [rng.gauss(0, 1) for _ in range(n)]

    def corr_to(base, rho):
        return [rho * b + math.sqrt(1 - rho * rho) * rng.gauss(0, 1) for b in base]
    b = corr_to(z, 0.97)
    c = corr_to(b, 0.97)
    return {"a": z, "b": b, "c": c}


def invariants(run_on: str, cache_dir: str, seed: int) -> dict:
    cells, skipped = real_cells(run_on, cache_dir)
    rng = random.Random(seed)
    rec = {"cells": len(cells), "skipped": skipped, "failed": [], "notes": {}}
    s0_bad = s1_bad = s2_bad = s3_bad = s4_bad = s5_bad = d0_bad = 0
    strictly_cheaper = 0
    chains = 0
    merged_bets = merged_one_cluster = 0
    b2_rows = []
    per_cell = []
    for label, rule, series, labels, cost, grid, candidate in cells:
        fn = rs.SINGLE[rule]
        b = sd.build(series, fn, grid, cost=cost, labels=labels, warmup=rs.WARMUP,
                     registered=rs.GRIDS[rule][0])  # F147 / CL-584
        st = b.station
        dates = list(st.dates)
        lr = list(b.logret)
        ckey = sd.member_key(candidate)
        # S0
        one = se.ensemble({ckey: list(b.positions[ckey])}, dates=dates,
                          logret=lr, cost=cost, omitted={"_": "S0 twin"})
        ref = rs.single_returns({label: series}, rule, candidate, cost)
        if len(ref) != len(one.net) or max(abs(x - y) for x, y in zip(ref, one.net)) > 1e-12:
            s0_bad += 1
        # S1 / S2 / S2b
        n_avg = [0.0] * len(dates)
        member_gross = {}
        for k in st.members:
            member_gross[k] = rs.single_returns({label: series}, rule, _params(grid, k), 0.0)
            nk = rs.single_returns({label: series}, rule, _params(grid, k), cost)
            w = st.weights[k]
            for i in range(len(dates)):
                n_avg[i] += w * nk[i]
        # ~~if max(abs(x - y) for x, y in zip(st.gross, g_avg)) > 1e-12:~~
        # *(struck 2026-12-03, F118 / CL-1021: the identity CL-362 superseded;
        # S1 is the ruled form plus the concavity bound, `s1_bad_bars`)*
        if s1_bad_bars(st, lr, member_gross):
            s1_bad += 1
        if any(x < y - 1e-12 for x, y in zip(st.net, n_avg)):
            s2_bad += 1
        if sum(st.net) > sum(n_avg) + 1e-12:
            strictly_cheaper += 1
        # S3: perturb the holdout's prices, rebuild; the bets must not move
        cut = rs.WARMUP + sum(1 for d in dates if d <= b.dated[b.dev_n - 1][0])
        noisy, px = list(series[:cut]), series[cut - 1][1]
        for d, _p in series[cut:]:
            px *= math.exp(rng.gauss(0.0, 0.03))
            noisy.append((d, px))
        b2 = sd.build(noisy, fn, grid, cost=cost, labels=labels, warmup=rs.WARMUP,
                      registered=rs.GRIDS[rule][0])  # F147 / CL-584
        if b2.station.bets != st.bets:
            s3_bad += 1
        # S4 and B1's chaining count, on the development span's gross
        gross_dev = {k: [r for _, r in v[:b.dev_n]] for k, v in b.member_gross.items()}
        for bet in st.bets:
            for i, x in enumerate(bet):
                for y in bet[i + 1:]:
                    r = se._corr(gross_dev[x], gross_dev[y])
                    if r is None or r < se.MERGE_LINE:
                        s4_bad += 1
        if b.single_linkage_bets != st.bets:
            chains += 1
        # S5: the ruled clustering over the members' development NET maps
        cl_in = {k: dict(zip([d for d, _ in b.dated[:b.dev_n]],
                             _net_dev(series, rule, grid, k, cost, labels, b.dev_n)))
                 for k in st.members}
        clustered = cluster_trials(cl_in)
        cluster_of = tr.assign_cluster_ids(clustered, scope=f"F12-{label}-{rule}")
        for bet, _clusters, count in se.bet_trial_counts(st.bets, cluster_of):
            if not 1 <= count <= len(bet):
                s5_bad += 1
            if len(bet) > 1:
                merged_bets += 1
                merged_one_cluster += count == 1
        # D0: the candidate's exposure curve against its ledger curve
        trades, closes = rs.trades_for({label: series}, label, rule, candidate, cost)
        expo = [0.0] * rs.WARMUP + [1.0 if p else 0.0 for p in b.positions[ckey]]
        lc, ln = kc.build_strategy_curve(trades, closes)
        ec, en = kc.build_exposure_curve(expo, closes, cost)
        # RELATIVE, corrected 2026-10-20 by dated strike in the note's §0.2:
        # the first run read RED on nine BTC cells whose equity curves reach
        # the hundreds, where an absolute 1e-12 is below double rounding
        # (largest relative gap 9.3e-15). The KC verdicts must agree too.
        r1 = kc.evaluate_kill_criteria(candidate="d0", validator_asset=label,
                                       trades=trades, closes=closes)
        r2 = kc.evaluate_kill_criteria_exposure(
            candidate="d0", validator_asset=label, exposure=expo,
            closes=closes, cost=cost)
        same_kc = ((r1.kc1_pass, r1.kc2_pass, r1.kc3_evaluated, r1.kc3_pass)
                   == (r2.kc1_pass, r2.kc2_pass, r2.kc3_evaluated, r2.kc3_pass))
        if (ln != en or not same_kc
                or max(abs(x - y) / max(abs(x), 1.0) for x, y in zip(lc, ec)) > 1e-12):
            d0_bad += 1
        # B2: the nested FIT / VALIDATE read, the merge on FIT, holdout unread
        n_fit = int(b.dev_n * FIT_SHARE)
        keep = [i for i, d in enumerate(dates) if d in labels]
        fit_gross = {k: [r for _, r in v[:n_fit]] for k, v in b.member_gross.items()}
        fit_bets = se.merge_members(fit_gross)
        vals = {}
        for wt in se.WEIGHTINGS:
            s_w = se.ensemble({k: list(v) for k, v in b.positions.items()},
                              dates=dates, logret=lr, cost=cost, bets=fit_bets,
                              weighting=wt, omitted=dict(st.omitted))
            filt = [s_w.net[i] for i in keep]
            vals[wt] = _sharpe(filt[n_fit:b.dev_n])
        # F147 / CL-584: on a one-member station the two weightings are one
        # object, so the comparison is vacuous and is not a B2 row.
        if len(st.members) > 1:
            b2_rows.append(vals["bets"] - vals["members"])
        per_cell.append({"instrument": label, "family": rule, "cost": cost,
                         "members": len(st.members), "bets": len(st.bets),
                         "single_linkage_bets": len(b.single_linkage_bets),
                         "fit_bets": len(fit_bets),
                         "validate_members": round(vals["members"], 4),
                         "validate_bets": round(vals["bets"], 4)})
    # S4 on the planted chain: complete linkage must not chain it
    cw = _chain_world()
    for bet in se.merge_members(cw):
        for i, x in enumerate(bet):
            for y in bet[i + 1:]:
                if se._corr(cw[x], cw[y]) < se.MERGE_LINE:
                    s4_bad += 1
    # G1
    row = {"strategy_id": "S-G1", "instrument": "NONE.X",
           "judged_object": {"kind": "station"}}
    g1_ok = fh.AVERAGED_HOLD in (fh.hold_reason(row, root=REPO, void=set()) or "")
    for name, bad in (("S0", s0_bad), ("S1", s1_bad), ("S2", s2_bad),
                      ("S3", s3_bad), ("S4", s4_bad), ("S5", s5_bad), ("D0", d0_bad)):
        rec["notes"][name] = bad
        if bad:
            rec["failed"].append(name)
    rec["notes"]["S2b_strictly_cheaper_cells"] = strictly_cheaper
    if strictly_cheaper == 0:
        rec["failed"].append("S2b")
    rec["notes"]["G1"] = g1_ok
    if not g1_ok:
        rec["failed"].append("G1")
    b2 = _paired(b2_rows)
    rec["B1_single_linkage_differs_cells"] = chains
    rec["S5_merged_bets"] = {"merged": merged_bets, "one_cluster": merged_one_cluster}
    rec["B2"] = {**b2, "rule": "adopt bets only if mean >= +1 se",
                 "adopt_bets": bool(b2["se"] and b2["mean"] >= b2["se"])}
    rec["per_cell"] = per_cell
    return rec


def _params(grid, key):
    return next(p for p in grid if sd.member_key(p) == key)


def _net_dev(series, rule, grid, key, cost, labels, dev_n):
    net = rs.single_returns({"x": series}, rule, _params(grid, key), cost)
    dated = [(series[i][0], net[i - rs.WARMUP]) for i in range(rs.WARMUP, len(series))]
    return [r for d, r in dated if d in labels][:dev_n]


# --------------------------------------------------------------- the replay
def replay(run_on: str, cache_dir: str) -> dict:
    import pathlib
    import scripts.loop_background as lb
    cells, skipped = real_cells(run_on, cache_dir)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="f12_replay_"))
    saved = (lb.POOL, lb.STATE)
    lb.POOL, lb.STATE = tmp / "kc4_pool.jsonl", tmp
    out = {"cells": len(cells), "skipped": skipped, "scratch": str(tmp), "rows": []}
    try:
        pool_ids = set()
        for i, (label, rule, series, labels, cost, grid, candidate) in enumerate(cells):
            pair = {"instrument": label, "family": rule, "cost": cost}
            for obj in ("candidate", "station"):
                sid = f"S-F12R-{obj[:4].upper()}-{i:04d}"
                try:
                    final, row = lb.judge_survivor(
                        sid, rule, label, series, labels, cost, 0.0, candidate,
                        run_on, pool_ids, "F12 replay", interval="1d",
                        bars_per_year=252, judged_object=obj)
                    pair[obj] = {"final": bool(final), "judgement": row["judgement"],
                                 "g1_state": row["g1_state"],
                                 "doors": row["g1_doors"],
                                 "kc4_pass": row["kc4_pass"],
                                 "holdout_sharpe": ((row.get("performance") or {})
                                                    .get("holdout") or {})
                                 .get("sharpe_annualised")}
                except Exception as exc:                # noqa: BLE001
                    pair[obj] = {"raised": f"{type(exc).__name__}: {str(exc)[:200]}"}
            out["rows"].append(pair)
    finally:
        lb.POOL, lb.STATE = saved
    rows = [r for r in out["rows"] if "final" in r.get("candidate", {})
            and "final" in r.get("station", {})]
    def count(f):
        return sum(1 for r in rows if f(r))
    out["summary"] = {
        "judged_both": len(rows),
        "final_candidate": count(lambda r: r["candidate"]["final"]),
        "final_station": count(lambda r: r["station"]["final"]),
        "flips_to_pass": count(lambda r: r["station"]["final"] and not r["candidate"]["final"]),
        "flips_to_fail": count(lambda r: r["candidate"]["final"] and not r["station"]["final"]),
        "judgement_changed": count(lambda r: r["candidate"]["judgement"] != r["station"]["judgement"]),
        "door_changed": {d: count(lambda r, d=d: r["candidate"]["doors"].get(d)
                                  != r["station"]["doors"].get(d))
                         for d in sorted({d for r in rows for d in r["candidate"]["doors"]})},
        "raised": [r for r in out["rows"] if "raised" in r.get("candidate", {})
                   or "raised" in r.get("station", {})][:10],
    }
    return out


# --------------------------------------------------------------- main
def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--cache-dir", default=os.path.join(REPO, "data", "cache"))
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--twice", action="store_true")
    ap.add_argument("--replay", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--artifact", default=None)
    for flag in PLANTS:
        ap.add_argument(flag, action="store_true")
    a = ap.parse_args()

    if a.all_plants:
        import subprocess
        base = [sys.executable, os.path.abspath(__file__), "--run-on", a.run_on,
                "--seed", str(a.seed), "--cache-dir", a.cache_dir]
        results = {"clean": subprocess.run(base, cwd=REPO).returncode}
        # ~~results[flag] = subprocess.run(base + [flag], cwd=REPO).returncode~~
        # ~~bad = [k for k, v in results.items() if (v != 0 if k == "clean" else v == 0)]~~
        # *(struck 2026-12-03, F118 / CL-1059: an exit code cannot tell a caught
        # plant from a crashed one; a plant is caught only on its RED verdict)*
        caught = {}
        for flag in PLANTS:
            p = subprocess.run(base + [flag], cwd=REPO, capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            sys.stdout.write(p.stdout)
            sys.stderr.write(p.stderr)
            results[flag] = p.returncode
            caught[flag] = _plant_caught(p.returncode, p.stdout)
        bad = [k for k, v in results.items() if (v != 0 if k == "clean" else not caught[k])]
        ran = len(results) - 1
        print(f"\nALL PLANTS ({ran} run) — " + "; ".join(f"{k} exit {v}" for k, v in results.items()))
        if bad:
            print(f"  NOT PROVED: {bad}")
            return 1
        print(f"  the clean run is GREEN and all {ran} plants are RED")
        return 0

    planted = [f for f in PLANTS if getattr(a, f.lstrip("-").replace("-", "_"))]
    try:
        for f in planted:
            mod, name, fn_ = PLANTS[f]
            setattr(mod, name, fn_)
        rec = invariants(a.run_on, a.cache_dir, a.seed)
        if a.twice:
            again = invariants(a.run_on, a.cache_dir, a.seed)
            rec["twice_identical"] = (json.dumps(again, sort_keys=True, default=str)
                                      == json.dumps(rec, sort_keys=True, default=str))
            if not rec["twice_identical"]:
                rec["failed"].append("TWICE")
        rep = replay(a.run_on, a.cache_dir) if a.replay and not planted else None
    finally:
        for f in planted:
            mod, name, _ = PLANTS[f]
            setattr(mod, name, _ORIG[{"ensemble": "ensemble", "build": "build",
                                      "merge_members": "merge",
                                      "build_exposure_curve": "expo",
                                      "hold_reason": "hold",
                                      "constant_mix": "mix"}[name]])
    ok = not rec["failed"]
    payload = {"run_on": a.run_on, "seed": a.seed, "planted": planted,
               "invariants": rec, "replay": rep, "R24": R24,
               "verdict": "GREEN" if ok else "RED"}
    n = rec["notes"]
    print(f"cells {rec['cells']} (skipped {len(rec['skipped'])}); "
          + ", ".join(f"{k} {v}" for k, v in n.items()))
    print(f"B1 single linkage differs on {rec['B1_single_linkage_differs_cells']} cells; "
          f"S5 merged bets {rec['S5_merged_bets']}")
    print(f"B2 bets - members on VALIDATE: {rec['B2']}")
    if rep:
        print(f"REPLAY: {json.dumps(rep['summary'], default=str)}")
    print(f"\n{'GREEN' if ok else 'RED'}: {', '.join(rec['failed']) or 'S0-S5, D0, G1 OK'}"
          + (f"  [planted: {', '.join(planted)}]" if planted else ""))
    from adaptive_apex.governance import gate_report
    name = a.artifact or (f"artifacts/mc_f12_station_{a.run_on}"
                          + ("_replay" if rep else "") + ".json")
    if planted:
        name = name.replace(".json", ".planted-" + "-".join(p.lstrip("-") for p in planted) + ".json")
    gate_report.write_record(json.dumps(payload, indent=1, sort_keys=True, default=str), name)
    print(f"record {name}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
