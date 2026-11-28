"""The rule bench: one set of measurements every candidate rule stands on (F142 / CL-577).

**THE GAP (R3).** CL-577, RULED by Hussain (ledger addendum 1091, R-CL577-1): *"there have to be
multiple rules and they have to be well, researched,tested, break tested, simulated and added"*. Each
past admission wrote its own measurement script (`scripts/mc_cl473_swing_families.py`,
`scripts/measure_cl517_breadth.py`, `scripts/measure_cl517_mechanics.py`), and the 2026-11-06 coverage
note argued candidates away with no measurement at all. So adding a rule cost a session's worth of
harness, and nothing made the result comparable between candidates. This is that harness, once.

**WHAT IT MEASURES, AND WHAT IT NEVER READS.** Mechanics (trades, hold, exposure), causality, overlap
against the shipped families with its null, addendum 533 R2's breadth, the family false pass against
CL-254's bar, and the cost a rule's own turnover implies. It reads a return only for a CORRELATION
(R2's own requirement) and for a volatility. **No mean return and no Sharpe of a rule is computed
here**, so no holdout is touched and a candidate cannot be chosen by its result.

**THE RULED BARS ARE READ FROM THEIR OWNERS, NEVER RESTATED.** `breadth_admission.ADMISSION_BAR` and
`RULED_WINDOW` (addendum 533 R2), `CL254_FWER_BAR` (ledger addendum 723, the only bar here this module
names, because no owner exports it). Changing any of them is Hussain's act and nothing here can.

**THE ONE BAR THIS MODULE ADDS** is `COST_SHARPE_LIMIT`, an engineering screen on which rule enters
(R-CL577-2, provisional). It is not a gate on any strategy: a rule that clears it is still judged by
the loop's own doors at the registry's cost.

DETERMINISM: every simulation is seeded by parameter. No clock.
"""
from __future__ import annotations

import math
import statistics
import zlib
from dataclasses import dataclass
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import breadth_admission as ba

#: CL-254, ledger addendum 723 (Hussain, 2026-10-15): "the family false pass stays under its 0.05 limit".
#: PRIMARY: `config/theme_variants.yaml`'s `cap_admission`. A ruling, pinned.
CL254_FWER_BAR = 0.05
#: R-CL577-2, PROVISIONAL. The largest annual gross Sharpe a rule may need just to pay for its own
#: turnover. CHOSEN A PRIORI: the best long-only single-instrument figure in the estate's graded table is
#: Gao et al. (2018) at 1.08, in a market with a 1.2 bps spread; a rule needing more than that to reach
#: zero has no published precedent of paying. It reads turnover and volatility and no mean return.
COST_SHARPE_LIMIT = 1.0
#: R1, chosen a priori: the excess phi over the null above which positions are the same bet in another
#: form. Half of addendum 533's simulated within-theme rho of 0.70, rounded up.
DUPLICATE_PHI = 0.40
#: The door's simulated world. PRIMARY: `scripts/mc_cl473_swing_families.py` I6, pre-registered there and
#: reused so the admissions stay comparable: six re-asks, a judged share of 0.30, an edge shift of 2.5.
REASKS, JUDGED_SHARE, EDGE_SHIFT = 6, 0.30, 2.5
DOOR_REPS = 4000
_DOOR_DRAWS = 400_000
#: Calendar days in a year, and the fill of bars a year per interval when dates cannot say.
_YEAR_DAYS = 365.25


class BenchMisuse(Exception):
    """A measurement the inputs cannot honestly support."""


# ---------------------------------------------------------------------- positions and mechanics
def positions(fn: Callable, s: Sequence, p: Mapping, *, warmup: int = 252,
              upto: Optional[int] = None) -> List[int]:
    """The rule's long/flat path from `warmup`: 1 held, 0 flat, the engine's own loop."""
    pos, out = 0, []
    for i in range(warmup, len(s) if upto is None else upto):
        # F199 / CL-851: the DETECTOR steps the rule on the WHOLE series on purpose. Its job is to
        # learn whether the rule WOULD read the future; a view would hide that from it. Declared in
        # tests/test_f199_stepping_view.py's census.
        pos = fn(s, i, p, pos)
        out.append(1 if pos else 0)
    return out


def years_of(s: Sequence, warmup: int = 252) -> float:
    from datetime import date
    if len(s) <= warmup:
        raise BenchMisuse("a series no longer than its warmup has no span")
    a = date.fromisoformat(str(s[warmup][0])[:10])
    b = date.fromisoformat(str(s[-1][0])[:10])
    return max((b - a).days / _YEAR_DAYS, 1e-9)


