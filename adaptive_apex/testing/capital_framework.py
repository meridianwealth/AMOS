"""The capital framework — every risk limit derived from ONE number, L.

THE GAP THIS CLOSES (F02, CL-65 decision 1 and CL-172; 2026-10-12)
--------------------------------------------------------------------
Hussain ratified the framework on 2026-10-09 and stated L = 30% the same
sitting (MILESTONE_LEDGER.md addendum 665). The ledger recorded, in terms:
*"Still owed before anything takes effect: the build that wires these limits
(no live path reads them today)"*. Measured 2026-10-12, before this module:

* nothing read L; the one live sizing path (`scripts/t2_live_run.py` ->
  `testing/budget_estimator.estimate_budget`) ran on a literal
  `capital_gbp=1000.0` and de-risked EACH STRATEGY against a literal 0.30
  through `dynamic_envelope.drawdown_multiplier` — the per-strategy
  de-risking CL-172's ruling retired;
* no book-level drawdown from a high-water mark was computed anywhere on a
  live path, so the book ladder that ruling put in the per-strategy ladder's
  place protected nothing;
* the ratified formulas lived only in a research script read by nothing
  (`scripts/mc_portfolio_risk_thresholds.py`).

This module is the OWNER of the derivation. The research script stays as the
record of the break-test that ratified it, and is not imported.

WHAT IS DERIVED, AND THE BASIS OF EACH (R1)
--------------------------------------------
From L and the venue capital C, per venue, all RATIFIED formulas (addendum
665, *"okay ratified#"*):

* hard stop at L; exposure HALVED at L/2 and QUARTERED at 3L/4 — the book
  ladder. The arithmetic is `risk_switches.evaluate_risk_tier`'s, reused and
  keyed to L (no second copy of the rungs);
* book volatility budget L / z, where z is the 95% quantile of a driftless
  Brownian motion's one-year maximum drawdown in sigma units, DAILY-MONITORED:
  2.165 (`BM_MDD_Q95_DAILY`, derived from simulation, seed and n stated; the
  continuous-time figure is larger because a daily mark misses intraday
  troughs — Broadie, Glasserman & Kou 1997's correction — and the book IS
  marked daily, so the daily figure is the right one);
* the daily circuit breaker at `risk_switches.CIRCUIT_SIGMA` (5, ruled 151)
  times the budget's daily vol;
* Kelly at min(1/4, c(L)) where c(L) is the largest fraction of Kelly whose
  probability of EVER touching (1 - L) of the start is at most delta — Thorp
  2006 eq. 7.13 / Busseti, Ryu & Boyd 2016: P = (1 - L)^(2/c - 1);
* the gap budget: every held position's worst recorded one-day loss, summed
  at its weight, within L;
* equal risk per strategy on the element-wise max of all-day and
  stress-day correlation, floored at zero (the ratified run's default; the
  stress-conditioned estimate alone is biased low — Boyer, Gibson & Loretan
  1999; Forbes & Rigobon 2002);
* no leverage (gross <= 1). R-CL-16's stop-out and the T-R6 ramp stand as
  ruled and are not this module's.

STATED LIMITS, NOT HIDDEN
--------------------------
* The Kelly bound assumes a KNOWN edge in continuous time; with an ESTIMATED
  edge it is optimistic. The evidence shrink (`evidence_sizing`) is what
  prices estimation error; this module only caps.
* z is a Gaussian, zero-drift, independent-increment figure. Fat tails and
  volatility clustering make realised drawdowns deeper than it predicts; the
  ratified break-test measured that on real 2016-2026 paths (0 breaches of L
  in every main world) and the one known failure — a forced simultaneous
  shock of twice every instrument's worst day — is recorded in addendum 665,
  not designed away here.
* When a LOWER L is first set: from the next high-water mark or at once is
  OWED (addendum 665). `limits_for` applies a version from its
  `effective_from` and says so on every reading.

DETERMINISM: no clock is read; `as_of` is threaded everywhere.
"""
from __future__ import annotations

import csv
import math
import pathlib
from dataclasses import dataclass, asdict
from datetime import date, timedelta
from typing import Callable, Mapping, Optional, Sequence

REPO = pathlib.Path(__file__).resolve().parents[2]
CONFIG = REPO / "config" / "capital_framework.yaml"
CACHE = REPO / "data" / "cache"

#: 95% quantile of a driftless Brownian motion's maximum drawdown over H
#: years, in units of sigma x sqrt(1 year), monitored DAILY (252 steps a
#: year). DERIVED FROM SIMULATION: 40,000 paths, numpy default_rng(20261009),
#: by `bm_mdd_quantile` below — the ratified break-test's own figures
#: (artifacts/portfolio_risk_2026-10-09/L30_rerun/run.log line 4), reproduced
#: by tests/test_f02_wiring.py rather than trusted.
BM_MDD_Q95_DAILY = {0.5: 1.511, 1.0: 2.165, 2.0: 3.106}

