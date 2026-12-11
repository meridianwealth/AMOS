"""CL-1162 gate: every registry schedule change is found once, by the date the estate could know it, and told
(P1) exactly when an admitted tester strategy's verdict stands on the superseded schedule (R-CL1162-1, PROVISIONAL).

    py -3.14 scripts/mc_cl1162_schedule_sweep.py                 # fixed seeds
    py -3.14 scripts/mc_cl1162_schedule_sweep.py --seed N        # plus a fresh one
    py -3.14 scripts/mc_cl1162_schedule_sweep.py --record        # through gate_report.write_record

Pre-registered in research/R-CL1162-fee-change-rejudge.md section 4 (commit bbf70ca2), before this script and
before any build code.
  M1  the 11 real changes: found on recorded_at, +7, +13; not on -1 or +14; kinds 1 ANNOUNCED / 8 LANDED / 2 RESTATED.
  M2  2026-12-11 on the real registry: 0 changes in the 14-day window (no deploy flood).
  M3  the live stores: tester counts per change as table 1.3 (a RESTATED change's move is reported, not scored).
  M4  the rule replayed on each change's recorded_at: one P1 for each of the 10 with a tester admission, none for
      BTC-USD v2, 10 distinct keys; 0 candidates on 2026-12-11.
  M5  planted registries: the sweep's set equals the planted changed versions in each window, exactly.
  M6  the gate's own plants (dated by effective_from; window closed at the far end; a key's first version counted)
      each turn M5 RED.
  M7  planted stores: a change touching only creation passes gives no candidate and a diagnostic naming them; a
      change touching a tester id gives one P1.

Reads the live tree read-only (data/tester/registry.jsonl, data/loop_state/bg_passes.jsonl). Writes nothing but
its own record under --record. Planted stores are passed in memory through `rules._fee_change_rows`.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import sys
from dataclasses import replace
from datetime import date, timedelta

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rules                                       # noqa: E402
from adaptive_apex.execution.cost_registry import (                          # noqa: E402
    CostRegistry, build_default_registry, kraken_btc_usd_spot_taker)
from adaptive_apex.governance import gate_report                             # noqa: E402
from adaptive_apex.runtime import fee_change as FC                           # noqa: E402

FIXED_SEEDS = (20261211, 1162)
RECORD = REPO / "artifacts" / "mc_cl1162_schedule_sweep" / "run_2026-12-11.json"
LIVE = pathlib.Path(os.environ.get("AMOS_LIVE_ROOT", r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"))
LOOKBACK = 14
TODAY = date(2026, 12, 11)
PREDICTED_KINDS = {"ANNOUNCED": 1, "LANDED": 8, "RESTATED": 2}
PREDICTED_RESTATED = {("CHFZAR.FOREX", "2"), ("MXNZAR.FOREX", "2")}
PREDICTED_TESTER = {("BTC-USD", "2"): 0, ("ISUS", "2"): 1, ("ISUS", "3"): 1, ("CHFSGD.FOREX", "2"): 1,
                    ("CHFSGD.FOREX", "3"): 1, ("CHFZAR.FOREX", "2"): 1, ("CHFZAR.FOREX", "3"): 1,
                    ("MXNZAR.FOREX", "2"): 2, ("MXNZAR.FOREX", "3"): 2, ("AMD.US", "2"): 2, ("CHRW.US", "2"): 1}

R24 = {
    "red": ["a real change is missed, found twice, or found outside its window (M1)",
            "the real registry pages history on 2026-12-11 (M2, M4)",
            "the sweep's set differs from the planted changed versions in any world (M5)",
            "a mis-dated, closed-window or first-version sweep passes M5 (M6)"],
    "green": ["the 11 real changes found exactly in their windows with kinds 1/8/2 (M1)",
              "the tester counts of table 1.3 (M3)",
              "one P1 per change with a tester admission, 10 distinct keys (M4)",
              "a creation-only change is a diagnostic, a tester change one P1 (M7)"],
    "same_path": "plants and the built sweep run on the same seeded registries and the same `on` days; only the "
                 "dating rule, the window edge or the first-version test differs",
    "seeds": {"fixed": [20261211, 1162], "fresh": "--seed N, any integer"},
}


def _schedules(reg):
    return list(reg._schedules)


def _real_changes(reg):
    """(instrument, version) -> schedule, for every version with an earlier sibling on its key."""
    by = {}
    for s in _schedules(reg):
        by.setdefault((s.instrument_id, s.venue, s.account_class), []).append(s)
    out = {}
    for vs in by.values():
        vs = sorted(vs, key=lambda s: s.effective_from)
        for s in vs[1:]:
            out[(s.instrument_id, s.version)] = s
    return out


def _rows(path):
    out = []
    try:
        for line in open(path, encoding="utf-8", errors="replace"):
            line = line.strip().strip("\x00")
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def m1_m2(reg):
    fails, kinds = [], {}
    real = _real_changes(reg)
    for (inst, ver), s in sorted(real.items()):
        rec = s.recorded_at
        for d, want in ((0, 1), (7, 1), (13, 1), (-1, 0), (14, 0)):
            got = [n for n in FC.schedule_changes(reg, on=rec + timedelta(days=d), lookback_days=LOOKBACK)
                   if (n.instrument_id, n.version) == (inst, ver)]
            if len(got) != want:
                fails.append(f"{inst} v{ver} on recorded_at{d:+d}: found {len(got)}, want {want}")
            if d == 0 and got:
                kinds[(inst, ver)] = got[0].kind
    counts = {k: sum(1 for v in kinds.values() if v == k) for k in PREDICTED_KINDS}
    if counts != PREDICTED_KINDS:
        fails.append(f"kinds {counts} != {PREDICTED_KINDS}")
    restated = {k for k, v in kinds.items() if v == "RESTATED"}
    if restated != PREDICTED_RESTATED:
        fails.append(f"RESTATED {sorted(restated)} != {sorted(PREDICTED_RESTATED)}")
    today = FC.schedule_changes(reg, on=TODAY, lookback_days=LOOKBACK)
    m2 = [] if not today else [f"{len(today)} change(s) in the window on {TODAY}"]
    return dict(m1_fails=fails, kinds=counts, m2_fails=m2, real_changes=len(real))


def m3_m4(reg):
    tester = _rows(LIVE / "data" / "tester" / "registry.jsonl")
    passes = _rows(LIVE / "data" / "loop_state" / "bg_passes.jsonl")
    real = _real_changes(reg)
    m3_fails, m3_reported, counts = [], [], {}
    notices = {}
    for (inst, ver), s in sorted(real.items()):
        [n] = [x for x in FC.schedule_changes(reg, on=s.recorded_at, lookback_days=LOOKBACK)
               if (x.instrument_id, x.version) == (inst, ver)]
        notices[(inst, ver)] = n
        t_ids, p_ids = FC.verdicts_on_superseded(n, tester, passes)
        counts[f"{inst} v{ver}"] = [len(t_ids), len(p_ids)]
        want = PREDICTED_TESTER[(inst, ver)]
        if len(t_ids) != want:
            msg = f"{inst} v{ver}: tester {len(t_ids)} != predicted {want} ({list(t_ids)})"
            (m3_reported if n.kind == "RESTATED" else m3_fails).append(msg)
    m4_fails, keys = [], []
    orig = rules._fee_change_rows
    rules._fee_change_rows = lambda root: (tester, passes, [])
    try:
        for (inst, ver), n in sorted(notices.items()):
            cands, _ = rules.fee_schedule_change(str(LIVE), day=n.recorded_at.isoformat(), registry=reg)
            mine = [c for c in cands if c.key.endswith(f":{ver}") and f":{inst}:" in c.key]
            want = 1 if PREDICTED_TESTER[(inst, ver)] > 0 else 0
            if len(mine) != want:
                m4_fails.append(f"{inst} v{ver}: {len(mine)} candidate(s), want {want}")
            if mine and mine[0].tier != rules.P1:
                m4_fails.append(f"{inst} v{ver}: tier {mine[0].tier}")
            keys += [c.key for c in mine]
        if len(set(keys)) != 10:
            m4_fails.append(f"{len(set(keys))} distinct keys, want 10")
        today, _ = rules.fee_schedule_change(str(LIVE), day=TODAY.isoformat(), registry=reg)
        if today:
            m4_fails.append(f"{len(today)} candidate(s) on {TODAY}")
    finally:
        rules._fee_change_rows = orig
    return dict(m3_fails=m3_fails, m3_reported=m3_reported, counts=counts, m4_fails=m4_fails,
                m4_keys=sorted(set(keys)))


# ------------------------------------------------------------------ planted worlds

def _world(rng):
    base = kraken_btc_usd_spot_taker()
    reg, planted = CostRegistry(), []
    for k in range(rng.randint(5, 30)):
        inst = f"PLANT{k:02d}.FOREX"
        start = date(2026, 1, 1) + timedelta(days=rng.randint(0, 60))
        nver = rng.randint(1, 4)
        effs = [start]
        for _ in range(nver - 1):
            effs.append(effs[-1] + timedelta(days=rng.randint(5, 40)))
        for i, eff in enumerate(effs):
            notice = rng.randint(-3, 10)
            s = replace(base, schedule_id=f"PLANT_{k:02d}", instrument_id=inst, version=str(i + 1),
                        effective_from=eff,
                        effective_to=(effs[i + 1] if i + 1 < len(effs) else None),
                        recorded_at=eff - timedelta(days=notice))
            reg.register(s)
            if i > 0:
                planted.append(s)
    return reg, planted


def _truth(planted, on, edge_open=True, by="recorded_at"):
    lo = on - timedelta(days=LOOKBACK)
    out = set()
    for s in planted:
        d = getattr(s, by)
        inside = (lo < d <= on) if edge_open else (lo <= d <= on)
        if inside:
            out.add((s.instrument_id, s.version))
    return out


def _plant_sweep(reg, on, mode):
    """The gate's own wrong sweeps (M6), over the same registry."""
    by = {}
    for s in _schedules(reg):
        by.setdefault((s.instrument_id, s.venue, s.account_class), []).append(s)
    out = set()
    lo = on - timedelta(days=LOOKBACK)
    for vs in by.values():
        vs = sorted(vs, key=lambda s: s.effective_from)
        pool = vs if mode == "first" else vs[1:]
        for s in pool:
            d = s.effective_from if mode == "effective" else s.recorded_at
            inside = (lo <= d <= on) if mode == "closed" else (lo < d <= on)
            if inside:
                out.add((s.instrument_id, s.version))
    return out


