r"""F02 `GATES-THAT-CANNOT-FAIL` — the cluster's gate (CL-01, 02, 03, 13, 65, 128).

    python scripts/mc_f02_gates.py                 # fast legs: invariants, replay, census
    python scripts/mc_f02_gates.py --judge         # + the REAL judge on planted worlds (slow)
    python scripts/mc_f02_gates.py --judge --fresh # + one fresh seed (the run day)

WHAT IT PROVES, LEG BY LEG
==========================
I1  CL-02 (addendum 622). A RETIRED door cannot move gate 1: over random
    worlds the gate's state is IDENTICAL whatever the drawdown inputs are, and
    the retired record still carries the reading (F28's bad-luck dial).
    PLANT: the pre-622 assembly (the door back in `doors`) — must go RED.
I2  CL-03 (addendum 623). The stale-share door is SHADOW: `gates` is False,
    `would_reject` is exactly `share > 0.25`, and nothing in gate 1 moves with
    the share. PLANTS: a shadow that gates; a bound read with `>=`.
I3  CL-128. The "never" branch FAILS (Bailey & López de Prado 2012 define
    MinTRL only above the threshold), is declared `never`, and the persisted
    pair still hands `holdout_discipline._required_from` an INFINITE
    requirement. PLANT: the refuted repair — a numeric "Sharpe > 0" pair —
    which hands it ZERO and would open an immediate retry. Must go RED.
I4  CL-01 (addendum 621). g2 carries its stamp and the judge's state does not
    move with the creation score. PLANT: a judge that gates on DSR > 0.95.
R   Replay on the LIVE stores: what the fold would have moved on every
    judged row on record (g1 state, judgement, final pass).
C   Census: the stale share on real cached series (dev window, the loop's
    own config) — what the shadow door WOULD reject, measured a priori.
J   --judge: CL-13's question asked of the REAL judge on ONE planted
    population — `loop_background.judge_survivor`, sandboxed by
    `loop_sandbox.redirect_loop_paths` so no planted trial reaches the
    estate's registry — with size (null pass) and power (planted pass), and
    PER-DOOR DISCRIMINATION: each door's fail rate under the null against
    under a planted edge. A door that fails neither, or both equally, is the
    cluster's mechanism measured on the real judge rather than inferred.

R24 = (two-way ratchet, `tools/r24_conformance.py`): each I-leg has a plant
that MUST go RED and a healthy twin on the same path that MUST stay GREEN.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "--plant-retired-door-gates: the pre-622 assembly with drawdown_envelope back in doors must move gate 1 (I1 RED)",
        "--plant-shadow-gates: a stale-share shadow with gates True (I2 RED)",
        "--plant-shadow-geq: the 0.25 bound read with >= instead of > (I2 RED)",
        "--plant-never-numeric-pair: the refuted CL-128 repair, threshold 0 for a 'never' MinTRL, hands holdout_discipline a zero requirement (I3 RED)",
        "--plant-g2-gates: a judge that refuses a pass at DSR <= 0.95 (I4 RED)",
    ],
    "green": [
        "the real assemble: gate 1 state invariant to the drawdown inputs, retired record carries them (I1)",
        "the real stale_share_shadow: gates False, would_reject == share > 0.25 (I2)",
        "the real 'never' branch: FAILED, branch never, _required_from reads inf (I3)",
        "the real judge: state invariant to the creation score, stamp gates False (I4)",
    ],
    "same_path": ("each plant is the shipped function with exactly one ruled "
                  "property reversed, run over the same seeded worlds as its twin"),
    "seeds": {"fixed": [20261008, 20261009], "fresh": "the run day"},
}

ARTIFACT = REPO / "artifacts" / "mc_f02_gates.json"
WORLDS = 400


# ─────────────────────────────────────────────────────────── shared worlds
def _world(rng: random.Random) -> dict:
    """One random gate-1 input set. Every door's input is drawn so each door
    lands in each of its states somewhere across the worlds."""
    def maybe(x, p=0.15):
        return None if rng.random() < p else x
    mintrl = rng.choice([None, math.inf, rng.uniform(50, 3000)])
    return dict(
        observations=rng.randint(30, 2000), min_track_record=mintrl,
        mintrl_reason="holdout Sharpe <= 0" if mintrl == math.inf else "",
        plateau_passed=rng.choice([True, False, None]),
        median_lag_bars=maybe(rng.choice([0.0, 1.0, 5.0])),
        median_hold_bars=maybe(rng.uniform(1, 30)),
        resampled_p95_drawdown=maybe(rng.uniform(0.01, 0.6)),
        drawdown_limit=maybe(rng.uniform(0.01, 0.6)),
        cost_sr_per_year=maybe(rng.uniform(0, 0.5)),
        family_cost_ceiling=maybe(rng.uniform(0, 0.5)),
        kc1_pass=rng.choice([True, False, None]), kc1_ratio=rng.uniform(0, 2),
        kc2_pass=rng.choice([True, False, None]), kc2_ratio=rng.uniform(0, 2),
        kc3_pass=rng.choice([True, False, None]))


# ─────────────────────────────────────────────────────────── I1  CL-02
def _old_assemble(**kw):
    """The pre-622 gate: the retired record put BACK among the doors."""
    from adaptive_apex.research import robustness_gate as rg
    v = rg.assemble(**kw)
    doors = list(v.doors) + list(v.retired_doors)
    failed = [d for d in doors if d.state is rg.DoorState.FAILED]
    unknown = [d for d in doors if d.state is rg.DoorState.CANNOT_EVALUATE]
    state = (rg.DoorState.FAILED if failed else
             rg.DoorState.CANNOT_EVALUATE if unknown else rg.DoorState.PASSED)
    return rg.GateVerdict(state=state, doors=tuple(doors), reason="old",
                          retired_doors=())


def leg_i1(seed: int, plant: bool) -> dict:
    from adaptive_apex.research import robustness_gate as rg
    fn = _old_assemble if plant else rg.assemble
    rng = random.Random(seed)
    moved, carried, n = 0, 0, 0
    for _ in range(WORLDS):
        w = _world(rng)
        a = fn(**w)
        # the SAME world with the drawdown inputs swapped for their opposite
        w2 = dict(w, resampled_p95_drawdown=(None if w["resampled_p95_drawdown"] is not None else 0.9),
                  drawdown_limit=(0.01 if w["drawdown_limit"] is not None else None))
        b = fn(**w2)
        n += 1
        moved += a.state is not b.state
        rec = {d.name: d for d in a.retired_doors}
        carried += ("drawdown_envelope" in rec
                    and rec["drawdown_envelope"].value == w["resampled_p95_drawdown"])
    green = moved == 0 and carried == n
    return {"worlds": n, "state_moved_by_drawdown": moved,
            "retired_record_carried": carried, "green": green}


# ─────────────────────────────────────────────────────────── I2  CL-03
def leg_i2(seed: int, plant: str = "") -> dict:
    from adaptive_apex.research import regime_lag as rl
    rng = random.Random(seed)
    bad, n = 0, 0
    for _ in range(WORLDS):
        rb = rng.randint(0, 400)
        sb = rng.randint(0, rb) if rb else 0
        if rng.random() < 0.1 and rb:
            sb = int(round(rb * rl.STALE_SHARE_BOUND))      # the boundary itself
        m = rl.LagMeasurement(lags=(), unresolved=0, transitions=1,
                              median_lag=0.0, mean_lag=0.0, worst_lag=0,
                              stale_bars=sb, regime_bars=rb)
        rec = rl.stale_share_shadow(m)
        if plant == "gates":
            rec = dict(rec, gates=True)
        if plant == "geq" and rec["value"] is not None:
            rec = dict(rec, would_reject=rec["value"] >= rl.STALE_SHARE_BOUND)
        n += 1
        expect = None if rb == 0 else (sb / rb) > rl.STALE_SHARE_BOUND
        bad += (rec["gates"] is not False) or (rec["would_reject"] != expect)
    return {"worlds": n, "violations": bad, "green": bad == 0}


# ─────────────────────────────────────────────────────────── I3  CL-128
def leg_i3(seed: int, plant: bool) -> dict:
    from adaptive_apex.research import robustness_gate as rg
    from adaptive_apex.research import holdout_discipline as hd
    rng = random.Random(seed)
    bad, n = 0, 0
    for _ in range(WORLDS):
        w = dict(_world(rng), min_track_record=math.inf,
                 mintrl_reason="holdout Sharpe <= 0")
        v = rg.assemble(**w)
        rec = rg.door_records(v.doors)["sample_sufficiency"]
        if plant:   # the refuted repair: a numeric (Sharpe, 0) pair
            rec = dict(rec, value=rng.uniform(-1, 0), threshold=0.0,
                       comparison=">", reason="holdout Sharpe -0.1 > 0")
        req = hd._required_from(rec)
        n += 1
        ok = (rec["state"] == "FAILED" and req == math.inf
              and (plant or rec["branch"] == "never"))
        bad += not ok
    return {"worlds": n, "violations": bad, "green": bad == 0}


# ─────────────────────────────────────────────────────────── I4  CL-01
def leg_i4(seed: int, plant: bool) -> dict:
    from adaptive_apex.research import robustness_gate as rg
    from adaptive_apex.research.creation_score import compute
    from adaptive_apex.research.judge import G5Annotation, judge, g3_predicted_retention, G4Record
    rng = random.Random(seed)
    g1 = rg.assemble(observations=1000, min_track_record=300.0,
                     plateau_passed=True, median_lag_bars=0.0,
                     median_hold_bars=5.0, resampled_p95_drawdown=0.1,
                     drawdown_limit=0.2, cost_sr_per_year=0.05,
                     family_cost_ceiling=0.2, kc1_pass=True, kc1_ratio=1.2,
                     kc2_pass=True, kc2_ratio=0.8, kc3_pass=True)
    g3 = g3_predicted_retention(in_sample_score=1.0, out_of_sample_score=0.5)
    g4 = G4Record(correlation_to_book=None, book_size=0, trivially_passed=True)
    states, stamped, n = set(), 0, 0
    for _ in range(60):
        mu = rng.uniform(-0.002, 0.004)
        held = [rng.gauss(mu, 0.01) for _ in range(400)]
        g2 = compute(held, effective_trials=rng.randint(2, 50),
                     trial_sr_variance=rng.uniform(0.0001, 0.01))
        j = judge(g1=g1, g2=g2, g3=g3, g4=g4,
                  g5=G5Annotation(edge_class="ts_momentum",
                                  historical_fade_rate=None))
        state = j.state.value
        if plant and g2.deflated_sharpe <= 0.95:
            state = "FAILED"
        states.add(state)
        stamped += g2.stamp()["gates"] is False and "RANKING" in g2.role
        n += 1
    green = states == {"PASSED"} and stamped == n
    return {"draws": n, "states": sorted(states), "stamped": stamped,
            "green": green}


# ─────────────────────────────────────────────────────────── R  replay
def leg_replay() -> dict:
    """What the fold moves on every judged row on record."""
    rows = []
    for f in ("bg_passes.jsonl", "bg_failures.jsonl"):
        p = REPO / "data" / "loop_state" / f
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    g1_moved, judgement_moved, final_moved, never = 0, 0, 0, 0
    dd = {"PASSED": 0, "FAILED": 0, "CANNOT_EVALUATE": 0}
    for r in rows:
        d = r.get("g1_doors") or {}
        if not d:
            continue
        if "drawdown_envelope" in d:
            dd[d["drawdown_envelope"]] = dd.get(d["drawdown_envelope"], 0) + 1
        rest = [v for k, v in d.items() if k != "drawdown_envelope"]
        new = ("FAILED" if "FAILED" in rest else
               "CANNOT_EVALUATE" if "CANNOT_EVALUATE" in rest else "PASSED")
        if new != r.get("g1_state"):
            g1_moved += 1
            # a g1 PASSED reaches the judge only with a g2; without one the
            # loop records CANNOT_EVALUATE, which is what these rows carry
            new_j = (r.get("judgement") if new != "PASSED" or
                     r.get("g2_creation_score") is None else "PASSED")
            judgement_moved += new_j != r.get("judgement")
            final_moved += bool(new_j == "PASSED" and r.get("kc4_pass")) != bool(r.get("final_pass"))
        ss = (r.get("g1_door_values") or {}).get("sample_sufficiency") or {}
        never += "MinTRL of inf" in str(ss.get("reason") or "")
    return {"rows": len(rows), "drawdown_door_states": dd,
            "g1_state_moved": g1_moved, "judgement_moved": judgement_moved,
            "final_pass_moved": final_moved,
            "never_rows_relabelled_not_reverdicted": never}


# ─────────────────────────────────────────────────────────── C  census
def leg_census(seed: int, limit: int = 80) -> dict:
    from adaptive_apex.runtime.regime_estimator import filtered_labels, smoothed_labels
    from adaptive_apex.research.regime_lag import measure_lag, stale_share_shadow
    cells = set()
    for f in ("bg_passes.jsonl", "bg_failures.jsonl"):
        p = REPO / "data" / "loop_state" / f
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("instrument") and r.get("interval"):
                cells.add((r["instrument"], r["interval"]))
    cells = sorted(cells)
    random.Random(seed).shuffle(cells)
    per, shares = [], []
    for inst, iv in cells:
        name = f"{inst.replace('.', '_')}_{'daily' if iv == '1d' else iv}.csv"
        p = REPO / "data" / "cache" / name
        if not p.exists():
            continue
        ser = []
        for line in p.read_text(encoding="utf-8").splitlines()[1:]:
            parts = line.split(",")
            if len(parts) >= 2 and parts[1]:
                ser.append((parts[0], float(parts[1])))
        if len(ser) < 400:
            continue
        dev = ser[:int(len(ser) * 0.75)]
        w = [{"ts": d, "close": v} for d, v in dev]
        try:
            rec = stale_share_shadow(measure_lag(filtered_labels(w), smoothed_labels(w)))
        except Exception as exc:                       # noqa: BLE001
            per.append({"cell": f"{inst} {iv}", "raised": type(exc).__name__})
            continue
        per.append({"cell": f"{inst} {iv}", "share": rec["value"],
                    "would_reject": rec["would_reject"],
                    "median_lag": rec.get("median_lag")})
        if rec["value"] is not None:
            shares.append(rec["value"])
        if len(per) >= limit:
            break
    shares.sort()
    q = (lambda f: shares[min(len(shares) - 1, int(f * len(shares)))]) if shares else (lambda f: None)
    return {"cells": len(per), "measured": len(shares),
            "would_reject": sum(1 for r in per if r.get("would_reject")),
            "median_lag_zero": sum(1 for r in per if r.get("median_lag") == 0.0),
            "share_min": shares[0] if shares else None, "share_median": q(0.5),
            "share_p90": q(0.9), "share_max": shares[-1] if shares else None,
            "basis": "dev window (first 75%), the loop's filtered/smoothed labels at registered defaults",
            "per_cell": per}


# ─────────────────────────────────────────────────────────── J  real judge
J_PLAN = ([("NULL", 0.0)] * 8 + [("DRIFT", 0.5)] * 4 + [("DRIFT", 1.0)] * 4
          + [("TREND", 1.0)] * 8)
J_FAMILIES = ("ts_momentum", "breakout")


def leg_judge(seed: int, scratch: Path) -> dict:
    import numpy as np
    import scripts.loop_background as lb
    import scripts.plant_strategies as ps
    import scripts.run_specifications as rs
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    scratch.mkdir(parents=True, exist_ok=True)
    redirect_loop_paths(lb, scratch)
    lb.POOL = scratch / "kc4_pool.jsonl"
    lb.STATE = scratch
    rng = np.random.default_rng(seed)
    bases = ps._bases()
    dates = ps._bdays(ps.N_BARS, ps.END)
    cells = []
    for k, (cls, sh) in enumerate(J_PLAN):
        base = bases[rng.integers(0, len(bases))]
        sigma = float(base.std())
        r = ps._boot(rng, base, ps.N_BARS)
        if cls == "DRIFT":
            r = r + sh * sigma / math.sqrt(ps.ANN)
        elif cls == "TREND":
            mu = sh * sigma / math.sqrt(ps.ANN)
            sign = np.empty(ps.N_BARS); s = 1.0
            for t in range(ps.N_BARS):
                if rng.random() < 1.0 / 120:
                    s = -s
                sign[t] = s
            r = r + mu * sign
        px = 100.0 * np.exp(np.cumsum(r))
        series = [(d, float(v)) for d, v in zip(dates, px)]
        sym = f"F02J-{seed % 10000}-{k:02d}.US"
        labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
        for fam in J_FAMILIES:
            grid, cand = rs.GRIDS[fam]
            fn = rs.SINGLE[fam]; pos = 0; flips = 0; n = 0
            for i in range(rs.WARMUP, len(series)):
                nxt = fn(series, i, cand, pos); flips += (nxt != pos); pos = nxt; n += 1
            sid = f"S-F02J-{seed % 10000}-{k:02d}-{fam[:6].upper()}"
            try:
                final, row = lb.judge_survivor(
                    sid, fam, sym, series, labels, lb.DEFAULT_COST,
                    (flips / n) if n else 0.0, cand, ps.END.isoformat(), set(),
                    "F02 planted control", interval="1d", bars_per_year=252,
                    capture_per_trip_bps=None)
                cells.append({"cls": cls, "sharpe": sh, "family": fam,
                              "final": bool(final), "judgement": row.get("judgement"),
                              "g1_doors": row.get("g1_doors"),
                              "retired": {k2: v.get("state") for k2, v in
                                          (row.get("g1_retired_door_values") or {}).items()},
                              "kc4": row.get("kc4_pass"),
                              "never": (row.get("g1_door_values") or {}).get(
                                  "sample_sufficiency", {}).get("branch") == "never",
                              "stale_share": (row.get("regime_lag_shadow") or {}).get("value"),
                              "would_reject": (row.get("regime_lag_shadow") or {}).get("would_reject"),
                              "g2_gates": (row.get("g2_role") or {}).get("gates")})
            except Exception as exc:                   # noqa: BLE001 — a raise IS a finding
                cells.append({"cls": cls, "sharpe": sh, "family": fam,
                              "final": False, "raised": f"{type(exc).__name__}: {str(exc)[:200]}"})
            print(f"  J {sym} {fam:12s} {cls:5s} -> "
                  f"{'PASS' if cells[-1]['final'] else 'fail'} "
                  f"{cells[-1].get('judgement') or cells[-1].get('raised')}", flush=True)
    return summarise_judge(cells)


def summarise_judge(cells: list) -> dict:
    null = [c for c in cells if c["cls"] == "NULL" and "raised" not in c]
    edge = [c for c in cells if c["cls"] != "NULL" and "raised" not in c]
    doors = sorted({k for c in null + edge for k in (c.get("g1_doors") or {})}
                   | {"drawdown_envelope (retired)"})
    def rate(pop, door, state="FAILED"):
        if not pop:
            return None
        if door.endswith("(retired)"):
            return sum(1 for c in pop if (c.get("retired") or {}).get("drawdown_envelope") == state) / len(pop)
        return sum(1 for c in pop if (c.get("g1_doors") or {}).get(door) == state) / len(pop)
    per_door = {d: {"fail_under_null": rate(null, d), "fail_under_edge": rate(edge, d),
                    "never_fails": (rate(null, d) == 0 and rate(edge, d) == 0)}
                for d in doors}
    # THE RE-SCORE (R3: re-scoring gates the stage): the same cells as the
    # PRE-622 gate would have judged them — the retired record folded back
    # among the doors. Only a cell whose g1 the fold moved can differ.
    moved = []
    for c in cells:
        dd = (c.get("retired") or {}).get("drawdown_envelope")
        if c.get("judgement") == "PASSED" and dd in ("FAILED", "CANNOT_EVALUATE"):
            moved.append({"cls": c["cls"], "sharpe": c["sharpe"], "family": c["family"],
                          "post": "PASSED", "pre": dd, "final": c["final"]})
    by_class = {}
    for c in cells:
        key = f"{c['cls']} {c['sharpe']}"
        b = by_class.setdefault(key, {"cells": 0, "final": 0, "kc4": 0, "raised": 0})
        b["cells"] += 1; b["final"] += c["final"]; b["kc4"] += bool(c.get("kc4"))
        b["raised"] += "raised" in c
    return {"cells": len(cells), "raised": sum("raised" in c for c in cells),
            "size_null_final_pass": (sum(c["final"] for c in null) / len(null)) if null else None,
            "power_edge_final_pass": (sum(c["final"] for c in edge) / len(edge)) if edge else None,
            "by_class": by_class, "per_door": per_door,
            "shadow_would_reject": sum(1 for c in cells if c.get("would_reject")),
            "g2_ever_gates": any(c.get("g2_gates") for c in cells),
            "never_branch_rows": sum(1 for c in cells if c.get("never")),
            "judgement_moved_by_the_fold": moved,
            "final_moved_by_the_fold": sum(1 for m in moved if m["final"]),
            "cells_detail": cells}


# ─────────────────────────────────────────────────────────── main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--judge-all-seeds", action="store_true")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"])
    if a.fresh:
        seeds.append(int(dt.date.today().strftime("%Y%m%d")) + 7)
    out = {"run_on": dt.date.today().isoformat(), "seeds": seeds, "legs": {}}
    red_ok, green_ok, plants_run = True, True, 0
    for s in seeds:
        legs = {
            "I1": (leg_i1(s, False), [leg_i1(s, True)]),
            "I2": (leg_i2(s), [leg_i2(s, "gates"), leg_i2(s, "geq")]),
            "I3": (leg_i3(s, False), [leg_i3(s, True)]),
            "I4": (leg_i4(s, False), [leg_i4(s, True)]),
        }
        for name, (twin, plants) in legs.items():
            green_ok &= twin["green"]
            for p in plants:
                plants_run += 1
                red_ok &= not p["green"]
            out["legs"][f"{name}@{s}"] = {"twin": twin, "plants": plants}
            print(f"{name}@{s}: twin {'GREEN' if twin['green'] else 'RED'}; "
                  f"plants {['RED' if not p['green'] else 'GREEN(!)' for p in plants]}")
    out["replay"] = leg_replay()
    print("replay:", {k: v for k, v in out["replay"].items()})
    out["census"] = leg_census(seeds[0])
    c = out["census"]
    print(f"census: {c['measured']} measured, would_reject {c['would_reject']}, "
          f"share min/med/p90/max {c['share_min']}/{c['share_median']}/{c['share_p90']}/{c['share_max']}")
    if a.judge:
        scratch_root = Path(os.environ.get("F02_SCRATCH", str(REPO / "data" / "plants")))
        out["judge"] = {}
        # ONE fixed seed for the slow leg by default (~1.5 min a cell under
        # load, 48 cells); the fast legs run every seed. Stated, not hidden.
        for s in (seeds if a.judge_all_seeds else seeds[:1]):
            out["judge"][str(s)] = leg_judge(s, scratch_root / f"scratch_f02_{s}")
            j = out["judge"][str(s)]
            print(f"J@{s}: size {j['size_null_final_pass']} power {j['power_edge_final_pass']} raised {j['raised']}")
    verdict = "GREEN" if (red_ok and green_ok and plants_run) else "RED"
    out["verdict"] = (f"{verdict}: {plants_run} plants run, all RED={red_ok}; "
                      f"every twin GREEN={green_ok}")
    print(out["verdict"])
    if not a.no_write:
        ARTIFACT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str),
                            encoding="utf-8")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
