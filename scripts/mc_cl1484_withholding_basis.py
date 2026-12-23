"""Gate for F68 / CL-1484, R-CL1484-1 step 4 (research/R-CL1484-1-withholding-basis-across-stages.md
section 5, pre-registered at aa45eeb9 before this file existed). Session A2, worktree wt-A2, 2026-12-22.

Is the T1-net against creation-gross gap MATERIAL to the cross-stage readers?
  M1: share of post-admission ex-dates on which the gross and net series give a different signal.
  M2: count of legs whose T1 drawdown lies within the leg's withholding drag of its bad-luck dial.
MATERIAL if M1 > 1% or M2 >= 1 (step 3, section 4.3).

Every function judged is the SHIPPED one: `withholding.for_step` / `net_of_withholding`,
`t0_parity._rule_signals`, `averaged_position.forward_params`, `forward_intake.profiles_from_passes`.

DECLARED DEVIATION from the pre-registration, fixed before any scored run: the gross series is the
`adjusted_close` column of the SAME `<stem>_ohlcv.csv` that `for_step` reads, through
`withholding._ohlcv_rows` (the cache door, no network), not `market_data.get_daily`, which is API-first
and would fetch on a measurement of the live tree.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys
from typing import Dict, List, Optional, Tuple

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {"plants": ["P-FLIP: a breakout close just above its threshold on a 3% ex-date"],
       "twin": "T-NODIV: the same world with no dividend: M1 = 0 and drag = 0",
       "red": ["P-FLIP: the gross and net signals differ on the planted ex-date, M1 > 0"],
       "green": ["T-NODIV: M1 = 0 and drag = 0"],
       "same_path": "both arms run the shipped net_of_withholding and _rule_signals on one world",
       "seeds": {"fixed": [1484, 20261222], "fresh": "passed as --seed, distinct from both"}}

FIXED_SEEDS = (1484, 20261222)
M1_BAR = 0.01
M2_BAR = 1


def _signals(family, params, series) -> Dict[str, int]:
    from adaptive_apex.testing.t0_parity import _rule_signals
    return _rule_signals(family, params, series)


def _ratio_steps(gross, net) -> Dict[str, float]:
    """date -> net/gross level ratio change on that date (1.0 where none)."""
    out, prev = {}, None
    for (d, g), (_, n) in zip(gross, net):
        r = n / g if g else None
        if prev is not None and r is not None and abs(r / prev - 1.0) > 1e-12:
            out[d] = r / prev
        if r is not None:
            prev = r
    return out


def measure_leg(family, params, gross, net, start_after) -> dict:
    sg, sn = _signals(family, params, gross), _signals(family, params, net)
    steps = _ratio_steps(gross, net)
    post = [d for d, _ in gross if d > start_after]
    ex = [d for d in post if d in steps]
    flips_ex = sum(1 for d in ex if sg.get(d) != sn.get(d))
    flips_all = sum(1 for d in post if sg.get(d) != sn.get(d))
    prod = 1.0
    for d in ex:
        prod *= steps[d]
    return {"ex_dates": len(ex), "flips_ex": flips_ex, "bars": len(post), "flips_all": flips_all,
            "drag": 1.0 - prod}


# ------------------------------------------------------------------ planted leg

def _world(rng: random.Random, n: int = 500, dividend: bool = True):
    """(gross adjusted series, ohlcv rows, ex-date, breakout params) with the close parked just above its
    lookback high on the ex-date, so a 3% dividend taken at 85% vs 100% decides the breakout."""
    import scripts.run_specifications as rs
    lookback = 20
    closes = [100.0]
    for _ in range(n - 1):
        closes.append(closes[-1] * (1.0 + rng.gauss(0.0, 0.004)))
    k = max(rs.WARMUP + lookback + 5, n // 2)
    hi = max(closes[k - lookback:k])
    # the raw close sits in [1 - y, 1 - 0.85 y) of the prior high: the gross adjusted series (history
    # scaled by 1 - y) breaks out, the net one (history scaled by 1 - 0.85 y) does not.
    closes[k] = hi * 0.972
    for j in range(k + 1, n):
        closes[j] = closes[j - 1] * (1.0 + rng.gauss(0.0, 0.004))
    y = 0.03 if dividend else 0.0
    # adjusted_close: history before k scaled by (1 - y) (CRSP-style), so the gross adjusted series
    # steps up by 1/(1-y) relative on k; f = adj/close jumps on k.
    adj = [c * (1.0 - y) if i < k else c for i, c in enumerate(closes)]
    dates = [f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}" if i < 336 else f"2021-{1 + (i - 336) // 28:02d}-{1 + (i - 336) % 28:02d}"
             for i in range(n)]
    gross = list(zip(dates, adj))
    ohlcv = [(d, c, a) for d, c, a in zip(dates, closes, adj)]
    return gross, ohlcv, dates[k], {"N": lookback, "M": 10}


def planted(seed: int) -> dict:
    """F230 / CL-1556: the plants are synthetic breakout worlds and register no aux input, so they run
    under `t0_parity.hermetic_aux` and read the same in a worktree and in the live tree."""
    from adaptive_apex.testing import t0_parity as T0
    with T0.hermetic_aux():
        return _planted(seed)


def _planted(seed: int) -> dict:
    from adaptive_apex.testing import withholding as w
    rng = random.Random(seed)
    out = {}
    for name, div in (("P-FLIP", True), ("T-NODIV", False)):
        found = None
        for _try in range(200):                 # same seed stream: first world whose gross signal enters on k
            gross, ohlcv, k, params = _world(rng, dividend=div)
            net, _rd = w.net_of_withholding(gross, ohlcv, "PLANT.US")
            try:
                m = measure_leg("breakout", params, gross, net, gross[0][0])
            except Exception as exc:            # noqa: BLE001
                return {"error": f"{type(exc).__name__}: {exc}"}
            sg = _signals("breakout", params, gross)
            prev_k = gross[[d for d, _ in gross].index(k) - 1][0]
            if not div or (sg.get(k) == 1 and sg.get(prev_k) == 0):
                found = (m, sg.get(k), _signals("breakout", params, net).get(k))
                break
        if found is None:
            out[name] = {"error": "no world put the gross breakout on the ex-date in 200 tries"}
            continue
        m, g_k, n_k = found
        m1 = (m["flips_ex"] / m["ex_dates"]) if m["ex_dates"] else 0.0
        out[name] = {"m1": m1, "drag": m["drag"], "ex_dates": m["ex_dates"], "gross_sig_k": g_k, "net_sig_k": n_k}
    p, t = out.get("P-FLIP", {}), out.get("T-NODIV", {})
    out["P-FLIP_RED"] = bool(p.get("m1", 0) > 0 and p.get("gross_sig_k") != p.get("net_sig_k"))
    out["T-NODIV_GREEN"] = bool(t.get("m1") == 0 and abs(t.get("drag", 1)) < 1e-12)
    return out


# ------------------------------------------------------------------ store leg

def store(live: pathlib.Path) -> dict:
    """F230 / CL-1556: the legs' families come from the live registry, so an aux-fed US leg is possible;
    every aux read is bound to `live` (`t0_parity.bound_aux`, CL-1016), never to the tree this script
    sits in, and the aux files actually read are recorded on the result."""
    import scripts.run_specifications as rs
    from adaptive_apex.testing import t0_parity as T0
    with T0.bound_aux(live) as bound:
        out = _store(live)
        out["aux_root"] = bound
        out["aux_paths"] = [str(x) for x in rs._aux_paths()]
    return out


def _store(live: pathlib.Path) -> dict:
    from adaptive_apex.data_vendors import market_data as md
    md.CACHE = live / "data" / "cache"
    from adaptive_apex.governance import jsonl_rows as jr
    from adaptive_apex.testing import withholding as w
    from adaptive_apex.testing.averaged_position import forward_params
    from adaptive_apex.testing.forward_intake import profiles_from_passes
    reg = list(jr.read_rows(live / "data" / "tester" / "registry.jsonl").rows)
    us = [s for s in reg if str(s.get("instrument") or "").endswith(".US")]
    profiles, _ = profiles_from_passes(list(jr.read_rows(live / "data" / "loop_state" / "bg_passes.jsonl").rows))
    eq: Dict[str, List[Tuple[str, float]]] = {}
    for r in jr.read_rows(live / "data" / "tester" / "t1_state.jsonl").rows:
        for d, e in (r.get("bar_equity") or []):
            eq.setdefault(str(r.get("strategy_id")), []).append((d, float(e)))
    legs, un1, un2 = [], [], []
    for s in us:
        sid, inst = s["strategy_id"], s["instrument"]
        try:
            params = forward_params(s)
            rows = w._ohlcv_rows(inst, md.CACHE)
            if rows is None:
                raise LookupError("no ohlcv cache")
            gross = [(d, a) for d, c, a in rows if a]
            net, reading = w.for_step(gross, inst, "1d", "adjusted_close", cache_dir=md.CACHE)
            m = measure_leg(s["family"], params, gross, net, s["verified_on"])
        except Exception as exc:                # noqa: BLE001
            un1.append((sid, f"{type(exc).__name__}: {str(exc)[:160]}"))
            continue
        m.update(strategy_id=sid, instrument=inst, family=s["family"], state=reading.get("state"))
        prof = profiles.get(sid)
        dial = getattr(prof, "bad_luck_dial_drawdown", None) if prof else None
        path = sorted(dict(eq.get(sid, [])).items())
        if dial is None or not path:
            un2.append((sid, "no bad-luck dial" if dial is None else "no T1 equity path"))
            m["near"] = None
        else:
            peak, dd = -1e18, 0.0
            for _, e in path:
                peak = max(peak, e)
                dd = max(dd, 1.0 - e / peak if peak > 0 else 0.0)
            m.update(dial=dial, observed_dd=dd, near=bool(dial - dd <= m["drag"]))
        legs.append(m)
    ex = sum(m["ex_dates"] for m in legs)
    fl = sum(m["flips_ex"] for m in legs)
    bars = sum(m["bars"] for m in legs)
    fla = sum(m["flips_all"] for m in legs)
    m2 = sum(1 for m in legs if m.get("near"))
    n = len(us)
    not_measured = (len(un1) > n / 2) or (len(un1) + len(un2) > n / 2)
    return {"us_legs": n, "measured_m1": len(legs), "unmeasured_m1": un1, "unmeasured_m2": un2,
            "ex_dates": ex, "flips_ex": fl, "M1": (fl / ex) if ex else None,
            "bars": bars, "flips_all": fla, "share_all": (fla / bars) if bars else None,
            "M2": m2, "M2_measured": sum(1 for m in legs if m.get("near") is not None),
            "max_drag": max((m["drag"] for m in legs), default=None),
            "material": bool(((fl / ex) if ex else 0) > M1_BAR or m2 >= M2_BAR),
            "not_measured": not_measured, "legs": legs}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--live", default=str(REPO))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS:
        raise SystemExit("--seed must be fresh, distinct from the fixed seeds")
    res = {"R24": R24, "planted": {str(s): planted(s) for s in FIXED_SEEDS + (a.seed,)},
           "store": store(pathlib.Path(a.live))}
    pl = res["planted"].values()
    res["gate_ok"] = all(p.get("P-FLIP_RED") and p.get("T-NODIV_GREEN") for p in pl)
    st = res["store"]
    res["verdict"] = ("GATE BROKEN" if not res["gate_ok"] else "NOT MEASURED" if st["not_measured"]
                      else "MATERIAL" if st["material"] else "NOT MATERIAL")
    text = json.dumps(res, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print(json.dumps({k: v for k, v in res.items() if k != "store"} | {"store": {k: v for k, v in st.items() if k != "legs"}},
                     indent=1, default=str)[:6000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
