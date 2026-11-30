r"""MC gate for R-CL1006-1 (F10, CL-1006): can a calibration check tell a VENDOR
REVISION of its input bytes from a RULE MOVE?

    py -3.14 scripts/mc_cl1006_calibration_bytes.py                 # fixed seeds, GREEN/RED
    py -3.14 scripts/mc_cl1006_calibration_bytes.py --seed N        # plus a fresh seed
    py -3.14 scripts/mc_cl1006_calibration_bytes.py --plant no-pin  # each plant must read RED

The pre-registration is `research/R-CL1006-1-calibration-bytes-ask.md` section 5,
committed at 02f57467 before this file. This gate reads no live store; it
writes only its record, through `gate_report.write_record`.

Worlds: Roll (1984) 15-minute closes, with an efficient log price as a random walk
and each trade at half a planted spread from it. A registered figure is the Roll
estimate over a closed window. Then one event: N (bars appended after the window),
R (a fraction q of the window's trade sides re-drawn: a vendor revision), or M (the
derivation moves: the window shifted 30 trading days). Policies: D (strict, within
0.01 bps, today's I5), E (+-20%), CS (a window-exact digest pin; a moved digest
reads STATE, otherwise strict).

DETERMINISM: seeds fixed, no clock; two runs print the same sha1.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

OUT = REPO / "artifacts" / "cl1006_calibration_bytes_2026-11-30" / "result.json"

#: a priori (pre-registration section 5): spreads at AIQUY's and ATEYY's scale,
#: one year of a thin ADR's regular-session 15-minute bars, the band just wider
#: than the observed 15.4% move, 200 worlds per cell
SPREADS_BPS = (15.0, 30.0, 56.0)
N_BARS, WINDOW_END, REG_END = 9000, 7000, 7200   # window [0, 7000); 200 newer bars at registration
BLOCK = 2500                                      # a "calendar year" of bars, for the year-block plant
SHIFT_BARS = 30 * 26                              # 30 trading days of 26 regular-session 15m bars
QS = (0.02, 0.10, 0.30)
BAND = 0.20
STRICT_BPS = 0.01                                 # I5's own reproduction tolerance
SIGMA = 0.0015                                    # per-bar efficient-price volatility, a priori
WORLDS = 200
SEEDS = (1006, 20261130)
PLANTS = ("no-pin", "year-block-pin", "tolerance")

R24 = {
    "red": [
        "no-pin: CS ignores the digest and reads a vendor revision as a rule FAIL (I1)",
        "year-block-pin: a per-year pin reads appends inside the window's last year as moved (I3)",
        "tolerance: CS compares within +-20% and passes a rule move (I2)",
    ],
    "green": [
        "CS on the same worlds: STATE on every revision, FAIL on every rule move, PASS on every append",
    ],
    "same_path": ("each plant runs the identical classifier on the identical worlds with one element "
                  "changed: the digest read, the pin's span, or the comparison"),
    "seeds": {"fixed": [1006, 20261130],
              "fresh": "--seed N, recorded in the run's output"},
}


def roll_bps(closes):
    """Roll's estimator on log closes, in bps; None where the first-order
    autocovariance is not negative (the estimator is undefined there)."""
    r = np.diff(np.log(closes))
    if len(r) < 3:
        return None
    c = np.cov(r[1:], r[:-1])[0, 1]
    return None if c >= 0 else float(2.0 * np.sqrt(-c) * 1e4)


def make_world(rng, spread_bps):
    """(efficient log prices, trade sides) for N_BARS bars."""
    m = np.cumsum(rng.normal(0.0, SIGMA, N_BARS)) + np.log(50.0)
    q = rng.choice((-1.0, 1.0), N_BARS)
    return m, q, spread_bps / 1e4


def closes(m, q, s):
    return np.exp(m + q * s / 2.0)


def digest(x):
    return hashlib.sha256(np.round(x, 6).tobytes()).hexdigest()[:16]


def pin_of(series, *, year_block):
    """The pin a derivation records. Window-exact by default; the plant pins the
    calendar-year blocks the window touches, as the cache sidecar's content_blocks do."""
    if not year_block:
        return digest(series[:WINDOW_END])
    last = (WINDOW_END - 1) // BLOCK
    return "|".join(digest(series[b * BLOCK:(b + 1) * BLOCK]) for b in range(last + 1))


def verdict(policy, *, registered, derived, pin, now_pin, plant=None):
    if policy == "D":
        return "PASS" if derived is not None and abs(derived - registered) <= STRICT_BPS else "FAIL"
    if policy == "E":
        return "PASS" if derived is not None and abs(derived - registered) <= BAND * registered else "FAIL"
    # CS
    if plant != "no-pin" and now_pin != pin:
        return "STATE"
    if plant == "tolerance":
        return verdict("E", registered=registered, derived=derived, pin=pin, now_pin=now_pin)
    return verdict("D", registered=registered, derived=derived, pin=pin, now_pin=now_pin)


