"""MC V-gate / BREAK-TEST for the shadow-proposal seam (build order line
9, item 3). Seed 20260916.

QUESTION. The seam's `no_change` head forecasts the funnel's state one
window ahead from base rates over a ROLLING history window (HISTORY_DAYS
= 28, a priori, UNRULED). Is that rule skilful over the uniform baseline
every row carries, is it beaten by persistence ("in 7 days the funnel
reads what it reads today") or by an oracle that knows the generating
chain, and does the rolling window earn its keep when the regime shifts?

DATA. Two worlds:
  real       the funnel's own daily state series replayed through
             `creation_funnel.measure_creation_funnel` (one reader) —
             27-odd days as of 2026-09-19. REPORTED, never gated: too
             short to separate any two rules.
  synthetic  a 3-state Markov chain with the transition matrix fitted
             (add-one) from the real series, run N_DAYS days; the oracle
             is the chain's own 7-step conditional distribution.
  shift      the same chain, but from day N_DAYS/2 the STARVING row of
             the matrix is made sticky (P(STARVING->STARVING) = 0.6) —
             the regime shift a starvation is.

RULES COMPARED (each a probability vector over {STARVING, IDLE, FLOWING}
for the state HORIZON days ahead):
  uniform      the pool baseline (1/3 each).
  persistence  all mass on today's state (Dirichlet-smoothed 0.9/0.05/0.05
               so the log score is finite).
  marginal_W   base rates over the last W days, refitted daily — the rule
               the FIRST RUN of this gate REFUTED (RED on (b): 0.648 vs
               oracle 0.520; today's state carries information the
               marginal throws away). Kept as the comparator.
  markov_W     SHIPPED with W = HISTORY_DAYS: a day-to-day transition
               matrix fitted (add-one) on the last W days, raised to the
               horizon, read at today's state (fit_no_change).
  markov_{7,14,56} / marginal_{7,14,56}  other windows — REPORTED, to
               place the a-priori 28.
  frozen       marginal fitted once on the first W days, never refitted —
               the rule the rolling window is chosen AGAINST.
  oracle       the chain's true 7-step conditional from today's state.

SCORES. Multiclass Brier per day; skill = 1 - Brier_rule / Brier_uniform.
Bootstrap over days, N_BOOT resamples, common seed, for the 2.5% quantile.

THE GATE, PRE-REGISTERED (written before the first run):
  GREEN iff, on the SYNTHETIC world,
    (a) the shipped rule's skill 2.5% bootstrap quantile > 0, AND
    (b) no compared rolling rule (markov_W / marginal_W over WINDOWS)
        beats shipped by more than TOL_ABS mean Brier WITH the paired
        bootstrap 2.5% quantile of the difference above zero (else the
        gate names the winner and is RED: ship that instead); the gap
        to the oracle is REPORTED as the finite-sample floor, AND
        HARNESS DEFECT 2, FOUND BY RUN 2 (2026-09-19), kept as a note:
        (b) was first written "shipped <= oracle + TOL_ABS". Wrong
        criterion: the oracle KNOWS the generating matrix; a marginal
        fitted ONCE on 28 days and never refitted (frozen) sat 0.05
        above it, and every finite-window rule sat 0.05-0.13 above it,
        so the bar was unattainable by construction and (b) measured
        estimation noise, not a rule defect. Corrected to the relative
        form line 8's gate uses (the check corrected on its own
        evidence; the build not shaped to the check — R3).
    (c) persistence does not beat shipped by more than TOL_ABS (else
        the gate names persistence and is RED: ship that instead), AND
  on the SHIFT world,
    (d) shipped mean Brier on the second half < frozen mean Brier on
        the second half (the rolling window adapts; frozen does not) —
        a harness that cannot see a regime shift cannot guard one.
  HISTORY, kept on the record: run 1 (2026-09-19) shipped marginal_28
  and was RED on (b) alone — (a), (c), (d) held. The gate named the
  conditional rule; the module was changed to it; run 2 is below.
  The real series is REPORTED with every rule's Brier and no verdict.
Exit 1 on RED.

THE WORLDS' FIT, PINNED (F118 / CL-470, R-CL470-1, RULED by Hussain, ledger
addendum 1013; a section 46.3 repair; prediction in
artifacts/f118_shadow_repair_prediction_2026-11-04.md). The synthetic and
shift worlds are fitted from `FIT_SERIES`, the funnel's daily states as they
read on `FIT_AS_OF`, never from the wall clock's newest day. A re-fit moves both
by a dated act under addendum 953, its world registered with the predicted
verdict before any run reads it. The series is carried on the gate because the
store CANNOT re-read it: `creation_funnel._tail_rows` caps at 4 MB, so an as-of
read drifts as the ledger grows (the same date reads 16 IDLE days on 2026-11-04).
The live funnel stays REPORTED and never gated.
The shift world's stay-starving odds are RELATIVE to the fitted row: from day
N_DAYS/2 the odds of LEAVING STARVING halve, which doubles the expected spell (a
priori: a shift INTO deeper starvation at any fitted row). The old constant 0.6
read as a shift OUT of starvation once the fitted row passed 0.6.
"""
from __future__ import annotations

