"""The HOLD ROUTE — a premium the sweep finds, nominated as a buy-and-hold
candidate and judged by the hold route's own doors (CL-74).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Fault CL-74: *"Creation has no
hold/premium route — a premium its sweep finds is refused by KC1 on every
timing family (correctly: no timing rule beats holding a premium) and is never
nominated as a buy-and-hold candidate; the hold route exists in the library
and is fed by hand."* What the estate does in its absence: the sweep's KC1
(`scripts/loop_background.py` `judge_survivor`, on the DEVELOPMENT window,
`series[:dev_end_i]`) refuses every timing rule on an instrument whose hold
carries a premium, and the finding is discarded. The only hold judge is a
one-shot (`legacy/one_shot_scripts/loop_bh_batch.py`, BATCH-006, five
hand-listed instruments, 2026-08-28) — the row's own pointer to
`run_specifications.py` is stale; that code moved to `legacy/` and no module
owned it. Addendum 454: 12/12 planted DRIFT cells refused by KC1; 459: both
premium buckets 0/24 as cells, passing as baskets at PSR 0.98.

THE RULINGS IT STANDS ON
========================
* 2026-08-28 (BATCH-006's own docstring quotes it): *"if it doesn't prove to
  be better than buying and holding, we test the buy-and-hold strategy for
  this idea and be open to pursuing buying and holding an asset as a
  strategy"*.
* Addendum 533 R4, Hussain 2026-10-03, *"taking your recommendation on
  all"*: the hold/premium route (CL-74) and the bucket verdict (CL-75) OPEN.
  `creation_route.admit` is asked on every nomination; the route is a FIELD of
  the KC4 row (`Trial.route`).

THE NOMINATOR (rule R-D, MC-2)
==============================
`nominate_hold(dev)`: the hold screen CL-76 measured on every cell (addendum
464: 44% power / 6% false, 2.3 judge calls per true edge) — PSR >= 0.95 at 0
on the DEVELOPMENT window only (`screen_core.hold_screen_psr`, called). The
holdout is never read to nominate: a nominator that reads it is the
`holdout-nominate` plant, which the gate must see. Which arm is live
(`NOMINATOR`) is decided by the pre-registered rule R-D: plain PSR (N1), PSR
plus the KC1 proxy (N2), or PSR on Lo (2002)'s autocorrelation-adjusted
sample (N1-LO).

WHAT MAY BE NOMINATED — R-F15-2 (self-resolved, PROVISIONAL)
=============================================================
A hold earns a PREMIUM only where holding is compensated: equities (the
equity premium; Israel & Moskowitz 2013, A) and crypto (the crypto market
factor; Liu, Tsyvinski & Wu 2022, A). A spot fx "hold" earns the currency's
drift, and the premium a currency pays for holding is CARRY, which the spot
series does not contain and which addendum 533 R1 put OUT OF MANDATE by name.
So `HOLD_ASSET_CLASSES` admits equity and crypto and REFUSES fx by name with
that reason. Reverting is one constant.

ONE NOMINATION PER INSTRUMENT, EVER
===================================
The trial id is `HOLD-<instrument>-<bar>`; the registry refuses a second
registration of an id, so a re-nomination on newer data cannot happen: it
would be a second look at an overlapping holdout, which is the re-entry
route, SHUT by 533 R4.

THE DOORS (BATCH-006's adapted doors, ported — not re-derived)
==============================================================
Real: MinTRL, drawdown envelope, cost, g2 deflated score, g3, g4.
Vacuous WITH THE REASON (BATCH-006's words): plateau (zero parameters),
regime lag (no label consumed), KC1/KC3 (the candidate IS the comparator),
KC2 (1.0 >= 0.50, real arithmetic). The SPA against the instrument's swept
timing pool is not run here — it needs the sweep's pool; recorded as absent.

DETERMINISM: dates and seeds threaded; no clock, no global RNG.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Optional, Sequence, Tuple

import numpy as np

from adaptive_apex.research import creation_route

VERSION = "hold-route-1"              # 2026-10-26, F15 (CL-74)

#: R1 — the hold screen's bar: PSR >= 0.95 at 0, CL-76's measured hold screen
#: (addendum 464) and the hold route's door (459 / 461).
NOMINATE_PSR = 0.95
N1 = "psr-dev"
N2 = "psr-dev-and-kc1"
N1_LO = "psr-dev-lo"
NOMINATORS = (N1, N2, N1_LO)
#: Set by MC-2's rule R-D under pre-registration amendment 3 (run 3, 1,200
#: reps): N1 passes R-D on both fixed seeds; N1-LO replaced it on seed 7 and
#: not on seed 20261026, and a split resolves to the DEFAULT arm. Lo (2002)'s
#: serial-correlation bias is real in theory; at lag-1 autocorrelation 0.2 the
#: two arms' null passes did not differ significantly (a stated LIMIT). Run 1's
#: N1-LO (10 against 11 of 720) is superseded.
NOMINATOR = N1

EQUITY, CRYPTO, FX = "equity", "crypto", "fx"
#: R-F15-2 (self-resolved, provisional — see the module docstring).
HOLD_ASSET_CLASSES = frozenset({EQUITY, CRYPTO})
REFUSED_CLASS_REASON = {
    FX: ("a spot fx hold earns drift, not a premium: the premium a currency "
         "pays for holding is carry, which the spot series does not carry and "
         "addendum 533 R1 declared out of mandate"),
}

FAMILY = "buy_and_hold"


class HoldRouteMisuse(Exception):
    pass


@dataclass(frozen=True)
class HoldNomination:
    trial_id: str
    instrument: str
    bar_size: str
    route: str
    nominator: str
    dev_psr: float
    members: Tuple[str, ...]
    basis: str


def _moments(x: np.ndarray) -> Tuple[float, float]:
    sd = float(x.std())
    if sd == 0:
        return 0.0, 3.0
    z = (x - x.mean()) / sd
    return float((z ** 3).mean()), float((z ** 4).mean())


def psr_lo(dev: Sequence[float]) -> float:
    """PSR at 0 on Lo (2002)'s effective sample n (1 - rho1) / (1 + rho1)."""
    from adaptive_apex.research.deflated_sharpe import probabilistic_sharpe
    x = np.asarray(dev, dtype=float)
    rho1 = float(np.corrcoef(x[:-1], x[1:])[0, 1]) if len(x) > 2 else 0.0
    n_eff = min(len(x), max(10, int(len(x) * (1 - rho1) / (1 + rho1))))
    sd = float(x.std(ddof=1))
    sk, ku = _moments(x)
    return float(probabilistic_sharpe(sharpe=float(x.mean()) / sd if sd > 0 else 0.0,
                                      threshold=0.0, observations=n_eff,
                                      skewness=sk, kurtosis=ku))