TRADING_DAYS = 252
#: The window instrument risk inputs are read over. REUSED: the ratified
#: break-test's own ten years (2016-10-03 to 2026-10-08), as a trailing span.
RISK_WINDOW_DAYS = 3653
#: Stress days: the worst 5% of equal-weight book days. REUSED from the
#: ratified break-test (`stress_corr(frac=0.05)`), chosen a priori there.
STRESS_FRACTION = 0.05
#: A one-day price ratio at or beyond 10x either way is read as a UNIT
#: CHANGE (a vendor scale seam), not a price: CHOSEN A PRIORI (grade E). No
#: instrument in this universe moves an order of magnitude in a day except
#: by a unit change — measured 2026-10-12, MXNZAR.FOREX's cache carries the
#: known x1000 seam (addendum 665, CL-40: its passes are VOID) and read
#: 450 annual vol and a 99.9% worst day before this guard. The instrument is
#: REFUSED and named, never sized; the data gate that owns series validity
#: is CL-39's (cluster F03), not this module.
SEAM_RATIO = 10.0
#: CL-416 (F14; RULED by Hussain, "yes", ledger addendum 967): which DATES the
#: pairwise correlations read. "reader": each member's returns go through
#: CL-410's clock reader (`series/series_clock.align`) onto the trading day
#: each bar summarises, a quarter the reader has not checked is HELD (never
#: the vendor's stamp), and each PAIR is joined on its own common dates, never
#: the all-member intersection (2,269 -> 148 dates on the live ibkr book,
#: measured 2026-10-27). "stamped": the files' own dates and the all-member
#: intersection, as before CL-416 — the one-word revert.
RISK_JOIN_POLICY = "reader"
RISK_JOIN_POLICIES = ("reader", "stamped")
#: The fewest returns a correlation is read on. REUSED: the floor this module
#: applied to the all-member intersection before CL-416, now per pair. A pair
#: below it carries no entry, and `size_book` reads such a pair at 1.0.
MIN_CORR_RETURNS = 60
#: Plant hook for `scripts/mc_cl416_clock_joins.py`; None in every real run.
PLANT: Optional[str] = None


class CapitalFrameworkMisuse(ValueError):
    """The framework was asked something it cannot answer honestly."""


class CapitalFrameworkBlank(CapitalFrameworkMisuse):
    """A BLANK RULING BRACKET: L or C is not stated for that venue and date.

    CLAUDE.md: *"A blank ruling bracket means HALT."* Never defaulted."""


@dataclass(frozen=True)
class VenueLimits:
    """Every threshold for one venue on one day, with where each came from."""

    venue: str
    as_of: str
    version: int
    effective_from: str
    ruling: str
    capital_gbp: float
    loss_limit: float                 # L
    half_at: float                    # L / 2
    quarter_at: float                 # 3L / 4
    vol_budget_annual: float          # L / z
    vol_budget_daily: float
    circuit_breaker_day: float        # CIRCUIT_SIGMA x daily budget
    kelly_cap: float                  # min(1/4, c(L))
    kelly_from_l: float               # c(L), uncapped
    z_mdd: float
    confidence_delta: float
    vol_horizon_years: float
    lower_l_rule: str = ("OWED (addendum 665): whether a LOWER L applies from "
                         "the next high-water mark or at once; this reading "
                         "applies the version from its effective_from")

    def gbp(self, fraction: float) -> float:
        return round(fraction * self.capital_gbp, 2)

    def as_record(self) -> dict:
        rec = asdict(self)
        rec.update({"hard_stop_gbp": self.gbp(self.loss_limit),
                    "half_at_gbp": self.gbp(self.half_at),
                    "quarter_at_gbp": self.gbp(self.quarter_at),
                    "circuit_breaker_day_gbp": self.gbp(self.circuit_breaker_day)})
        return rec


# ------------------------------------------------------------------ formulas

def kelly_fraction_for(loss_limit: float, delta: float) -> float:
    """c(L): Thorp 2006 eq. 7.13 / Busseti, Ryu & Boyd 2016 eq. 6 — at c x
    Kelly, P(wealth ever <= (1 - L) x start) = (1 - L)^(2/c - 1). The largest
    c with that probability <= delta."""
    if not 0.0 < loss_limit < 1.0 or not 0.0 < delta < 1.0:
        raise CapitalFrameworkMisuse(
            f"L={loss_limit}, delta={delta}: both must lie strictly in (0, 1)")
    lam = math.log(delta) / math.log(1.0 - loss_limit)
    return 2.0 / (1.0 + lam)