@dataclass(frozen=True)
class Mechanics:
    bars: int
    years: float
    trades: int
    trades_per_year: float
    mean_hold_bars: Optional[float]
    exposure: float
    turnover_per_bar: float

    def as_dict(self) -> dict:
        return {"bars": self.bars, "years": round(self.years, 2), "trades": self.trades,
                "trades_per_year": round(self.trades_per_year, 2),
                "mean_hold_bars": None if self.mean_hold_bars is None else round(self.mean_hold_bars, 2),
                "exposure": round(self.exposure, 4), "turnover_per_bar": round(self.turnover_per_bar, 5)}


def mechanics(path: Sequence[int], years: float) -> Mechanics:
    entries = sum(1 for a, b in zip([0] + list(path), path) if b and not a)
    flips = sum(1 for a, b in zip([0] + list(path), path) if a != b)
    held = sum(path)
    n = len(path)
    return Mechanics(bars=n, years=years, trades=entries,
                     trades_per_year=entries / years if years else 0.0,
                     mean_hold_bars=(held / entries) if entries else None,
                     exposure=held / n if n else 0.0,
                     turnover_per_bar=flips / n if n else 0.0)


# ---------------------------------------------------------------------------------- causality
def _changed_future(s: Sequence, cut: int) -> List[Tuple[str, float]]:
    """Every close after `cut` moved, alternately far down and far up, so a read of ANY later bar shows.
    A smooth rescale would hide a ratio read, which is the F04 and CL-570 notes' shared failure."""
    base = s[cut][1]
    return list(s[:cut + 1]) + [(d, base * (0.5 if k % 2 else 1.7))
                                for k, (d, _v) in enumerate(s[cut + 1:], 1)]


def decision_bars(path: Sequence[int], warmup: int, length: int) -> List[int]:
    """Every bar where the position changes, and the bars either side. A causality check on random cuts
    reads GREEN against a leak, because a leak moves the DECISIONS (recorded twice in this estate)."""
    out = set()
    for k in range(len(path)):
        prev = path[k - 1] if k else 0
        if path[k] != prev:
            for j in (k - 1, k, k + 1):
                b = warmup + j
                if warmup <= b < length - 1:
                    out.add(b)
    return sorted(out)