import json
import os
import random
import sys
from typing import Dict, List, Sequence

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.research import shadow_proposals as sp   # noqa: E402
from adaptive_apex.research.cell_prediction import brier     # noqa: E402

SEED = 20260916
N_DAYS = 3000
N_BOOT = 400
TOL_ABS = 0.02
STATES = list(sp.STATES)
H = sp.HORIZON_DAYS
WINDOWS = (7, 14, sp.HISTORY_DAYS, 56)
#: R-CL470-1: the pinned end date, the last day the gate read GREEN on this code.
FIT_AS_OF = "2026-10-28"
#: Derived from data: `sp.state_history(root, FIT_AS_OF, days=60)` over the two
#: judgement ledgers as they stood on FIT_AS_OF (rows dated on or before it, then
#: the reader's own 4 MB cap); first day 2026-08-30. Run-length, oldest first.
#: STARVING row 0.909/0.045/0.045, the matrix ruling 1013 quotes.
FIT_SERIES_RUNS = (("FLOWING", 9), ("IDLE", 1), ("FLOWING", 7), ("IDLE", 1),
                   ("FLOWING", 22), ("STARVING", 20))
FIT_SERIES = [state for state, n in FIT_SERIES_RUNS for _ in range(n)]
#: R-CL470-1 (iii): enough days for the real branch to score any compared rule.
REAL_DAYS_NEEDED = max(WINDOWS) + H + 2


def shifted_stay(fitted_stay: float) -> float:
    """R-CL470-1 (iv): the post-shift P(STARVING->STARVING): the odds of leaving
    halve, so it is always a shift INTO deeper starvation."""
    return 1.0 - (1.0 - fitted_stay) / 2.0


def fit_matrix(series: Sequence[str]) -> Dict[str, Dict[str, float]]:
    counts = {a: {b: 1.0 for b in STATES} for a in STATES}    # add-one
    for a, b in zip(series, series[1:]):
        if a in counts and b in counts:
            counts[a][b] += 1.0
    return {a: {b: v / sum(row.values()) for b, v in row.items()}
            for a, row in counts.items()}


def step_matrix(m, k: int) -> Dict[str, Dict[str, float]]:
    """m^k by repeated multiplication (3x3; k small)."""
    out = {a: {b: (1.0 if a == b else 0.0) for b in STATES} for a in STATES}
    for _ in range(k):
        nxt = {a: {b: sum(out[a][c] * m[c][b] for c in STATES) for b in STATES}
               for a in STATES}
        out = nxt
    return out


