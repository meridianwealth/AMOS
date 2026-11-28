"""Gate for F211 / CL-780: do the SHIPPED graders catch a stalled regime input?

    py -3.14 scripts/mc_cl780_regime_stall_r2.py --recorded-on 2026-11-20 [--write]

Pre-registered in `research/R-CL780-regime-stall-ungraded.md` section 11
(commit 32e41bcd), amended in its section 12 after the first file (bcb352d6) crashed before any verdict; this file differs only in component_no and record path. It builds no grader: it plants the
conditions CL-780 names and runs the graders the note's step 3 recommends
relying on, ALIVE (`adaptive_apex/health/checkers/alive.py`) on the panel store
and HC.freshness (`adaptive_apex/data_vendors/freshness.py`) on the seed's cache
series, each beside a healthy twin on the same path.

Reads no live store. The panel store's spacings are PINNED below (derived from
data: `data/health/alive_baselines.json`, key
`store:data/loop_state/cross_asset_panel.json`, read 2026-11-20). Every
AliveBaselines lives in a temporary root. Writes only
`artifacts/mc_cl780_regime_stall.json`, and only with `--write`.

DETERMINISM: no clock is read in a decision; the run day is threaded in and the
fresh seed is derived from it.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import statistics
import sys
import tempfile
from datetime import date

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "tests"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

OUT = REPO / "artifacts" / "mc_cl780_regime_stall_r2.json"

#: Derived from data: the live ALIVE baseline of the panel store, 2026-11-20.
PANEL_SPACINGS = [
    0.556006, 1.001233, 2.994973, 0.99707, 0.998221, 1.006326, 0.998713,
    3.999192, 0.998177, 0.997946, 1.009706, 2.99125, 0.998728, 1.0117,
    0.996895, 0.99898, 3.041703, 0.999575, 1.007377, 0.995779, 1.002208,
    3.262846, 0.730783, 1.00183, 1.002861, 3.99385, 1.003263, 1.002533,
    1.007825]
STAGE = "store:data/loop_state/cross_asset_panel.json"
#: CHOSEN A PRIORI (note section 10.3, K3): two calendar weeks.
WIDEN_LIMIT_DAYS = 14.0
#: The August-October stall CL-123 found, as one closed spacing (days).
LONG_SPACING = 48.0

R24 = {
    "red": [
        "P1 the panel store unwritten for 10 daily looks: check_alive AMBER "
        "past the deadline, RED by the third consecutive AMBER",
        "P2 refresh rewriting the panel on its unchanged path: the file's "
        "bytes or mtime move on a run that found no new day",
        "P3 one 48-day spacing in the baseline: the widened deadline exceeds "
        "14 days (a finding about ALIVE)",
        "P4 a kraken 1d sidecar whose last bar is 78 days before its fetch: "
        "freshness.assess reads it stale",
        "P5 regime_loop.read_daily with no loader: the default path must call "
        "regime_proposals.load_series, the graded cache reader",
    ],
    "green": [
        "P1 the same looks with a write before each: GREEN at every look",
        "P2 the shipped refresh run twice on one offline world: the second "
        "run leaves the file untouched",
        "P3 the pinned baseline alone: its deadline",
        "P4 the same sidecar with its last bar one day before the fetch: "
        "not stale",
    ],
    "seeds": {"fixed": [780, 20261120]},
}


def _baselines(root: str, spacings):
    from adaptive_apex.health.checkers import alive as A
    b = A.AliveBaselines(root)
    b.samples[STAGE] = list(spacings)
    return b


def p1(seed: int, root: str) -> dict:
    """K1: a planted stall against the pinned baseline, and its twin."""
    from adaptive_apex.health.checkers import alive as A
    rng = random.Random(seed)
    t0 = 1_800_000_000.0
    out = {}
    for world in ("plant", "twin"):
        b = _baselines(os.path.join(root, f"p1_{world}"), PANEL_SPACINGS)
        b.observe(STAGE, 0.0, t0, on="d0", persist=False)
        deadline = b.deadline(STAGE)
        streak, looks = 0, []
        for day in range(1, 11):
            now = t0 + day * 86400.0 + rng.uniform(0, 23) * 3600.0
            age = (now - t0) / 86400.0 if world == "plant" else 0.1
            obs = A.StageObservation(run_on=f"d{day}", stage=STAGE,
                                     age_ticks=age, queue_len=0,
                                     heartbeat_age=age, observed_at=now)
            rec, streak = A.check_alive(obs, b, 1, "cl780", amber_streak=streak)
            looks.append({"day": day, "age": round(age, 3),
                          "outcome": rec.outcome})
        out[world] = {"deadline": deadline, "looks": looks}
    pl = out["plant"]["looks"]
    first_past = next((l["day"] for l in pl if l["age"] > out["plant"]["deadline"]), None)
    first_amber = next((l["day"] for l in pl if l["outcome"] in ("AMBER", "RED")), None)
    first_red = next((l["day"] for l in pl if l["outcome"] == "RED"), None)
    k1 = (first_past is not None and first_amber == first_past
          and first_red is not None and first_red <= first_past + 2
          and all(l["outcome"] == "GREEN" for l in out["twin"]["looks"]))
    return {"verdict": "RED" if k1 else "GREEN", "first_past_deadline": first_past,
            "first_amber": first_amber, "first_red": first_red, **out}


def p2(root: str) -> dict:
    """The unchanged refresh path leaves the panel file untouched (B3's basis)."""
    import test_f33_cross_asset_panel as T  # the shipped test's own offline world
    from adaptive_apex.runtime import cross_asset_panel as P
    res = {}
    for world in ("twin", "plant"):
        d = pathlib.Path(root) / f"p2_{world}"
        d.mkdir(parents=True, exist_ok=True)
        days, prices, members, vix, vxv = T._world()
        hist = T._history(days, prices, members, vix, vxv, 299)
        orig = P.write_document
        if world == "plant":
            real_refresh = P.refresh

            def refresh_plant(**kw):
                r = real_refresh(**kw)
                if r.get("unchanged"):
                    orig(P.document(r["rows"], built_through=r["built_through"]),
                         kw["live"])
                return r
            fn = refresh_plant
        else:
            fn = P.refresh
        first = _refresh_with(fn, d, prices, vix, vxv, hist, days[-1])
        path = d / "panel.json"
        before = (path.read_bytes(), path.stat().st_mtime_ns)
        os.utime(path, ns=(before[1] - 10**9, before[1] - 10**9))
        before = (path.read_bytes(), path.stat().st_mtime_ns)
        again = _refresh_with(fn, d, prices, vix, vxv, hist, days[-1])
        after = (path.read_bytes(), path.stat().st_mtime_ns)
        res[world] = {"first_written": bool(first.get("written")),
                      "second_unchanged": bool(again.get("unchanged")),
                      "file_touched": before != after}
    ok = (res["plant"]["file_touched"] and not res["twin"]["file_touched"]
          and res["twin"]["second_unchanged"])
    return {"verdict": "RED" if ok else "GREEN", **res}


def _refresh_with(fn, d, prices, vix, vxv, hist, fetched_on):
    import test_f33_cross_asset_panel as T
    names = sorted(prices)
    return fn(fetched_on=fetched_on, live=pathlib.Path(d) / "panel.json",
              fred=lambda sid, start: {"VIXCLS": vix, "VXVCLS": vxv}.get(sid, {}),
              get_daily=lambda sym: sorted(prices[sym[:-3]].items()),
              membership=T._M(names), history=hist, log=lambda s: None)


def p3(root: str) -> dict:
    """K3: how far one closed 48-day spacing widens the deadline."""
    base = _baselines(os.path.join(root, "p3_twin"), PANEL_SPACINGS).deadline(STAGE)
    wide = _baselines(os.path.join(root, "p3_plant"),
                      PANEL_SPACINGS + [LONG_SPACING]).deadline(STAGE)
    return {"verdict": "RED" if wide > WIDEN_LIMIT_DAYS else "GREEN",
            "deadline_pinned": base, "deadline_with_48d": wide,
            "limit": WIDEN_LIMIT_DAYS}


def p4() -> dict:
    """K4: a stale seed series reads stale through the shipped assessor."""
    from datetime import timedelta
    from adaptive_apex.data_vendors import freshness as F
    fetched = date(2026, 11, 17)
    side = {"symbol": "BTC-USD.CC", "vendor": "eodhd", "interval": "1d",
            "venue": "kraken", "fetched_on": fetched.isoformat()}
    plant = F.assess({**side, "last": (fetched - timedelta(days=78)).isoformat()})
    twin = F.assess({**side, "last": (fetched - timedelta(days=1)).isoformat()})
    ok = plant.stale and not twin.stale
    return {"verdict": "RED" if ok else "GREEN",
            "plant": {"missing": plant.missing_bars, "stale": plant.stale},
            "twin": {"missing": twin.missing_bars, "stale": twin.stale}}


def p5() -> dict:
    """The seed's default reader is the graded cache path (pre-mortem 3)."""
    import regime_loop as RL
    import adaptive_apex.research.regime_proposals as RP
    calls = []
    real = RP.load_series

    def recorder(instruments, **kw):
        calls.append((list(instruments), kw.get("fetched_on")))
        return {"series": {}, "missing": list(instruments), "readings": {}}
    RP.load_series = recorder
    try:
        RL.read_daily(["BTC-USD"], "2026-11-20")
    finally:
        RP.load_series = real
    return {"verdict": "RED" if calls else "GREEN", "calls": calls}


def k2() -> dict:
    """Each recorded healthy spacing as an open gap against the other 28."""
    from adaptive_apex.health.checkers import alive as A
    ambers = []
    with tempfile.TemporaryDirectory() as td:
        for i, s in enumerate(PANEL_SPACINGS):
            rest = PANEL_SPACINGS[:i] + PANEL_SPACINGS[i + 1:]
            d = _baselines(os.path.join(td, str(i)), rest).deadline(STAGE)
            if d is not None and s > d:
                ambers.append({"i": i, "spacing": s, "deadline": d})
    return {"ambers": ambers, "n": len(PANEL_SPACINGS)}


def run_world(seed: int, root: str) -> dict:
    return {"P1": p1(seed, root)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorded-on", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    fresh = int(a.recorded_on.replace("-", "")) % 100000
    seeds = list(R24["seeds"]["fixed"]) + [fresh]

    with tempfile.TemporaryDirectory() as td:
        worlds = {str(s): run_world(s, os.path.join(td, str(s))) for s in seeds}
        once = {"P2": p2(td), "P3": p3(td), "P4": p4(), "P5": p5()}
    stable = len({json.dumps({k: v["verdict"] for k, v in w.items()})
                  for w in worlds.values()}) == 1
    p1_all = all(w["P1"]["verdict"] == "RED" for w in worlds.values())
    payload = {
        "gate": "mc_cl780_regime_stall_r2", "fault": "CL-780",
        "prereg": "32e41bcd", "recorded_on": a.recorded_on, "seeds": seeds,
        "worlds": worlds, "once": once, "K2": k2(), "stable_across_seeds": stable,
        "K1": p1_all, "K4": once["P4"]["verdict"] == "RED",
        "P2": once["P2"]["verdict"] == "RED", "P5": once["P5"]["verdict"] == "RED",
        "K3_finding": once["P3"],
    }
    print(json.dumps({k: payload[k] for k in
                      ("K1", "P2", "K4", "P5", "stable_across_seeds")}, indent=1))
    print("K3", json.dumps(once["P3"]))
    print("K2", json.dumps(payload["K2"]))
    for s, w in worlds.items():
        r = w["P1"]
        print(f"P1 seed {s}: past {r['first_past_deadline']} amber "
              f"{r['first_amber']} red {r['first_red']} deadline "
              f"{r['plant']['deadline']:.3f}")
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        held = write_record(json.dumps(payload, indent=1, sort_keys=True,
                                       default=str) + "\n", OUT)
        print(f"record: {held}")
    return 0 if (p1_all and payload["P2"] and payload["K4"] and payload["P5"]
                 and stable) else 1


if __name__ == "__main__":
    raise SystemExit(main())
