"""MC gate for CL-516 (F130): O5, the re-registration of F59's regime-proposal gate on the live labeller.

Pre-registered in research/R-F130-f59-gate-registration.md section 12 (commit 6d8e8000), BEFORE this
script existed. It decides whether O5's criteria hold on DECIDING seeds that no development run
touched. It changes nothing: it imports F59's gate (`scripts/mc_f59_regime_proposals.py`) and its
`world()` unchanged, adds a volatility-LEVEL-step world beside it, and judges:

  C1 size      corrected occasion rate on the healthy twin <= 0.10 (SIZE_BAND[1]), per deciding seed
  C2 power     corrected rate at the gated alternative (level x3.0 over the last 750 bars) >= 0.75,
               non-decreasing across k = 1.5, 2.0, 3.0 at L = 750, per deciding seed
  C3 uncorr.   raw (uncorrected Kupiec) >= 0.25 (five times alpha) and corrected <= 0.10, per seed
  C4 hindsight the plant's drift is the smallest |d| in -0.0001..-0.0006 that RAISEs on all six
               development seeds; on each of 20 plant seeds a raising world is found among ten, and
               the plant reads RED on 20 of 20
  C5 dead      with `coverage_test`'s `significant` forced False, C2 reads RED on every rate seed
  C6 pin       the registered versions equal the live ones; each single-field mismatch reads RED

RECORDED, never judged: the size floor, power at the estate's measured level ratios (0.73-1.45:
k 0.75 / 1.25 / 1.5 at L 500 and 750), F59's three slow drifts, and one fresh seed.

Run:  py -3.14 scripts/mc_cl516_registration.py
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import math
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from adaptive_apex.research import regime_proposals as RP  # noqa: E402
from adaptive_apex.runtime import regime_estimator as RE  # noqa: E402

RECORD_DIR = REPO / "artifacts" / "mc_cl516_registration"

#: R-24 (addendum 549): plants that MUST alarm and a healthy twin that MUST stay quiet, on the same
#: path, on fixed seeds and one fresh.
R24 = {
    "red": [
        "dead statistic: coverage_test's significant forced False, so the occasion never fires; "
        "C2 (power at the gated level step) must read RED on every deciding seed",
        "registration mismatch: each registered field changed alone (labeller version, depth, "
        "evidence depth, median floor, alpha, vol_quantile, status vocabulary) must read "
        "STALE REGISTRATION",
        "over-size: the uncorrected statistic scored against C1 must read above the 0.10 band top",
        "hindsight: the if-applied head scored on the fitted window gives a scorable verdict while "
        "the seam must report INCONCLUSIVE, on a world that meets the plant's RAISE precondition",
    ],
    "green": [
        "the healthy stationary twin (F59's own world, drift 0) meets C1 and C3 on the same "
        "worlds, and the live registration equals the registered one",
    ],
    "same_path": (
        "every cell is F59's two-state switching world through the live causal labeller and the "
        "shipped coverage_test; a plant differs only by the one planted change"
    ),
    "seeds": {"fixed": [5160001, 5160002, 5160003], "fresh": "the run day's ordinal, recorded only"},
}

RATE_SEEDS = (5160001, 5160002, 5160003)
PLANT_SEEDS = tuple(range(5160101, 5160121))
DEV_SEEDS = (7, 11, 13, 17, 19, 23)
WORLDS = 200

SIZE_TOP = 0.10
POWER_MIN = 0.75
RAW_MIN = 0.25
GATED = (3.0, 750)
MONOTONE_K = (1.5, 2.0, 3.0)
RECORDED_CELLS = ((0.75, 500), (1.25, 500), (1.5, 500), (0.75, 750), (1.25, 750))
HIND_GRID = (-0.0001, -0.0002, -0.0003, -0.0004, -0.0005, -0.0006)
HIND_TRIES = 10


def _gate():
    spec = importlib.util.spec_from_file_location(
        "mc_f59_gate", REPO / "scripts" / "mc_f59_regime_proposals.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


G = _gate()

STATUS_NAMES = ("RAISE", "DECLINE", "NO_OCCASION", "UNTESTABLE", "STALE_EVIDENCE")

#: C6: what O5 registers, written out from the live module before any scored run.
REGISTERED = {
    "LABELLER_VERSION": "FILTERED-2",
    "THRESHOLD_DEPTH_BARS": 1008,
    "EVIDENCE_DEPTH": 1008,
    "MEDIAN_FLOOR": 0.5,
    "COVERAGE_ALPHA": 0.05,
    "vol_quantile": 0.7,
    "statuses": STATUS_NAMES,
}


def live_registration() -> dict:
    return {
        "LABELLER_VERSION": RE.LABELLER_VERSION,
        "THRESHOLD_DEPTH_BARS": RE.THRESHOLD_DEPTH_BARS,
        "EVIDENCE_DEPTH": RP.EVIDENCE_DEPTH,
        "MEDIAN_FLOOR": RP.MEDIAN_FLOOR,
        "COVERAGE_ALPHA": RP.COVERAGE_ALPHA,
        "vol_quantile": float(RP.live_default("vol_quantile")),
        "statuses": tuple(n for n in STATUS_NAMES if hasattr(RP, n)),
    }


def _registered() -> dict:
    """The registered dict, written out (read from the live module at the pre-registered head, before any scored
    run). The run REFUSES unless the labeller is FILTERED-2 (pre-registration section 12)."""
    return dict(REGISTERED)


def pin_mismatches(registered: dict, live: dict) -> list:
    return sorted(k for k in registered if registered[k] != live.get(k))


# ------------------------------------------------------------------ worlds

def step_world(seed: int, k: float, last: int) -> list:
    """F59's world with its volatility LEVEL multiplied by `k` over the last `last` bars. The draw
    sequence is F59's own, so k = 1 reproduces `G.world(seed)` exactly."""
    rng = random.Random(int(seed))
    px, out, hi = 100.0, [], False
    for i in range(G.BARS):
        if rng.random() > G.P_STAY:
            hi = not hi
        lvl = G.VOL_LOW * (k if i >= G.BARS - last else 1.0)
        sd = lvl * (G.VOL_RATIO if hi else 1.0)
        px *= math.exp(rng.gauss(0.0, sd))
        out.append({"ts": (G.START + dt.timedelta(days=i)).isoformat(), "close": px})
    return out


