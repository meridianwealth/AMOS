"""CL-733 GATE — can a regime proposal be SCORED, and what does a late series cost it?

F32 / CL-733 (2026-11-16, session A4). Research: `research/R-CL733-regime-sweep-series.md`.

THE QUESTION. A regime proposal is a claim about the next H bars after its
last labelled bar. Two things stop it being scored: (1) a series that never
grows past the proposal (the frozen artifacts file — the row's fault), and
(2) a sweep that reaches the horizon tick before the bar that completes the
window has been fetched — HEAD resolves it INCONCLUSIVE for good, the fix
(R-CL733-1, provisional) defers it to the first sweep that covers it.

ON THE SHIPPED PATH. Both policies are the REAL `RegimeProposalSeam`:
"head" is `adaptive_apex/research/regime_proposals.py` read from git at the
pinned commit below, "fix" is the working copy. A world changes only the
series each sweep sees.

THE WORLD (every figure chosen a priori, stated here and on the output):
* 40 proposals per world, raised on consecutive days, horizon 21 or 63 bars
  (two of the probe's own candidate horizons), each raised on a series fresh
  to the day before.
* One sweep a day. On a sweep day the newest bar in the cache is yesterday's
  with probability 1 - p_late, else the day before (the refresher ran after
  the sweep). p_late is the swept parameter, {0, 0.1, 0.3, 0.5}: UNMEASURED
  for this sweep because it has never been scheduled; the cache itself was
  fetched at 05:15 UTC on 2026-11-16 (measured), so the real p_late depends
  on where in the creation loop's cycle the sweep lands.
* A refresher outage freezes the cache for a day with probability 0.02.

INVARIANTS.
  I1  fix: no proposal is resolved on a window the series did not cover.
  I2  fix: every proposal is resolved with a class within 10 sweeps of its horizon.
  I3  the frozen series (plant): no proposal is scored under either policy.
  I4  head at p_late 0 and no outage: nothing is burned (the burn is the lateness).

R24 below names the plants, the healthy run and the seeds.

Run:  py -3.14 scripts/mc_cl733_regime_scorable.py            # fixed seeds
      py -3.14 scripts/mc_cl733_regime_scorable.py --seed 7    # a fresh seed
      py -3.14 scripts/mc_cl733_regime_scorable.py --plant-frozen
"""
from __future__ import annotations

import argparse
import datetime as dt
import types
import math
import pathlib
import random
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

HEAD_COMMIT = "6de01f41"
PROPOSALS = 40
HORIZONS = (21, 63)
P_LATE = (0.0, 0.1, 0.3, 0.5)
P_OUTAGE = 0.02
GRACE_SWEEPS = 10
START = dt.date(2026, 1, 1)

R24 = {
    "red": [
        "--plant-frozen: the cache never grows past the day the proposals are "
        "raised (the artifacts file's fault). I3 RED would mean a proposal "
        "scored on bars that do not exist; it must read 0 scored under BOTH "
        "policies, which proves the series, not the scorer, is what CL-733 fixes.",
        "head policy at p_late > 0: proposals burned INCONCLUSIVE on a data "
        "gap. The count is the cost the deferral removes; I1 holds it at 0 "
        "for the fix on the same worlds.",
    ],
    "green": [
        "fix policy on every grid point: I1 and I2 hold; head at p_late 0 with "
        "no outage burns nothing (I4), so the burn is caused by lateness alone.",
    ],
    "same_path": ("Both policies are the real RegimeProposalSeam (head from git "
                  f"at {HEAD_COMMIT}, fix from the working copy); a world changes "
                  "only which bars each sweep sees."),
    "seeds": {"fixed": [20261116, 20261117],
              "fresh": "--seed, any value; figures reproduce exactly on a repeat"},
}


def _load(name: str, source: bytes, origin: str):
    """A module from source bytes, held in memory: nothing is written to load it."""
    mod = types.ModuleType(name)
    mod.__file__ = origin
    exec(compile(source, origin, "exec"), mod.__dict__)
    return mod


def policies() -> dict:
    head_src = subprocess.run(
        ["git", "show", f"{HEAD_COMMIT}:adaptive_apex/research/regime_proposals.py"],
        cwd=REPO, capture_output=True, check=True).stdout
    fix_path = REPO / "adaptive_apex" / "research" / "regime_proposals.py"
    return {"head": _load("rp_head_cl733", head_src, f"{HEAD_COMMIT}:regime_proposals.py"),
            "fix": _load("rp_fix_cl733", fix_path.read_bytes(), str(fix_path))}