def simulate(m, n: int, rng: random.Random, start: str,
             shift_at: int = -1, sticky: float = 0.0) -> List[str]:
    series = [start]
    cur = m
    for t in range(1, n):
        if t == shift_at:
            cur = {a: dict(row) for a, row in m.items()}
            rest = 1.0 - sticky
            others = [s for s in STATES if s != sp.STARVING]
            tot = sum(cur[sp.STARVING][s] for s in others) or 1.0
            cur[sp.STARVING] = {sp.STARVING: sticky,
                                **{s: rest * cur[sp.STARVING][s] / tot for s in others}}
        r = rng.random()
        acc = 0.0
        nxt = STATES[-1]
        for s in STATES:
            acc += cur[series[-1]][s]
            if r <= acc:
                nxt = s
                break
        series.append(nxt)
    return series


def persistence_probs(state: str) -> Dict[str, float]:
    return {s: (0.9 if s == state else 0.05) for s in STATES}


def markov_probs(series: Sequence[str], t: int, w: int) -> Dict[str, float]:
    """The conditional rule the FIRST RUN of this gate named (2026-09-19):
    a transition matrix fitted (add-one) on the last `w` days, raised to
    the horizon, read at today's state — `shadow_proposals.fit_no_change`
    as shipped after that run."""
    hist = [{"state": s} for s in series[max(0, t - w + 1): t + 1]]
    return sp.fit_no_change(hist)["probs"]


def marginal_probs(series: Sequence[str], t: int, w: int) -> Dict[str, float]:
    """The rule the first run REFUTED: base rates over the last `w` days,
    ignoring today's state. Kept as a comparator so the refutation stays
    on the record."""
    hist = [{"state": s} for s in series[max(0, t - w + 1): t + 1]]
    return sp.fit_marginal(hist)["probs"]


def score_world(series: Sequence[str], m_true=None, shift_at: int = -1) -> dict:
    """Per-day Brier for each rule, predicting series[t+H] from data <= t."""
    per: Dict[str, List[float]] = {}
    w0 = max(WINDOWS)
    frozen = sp.fit_marginal([{"state": s} for s in series[:sp.HISTORY_DAYS]])["probs"]
    oracle_m = step_matrix(m_true, H) if m_true else None
    days = []
    for t in range(w0, len(series) - H):
        actual = series[t + H]
        days.append(t)
        rules = {"uniform": sp.uniform(),
                 "persistence": persistence_probs(series[t]),
                 "frozen": frozen}
        for w in WINDOWS:
            rules[f"markov_{w}"] = markov_probs(series, t, w)
            rules[f"marginal_{w}"] = marginal_probs(series, t, w)
        if oracle_m:
            rules["oracle"] = oracle_m[series[t]]
        for name, p in rules.items():
            per.setdefault(name, []).append(brier(p, actual, STATES))
    out = {"n_days": len(days), "mean_brier": {k: sum(v) / len(v) for k, v in per.items()}}
    if shift_at > 0:
        idx = [i for i, t in enumerate(days) if t >= shift_at]
        out["second_half_brier"] = {k: sum(v[i] for i in idx) / len(idx)
                                    for k, v in per.items()}
    out["_per"] = per
    return out


def bootstrap_skill(per: Dict[str, List[float]], rule: str, rng: random.Random) -> dict:
    n = len(per[rule])
    q = []
    for _ in range(N_BOOT):
        idx = [rng.randrange(n) for _ in range(n)]
        mb = sum(per[rule][i] for i in idx) / n
        ub = sum(per["uniform"][i] for i in idx) / n
        q.append(1.0 - mb / ub if ub else 0.0)
    q.sort()
    return {"skill_mean": 1.0 - (sum(per[rule]) / n) / (sum(per["uniform"]) / n),
            "skill_q025": q[int(0.025 * N_BOOT)], "skill_q975": q[int(0.975 * N_BOOT) - 1]}


