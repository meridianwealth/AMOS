"""Each library rule run against a property written from its STATED hypothesis — recorded, never
gating (F67 / CL-1295; R-CL1131-1, PROVISIONAL; research note
`research/R-CL1131-library-rule-fidelity.md` sections 1.5, 3.6 item 3 and 5).

**THE GAP (R3).** Nothing compared what a rule DOES with what its family says it does. The one
statement of intent (`KU_HYPS`, the spec's words, E15a's convention) was checked by nothing, and
`E_FIELDS`' E9 was transcribed FROM the code (its own comment), so it records the code, not the
intent. Three drifts (StochRSI's level entry against "oversold cross-up", breakout's tie against
"exceeding", MACD's SMA signal against "Appel's MACD") ran for months and were found only by an
outside audit (V-207..209).

**WHAT THIS DOES.** One executable property per covered family, each quoting the words it is
written from — never E9. Each carries a PLANTED mutant the property must catch, and counts how
often its condition was met. `check_family` runs the family's live rule at the given params on
deterministic seeded series and returns PASS, FAIL, UNEXERCISED (the condition met fewer than
`VACUITY_FLOOR` times on a series: a pass there cannot tell the rule from a coin, Claessen &
Hughes 2000 §5.1.4) or VACUOUS (the property passed its own plant: the property is broken, not
the rule). `scripts/run_rule_mechanism.py` appends one row per family to
`data/research/rule_mechanism.jsonl`. **Nothing reads that store to decide anything.**

**WHAT IT DOES THAT THE AUDIT DID NOT REQUIRE.** It catches the NEXT drift of this class in a
covered family — any later edit that makes a rule stop doing what its words say — not only the
three found; and its plant check stops a property going quietly vacuous.

**ITS LIMITS, STATED.**
  * `NOT_COVERED` names each family it does not test and why: MACD's signal form is a DEFINITION,
    not an observable entry event, so no entry property can see it; bollinger_squeeze's condition
    was met fewer than five times on 4 of 21 pre-registered seeds (gate record
    `artifacts/gates/r_cl1131_1_rule_forms_2026-12-21.json`, I4), so a pass from it would be vacuous.
  * A property shares any MISREADING of the words it is written from (Knight & Leveson 1986, read
    as the source that argues the other way): the plant is written from the same words.
  * Closes only: Turtle's intraday-high scope is not simulated.

DETERMINISM: no clock (the caller passes `run_on`), randomness only from the caller's seeds.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

#: R1, chosen a priori (research note section 4): fewer than 5 inspected bars cannot tell a rule
#: from a coin.
VACUITY_FLOOR = 5
#: R1, chosen a priori (section 4): series length and shape of the gate that measured this module.
SERIES_BARS = 1500
#: R1, the pre-registered fixed seeds of the gate (section 4; R24 of `scripts/mc_f67_rule_forms.py`).
DEFAULT_SEEDS = tuple(range(20261221, 20261241))
STORE_REL = ("data", "research", "rule_mechanism.jsonl")

PASS, FAIL, UNEXERCISED, VACUOUS, NOT_COVERED_STATUS = (
    "PASS", "FAIL", "UNEXERCISED", "VACUOUS", "NOT_COVERED")

NOT_COVERED = {
    "macd": ("the signal line's form (SMA or EMA) is a definition, not an observable entry event: "
             "no entry property can tell one from the other (research note 1.5, C1 break 3)"),
    "bollinger_squeeze": ("its condition (a squeeze break) was met fewer than 5 times on 4 of 21 "
                          "pre-registered seeds (gate I4, artifacts/gates/"
                          "r_cl1131_1_rule_forms_2026-12-21.json): a pass would be vacuous"),
}


# ── deterministic series ─────────────────────────────────────────────────────

def walk(seed: int, n: int = SERIES_BARS) -> List[Tuple[str, float]]:
    """A geometric walk (daily sigma 2%) in alternating 120-bar trending and mean-reverting
    stretches, so oscillator extremes and new highs both occur (section 4, chosen a priori)."""
    rng = random.Random(seed)
    px, out, mode = 100.0, [], 0
    for i in range(n):
        if i % 120 == 0:
            mode = 1 - mode
        shock = rng.gauss(0.0, 0.02)
        drift = (0.0015 if mode else -0.25 * math.log(px / 100.0))
        px = max(0.01, px * math.exp(drift + shock))
        out.append((f"d{i:05d}", px))
    return out


def stale(series: Sequence, seed: int) -> List[Tuple[str, float]]:
    """About 5% of bars repeat the previous close for 1 to 3 bars (section 4)."""
    rng = random.Random(seed * 7 + 1)
    v = [x for _, x in series]
    i = 1
    while i < len(v):
        if rng.random() < 0.05 / 2:
            for j in range(i, min(len(v), i + rng.randint(1, 3))):
                v[j] = v[i - 1]
            i += 3
        i += 1
    return [(d, x) for (d, _), x in zip(series, v)]


def coarse(series: Sequence) -> List[Tuple[str, float]]:
    """Closes rounded to steps of 1% of the first close: long flat runs, as on a coarse-tick
    series (section 4b, chosen a priori)."""
    step = 0.01 * series[0][1]
    return [(d, round(x / step) * step) for d, x in series]


def run_rule(fn: Callable, s: Sequence, p: Mapping, warmup: int) -> List[int]:
    """The rule's position path, each bar decided on the series as it stood then (F199's
    stepping view: a read past bar i raises)."""
    from adaptive_apex.research.stepping_view import StepView
    pos, path = 0, []
    for i in range(len(s)):
        pos = fn(StepView(s, i), i, p, pos) if i >= warmup else 0
        path.append(pos)
    return path


def entries(path: Sequence[int]) -> List[int]:
    return [i for i in range(1, len(path)) if path[i] and not path[i - 1]]


# ── the indicators the properties read, written here, not imported from the rules ─

def _rsi_cutler(s, i, n):
    g = l = 0.0
    for j in range(i - n + 1, i + 1):
        d = s[j][1] - s[j - 1][1]
        g += max(d, 0.0)
        l += max(-d, 0.0)
    return 100.0 if l == 0 else 100.0 - 100.0 / (1.0 + (g / n) / (l / n))


def _stoch_k(s, i, n):
    w = [_rsi_cutler(s, k, n) for k in range(i - n + 1, i + 1)]
    lo, hi = min(w), max(w)
    return None if hi - lo < 1e-12 else (w[-1] - lo) / (hi - lo)


def _sma_prior(s, i, n):
    return sum(v for _, v in s[i - n:i]) / n


# ── the properties: (series, path, params, warmup) -> (violations, condition count) ─

def prop_stoch_rsi(s, path, p, warmup):
    ent = entries(path)
    bad = 0
    for i in ent:
        kp, k = _stoch_k(s, i - 1, p["n"]), _stoch_k(s, i, p["n"])
        if not (kp is not None and k is not None and kp < p["lower"] <= k):
            bad += 1
    return bad, len(ent)


def prop_breakout(s, path, p, warmup):
    ent = entries(path)
    return sum(1 for i in ent if not s[i][1] > max(v for _, v in s[i - p["N"]:i])), len(ent)


def prop_rsi_reversion(s, path, p, warmup):
    ent = entries(path)
    return sum(1 for i in ent if not _rsi_cutler(s, i, p["n"]) < p["lower"]), len(ent)


def prop_ma_cross(s, path, p, warmup):
    idx = range(warmup, len(s))
    bad = sum(1 for i in idx if path[i] != (1 if s[i][1] > _sma_prior(s, i, p["N"]) else 0))
    return bad, sum(1 for i in idx if path[i])


def prop_ma_crossover(s, path, p, warmup):
    idx = range(warmup, len(s))
    bad = sum(1 for i in idx
              if path[i] != (1 if _sma_prior(s, i, p["fast"]) > _sma_prior(s, i, p["slow"]) else 0))
    return bad, sum(1 for i in idx if path[i])


# ── the plants: each must VIOLATE its property ───────────────────────────────

def _plant_inverted_rsi(s, i, p, pos):
    n = p["n"]
    if i < n + 1:
        return 0
    r = _rsi_cutler(s, i, n)
    if not pos and r > p["upper"]:
        return 1
    if pos and r < p["lower"]:
        return 0
    return pos


def _plant_inverted_ma_cross(s, i, p, pos):
    n = p["N"]
    return 0 if i < n else (1 if s[i][1] < _sma_prior(s, i, n) else 0)


def _plant_inverted_ma_crossover(s, i, p, pos):
    if i < p["slow"]:
        return 0
    return 1 if _sma_prior(s, i, p["fast"]) < _sma_prior(s, i, p["slow"]) else 0


@dataclass(frozen=True)
class Property:
    family: str
    words: str            # the words it is written from, quoted; never E9
    source: str           # where those words live
    check: Callable
    plant: Callable       # (single) -> rule fn that must violate the property
    plant_params: Callable  # (params) -> the plant's params
    copies: Tuple[str, ...]


def _same_rule(single, family):
    return lambda s, i, p, pos: single[family](s, i, p, pos)


PROPERTIES: Dict[str, Property] = {
    "stoch_rsi": Property(
        "stoch_rsi", "oversold cross-up as short-term reversal",
        "scripts/loop_background.py KU_HYPS['stoch_rsi']; S226 'StochRSI(14); oversold cross-up'",
        prop_stoch_rsi, lambda single: _same_rule(single, "stoch_rsi"),
        lambda p: {**p, "entry": "level"}, ("plain", "stale")),
    "breakout": Property(
        "breakout", "the price exceeding the high of the preceding 20 days",
        "Strategy-Intake-Feasibility-Checklist.md E15a cites the Turtle rules (research note T8)",
        prop_breakout, lambda single: _same_rule(single, "breakout"),
        lambda p: {**p, "tie": "enter"}, ("stale", "coarse")),
    "rsi_reversion": Property(
        "rsi_reversion", "entry RSI(n) < lower",
        "Strategy-Intake-Feasibility-Checklist.md E15a (KU_HYPS has no entry)",
        prop_rsi_reversion, lambda single: _plant_inverted_rsi, dict, ("plain", "stale")),
    "ma_cross": Property(
        "ma_cross", "entry close > SMA(N), exit close <= SMA(N)",
        "Strategy-Intake-Feasibility-Checklist.md E15a (KU_HYPS has no entry)",
        prop_ma_cross, lambda single: _plant_inverted_ma_cross, dict, ("plain", "stale")),
    "ma_crossover": Property(
        "ma_crossover", "fast average above slow",
        "scripts/loop_background.py KU_HYPS['ma_crossover']",
        prop_ma_crossover, lambda single: _plant_inverted_ma_crossover, dict, ("plain", "stale")),
}


def _copies(seed: int, bars: int) -> Dict[str, list]:
    plain = walk(seed, bars)
    return {"plain": plain, "stale": stale(plain, seed), "coarse": coarse(plain)}


def check_seed(prop: Property, single: Mapping, params: Mapping, seed: int, *,
               warmup: int, bars: int = SERIES_BARS,
               reset: Optional[Callable[[], None]] = None) -> dict:
    """One family on one seed's copies: the shipped rule's violations and condition count, and
    the plant's, per copy, with the seed's status."""
    copies = _copies(seed, bars)
    fn = single[prop.family]
    plant_fn, plant_p = prop.plant(single), prop.plant_params(dict(params))
    out = {"seed": seed}
    for c in prop.copies:
        s = copies[c]
        if reset:
            reset()
        tv, tn = prop.check(s, run_rule(fn, s, params, warmup), params, warmup)
        if reset:
            reset()
        pv, pn = prop.check(s, run_rule(plant_fn, s, plant_p, warmup), plant_p, warmup)
        out[c] = {"violations": tv, "condition": tn, "plant_violations": pv, "plant_condition": pn}
    # Too little to judge comes first: a plant silent on a short series says the series was
    # short, not that the property is broken (break test F67#1, "vary the world size": at 400
    # bars a breakout seed read VACUOUS for want of entries).
    if (any(out[c]["condition"] < VACUITY_FLOOR for c in prop.copies)
            or all(out[c]["plant_condition"] < VACUITY_FLOOR for c in prop.copies)):
        out["status"] = UNEXERCISED
    elif not any(out[c]["plant_violations"] > 0 for c in prop.copies):
        out["status"] = VACUOUS
    elif any(out[c]["violations"] > 0 for c in prop.copies):
        out["status"] = FAIL
    else:
        out["status"] = PASS
    return out


#: The family's status across seeds: the checker's own defect first, then a silent property,
#: then the rule's failure.
_ORDER = (VACUOUS, UNEXERCISED, FAIL, PASS)


def check_family(family: str, single: Mapping, params: Mapping, *, warmup: int,
                 seeds: Sequence[int] = DEFAULT_SEEDS, bars: int = SERIES_BARS,
                 reset: Optional[Callable[[], None]] = None) -> dict:
    """The record row for one family (without `run_on`, which the caller adds)."""
    if family in NOT_COVERED:
        return {"family": family, "status": NOT_COVERED_STATUS, "why": NOT_COVERED[family],
                "params": dict(params)}
    prop = PROPERTIES.get(family)
    if prop is None:
        return {"family": family, "status": NOT_COVERED_STATUS,
                "why": "no property written for this family yet", "params": dict(params)}
    per = [check_seed(prop, single, params, sd, warmup=warmup, bars=bars, reset=reset)
           for sd in seeds]
    statuses = {r["status"] for r in per}
    status = next(s for s in _ORDER if s in statuses)
    return {"family": family, "status": status, "words": prop.words, "source": prop.source,
            "params": dict(params), "seeds": list(seeds), "bars": bars,
            "counts": {s: sum(1 for r in per if r["status"] == s) for s in _ORDER},
            "per_seed": per}