def nominate_hold(dev: Sequence[float], *, nominator: str = None,
                  timing_dev_sharpe: Optional[float] = None) -> Tuple[bool, float, str]:
    """(nominate?, psr, basis) from the DEVELOPMENT window's hold returns only.

    N2 needs `timing_dev_sharpe` — the best timing rule's dev Sharpe on the
    same instrument (the sweep's own comparator); without it N2 refuses."""
    from adaptive_apex.research.screen_core import ScreenRefused, hold_screen_psr
    arm = nominator or NOMINATOR
    if arm not in NOMINATORS:
        raise HoldRouteMisuse(f"nominator {arm!r} is not one of {NOMINATORS}")
    x = np.asarray(dev, dtype=float)
    try:
        psr = psr_lo(x) if arm == N1_LO else hold_screen_psr(x)
    except ScreenRefused as exc:
        return False, float("nan"), f"hold screen refused: {exc}"
    ok = psr >= NOMINATE_PSR
    basis = f"{arm}: dev PSR(0) {psr:.3f} vs {NOMINATE_PSR}"
    if ok and arm == N2:
        if timing_dev_sharpe is None:
            raise HoldRouteMisuse("N2 reads the sweep's timing comparator; none supplied")
        sd = float(x.std(ddof=1))
        hold_sr = float(x.mean()) / sd if sd > 0 else 0.0
        ok = hold_sr > timing_dev_sharpe
        basis += f"; hold dev SR {hold_sr:.4f} vs timing {timing_dev_sharpe:.4f}"
    return bool(ok), float(psr), basis


def admissible_class(asset_class: str) -> Tuple[bool, str]:
    if asset_class in HOLD_ASSET_CLASSES:
        return True, ""
    return False, REFUSED_CLASS_REASON.get(
        asset_class, f"asset class {asset_class!r} carries no documented holding premium")