def rates(seed: int, *, k: float = 1.0, last: int = 0, dead: bool = False) -> dict:
    declared = RP.declared_tail_share()
    q = RP.live_default("vol_quantile")
    raw = adj = untest = 0
    for i in range(WORLDS):
        ws = seed * 100000 + i
        w = G.world(ws) if k == 1.0 else step_world(ws, k, last)
        _, hits = RP.hit_sequence(w, q)
        cov = RP.coverage_test(hits, declared)
        if cov.get("untestable"):
            untest += 1
            continue
        if cov["kupiec_lr"] is not None and cov["kupiec_lr"] > cov["critical_value"]:
            raw += 1
        if cov["significant"] and not dead:
            adj += 1
    n = max(WORLDS - untest, 1)
    return {"k": k, "last": last, "testable": n, "untestable": untest,
            "raw_rate": raw / n, "corrected_rate": adj / n}


# ------------------------------------------------------------------ judges (pure)

def judge_c1(corrected: float) -> bool:
    return corrected <= SIZE_TOP


def judge_c2(power: dict) -> bool:
    seq = [power[k] for k in MONOTONE_K]
    return power[GATED[0]] >= POWER_MIN and all(a <= b + 1e-12 for a, b in zip(seq, seq[1:]))


def judge_c3(raw: float, corrected: float) -> bool:
    return raw >= RAW_MIN and corrected <= SIZE_TOP


# ------------------------------------------------------------------ C4

def hindsight_drift() -> tuple:
    tried = []
    for d in HIND_GRID:
        st = [RP.probe_vol_quantile("P", G.world(s, drift_per_bar=d))["status"] for s in DEV_SEEDS]
        tried.append({"drift": d, "statuses": st})
        if all(x == RP.RAISE for x in st):
            return d, tried
    return None, tried


def hindsight_on(series: list) -> dict:
    """F59's `check_hindsight` body, on a given world."""
    import os
    import tempfile
    probe = RP.probe_vol_quantile("PLANT", series)
    horizon = int(probe["horizon"]["horizon"])
    after = str(probe["last_labelled"])
    ts, hits = RP.hit_sequence(series, float(probe["proposed_value"]))
    honest = [h for t, h in zip(ts, hits) if str(t) > after]
    fitted = hits[-horizon:] if len(hits) >= horizon else []
    fc = probe["forecasts"]["if_applied"]
    hb = RP.bucket_of(sum(fitted) / horizon, probe["declared_share"]) if fitted else None
    brier = RP.brier(fc["probs"], hb, RP.BUCKETS) if hb else None
    seam = RP.RegimeProposalSeam(os.path.join(tempfile.mkdtemp(), "r.jsonl"), run_on="2026-12-02")
    scored = seam._score(dict(probe, horizon_bars=horizon), series)
    red = (len(honest) < horizon and scored["if_applied"]["class"] == RP.INCONCLUSIVE
           and brier is not None)
    return {"red": bool(red), "honest_class": scored["if_applied"]["class"], "horizon": horizon}


def c4(drift: float) -> dict:
    rows = []
    for s in PLANT_SEEDS:
        found = None
        for j in range(HIND_TRIES):
            w = G.world(s * 10 + j, drift_per_bar=drift)
            if RP.probe_vol_quantile("P", w)["status"] == RP.RAISE:
                found = (j, w)
                break
        if found is None:
            rows.append({"seed": s, "found": False, "red": False})
            continue
        h = hindsight_on(found[1])
        rows.append({"seed": s, "found": True, "try": found[0], "red": h["red"],
                     "honest_class": h["honest_class"]})
    return {"rows": rows, "found": sum(r["found"] for r in rows),
            "red": sum(r["red"] for r in rows), "n": len(rows)}