def bm_mdd_quantile(h_years: float, q: float = 0.95, n: int = 40_000,
                    seed: int = 20261009) -> float:
    """The daily-monitored driftless-BM max-drawdown quantile, re-derivable.

    Kept so the constant above is CHECKED, never trusted: the test re-runs
    this and compares. Not called on a live path (it costs ~10M normals)."""
    import numpy as np
    rng = np.random.default_rng(seed)
    steps = int(round(TRADING_DAYS * h_years))
    z = rng.standard_normal((n, steps)) / math.sqrt(TRADING_DAYS)
    x = np.concatenate([np.zeros((n, 1)), np.cumsum(z, axis=1)], axis=1)
    mdd = (np.maximum.accumulate(x, axis=1) - x).max(axis=1)
    return float(np.quantile(mdd, q))


# ------------------------------------------------------------------ the config

def _load_versions(path: Optional[pathlib.Path] = None) -> list:
    import yaml
    p = pathlib.Path(path or CONFIG)
    if not p.exists():
        raise CapitalFrameworkBlank(f"{p} does not exist: no framework is stated")
    doc = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    versions = doc.get("versions") or []
    if not versions:
        raise CapitalFrameworkBlank(f"{p}: no version is stated")
    seen = set()
    for v in versions:
        if v.get("version") in seen:
            raise CapitalFrameworkMisuse(
                f"{p}: version {v.get('version')} appears twice — the file is "
                "append-only by version")
        seen.add(v.get("version"))
    return versions


def framework_in_force(as_of: str, *, path: Optional[pathlib.Path] = None) -> bool:
    """Whether ANY framework version is effective on `as_of`. Before the
    first one, the basis in force was the pre-framework one (the rate dial at
    the pilot, no book ladder) — what applied THEN, as the cost registry
    resolves a superseded schedule for its own period. A venue a version in
    force leaves blank is a different fact, and `limits_for` halts on it."""
    return any(str(v.get("effective_from", "9999")) <= as_of
               for v in _load_versions(path))


def limits_for(venue: str, as_of: str, *,
               path: Optional[pathlib.Path] = None) -> VenueLimits:
    """The limits in force for `venue` on `as_of` — the newest version whose
    `effective_from` is on or before the day. No default, no nearest match:
    a venue or day the file does not cover is a blank bracket."""
    from adaptive_apex.testing.dynamic_envelope import KELLY_FRACTION
    from adaptive_apex.testing.risk_switches import CIRCUIT_SIGMA
    date.fromisoformat(as_of)            # refuse a malformed day loudly
    live = [v for v in _load_versions(path)
            if str(v.get("effective_from", "9999")) <= as_of]
    if not live:
        raise CapitalFrameworkBlank(
            f"no framework version is effective on {as_of}")
    v = max(live, key=lambda r: (str(r["effective_from"]), int(r["version"])))
    ven = (v.get("venues") or {}).get(venue)
    if not ven:
        raise CapitalFrameworkBlank(
            f"version {v['version']} states nothing for venue {venue!r}")
    L, C = ven.get("loss_limit_fraction"), ven.get("capital_gbp")
    if L is None or C is None:
        raise CapitalFrameworkBlank(
            f"version {v['version']}, venue {venue!r}: L={L!r} C={C!r} — a "
            "blank ruling bracket halts; it is never defaulted")
    L, C = float(L), float(C)
    if not 0.0 < L < 1.0 or C <= 0:
        raise CapitalFrameworkMisuse(f"venue {venue!r}: L={L}, C={C} out of range")
    h = float(v.get("vol_horizon_years", 1.0))
    if h not in BM_MDD_Q95_DAILY:
        raise CapitalFrameworkMisuse(
            f"vol_horizon_years={h}: no derived z for that horizon "
            f"({sorted(BM_MDD_Q95_DAILY)}); derive one first, never interpolate")
    delta = float(v.get("confidence_delta", 0.05))
    if abs(delta - 0.05) > 1e-12:
        raise CapitalFrameworkMisuse(
            f"confidence_delta={delta}: z is derived at 95% only")
    z = BM_MDD_Q95_DAILY[h]
    budget = L / z
    daily = budget / math.sqrt(TRADING_DAYS)
    c_l = kelly_fraction_for(L, delta)
    return VenueLimits(
        venue=venue, as_of=as_of, version=int(v["version"]),
        effective_from=str(v["effective_from"]), ruling=str(v.get("ruling", "")),
        capital_gbp=C, loss_limit=L, half_at=0.5 * L, quarter_at=0.75 * L,
        vol_budget_annual=round(budget, 6), vol_budget_daily=round(daily, 6),
        circuit_breaker_day=round(CIRCUIT_SIGMA * daily, 6),
        kelly_cap=round(min(KELLY_FRACTION, c_l), 6),
        kelly_from_l=round(c_l, 6), z_mdd=z, confidence_delta=delta,
        vol_horizon_years=h)


# ------------------------------------------------------------- the book ladder