def one_world(rng, spread_bps, event, q_frac, plant):
    m, q, s = make_world(rng, spread_bps)
    year_block = plant == "year-block-pin"
    at_reg = closes(m[:REG_END], q[:REG_END], s)
    registered = roll_bps(at_reg[:WINDOW_END])
    if registered is None:
        return None
    pin = pin_of(at_reg, year_block=year_block)
    q2 = q.copy()
    if event == "R":
        k = int(round(q_frac * WINDOW_END))
        idx = rng.choice(WINDOW_END, size=k, replace=False)
        q2[idx] = rng.choice((-1.0, 1.0), k)
    now = closes(m, q2, s)                               # every event also appends bars after the window
    now_pin = pin_of(now, year_block=year_block)
    if event == "M":
        derived = roll_bps(now[SHIFT_BARS:WINDOW_END + SHIFT_BARS])
    else:
        derived = roll_bps(now[:WINDOW_END])
    out = {p: verdict(p, registered=registered, derived=derived, pin=pin, now_pin=now_pin,
                      plant=plant if p == "CS" else None) for p in ("D", "E", "CS")}
    out["rel_move"] = None if derived is None else abs(derived - registered) / registered
    return out


def run(seeds, plant=None):
    cells = {}
    for seed in seeds:
        rng = np.random.default_rng(seed)
        for sp in SPREADS_BPS:
            for event, qs in (("N", (None,)), ("R", QS), ("M", (None,))):
                for qf in qs:
                    key = f"{event}" + (f"@q{qf}" if qf is not None else "")
                    for _ in range(WORLDS):
                        w = one_world(rng, sp, event, qf, plant)
                        if w is not None:
                            cells.setdefault(key, []).append(w)
    return cells


def frac(rows, pol, v):
    return sum(r[pol] == v for r in rows) / len(rows) if rows else 0.0


def judge(cells):
    R = [r for k, v in cells.items() if k.startswith("R") for r in v]
    M, N = cells.get("M", []), cells.get("N", [])
    rel10 = sorted(r["rel_move"] for r in cells.get("R@q0.1", []) if r["rel_move"] is not None)
    med = float(np.median(rel10)) if rel10 else 0.0
    p95 = float(np.quantile(rel10, 0.95)) if rel10 else 0.0
    inv = {
        "I1_CS_state_on_every_revision": frac(R, "CS", "STATE") == 1.0,
        "I2_CS_fail_on_every_rule_move": frac(M, "CS", "FAIL") == 1.0,
        "I3_CS_pass_on_every_append": frac(N, "CS", "PASS") == 1.0,
        "I4_band_passes_a_rule_move": frac(M, "E", "PASS") > 0.0,
        "I5_strict_cannot_tell_R_from_M": ({r["D"] for r in R} == {r["D"] for r in M}),
        "I6_revision_moves_figure_by_observed_order": med >= 0.05,
    }
    detail = {
        "worlds": {k: len(v) for k, v in sorted(cells.items())},
        "CS": {k: {x: round(frac(v, "CS", x), 4) for x in ("PASS", "FAIL", "STATE")} for k, v in sorted(cells.items())},
        "D": {k: {x: round(frac(v, "D", x), 4) for x in ("PASS", "FAIL")} for k, v in sorted(cells.items())},
        "E": {k: {x: round(frac(v, "E", x), 4) for x in ("PASS", "FAIL")} for k, v in sorted(cells.items())},
        "I6_rel_move_q0.10": {"median": round(med, 4), "p95": round(p95, 4), "n": len(rel10)},
    }
    return inv, detail


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--plant", choices=PLANTS, default=None)
    a = ap.parse_args(argv)
    seeds = SEEDS + ((a.seed,) if a.seed is not None else ())
    inv, detail = judge(run(seeds, a.plant))
    held = sum(inv.values())
    body = json.dumps({"seeds": list(seeds), "plant": a.plant, "invariants": inv, "detail": detail},
                      indent=1, sort_keys=True)
    sha = hashlib.sha1(body.encode("utf-8")).hexdigest()[:12]
    for k, v in inv.items():
        print(f"  {'OK  ' if v else 'FAIL'} {k}")
    print("  I6 relative move at q=0.10:", detail["I6_rel_move_q0.10"])
    if a.plant:
        red = [k for k, v in inv.items() if not v]
        print(f"PLANT {a.plant}: " + (f"RED (plant seen) {red}" if red else "GREEN - PLANT MISSED"))
        return 1 if red else 0
    if a.seed is None:
        from adaptive_apex.governance import gate_report as _gr
        _gr.write_record(body, OUT)
    green = all(inv.values())
    print(f"CL1006 GATE {'GREEN' if green else 'RED'}: {held} of {len(inv)} invariants hold; "
          f"seeds {list(seeds)}; sha1 {sha}")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
