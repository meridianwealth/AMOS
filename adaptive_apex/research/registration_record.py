"""ARCH-06 §18's four registration fields, recorded when a batch is registered (F24 / CL-99).

**THE GAP, NAMED BEFORE THE BUILD (R3).** §18 [AMENDED v1.1] requires four
fields at pre-registration: `effective_n_planned`, `detection_power`,
`k_eff_at_registration` and `deflated_threshold`, and says *"A hypothesis is
not registered until all four are populated."* The creation loop registers
every held-out batch in the trial pool BEFORE any holdout statistic is
computed (`research/trial_registry.py`), and that registration carries none
of the four. Measured 2026-11-20 on the live stores: 0 of 46,105 recent pool
rows, 0 of 18,288 prediction rows and 0 of 57 pass rows hold a planned count,
a power or an exploratory label. The instrument for the rule,
`governance/hypothesis_registry.py`, was reached by nothing (CL-99).

**What the system does in its absence.** The count of trials is read at
judgement, after the development result. Power is computed only at T2, for a
strategy that has already passed creation (`research/sesoi.py`). Nothing is
planned, so nothing can be compared with a plan, and in
`hypothesis_registry`'s own words *"every result carries confirmatory weight
by omission"*.

**What this module does.** One row per held-out batch, written beside the
pool at the moment the batch is registered. Each of the four fields is
POPULATED, or UNKNOWABLE with the kind of null and the reason, using
`hypothesis_registry`'s own `Field`, so an omitted field is refused at
construction and never written as silence.

IT RECORDS. IT DOES NOT REFUSE.
-------------------------------
`hypothesis_registry`'s principle: *"A gate refuses; a record records."*
§18's rule that a low-power hypothesis *"cannot promote an edge through
section 19"* is a gate, and a gate is a ruling. Nothing here blocks a batch,
changes a verdict or is read by the judge.

WHAT EACH FIELD IS, AND ITS BASIS (R1)
--------------------------------------
* `k_eff_at_registration` is POPULATED: the number of trials the pool held
  before this batch, **derived from data** (the caller's own pool read).
  NOMINAL, as `hypothesis_registry.k_eff_now` rules: *"never
  correlation-deflated: an effective count is a different quantity"*. It is
  NOT the judge's `effective_trials`, which is clustered and read later. The
  two are at different grains and a reader must not average them.
* `effective_n_planned` is POPULATED with the held-out window's bar count,
  **derived from data** (the window is fixed by dates alone before any return
  is scored). It is an UPPER BOUND on §18's effective count
  n/(1+(n-1)rho): at registration no return of the cell exists, so no rho can
  be estimated without looking. The row says "upper bound" in its basis.
* ~~`detection_power` is UNKNOWABLE, and its null PERMITS a claim: no effect
  size is registered for a creation batch.~~ *(struck 2026-11-29, F243 /
  CL-910, R-CL99-1 RULED by Hussain, "yes", ledger note 983df431, as changed
  by step 4 in research/R-CL910-fresh-step4.md section 7.)* `detection_power`
  is POPULATED when the ratified SESOI computes: the power to detect the SESOI
  over the planned window at ONE hypothesis, named on the row as *"the power of
  a one-hypothesis bar"*. **It is not power after deflation**: the deflation
  lives in `k_eff_at_registration` and `count_implied_z`, and no label is
  recorded at the programme's count (step 4's J3 failed, as pre-registered).
  Beside it, `sesoi` carries the SESOI, the ratio of the detectable effect to
  it, and the years the window falls short. Where the SESOI cannot compute the
  field stays UNKNOWABLE (its null PERMITS a claim) and names every missing
  input, never a default. The ratified SESOI
  (`research/sesoi.py`, CL-65 decision 2) needs an all-in cost at a deployed
  size, which exists only at T2. What CAN be stated without an effect size is
  recorded beside it: `detectable_effect`, the annualised Sharpe this window
  would detect at `sesoi.POWER_BAR` and `sesoi.ALPHA`, at one hypothesis and
  at the nominal count. **Derived** from `sesoi.years_for_power`'s own
  arithmetic, inverted. It is a description of the window, not a threshold.
* ~~`deflated_threshold` is UNKNOWABLE, and its null BLOCKS a claim: R-KILL-1
  rules Hansen's SPA as the significance test, and the SPA's bar is a
  bootstrap p-value read from the pool at judgement. No scalar threshold
  exists before the result.~~ *(struck 2026-11-20, F243 / CL-910, R-CL99-3
  RULED by Hussain, "yes for cl99-3", ledger note 5ab8e3db under addendum
  1422: the reading was true of the SPA's CRITICAL VALUE, which is read from
  the pool at judgement, and not of its LEVEL, which is fixed before the data;
  Hsu, Hsu and Kuan: "Given the pre-specified level α0, the bootstrapped SPA
  critical value is determined as". research/R-CL910-fresh-step4.md 4.2, 7.)*
* `deflated_threshold` is POPULATED with the 5% level, named as the RULED bar
  of the test R-KILL-1 names (Hansen's SPA). **Primary source cited:** R-KILL-3
  in `governance/ruling_register.py`, answering R-KILL-2, *"Significance level
  ALPHA = 0.05. The comparison pool `k` is EVERY CONFIGURATION COMPARED IN THE
  RUN"*, carried as `hansen_spa.KC4_SIGNIFICANCE_LEVEL`. The row says RULED,
  not APPLIED: on the store the SPA decided none of the 57 recorded passes.
* Beside it, `count_implied_z`: FIX4 §3.1's two-sided Bonferroni z at the
  nominal count `k_eff_at_registration`, named as the deflation that count
  implies. **Derived** from the count by `research/detectability.py`'s
  `two_sided_bonferroni_t`, which reproduces FIX4's table. A count of 0 (the
  first batch) is read as one hypothesis, and the row says so. Neither figure
  decides anything; whether either should is a separate question, not ruled.

The `label` is `sesoi.label`'s, on the same inputs: with no power it reads
UNMEASURED, never CONFIRMATORY. That reading, the choice of the held-out batch
as §18's "hypothesis", and the upper-bound basis are PROVISIONAL engineering
readings (R-CL99-1 to R-CL99-3 in `research/R-CL99-section18-registration-record.md`).
*(Dated note, 2026-11-20, F243 / CL-910: R-CL99-3 is RULED, as above; R-CL99-1
and R-CL99-2 remain open, so the power, the label and the batch-as-hypothesis
reading stay provisional.)*
*(Dated note, 2026-11-29, F243 / CL-910: all five R-CL99 asks are RULED.
R-CL99-1 rules the power at one hypothesis. The `label` is now read from that
power, with `label_basis` saying so. That reading is PROVISIONAL (S10): the
ruling drops the programme-count label and names no other, and it is routed to
amos-assistant.)*

DATING (R-CL99-2 RULED, "recommendation taken", ledger note 7ac0670a). The row
carries the run's own stamp (`stamp`: `t`, `run_id`, `seq`, minted by
`research/loop_record.py`, the estate's one clock owner), which dates the
registration by a clock rather than by the cell's data, and `ex_post_mark`:
`family_mechanism.ex_post_mark`'s RECORDED_FIRST, RECORDED_AFTER or
CANNOT_BE_DATED, the last read as not recorded first. Neither gates anything.

DETERMINISM (S8). Nothing here reads a clock. The date and the stamp are the caller's.
"""
from __future__ import annotations

