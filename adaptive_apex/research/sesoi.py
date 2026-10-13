"""The SESOI — the smallest edge worth finding, per strategy. A LABEL, never a pass mark.

THE GAP THIS CLOSES (F02, CL-65 decision 2; 2026-10-12)
--------------------------------------------------------
Ratified by Hussain 2026-10-09 (MILESTONE_LEDGER.md addendum 665, *"ratified."*):

    "The smallest edge worth finding is the smallest edge R-ECON-1 would fund
    at the size our risk framework actually gives that strategy. It is worked
    out per strategy from things that are not its own results: the cost
    book's all-in price at that size, the instrument's volatility, and how
    often and how long that kind of strategy trades. It labels a test as
    confirmatory or exploratory and plans how much evidence we need. It is
    never a pass mark. It is re-worked when capital, L, the cost book or
    R-ECON-1 changes."

Measured 2026-10-12, before this module: the formula lived only in
`scripts/mc_cl65_sesoi_v2.py` (*"read by nothing"*), and §18's
`detection_power` — whose missing input `governance/hypothesis_registry.py`
names as *"the registered effect size"* — had no producer, so *"every result
carries confirmatory weight by omission"*. The SESOI IS that registered
effect size; this module supplies it and the power at it.

THE FORMULA, AS RATIFIED
------------------------
    SESOI = net_bar(c) x sqrt(N) / (sigma_bar x sqrt(h))      (annualised net Sharpe)
    net_bar(c) = max(4c, c + 50 bps) - c

c is the ALL-IN registry round trip (`testing/cost_dial.resolve_cost_dial`'s
`at_notional["total_round_trip_bps"]`) at the framework's RISK-ONLY size for
the strategy (`testing/capital_framework.size_book` with R-ECON-1 unable to
drop it — so the size never depends on the strategy's own results, which is
what "not its own results" requires); N and h are the FAMILY's measured trade
rate a year and holding period in bars (the CL-41 family profiles, a dated
artifact named on every record); sigma_bar is the instrument's own per-bar
volatility. 4 and 50 are R-ECON-1 read from its owner (`min_edge_to_cost /
haircut` and `min_net_edge_bps / haircut`), never restated here.

THE LABEL — two fields, then §18's merge of them (R-F02-4, self-resolved)
-------------------------------------------------------------------------
The methodology literature (Wagenmakers et al. 2012; Nosek et al. 2018;
de Groot 1956 — grade A, research/R-F02-gates-wiring.md) defines a test as
confirmatory by PRE-SPECIFICATION alone; power is a separate property. §18
merges them: *"Where detection_power is below 0.80 the hypothesis may be
registered only as exploratory ... and cannot be reclassified as confirmatory
after the result is observed."* So every record carries BOTH:

* `pre_registered` — was the test fixed before its data was observed? A
  creation holdout already read is not; a forward block judged by a gate
  whose thresholds were in force before the block began is;
* `power_at_sesoi` — one-sided, at alpha 0.05 Bonferroni-divided by the
  number of hypotheses tested together (Harvey, Liu & Zhu 2016: the hurdle
  rises with the count; a count the caller cannot state is recorded as 1 and
  SAID to under-state);

and §18's label is CONFIRMATORY only when both hold. Existing strategies are
labelled too: a demotion to EXPLORATORY in the open is not HARKing (Kerr
1998's concern is the reverse), and a strategy can earn CONFIRMATORY only on a
block registered before it is observed.

WHAT IT IS NOT
--------------
It gates nothing. It is NOT read by KC2, CL-140(b)'s retry block or T-R14,
which keeps its own break-even (addendum 665). **Name collision, recorded:**
`research/forward_edge_check.sesoi_per_bar` is T-R14's BREAK-EVEN threshold
and is used there to retire; it is a different quantity under the same word.
*Resolved 2026-10-13 (F68 / CL-210): it is named `breakeven_per_bar`, its
record key `breakeven`, its verdict text "break-even"; "SESOI" in this estate
now means this module's label only.*

**Owner contradiction, recorded and NOT resolved here (R4 clause (a)):** §18
also says an exploratory result *"cannot promote an edge through section
19"*; the ruling says the SESOI label is *"never a pass mark"*. Read
together, every single-instrument strategy is exploratory at the SESOI
(59 to 2,093 holdout years needed, addendum 665), so wiring §18's clause would
close promotion for the whole book. That is an architecture question (§51's
route), not a build; nothing here reads the label.
"""
from __future__ import annotations

import hashlib
import json
import math
import pathlib
from statistics import NormalDist
from typing import Mapping, Optional

REPO = pathlib.Path(__file__).resolve().parents[2]
#: The family profiles the ratified derivation used (N = tpb_med x bars a
#: year, h = hold_med), derived from data by scripts/mc_cl41_required_depth.py.
PROFILES = REPO / "artifacts" / "cl41_required_depth_2026-10-09" / "result.json"

#: §18's bar, the section's own number (research/detectability.POWER_BAR).
POWER_BAR = 0.80
#: One-sided alpha — the estate's ruled 95% (T-R3's 0.05), reused.
ALPHA = 0.05

CONFIRMATORY, EXPLORATORY, UNMEASURED = "CONFIRMATORY", "EXPLORATORY", "UNMEASURED"


class SesoiMisuse(ValueError):
    pass


def net_bar_bps(c_bps: float, rule: Mapping) -> float:
    """Per-trade NET bps at which R-ECON-1 flips at round-trip cost c."""
    h = rule["haircut"]
    return max(rule["min_edge_to_cost"] / h * c_bps,
               c_bps + rule["min_net_edge_bps"] / h) - c_bps


