"""mc_cl1239_forward_exit — the gate pre-registered in
research/R-CL1239-1-CL1279-1-forward-exit-four-steps.md section 4 (commit 85db8459; pre-registration 2 at 031c7466; 3 at 2c01c7b1; 4 at 544b3de3).

F50 / R-CL1239-1, R-CL1279-1, CL-1313, CL-1363 (session A10). Synthetic worlds only; no store is read.

  py -3.14 scripts/mc_cl1239_forward_exit.py [--seed N ...] [--reps N] [--out PATH]

Arms (each a policy over identical simulated paths): the exit rule O3' (FUTILE at two months when every
deciding reading is UNDECIDED, never a retirement), the profile-free sequential reading (5-bar block means
against the SHIPPED containment.uniform_half_width), and the SE-aware fall test (scored by the SHIPPED
forward_exposure.score_from_path). Each plant swaps exactly one rule over the same paths.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.testing.containment import uniform_half_width  # noqa: E402
from adaptive_apex.testing.forward_exposure import score_from_path  # noqa: E402
from adaptive_apex.testing.t1_paper import PAPER_WEIGHT  # noqa: E402

ARTIFACT = os.path.join(REPO, "artifacts", "mc_cl1239_forward_exit.json")

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "--plant-hold-forever: UNDECIDED holds without limit (O1); no FUTILE is ever recorded",
        "--plant-forced-verdict: Wald truncation, retire at the horizon if the point estimate is "
        "below 0 (O2); retires genuine Sharpe 1 above alpha + 2se",
        "--plant-fixed-fall: the shipped fixed 0.10 fall margin; flags no-decay paths above 0.30",
    ],
    "green": [
        "I1 O3' retires nothing, and records FUTILE at T = 42",
        "I2 sequential reading: ABSENT on genuine Sharpe 1, 2 and PRESENT on dead Sharpe 0 at most "
        "0.05 + 2se, every horizon",
        "I3 anti-vacuity: ABSENT on Sharpe -2 at T = 252 above twice the I2 size bar",
        "I4 SE-aware fall test: no-decay flagged at most 0.10 every horizon; Sharpe 2 -> -3 flagged "
        "above its no-decay rate + 2se at T = 126 and 252",
    ],
    "same_path": "every arm and plant reads the identical seeded paths; the sequential reading uses the "
                 "shipped containment.uniform_half_width and the fall test the shipped score_from_path",
    "seeds": {"fixed": [7, 11], "fresh": "the run day"},
}

VOL = 0.015
HORIZONS = (42, 126, 252)
FUTILE_AT = 42
BLOCK = 5
ALPHA = 0.05
FALL_PP = 0.10
Z = 1.645


def _days(n, start=dt.date(2026, 1, 5)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _returns(sr_fn, T, rng):
    return [rng.gauss(sr_fn(t, T) * VOL / math.sqrt(252), VOL) for t in range(T)]


def sequential(rets, block=BLOCK):
    """PRESENT / ABSENT / UNDECIDED on non-overlapping block means against 0."""
    k = len(rets) // block
    if k < 2:
        return "UNDECIDED"
    means = [sum(rets[i * block:(i + 1) * block]) / block for i in range(k)]
    m = sum(means) / k
    var = sum((x - m) ** 2 for x in means) / (k - 1)
    hw = uniform_half_width(var, k, alpha=ALPHA)
    if m - hw > 0:
        return "PRESENT"
    if m + hw < 0:
        return "ABSENT"
    return "UNDECIDED"


def exit_rule(state, T, *, hold_forever=False, forced=False, rets=None):
    """O3': at FUTILE_AT and after, an UNDECIDED world is FUTILE; nothing retires.
    Plants: hold_forever never records FUTILE; forced retires on the point estimate."""
    if forced and T >= FUTILE_AT and state == "UNDECIDED":
        return "RETIRE" if sum(rets) / len(rets) < 0 else "HOLD"
    if state == "UNDECIDED" and T >= FUTILE_AT and not hold_forever:
        return "FUTILE"
    return "HOLD"


def _score_rows(rets):
    ds = _days(len(rets) + 1)
    eq = [1.0]
    for r in rets:
        eq.append(eq[-1] * (1 + r))
    path = list(zip(ds, eq))
    rows = []
    for k in range(1, len(rets) + 1):
        rec = score_from_path(path[:k + 1], weight=PAPER_WEIGHT)
        if rec.get("score") is None:
            continue
        rows.append({"period_end": ds[k], "running_score": float(rec["score"]),
                     "running_score_basis": {"n_returns": rec["n_returns"],
                                             "returns_per_year": rec["returns_per_year"],
                                             "se": rec["se"]}})
    for r in rows[: len(rows) // 2]:      # the live store: no basis on the earliest rows
        r.pop("running_score_basis")
    return rows


def fell(rows, *, fixed=False, window=5):
    if len(rows) < 2 * window:
        return None
    vals = [r["running_score"] for r in rows]
    early = sum(vals[:window]) / window
    late = sum(vals[-window:]) / window
    if fixed:
        return late < early - FALL_PP
    ref = rows[-1]["running_score_basis"]
    q, n_ref = ref["returns_per_year"], ref["n_returns"]
    sr_p = rows[-1]["running_score"] / (PAPER_WEIGHT * math.sqrt(q))
    c2 = PAPER_WEIGHT ** 2 * q * (1 + sr_p ** 2 / 2)

    def n_at(i):
        b = rows[i].get("running_score_basis")
        return b["n_returns"] if b else n_ref - (len(rows) - 1 - i)
    n_e, n_l = n_at(window // 2), n_at(len(rows) - 1 - window // 2)
    sd = math.sqrt(max(c2 * (1 / max(n_e, 1) - 1 / max(n_l, 1)), 0.0))
    return late < early - max(FALL_PP, Z * sd)


def _rate(xs):
    n = len(xs)
    p = sum(1 for x in xs if x) / n
    return p, math.sqrt(p * (1 - p) / n)


def run(seed, reps):
    rng = random.Random(seed)
    seq_cells = {"S2": lambda t, T: 2.0, "S1": lambda t, T: 1.0, "S0": lambda t, T: 0.0,
                 "S-1": lambda t, T: -1.0, "S-2": lambda t, T: -2.0}
    fall_cells = {"S0": lambda t, T: 0.0, "S1": lambda t, T: 1.0, "S2": lambda t, T: 2.0,
                  "S2to0": lambda t, T: 2.0 if t < T / 2 else 0.0,
                  "S2to-3": lambda t, T: 2.0 if t < T / 2 else -3.0}
    seq, ex, fl = {}, {}, {}
    size_bar = ALPHA + 2 * math.sqrt(ALPHA * (1 - ALPHA) / reps)
    for T in HORIZONS:
        for name, fn in seq_cells.items():
            paths = [_returns(fn, T, rng) for _ in range(reps)]
            states = [sequential(p) for p in paths]
            # pre-registration 3 (2c01c7b1): the no-verdict share is keyed OPEN
            seq[f"{name}@{T}"] = {("OPEN" if s == "UNDECIDED" else s):
                                  round(sum(1 for x in states if x == s) / reps, 4)
                                  for s in ("PRESENT", "ABSENT", "UNDECIDED")}
            healthy = [exit_rule(s, T) for s in states]
            forever = [exit_rule(s, T, hold_forever=True) for s in states]
            forced = [exit_rule(s, T, forced=True, rets=p) for s, p in zip(states, paths)]
            ex[f"{name}@{T}"] = {
                "healthy_retire": sum(1 for x in healthy if x == "RETIRE") / reps,
                "healthy_futile": sum(1 for x in healthy if x == "FUTILE") / reps,
                "forever_futile": sum(1 for x in forever if x == "FUTILE") / reps,
                "forced_retire": round(sum(1 for x in forced if x == "RETIRE") / reps, 4)}
        for name, fn in fall_cells.items():
            rows = [_score_rows(_returns(fn, T, rng)) for _ in range(reps)]
            se_aware = [fell(r) for r in rows]
            fixed = [fell(r, fixed=True) for r in rows]
            fl[f"{name}@{T}"] = {"se_aware": round(_rate(se_aware)[0], 4),
                                 "se_aware_se": round(_rate(se_aware)[1], 4),
                                 "fixed": round(_rate(fixed)[0], 4)}
    i1 = (all(v["healthy_retire"] == 0 for v in ex.values())
          and any(ex[f"{c}@{FUTILE_AT}"]["healthy_futile"] > 0 for c in seq_cells))
    i2 = all(seq[f"{c}@{T}"]["ABSENT"] <= size_bar for c in ("S1", "S2") for T in HORIZONS) and \
        all(seq[f"S0@{T}"]["PRESENT"] <= size_bar for T in HORIZONS)
    i3 = seq["S-2@252"]["ABSENT"] > 2 * size_bar
    nodecay = [fl[f"{c}@{T}"]["se_aware"] for c in ("S0", "S1", "S2") for T in HORIZONS]
    i4 = max(nodecay) <= 0.10 and all(
        fl[f"S2to-3@{T}"]["se_aware"] > max(fl[f"{c}@{T}"]["se_aware"] + 2 * fl[f"{c}@{T}"]["se_aware_se"]
                                            for c in ("S0", "S1", "S2"))
        for T in (126, 252))
    plants = {
        "--plant-hold-forever": all(ex[f"{c}@252"]["forever_futile"] == 0 for c in seq_cells)
                                and any(seq[f"{c}@252"]["OPEN"] > 0 for c in seq_cells),
        "--plant-forced-verdict": ex[f"S1@{FUTILE_AT}"]["forced_retire"] > size_bar,
        "--plant-fixed-fall": max(fl[f"{c}@{T}"]["fixed"] for c in ("S0", "S1", "S2")
                                  for T in HORIZONS) > 0.30,
    }
    ok = i1 and i2 and i3 and i4 and all(plants.values())
    return {"seed": seed, "reps": reps, "size_bar": round(size_bar, 4),
            "sequential": seq, "exit": ex, "fall": fl,
            "invariants": {"I1": i1, "I2": i2, "I3": i3, "I4": i4}, "plants_red": plants,
            "verdict": ("GREEN" if ok else "RED") +
                       f" - {sum(plants.values())} of {len(plants)} plants RED; I1 {i1} I2 {i2} I3 {i3} I4 {i4}"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--out", default=ARTIFACT)
    args = ap.parse_args(argv)
    seeds = args.seed or R24["seeds"]["fixed"]
    payload = {"gate": "mc_cl1239_forward_exit", "prereg": "544b3de3",
               "runs": [run(s, args.reps) for s in seeds]}
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(payload, indent=2, sort_keys=True), args.out)
    for r in payload["runs"]:
        print(f"seed {r['seed']}: {r['verdict']}")
    return 0 if all(r["verdict"].startswith("GREEN") for r in payload["runs"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