def gross_hold_returns(series: Sequence[Tuple[str, float]]) -> list:
    """[(date, log return)] of buying at the first bar and holding to the
    last, with NO fee charged: the gross form `hold_returns` charges.

    CL-829 (F176): a caller that needs the gross path (CL-765's basket member,
    whose own N/B fee is charged separately) reads this, never `hold_returns`
    with a zero rate written in, which is a cost rate outside the registry
    (R-002's mechanism; the cost conformance scan)."""
    if len(series) < 3:
        raise HoldRouteMisuse("a hold needs at least three prices")
    return [(series[i][0], math.log(series[i][1] / series[i - 1][1]))
            for i in range(1, len(series))]


def hold_returns(series: Sequence[Tuple[str, float]], *, round_trip_cost: float
                 ) -> list:
    """[(date, log return)] of buying at the first bar and holding to the last,
    one round trip charged half at each end (BATCH-006's convention)."""
    out = gross_hold_returns(series)
    d0, r0 = out[0]
    dn, rn = out[-1]
    out[0] = (d0, r0 - round_trip_cost / 2)
    out[-1] = (dn, rn - round_trip_cost / 2)
    return out


def trial_id(instrument: str, bar_size: str) -> str:
    return f"HOLD-{instrument}-{bar_size}"


def basket_trial_id(bucket: str, cut_version: str, members: Sequence[str],
                    bar_size: str) -> str:
    import hashlib
    h = hashlib.sha1("|".join(sorted(members)).encode()).hexdigest()[:10]
    return f"HOLD-BASKET-{bucket}-{cut_version}-{h}-{bar_size}"


def register_nomination(pool_path, *, instrument: str, bar_size: str,
                        on: str, route: str, dev_psr: float, basis: str,
                        members: Sequence[str] = (),
                        bucket: Optional[str] = None,
                        cut_version: Optional[str] = None,
                        regime_label: Optional[str] = None) -> Optional[HoldNomination]:
    """Register the hold candidate's ONE trial, before any holdout statistic.

    Returns None if the id is already in the pool (one nomination per
    instrument / basket, ever — a second is the SHUT re-entry route)."""
    from adaptive_apex.research.trial_registry import (Trial, TrialType, read,
                                                       register)
    creation_route.admit(route)
    if route not in (creation_route.HOLD_PREMIUM, creation_route.BUCKET_VERDICT):
        raise HoldRouteMisuse(f"route {route!r} does not nominate holds")
    tid = (basket_trial_id(bucket, cut_version, members, bar_size)
           if members and len(members) > 1 else trial_id(instrument, bar_size))
    if any(t.trial_id == tid for t in read(pool_path)):
        return None
    register(pool_path, Trial(
        trial_id=tid, date=on, trial_type=TrialType.EPISODE, strategy_id=tid,
        family=FAMILY, instrument_bar_size=f"{instrument} {bar_size}",
        regime_label=regime_label, route=route,
        basis=(f"hold candidate ({VERSION}) by route {route}: buy at the first "
               f"bar, hold to the end, full notional, no exit, no parameters; "
               f"nominated on the DEVELOPMENT window ({basis}); registered "
               "before any holdout statistic was computed"
               + (f"; equal-weight basket of {len(members)} member(s) of "
                  f"{bucket} ({cut_version})" if members and len(members) > 1 else ""))))
    return HoldNomination(trial_id=tid, instrument=instrument, bar_size=bar_size,
                          route=route, nominator=NOMINATOR, dev_psr=dev_psr,
                          members=tuple(members), basis=basis)


# ------------------------------------------------------------- the doors

def _door_values(g1) -> dict:
    """F50 / CL-1362: `g1_door_values` and `g1_retired_door_values` for a hold
    pass, in `robustness_gate.door_records`' one shape."""
    from adaptive_apex.research.robustness_gate import door_records
    return {"g1_door_values": door_records(g1.doors),
            "g1_retired_door_values": door_records(getattr(g1, "retired_doors", ()) or ())}


