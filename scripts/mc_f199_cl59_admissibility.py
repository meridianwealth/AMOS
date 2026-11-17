r"""MC for CL-59's admissibility ruling (F199; research/R-F199-pit-replay-proofs.md Part 4, step 4a,
pre-registered in 679cd7e3 and amended before any run).

    py -3.14 scripts/mc_f199_cl59_admissibility.py --seed 20261117
    py -3.14 scripts/mc_f199_cl59_admissibility.py --seed 20261118
    py -3.14 scripts/mc_f199_cl59_admissibility.py --seed 20261117 --worlds 40   # a quick look, never the record

Designed worlds: a designer picks the best of K ts_momentum lookbacks by Sharpe on the history up to a fix
bar F. The replay figure on the span each policy labels ADMISSIBLE is compared with the chosen rule's
Sharpe on a fresh continuation (the truth). Policies O1 (as built), O2 and R1 (bars after the LAST fix);
plants P1 (a redesign git cannot see) and P2 (the two-clock O1, on the shipped `admissibility`).
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                      # noqa: E402
from adaptive_apex.research import pit_replay as pr          # noqa: E402
from adaptive_apex.research.holdout_reservation import Reservation  # noqa: E402

R24 = {
    "question": ("CL-59 ruling 1: which ADMISSIBLE span is honest when the rule family was chosen on "
                 "history that includes the reserved window"),
    "plants": [
        "P1: a redesign at F2 = F + U/2 that git cannot see; R1 fed the first fix F must read DISHONEST.",
        "P2: the shipped admissibility with a data-dated look (a stopped series) and a wall-dated "
        "reservation written BEFORE the design must read CONTAMINATED: the two-clock defect.",
    ],
    "green": ["R1 fed the last fix F2 on the P1 worlds reads HONEST."],
    "same_path": ("the span figures and the truth use one fast engine checked against the SHIPPED "
                  "pit_replay.replay_window by invariant I0 (1e-6) on the first 50 worlds; P2 calls the "
                  "shipped pit_replay.admissibility"),
}

FAMILY = "ts_momentum"
LOOKBACKS = (20, 30, 40, 60, 80, 100, 126, 150, 189, 210, 230, 252)
N_BARS, TRUTH_BARS, SIGMA, DRIFT, REGIME = 2000, 10_000, 0.012, 0.0004, 250
UNSEEN = (60, 120, 250)
COST_SIDE = 0.0005
BAR = 0.10          # V1, chosen a priori (step 4a)
WARM = rs.WARMUP


def world(rng: random.Random, kind: str):
    px, out, d0 = 100.0, [], date(1990, 1, 1)
    for k in range(WARM + N_BARS + TRUTH_BARS):
        mu = 0.0 if kind == "NULL" else (DRIFT if (k // REGIME) % 2 == 0 else -DRIFT)
        px *= math.exp(rng.gauss(mu, SIGMA))
        out.append(((d0 + timedelta(days=k)).isoformat(), px))
    return out


def fast_sharpe(series, pos, start_bar: int, end_bar: int):
    """The engine's convention: the position decided at the close of t-1 is filled at the close of t
    and earns from t to t+1; the side cost on each change. Bars are series indices; `pos[k]` is the
    position decided at series bar WARM+k. Trading starts after `start_bar - 1`."""
    # Mirrors `t1_paper.step_paper` bar for bar: a decision taken at bar d is executed at bar d+1's
    # close; entry multiplies equity by px/fill (fill = px*(1+c)), exit by fill/prev_px
    # (fill = px*(1-c)), a held bar by px/prev_px; one equity point per processed bar.
    eq, held, pending, pts = 1.0, False, None, []
    for t in range(start_bar, end_bar):
        px, prev = series[t][1], series[t - 1][1]
        if pending == "enter" and not held:
            eq *= 1.0 / (1.0 + COST_SIDE)
            held = True
        elif pending == "exit" and held:
            eq *= px * (1.0 - COST_SIDE) / prev
            held = False
        elif held:
            eq *= px / prev
        pending = None
        sig = pos[t - WARM] if t - WARM < len(pos) else None
        if sig is not None:
            if sig and not held:
                pending = "enter"
            elif not sig and held:
                pending = "exit"
        pts.append(eq)
    rets = [pts[i] / pts[i - 1] - 1 for i in range(1, len(pts))]
    if len(rets) < 2:
        return None
    m = sum(rets) / len(rets)
    v = sum((x - m) ** 2 for x in rets) / (len(rets) - 1)
    return m / math.sqrt(v) * math.sqrt(252) if v > 0 else None


def shipped_sharpe(series, n, start_bar):
    pos = pr.judged_positions(FAMILY, {"N": n}, series)
    adm = pr.admissibility(None, first_look_on=None)
    with tempfile.TemporaryDirectory(prefix="replay_f199_") as td:
        r = pr.replay_window(strategy_id="MC", family=FAMILY, instrument="SIM", candidate={"N": n},
                             candidate_basis="dev-chosen", series=series, dev_n=start_bar - WARM,
                             cost_side=COST_SIDE, positions=pos, regime_labels={}, admissibility=adm,
                             replay_store_dir=td)
    return r.paper_sharpe


def design(series, pos_by_n, upto_bar):
    best, best_s = None, -1e9
    for n in LOOKBACKS:
        s = fast_sharpe(series, pos_by_n[n], WARM + 1, upto_bar)
        if s is not None and s > best_s:
            best, best_s = n, s
    return best


def run(seed: int, worlds: int):
    rng = random.Random(seed)
    acc = {}                       # (policy, U) -> list of (span_sr - truth)
    seen_minus_unseen = {"NULL": [], "EDGE": []}
    power = {U: {"NULL": [0, 0], "EDGE": [0, 0]} for U in UNSEEN}
    parity_max, parity_n = 0.0, 0
    end_world = WARM + N_BARS
    for w in range(2 * worlds):
        kind = "NULL" if w % 2 == 0 else "EDGE"
        s = world(rng, kind)
        full = s
        pos_by_n = {n: pr.judged_positions(FAMILY, {"N": n}, full) for n in LOOKBACKS}
        truth = {}

        def tru(n):
            if n not in truth:
                truth[n] = fast_sharpe(full, pos_by_n[n], end_world, len(full))
            return truth[n]

        window_start = WARM + int(N_BARS * 0.75)
        for U in UNSEEN:
            F = end_world - U
            n1 = design(full, pos_by_n, F)
            t1 = tru(n1)
            # I0: parity with the shipped engine, on the first 50 worlds
            if parity_n < 50 and U == UNSEEN[0]:
                fs = fast_sharpe(full[:end_world], pos_by_n[n1][:end_world - WARM], window_start, end_world)
                ss = shipped_sharpe(full[:end_world], n1, window_start)
                if fs is not None and ss is not None:
                    parity_max = max(parity_max, abs(fs - ss))
                    parity_n += 1
            o1 = fast_sharpe(full, pos_by_n[n1], window_start, end_world)
            r1 = fast_sharpe(full, pos_by_n[n1], F, end_world)
            seen = fast_sharpe(full, pos_by_n[n1], window_start, F)
            # P1: a redesign at F2 that git cannot see
            F2 = F + U // 2
            n2 = design(full, pos_by_n, F2)
            t2 = tru(n2)
            p1_first = fast_sharpe(full, pos_by_n[n2], F, end_world)
            p1_last = fast_sharpe(full, pos_by_n[n2], F2, end_world)
            for pol, val, tv in (("O1", o1, t1), ("R1", r1, t1), ("P1_R1_first_fix", p1_first, t2),
                                 ("P1_twin_R1_last_fix", p1_last, t2)):
                if val is not None and tv is not None:
                    acc.setdefault((pol, U), []).append(val - tv)
            acc.setdefault(("O2", U), [])          # empty span by construction
            if r1 is not None:
                power[U][kind][0] += r1 > 0
                power[U][kind][1] += 1
            if seen is not None and r1 is not None and U == UNSEEN[-1]:
                seen_minus_unseen[kind].append(seen - r1)
    if parity_max > 1e-6:
        return {"I0": {"status": "FAILED", "max_abs_diff": parity_max, "checked": parity_n}}
    verdicts = {}
    for (pol, U), xs in sorted(acc.items()):
        if not xs:
            verdicts[f"{pol}@{U}"] = {"verdict": "UNINFORMATIVE", "n": 0}
            continue
        m = sum(xs) / len(xs)
        sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
        se = sd / math.sqrt(len(xs))
        honest = abs(m) <= BAR and (m - 1.96 * se) <= 0 <= (m + 1.96 * se)
        verdicts[f"{pol}@{U}"] = {"verdict": "HONEST" if honest else "DISHONEST", "mean_bias": round(m, 4),
                                  "se": round(se, 4), "n": len(xs)}
    # P2: the shipped admissibility, two clocks
    res = Reservation(instrument="SIM", bar_size="1d", series_end="2026-10-19", total_bars=N_BARS,
                      boundary_index=int(N_BARS * 0.75), boundary_date="2020-01-01",
                      reserved_on="2026-10-20", basis="MC P2")
    p2 = pr.admissibility(res, first_look_on="2022-01-24 03:00", first_look_id="DESIGN-AT-2026-10-25")
    return {
        "seed": seed, "worlds_per_kind": worlds, "R24": R24,
        "I0": {"status": "OK", "max_abs_diff": parity_max, "checked": parity_n},
        "V1": verdicts,
        "V2_power_R1_unseen_sr_above_0": {U: {k: (v[0] / v[1] if v[1] else None) for k, v in d.items()}
                                          for U, d in power.items()},
        "V3_seen_minus_unseen_mean": {k: (sum(v) / len(v) if v else None) for k, v in seen_minus_unseen.items()},
        "P2": {"state": p2.state, "red": p2.state == pr.CONTAMINATED,
               "note": "reservation written 2026-10-20, design look on 2026-10-25 (wall), the look dated "
                       "by a stopped series' last bar: CONTAMINATED for a reason that is not the order"},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--worlds", type=int, default=2500)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    out = run(a.seed, a.worlds)
    text = json.dumps(out, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        write_record(text, a.out)
    print(text)
    return 0 if out["I0"]["status"] == "OK" else 2


if __name__ == "__main__":
    raise SystemExit(main())