import json
import math
import os
from statistics import NormalDist
from typing import Iterator, Optional

from adaptive_apex.governance import hypothesis_registry as hr
from adaptive_apex.governance import jsonl_rows as _jsonl_rows
from adaptive_apex.governance.locked_append import open_append
from adaptive_apex.research import sesoi
from adaptive_apex.research.detectability import two_sided_bonferroni_t
from adaptive_apex.research.hansen_spa import KC4_SIGNIFICANCE_LEVEL

#: 2 since F243 / CL-910 (R-CL99-3, -1 and -2 RULED): `deflated_threshold` is
#: POPULATED and `count_implied_z` is new (-3); `detection_power` is the power of
#: a one-hypothesis bar where the SESOI computes, with `sesoi` beside it (-1);
#: `stamp` and `ex_post_mark` are new (-2). Rows of version 1 say UNKNOWABLE
#: for the threshold and carry none of the new fields, as written.
RECORD_VERSION = 2
DEFAULT_BASENAME = "registration_record.jsonl"

#: What the two dates are, said on every row (CL-916). `pool_date` is the date
#: on the batch's pool row. `registered_on` is the run's own day, threaded from
#: the loop's edge, and None when the caller had none to give.
POOL_DATE_BASIS = (
    "the date on the batch's pool row; in the loop's continuous mode that is "
    "the cell's data date, not the wall-clock day of registration")