#: R-F02-1 (self-resolved 2026-10-12, PROVISIONAL): the book ladder's FORM.
#: The ratified text is *"a hard stop at L; exposure halved at ½L and
#: quartered at ¾L"*; the break-test that earned the ratification ran
#: `m = min(1 - dd/L, tier2(dd/L))` with the stop at L
#: (scripts/mc_portfolio_risk_thresholds.py, `simulate`, mode "proposed").
#: Because 1 - f <= tier2(f) everywhere, that IS the continuous Grossman-Zhou
#: melt: equal to the ruled rungs AT ½L and ¾L, tighter between them.
#: "banded" (adopted) moves that melt only when its target is `BOOK_BAND`
#: away from the multiplier in force, and never above a ruled rung:
#: `scripts/mc_f02_wiring.py` F3 measured exposure changes falling from
#: ~249 to 5-8 a year at the SAME breach rate (0 in four worlds, 0.002 under
#: t(3) tails, as the melt) and equal or better growth; rungs-only breached
#: L in 0.7-4.7% of paths. "tested" is the unbanded melt; "rungs" the steps
#: alone (untested by the ratification, and measured worse).
BOOK_LADDER_FORM = "banded"
#: The hysteresis band: CHOSEN A PRIORI (E) with 0.05 beside it, both
#: measured, both counted (F3); 0.10 changed exposure least at no breach cost.
BOOK_BAND = 0.10


def book_tier(limits: VenueLimits, book_drawdown: Optional[float], *,
              es_used_fraction: float = 0.0,
              previous_multiplier: Optional[float] = None) -> dict:
    """The BOOK ladder for one venue, keyed to L (CL-172's ruling: the
    per-strategy rungs are retired, *"the book ladder from L = 30% ...
    protects capital"*). The rungs are `risk_switches.evaluate_risk_tier`'s,
    reused; under `BOOK_LADDER_FORM` "tested" the melt 1 - dd/L caps them.

    `book_drawdown=None` is an UNMEASURED book and reads as such — never as
    a book at its peak (`runtime/capital_state.py`'s own rule)."""
    from adaptive_apex.testing.risk_switches import evaluate_risk_tier
    if book_drawdown is None:
        return {"state": "UNMEASURED", "multiplier": None,
                "loss_limit": limits.loss_limit, "form": BOOK_LADDER_FORM,
                "why": "no venue equity observed: the book's drawdown is "
                       "unknown, which is not a book at its peak"}
    st = evaluate_risk_tier(book_drawdown=book_drawdown,
                            ruled_dd_limit=limits.loss_limit,
                            es_used_fraction=es_used_fraction)
    mult, why = st.multiplier, st.reason
    rung = st.multiplier
    if BOOK_LADDER_FORM in ("tested", "banded"):
        melt = max(0.0, 1.0 - max(0.0, book_drawdown) / limits.loss_limit)
        if melt < mult:
            mult = melt
            why = (f"drawdown at {book_drawdown / limits.loss_limit:.0%} of L: "
                   f"exposure melts to {melt:.3f} (Grossman-Zhou, under the "
                   f"rung's {rung}) — R-F02-1")
        if BOOK_LADDER_FORM == "banded" and previous_multiplier is not None                 and abs(mult - float(previous_multiplier)) < BOOK_BAND:
            held = min(float(previous_multiplier), rung)
            if book_drawdown >= limits.loss_limit:
                held = 0.0
            why = (f"target {mult:.3f} is within the {BOOK_BAND} band of the "
                   f"multiplier in force {float(previous_multiplier):.3f}: held "
                   f"at {held:.3f}, never above the rung {rung} — R-F02-1")
            mult = held
    elif BOOK_LADDER_FORM != "rungs":
        raise CapitalFrameworkMisuse(f"BOOK_LADDER_FORM={BOOK_LADDER_FORM!r}")
    return {"state": "MEASURED", "multiplier": round(mult, 6),
            "action": "derisk" if mult < 1.0 else "none",
            "stopped": book_drawdown >= limits.loss_limit,
            "channel": st.channel or "book_drawdown_vs_L", "why": why,
            "book_drawdown": round(book_drawdown, 6),
            "loss_limit": limits.loss_limit, "form": BOOK_LADDER_FORM}


def book_circuit_breaker(limits: VenueLimits, day_return: Optional[float], *,
                         review_recorded: bool) -> dict:
    """Tier 3 on the framework's daily budget: `evaluate_circuit_breaker`
    with the target daily vol L / z / sqrt(252), not a free parameter."""
    from adaptive_apex.testing.risk_switches import evaluate_circuit_breaker
    if day_return is None:
        return {"state": "UNMEASURED", "halt_new": None,
                "why": "no book day return observed"}
    st = evaluate_circuit_breaker(day_return=day_return,
                                  target_daily_vol=limits.vol_budget_daily,
                                  review_recorded=review_recorded)
    return {"state": "MEASURED", "halt_new": st.action == "halt_new",
            "why": st.reason, "day_return": day_return,
            "threshold_day": limits.circuit_breaker_day}