def causal(fn: Callable, s: Sequence, p: Mapping, *, warmup: int = 252,
           max_cuts: int = 400) -> dict:
    """The position at each decision bar, with everything after it replaced, against the true path.
    Replays from `warmup` on the changed series, because a rule carries its position. Evenly thinned to
    `max_cuts` so a long series stays affordable, and the thinning is reported."""
    full = positions(fn, s, p, warmup=warmup)
    cuts = decision_bars(full, warmup, len(s))
    used = cuts if len(cuts) <= max_cuts else cuts[:: max(1, len(cuts) // max_cuts)]
    moved = []
    for cut in used:
        changed = _changed_future(s, cut)
        got = positions(fn, changed, p, warmup=warmup, upto=cut + 1)
        if (got[-1] if got else 0) != full[cut - warmup]:
            moved.append(cut)
    return {"checked": len(used), "of_decision_bars": len(cuts), "moved": len(moved),
            "first_moved": moved[:5]}


# ------------------------------------------------------------------------------------- overlap
def phi(a: Sequence[int], b: Sequence[int]) -> Optional[float]:
    n = min(len(a), len(b))
    if n < 2:
        return None
    a, b = a[-n:], b[-n:]
    ma, mb = sum(a) / n, sum(b) / n
    va, vb = ma * (1 - ma), mb * (1 - mb)
    if va <= 0 or vb <= 0:
        return None
    return (sum(x * y for x, y in zip(a, b)) / n - ma * mb) / math.sqrt(va * vb)


def null_worlds(n: int, *, worlds: int, seed: int, vol: float) -> List[List[Tuple[str, float]]]:
    """Random walks with the real series' daily volatility: any overlap here is how two rules are BUILT
    (the coverage note's section 4 measured it). Stamps are consecutive days."""
    import numpy as np
    from datetime import date, timedelta
    out = []
    for w in range(worlds):
        rng = np.random.default_rng([seed, w])
        px = np.exp(np.cumsum(rng.normal(0.0, vol, n)))
        start = date(2010, 1, 1)
        out.append([((start + timedelta(days=int(k))).isoformat(), float(v) * 100.0)
                    for k, v in enumerate(px)])
    return out


def overlap(path: Sequence[int], others: Mapping[str, Sequence[int]]) -> Dict[str, Optional[float]]:
    return {k: phi(path, v) for k, v in others.items()}


def excess_overlap(real: Mapping[str, Optional[float]],
                   null: Mapping[str, Optional[float]]) -> Dict[str, Optional[float]]:
    """Real phi above the null's: what the market adds to what the rules' construction already gives."""
    return {k: (None if real.get(k) is None or null.get(k) is None else real[k] - null[k])
            for k in real}


# ---------------------------------------------------------------------------------------- R2
def r2_breadth(instruments: Mapping[str, Tuple[Mapping[str, Sequence[float]], Sequence[float]]],
               family: str, looks=()) -> ba.AdmissionVerdict:
    """Addendum 533 R2 through its owner: `instruments` maps a label to (the book's streams there, the
    candidate's stream there). A candidate with no exposure on an instrument is not counted there."""
    deltas = []
    for label in sorted(instruments):
        book, mine = instruments[label]
        try:
            deltas.append(ba.instrument_delta(label, book, family, mine))
        except ba.BreadthMisuse:
            continue
    return ba.assess(family, deltas, ba.screen_leg(list(looks), family=family))


# ------------------------------------------------------------------------- the family false pass
def door_cholesky(k_old: int, k_new: int, others: int, rho_old: float, rho_new_old: float,
                  rho_new_new: float, rho_other: float):
    """The correlation of the door's statistics: `k_old` looked variants of the theme, `k_new` candidates
    beside them, `others` rules of other themes on the cell."""
    import numpy as np
    k = k_old + k_new + others
    c = np.full((k, k), rho_other)
    t = k_old + k_new
    c[:k_old, :k_old] = rho_old
    c[:k_old, k_old:t] = rho_new_old
    c[k_old:t, :k_old] = rho_new_old
    c[k_old:t, k_old:t] = rho_new_new
    np.fill_diagonal(c, 1.0)
    return np.linalg.cholesky(c)


def door_crit(L, looked: Sequence[int], seed: int, draws: int = _DOOR_DRAWS) -> float:
    """The cross-rule door's bar: the 95% quantile of the null maximum over the looked statistics, floored
    at zero (`research/cross_rule_door.py`'s count, on the simulated correlation)."""
    import numpy as np
    rng = np.random.default_rng([seed, L.shape[0], len(looked)])
    z = rng.standard_normal((draws, L.shape[0])) @ L.T
    return float(np.quantile(np.maximum(z[:, list(looked)].max(1), 0.0), 0.95))


def door_run(L, tested: int, crit: float, edge_in: Optional[Tuple[int, int]], rng,
             reps: int = DOOR_REPS) -> Tuple[float, float]:
    """(family false pass, power on the planted edge). A variant that fails a judged ask stops being asked,
    as in the loop. `edge_in` is the (lo, hi) index range the edge is planted in, one variant a rep."""
    import numpy as np
    fw = pw = 0
    for _ in range(reps):
        edge = int(rng.integers(edge_in[0], edge_in[1])) if edge_in else -1
        failed = np.zeros(tested, dtype=bool)
        any_false = hit = False
        for _r in range(REASKS):
            stat = (L @ rng.standard_normal(L.shape[0]))[:tested]
            if edge >= 0:
                stat[edge] += EDGE_SHIFT
            judged = rng.random(tested) < JUDGED_SHARE
            for v in range(tested):
                if failed[v] or not judged[v]:
                    continue
                if stat[v] > crit:
                    if v == edge:
                        hit = True
                    else:
                        any_false = True
                else:
                    failed[v] = True
        fw += any_false
        pw += hit
    return fw / reps, pw / reps


def upper95(rate: float, reps: int) -> float:
    return rate + 1.645 * math.sqrt(max(rate * (1 - rate), 1e-12) / reps)


def family_false_pass(*, k_old: int, k_new: int, others: int, rho_old: float, rho_new_old: float,
                      rho_new_new: float, rho_other: float, seed: int, reps: int = DOOR_REPS) -> dict:
    """CL-254's bar, with the world's correlations stated beside the reading. Reads power on an old variant's
    edge with and without the candidates: the price the old rules pay, reported and never gated, because the
    ruled bar does not read it."""
    import numpy as np
    world = {"k_old": k_old, "k_new": k_new, "others": others, "rho_old": rho_old,
             "rho_new_old": rho_new_old, "rho_new_new": rho_new_new, "rho_other": rho_other,
             "reasks": REASKS, "judged_share": JUDGED_SHARE, "edge_shift": EDGE_SHIFT, "reps": reps}
    rows = {}
    for k in (0, k_new):
        L = door_cholesky(k_old, k, others, rho_old, rho_new_old, rho_new_new, rho_other)
        t = k_old + k
        crit = door_crit(L, list(range(t + others)), seed)
        tag = zlib.crc32(f"door|{k_old}|{k}|{others}".encode())
        rng = np.random.default_rng([seed, tag])
        fw, _ = door_run(L, t, crit, None, rng, reps)
        _, p_old = door_run(L, t, crit, (0, k_old), rng, reps)
        p_new = door_run(L, t, crit, (k_old, t), rng, reps)[1] if k else None
        rows[k] = {"door_crit_z": round(crit, 4), "fwer": round(fw, 4),
                   "fwer_upper95": round(upper95(fw, reps), 4), "power_old_edge": round(p_old, 4),
                   "power_new_edge": None if p_new is None else round(p_new, 4)}
    read = rows[k_new]
    return {"world": world, "by_k_new": rows, "bar": CL254_FWER_BAR, "seed": seed,
            "clears": read["fwer_upper95"] <= CL254_FWER_BAR,
            "power_price": round(rows[0]["power_old_edge"] - read["power_old_edge"], 4)}


# ---------------------------------------------------------------------------------------- cost
def annual_vol(s: Sequence, warmup: int = 252) -> float:
    """Annualised volatility of the log close-to-close return. A volatility, never a mean."""
    r = [math.log(s[i][1] / s[i - 1][1]) for i in range(max(warmup, 1), len(s))
         if s[i][1] > 0 and s[i - 1][1] > 0]
    if len(r) < 2:
        raise BenchMisuse("too short a series for a volatility")
    return statistics.pstdev(r) * math.sqrt(len(r) / years_of(s, warmup))


def cost_sharpe(trades_per_year: float, round_trip_bps: float, vol: float, exposure: float) -> Optional[float]:
    """The annual gross Sharpe a rule must earn just to pay for its turnover: its yearly cost over the
    volatility it actually carries (the instrument's, scaled by the square root of time in the market)."""
    if exposure <= 0 or vol <= 0:
        return None
    return trades_per_year * round_trip_bps / 10_000.0 / (vol * math.sqrt(exposure))


# ------------------------------------------------------------------------------------ the verdict
ADMIT, REFUSE_CAUSAL, REFUSE_THIN, REFUSE_DUPLICATE, REFUSE_COST, REFUSE_BREADTH, REFUSE_DOOR = (
    "ADMIT", "REFUSE_CAUSAL", "REFUSE_THIN", "REFUSE_DUPLICATE", "REFUSE_COST", "REFUSE_BREADTH",
    "REFUSE_DOOR")
#: R1, chosen a priori: a rule making fewer trades a year than this on its median instrument cannot fill
#: the 30-trade floor (`testing/evidence_sizing.py`'s ruled floor) inside a decade of history.
MIN_TRADES_PER_YEAR = 3.0


@dataclass(frozen=True)
class BenchReading:
    family: str
    causal_moved: int
    causal_checked: int
    median_trades_per_year: float
    max_excess_phi: Optional[float]
    nearest: Optional[str]
    median_cost_sharpe: Optional[float]
    breadth_state: str
    breadth_delta: Optional[float]
    door_clears: Optional[bool]


def verdict(r: BenchReading) -> Tuple[str, str]:
    """The first door a candidate fails, in a fixed order, so a refusal has one named reason. A candidate
    with no door reading has not been judged and this refuses to read it as admitted."""
    if r.causal_checked <= 0:
        raise BenchMisuse(f"{r.family}: no decision bar was checked for causality")
    if r.causal_moved:
        return REFUSE_CAUSAL, f"{r.causal_moved} decision bars moved when the future changed"
    if r.median_trades_per_year < MIN_TRADES_PER_YEAR:
        return REFUSE_THIN, (f"{r.median_trades_per_year:.1f} trades a year is under "
                             f"{MIN_TRADES_PER_YEAR}: the sample door would refuse every cell")
    if r.max_excess_phi is not None and r.max_excess_phi >= DUPLICATE_PHI:
        return REFUSE_DUPLICATE, (f"excess phi {r.max_excess_phi:.2f} against {r.nearest}, at or above "
                                  f"{DUPLICATE_PHI}: the same positions under another name")
    if r.median_cost_sharpe is not None and r.median_cost_sharpe > COST_SHARPE_LIMIT:
        return REFUSE_COST, (f"needs a gross Sharpe of {r.median_cost_sharpe:.2f} just to pay its turnover, "
                             f"over the {COST_SHARPE_LIMIT} limit (R-CL577-2)")
    if r.breadth_delta is None:
        return REFUSE_BREADTH, f"breadth reads {r.breadth_state}: no in-scope instrument holds the ruled window"
    if r.breadth_delta < ba.ADMISSION_BAR:
        return REFUSE_BREADTH, (f"median delta {r.breadth_delta:+.3f} under addendum 533 R2's "
                                f"{ba.ADMISSION_BAR}")
    if r.door_clears is None:
        raise BenchMisuse(f"{r.family}: the door was not simulated")
    if not r.door_clears:
        return REFUSE_DOOR, f"the family false pass breaks CL-254's {CL254_FWER_BAR} at the admitted count"
    return ADMIT, (f"breadth {r.breadth_delta:+.3f}, door clears, cost Sharpe "
                   f"{r.median_cost_sharpe if r.median_cost_sharpe is None else round(r.median_cost_sharpe, 2)}")
