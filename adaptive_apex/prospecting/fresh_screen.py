"""Tier-3 fresh presence screens — one KC4 trial per attempt, and the
executor refuses to run until P-R33 is ratified.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Tiers 1-2 seeded 1,814 records
for free; the spec's seeding order sends FRESH screens only at buckets
those tiers leave empty — and no machinery can run one: the statistics are
pre-registered (presence_preregistration.md, second dated section,
2026-09-02) but nothing computes them, registers the trial first, or
refuses to fire without a bucket to aim at. What the system does in its
absence: nothing — which is correct today (P-R33 pending) and wrong the
day the ruling lands; this module makes that day a call, not a build.

TWO STRUCTURAL GATES, BOTH REFUSALS
====================================
* **P-R33 first**: `run_fresh_screen` requires `bucket_admission_ruling_ref`
  — the id/date of the ratified P-R33 ruling that defined which bucket the
  attempt serves. Blank means the ruling does not exist yet, and the
  refusal says so. Nothing here pre-empts the pending ruling.
* **Trial before answer**: the KC4 trial is registered via
  `research.trial_registry.register` BEFORE the statistic is computed —
  the registry's own refusal enforces the ordering, and the resolve text
  is presence language only (the P-R35 constructor would refuse anything
  else on the record; the summary matches it by construction).

The statistics are the pre-registration's, computed on IN-SAMPLE data the
caller supplies — this module never touches a holdout and cannot know one.

DETERMINISM: pure computation; dates and ids supplied.
"""

from __future__ import annotations

import math
from typing import Sequence, Tuple

from adaptive_apex.prospecting.presence import PresenceRecord
from adaptive_apex.research.trial_registry import (
    Trial,
    TrialType,
    register,
    resolve,
)

#: The pre-registered statistics and thresholds — mirrors of the SECOND
#: dated section of presence_preregistration.md (2026-09-02). A change
#: there is a re-ruling; a change here alone is a defect.
SIGN_PREDICT_THRESHOLD = 0.55
VR5_THRESHOLD = 0.95
MIN_OBSERVATIONS = 200
MOMENTUM_LAG = 12

TREND_SHAPED = ("trend", "breakout", "ma_crossover", "faber_sma", "macd",
                "hull_ma")
REVERSION_SHAPED = ("short_term_reversal", "log_corridor",
                    "bollinger_squeeze", "dead_cat")


class FreshScreenMisuse(Exception):
    pass


def sign_predictability(rets: Sequence[float]) -> Tuple[float, int]:
    """Fraction of bars where sign(trailing 12-bar return, skipping the
    most recent) matches the next bar's sign. (statistic, n_obs)."""
    hits = total = 0
    for t in range(MOMENTUM_LAG, len(rets) - 1):
        trailing = sum(rets[t - MOMENTUM_LAG:t - 1])
        nxt = rets[t + 1]
        if trailing == 0 or nxt == 0:
            continue
        total += 1
        if (trailing > 0) == (nxt > 0):
            hits += 1
    return (hits / total if total else 0.0), total


def variance_ratio_5(rets: Sequence[float]) -> Tuple[float, int]:
    """VR(5): variance of 5-bar sums over 5x the 1-bar variance."""
    n = len(rets)
    if n < 10:
        return 1.0, 0
    mean = sum(rets) / n
    var1 = sum((r - mean) ** 2 for r in rets) / (n - 1)
    sums = [sum(rets[i:i + 5]) for i in range(0, n - 4)]
    m5 = sum(sums) / len(sums)
    var5 = sum((s - m5) ** 2 for s in sums) / (len(sums) - 1)
    return (var5 / (5 * var1) if var1 > 0 else 1.0), n


def run_fresh_screen(*, family: str, instrument: str,
                     in_sample_closes: Sequence[float],
                     trial_id: str, registry_path, on: str,
                     data_snapshot_hash: str,
                     bucket_admission_ruling_ref: str) -> PresenceRecord:
    """One attempt: register the trial, compute the pre-registered
    statistic, resolve with presence language, return the record."""
    if not (bucket_admission_ruling_ref or "").strip():
        raise FreshScreenMisuse(
            "no bucket_admission_ruling_ref: P-R33 is PENDING and a fresh "
            "screen without a ratified bucket to serve would pre-empt the "
            "ruling — the seeding order sends tier 3 only at buckets tiers "
            "1-2 leave EMPTY, and 'empty' is undefined until P-R33 defines "
            "the buckets. Built ready; refuses until ratified.")
    if family in TREND_SHAPED:
        stat_name = "sign predictability"
        compute, hit_rule = sign_predictability, (
            lambda s: s >= SIGN_PREDICT_THRESHOLD)
        threshold = SIGN_PREDICT_THRESHOLD
    elif family in REVERSION_SHAPED:
        stat_name = "variance ratio VR(5)"
        compute, hit_rule = variance_ratio_5, (lambda s: s <= VR5_THRESHOLD)
        threshold = VR5_THRESHOLD
    else:
        raise FreshScreenMisuse(
            f"{family}: no pre-registered statistic — adding one is a new "
            "dated section in the pre-registration, never an edit here")

    register(registry_path, Trial(
        trial_id=trial_id, date=on, trial_type=TrialType.EPISODE,
        basis=(f"tier-3 fresh presence screen: {stat_name} vs "
               f"{threshold} (pre-registered 2026-09-02, second dated "
               f"section); bucket ruling {bucket_admission_ruling_ref}"),
        family=family, instrument_bar_size=f"{instrument} 1d"))

    rets = [math.log(in_sample_closes[i] / in_sample_closes[i - 1])
            for i in range(1, len(in_sample_closes))
            if in_sample_closes[i - 1] > 0 and in_sample_closes[i] > 0]
    stat, n_obs = compute(rets)
    if n_obs < MIN_OBSERVATIONS:
        resolve(registry_path, trial_id, date=on, result_summary=(
            f"presence UNMEASURABLE: {n_obs} observations < "
            f"{MIN_OBSERVATIONS} pre-registered minimum"))
        raise FreshScreenMisuse(
            f"{family}/{instrument}: {n_obs} obs < {MIN_OBSERVATIONS} — "
            "the trial is spent and resolved unmeasurable; route the "
            "instrument to P-R9, do not screen thinner")
    hit = hit_rule(stat)
    resolve(registry_path, trial_id, date=on, result_summary=(
        f"presence {'HIT' if hit else 'MISS'}: {stat_name} {stat:.4f} vs "
        f"threshold {threshold} over {n_obs} in-sample observations"))
    return PresenceRecord(
        family=family, instrument=instrument, present=hit,
        n_hits=1 if hit else 0, n_attempts=1,
        first_attempt_on=on, last_attempt_on=on,
        data_snapshot_hash=data_snapshot_hash, tier="fresh",
        trial_ids=(trial_id,),
        statistic_basis=(f"{stat_name} {stat:.4f} vs pre-registered "
                         f"threshold {threshold}, {n_obs} in-sample obs "
                         "(second dated section, 2026-09-02)"))