def walk(rnd: random.Random, end: dt.date, n: int) -> list:
    day = end - dt.timedelta(days=n - 1)
    px, out = 100.0, []
    for i in range(n):
        vol = 0.05 if (i // 60) % 3 == 0 else 0.01
        px *= math.exp(rnd.gauss(0.0, vol))
        out.append({"ts": day.isoformat(), "close": px})
        day += dt.timedelta(days=1)
    return out


def world(seed: int, p_late: float, frozen: bool) -> dict:
    """The proposals and, per sweep day, the newest cached bar."""
    rnd = random.Random(seed * 1000 + int(p_late * 100))
    horizon_max = max(HORIZONS)
    days = PROPOSALS + horizon_max + GRACE_SWEEPS + 5
    end = START + dt.timedelta(days=days)
    full = walk(rnd, end, 900 + days)
    props = []
    for i in range(PROPOSALS):
        raise_day = START + dt.timedelta(days=i)
        props.append({"raise_day": raise_day, "horizon": rnd.choice(HORIZONS),
                      "last_labelled": raise_day - dt.timedelta(days=1)})
    newest, cached = {}, START - dt.timedelta(days=1)
    for k in range(days):
        d = START + dt.timedelta(days=k)
        if frozen:
            newest[d] = START - dt.timedelta(days=1)
            continue
        if rnd.random() >= P_OUTAGE:
            cached = d - dt.timedelta(days=2 if rnd.random() < p_late else 1)
        newest[d] = max(cached, newest.get(d - dt.timedelta(days=1), cached))
    return {"series": full, "props": props, "newest": newest}


def run(mod, w: dict, tmp: pathlib.Path, tag: str) -> dict:
    out = {"scored": 0, "burned": 0, "awaiting_left": 0, "lag": []}
    for j, p in enumerate(w["props"]):
        rec = tmp / f"{tag}_{j}.jsonl"
        tick = p["raise_day"].toordinal()
        row = {"kind": "raised", "seq": 1, "run_on": p["raise_day"].isoformat(),
               "proposal_id": f"RP-{j}", "tick": tick, "horizon_tick": tick + p["horizon"],
               "horizon_bars": p["horizon"], "instrument": "X", "parameter": mod.LIVE_PARAMETER,
               "current_value": 0.7, "proposed_value": 0.55, "declared_share": 0.3,
               "last_labelled": p["last_labelled"].isoformat(), "basis": "mc_cl733",
               "forecasts": {h: {"point": mod.AT, "probs": mod.uniform()}
                             for h in ("no_change", "if_applied")}}
        mod._append(rec, row)   # the module's own appender: no new writer here
        due = dt.date.fromordinal(tick + p["horizon"])
        done = False
        for k in range(GRACE_SWEEPS + 1):
            d = due + dt.timedelta(days=k)
            if d not in w["newest"]:
                break
            cut = w["newest"][d].isoformat()
            series = [b for b in w["series"] if b["ts"] <= cut]
            res = mod.RegimeProposalSeam(rec, run_on=d.isoformat()).resolve_due({"X": series})
            if res:
                cls = res[0]["scores"]["no_change"]["class"]
                ba = res[0]["scores"]["no_change"].get("bars_after_proposal", 0)
                if cls == mod.INCONCLUSIVE and ba < p["horizon"]:
                    out["burned"] += 1
                else:
                    out["scored"] += 1
                    out["lag"].append(k)
                done = True
                break
        if not done:
            out["awaiting_left"] += 1
    return out


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant-frozen", action="store_true")
    a = ap.parse_args()
    seeds = a.seed or R24["seeds"]["fixed"]
    fails = []
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        pol = policies()
        grid = [0.0] if a.plant_frozen else list(P_LATE)
        print(f"CL-733 gate: {PROPOSALS} proposals/world, horizons {HORIZONS}, "
              f"outage {P_OUTAGE}, seeds {seeds}, head {HEAD_COMMIT}"
              + (" — PLANT frozen series" if a.plant_frozen else ""))
        for s in seeds:
            for pl in grid:
                w = world(s, pl, a.plant_frozen)
                r = {}
                for name, mod in pol.items():
                    wd = tmp / f"{name}_{s}_{pl}".replace(".", "_")
                    wd.mkdir()
                    r[name] = run(mod, w, wd, name)
                h, f = r["head"], r["fix"]
                lag = max(f["lag"]) if f["lag"] else None
                print(f"  seed {s} p_late {pl:.1f}: head scored {h['scored']:2d} burned "
                      f"{h['burned']:2d} | fix scored {f['scored']:2d} burned {f['burned']:2d} "
                      f"awaiting {f['awaiting_left']:2d} max-lag {lag}")
                if f["burned"]:
                    fails.append(f"I1 seed {s} p_late {pl}")
                if not a.plant_frozen and (f["awaiting_left"] or f["scored"] != PROPOSALS):
                    fails.append(f"I2 seed {s} p_late {pl}")
                if a.plant_frozen and (h["scored"] or f["scored"]):
                    fails.append(f"I3 seed {s}")
        if not a.plant_frozen:
            for s in seeds:
                w = world(s, 0.0, False)
                w["newest"] = {d: d - dt.timedelta(days=1) for d in w["newest"]}
                (tmp / f"i4_{s}").mkdir()
                h = run(pol["head"], w, tmp / f"i4_{s}", "head")
                print(f"  I4 seed {s} (head, p_late 0, no outage): burned {h['burned']}")
                if h["burned"]:
                    fails.append(f"I4 seed {s}")
    print("RED: " + "; ".join(fails) if fails else "GREEN: every invariant holds")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