def sesoi_annual(c_bps: float, trades_per_year: float, hold_bars: float,
                 sigma_bar: float, rule: Mapping, *,
                 floor: bool = True) -> float:
    """The ratified formula. `floor=False` is the 4x-only SENSITIVITY (no
    min_net_edge_bps), carried beside the ruled figure, never in its place."""
    if trades_per_year <= 0 or hold_bars <= 0 or sigma_bar <= 0:
        raise SesoiMisuse("N, h and sigma_bar must be positive")
    nb = (net_bar_bps(c_bps, rule) if floor else
          (rule["min_edge_to_cost"] / rule["haircut"] - 1.0) * c_bps)
    return nb / 1e4 * math.sqrt(trades_per_year) / (sigma_bar * math.sqrt(hold_bars))


def _profiles(path=None) -> tuple:
    p = pathlib.Path(path or PROFILES)
    raw = p.read_bytes()
    prof = json.loads(raw.decode("utf-8"))["family_profiles"]
    return prof, f"{p.relative_to(REPO).as_posix() if p.is_relative_to(REPO) else p}" \
                 f"@sha1:{hashlib.sha1(raw).hexdigest()[:12]}"


def family_profile(family: str, bars_per_year: int, *, path=None) -> Optional[dict]:
    """N (trades a year) and h (bars held) for a family on daily bars, or
    None when the profile does not exist — never a neighbour's. h is capped so
    N x h <= one year, as the ratified derivation did."""
    prof, src = _profiles(path)
    f = prof.get(f"{family}@1d")
    if not f or not f.get("tpb_med"):
        return None
    N = float(f["tpb_med"]) * bars_per_year
    h = float(f["hold_med"])
    if N * h > bars_per_year:
        h = bars_per_year / N
    return {"N": N, "h": h, "source": src, "n_profiled": f.get("n")}


def power_at(effect_annual: float, years: float, hypotheses: int = 1) -> float:
    """One-sided power to detect an annualised Sharpe `effect_annual` over
    `years`, at alpha / hypotheses (Bonferroni)."""
    if years <= 0:
        return 0.0
    z = NormalDist().inv_cdf(1.0 - ALPHA / max(1, int(hypotheses)))
    return NormalDist().cdf(effect_annual * math.sqrt(years) - z)


def years_for_power(effect_annual: float, hypotheses: int = 1,
                    power: float = POWER_BAR) -> float:
    """The evidence span the label PLANS: years for `power` at the SESOI."""
    if effect_annual <= 0:
        return math.inf
    nd = NormalDist()
    z = nd.inv_cdf(1.0 - ALPHA / max(1, int(hypotheses))) + nd.inv_cdf(power)
    return (z / effect_annual) ** 2


def label(pre_registered: bool, power: Optional[float]) -> str:
    if power is None:
        return UNMEASURED
    return CONFIRMATORY if (pre_registered and power >= POWER_BAR) else EXPLORATORY


def sesoi_record(*, family: str, instrument: str, c_all_in_bps: Optional[float],
                 deployed_gbp: Optional[float], sigma_bar: Optional[float],
                 bars_per_year: int, planned_years: Optional[float],
                 pre_registered: bool, hypotheses: Optional[int],
                 rule: Mapping, profiles_path=None) -> dict:
    """One strategy's SESOI label record. Every UNMEASURED reading names
    what is missing; nothing defaults to a value."""
    out = {"family": family, "instrument": instrument, "gates": False,
           "deployed_gbp": deployed_gbp, "c_all_in_rt_bps": c_all_in_bps,
           "pre_registered": pre_registered, "planned_years": planned_years,
           "hypotheses": hypotheses,
           "hypotheses_basis": ("stated by the caller" if hypotheses else
                                "NOT STATED: power computed at k=1, which "
                                "UNDER-STATES the hurdle"),
           "rule": dict(rule)}
    missing = [n for n, v in (("an all-in cost at the deployed size", c_all_in_bps),
                              ("a deployed size", deployed_gbp),
                              ("the instrument's bar volatility", sigma_bar))
               if v is None or (isinstance(v, (int, float)) and v <= 0)]
    fp = family_profile(family, bars_per_year, path=profiles_path)
    if fp is None:
        missing.append(f"a measured trade profile for family {family!r}")
    if missing:
        out.update({"label": UNMEASURED, "why": "no SESOI without " + "; ".join(missing)})
        return out
    k = int(hypotheses or 1)
    s = sesoi_annual(c_all_in_bps, fp["N"], fp["h"], sigma_bar, rule)
    s4 = sesoi_annual(c_all_in_bps, fp["N"], fp["h"], sigma_bar, rule, floor=False)
    pw = power_at(s, planned_years, k) if planned_years is not None else None
    out.update({
        "sesoi_annual_sharpe": round(s, 4),
        "sesoi_4x_only_sensitivity": round(s4, 4),
        "net_bar_bps": round(net_bar_bps(c_all_in_bps, rule), 4),
        "N": round(fp["N"], 4), "h": round(fp["h"], 4),
        "profile_source": fp["source"],
        "power_at_sesoi": None if pw is None else round(pw, 4),
        "years_for_80pct_power": round(years_for_power(s, k), 2),
        "label": label(pre_registered, pw),
        "why": ("a LABEL and an evidence plan (addendum 665); read by no gate"),
    })
    return out