# ----------------------------------------------------- R-ECON-1, from its owner

def econ_rule() -> dict:
    """R-ECON-1 from its owner, `config/system.yaml` gates.economics, via
    `runtime/config_resolution.resolve_value` — never a second copy."""
    import yaml
    from adaptive_apex.runtime.config_resolution import resolve_value
    cfg = yaml.safe_load((REPO / "config" / "system.yaml")
                         .read_text(encoding="utf-8")) or {}
    return {"min_edge_to_cost": float(resolve_value(
                cfg, "gates.economics.min_edge_to_cost")),
            "haircut": float(resolve_value(
                cfg, "gates.economics.edge_realization_haircut")),
            "min_net_edge_bps": float(resolve_value(
                cfg, "gates.economics.min_net_edge_bps"))}


def economic(gross_bps: float, cost_bps: Optional[float], rule: Mapping) -> bool:
    """R-ECON-1 at a stated cost: haircut gross >= min_edge_to_cost x cost AND
    haircut net >= min_net_edge_bps. An unpriceable cost is not economic."""
    if cost_bps is None or cost_bps <= 0:
        return False
    h = rule["haircut"]
    return ((gross_bps / cost_bps) * h >= rule["min_edge_to_cost"]
            and (gross_bps - cost_bps) * h >= rule["min_net_edge_bps"])


# ----------------------------------------------------------- the sizing engine

@dataclass(frozen=True)
class Cell:
    """One strategy the book may hold. `cost_at(notional_gbp)` is the ALL-IN
    registry round trip at that size, or None where unpriceable."""
    key: str
    instrument: str
    gross_bps: float                  # gross capture per round trip
    vol_annual: float
    worst_day: float                  # worst one-day loss, a positive fraction
    cost_at: Callable[[float], Optional[float]]


def _erc(cov, iters: int = 2000):
    import numpy as np
    n = cov.shape[0]
    w = np.ones(n) / n
    for _ in range(iters):
        rc = w * (cov @ w)
        w = w * np.sqrt(rc.mean() / np.maximum(rc, 1e-18))
        w = w / w.sum()
    return w


def size_book(cells: Sequence[Cell], corr: Mapping, limits: VenueLimits, *,
              rule: Optional[Mapping] = None) -> dict:
    """The framework's sizing at full multiplier, for one venue's book.

    ERC on the correlation (`corr[(a, b)]`, instrument pairs, floored at 0),
    scaled to the volatility budget, clipped by the gap budget (sum w x worst
    day <= L) and by gross <= 1; strategies uneconomic AT THEIR DEPLOYED SIZE
    (R-ECON-1 on the all-in cost there) dropped one at a time — the furthest
    from economic first — and the rest re-solved to a fixed point. The
    ratified break-test's `proposed_weights`, minus its occupancy variant
    (not ratified).

    Returns {"weights": {key: w}, "notional_gbp": {key: w x C},
    "binding": ..., "dropped": [(key, why)], "cost_bps": {key: all-in}}."""
    import numpy as np
    rule = dict(rule or econ_rule())
    alive = [c for c in cells]
    dropped = []
    for c in list(alive):
        if not (c.vol_annual > 0 and c.worst_day > 0):
            alive.remove(c)
            dropped.append((c.key, "no measured volatility or worst day"))
    for _ in range(len(cells) + 1):
        if not alive:
            return {"weights": {c.key: 0.0 for c in cells},
                    "notional_gbp": {c.key: 0.0 for c in cells},
                    "binding": "nothing economic at its deployed size",
                    "dropped": dropped, "cost_bps": {}}
        vol = np.array([c.vol_annual for c in alive])
        R = np.array([[1.0 if a.instrument == b.instrument else
                       max(0.0, float(corr.get((a.instrument, b.instrument),
                                               corr.get((b.instrument, a.instrument), 1.0))))
                       for b in alive] for a in alive])
        cov = np.outer(vol, vol) * R
        b = _erc(cov)
        w = b * limits.vol_budget_annual / math.sqrt(float(b @ cov @ b))
        binding = "vol budget"
        g = np.array([c.worst_day for c in alive])
        if float((w * g).sum()) > limits.loss_limit:
            w = w * limits.loss_limit / float((w * g).sum())
            binding = "gap budget"
        if float(w.sum()) > 1.0:
            w = w / float(w.sum())
            binding = "gross <= 1 (no leverage)"
        costs = [c.cost_at(float(x) * limits.capital_gbp) for c, x in zip(alive, w)]
        ok = [economic(c.gross_bps, k, rule) for c, k in zip(alive, costs)]
        if all(ok):
            wmap = {c.key: 0.0 for c in cells}
            cmap = {}
            for c, x, k in zip(alive, w, costs):
                # rounded DOWN: a weight rounded up can breach the gap budget
                wmap[c.key] = math.floor(float(x) * 1e6) / 1e6
                cmap[c.key] = round(float(k), 4)
            return {"weights": wmap,
                    "notional_gbp": {k: round(x * limits.capital_gbp, 2)
                                     for k, x in wmap.items()},
                    "binding": binding, "dropped": dropped, "cost_bps": cmap}
        ratio = [(c.gross_bps / k if k else 0.0) for c, k in zip(alive, costs)]
        worst = min((i for i in range(len(alive)) if not ok[i]),
                    key=lambda i: ratio[i])
        dropped.append((alive[worst].key,
                        f"uneconomic at its deployed size (all-in "
                        f"{costs[worst]} bps vs gross {alive[worst].gross_bps} bps, "
                        "R-ECON-1)"))
        alive.pop(worst)
    return {"weights": {c.key: 0.0 for c in cells},
            "notional_gbp": {c.key: 0.0 for c in cells},
            "binding": "no fixed point", "dropped": dropped, "cost_bps": {}}


