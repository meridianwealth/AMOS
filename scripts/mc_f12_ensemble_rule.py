r"""MC gate and measurement for the ensemble station's COST RULE (CL-45 / CL-51)
— the third design addendum 772 named and refused to choose: pooled by default,
ensembled below a round-trip level, with the level derived by a rule fixed
BEFORE the data was read (`research/R-F12-ensemble-rule.md` §0, committed
a375446 before this script ran).

    py -3.14 scripts/mc_f12_ensemble_rule.py                 # planted worlds: K1-K5, GREEN
    py -3.14 scripts/mc_f12_ensemble_rule.py --all-plants    # the three plants, each RED
    py -3.14 scripts/mc_f12_ensemble_rule.py --real --run-on 2026-10-19
                                                             # the 110 cells: the sweep, L,
                                                             # the holdout verdict, K0, the
                                                             # merge window, the trial count
    py -3.14 scripts/mc_f12_ensemble_rule.py --real --cl297-check
                                                             # the shipped real_cells path
                                                             # against the kept-alive one

RESEARCH ONLY. Nothing in the loops reads this; the recommendation it produces
goes to Hussain through amos-assistant and is built only on his word.

THE RULE (§0.3, verbatim in spirit)
====================================
Inside the development span: FIT = the first 2/3 of development bars, VALIDATE
= the rest. For each cost on a UNIFORM sweep, the pooled member is chosen on
FIT and both policies are scored on VALIDATE; `d(c)` is the paired mean over
cells of (pooled − ensemble). **L is the first zero-crossing of `d(c)` going
up in cost**, interpolated linearly between adjacent grid points; `d ≤ 0`
everywhere gives L = ∞ (always the ensemble), `d(0) > 0` gives L = 0 (always
pooled). The HOLDOUT is read once, at the registered per-instrument costs, for
the verdict table of §0.4.

WHY THE ENSEMBLE IS CHARGED THE WAY IT IS, STATED
==================================================
`spec_ensemble.ensemble` averages the members' NET streams, so the ensemble
(A) is charged the MEAN member turnover. The ensemble that trades the averaged
position (A*) is charged `c/2 · |p̄_t − p̄_{t−1}|`, and by the triangle
inequality that is never more. K5 holds the identity on every cell; the gap is
reported; the decision is read on A, the object the 772 table measured.

THE INVARIANTS
===============
  K0  the derived net streams equal `run_specifications.single_returns` on
      every real cell at one cost (the candidate and one seeded member).
  K1  `d(c)` on the planted E- and P-worlds: its sign per grid point is
      recorded; on the planted worlds it must be negative at the E cost and
      positive at the P cost in the population run (that is what "the truth
      is measured, not assumed" means here).
  K2  on E-worlds (the ensemble should win) the rule's L lies ABOVE the
      world's cost; on P-worlds BELOW it; each in at least 90% of worlds.
  K3  the null is calibrated: on edge-free worlds read GROSS, C(L)'s mean
      holdout Sharpe is within 3 standard errors of 0, its pass rate within
      3 binomial standard errors of the analytic unselected rate, AND the
      paired excess C - (A+B)/2 is within 3 of its own standard errors of 0
      (the statistic that sees a once-per-world leak), so choosing L cannot
      leak the holdout.
  K4  the neighbours L/2 and 2L pick the same policy as L on the E- and
      P-worlds (stability on worlds where the truth is known; on data it is
      REPORTED under §0.4's STABLE / KNIFE-EDGED rule).
  K5  A* ≥ A net of cost on every cell at every cost.

THE PLANTS (one shipped function rebound each, restored in `finally`, the
identical worlds at the identical seed as the GREEN twin)
  --plant-ensemble-overcharged  the ensemble charged the sweep's maximum
                              whatever the cost → L = 0 → pooled on E-worlds.
                              K2 RED.

TWO DEFECTS IN THIS GATE'S OWN FIRST FORM, FOUND BY RUNNING IT (2026-10-19)
  * the planted truth went through the rebindable ensemble name, so the
    overcharge plant moved the truth with it and read GREEN; the truth now
    calls the shipped station by its original binding;
  * the leak plant read z = +1.38 on C's own null mean — one L per world of
    eight cells inflates it by about one standard error — and was caught
    only once K3 gained the paired excess C - (A+B)/2, whose noise is a
    fraction of C's. The "charged twice" plant was also too weak to move L
    below an E cost of c*/8 and became the fixed maximum charge.
  The rule, the sweep, the split and the real measurement did not change.
  --plant-ensemble-cost-free  the ensemble averaged from GROSS member streams
                              whatever the cost → L = ∞ → the ensemble on
                              P-worlds. K2 RED.
  --plant-line-on-holdout     `d(c)` read on the HOLDOUT instead of VALIDATE.
                              K3 RED.

R1 — PROVENANCE: the sweep, the split share, the pass bar's third and the
verdict bars are §0's, chosen a priori and cited there; every other figure is
derived from data by this script; the planted worlds' truth is measured in
population and recorded.

DETERMINISM: one seed, threaded (`--seed`); no clock in any path (`--run-on`
is the recorded day); `--twice` runs the planted-world invariants twice and
diffs them.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import fit_arms as fa          # noqa: E402
from adaptive_apex.research import holdout as ho           # noqa: E402
from adaptive_apex.research import spec_ensemble as se     # noqa: E402

R24 = {
    "red": [
        "--plant-ensemble-overcharged: the ensemble is charged the sweep's "
        "maximum whatever the cost, so d(c) > 0 from the first grid point and "
        "L = 0; on the E-worlds, where the ensemble should win, the rule picks "
        "pooled. K2 RED.",
        "--plant-ensemble-cost-free: the ensemble is averaged from gross "
        "member streams whatever the cost, so d(c) <= 0 everywhere and L = "
        "inf; on the P-worlds, where pooled should win, the rule picks the "
        "ensemble. K2 RED.",
        "--plant-line-on-holdout: d(c) is read on the holdout, so the level "
        "is chosen on the window the verdict is read on. K3 RED - the null "
        "worlds' C(L) reads above an unselected stream.",
    ],
    "green": ["the same worlds, the same seed, no flag: K1-K5 OK, exit 0."],
    "same_path": (
        "`_ensemble_stream` is the one function that builds the ensemble's "
        "net stream and `_rule_span` the one that names the span d(c) is read "
        "on; a plant rebinds exactly one of them at module level and restores "
        "it in a finally block. Plant and twin consume the identical worlds "
        "at the identical seed."
    ),
    "seeds": {"fixed": [20261019], "fresh": "--seed, run on the day"},
}

PERIODS = fa.PERIODS_PER_YEAR
SWEEP_BPS: Tuple[float, ...] = (0.0, 2.5, 5.0, 10.0, 20.0, 40.0, 80.0, 160.0)
FIT_SHARE = 2.0 / 3.0                 # §0.1: FIT = the first 2/3 of development bars
SPEED_LIMIT_SR = fa.PASS_BAR / 3.0    # §0.2 C2: one third of the ruled pass bar
MERGE_LINE = 0.95                     # CL-51's line, Carver, a priori
SE_BAR = 1.0                          # §0.4: the verdict bars are 1 paired se
STABLE_BAR = 1.0
K2_SHARE = 0.90
K3_SE = 3.0

# planted worlds (§0.7)
WORLDS = 60
NULL_WORLDS = 200
INSTRUMENTS = ("A", "B", "C", "D")
FAMILIES = ("fam1", "fam2")
SPEEDS = (1, 2, 4, 8, 16)
COMPONENTS = 3      # latent components; member j reads component j mod 3
BARS = 6000
PHI = 0.95          # persistence of each latent component
MU = 0.0100         # bar drift per unit of the latent drive; a PLANTED world's level, chosen so the
                    # ensemble's population margin over the best member clears one world's
                    # sampling noise (the population Sharpe is measured and recorded, not assumed)
SD = 0.01
READ_NOISE = 0.5    # sd of each member's read of its component, relative to the unit latent
POP_BARS = 200_000
TRUTH_SEED = 0
E_FACTOR = 1.0 / 8.0
P_FACTOR = 8.0


# ---------------------------------------------------------------------------
# cells: positions once, net returns at any cost
# ---------------------------------------------------------------------------
class Member:
    """One grid member on one series: dates, bar log returns and positions,
    all aligned from the first scored bar."""
    __slots__ = ("key", "dates", "logret", "pos")

    def __init__(self, key: str, dates: Sequence[str], logret: Sequence[float],
                 pos: Sequence):
        self.key, self.dates, self.logret, self.pos = key, list(dates), list(logret), list(pos)

    def net(self, cost: float) -> List[float]:
        """`single_returns`' arithmetic: the bar's log return while held the
        bar before, `cost/2` on every position change. `pos[-1]` before the
        first scored bar is 0, as `positions.get(i - 1, 0)` reads it."""
        half = cost / 2.0
        out = []
        held = 0
        for r, p in zip(self.logret, self.pos):
            v = r if held else 0.0
            if p != held:
                v -= half
            out.append(v)
            held = p
        return out

    def changes(self) -> int:
        held, n = 0, 0
        for p in self.pos:
            if p != held:
                n += 1
            held = p
        return n


class Cell:
    __slots__ = ("instrument", "family", "candidate_key", "members")

    def __init__(self, instrument: str, family: str, candidate_key: str,
                 members: Mapping[str, Member]):
        self.instrument, self.family = instrument, family
        self.candidate_key, self.members = candidate_key, dict(members)

    @property
    def dates(self) -> List[str]:
        return next(iter(self.members.values())).dates


def _ensemble_stream(cell: Cell, cost: float) -> List[float]:
    """THE SHIPPED STATION AS MEASURED ON 2026-10-19: the average of every
    member's net stream at `cost`. The plants rebind this name.

    *Dated note 2026-10-20 (prod-2f, F12 build):* that arithmetic was
    `spec_ensemble.ensemble` when this gate ran; CL-326 (ruled, addendum
    814) moved the station onto the averaged POSITION and kept the old
    arithmetic as `average_streams`, which this gate now calls by that name
    so its 2026-10-19 records reproduce byte for byte. A is the old
    station; A* (`_true_ensemble_stream`) is what the station now is."""
    result = se.average_streams({k: dict(zip(m.dates, m.net(cost)))
                          for k, m in sorted(cell.members.items())})
    dates = cell.dates
    return [result.returns[d] for d in dates]


def _true_ensemble_stream(cell: Cell, cost: float) -> List[float]:
    """A*: the ensemble that TRADES the averaged position."""
    members = list(cell.members.values())
    n = len(members)
    half = cost / 2.0
    out = []
    prev = 0.0
    for i, _d in enumerate(cell.dates):
        pbar = sum(1.0 if m.pos[i] else 0.0 for m in members) / n
        r = prev * members[0].logret[i]
        r -= half * abs(pbar - prev)
        out.append(r)
        prev = pbar
    return out


def _rule_span(spans: Mapping[str, Tuple[int, int]]) -> Tuple[int, int]:
    """The span `d(c)` is READ on — VALIDATE. The leak plant rebinds this."""
    return spans["validate"]


def spans_of(n: int, fraction: float = ho.HOLDOUT_FRACTION) -> Dict[str, Tuple[int, int]]:
    """FIT / VALIDATE / DEV / HOLD as [start, stop) over a cell's scored bars,
    the boundary from the loops' one owner."""
    dummy = [(f"d{i:07d}", 0.0) for i in range(n)]
    b = ho.boundary_for_dated(dummy, fraction=fraction).index
    fit_n = int(b * FIT_SHARE)
    return {"fit": (0, fit_n), "validate": (fit_n, b), "dev": (0, b), "hold": (b, n)}