REGISTERED_ON_GIVEN = "the run's own day, threaded from the loop's edge"
REGISTERED_ON_ABSENT = (
    "NOT GIVEN: the caller had no run day to thread (a re-judge or a planted "
    "world), so this row cannot date its registration")

_NO_EFFECT_SIZE = (
    "no effect size is registered for a creation batch: the ratified SESOI "
    "(research/sesoi.py) needs an all-in cost at a deployed size, which exists "
    "only at T2. The window's detectable effect is recorded beside this field")
#: F243 / CL-910, R-CL99-3 RULED (ledger 5ab8e3db): what the threshold box says.
THRESHOLD_BASIS = (
    "the RULED level of the test R-KILL-1 names (Hansen's SPA): R-KILL-3, "
    "answering R-KILL-2, 'Significance level ALPHA = 0.05', the comparison "
    "pool being every configuration compared in the run. RULED, not applied: "
    "the SPA decided none of the recorded passes. It decides nothing here")
COUNT_IMPLIED_Z_BASIS = (
    "FIX4 section 3.1's two-sided Bonferroni z at the nominal count "
    "k_eff_at_registration: the deflation that count implies. Derived from "
    "the count; decides nothing")
COUNT_ZERO_READ_AS_ONE = (
    "the pool held no trial before this batch, so the count is read as one "
    "hypothesis")
#: F243 / CL-910, R-CL99-1 RULED (ledger 983df431): the name the ruling gives the
#: power, carried on the row so it is never read as power after deflation.
POWER_NAME = "the power of a one-hypothesis bar"
POWER_BASIS = (
    "the power of a one-hypothesis bar: power to detect the ratified SESOI over "
    "the planned window at ONE hypothesis, one-sided at sesoi.ALPHA. NOT power "
    "after deflation: the deflation is k_eff_at_registration and "
    "count_implied_z. No label at the programme's count is recorded "
    "(R-CL99-1, step 4's J3)")
LABEL_BASIS_ONE = (
    "sesoi.label on the power of a one-hypothesis bar, pre-registered (the "
    "batch is registered before any holdout statistic). PROVISIONAL reading: "
    "R-CL99-1 drops the programme-count label and names no other")
LABEL_BASIS_NONE = "UNMEASURED: no SESOI, so no power to label"
#: What the creation loop cannot supply today, said on the row (R4 clause (c):
#: a declared gap explains the absence of a figure, never its value).
NO_DEPLOYED_SIZE_AT_CREATION = (
    "a deployed size: the framework sizes a venue's BOOK "
    "(testing/capital_framework.size_book, ERC over the book's members) and a "
    "creation batch belongs to no book, so no size the framework would give it "
    "exists yet")


class RegistrationRecordMisuse(ValueError):
    """The caller handed an input the record cannot state a basis for."""


def beside_pool(pool_path) -> str:
    """The record's path: beside the pool it describes, like the reservations."""
    return os.path.join(os.path.dirname(str(pool_path)), DEFAULT_BASENAME)


def detectable_effect(years: float, hypotheses: int) -> Optional[float]:
    """The annualised Sharpe a window of `years` detects at the estate's bars.

    `sesoi.years_for_power` solved for the effect: (z_alpha/k + z_power) /
    sqrt(years). None when the window has no length.
    """
    if years <= 0:
        return None
    nd = NormalDist()
    z = (nd.inv_cdf(1.0 - sesoi.ALPHA / max(1, int(hypotheses)))
         + nd.inv_cdf(sesoi.POWER_BAR))
    return z / math.sqrt(years)


def _field(f: hr.Field) -> dict:
    return {"state": f.state.value, "value": f.value,
            "null_kind": f.null_kind.value if f.null_kind else None,
            "reason": f.reason}