def m5_m6(seed):
    rng = random.Random(seed)
    m5_fails, plant_caught = [], {"effective": 0, "closed": 0, "first": 0}
    worlds = 200
    for w in range(worlds):
        reg, planted = _world(rng)
        days = [date(2026, 1, 1) + timedelta(days=d) for d in range(0, 260, 3)]
        for on in days:
            want = _truth(planted, on)
            got = {(n.instrument_id, n.version) for n in FC.schedule_changes(reg, on=on, lookback_days=LOOKBACK)}
            if got != want and len(m5_fails) < 5:
                m5_fails.append(f"seed {seed} world {w} on {on}: missing {sorted(want - got)[:3]}, "
                                f"extra {sorted(got - want)[:3]}")
            for mode in plant_caught:
                if _plant_sweep(reg, on, mode) != want:
                    plant_caught[mode] += 1
    m6_fails = [f"plant {m} never differs from the truth" for m, c in plant_caught.items() if c == 0]
    return dict(seed=seed, worlds=worlds, m5_fails=m5_fails, m6_plant_worlds_red=plant_caught, m6_fails=m6_fails)


def m7():
    base = kraken_btc_usd_spot_taker()
    reg = CostRegistry()
    for inst in ("ONLYPASS.US", "TESTED.US"):
        v1 = replace(base, schedule_id=inst, instrument_id=inst, version="1", effective_from=date(2026, 3, 1),
                     effective_to=date(2026, 4, 1), recorded_at=date(2026, 3, 1))
        v2 = replace(v1, version="2", effective_from=date(2026, 4, 1), effective_to=None,
                     recorded_at=date(2026, 4, 1))
        reg.register(v1); reg.register(v2)
    tester = [{"strategy_id": "S-T", "instrument": "TESTED.US", "verified_on": "2026-03-10"}]
    passes = [{"strategy_id": "S-P", "instrument": "ONLYPASS.US", "run_on": "2026-03-10"},
              {"strategy_id": "S-P2", "instrument": "TESTED.US", "run_on": "2026-03-11"}]
    orig = rules._fee_change_rows
    rules._fee_change_rows = lambda root: (tester, passes, [])
    try:
        cands, diags = rules.fee_schedule_change("unused", day="2026-04-01", registry=reg)
    finally:
        rules._fee_change_rows = orig
    fails = []
    keys = [c.key for c in cands]
    if len(cands) != 1 or "TESTED.US" not in keys[0] or cands[0].tier != rules.P1:
        fails.append(f"candidates {keys}")
    if not any("ONLYPASS.US" in d and "S-P" in d for d in diags):
        fails.append(f"no diagnostic naming the creation-only change: {diags}")
    if cands and not any("S-T" in line for line in cands[0].lines):
        fails.append("the P1 does not name the tester strategy")
    return dict(m7_fails=fails, m7_keys=keys)


def run(seeds):
    reg = build_default_registry()
    out = {"r24": R24, "lookback_days": LOOKBACK}
    out.update(m1_m2(reg))
    out.update(m3_m4(reg))
    out["planted"] = [m5_m6(s) for s in seeds]
    out.update(m7())
    fails = (out["m1_fails"] + out["m2_fails"] + out["m3_fails"] + out["m4_fails"] + out["m7_fails"]
             + [f for p in out["planted"] for f in p["m5_fails"] + p["m6_fails"]])
    out["verdict"] = "GREEN" if not fails else f"RED ({len(fails)} failure(s))"
    out["failures"] = fails
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []))
    text = json.dumps(res, indent=1, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
