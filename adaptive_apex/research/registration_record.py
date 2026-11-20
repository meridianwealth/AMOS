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
* `detection_power` is UNKNOWABLE, and its null PERMITS a claim: no effect
  size is registered for a creation batch. The ratified SESOI
  (`research/sesoi.py`, CL-65 decision 2) needs an all-in cost at a deployed
  size, which exists only at T2. What CAN be stated without an effect size is
  recorded beside it: `detectable_effect`, the annualised Sharpe this window
  would detect at `sesoi.POWER_BAR` and `sesoi.ALPHA`, at one hypothesis and
  at the nominal count. **Derived** from `sesoi.years_for_power`'s own
  arithmetic, inverted. It is a description of the window, not a threshold.
* `deflated_threshold` is UNKNOWABLE, and its null BLOCKS a claim: R-KILL-1
  rules Hansen's SPA as the significance test, and the SPA's bar is a
  bootstrap p-value read from the pool at judgement. No scalar threshold
  exists before the result.

The `label` is `sesoi.label`'s, on the same inputs: with no power it reads
UNMEASURED, never CONFIRMATORY. That reading, the choice of the held-out batch
as §18's "hypothesis", and the upper-bound basis are PROVISIONAL engineering
readings (R-CL99-1 to R-CL99-3 in `research/R-CL99-section18-registration-record.md`).

DETERMINISM (S8). Nothing here reads a clock. The date is the caller's.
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

RECORD_VERSION = 1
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
_NO_SCALAR_BAR = (
    "R-KILL-1 rules Hansen's SPA as the significance test; its bar is a "
    "bootstrap p-value read from the pool at judgement, so no scalar "
    "threshold exists before the result")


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
          mechanism_note: str = "") -> dict:
    """One registration row. Pure: the same inputs give the same row.

    Raises `RegistrationRecordMisuse` on a count that cannot be a count, and
    `hypothesis_registry.HypothesisMalformed` if a field is left unsaid.
    """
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
    hypothesis = hr.Hypothesis(
        hypothesis_id=trial_id,
        candidate=f"{family} on {instrument_bar_size}",
        observations=hr.unknowable(
            hr.NullKind.BLOCKS_A_CLAIM,
            "registered before any holdout statistic was computed"),
        effective_n_planned=hr.populated(planned_holdout_bars),
        detection_power=hr.unknowable(hr.NullKind.PERMITS_A_CLAIM, _NO_EFFECT_SIZE),
        k_eff_at_registration=hr.populated(pool_trials_before),
        deflated_threshold=hr.unknowable(hr.NullKind.BLOCKS_A_CLAIM, _NO_SCALAR_BAR),
    )
    years = planned_holdout_bars / bars_per_year
    power = None                      # no registered effect size: see the docstring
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
        "detection_power": _field(hypothesis.detection_power),
        "k_eff_at_registration": {
            **_field(hypothesis.k_eff_at_registration),
            "basis": "trials in the pool before this batch; nominal, not the "
                     "judge's clustered effective_trials"},
        "deflated_threshold": _field(hypothesis.deflated_threshold),
        "planned_years": years,
        "detectable_effect": {
            "at_one_hypothesis": detectable_effect(years, 1),
            "at_nominal_count": detectable_effect(years, pool_trials_before + 1),
            "alpha": sesoi.ALPHA, "power": sesoi.POWER_BAR,
            "basis": "annualised Sharpe this window detects; describes the "
                     "window, gates nothing"},
        "label": sesoi.label(True, power),
        "fully_populated": hypothesis.fully_populated,
        "gates": False,
    }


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