def _hold_f28(g1) -> dict:
    """F50 / CL-1362: the F28 profile of a hold. Its bad-luck dial is the
    drawdown door's resampled p95 (`creation_feedback.f28_block`'s reading).
    The other dials are NOT defined for a hold and are recorded None with the
    reason, never a vacuous number: one trade (no per-trip capture or delay),
    zero parameters, no regime label consumed (the lag door's threshold is the
    hold's whole length, a vacuity, not a dial)."""
    from adaptive_apex.research.creation_feedback import f28_block
    f28 = f28_block(capture_per_trip_bps=None,
                    g1_doors=tuple(g1.doors) + tuple(getattr(g1, "retired_doors", ()) or ()))
    f28["regime_lag_dial_bars"] = None
    f28["basis"] = dict(f28["basis"],
                        cost="not defined for a hold: one trade held throughout",
                        delay="not defined for a hold: one trade held throughout",
                        parameter="not defined for a hold: zero parameters",
                        regime_lag="not defined for a hold: no regime label is consumed")
    f28["route"] = "hold-premium (F50 / CL-1362)"
    return f28


def judge_hold(dev: Sequence[float], held: Sequence[float], *,
               effective_trials: int, trial_sr_variance: float,
               held_map: Optional[Dict[str, float]] = None,
               held_book: Sequence[tuple] = (), seed: int,
               round_trip_cost: float, g4_clocks: tuple = (None, None)) -> dict:
    """BATCH-006's adapted doors on one hold candidate. Returns a row-shaped
    dict: g1 state and doors, g2, g3, g4, the judgement and `final_pass`.

    `round_trip_cost` is REQUIRED, with no default: the caller passes the charge
    the cost route resolved for the instrument (a default would be a silent
    zero, and a cost rate written outside the registry - R-002).

    `effective_trials` and `trial_sr_variance` are the caller's pool count —
    the whole programme's since F17 / CL-07 (`pool_deflation`), every hold
    screen among it (Bailey & Lopez de Prado 2014; Harvey, Liu & Zhu 2016)."""
    from adaptive_apex.research.creation_score import compute
    from adaptive_apex.research.deflated_sharpe import minimum_track_record_length
    from adaptive_apex.research.drawdown_limit import calculate
    from adaptive_apex.research.judge import (G5Annotation, g3_persisted_fields,
                                              g3_predicted_retention,
                                              g4_correlation_to_book,
                                              g4_persisted_fields, judge)
    from adaptive_apex.research.monte_carlo import path_risk
    from adaptive_apex.research.robustness_gate import assemble

    dev = np.asarray(dev, dtype=float)
    held = np.asarray(held, dtype=float)
    if len(dev) < 30 or len(held) < 30:
        raise HoldRouteMisuse("a hold is judged on at least 30 dev and 30 held bars")
    sdh = float(held.std(ddof=1))
    sr_h = float(held.mean()) / sdh if sdh > 0 else 0.0
    sk, ku = _moments(held)
    if sr_h <= 0:
        mintrl, mintrl_reason = float("inf"), "holdout Sharpe <= 0: FAILED, not unevaluable"
    else:
        mintrl, mintrl_reason = minimum_track_record_length(
            sharpe=sr_h, threshold=0.0, skewness=sk, kurtosis=ku), ""
    p95 = dd_limit = None
    dd_reason = ""
    try:
        p95 = path_risk(list(dev), seed=seed).maxdd_p95
        dd_limit = calculate(list(dev), bootstrap_p95=p95).binding_loss
    except Exception as exc:   # an owner's refusal is a door reason, never a crash
        dd_reason = f"{type(exc).__name__}: {exc}"
    sdd = float(dev.std(ddof=1))
    vol_ann = sdd * math.sqrt(252)
    sr_dev_ann = (float(dev.mean()) / sdd * math.sqrt(252)) if sdd > 0 else 0.0
    cost_sr = ((round_trip_cost / (len(dev) / 252)) / vol_ann) if vol_ann > 0 else None
    ceiling = sr_dev_ann / 3.0 if sr_dev_ann > 0 else 0.0
    g1 = assemble(
        observations=len(held), min_track_record=mintrl, mintrl_reason=mintrl_reason,
        plateau_passed=True,
        plateau_reason="vacuous: zero parameters, nothing to be fragile in (2026-08-28 ruling)",
        # CL-719: stated as no regime consumer, where the vacuity was faked as a
        # 0.0 lag. ~~median_lag_bars=0.0~~ struck.
        median_lag_bars=None, median_hold_bars=float(len(dev)),
        regime_consumer=None,
        lag_reason="vacuous: no regime label is consumed",
        resampled_p95_drawdown=p95, drawdown_limit=dd_limit, drawdown_reason=dd_reason,
        cost_sr_per_year=cost_sr, family_cost_ceiling=ceiling,
        cost_reason="one round trip amortised over the window",
        kc1_pass=True, kc1_ratio=1.0, kc2_pass=True, kc2_ratio=1.0, kc3_pass=True,
        kc_reason=("KC1/KC3 vacuous - the candidate IS the comparator and holds "
                   "through every drawdown (2026-08-28 ruling), recorded, not "
                   "computed as a beat"))
    g2 = compute(list(held), effective_trials=max(int(effective_trials), 2),
                 trial_sr_variance=trial_sr_variance)
    g3 = g3_predicted_retention(in_sample_score=float(dev.mean()),
                                out_of_sample_score=float(held.mean()))
    # g4 is always a RECORD (the judge refuses an absent one): an empty book
    # reads as the cold-start triviality, and the caller passes the loop's
    # real book (`loop_background._held_book`) so that reading is never false.
    # F02 / CL-409 (amendment 7): `g4_clocks` is (member clocks, the
    # candidate's own clock) once CL-410's reader exists, else (None, None)
    # and the daily join is the files' own dates, as before.
    g4 = g4_correlation_to_book(dict(held_map or {}), held_book=list(held_book),
                                member_clocks=g4_clocks[0],
                                candidate_clock=g4_clocks[1])
    verdict = judge(g1=g1, g2=g2, g3=g3, g4=g4,
                    g5=G5Annotation(edge_class=FAMILY, historical_fade_rate=None))
    state = verdict.state.value
    return {
        "family": FAMILY, "version": VERSION,
        "g1_state": g1.state.value,
        "g1_doors": {d.name: d.state.value for d in g1.doors},
        "g1_door_reasons": {d.name: d.reason for d in g1.doors if d.reason},
        # F50 / CL-1362 (2026-12-25): what each door FACED, in the timing
        # route's shape (`robustness_gate.door_records`), and the RETIRED
        # drawdown door's threshold, R-CL-16's limit computed above. The hold
        # route computed it and returned states only, so no hold pass carried
        # a creation limit (0 of 34 on 2026-12-25) and the forward stop-out
        # could not retire a declining hold. `forward_judge.creation_limits`
        # reads these fields; the 34 rows of 2026-10-29 are not rebuilt.
        **_door_values(g1),
        # F50 / CL-1362: the F28 profile where a hold's dials are defined.
        "f28": _hold_f28(g1),
        "g2_creation_score": g2.deflated_sharpe, "g2_sharpe": g2.sharpe,
        # F180 / CL-710 (2026-11-13): the g3 record in the one shape
        # `judge.g3_persisted_fields` defines - the ratio as `g3`, BOTH its
        # inputs and the reason. This row wrote ~~"g3_predicted_retention":
        # g3.predicted_retention~~, a key no resolution reader sees and with
        # no denominator, so every hold prediction was written and never
        # checked (34 rows of 2026-10-29 keep that form; they are not re-read
        # under it).
        **g3_persisted_fields(g3),
        # F02 / CL-396 (2026-10-26): the whole g4 record, in the one shape
        # `judge.g4_persisted_fields` defines; this row carried two of its
        # fields, so its unmeasured members were invisible here too.
        **g4_persisted_fields(g4),
        "judgement": state, "judgement_reason": verdict.reason,
        "kc4_spa": "not run: the SPA needs the instrument's swept timing pool",
        "final_pass": state == "PASSED",
        # F302 / CL-1307, CL-1308 (2026-12-24): the held window's Sharpe and
        # mean WITH their interval, and the trade-order block, in the one
        # shape `performance_resampling.resampling_persisted_fields` defines.
        # A RECORD: the judgement above is already formed and reads none of
        # it. A hold is one trade held throughout, so its trade-order block
        # is unmeasured with that reason, never a distribution of one.
        "resampling": _resampling_record(held, seed),
    }


def _resampling_record(held, seed: int) -> dict:
    from adaptive_apex.research.performance_resampling import (
        resampling_persisted_fields)
    out = resampling_persisted_fields(held_returns=list(held), trade_returns=None,
                                      seed=seed, bars_per_year=252)
    out["trade_sequence"] = {"unmeasured": "a hold is one trade held throughout; "
                             "there is no sequence of trades to reorder",
                             "gates": False}
    return out
