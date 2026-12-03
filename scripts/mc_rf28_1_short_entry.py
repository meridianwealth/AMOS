"""R-F28-1 step-4 gate: a short entry across the fill-fraction x order-size plane (F26 / CL-810).

Pre-registered in `research/R-CL810-order-race-residue.md` section 5 (commit bd5adaff), BEFORE this file
existed; this file implements that section and nothing else. It does not re-run step 1's full enumeration of
23,020 orderings: that answered the ordering question at one order size. This measures what the enumeration
holds fixed, the fill fraction f and the order size q against the venue's real minimum, for each option of
R-F28-1, and CL-1034's interaction with HOLD.

HOLD and ERROR run through the real `live_lifecycle.LiveLifecycleManager` (on_entry_submitted, then
on_entry_short twice for the K=2 confirmation), the policy word patched per arm. COMPLETE and UNWIND have no
verb in the code and are modelled arithmetically, as the pre-registration states. Every arm and plant reads
the SAME (q, f) draws.

    py -3.14 scripts/mc_rf28_1_short_entry.py [--seed N ...] [--fresh] [--n 20000] [--artifact PATH]
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import random
import sys
from datetime import date
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.runtime import live_lifecycle as ll                     # noqa: E402
from adaptive_apex.runtime.live_position_state import LivePositionState    # noqa: E402
from adaptive_apex.execution.cost_registry import build_default_registry   # noqa: E402

R24 = {
    "red": [
        "P1 CL-1034: HOLD with the floor read as 0.0 - an unexitable OPEN position recorded as measured (M3 > 0)",
        "P2 ERROR in HOLD's place - the book reads 0 while the venue holds the fill (M2 > 0)",
        "P3 the floor UNKNOWN (None): the residue is adopted OPEN below the minimum (M3' > 0) but declared (M3 = 0)",
    ],
    "green": [
        "H1 HOLD-read: M2 = 0, M3 = 0, M3' = 0 in every cell",
        "H2 HOLD-read M1 <= ERROR M1 and <= UNWIND M1 in every cell",
        "H3 HOLD-read M5 = 0; UNWIND M5 > 0 in every cell where UNWIND sells at all",
    ],
    "same_path": "every arm and plant reads the same (q, f) draws through the same lifecycle; each plant changes one rule",
    "seeds": {"fixed": [810, 20261203], "fresh": "one per run, drawn from the OS and printed"},
}

#: Kraken public AssetPairs, read 2026-12-02 17:09Z: XXBTZGBP and XXBTZUSD ordermin 0.00006 (primary; note 1.4).
ORDERMIN = 0.00006
#: 0.0001547: the only real orders (P803A, note 1.4); 0.001: config/system.yaml live.quantity; the rest
#: k x ORDERMIN for k in 1.25, 5, 50 (chosen a priori, pre-registration section 5).
SIZES = (("probe_0.0001547", 0.0001547), ("live_0.001", 0.001),
         ("k1.25", 1.25 * ORDERMIN), ("k5", 5 * ORDERMIN), ("k50", 50 * ORDERMIN))
#: chosen a priori, grade E (N = 2 fills, 0 short on our stores): (name, alpha, beta) of a Beta law.
FAMILIES = (("uniform", 1.0, 1.0), ("beta_0.5_0.5", 0.5, 0.5), ("beta_5_1", 5.0, 1.0), ("beta_1_5", 1.0, 5.0))
PRICE = 100.0          # the lifecycle needs a positive average price; no measure depends on its value
ARMS_CODE = {"HOLD_read": ("ADOPT", "min"), "ERROR": ("ERROR", "min"),
             "P1_floor_zero": ("ADOPT", 0.0), "P3_floor_unknown": ("ADOPT", None)}


@contextlib.contextmanager
def _policy(word):
    old = ll.PARTIAL_ENTRY_POLICY
    ll.PARTIAL_ENTRY_POLICY = word
    try:
        yield
    finally:
        ll.PARTIAL_ENTRY_POLICY = old


def _draw_f(rng, a, b):
    while True:
        f = rng.betavariate(a, b)
        if 0.0 < f < 1.0:
            return f


def run_code_arm(policy, floor, q, f):
    """One short entry through the real lifecycle. Returns (ended, held, floor_recorded)."""
    lc = ll.LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))
    lc.on_entry_submitted("E1")
    filled = f * q
    with _policy(policy):
        first = lc.on_entry_short("E1", "CANCELLED", filled, PRICE, dust_floor=floor)
        assert first == ll.ENDED_PENDING_CONFIRM or policy != "ADOPT", first
        ended = first if first == ll.ENDED_ERROR else lc.on_entry_short(
            "E1", "CANCELLED", filled, PRICE, dust_floor=floor)
    held = float(lc.position.quantity) if lc.position.state == "OPEN" else 0.0
    rec = lc.position.metadata.get("last_entry_outcome", {}).get("dust_floor")
    return ended, held, rec


def _fees():
    reg, as_of = build_default_registry(), date(2026, 12, 3)
    out = {}
    for side in ("BUY", "SELL_TO_CLOSE"):
        e = reg.resolve(instrument_id="BTC-USD", venue_id="kraken", account_class="retail_spot",
                        side=side, size_usd=100.0, as_of_timestamp=as_of)
        out[side] = {"total_bps": float(e.total_bps), "schedule": f"{e.schedule_id} v{e.schedule_version}"}
    out["as_of"] = as_of.isoformat()
    return out


def _blank():
    return {"n": 0, "M1": 0, "M2": 0, "M3": 0, "M3p": 0, "M4_sum": 0.0, "M5_sum": 0.0, "M6": 0}


def _score(acc, q, venue, held, person, floor_rec):
    acc["n"] += 1
    acc["M1"] += int(person)
    acc["M2"] += int(abs(held - venue) > ORDERMIN)
    unexit = 0.0 < held < ORDERMIN
    acc["M3p"] += int(unexit)
    acc["M3"] += int(unexit and isinstance(floor_rec, (int, float)))
    acc["M4_sum"] += (q - held) / q


def cell(rng, q, a, b, n, fees):
    arms = {k: _blank() for k in list(ARMS_CODE) + ["COMPLETE", "UNWIND"]}
    rt_bps = fees["BUY"]["total_bps"] + fees["SELL_TO_CLOSE"]["total_bps"]
    unwind_sells = 0
    for _ in range(n):
        f = _draw_f(rng, a, b)
        fq = f * q
        for name, (policy, fl) in ARMS_CODE.items():
            floor = ORDERMIN if fl == "min" else fl
            ended, held, rec = run_code_arm(policy, floor, q, f)
            person = ended in (ll.ENDED_ERROR, ll.ENDED_DUST)
            _score(arms[name], q, fq, held, person, rec)
        # COMPLETE (modelled): the remainder is sent if the venue would take it, assumed to fill whole
        acc = arms["COMPLETE"]
        if (1.0 - f) * q >= ORDERMIN:
            _score(acc, q, q, q, False, ORDERMIN)
            acc["M6"] += 1
        elif fq >= ORDERMIN:
            _score(acc, q, fq, fq, False, ORDERMIN)
        else:
            _score(acc, q, fq, 0.0, True, ORDERMIN)
        # UNWIND (modelled): the filled part is sold if the venue would take it
        acc = arms["UNWIND"]
        if fq >= ORDERMIN:
            _score(acc, q, 0.0, 0.0, False, ORDERMIN)
            acc["M5_sum"] += rt_bps * f
            unwind_sells += 1
        else:
            _score(acc, q, fq, 0.0, True, ORDERMIN)
    out = {}
    for k, v in arms.items():
        m = v["n"]
        out[k] = {"n": m, "M1": v["M1"] / m, "M2": v["M2"] / m, "M3": v["M3"] / m, "M3p": v["M3p"] / m,
                  "M4": v["M4_sum"] / m, "M5": v["M5_sum"] / m, "M6": v["M6"] / m}
    out["UNWIND"]["sells"] = unwind_sells
    return out


def judge(cells):
    fails, plants = [], {"P1": [], "P2": [], "P3": []}
    for key, c in cells.items():
        h, e, u = c["HOLD_read"], c["ERROR"], c["UNWIND"]
        if not (h["M2"] == 0 and h["M3"] == 0 and h["M3p"] == 0):
            fails.append(f"H1 {key}: M2 {h['M2']}, M3 {h['M3']}, M3' {h['M3p']}")
        if not (h["M1"] <= e["M1"] and h["M1"] <= u["M1"]):
            fails.append(f"H2 {key}: HOLD M1 {h['M1']} vs ERROR {e['M1']}, UNWIND {u['M1']}")
        if not (h["M5"] == 0 and (u["sells"] == 0 or u["M5"] > 0)):
            fails.append(f"H3 {key}: HOLD M5 {h['M5']}, UNWIND M5 {u['M5']} over {u['sells']} sells")
        plants["P1"].append((key, c["P1_floor_zero"]["M3"] > 0))
        plants["P2"].append((key, c["ERROR"]["M2"] > 0))       # P2 IS the ERROR arm in HOLD's place
        p3 = c["P3_floor_unknown"]
        plants["P3"].append((key, p3["M3p"] > 0 and p3["M3"] == 0))
    required = [f"{s}|uniform" for s in ("probe_0.0001547", "live_0.001")]
    plant_red = {}
    for p, rows in plants.items():
        fired = {k for k, ok in rows if ok}
        plant_red[p] = {"fired_in": sorted(fired), "required": required,
                        "RED": all(r in fired for r in required)}
        if not plant_red[p]["RED"]:
            fails.append(f"{p} did not fire in a required cell: {sorted(set(required) - fired)}")
    return fails, plant_red


def run(seeds, n):
    fees = _fees()
    per_seed = {}
    for seed in seeds:
        rng = random.Random(seed)
        cells = {}
        for sname, q in SIZES:
            for fname, a, b in FAMILIES:
                cells[f"{sname}|{fname}"] = cell(rng, q, a, b, n, fees)
        fails, plant_red = judge(cells)
        per_seed[str(seed)] = {"cells": cells, "fails": fails, "plants": plant_red, "GREEN": not fails}
    return {"gate": "mc_rf28_1_short_entry", "prereg": "bd5adaff", "R24": R24, "ordermin": ORDERMIN,
            "sizes": dict(SIZES), "families": {f: [a, b] for f, a, b in FAMILIES}, "n_per_cell": n,
            "fees": fees, "seeds": per_seed, "GREEN": all(v["GREEN"] for v in per_seed.values())}


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--fresh", action="store_true", help="one OS-drawn seed, printed")
    ap.add_argument("--artifact")
    a = ap.parse_args(argv)
    if a.fresh:
        seeds = [random.SystemRandom().randrange(1, 2 ** 31)]
        print("fresh seed", seeds[0])
    else:
        seeds = a.seed or list(R24["seeds"]["fixed"])
    out = run(seeds, a.n)
    text = json.dumps(out, indent=1, sort_keys=True)
    if a.artifact:
        from adaptive_apex.governance import gate_report
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(text + "\n", a.artifact)     # never over a record that says something else
    for seed, v in out["seeds"].items():
        print("seed", seed, "GREEN" if v["GREEN"] else "RED", v["fails"][:5])
    print("GATE", "GREEN" if out["GREEN"] else "RED")
    return 0 if out["GREEN"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