def build(*, trial_id: str, registered_on: Optional[str], pool_date: str,
          family: str,
          instrument_bar_size: str, planned_holdout_bars: int,
          bars_per_year: int, pool_trials_before: int,
          mechanism: Optional[str] = None,
          mechanism_version: Optional[str] = None,
          mechanism_note: str = "",
          sesoi_inputs: Optional[dict] = None,
          stamp: Optional[dict] = None) -> dict:
    """One registration row. Pure: the same inputs give the same row.

    `sesoi_inputs` (R-CL99-1): `c_all_in_bps`, `deployed_gbp`, `sigma_bar` and
    `rule` (R-ECON-1, `capital_framework.econ_rule()`), optionally
    `profiles_path`; None when the caller has none, and the row names what is
    missing. `stamp` (R-CL99-2, 2c): the run's `loop_record` stamp, or None.

    Raises `RegistrationRecordMisuse` on a count that cannot be a count, and
    `hypothesis_registry.HypothesisMalformed` if a field is left unsaid.
    """
    if stamp is not None and not (isinstance(stamp, dict) and stamp.get("t")
                                  and stamp.get("run_id")):
        raise RegistrationRecordMisuse(
            "stamp is not a loop_record stamp (t, run_id, seq): give one, or None")
    if not str(trial_id or "").strip() or not str(pool_date or "").strip():
        raise RegistrationRecordMisuse(
            "a registration needs its trial id and its pool row's date")
    if registered_on is not None and not str(registered_on).strip():
        raise RegistrationRecordMisuse(
            "registered_on is blank: give the run's day, or None to say there is none")
    for name, value in (("planned_holdout_bars", planned_holdout_bars),
                        ("bars_per_year", bars_per_year),
                        ("pool_trials_before", pool_trials_before)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise RegistrationRecordMisuse(
                f"{name} is {value!r}: a count is a non-negative integer, and "
                "a guessed one is worse than a refusal")
    if bars_per_year == 0:
        raise RegistrationRecordMisuse("bars_per_year is 0: the window has no annual scale")
    years = planned_holdout_bars / bars_per_year
    effect = sesoi_block(family=family, instrument=instrument_bar_size,
                         bars_per_year=bars_per_year, years=years,
                         inputs=sesoi_inputs)
    power = effect.get("power_at_sesoi")
    hypothesis = hr.Hypothesis(
        hypothesis_id=trial_id,
        candidate=f"{family} on {instrument_bar_size}",
        observations=hr.unknowable(
            hr.NullKind.BLOCKS_A_CLAIM,
            "registered before any holdout statistic was computed"),
        effective_n_planned=hr.populated(planned_holdout_bars),
        detection_power=(hr.populated(power) if power is not None else
                         hr.unknowable(hr.NullKind.PERMITS_A_CLAIM,
                                       _NO_EFFECT_SIZE + "; " + effect["why"])),
        k_eff_at_registration=hr.populated(pool_trials_before),
        deflated_threshold=hr.populated(KC4_SIGNIFICANCE_LEVEL),
    )
    z_count = max(1, pool_trials_before)
    from adaptive_apex.research import family_mechanism as _fm
    return {
        "version": RECORD_VERSION,
        "trial_id": trial_id,
        "registered_on": registered_on,
        "registered_on_basis": (REGISTERED_ON_GIVEN if registered_on is not None
                                else REGISTERED_ON_ABSENT),
        "pool_date": pool_date,
        "pool_date_basis": POOL_DATE_BASIS,
        "family": family,
        "instrument_bar_size": instrument_bar_size,
        "mechanism": {"value": mechanism, "version": mechanism_version,
                      "note": mechanism_note},
        "effective_n_planned": {
            **_field(hypothesis.effective_n_planned),
            "basis": "held-out bars, fixed by dates before any return was "
                     "scored; an UPPER BOUND on the effective count, which "
                     "needs a serial correlation no one has looked at yet"},
        "detection_power": {**_field(hypothesis.detection_power),
                            "name": POWER_NAME, "basis": POWER_BASIS,
                            "hypotheses": 1},
        "sesoi": effect,
        "k_eff_at_registration": {
            **_field(hypothesis.k_eff_at_registration),
            "basis": "trials in the pool before this batch; nominal, not the "
                     "judge's clustered effective_trials"},
        "deflated_threshold": {
            **_field(hypothesis.deflated_threshold),
            "basis": THRESHOLD_BASIS,
            "ruled": True, "applied": False,
            "count_at_registration": pool_trials_before},
        "count_implied_z": {
            "value": two_sided_bonferroni_t(z_count, KC4_SIGNIFICANCE_LEVEL),
            "hypotheses": z_count,
            "basis": COUNT_IMPLIED_Z_BASIS + (
                "; " + COUNT_ZERO_READ_AS_ONE if pool_trials_before == 0 else ""),
            "decides": False},
        "planned_years": years,
        "detectable_effect": {
            "at_one_hypothesis": detectable_effect(years, 1),
            "at_nominal_count": detectable_effect(years, pool_trials_before + 1),
            "alpha": sesoi.ALPHA, "power": sesoi.POWER_BAR,
            "basis": "annualised Sharpe this window detects; describes the "
                     "window, gates nothing"},
        "label": sesoi.label(True, power),
        "label_basis": LABEL_BASIS_ONE if power is not None else LABEL_BASIS_NONE,
        "stamp": dict(stamp) if stamp is not None else None,
        "stamp_basis": ("the run's own clock (research/loop_record.py stamp), "
                        "self-recorded" if stamp is not None else
                        "NOT GIVEN: no armed run record, so no clock dates "
                        "this registration"),
        "ex_post_mark": _fm.ex_post_mark(family),
        "fully_populated": hypothesis.fully_populated,
        "gates": False,
    }


def sesoi_block(*, family: str, instrument: str, bars_per_year: int,
                years: float, inputs: Optional[dict]) -> dict:
    """R-CL99-1's effect-size block: the SESOI, the power of a one-hypothesis
    bar over `years`, the ratio of the window's detectable effect to the SESOI,
    and the years the window falls short. Through the shipped
    `sesoi.sesoi_record`, so the formula has one owner. Every absence named."""
    given = dict(inputs or {})
    rec = sesoi.sesoi_record(
        family=family, instrument=instrument,
        c_all_in_bps=given.get("c_all_in_bps"),
        deployed_gbp=given.get("deployed_gbp"),
        sigma_bar=given.get("sigma_bar"), bars_per_year=bars_per_year,
        planned_years=years, pre_registered=True, hypotheses=1,
        rule=given.get("rule") or {}, profiles_path=given.get("profiles_path"))
    if rec["label"] == sesoi.UNMEASURED:
        why = rec["why"]
        if inputs is None:
            why += "; the caller supplied no SESOI inputs: " + NO_DEPLOYED_SIZE_AT_CREATION
        return {"state": "UNMEASURED", "why": why, "power_at_sesoi": None,
                "gates": False}
    s = float(rec["sesoi_annual_sharpe"])
    detect = detectable_effect(years, 1)
    need = float(rec["years_for_80pct_power"])
    return {"state": "MEASURED", "gates": False,
            "sesoi_annual_sharpe": s,
            "sesoi_4x_only_sensitivity": rec["sesoi_4x_only_sensitivity"],
            "power_at_sesoi": rec["power_at_sesoi"], "power_name": POWER_NAME,
            "detectable_over_sesoi": (None if detect is None
                                      else round(detect / s, 4)),
            "years_for_80pct_power": need,
            "years_short": round(max(0.0, need - years), 2),
            "inputs": {"c_all_in_rt_bps": rec["c_all_in_rt_bps"],
                       "deployed_gbp": rec["deployed_gbp"],
                       "N": rec["N"], "h": rec["h"],
                       "profile_source": rec["profile_source"]},
            "why": ("the smallest edge worth funding (addendum 665), not an "
                    "estimate of the edge; a label and an evidence plan")}


def append(path, row: dict) -> None:
    """Append one built row. The caller writes once per newly registered batch."""
    if row.get("version") != RECORD_VERSION or not row.get("trial_id"):
        raise RegistrationRecordMisuse("append takes a row `build` made")
    parent = os.path.dirname(str(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def rows(path) -> Iterator[dict]:
    """Every readable row, in file order. A torn line is skipped, never guessed."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                yield row


def summary(path) -> dict:
    """What the record says in one reading: how many batches, and how labelled."""
    n = 0
    labels: dict = {}
    full = 0
    for row in rows(path):
        n += 1
        labels[str(row.get("label"))] = labels.get(str(row.get("label")), 0) + 1
        full += 1 if row.get("fully_populated") else 0
    return {"registrations": n, "labels": labels, "fully_populated": full}
