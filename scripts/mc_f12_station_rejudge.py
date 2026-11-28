"""F12 (CL-361 (a+), CL-362 (a)): the re-judge owed at the build, as
pre-registered in research/R-F12-station-four-step.md section 11 (commit
7c623f77, BEFORE this script existed). Build under test: 2a3f3a9c.

Each frozen target (research/f12_station_open/rejudge_targets_2026-11-17.jsonl)
is re-judged by `loop_background.judge_survivor` ITSELF, in the sandbox and
write fence of `scripts/counterfactual_cost_rejudge.py` (scratch pools, the
live pool unreachable), on the cell's series cut at the row's own data date,
in three arms that differ ONLY in the station's arithmetic:

  O  the old form p ln(1+r) and the linear c/2 |d|   (HEAD before 2a3f3a9c)
  P  the constant mix, the interim's scalar as a rate (as built)
  I  the constant mix, each change charged at `cell_cost.kind_interim`
     re-derived at the order's value |d| x E, half per side

V0: arm O must reproduce the row's recorded g1_state and failing door; fewer
than 24 of 32 reproducing VOIDS the flip counts. No clock in a decision, no
randomness.

    py -3.14 scripts/mc_f12_station_rejudge.py --run-on 2026-11-17 [--twice]
        [--plant-old-as-new | --plant-skip-min] [--limit N] [--workers N]
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import tempfile
from multiprocessing import Pool

import subprocess

REPO = pathlib.Path(__file__).resolve().parents[1]
#: The judge runs from the LIVE tree, so every store it reads is the live one
#: (a worktree's data/ is empty; memory and CL-665: read live state through
#: live_root). Its code must be HEAD's: `CODE_PATHS` are proven blob-equal to
#: HEAD before any cell is judged, and the proof rides on the record.
def _live_tree() -> pathlib.Path:
    """The repository's main tree; this tree where git cannot say (an
    import outside a repository, e.g. the commit route's landed-tree check).
    `main` refuses to judge unless `code_proof` holds, so the fallback
    never judges silently on other code."""
    try:
        return pathlib.Path(subprocess.check_output(
            ["git", "-C", str(REPO), "rev-parse", "--path-format=absolute",
             "--git-common-dir"], text=True,
            stderr=subprocess.DEVNULL).strip()).parent
    except (subprocess.CalledProcessError, OSError):
        return REPO


LIVE = _live_tree()
sys.path.insert(0, str(LIVE))
sys.path.insert(0, str(LIVE / "scripts"))
CODE_PATHS = ("scripts/loop_background.py", "scripts/run_specifications.py",
              "scripts/counterfactual_cost_rejudge.py",
              "adaptive_apex/research/spec_ensemble.py",
              "adaptive_apex/research/station_doors.py",
              "adaptive_apex/research/cell_cost.py",
              "adaptive_apex/research/fold_refit.py",
              "adaptive_apex/research/trial_registry.py",
              "adaptive_apex/research/spawn.py")


def code_proof():
    out = {}
    for rel in CODE_PATHS:
        head = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", f"HEAD:{rel}"], text=True).strip()
        live = subprocess.check_output(["git", "-C", str(LIVE), "hash-object", str(LIVE / rel)], text=True).strip()
        out[rel] = head == live
    return out

import counterfactual_cost_rejudge as cf                         # noqa: E402

R24 = {
    "red": [
        "--plant-old-as-new: arm P runs the old form; the O-vs-P identity check "
        "reads RED (P equals O on every reproduced row although CL-362 moves "
        "fractional bars).",
        "--plant-skip-min: arm I is charged its rate without the size function; "
        "the minimum check reads RED (I's charge at a small order equals P's).",
    ],
    "green": ["no flag: V0 as the data says, both checks OK, exit 0"],
    "same_path": "plants set one module flag each, read in the worker",
    "seeds": {"fixed": "none: no randomness (section 11.3)", "fresh": "none"},
}

TARGETS = REPO / "research" / "f12_station_open" / "rejudge_targets_2026-11-17.jsonl"
V0_MIN = 24
BUILD = "2a3f3a9c"
PREREG = "7c623f77"
PLANT = {"old_as_new": False, "skip_min": False}
_W = cf._W


class InterimCharge:
    """Arm I: (a+) applied to the interim's own size function. The round trip
    at value v is `kind_interim(notional_usd=v)` plus the cell's fixed extras
    (its conversion), exactly as the loop composes `cost` at USD 5,000."""

    kind = "interim_per_order"
    equity_dependent = True

    def __init__(self, rt_at, notional=5_000.0):
        self.rt_at = rt_at
        self.notional = notional
        self._memo = {}

    def fraction(self, d, m):
        v = round(abs(d) * self.notional * m, 2)
        if _plant() == "skip_min":
            v = self.notional
        if v not in self._memo:
            self._memo[v] = self.rt_at(max(v, 0.01))
        return self._memo[v] / 2.0 * abs(d)

    def record(self):
        return {"kind": self.kind, "notional": self.notional}


def _plant():
    """The plant reaches the spawned workers by environment (Windows spawns)."""
    return os.environ.get("F12RJ_PLANT")


def _shape_for(lb, family):
    """The shape the loop binds this family to (its effect tables, read)."""
    for eff, fam in dict(lb.EFFECTS).items():
        if fam != family:
            continue
        if eff == "faber_sma":
            return "ma_cross"
        if eff in lb.KU_HYPS:
            return lb.KU_HYPS[eff][0]
        return lb.known_knowns.by_name(eff).shape
    raise KeyError(family)


def _rt_function(lb, sym, spec, run_on, series, cost):
    """The cell's round trip as a function of order value, composed as the
    loop's `prepare_instrument` composes its interim (kind, peers, route,
    share price, both derivations), the extras above the interim held."""
    from adaptive_apex.research import cell_cost as cc
    kind = cc.cost_kind(sym, trade_via=spec.get("trade_via"))
    px = series[-1][1] if series else None
    peers = cc.peer_round_trips(lb.cost_blocks_for(run_on), kind, as_of=run_on)

    def interim(v):
        return cc.kind_interim(
            kind, symbol=sym, as_of=run_on, crypto_rt=lb.CLASS_COST["crypto"],
            equity_rt=lb.DEFAULT_COST, peers=peers, notional_usd=v,
            trade_via=spec.get("trade_via"), share_price_usd=px,
            derive_us=True, derive_non_us=True).round_trip
    extra = cost - interim(5_000.0)
    return (lambda v: interim(v) + extra), extra


def _judge(t, arm):
    from adaptive_apex.research import spec_ensemble as se
    lb, rs = _W["lb"], _W["rs"]
    sym, iv, family = t["instrument"], t["interval"], t["family"]
    run_on = t["run_on"]
    spec = _W["universe"].get(sym)
    if spec is None:
        return {"error": "not in universe"}
    series = _W["get_bars"](spec, interval=iv, fetched_on=run_on, refresh=False)
    series = [b for b in series if b[0] <= t["data_last"]]
    labels = _W["labels"]([{"ts": d, "close": p} for d, p in series])
    candidate = rs.GRIDS[family][1]
    fn = rs.SINGLE[family]
    pos, flips, n = 0, 0, 0
    for i in range(rs.WARMUP, len(series)):
        nxt = fn(series, i, candidate, pos)
        flips += nxt != pos
        pos, n = nxt, n + 1
    trips = (flips / n if n else 0.0) or lb.TURNOVER.get(family, 0.02)
    cost = t["round_trip_bps"] / 1e4
    charge, meta = None, {}
    real_mix = se.constant_mix
    old = arm == "O" or (arm == "P" and _plant() == "old_as_new")
    if old:
        se.constant_mix = lambda p, r: p * r if p else 0.0
    if arm == "I":
        rt_at, extra = _rt_function(lb, sym, spec, run_on, series, cost)
        charge = InterimCharge(rt_at)
        meta = {"rt_at_1000": rt_at(1_000.0), "rt_at_5000": rt_at(5_000.0),
                "extra_held": extra}
    sid = f"S-F12RJ-{t['strategy_id']}-{arm}"
    try:
        strategy = lb.spawn(
            lb.POOL, strategy_id=sid, spawned_on=run_on, shape=_shape_for(lb, family),
            convention_cutoff="2026-08-25", instrument=sym, bar_size=iv,
            origin="mechanism-cited",
            origin_reference=(f"F12 re-judge arm {arm} of {t['strategy_id']} "
                              f"(scratch pool, never counted; prereg {PREREG})"),
            mechanism_stated=True, route="harness", family=family,
            e_fields={**lb.E_COMMON, **lb.E_FIELDS[family]})
        _W["pool_ids"].add(sid)
        final, row = lb.judge_survivor(
            strategy.strategy_id, family, sym, series, labels, cost, trips,
            candidate, run_on, _W["pool_ids"], "F12 re-judge", interval=iv,
            bars_per_year=lb.BARS_PER_YEAR[iv], judged_object=lb.JUDGED_OBJECT,
            fill_plan=lb._judge_fill_plan(sym, series, iv, run_on,
                                          continuous=True),
            order_charge=charge)
    finally:
        se.constant_mix = real_mix
    dv = row.get("g1_door_values") or {}
    return {"g1_state": row.get("g1_state"), "g1_doors": row.get("g1_doors"),
            "door": {k: {"state": v.get("state"), "value": v.get("value"),
                         "threshold": v.get("threshold")}
                     for k, v in dv.items() if isinstance(v, dict)},
            "bars": len(series), "meta": meta}


def _work(job):
    t, arm = job
    from adaptive_apex.research import write_fence
    if not _W.get("proven"):
        return t["strategy_id"], arm, {"error": "isolation not proven"}
    write_fence.arm(cf._fence_roots(_W["scratch_dir"]), coordination=True)
    out, fence = None, None
    try:
        try:
            out = _judge(t, arm)
        except Exception as exc:                         # recorded, never hidden
            out = {"error": f"{type(exc).__name__}: {exc}"[:300]}
        fence = write_fence.disarm()
        if not fence["hermetic"]:
            out = {"error": "NOT HERMETIC", "refused": [str(x)[:200] for x in fence["refused"][:6]],
                   "unmediated": [str(x)[:200] for x in fence["unmediated"][:6]], "withheld": out}
    finally:
        if fence is None:
            write_fence.disarm()
    return t["strategy_id"], arm, out


def _targets(limit):
    rows = [json.loads(x) for x in TARGETS.read_text(encoding="utf-8").splitlines() if x.strip()]
    from adaptive_apex.governance.live_root import live_root
    live = live_root() / "data" / "loop_state" / "bg_failures.jsonl"   # read-only
    want = {r["strategy_id"]: r for r in rows}
    with open(live, encoding="utf-8") as fh:
        for line in fh:
            if '"S-BG' not in line:
                continue
            try:
                r = json.loads(line.strip().strip("\x00"))
            except json.JSONDecodeError:
                continue
            t = want.get(r.get("strategy_id"))
            if t is not None and r.get("run_on") == t["run_on"]:
                t["data_last"] = ((r.get("data") or {}).get("consumed") or {}).get("last")
                t["recorded_doors"] = r.get("g1_doors")
    rows = [r for r in rows if r.get("data_last")]
    return rows[:limit] if limit else rows


def run(run_on, workers, limit):
    targets = _targets(limit)
    scratch = tempfile.mkdtemp(prefix="f12rj_", dir="C:/t")
    jobs = [(t, a) for t in targets for a in ("O", "P", "I")]
    with Pool(workers, initializer=cf._init_worker,
              initargs=(scratch, 0.0, "f12rj", run_on)) as pool:
        res = pool.map(_work, jobs, chunksize=1)
    by = {}
    for sid, arm, out in res:
        by.setdefault(sid, {})[arm] = out
    return targets, by


def score(targets, by):
    rows, repro, flips = [], 0, {"O>P": [], "O>I": [], "P>I": []}
    mix_moved, min_seen, interim_moved = 0, 0, 0
    for t in targets:
        a = by.get(t["strategy_id"], {})
        O, P, I = a.get("O", {}), a.get("P", {}), a.get("I", {})
        door = t["why"].split(":", 1)[1] if ":" in t["why"] else None
        ok = (O.get("g1_state") == t["g1_state"]
              and (door is None or (O.get("g1_doors") or {}).get(door) == "FAILED"))
        repro += ok
        row = {"strategy_id": t["strategy_id"], "cell": f"{t['instrument']} {t['family']} {t['interval']}",
               "why": t["why"], "V0": ok, "O": O.get("g1_state"), "P": P.get("g1_state"),
               "I": I.get("g1_state"), "errors": {k: {"error": v.get("error"), "refused": v.get("refused"),
                              "unmediated": v.get("unmediated"),
                              "withheld": (v.get("withheld") or {}).get("error")}
                          for k, v in a.items() if v.get("error")}}
        if door:
            for k, x in (("O", O), ("P", P), ("I", I)):
                row[f"{k}_door"] = (x.get("door") or {}).get(door)
        row["I_meta"] = I.get("meta")
        if ok:
            for pair, (x, y) in (("O>P", (O, P)), ("O>I", (O, I)), ("P>I", (P, I))):
                if x.get("g1_state") != y.get("g1_state"):
                    flips[pair].append(f"{t['strategy_id']} {x.get('g1_state')}->{y.get('g1_state')}")
                if door and (x.get("g1_doors") or {}).get(door) != (y.get("g1_doors") or {}).get(door):
                    flips[pair].append(f"{t['strategy_id']} {door} "
                                       f"{(x.get('g1_doors') or {}).get(door)}->{(y.get('g1_doors') or {}).get(door)}")
            if json.dumps(O.get("door"), sort_keys=True) != json.dumps(P.get("door"), sort_keys=True):
                mix_moved += 1
            if json.dumps(P.get("door"), sort_keys=True) != json.dumps(I.get("door"), sort_keys=True):
                interim_moved += 1
            m = I.get("meta") or {}
            if m and m.get("rt_at_1000", 0) > m.get("rt_at_5000", 0) + 1e-12:
                min_seen += 1
        rows.append(row)
    void = repro < V0_MIN
    checks = {
        "mix_moves_some_door_value": mix_moved > 0,
        "interim_minimum_seen": min_seen > 0,
        # section 11.3's skip-min plant: "the P->I magnitudes collapse"; added
        # 2026-11-17 after the first clean run, before either plant ran, because
        # the check above reads the size function and cannot see the plant
        "interim_moves_some_door_value": interim_moved > 0,
    }
    return {"build": BUILD, "prereg": PREREG, "targets": len(targets), "V0_reproduced": repro,
            "V0_min": V0_MIN, "VOID": void, "flips": flips if not void else "VOID",
            "checks": checks, "rows": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--twice", action="store_true")
    ap.add_argument("--plant-old-as-new", action="store_true")
    ap.add_argument("--plant-skip-min", action="store_true")
    a = ap.parse_args()
    PLANT["old_as_new"] = a.plant_old_as_new
    PLANT["skip_min"] = a.plant_skip_min
    if a.plant_old_as_new or a.plant_skip_min:
        os.environ["F12RJ_PLANT"] = "old_as_new" if a.plant_old_as_new else "skip_min"
    proof = code_proof()
    if not all(proof.values()):
        print("REFUSED: live code differs from HEAD:", [k for k, v in proof.items() if not v]); return 3
    targets, by = run(a.run_on, a.workers, a.limit)
    rec = score(targets, by)
    rec["live_tree"] = str(LIVE); rec["code_equals_head"] = proof
    rec["head"] = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], text=True).strip()
    if a.twice:
        t2, by2 = run(a.run_on, a.workers, a.limit)
        rec["twice_identical"] = json.dumps(score(t2, by2)["rows"], sort_keys=True) == json.dumps(rec["rows"], sort_keys=True)
    rec["R24"] = R24
    rec["plant"] = os.environ.get("F12RJ_PLANT")
    from adaptive_apex.governance import gate_report
    stem = "mc_f12_station_rejudge_" + a.run_on + (f".planted-{rec['plant']}" if rec["plant"] else "")
    # a --limit run is a harness trial, never the record (written to scratch)
    out_dir = pathlib.Path("C:/t") if a.limit else REPO / "artifacts"
    gate_report.write_record(json.dumps(rec, indent=1, sort_keys=True, default=str),
                             out_dir / (stem + (f".limit{a.limit}" if a.limit else "") + ".json"))
    print(json.dumps({k: v for k, v in rec.items() if k not in ("rows", "R24")}, indent=1, default=str))
    bad = (not all(rec["checks"].values())) or (a.twice and not rec.get("twice_identical"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