# ------------------------------------------------- instrument risk, from cache

def is_crypto(instrument: str) -> bool:
    """A 24/7 market: the estate's asset-class rule, consulted."""
    from adaptive_apex.testing.asset_access import asset_class_of
    return asset_class_of(instrument) == "crypto"


def _cache_path(instrument: str) -> pathlib.Path:
    # F57 / CL-1343, CL-1361 (R-CL1343-1, PROVISIONAL): the series the account
    # HOLDS, resolved by the declaration's one reader, so ISUS reads its trade
    # route (ISUS_LSE_daily.csv), never a file named after the registry key.
    from adaptive_apex.testing.t0_parity import held_series
    instrument = held_series(instrument)[0]
    stem = {"BTC-USD": "BTC-USD_CC", "XRP-USD": "XRP-USD_CC"}.get(
        instrument, instrument.replace("/", "-").replace(".", "_"))
    return CACHE / f"{stem}_daily.csv"


def _series(instrument: str, as_of: str) -> dict:
    """Cached closes up to `as_of`, invalid prints EXCLUDED by the estate's
    one rule (`config/outlier_policy.yaml`) — the ratified run's own
    cleaning."""
    return series_from_path(_cache_path(instrument), as_of)


def series_from_path(p: pathlib.Path, as_of: str) -> dict:
    """`_series` for a named cache file — the same cleaning, by path."""
    from adaptive_apex.research.outlier_policy import load_policy, scan_with_policy
    if not p.exists():
        return {}
    raw = []
    from adaptive_apex.runtime.durable_replace import open_shared  # CL-351: shares delete
    with open_shared(str(p), "utf-8") as fh:
        for row in csv.reader(fh):
            if not row or row[0] == "date":
                continue
            try:
                v = float(row[1])
            except (ValueError, IndexError):
                continue
            if v > 0 and row[0][:10] <= as_of:
                raw.append((row[0][:10], v))
    raw.sort()
    policy = load_policy(str(REPO))
    bad = set(scan_with_policy([v for _, v in raw], policy).indices)
    hw = int(policy["data_errors"]["rule"]["half_window"])
    kept = [(d, v) for i, (d, v) in enumerate(raw) if i not in bad]
    return dict(kept[hw:])   # the rule cannot judge an edge: skip it