def main() -> int:
    rng = random.Random(SEED)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    shipped = f"markov_{sp.HISTORY_DAYS}"
    report = {"seed": SEED, "shipped": shipped, "tol_abs": TOL_ABS}

    # ---- real, REPORTED
    import datetime as dt
    today = dt.date.today().isoformat()   # orchestration only: which days to replay
    real = [h["state"] for h in sp.state_history(root, today, days=REAL_DAYS_NEEDED)
            if h.get("state")]
    report["real"] = {"n_days": len(real), "reported_never_gated": True, "as_of": today,
                      "state_mix": {k: real.count(k) for k in STATES}}
    if len(real) >= REAL_DAYS_NEEDED:
        r = score_world(real)
        report["real"]["mean_brier"] = r["mean_brier"]
    else:
        report["real"]["note"] = (f"UNSCORED: {len(real)} measured days < {REAL_DAYS_NEEDED} "
                                  "needed to score any rule; REPORTED only")
    # R-CL470-1: the worlds stand on the pinned fit, never on the read above
    m = fit_matrix(FIT_SERIES)
    report["fit"] = {"as_of": FIT_AS_OF, "days": len(FIT_SERIES), "runs": FIT_SERIES_RUNS}
    report["fitted_matrix"] = m

    # ---- synthetic stationary
    start = FIT_SERIES[-1]
    syn = simulate(m, N_DAYS, rng, start)
    s = score_world(syn, m_true=m)
    bs = bootstrap_skill(s["_per"], shipped, rng)
    report["synthetic"] = {"n_days": s["n_days"], "mean_brier": s["mean_brier"],
                           "shipped_bootstrap": bs,
                           "state_mix": {k: syn.count(k) / len(syn) for k in STATES}}
    a = bs["skill_q025"] > 0.0
    b, winner = True, None
    per = s["_per"]
    for name in sorted(per):
        if name in (shipped, "uniform", "persistence", "frozen", "oracle"):
            continue
        gap = s["mean_brier"][shipped] - s["mean_brier"][name]
        if gap > TOL_ABS:
            n = len(per[shipped]); q = []
            for _ in range(N_BOOT):
                idx = [rng.randrange(n) for _ in range(n)]
                q.append(sum(per[shipped][i] - per[name][i] for i in idx) / n)
            q.sort()
            if q[int(0.025 * N_BOOT)] > 0.0:
                b, winner = False, {"rule": name, "gap": gap,
                                    "gap_q025": q[int(0.025 * N_BOOT)]}
                break
    report["synthetic"]["oracle_gap_reported"] = (
        s["mean_brier"][shipped] - s["mean_brier"]["oracle"])
    c = s["mean_brier"]["persistence"] >= s["mean_brier"][shipped] - TOL_ABS

    # ---- shift
    stay_after = shifted_stay(m[sp.STARVING][sp.STARVING])
    report["shift_world"] = {"fitted_stay": m[sp.STARVING][sp.STARVING], "stay_after": stay_after,
                             "basis": "a priori: the odds of leaving STARVING halve (R-CL470-1 iv)"}
    sh = simulate(m, N_DAYS, rng, start, shift_at=N_DAYS // 2, sticky=stay_after)
    t = score_world(sh, m_true=m, shift_at=N_DAYS // 2)
    report["shift"] = {"n_days": t["n_days"], "mean_brier": t["mean_brier"],
                       "second_half_brier": t["second_half_brier"],
                       "state_mix_second_half": {k: sh[N_DAYS // 2:].count(k) / (N_DAYS // 2)
                                                 for k in STATES}}
    d = t["second_half_brier"][shipped] < t["second_half_brier"]["frozen"]
    best_w = min(WINDOWS, key=lambda w: t["second_half_brier"][f"markov_{w}"])
    report["shift"]["best_window_after_shift"] = best_w

    report["gate"] = {"a_skill_q025_positive": a, "b_no_rule_beats_shipped": b,
                      "c_persistence_not_better": c, "d_rolling_beats_frozen_after_shift": d}
    green = all((a, b, c, d))
    report["verdict"] = "GREEN" if green else "RED"
    if not c:
        report["gate"]["names_winner"] = "persistence"
    if winner:
        report["gate"]["names_winner"] = winner
    print(json.dumps(report, indent=1, default=str))
    out = os.path.join(root, "artifacts", "mc_shadow_proposals.json")
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(report, indent=1, default=str), os.path.abspath(out))
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