def _sharpe(xs: Sequence[float]) -> float:
    return fa.annualised_sharpe(xs, PERIODS)


def _sl(xs: Sequence[float], span: Tuple[int, int]) -> List[float]:
    return list(xs[span[0]:span[1]])


def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else float("nan")


def _median(xs: Sequence[float]) -> float:
    s = sorted(xs)
    n = len(s)
    if not n:
        return float("nan")
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def _sd(xs: Sequence[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def paired(diffs: Sequence[float]) -> dict:
    n = len(diffs)
    m = _mean(diffs)
    se = _sd(diffs) / math.sqrt(n) if n > 1 else float("nan")
    return {"n": n, "mean": round(m, 5), "se": round(se, 5),
            "t": (round(m / se, 3) if se and se > 0 else None),
            "median": round(_median(diffs), 5)}


# ---------------------------------------------------------------------------
# the policies at one cost on one span set
# ---------------------------------------------------------------------------
def member_scores(cells: Sequence[Cell], cost: float, span_name: str,
                  spans_by_cell: Mapping[Tuple[str, str], Mapping[str, Tuple[int, int]]]
                  ) -> Dict[Tuple[str, str], Dict[str, float]]:
    out = {}
    for c in cells:
        sp = spans_by_cell[(c.instrument, c.family)][span_name]
        out[(c.instrument, c.family)] = {k: _sharpe(_sl(m.net(cost), sp))
                                         for k, m in c.members.items()}
    return out


def pooled_choice(scores: Mapping[Tuple[str, str], Mapping[str, float]]) -> Dict[str, str]:
    """One member per family: argmax of the mean score across instruments,
    tie-break `(score, key)` — `fit_arms.arm_table`'s arithmetic."""
    families = sorted({f for _i, f in scores})
    out = {}
    for fam in families:
        keys = [k for k in scores if k[1] == fam]
        shared = set.intersection(*(set(scores[k]) for k in keys))
        if not shared:
            continue
        means = {v: sum(scores[k][v] for k in keys) / len(keys) for v in sorted(shared)}
        out[fam] = max(means, key=lambda v: (means[v], v))
    return out


def policy_scores(cells: Sequence[Cell], *, select_cost, eval_cost,
                  select_span: str, eval_span: str, spans_by_cell) -> List[dict]:
    """Per cell: A, A*, B (member chosen on `select_span` at `select_cost`,
    scored on `eval_span` at `eval_cost`), C2, and the member turnover facts.

    `select_cost` / `eval_cost` are a float or a {instrument: cost} mapping."""
    def cost_of(c: Cell, spec) -> float:
        return spec[c.instrument] if isinstance(spec, dict) else spec

    sel = {}
    for c in cells:
        sp = spans_by_cell[(c.instrument, c.family)][select_span]
        cc = cost_of(c, select_cost)
        sel[(c.instrument, c.family)] = {k: _sharpe(_sl(m.net(cc), sp)) for k, m in c.members.items()}
    choice = pooled_choice(sel)
    rows = []
    for c in cells:
        key = (c.instrument, c.family)
        spans = spans_by_cell[key]
        ev = spans[eval_span]
        ce = cost_of(c, eval_cost)
        a = _sharpe(_sl(_ensemble_stream(c, ce), ev))
        a_true = _sharpe(_sl(_true_ensemble_stream(c, ce), ev))
        bkey = choice.get(c.family)
        if bkey not in c.members:
            continue
        b = _sharpe(_sl(c.members[bkey].net(ce), ev))
        # C2: Carver's speed limit on the FIT span
        fit = spans["fit"]
        n_fit = max(fit[1] - fit[0], 1)
        kept, dropped = [], []
        cheapest, cheapest_drag = None, None
        for k, m in sorted(c.members.items()):
            fit_net = _sl(m.net(ce), fit)
            changes = 0
            held = 0
            for p in m.pos[fit[0]:fit[1]]:
                if p != held:
                    changes += 1
                held = p
            round_trips_per_year = (changes / 2.0) / (n_fit / PERIODS)
            sigma = _sd(fit_net) * math.sqrt(PERIODS)
            drag = (round_trips_per_year * ce) / sigma if sigma > 0 else float("inf")
            if cheapest_drag is None or drag < cheapest_drag:
                cheapest, cheapest_drag = k, drag
            (kept if drag <= SPEED_LIMIT_SR else dropped).append(k)
        if not kept:
            kept = [cheapest]
        if len(kept) == 1:
            c2_stream = c.members[kept[0]].net(ce)
        else:
            res = se.average_streams({k: dict(zip(c.members[k].dates, c.members[k].net(ce))) for k in kept},
                              omitted={k: "speed limit" for k in dropped})
            c2_stream = [res.returns[d] for d in c.dates]
        c2 = _sharpe(_sl(c2_stream, ev))
        rows.append({"instrument": c.instrument, "family": c.family, "cost": ce,
                     "A": a, "A_true": a_true, "B": b, "B_key": bkey, "C2": c2,
                     "C2_kept": len(kept), "C2_dropped": len(dropped),
                     "members": len(c.members)})
    return rows


# ---------------------------------------------------------------------------
# the rule: d(c) on the sweep and L
# ---------------------------------------------------------------------------
def sweep_d(cells: Sequence[Cell], spans_by_cell, sweep_bps=SWEEP_BPS) -> dict:
    """`d(c)` per grid point: pooled chosen on FIT, both scored on the span
    `_rule_span` names (VALIDATE), paired over cells."""
    out = {"points": []}
    for bps in sweep_bps:
        c = bps / 10_000.0
        spans_rule = {k: dict(v) for k, v in spans_by_cell.items()}
        for k in spans_rule:
            spans_rule[k]["rule"] = _rule_span(spans_rule[k])
        rows = policy_scores(cells, select_cost=c, eval_cost=c,
                             select_span="fit", eval_span="rule", spans_by_cell=spans_rule)
        d = [r["B"] - r["A"] for r in rows]
        d_true = [r["B"] - r["A_true"] for r in rows]
        out["points"].append({"bps": bps, "n": len(rows),
                              "d": paired(d), "d_true": paired(d_true),
                              "A_mean": round(_mean([r["A"] for r in rows]), 5),
                              "B_mean": round(_mean([r["B"] for r in rows]), 5),
                              "A_true_mean": round(_mean([r["A_true"] for r in rows]), 5)})
    out["L_bps"] = crossing([(p["bps"], p["d"]["mean"]) for p in out["points"]])
    out["L_median_bps"] = crossing([(p["bps"], p["d"]["median"]) for p in out["points"]])
    out["L_true_bps"] = crossing([(p["bps"], p["d_true"]["mean"]) for p in out["points"]])
    return out


def crossing(points: Sequence[Tuple[float, float]]) -> Optional[float]:
    """§0.3: the first zero-crossing of d going up in cost, linear in c.
    None stands for L = ∞ (d ≤ 0 everywhere); 0.0 for d(0) > 0."""
    if not points:
        return None
    if points[0][1] > 0:
        return 0.0
    for (c0, d0), (c1, d1) in zip(points, points[1:]):
        if d0 <= 0 < d1:
            if d1 == d0:
                return c1
            return c0 + (c1 - c0) * (0.0 - d0) / (d1 - d0)
    return None


def rule_policy(cost_bps: float, L_bps: Optional[float]) -> str:
    """C(L): the ensemble below L, pooled at or above it."""
    if L_bps is None:
        return "A"
    return "A" if cost_bps < L_bps else "B"


# ---------------------------------------------------------------------------
# planted worlds (§0.7)
# ---------------------------------------------------------------------------
def _latent(rng: random.Random, n: int) -> List[float]:
    z, out = 0.0, []
    k = math.sqrt(1.0 - PHI * PHI)
    for _ in range(n):
        z = PHI * z + k * rng.gauss(0.0, 1.0)
        out.append(z)
    return out


def synth_cell(rng: random.Random, instrument: str, family: str, *, mu: float,
               bars: int = BARS) -> Cell:
    """COMPONENTS latent trends drive the bar return,
    `mu * mean(sign(z_j)) + noise`; member `i` reads ONE component (`i mod
    COMPONENTS`) with independent noise and its own smoothing length. So every
    member holds a part of the signal, the ensemble holds all of it (a gross
    win by construction), and the members differ in turnover by speed (a cost
    crossing by construction). The size of both is MEASURED in population
    (`population_truth`), never assumed.

    *Dated note, 2026-10-19, before any real cell was read:* §0.7's first
    world had ONE latent; in population the ensemble never beat its slowest
    member gross on 7 of 9 (persistence, read-noise) pairs and by under 0.05
    Sharpe on the rest, so no E-world existed. Components were added for that
    reason and for no other.
    """
    zs = [_latent(rng, bars) for _ in range(COMPONENTS)]
    drive = [sum(1.0 if z[i] > 0 else -1.0 for z in zs) / COMPONENTS for i in range(bars)]
    logret = [mu * s + rng.gauss(0.0, SD) for s in drive]
    dates = [f"d{i:07d}" for i in range(bars)]
    members = {}
    for j, k in enumerate(SPEEDS):
        z = zs[j % COMPONENTS]
        r = [zz + rng.gauss(0.0, READ_NOISE) for zz in z]
        pos = []
        acc = 0.0
        for i in range(bars):
            acc += r[i]
            if i >= k:
                acc -= r[i - k]
            pos.append(1 if acc > 0 else 0)
        members[f"k{k:02d}"] = Member(f"k{k:02d}", dates, logret, pos)
    return Cell(instrument, family, "k01", members)


def synth_world(rng: random.Random, *, mu: float, bars: int = BARS) -> List[Cell]:
    return [synth_cell(rng, inst, fam, mu=mu, bars=bars)
            for inst in INSTRUMENTS for fam in FAMILIES]


def population_truth(seed: int = TRUTH_SEED, bars: int = POP_BARS) -> dict:
    """The cost at which the best single member overtakes the ensemble, on
    one long world — measured, recorded, and the E/P costs follow from it."""
    rng = random.Random(seed)
    cell = synth_cell(rng, "POP", "fam", mu=MU, bars=bars)
    grid = [0.0, 1.0, 2.0, 3.0, 5.0, 7.5, 10.0, 15.0, 20.0, 30.0, 40.0, 60.0,
            80.0, 120.0, 160.0, 240.0, 320.0]
    rows = []
    for bps in grid:
        c = bps / 10_000.0
        # THE TRUTH IS THE SHIPPED STATION'S, NEVER THE REBINDABLE NAME'S.
        # Found by running: the first form of this call went through
        # `_ensemble_stream`, so the overcharge plant moved the truth with
        # it (c* fell from 65.7 to 17.9 bps) and the rule, consistently
        # wrong, still "picked right" against the moved truth. A plant
        # that moves the truth tests nothing.
        a = _sharpe(_ORIG_ENSEMBLE(cell, c))
        a_true = _sharpe(_true_ensemble_stream(cell, c))
        singles = {k: _sharpe(m.net(c)) for k, m in cell.members.items()}
        best_key = max(singles, key=lambda k: (singles[k], k))
        rows.append({"bps": bps, "A": round(a, 4), "A_true": round(a_true, 4),
                     "best": round(singles[best_key], 4), "best_key": best_key,
                     "singles": {k: round(v, 4) for k, v in sorted(singles.items())}})
    c_star = crossing([(r["bps"], r["best"] - r["A"]) for r in rows])
    turn = {k: round(m.changes() / 2.0 / (bars / PERIODS), 3) for k, m in cell.members.items()}
    return {"bars": bars, "seed": seed, "rows": rows, "c_star_bps": c_star,
            "round_trips_per_year": turn,
            "E_cost_bps": (None if c_star is None else c_star * E_FACTOR),
            "P_cost_bps": (None if c_star is None else c_star * P_FACTOR)}


def run_planted(seed: int, worlds: int, null_worlds: int, truth: dict) -> dict:
    failed: List[str] = []
    notes: Dict[str, str] = {}
    if truth["c_star_bps"] is None or truth["c_star_bps"] <= 0:
        return {"ok": False, "failed": ["K1/population: no crossing"], "notes": notes}
    e_bps, p_bps = truth["E_cost_bps"], truth["P_cost_bps"]
    spans = spans_of(BARS)
    spans_by = {(i, f): spans for i in INSTRUMENTS for f in FAMILIES}

    # K1 on the population: d negative at E, positive at P
    pop_rows = truth["rows"]

    def d_pop_at(bps):
        pts = [(r["bps"], r["best"] - r["A"]) for r in pop_rows]
        for (c0, v0), (c1, v1) in zip(pts, pts[1:]):
            if c0 <= bps <= c1:
                return v0 + (v1 - v0) * (bps - c0) / (c1 - c0) if c1 > c0 else v0
        return pts[-1][1]
    d_e, d_p = d_pop_at(e_bps), d_pop_at(p_bps)
    notes["K1"] = (f"population world ({truth['bars']} bars): c* = {truth['c_star_bps']:.2f} bps; "
                   f"best-single minus ensemble {d_e:+.3f} at the E cost {e_bps:.2f} bps and "
                   f"{d_p:+.3f} at the P cost {p_bps:.2f} bps")
    if not (d_e < 0 < d_p):
        failed.append("K1")

    # K2 and K4: the rule end to end on E- and P-worlds
    rng = random.Random(seed)
    k2 = {"E": 0, "P": 0}
    k4 = {"E": 0, "P": 0}
    k5_violations = 0
    k5_checked = 0
    Ls = {"E": [], "P": []}
    for kind, cost_bps in (("E", e_bps), ("P", p_bps)):
        for _ in range(worlds):
            cells = synth_world(rng, mu=MU)
            sw = sweep_d(cells, spans_by)
            L = sw["L_bps"]
            Ls[kind].append(L)
            pick = rule_policy(cost_bps, L)
            want = "A" if kind == "E" else "B"
            if pick == want:
                k2[kind] += 1
            half = None if L is None else L / 2.0
            twice = None if L is None else L * 2.0
            if rule_policy(cost_bps, half) == pick and rule_policy(cost_bps, twice) == pick:
                k4[kind] += 1
            # K5 on this world at this cost
            for c in cells:
                a = _sharpe(_ensemble_stream(c, cost_bps / 10_000.0))
                a_true = _sharpe(_true_ensemble_stream(c, cost_bps / 10_000.0))
                k5_checked += 1
                if a_true + 1e-9 < a:
                    k5_violations += 1
    for kind in ("E", "P"):
        share = k2[kind] / worlds
        if share < K2_SHARE:
            failed.append(f"K2/{kind}")
        if k4[kind] / worlds < K2_SHARE:
            failed.append(f"K4/{kind}")
    finite = lambda xs: [x for x in xs if x is not None]  # noqa: E731
    notes["K2"] = (f"E-worlds ({e_bps:.2f} bps): the rule picked the ensemble in {k2['E']}/{worlds}; "
                   f"P-worlds ({p_bps:.2f} bps): pooled in {k2['P']}/{worlds}; L median "
                   f"{_median(finite(Ls['E'])) if finite(Ls['E']) else float('nan'):.1f} / "
                   f"{_median(finite(Ls['P'])) if finite(Ls['P']) else float('nan'):.1f} bps, "
                   f"L = inf in {Ls['E'].count(None)} / {Ls['P'].count(None)} worlds")
    notes["K4"] = (f"L/2 and 2L agree with L on {k4['E']}/{worlds} E-worlds and {k4['P']}/{worlds} P-worlds")
    notes["K5"] = f"A* < A on {k5_violations} of {k5_checked} (cell, cost) checks"
    if k5_violations:
        failed.append("K5")

    # K3: the null — edge-free worlds, the rule run end to end (L from the
    # sweep as always), the holdout read GROSS so an unselected stream's
    # mean is exactly 0 and its pass rate exactly the analytic tail: any
    # excess is the level leaking the holdout, and nothing else can put it
    # there (at a cost, the policies' different turnovers would).
    import scripts.mc_fit_arms as mfa
    rng = random.Random(seed + 1)
    c_vals, a_vals, b_vals = [], [], []
    picks = {"A": 0, "B": 0}
    n_hold = spans["hold"][1] - spans["hold"][0]
    for _w in range(null_worlds):
        cells = synth_world(rng, mu=0.0)
        sw = sweep_d(cells, spans_by)
        L = sw["L_bps"]
        rows = policy_scores(cells, select_cost=0.0, eval_cost=0.0,
                             select_span="dev", eval_span="hold", spans_by_cell=spans_by)
        pick = rule_policy(0.0, L)
        picks[pick] += 1
        for r in rows:
            a_vals.append(r["A"])
            b_vals.append(r["B"])
            c_vals.append(r[pick])
    se_c = _sd(c_vals) / math.sqrt(len(c_vals))
    z = _mean(c_vals) / se_c if se_c > 0 else 0.0
    analytic = mfa.unselected_pass_rate(n_hold)
    observed = sum(1 for v in c_vals if v > fa.PASS_BAR) / len(c_vals)
    allowance = K3_SE * mfa._binomial_se(analytic, len(c_vals))
    # THE PAIRED STATISTIC — the one that sees a per-world leak. Under an
    # honest rule the pick is independent of the holdout, so C - (A+B)/2 has
    # mean 0 cell by cell; a leak picks the better of A and B and the
    # difference is positive. Its noise is sd(A-B)/2, a fraction of C's own,
    # because the common component cancels. Found by running: the leak plant
    # read z = +1.38 against 0 on C's own mean (one L per world of eight
    # cells inflates the mean by about one standard error) and was not
    # caught until this statistic was added.
    excess = [c - 0.5 * (a + b) for c, a, b in zip(c_vals, a_vals, b_vals)]
    se_x = _sd(excess) / math.sqrt(len(excess))
    z_paired = _mean(excess) / se_x if se_x > 0 else 0.0
    notes["K3"] = (f"{null_worlds} edge-free worlds, {len(c_vals)} cells, gross: C(L) mean holdout "
                   f"Sharpe {_mean(c_vals):+.4f} (A {_mean(a_vals):+.4f}, B {_mean(b_vals):+.4f}), "
                   f"z against 0 = {z:+.2f}; paired C - (A+B)/2 = {_mean(excess):+.4f} "
                   f"(se {se_x:.4f}), z = {z_paired:+.2f} (bar {K3_SE}); pass rate {observed:.4f} "
                   f"against the analytic unselected {analytic:.4f} + {allowance:.4f}; the rule "
                   f"picked A in {picks['A']} and B in {picks['B']} worlds")
    if z > K3_SE or z_paired > K3_SE or observed > analytic + allowance:
        failed.append("K3")
    return {"ok": not failed, "failed": failed, "notes": notes,
            "k2": k2, "k4": k4, "k3_z": round(z, 4), "k3_z_paired": round(z_paired, 4),
            "k3_excess": round(_mean(excess), 5),
            "k3_means": {"C": round(_mean(c_vals), 5),
                                                                  "A": round(_mean(a_vals), 5),
                                                                  "B": round(_mean(b_vals), 5)},
            "k5": {"violations": k5_violations, "checked": k5_checked},
            "L_E": [None if x is None else round(x, 3) for x in Ls["E"]],
            "L_P": [None if x is None else round(x, 3) for x in Ls["P"]]}


# ---------------------------------------------------------------------------
# the real cells
# ---------------------------------------------------------------------------
def real_cells_kept_alive(cache_dir: str, labels=None):
    """Every member of the 22 EFFECTS families on CL-18's five series, the
    positions computed ONCE; every series list is kept alive for the run
    (CL-297)."""
    import scripts.mc_fit_arms as mfa
    import scripts.run_specifications as rs
    from scripts.loop_background import EFFECTS

    keep = []
    cells, skipped = [], []
    for label in sorted(labels or mfa.CL18_STEMS):
        stem = mfa.CL18_STEMS[label]
        series = mfa._cached_series(stem, cache_dir)
        keep.append(series)
        if len(series) < rs.WARMUP + 400:
            skipped.append((label, f"{len(series)} bars"))
            continue
        n = len(series)
        dates = [series[i][0] for i in range(rs.WARMUP, n)]
        logret = [math.log(series[i][1] / series[i - 1][1]) for i in range(rs.WARMUP, n)]
        for _family, rule in EFFECTS:
            grid, candidate = rs.GRIDS[rule]
            fn = rs.SINGLE[rule]
            members = {}
            candidate_key = None
            for params in grid:
                key = "-".join(f"{k}{v}" for k, v in sorted(params.items()))
                pos, p = [], 0
                try:
                    for i in range(rs.WARMUP, n):
                        p = fn(series, i, params, p)
                        pos.append(p)
                except Exception:                           # noqa: BLE001
                    continue
                members[key] = Member(key, dates, logret, pos)
                if params == candidate:
                    candidate_key = key
            if candidate_key is None or len(members) < 2:
                skipped.append((f"{rule}|{label}", "no candidate or <2 members"))
                continue
            cells.append(Cell(label, rule, candidate_key, members))
    return cells, skipped, keep


def k0_check(cells: Sequence[Cell], keep, cost: float, rng: random.Random, cache_dir: str) -> dict:
    """K0: the derived stream equals `single_returns` on every cell — the
    candidate and one seeded member — at `cost`."""
    import scripts.mc_fit_arms as mfa
    import scripts.run_specifications as rs
    series_of = {}
    # the kept lists are in sorted-label order, one per label (short ones included)
    labels = sorted(mfa.CL18_STEMS)
    for label, s in zip(labels, keep):
        series_of[label] = s
    mismatches = []
    checked = 0
    for c in cells:
        keys = [c.candidate_key]
        others = sorted(k for k in c.members if k != c.candidate_key)
        if others:
            keys.append(rng.choice(others))
        grid, _cand = rs.GRIDS[c.family]
        by_key = {"-".join(f"{k}{v}" for k, v in sorted(p.items())): p for p in grid}
        for key in keys:
            ref = rs.single_returns({mfa.CL18_STEMS[c.instrument]: series_of[c.instrument]},
                                    c.family, by_key[key], cost)
            mine = c.members[key].net(cost)
            checked += 1
            if len(ref) != len(mine) or any(abs(a - b) > 1e-12 for a, b in zip(ref, mine)):
                mismatches.append(f"{c.family}|{c.instrument}|{key}")
    return {"checked": checked, "mismatches": mismatches, "cost": cost}


def merge_window(cells: Sequence[Cell], spans_by_cell) -> dict:
    """Sub-question (a): the merge set at 0.95 on FIT, DEV and HOLD (gross),
    and how well each earlier window predicts the holdout's set."""
    def corr(x, y):
        n = len(x)
        if n < 3:
            return float("nan")
        mx, my = _mean(x), _mean(y)
        sx = math.sqrt(sum((a - mx) ** 2 for a in x))
        sy = math.sqrt(sum((b - my) ** 2 for b in y))
        if sx == 0 or sy == 0:
            return float("nan")
        return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy)

    sets = {"fit": set(), "dev": set(), "hold": set()}
    rho = {"fit": [], "dev": [], "hold": []}
    lengths = {"fit": [], "dev": [], "hold": []}
    pairs_total = 0
    bets = {"fit": 0, "dev": 0, "hold": 0}
    for c in cells:
        spans = spans_by_cell[(c.instrument, c.family)]
        gross = {k: m.net(0.0) for k, m in c.members.items()}
        keys = sorted(gross)
        for w in sets:
            sp = spans[w]
            lengths[w].append(sp[1] - sp[0])
            parent = {k: k for k in keys}

            def find(k):
                while parent[k] != k:
                    parent[k] = parent[parent[k]]
                    k = parent[k]
                return k
            for i, k1 in enumerate(keys):
                for k2 in keys[i + 1:]:
                    r = corr(_sl(gross[k1], sp), _sl(gross[k2], sp))
                    rho[w].append(r)
                    if w == "fit":
                        pairs_total += 1
                    if r >= MERGE_LINE:
                        sets[w].add((c.instrument, c.family, k1, k2))
                        parent[find(k1)] = find(k2)
            bets[w] += len({find(k) for k in keys})

    def jaccard(a, b):
        return len(a & b) / len(a | b) if (a | b) else 1.0
    out = {"pairs": pairs_total, "line": MERGE_LINE,
           "merged_pairs": {w: len(s) for w, s in sets.items()},
           "bets": bets,
           "jaccard_dev_hold": round(jaccard(sets["dev"], sets["hold"]), 4),
           "jaccard_fit_hold": round(jaccard(sets["fit"], sets["hold"]), 4),
           "jaccard_fit_dev": round(jaccard(sets["fit"], sets["dev"]), 4),
           "crossed_dev_to_hold": len(sets["dev"] ^ sets["hold"]),
           "crossed_fit_to_hold": len(sets["fit"] ^ sets["hold"]),
           "median_rho": {w: round(_median([r for r in v if r == r]), 4) for w, v in rho.items()},
           "median_bars": {w: int(_median(v)) for w, v in lengths.items()},
           "fisher_se_rho_at_line": {w: round((1 - MERGE_LINE ** 2) / math.sqrt(max(_median(v), 4)), 5)
                                     for w, v in lengths.items()}}
    out["reading"] = ("FIT" if out["jaccard_fit_hold"] - out["jaccard_dev_hold"] >= 0.05 else "DEV")
    return out


def trial_count(cells: Sequence[Cell], spans_by_cell, rng: random.Random) -> dict:
    """Sub-question (b): the size of the 'extra trial' a merge hides, and
    whether the ruled clustering already places merged pairs together."""
    # the expected maximum of N equicorrelated standard normals, by simulation
    draws = 100_000
    emax = {}
    for rho_ in (0.95, 0.98, 1.0):
        for n in (2, 3, 5):
            acc = 0.0
            a, b = math.sqrt(rho_), math.sqrt(1.0 - rho_)
            for _ in range(draws):
                common = rng.gauss(0.0, 1.0)
                acc += max(a * common + b * rng.gauss(0.0, 1.0) for _ in range(n))
            emax[f"rho{rho_}_N{n}"] = round(acc / draws, 4)
    # the ruled clustering on the cells that hold a merged pair (dev span, gross)
    from adaptive_apex.research.trial_clustering import cluster_trials
    agree, disagree, cells_seen, failures = 0, 0, 0, []
    for c in cells:
        spans = spans_by_cell[(c.instrument, c.family)]
        sp = spans["dev"]
        gross = {k: _sl(m.net(0.0), sp) for k, m in c.members.items()}
        keys = sorted(gross)
        merged = []
        for i, k1 in enumerate(keys):
            for k2 in keys[i + 1:]:
                x, y = gross[k1], gross[k2]
                mx, my = _mean(x), _mean(y)
                sx = math.sqrt(sum((v - mx) ** 2 for v in x))
                sy = math.sqrt(sum((v - my) ** 2 for v in y))
                if sx == 0 or sy == 0:
                    continue
                r = sum((v - mx) * (w - my) for v, w in zip(x, y)) / (sx * sy)
                if r >= MERGE_LINE:
                    merged.append((k1, k2))
        if not merged:
            continue
        cells_seen += 1
        dates = c.dates[sp[0]:sp[1]]
        try:
            res = cluster_trials({k: dict(zip(dates, gross[k])) for k in keys})
        except Exception as exc:                            # noqa: BLE001
            failures.append(f"{c.family}|{c.instrument}: {type(exc).__name__}: {exc}")
            continue
        where = {}
        for ci, bloc in enumerate(res.clusters):
            for k in bloc:
                where[k] = ci
        for k1, k2 in merged:
            if where.get(k1) == where.get(k2):
                agree += 1
            else:
                disagree += 1
    return {"expected_max_of_correlated_normals": emax,
            "cells_with_a_merged_pair": cells_seen,
            "merged_pairs_in_one_cluster": agree,
            "merged_pairs_split_by_clustering": disagree,
            "clustering_failures": failures[:10]}


def real_measurement(run_on: str, cache_dir: str, rng: random.Random, *,
                     cl297_check: bool = False) -> dict:
    import scripts.mc_fit_arms as mfa
    cells, skipped, keep = real_cells_kept_alive(cache_dir)
    out = {"run_on": run_on, "cache_dir": cache_dir, "cells": len(cells), "skipped": skipped}
    if not cells:
        out["state"] = "NO CELLS"
        return out
    spans_by = {(c.instrument, c.family): spans_of(len(c.dates)) for c in cells}
    registered = mfa.registered_round_trip(run_on)
    reg = {k: v["round_trip"] for k, v in registered.items() if v["state"] == "REGISTERED"}
    out["registered_costs_bps"] = {k: round(v * 10_000, 4) for k, v in reg.items()}
    out["registered_detail"] = registered
    cells = [c for c in cells if c.instrument in reg]
    out["cells_at_registered_cost"] = len(cells)

    # the look is recorded
    store = os.path.join(REPO, "data", "trials", "holdout_reservations.jsonl")
    reservations = []
    labels = sorted(mfa.CL18_STEMS)
    for label, series in zip(labels, keep):
        if label not in reg or not series:
            continue
        try:
            _b, r = ho.reserve_dated(store, series, instrument=label, bar_size="1d", reserved_on=run_on)
            reservations.append({"instrument": label, "recorded": r is not None,
                                 "boundary": _b.boundary_label, "total": _b.total})
        except Exception as exc:                            # noqa: BLE001
            reservations.append({"instrument": label, "recorded": False,
                                 "reason": f"{type(exc).__name__}: {exc}"})
    out["reservations"] = reservations

    # K0
    k0 = k0_check(cells, keep, 0.0016, rng, cache_dir)
    out["K0"] = k0

    # the sweep and L (holdout unread)
    sw = sweep_d(cells, spans_by)
    out["sweep"] = sw
    L = sw["L_bps"]

    # the holdout read, once, at registered costs
    rows = policy_scores(cells, select_cost=reg, eval_cost=reg, select_span="dev",
                         eval_span="hold", spans_by_cell=spans_by)
    out["holdout_rows"] = [{k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()}
                           for r in rows]

    def c_of(r, L_):
        return r[rule_policy(r["cost"] * 10_000, L_)]
    A = [r["A"] for r in rows]
    B = [r["B"] for r in rows]
    C = [c_of(r, L) for r in rows]
    C_half = [c_of(r, None if L is None else L / 2.0) for r in rows]
    C_twice = [c_of(r, None if L is None else L * 2.0) for r in rows]
    C2 = [r["C2"] for r in rows]
    A_true = [r["A_true"] for r in rows]
    summary = {}
    for name, vals in (("A", A), ("A_true", A_true), ("B", B), ("C", C), ("C_half", C_half),
                       ("C_twice", C_twice), ("C2", C2)):
        summary[name] = {"mean": round(_mean(vals), 5), "median": round(_median(vals), 5),
                         "pass_rate": round(sum(1 for v in vals if v > fa.PASS_BAR) / len(vals), 4),
                         "positive_rate": round(sum(1 for v in vals if v > 0) / len(vals), 4)}
    best_pure = "A" if _mean(A) >= _mean(B) else "B"
    best_vals = A if best_pure == "A" else B
    pc = paired([c - b for c, b in zip(C, best_vals)])
    verdict = ("C WINS" if pc["mean"] >= SE_BAR * pc["se"] else
               "C LOSES" if pc["mean"] <= -SE_BAR * pc["se"] else "INDISTINGUISHABLE")
    se_c = _sd(C) / math.sqrt(len(C))
    stable = (abs(_mean(C_half) - _mean(C)) < STABLE_BAR * se_c and
              abs(_mean(C_twice) - _mean(C)) < STABLE_BAR * se_c)
    p_ab = paired([b - a for a, b in zip(A, B)])
    p_c2 = paired([x - c for x, c in zip(C2, C)])
    c2_replaces = p_c2["mean"] >= SE_BAR * p_c2["se"]
    if verdict == "C WINS" and stable:
        recommendation = "C2" if c2_replaces else "C"
    elif abs(p_ab["mean"]) >= SE_BAR * p_ab["se"]:
        recommendation = "B" if p_ab["mean"] > 0 else "A"
    else:
        recommendation = "A (tie-break: no selection trial)"
    cells_by_policy = {"A": sum(1 for r in rows if rule_policy(r["cost"] * 10_000, L) == "A"),
                       "B": sum(1 for r in rows if rule_policy(r["cost"] * 10_000, L) == "B")}
    flips = {"half": sum(1 for r in rows if rule_policy(r["cost"] * 10_000, L) !=
                         rule_policy(r["cost"] * 10_000, None if L is None else L / 2.0)),
             "twice": sum(1 for r in rows if rule_policy(r["cost"] * 10_000, L) !=
                          rule_policy(r["cost"] * 10_000, None if L is None else L * 2.0))}
    out["verdict"] = {"L_bps": L, "L_median_bps": sw["L_median_bps"], "L_true_bps": sw["L_true_bps"],
                      "summary": summary, "best_pure": best_pure,
                      "C_minus_best_pure": pc, "verdict": verdict,
                      "stable": stable, "se_C": round(se_c, 5),
                      "C_half_mean": round(_mean(C_half), 5), "C_twice_mean": round(_mean(C_twice), 5),
                      "B_minus_A": p_ab, "C2_minus_C": p_c2, "C2_replaces_C": c2_replaces,
                      "A_true_minus_A": paired([t - a for a, t in zip(A, A_true)]),
                      "cells_by_policy": cells_by_policy, "policy_flips_at_neighbours": flips,
                      "recommendation_by_the_fixed_rule": recommendation}
    # the holdout curve along the UNIFORM sweep (reported, for the picture)
    curve = []
    for bps in SWEEP_BPS:
        c = bps / 10_000.0
        rr = policy_scores(cells, select_cost=c, eval_cost=c, select_span="dev",
                           eval_span="hold", spans_by_cell=spans_by)
        curve.append({"bps": bps, "A_mean": round(_mean([r["A"] for r in rr]), 5),
                      "B_mean": round(_mean([r["B"] for r in rr]), 5),
                      "A_true_mean": round(_mean([r["A_true"] for r in rr]), 5),
                      "C2_mean": round(_mean([r["C2"] for r in rr]), 5),
                      "B_minus_A": paired([r["B"] - r["A"] for r in rr])})
    out["holdout_curve_uniform"] = curve
    # per instrument at registered cost
    per_inst = {}
    for inst in sorted({r["instrument"] for r in rows}):
        rr = [r for r in rows if r["instrument"] == inst]
        per_inst[inst] = {"cost_bps": round(rr[0]["cost"] * 10_000, 4), "n": len(rr),
                          "A": round(_mean([r["A"] for r in rr]), 4),
                          "B": round(_mean([r["B"] for r in rr]), 4),
                          "C2": round(_mean([r["C2"] for r in rr]), 4),
                          "A_true": round(_mean([r["A_true"] for r in rr]), 4),
                          "policy": rule_policy(rr[0]["cost"] * 10_000, L)}
    out["per_instrument"] = per_inst
    # K5 on the real cells across the sweep and registered
    k5_bad = 0
    k5_n = 0
    for c in cells:
        for bps in SWEEP_BPS + (reg[c.instrument] * 10_000,):
            cc = bps / 10_000.0
            k5_n += 1
            if _sharpe(_true_ensemble_stream(c, cc)) + 1e-9 < _sharpe(_ensemble_stream(c, cc)):
                k5_bad += 1
    out["K5_real"] = {"checked": k5_n, "violations": k5_bad}

    out["merge_window"] = merge_window(cells, spans_by)
    out["trial_count"] = trial_count(cells, spans_by, rng)

    if cl297_check:
        shipped_cells, _sk = mfa.real_cells(reg, cache_dir)
        shipped = fa.arm_table(shipped_cells, cost=reg)
        mine = fa.arm_table([fa.GridStreams(instrument=c.instrument, family=c.family,
                                            candidate_key=c.candidate_key,
                                            variants={k: list(zip(m.dates, m.net(reg[c.instrument])))
                                                      for k, m in c.members.items()})
                             for c in cells], cost=reg)
        diff = []
        for s in shipped.scores:
            m = next((x for x in mine.scores if (x.instrument, x.family, x.arm) ==
                      (s.instrument, s.family, s.arm)), None)
            if m is None or abs(m.holdout - s.holdout) > 1e-9:
                diff.append({"cell": f"{s.family}|{s.instrument}|{s.arm}", "shipped": round(s.holdout, 5),
                             "kept_alive": (None if m is None else round(m.holdout, 5))})
        out["cl297_check"] = {"shipped_summaries": [s.as_dict() for s in shipped.summaries],
                              "kept_alive_summaries": [s.as_dict() for s in mine.summaries],
                              "cells_differing": len(diff), "first_differences": diff[:20]}
    return out


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def _plant_ensemble_overcharged(cell: Cell, cost: float) -> List[float]:
    """The ensemble charged the sweep's MAXIMUM whatever the cost, so d(c) > 0
    from the first grid point and L = 0. (The first form charged it TWICE;
    that halves L and leaves it above an E cost of c*/8 — a plant that is not
    wrong enough to be caught is not a plant. Found by running.)"""
    return _ORIG_ENSEMBLE(cell, max(SWEEP_BPS) / 10_000.0)


def _plant_ensemble_cost_free(cell: Cell, cost: float) -> List[float]:
    return _ORIG_ENSEMBLE(cell, 0.0)


def _plant_line_on_holdout(spans: Mapping[str, Tuple[int, int]]) -> Tuple[int, int]:
    return spans["hold"]


_ORIG_ENSEMBLE = _ensemble_stream
_ORIG_RULE_SPAN = _rule_span


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261019)
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--null-worlds", type=int, default=NULL_WORLDS)
    ap.add_argument("--run-on", default="2026-10-19")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--cache-dir", default="data/cache")
    ap.add_argument("--cl297-check", action="store_true")
    ap.add_argument("--twice", action="store_true")
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--plant-ensemble-overcharged", action="store_true")
    ap.add_argument("--plant-ensemble-cost-free", action="store_true")
    ap.add_argument("--plant-line-on-holdout", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    a = ap.parse_args()

    if a.all_plants:
        worst = 0
        for flag in ("--plant-ensemble-overcharged", "--plant-ensemble-cost-free", "--plant-line-on-holdout"):
            argv = [sys.executable, os.path.abspath(__file__), flag, "--seed", str(a.seed),
                    "--worlds", str(a.worlds), "--null-worlds", str(a.null_worlds)]
            import subprocess
            rc = subprocess.call(argv)
            print(f"{flag}: exit {rc} ({'RED as required' if rc else 'GREEN - PLANT NOT CAUGHT'})")
            worst = max(worst, 0 if rc else 1)
        return worst

    global _ensemble_stream, _rule_span
    planted = []
    try:
        if a.plant_ensemble_overcharged:
            _ensemble_stream = _plant_ensemble_overcharged
            planted.append("ensemble-overcharged")
        if a.plant_ensemble_cost_free:
            _ensemble_stream = _plant_ensemble_cost_free
            planted.append("ensemble-cost-free")
        if a.plant_line_on_holdout:
            _rule_span = _plant_line_on_holdout
            planted.append("line-on-holdout")

        truth = population_truth()
        rec = run_planted(a.seed, a.worlds, a.null_worlds, truth)
        payload = {"R24": R24, "seed": a.seed, "worlds": a.worlds, "null_worlds": a.null_worlds,
                   "planted": planted, "population_truth": truth, "planted_worlds": rec,
                   "constants": {"sweep_bps": SWEEP_BPS, "fit_share": FIT_SHARE,
                                 "speed_limit_sr": SPEED_LIMIT_SR, "merge_line": MERGE_LINE,
                                 "se_bar": SE_BAR, "k2_share": K2_SHARE, "k3_se": K3_SE,
                                 "world": {"phi": PHI, "mu": MU, "sd": SD, "read_noise": READ_NOISE,
                                           "speeds": SPEEDS, "bars": BARS}}}
        print(f"population truth: c* = {truth['c_star_bps']} bps; E cost {truth['E_cost_bps']}, "
              f"P cost {truth['P_cost_bps']}")
        for k in sorted(rec.get("notes", {})):
            print(f"  {k}: {rec['notes'][k]}")
        if a.twice:
            again = run_planted(a.seed, a.worlds, a.null_worlds, truth)
            same = json.dumps(rec, sort_keys=True) == json.dumps(again, sort_keys=True)
            payload["deterministic"] = same
            print(f"  twice: {'identical' if same else 'DIFFERENT'}")
            if not same:
                rec["ok"] = False
                rec.setdefault("failed", []).append("deterministic")
        if a.real:
            rng = random.Random(a.seed + 7)
            real = real_measurement(a.run_on, a.cache_dir, rng, cl297_check=a.cl297_check)
            payload["real"] = real
            print_real(real)
            if real.get("K0", {}).get("mismatches"):
                rec["ok"] = False
                rec.setdefault("failed", []).append("K0")
            if real.get("K5_real", {}).get("violations"):
                rec["ok"] = False
                rec.setdefault("failed", []).append("K5/real")
        ok = rec["ok"]
        print(f"\n{'GREEN' if ok else 'RED'}: {', '.join(rec.get('failed', [])) or 'K1-K5 OK'}"
              f"{'  [planted: ' + ', '.join(planted) + ']' if planted else ''}")
        from adaptive_apex.governance import gate_report
        name = a.artifact or f"artifacts/mc_f12_ensemble_rule_{a.run_on}{'_real' if a.real else ''}.json"
        if planted:
            name = name.replace(".json", f".planted-{'-'.join(planted)}.json")
        gate_report.write_record(json.dumps(payload, indent=1, sort_keys=True, default=str), name)
        print(f"record {name}")
        return 0 if ok else 1
    finally:
        _ensemble_stream = _ORIG_ENSEMBLE
        _rule_span = _ORIG_RULE_SPAN


def print_real(real: dict) -> None:
    if real.get("state") == "NO CELLS":
        print("REAL: no cells")
        return
    print(f"\nREAL CELLS: {real['cells']} ({real['cells_at_registered_cost']} at a registered cost); "
          f"registered round trips bps {real['registered_costs_bps']}")
    k0 = real["K0"]
    print(f"  K0: {k0['checked']} streams against single_returns at {k0['cost'] * 10_000:.0f} bps, "
          f"{len(k0['mismatches'])} mismatch(es)")
    print("  d(c) on VALIDATE (pooled chosen on FIT), paired over cells:")
    for p in real["sweep"]["points"]:
        d = p["d"]
        print(f"    {p['bps']:6.1f} bps  d {d['mean']:+.4f} (se {d['se']:.4f}, t {d['t']})  "
              f"median {d['median']:+.4f}   A {p['A_mean']:+.4f}  B {p['B_mean']:+.4f}  "
              f"A* {p['A_true_mean']:+.4f}  d* {p['d_true']['mean']:+.4f}")
    v = real["verdict"]
    print(f"  L = {v['L_bps']} bps (median crossing {v['L_median_bps']}, A* crossing {v['L_true_bps']})")
    print("  HOLDOUT at registered costs:")
    for name, s in v["summary"].items():
        print(f"    {name:8s} mean {s['mean']:+.4f} median {s['median']:+.4f} "
              f"P(>0.5) {100 * s['pass_rate']:.1f}% P(>0) {100 * s['positive_rate']:.1f}%")
    print(f"    cells by policy {v['cells_by_policy']}; flips at L/2 {v['policy_flips_at_neighbours']['half']}, "
          f"at 2L {v['policy_flips_at_neighbours']['twice']}")
    print(f"    C - best pure ({v['best_pure']}): {v['C_minus_best_pure']}  -> {v['verdict']}; "
          f"stable {v['stable']} (C(L/2) {v['C_half_mean']:+.4f}, C(2L) {v['C_twice_mean']:+.4f}, se {v['se_C']})")
    print(f"    B - A: {v['B_minus_A']}; C2 - C: {v['C2_minus_C']} (replaces: {v['C2_replaces_C']}); "
          f"A* - A: {v['A_true_minus_A']}")
    print(f"    RECOMMENDATION BY THE FIXED RULE: {v['recommendation_by_the_fixed_rule']}")
    print("  holdout along the uniform sweep:")
    for p in real["holdout_curve_uniform"]:
        print(f"    {p['bps']:6.1f} bps  A {p['A_mean']:+.4f}  B {p['B_mean']:+.4f}  A* {p['A_true_mean']:+.4f}  "
              f"C2 {p['C2_mean']:+.4f}  B-A {p['B_minus_A']['mean']:+.4f} (t {p['B_minus_A']['t']})")
    print("  per instrument at registered cost:")
    for inst, r in real["per_instrument"].items():
        print(f"    {inst:7s} {r['cost_bps']:8.2f} bps  A {r['A']:+.3f}  B {r['B']:+.3f}  "
              f"A* {r['A_true']:+.3f}  C2 {r['C2']:+.3f}  policy {r['policy']}")
    print(f"  K5 real: {real['K5_real']}")
    mw = real["merge_window"]
    print(f"  merge window: pairs {mw['pairs']}; merged at {mw['line']}: {mw['merged_pairs']}; bets {mw['bets']}; "
          f"Jaccard dev/hold {mw['jaccard_dev_hold']}, fit/hold {mw['jaccard_fit_hold']}, fit/dev {mw['jaccard_fit_dev']}; "
          f"crossed dev->hold {mw['crossed_dev_to_hold']}, fit->hold {mw['crossed_fit_to_hold']}; "
          f"median rho {mw['median_rho']}; bars {mw['median_bars']}; Fisher se at line {mw['fisher_se_rho_at_line']}; "
          f"reading {mw['reading']}")
    tc = real["trial_count"]
    print(f"  trial count: E[max] {tc['expected_max_of_correlated_normals']}; cells with a merged pair "
          f"{tc['cells_with_a_merged_pair']}; merged pairs in one cluster {tc['merged_pairs_in_one_cluster']}, "
          f"split {tc['merged_pairs_split_by_clustering']}; failures {len(tc['clustering_failures'])}")
    if "cl297_check" in real:
        c = real["cl297_check"]
        print(f"  CL-297 check: {c['cells_differing']} (cell, arm) holdout scores differ between the shipped "
              f"real_cells path and the kept-alive path")
        for s, m in zip(c["shipped_summaries"], c["kept_alive_summaries"]):
            print(f"    {s['arm']:9s} shipped mean {s['mean']:+.4f} P(>0.5) {s['pass_rate']:.3f} | "
                  f"kept-alive mean {m['mean']:+.4f} P(>0.5) {m['pass_rate']:.3f}")


if __name__ == "__main__":
    sys.exit(main())