def instrument_risk(instruments: Sequence[str], as_of: str) -> dict:
    """Per-instrument annual vol and worst day, and pairwise correlation as
    max(all-day, stress-day), over the trailing `RISK_WINDOW_DAYS` to
    `as_of`. Instruments without a cache are listed, never zero-filled.

    Under `RISK_JOIN_POLICY` "reader" (CL-416) the correlations are read on
    each PAIR's own trading days through the clock reader, a quarter the
    reader has not checked is held, a pair below `MIN_CORR_RETURNS` has no
    entry (and `size_book` reads it at 1.0), and the `join` key records every
    member's reading and every pair's n, held count and span."""
    import numpy as np
    lo = (date.fromisoformat(as_of) - timedelta(days=RISK_WINDOW_DAYS)).isoformat()
    ser, absent, seams = {}, [], {}
    for s in dict.fromkeys(instruments):
        d = {k: v for k, v in _series(s, as_of).items() if k >= lo}
        if len(d) < 60:
            absent.append(s)
            continue
        ks = sorted(d)
        seam = [ks[i] for i in range(1, len(ks))
                if not (1.0 / SEAM_RATIO < d[ks[i]] / d[ks[i - 1]] < SEAM_RATIO)]
        if seam:
            seams[s] = seam[:5]
        else:
            ser[s] = d
    if RISK_JOIN_POLICY not in RISK_JOIN_POLICIES:
        raise CapitalFrameworkMisuse(f"RISK_JOIN_POLICY {RISK_JOIN_POLICY!r} is not "
                                     f"one of {RISK_JOIN_POLICIES}")
    out = {"vol_annual": {}, "vol_bar": {}, "worst_day": {}, "corr": {},
           "absent": absent, "seam_refused": seams, "window": [lo, as_of]}
    for s, d in ser.items():
        ds = sorted(d)
        r = np.array([d[ds[i]] / d[ds[i - 1]] - 1.0 for i in range(1, len(ds))])
        # annual vol on WEEKDAY returns x sqrt(252), as the ratified run's
        # aligned book did; the per-bar vol the SESOI reads keeps every bar a
        # 24/7 market prints (scripts/mc_cl65_sesoi_v2.vol_bar's rule).
        wd = [k for k in ds if date.fromisoformat(k).weekday() < 5]
        rw = np.array([d[wd[i]] / d[wd[i - 1]] - 1.0 for i in range(1, len(wd))])
        out["vol_annual"][s] = round(float(rw.std() * math.sqrt(TRADING_DAYS)), 6)
        out["vol_bar"][s] = round(float((r if is_crypto(s) else rw).std()), 6)
        out["worst_day"][s] = round(float(-r.min()), 6)
    # Per-member vol and worst day stay on the member's own rows: a relabel of
    # dates cannot move a one-series statistic, and holding a member's
    # unchecked quarters there would drop every member without a 1h file from
    # the book (R-CL416-2, self-resolved, research/R-CL416-clock-joins.md).
    if RISK_JOIN_POLICY == "reader":
        corr, join = _corr_reader(ser)
        out["corr"] = corr
        out["join"] = join
        return out
    names = sorted(ser)
    if len(names) >= 2:
        common = sorted(set.intersection(*[set(ser[s]) for s in names]))
        common = [k for k in common if date.fromisoformat(k).weekday() < 5]
        if len(common) >= 60:
            px = np.array([[ser[s][k] for s in names] for k in common])
            r = px[1:] / px[:-1] - 1.0
            ew = r.mean(axis=1)
            st = r[ew <= np.quantile(ew, STRESS_FRACTION)]
            c_all, c_st = np.corrcoef(r.T), np.corrcoef(st.T)
            for i, a in enumerate(names):
                for j, b in enumerate(names):
                    if i != j:
                        out["corr"][(a, b)] = round(float(max(c_all[i][j], c_st[i][j])), 6)
    return out


# ------------------------------------- CL-416: the pair join, through the reader

def clock_symbol(instrument: str) -> str:
    """The vendor symbol CL-410's reader keys a member's files by, derived from
    the cache stem `_cache_path` reads (BTC-USD -> BTC-USD.CC, AMD.US ->
    AMD.US), so the reader reads the same daily file this module does."""
    stem = _cache_path(instrument).name[:-len("_daily.csv")]
    head, _, suf = stem.rpartition("_")
    return f"{head}.{suf}" if head else stem


def _member_join(instrument: str, d: Mapping[str, float]) -> dict:
    """One member's returns on its own rows, put on trading days by the clock
    reader: {"returns": {day: r}, "held": [stamp, ...] sorted, "record": ...}.
    A reader that cannot read the member holds EVERY date, named — never the
    stamps (addendum 967)."""
    from adaptive_apex.series import series_clock as sc
    rows = sorted(d.items())
    rets = [(k1, c1 / c0 - 1.0) for (_, c0), (k1, c1) in zip(rows, rows[1:]) if c0 > 0]
    try:
        reading = sc.reading_for(clock_symbol(instrument), cache_dir=CACHE,
                                 daily_path=_cache_path(instrument))
    except Exception as exc:          # named, never silent (R4 (b))
        return {"returns": {}, "held": sorted(k for k, _ in rets),
                "record": {"error": f"{type(exc).__name__}: {exc}"[:200]}}
    if PLANT == "closes":
        ac = sc.align(rows, reading, kind="close").pairs
        rr = {k1: c1 / c0 - 1.0 for (_, c0), (k1, c1) in zip(ac, ac[1:]) if c0 > 0}
        return {"returns": rr, "held": [], "record": {"tally": reading.tally()}}
    al = sc.align(rets, reading, kind="return")
    out = dict(al.pairs)
    held = sorted(k for k, _ in al.held)
    if PLANT == "stamp_unchecked":
        raw = dict(rets)
        for k, why in al.held:
            if why != sc.COLLISION:
                out.setdefault(k, raw[k])
        held = []
    return {"returns": out, "held": held,
            "record": {"tally": reading.tally(), "moved": al.moved,
                       "held": len(al.held), "held_by_reason": al.record()["held_by_reason"],
                       "close_rule": reading.source.get("close_rule")}}


def _compounder(returns: Mapping[str, float]):
    """(sorted days, position, cumulative growth) so a member's return over
    (p, k] for two of its own days is one division."""
    days = sorted(returns)
    pos = {k: i for i, k in enumerate(days)}
    cum, g = [], 1.0
    for k in days:
        g *= 1.0 + returns[k]
        cum.append(g)
    return days, pos, cum


