"""Every try the estate makes, registered BEFORE its answer is known.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The creation loop's first standing
rule is *"every try is counted in the KC4 trial pool"*, and the pool did not
exist. What existed was `kill_criteria.MULTIPLE_COMPARISONS_LEDGER` — a
hardcoded tuple of FOUR historical comparisons, yielding a trial count of 5 —
against an estate that has since produced 136 recorded measurements, two dozen
ratified rulings, and parameter sweeps of up to 18 variants per family.

**What the system does in its absence:** deflates against 5. Every deflation
computed on that number is generous by an order of magnitude, and generous in
the direction that lets a result through.

WHY REGISTRATION HAS TO COME FIRST, AND NOT MERELY BE COMPLETE
===============================================================
The clinical-trials literature settled this and then measured its own
enforcement. The ICMJE has required registration BEFORE enrolment as a
precondition of publication since 2005, on the ground that recording the
primary outcome and the duration before the trial starts is what prevents
post-hoc data dredging and selective reporting. **Grade A.**

**And it is not sufficient on its own.** An observational study across five
psychiatry journals that MANDATE prospective registration still found **28.3%
of trials showing evidence of selective outcome reporting** and 26.7% changing
their participant counts by 20% or more. The conclusion carried in that
literature is the design input here: *pre-registration helps but requires
enforcement to be effective.* **Grade A.**

So this module is not a log. **A registry that only records is the thing that
was measured and found to leak.** Three refusals carry the enforcement:

* **A registration may not arrive carrying its own result.** `register()`
  writes `result_summary=None` and there is no parameter to override it. A
  trial whose answer is already known is not a trial being registered, it is a
  result being announced, and the distinction is the whole mechanism.
* **A resolution may not name an unregistered trial.** There is no path that
  creates a row and fills it in one act.
* **A trial may not be resolved twice.** The first answer stands; a second is
  a new trial with its own id.

WHAT IS COUNTED, AND WHY SIX KINDS
===================================
The ratified type list, from the scorecard's own `Trial registry (KC4)` sheet:
episode, sweep variant, pilot adjustment, estimator config, phase re-ruling,
held-out batch.

**Four of those six are not strategy tests at all**, and that is the point.
R-CL-17 rules that re-rulings are logged as trials; R-CL-19 that each estimator
config is counted; R-CL-18 that a held-out batch is one roll. A system that
counted only backtests would let itself tune its own thresholds for free, and
the deflation would be measuring the wrong search.

THE RECORD IS APPEND-ONLY, AND RESOLUTION IS A SECOND ROW
==========================================================
On `post_test_record`'s pattern, and for its reason: the record moves to where
the numbers are produced rather than to a sheet somebody has to open. A
resolution never mutates the registration — it appends, and the reader folds
the log forward. So the file is a complete history of what was asked and when,
and an edit cannot quietly become a retraction.

`MEASURED_FIELDS` is a closed set and every field appears in every row,
carrying `None` where nothing was recorded. A row that simply omitted
`cluster_id` would be indistinguishable from one where the question was never
asked.

DETERMINISM
===========
No clock. `date` is threaded in by the caller on the standing rule — a record
that stamped itself would differ between two replays of the same run. Trial
ids are supplied, not generated, for the same reason.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path
from typing import Optional


class TrialRegistryMisuse(Exception):
    """The registry was asked to record something that would misrepresent it."""


class TrialType(str, Enum):
    """The six countable acts, from the scorecard's own ratified enum.

    A seventh would be a governance act, not a new member here: the deflation
    hurdle is computed from this list, so widening it silently changes every
    score the estate has ever produced.
    """

    EPISODE = "episode"
    SWEEP_VARIANT = "sweep variant"
    PILOT_ADJUSTMENT = "pilot adjustment"
    ESTIMATOR_CONFIG = "estimator config"
    PHASE_RE_RULING = "phase re-ruling"
    HELD_OUT_BATCH = "held-out batch"


class TrialEvent(str, Enum):
    """Which row this is. The log holds all three; the sheet holds the fold."""

    REGISTERED = "REGISTERED"
    RESOLVED = "RESOLVED"
    #: **Registered AFTER its result was known.** The estate produced 136
    #: measurements before this registry existed, and they consumed looks at
    #: the data whether or not anything recorded them. Excluding them would
    #: understate the pool; folding them in as `REGISTERED` would claim an
    #: ordering that did not happen.
    #:
    #: The clinical literature carries exactly this category and the same
    #: posture: trials predating the 2005 ICMJE requirement are accepted as
    #: RETROSPECTIVELY registered and must be declared as such, never
    #: presented as prospective. A retrospective row counts toward the pool
    #: and can never be mistaken for evidence that a question was asked before
    #: its answer was seen.
    REGISTERED_RETROSPECTIVELY = "REGISTERED_RETROSPECTIVELY"


#: The scorecard's eleven columns, plus the event kind the append-only log
#: needs to be replayable into them. Closed: a field absent from a row is a
#: question never asked, and that must be distinguishable from an answer of
#: None.
RECORD_FIELDS = (
    "event", "trial_id", "date", "trial_type", "strategy_id", "family",
    "instrument_bar_size", "regime_label", "cluster_id",
    "held_out_batch_id", "result_summary", "basis", "retrospective",
)

#: Shortest `basis` this module will accept.
#:
#: R1 — BASIS: **chosen a priori.** The ICMJE's own failure mode is not only a
#: missing field but a field "containing uninformative information", and a
#: registry that accepts "test" or "n/a" as provenance has the fields without
#: the guarantee. Twenty characters is roughly the shortest string that can
#: name a source or a reason rather than gesture at one. It is a floor on
#: EFFORT, not a check on truthfulness — nothing mechanical reaches that.
MIN_BASIS_LENGTH = 20


@dataclass(frozen=True)
class Trial:
    """One registered try, and its answer once it has one."""

    trial_id: str
    date: str
    trial_type: TrialType
    basis: str
    strategy_id: Optional[str] = None
    family: Optional[str] = None
    instrument_bar_size: Optional[str] = None
    regime_label: Optional[str] = None
    cluster_id: Optional[str] = None
    held_out_batch_id: Optional[str] = None
    #: None until resolved. **There is no constructor path that sets this at
    #: prospective registration** — see `register`.
    result_summary: Optional[str] = None
    #: True where the trial was registered AFTER its result was known. Counted
    #: in the pool; never evidence that a question preceded its answer.
    retrospective: bool = False

    @property
    def is_resolved(self) -> bool:
        return self.result_summary is not None

    def as_row(self, event: TrialEvent) -> dict:
        return {
            "event": event.value,
            "trial_id": self.trial_id,
            "date": self.date,
            "trial_type": self.trial_type.value,
            "strategy_id": self.strategy_id,
            "family": self.family,
            "instrument_bar_size": self.instrument_bar_size,
            "regime_label": self.regime_label,
            "cluster_id": self.cluster_id,
            "held_out_batch_id": self.held_out_batch_id,
            "result_summary": self.result_summary,
            "basis": self.basis,
            "retrospective": self.retrospective,
        }


def _validate(trial: Trial) -> None:
    if not trial.trial_id or not trial.trial_id.strip():
        raise TrialRegistryMisuse(
            "a trial without an id cannot be resolved, cited or counted twice "
            "by accident — the id is what makes the pool a pool")
    if not trial.date or not trial.date.strip():
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: a trial without a date cannot be placed before "
            "or after the batch it should have preceded, and that ordering is "
            "the entire guarantee pre-registration buys")
    if not isinstance(trial.trial_type, TrialType):
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: trial_type must be a TrialType, not "
            f"{trial.trial_type!r}. The deflation hurdle is computed from that "
            "closed list, so a free-text kind would be a trial nothing counts.")
    if len((trial.basis or "").strip()) < MIN_BASIS_LENGTH:
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: basis is shorter than {MIN_BASIS_LENGTH} "
            "characters. R1 requires the grounds in the same breath as the "
            "act, and a registry that accepts 'test' as provenance has the "
            "field without the guarantee.")


def register(path, trial: Trial) -> Trial:
    """Record a trial BEFORE its answer exists. Returns the row as written.

    **Refuses a trial that already carries a result.** That is not squeamish:
    a registration arriving with its answer is indistinguishable from a result
    being announced after the fact, which is the reporting bias the whole
    apparatus exists to price.
    """
    if trial.result_summary is not None:
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: registered with a result already attached. A "
            "trial is registered BEFORE its answer is known — that ordering is "
            "what the deflation is counting. Register it, run it, then call "
            "`resolve`.")
    _validate(trial)
    existing = {t.trial_id for t in read(path)}
    if trial.trial_id in existing:
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: already registered. Re-registering an id would "
            "let one act be counted twice or overwrite another's provenance.")
    _append(path, trial.as_row(TrialEvent.REGISTERED))
    return trial


def register_retrospectively(path, trial: Trial) -> Trial:
    """Record a trial whose result was ALREADY KNOWN when it was registered.

    **The only path that accepts a result at registration, and it brands the
    row.** For evidence the estate produced before this registry existed: those
    runs consumed looks at the data whether or not anything recorded them, so
    excluding them understates the pool, while folding them in as prospective
    would claim an ordering that did not happen.

    The clinical literature takes the same posture for trials predating the
    2005 ICMJE requirement — retrospective registration is accepted and must be
    DECLARED, never presented as prospective.

    **Requires a result.** A retrospectively registered trial with no answer is
    just an unregistered trial with a late row, and there is no reason to
    accept one.
    """
    if not (trial.result_summary or "").strip():
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: retrospective registration with no result. "
            "This path exists for evidence that already exists; a trial with "
            "no answer should be registered prospectively and then resolved.")
    _validate(trial)
    if trial.trial_id in {t.trial_id for t in read(path)}:
        raise TrialRegistryMisuse(
            f"{trial.trial_id}: already registered.")
    branded = replace(trial, retrospective=True)
    _append(path, branded.as_row(TrialEvent.REGISTERED_RETROSPECTIVELY))
    return branded


def resolve(path, trial_id: str, *, result_summary: str, date: str) -> Trial:
    """Append the answer to a trial that was registered earlier.

    Appends rather than mutates: the registration row stays, so the file
    remains a record of what was asked and when, not only of what was found.
    """
    if not (result_summary or "").strip():
        raise TrialRegistryMisuse(
            f"{trial_id}: an empty result is not a resolution. A trial that "
            "produced nothing is resolved with what it produced — 'no "
            "measurable edge' is an answer; a blank is a missing row.")
    folded = {t.trial_id: t for t in read(path)}
    if trial_id not in folded:
        raise TrialRegistryMisuse(
            f"{trial_id}: resolved but never registered. There is no path that "
            "creates a trial and fills in its answer in one act, because that "
            "path is how an unregistered result enters the pool.")
    if folded[trial_id].is_resolved:
        raise TrialRegistryMisuse(
            f"{trial_id}: already resolved as {folded[trial_id].result_summary!r}. "
            "The first answer stands; a second run of the same question is a "
            "NEW trial with its own id, and it costs one.")
    resolved = replace(folded[trial_id], result_summary=result_summary, date=date)
    _append(path, resolved.as_row(TrialEvent.RESOLVED))
    return resolved


def read(path) -> tuple:
    """Every trial, folded forward. Missing file reads as an empty pool."""
    p = Path(path)
    if not p.exists():
        return ()
    folded: dict = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        missing = set(RECORD_FIELDS) - set(row)
        if missing:
            raise TrialRegistryMisuse(
                f"row for {row.get('trial_id')!r} is missing {sorted(missing)}. "
                "Every field appears in every row carrying None; an omitted "
                "field is a question never asked and must not read as an "
                "answer of None.")
        folded[row["trial_id"]] = Trial(
            trial_id=row["trial_id"], date=row["date"],
            trial_type=TrialType(row["trial_type"]), basis=row["basis"],
            strategy_id=row["strategy_id"], family=row["family"],
            instrument_bar_size=row["instrument_bar_size"],
            regime_label=row["regime_label"], cluster_id=row["cluster_id"],
            held_out_batch_id=row["held_out_batch_id"],
            result_summary=row["result_summary"],
            retrospective=bool(row["retrospective"]))
    return tuple(folded.values())


def count(path, *, trial_type: Optional[TrialType] = None) -> int:
    """How many trials the pool holds — the `k` deflation is owed.

    **Counts REGISTERED trials, not resolved ones.** A trial that was run and
    produced nothing publishable still consumed a look at the data, and
    excluding it is precisely the selective reporting the registry exists to
    prevent.
    """
    trials = read(path)
    if trial_type is None:
        return len(trials)
    return sum(1 for t in trials if t.trial_type is trial_type)


def prospective_fraction(path) -> Optional[float]:
    """What share of the pool was registered before its answer was known.

    **The number that says how much the registry is actually buying.** A pool
    that is entirely retrospective has the fields without the guarantee, and
    the deflation it feeds is honest about COUNT while saying nothing about
    selection. None for an empty pool — zero would claim a measured absence.
    """
    trials = read(path)
    if not trials:
        return None
    return sum(1 for t in trials if not t.retrospective) / len(trials)


def unresolved(path) -> tuple:
    """Trials registered and never answered.

    Kept answerable rather than swept up: a growing unresolved list is
    evidence of abandoned searches, and abandoned searches are exactly the
    ones a selective reporter would rather not count.
    """
    return tuple(t for t in read(path) if not t.is_resolved)


def _append(path, row: dict) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({k: row[k] for k in RECORD_FIELDS},
                            ensure_ascii=False) + "\n")