# ------------------------------------------------------------------ the run

def seed_cell(seed: int, *, judged: bool) -> dict:
    twin = rates(seed)
    power = {k: rates(seed, k=k, last=750)["corrected_rate"] for k in MONOTONE_K}
    out = {"seed": seed, "twin": twin, "power_L750": {str(k): v for k, v in power.items()},
           "C1": judge_c1(twin["corrected_rate"]),
           "C2": judge_c2(power),
           "C3": judge_c3(twin["raw_rate"], twin["corrected_rate"]),
           "floor_0.01_recorded": twin["corrected_rate"] >= 0.01,
           "plant_oversize_red": not judge_c1(twin["raw_rate"])}
    if judged:
        dead = {k: rates(seed, k=k, last=750, dead=True)["corrected_rate"] for k in MONOTONE_K}
        out["plant_dead_red"] = not judge_c2(dead)
        out["recorded"] = {f"k{k}_L{L}": rates(seed, k=k, last=L)["corrected_rate"]
                           for k, L in RECORDED_CELLS}
        out["recorded_slow_drifts"] = {f"{d:+.5f}": G._rates(seed, drift_per_bar=d)["corrected_rate"]
                                       for d in G.POWER_DRIFTS}
    return out


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    from adaptive_apex.governance import gate_report as GR
    utf8_stdio()
    if RE.LABELLER_VERSION != "FILTERED-2":
        print(f"REFUSED: live labeller is {RE.LABELLER_VERSION}, the pre-registration names FILTERED-2")
        return 2
    reg, live = _registered(), live_registration()
    pin = pin_mismatches(reg, live)
    planted = {}
    for f in reg:
        bad = dict(reg)
        bad[f] = ("PLANTED",) if f == "statuses" else "PLANTED"
        planted[f] = bool(pin_mismatches(bad, live))
    c6 = (not pin) and all(planted.values())

    cells = [seed_cell(s, judged=True) for s in RATE_SEEDS]
    for c in cells:
        print(f"  seed {c['seed']}: twin raw {c['twin']['raw_rate']:.1%} corrected "
              f"{c['twin']['corrected_rate']:.1%}; power L750 {c['power_L750']}; "
              f"C1 {c['C1']} C2 {c['C2']} C3 {c['C3']} dead-RED {c['plant_dead_red']} "
              f"oversize-RED {c['plant_oversize_red']}; recorded {c['recorded']}", flush=True)
    drift, tried = hindsight_drift()
    h = c4(drift) if drift is not None else {"found": 0, "red": 0, "n": len(PLANT_SEEDS), "rows": []}
    fresh_seed = dt.date.today().toordinal() % 100000
    fresh = seed_cell(fresh_seed, judged=False)

    crit = {"C1": all(c["C1"] for c in cells), "C2": all(c["C2"] for c in cells),
            "C3": all(c["C3"] for c in cells),
            "C4": drift is not None and h["found"] == h["n"] and h["red"] == h["n"],
            "C5": all(c["plant_dead_red"] for c in cells), "C6": c6}
    plants = {"dead": crit["C5"], "pin_mismatch": all(planted.values()),
              "oversize": all(c["plant_oversize_red"] for c in cells), "hindsight": crit["C4"]}
    verdict = "GREEN" if all(crit.values()) else "RED"
    res = {"verdict": verdict, "criteria": crit, "plants_red": plants,
           "registered": {k: (list(v) if isinstance(v, tuple) else v) for k, v in reg.items()},
           "live": {k: (list(v) if isinstance(v, tuple) else v) for k, v in live.items()},
           "pin_mismatches": pin, "pin_plants": planted, "cells": cells,
           "hindsight": {"drift": drift, "tried": tried, **h},
           "fresh": {"seed": fresh_seed, **fresh},
           "preregistration": "research/R-F130-f59-gate-registration.md section 12 (6d8e8000)"}
    print(f"CL-516 O5 REGISTRATION — {verdict}")
    print(f"  criteria {crit}")
    print(f"  hindsight drift {drift}: found {h['found']}/{h['n']}, RED {h['red']}/{h['n']}")
    print(f"  pin mismatches {pin}; each planted field RED: {all(planted.values())}")
    print(f"  fresh seed {fresh_seed} (recorded): twin corrected {fresh['twin']['corrected_rate']:.1%}, "
          f"power L750 {fresh['power_L750']}")
    path = GR.write_record(json.dumps(res, indent=1, default=str),
                           RECORD_DIR / f"run_{dt.date.today().isoformat()}.json")
    print(f"  record: {path}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