def _held_between(held: Sequence[str], p: str, k: str) -> bool:
    import bisect
    return bisect.bisect_right(held, p) < bisect.bisect_right(held, k)


def pair_returns(a: dict, b: dict, *, dates: Optional[Sequence[str]] = None):
    """A PAIR's returns on its own common weekday dates: at each common date k
    after the first, each member's aligned returns compounded over (previous
    common date, k]; a k whose interval holds a held stamp of either member is
    HELD (the chain is broken there). Returns ([(k, ra, rb)], held count).
    `dates` overrides the common set (the gate's all-member plant only)."""
    common = sorted(k for k in set(a["returns"]) & set(b["returns"])
                    if date.fromisoformat(k).weekday() < 5)
    if dates is not None:
        common = sorted(dates)
    _, pa, ca = _compounder(a["returns"])
    _, pb, cb = _compounder(b["returns"])
    rows, held = [], 0
    for p, k in zip(common, common[1:]):
        if (_held_between(a["held"], p, k) or _held_between(b["held"], p, k)):
            held += 1
            continue
        rows.append((k, ca[pa[k]] / ca[pa[p]] - 1.0, cb[pb[k]] / cb[pb[p]] - 1.0))
    return rows, held


def book_stress_days(members: Mapping[str, dict]) -> set:
    """BOOK stress days (R-CL416-1): the weekday dates on which the mean of the
    members' aligned weekday returns present that day (at least two) is at or
    below its `STRESS_FRACTION` quantile. Each member's weekday return is its
    aligned returns compounded since its previous weekday day, held where the
    interval holds a held stamp. The all-member intersection's 'equal-weight
    book day', read without the intersection the ruling refuses."""
    import numpy as np
    per_day: dict = {}
    for m in members.values():
        days, pos, cum = _compounder(m["returns"])
        wd = [k for k in days if date.fromisoformat(k).weekday() < 5]
        for p, k in zip(wd, wd[1:]):
            if _held_between(m["held"], p, k):
                continue
            per_day.setdefault(k, []).append(cum[pos[k]] / cum[pos[p]] - 1.0)
    ew = {k: sum(v) / len(v) for k, v in per_day.items() if len(v) >= 2}
    if not ew:
        return set()
    thr = float(np.quantile(np.array(list(ew.values())), STRESS_FRACTION))
    return {k for k, v in ew.items() if v <= thr}


def pair_correlation(rows, stress: set) -> Optional[float]:
    """max(all-day, stress-day) correlation of one pair's rows, the module's
    ratified estimator; None below `MIN_CORR_RETURNS`. A stress subset too
    small to read (fewer than three rows) leaves the all-day figure."""
    import numpy as np
    if len(rows) < MIN_CORR_RETURNS:
        return None
    x = np.array([[ra, rb] for _, ra, rb in rows])
    c_all = float(np.corrcoef(x.T)[0][1])
    st = np.array([[ra, rb] for k, ra, rb in rows if k in stress])
    c_st = float(np.corrcoef(st.T)[0][1]) if len(st) >= 3 else float("nan")
    v = c_all if not math.isfinite(c_st) else max(c_all, c_st)
    return round(v, 6) if math.isfinite(v) else None


def _corr_reader(ser: Mapping[str, dict], *, detail: bool = False):
    """CL-416's correlations: every member through the clock reader, every
    pair on its own common dates. Returns (corr, join record[, detail])."""
    names = sorted(ser)
    members = {s: _member_join(s, ser[s]) for s in names}
    stress = book_stress_days(members)
    allmember = None
    if PLANT == "allmember" and names:
        allmember = sorted(set.intersection(*[set(members[s]["returns"]) for s in names]))
    corr, pairs, unmeasured, rows_of = {}, {}, [], {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            rows, held = pair_returns(members[a], members[b], dates=allmember)
            v = pair_correlation(rows, stress)
            pairs[f"{a}|{b}"] = {"n": len(rows), "held": held,
                                 "stress_n": sum(1 for k, _, _ in rows if k in stress),
                                 "first": rows[0][0] if rows else None,
                                 "last": rows[-1][0] if rows else None}
            if detail:
                rows_of[(a, b)] = rows
            if v is None:
                unmeasured.append(f"{a}|{b}")
                continue
            corr[(a, b)] = corr[(b, a)] = v
    join = {"policy": "reader", "basis": "CL-416, ledger addendum 967",
            "members": {s: m["record"] for s, m in members.items()},
            "pairs": pairs, "unmeasured_pairs": unmeasured,
            "stress_days": len(stress), "min_returns": MIN_CORR_RETURNS}
    if detail:
        return corr, join, {"members": members, "stress": stress, "rows": rows_of}
    return corr, join
