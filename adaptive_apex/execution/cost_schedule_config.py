r"""A cost schedule as a DATA ROW — validated, dated, and provenanced.

`G06 CP-COST-CONFIG` (register row; ledger addendum 363 step 5: *"`config/
cost_schedules.yaml` + wire `load_schedules`. Pin: a new instrument enters by a
data row alone, asserted by adding one in the test and resolving it with no code
change. **This is the step that satisfies 'don't fiddle with the code'.**"*)

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing.** `cost_registry.load_schedules(config)` has **zero callers**
and its whole body is `CostSchedule(**row)` — a raw kwargs splat. Nothing
validates a row, nothing parses a date, nothing requires a provenance, and
nothing stops a config row colliding with a hand-built one.

**What the system does today in its absence.** Every schedule is a hand-written
builder function in `cost_registry.py` carrying a dated provenance docstring. So
a new instrument needs a code change, which is what Hussain asked 363 to remove:
*"everytime we have a new vendor/ new instrument we don't have to fiddle with the
code too much"*.

**AND THE SPLAT IS NOT MERELY UNVALIDATED, IT IS DANGEROUS IN ONE SPECIFIC WAY.**
`CostSchedule` has eight fields defaulting to 0.0 (the per-share leg). A config
row misspelling `commission_bps` as `commision_bps` raises `TypeError` today — but
a row misspelling `commission_per_share_usd` as `commission_pershare_usd` would
*also* raise, while a row simply OMITTING it gets 0.0. **So the failure mode
config introduces is a fee leg that is silently absent**, which is the registry's
no-silent-zero rule broken by the very mechanism meant to make registration easy.

THE ESTATE'S OWN COUNTER-ARGUMENT, AND IT IS THE STRONGEST ONE
===============================================================
**The last time a cost figure went into config it became date-blind, and
CLAUDE.md pins that as a standing limitation.** `config/system.yaml` carries
`round_trip_cost_bps: 160.0` — a single UNDATED scalar which *"structurally
cannot express a schedule that changed"*, pinned by
`tests/test_cost_registry_pipeline_integration.py::
test_the_undated_config_scalar_cannot_match_a_superseded_schedule`, whose own
docstring says a June-dated decision resolves to the 80bps that applied then
while the scalar reads 160.

That is a better argument against config-as-cost-source than any external one,
because it is this system's own dated failure. **It is answered by construction
rather than by care:** `effective_from`, `effective_to` and `recorded_at` are
REQUIRED fields of every row, so a config row that cannot say when it applied
cannot be loaded at all. A row is refused, never dated by default.

THE RESEARCH THIS RESTS ON, GRADED
====================================
**[A for the pattern, and SILENT on the part that mattered] Kimball, Type 2
Slowly Changing Dimensions** (kimballgroup.com, dimensional-modeling-techniques/
type-2, read 2026-09-26). Industry-standard and decades-deployed, though a
technique rather than a replicated finding. It mandates *"a minimum of three
additional columns"* on a versioned row: a row effective date, a row expiration
date, and a current-row indicator.

  **WHAT IT SETTLES:** both date columns are required, which is why
  `effective_to` is a required KEY in the schema below even when its VALUE is
  null. A schema in which omitting the expiration means "still open" cannot
  distinguish an open row from a forgotten one.

  **WHAT IT DOES NOT SETTLE, and the first draft of this docstring claimed it
  did:** the page is **silent on whether the interval is half-open
  `[from, to)` or closed**, and silent on the open row's expiration value. So
  the half-open convention is NOT borrowed from Kimball — it is the registry's
  own, read off `CostSchedule.covers()` (`as_of < effective_from` and
  `as_of >= effective_to` both refuse), and verified against the two versioned
  pairs already registered: BTC-USD v1 ends exactly where v2 begins, and ISUS
  v1 ends exactly where v2 begins. Recorded this way because citing a source
  for a claim it does not make is the failure R1 exists to stop.

  **WHERE THIS REGISTRY DEPARTS FROM TYPE 2, DELIBERATELY:** it has no
  current-row indicator. `effective_to is None` IS the indicator, which is one
  fact in one place rather than two that can disagree — the same reason this
  estate refuses to copy a computed verdict back into a register.

A LIMITATION OF THE REGISTRY THIS BUILD FOUND AND DID NOT FIX
==============================================================
**The registry cannot express a retroactive correction.** Fowler's bitemporal
model resolves two rows with the same actual-time range and different record
times by taking the latest `recorded_at <= known_by`; `CostRegistry.resolve`
instead raises on more than one match — *"Overlapping schedules are a registry
defect, not a tie to break."* So a correction to a past schedule must be
expressed as a new NON-OVERLAPPING effective range, and a genuine
"we were wrong about June, here is what June really was" cannot be registered.

That is a resolution-semantics change and therefore a cost act, not a config
refactor. **Recorded, not fixed**, and the overlap check below is written to
match the registry's actual semantics rather than the ones it might prefer.

*Dated note, 2026-10-09 (R-COST-CORRECTIONS; the text above is left as it was
written):* the limitation is now closed IN CODE. A row declaring
`CostSchedule.corrects` restates a closed past range with a later
`recorded_at`, and `resolve` takes it only once `known_by` has reached it —
Fowler's rule, kept fail-closed: an UNDECLARED overlap still raises. It stays
unavailable FROM CONFIG, deliberately — see `schedule_from_row`.
"""
from __future__ import annotations

from dataclasses import fields as dataclass_fields
from datetime import date, datetime
from typing import Optional


class CostConfigInvalid(Exception):
    """A config row is not a schedule. Raised, never defaulted around.

    Carries the row's index and the field at fault, because a config error
    whose location is not in the message is one nobody can act on.
    """


#: Fields a row MUST declare. `effective_to` is here although its value may be
#: null: Kimball's Type 2 requires the expiration column, and a schema where
#: omission means "open" cannot tell an open row from a forgotten one.
REQUIRED_KEYS: tuple = (
    "schedule_id", "version", "venue", "account_class", "instrument_id",
    "liquidity_role", "effective_from", "effective_to", "recorded_at",
    "commission_bps", "spread_bps", "provenance",
)

#: Keys this loader consumes that are NOT `CostSchedule` fields.
NON_SCHEDULE_KEYS: tuple = ("provenance",)

#: Dates, parsed rather than trusted. `yaml.safe_load` yields `datetime.date`
#: for an unquoted ISO date and `str` for a quoted one, and both spellings
#: occur in this estate's config files, so both are accepted and nothing else
#: is.
DATE_KEYS: tuple = ("effective_from", "effective_to", "recorded_at")


def _schedule_keys() -> frozenset:
    from .cost_registry import CostSchedule
    return frozenset(f.name for f in dataclass_fields(CostSchedule))


def _parse_date(value, *, key: str, where: str) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, datetime):
        # A datetime is a date subclass, so accepting it silently would let a
        # time-of-day into a date-keyed lookup. Refused with the reason.
        raise CostConfigInvalid(
            f"{where}: {key} is a datetime ({value!r}). A schedule's dates are "
            "DATES: a fee applies for a day, not from an instant.")
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError as exc:
            raise CostConfigInvalid(
                f"{where}: {key} is not an ISO date ({value!r}): {exc}") from exc
    raise CostConfigInvalid(
        f"{where}: {key} must be an ISO date or null, got {type(value).__name__}")


def schedule_from_row(row: dict, *, index: int = 0):
    """One validated `CostSchedule`, or a raise naming what is wrong.

    **NO KEY IS IGNORED AND NO FIELD IS DEFAULTED INTO EXISTENCE.** An unknown
    key is a raise because `CostSchedule` has eight fields defaulting to 0.0: a
    misspelled per-share leg would otherwise load as a schedule that charges
    nothing for it, which is the no-silent-zero rule broken by the mechanism
    meant to make registration easy.
    """
    from .cost_registry import CostSchedule

    if not isinstance(row, dict):
        raise CostConfigInvalid(
            f"schedules[{index}] is {type(row).__name__}, not a mapping")
    where = f"schedules[{index}]"
    sid = row.get("schedule_id")
    if isinstance(sid, str) and sid:
        where = f"schedules[{index}] ({sid})"

    known = _schedule_keys() | set(NON_SCHEDULE_KEYS)
    unknown = sorted(set(row) - known)
    if unknown:
        raise CostConfigInvalid(
            f"{where}: unknown key(s) {unknown}. Not ignored, because a "
            "misspelled fee field would load as a schedule that does not "
            "charge it. Check the spelling against CostSchedule's fields.")

    # `R-COST-CORRECTIONS` (2026-10-09): `CostSchedule.corrects` lets a row set
    # an earlier one aside. From a config row that would be config OVERRIDING a
    # measured schedule, which `registry_with_config` exists to refuse (R-002:
    # two entry points, one number). A correction is a dated code act with its
    # step classified in `cost_registry.VERSION_STEPS`; config may not make one.
    if "corrects" in row:
        raise CostConfigInvalid(
            f"{where}: 'corrects' is not accepted from config. A correction sets "
            "a registered row aside, which is an override; config extends the "
            "registry and may never override it. Register a correction in code "
            "with its step in VERSION_STEPS.")

    missing = [k for k in REQUIRED_KEYS if k not in row]
    if missing:
        raise CostConfigInvalid(
            f"{where}: missing required key(s) {missing}. A schedule that "
            "cannot say when it applied, or on what basis, is not a schedule.")

    provenance = row["provenance"]
    if not isinstance(provenance, str) or not provenance.strip():
        raise CostConfigInvalid(
            f"{where}: provenance must be a non-empty string. **R1**: the "
            "basis is stated in the same breath as the figure — a primary "
            "source, or 'derived from data' naming the data, or 'chosen a "
            "priori' with the reasoning. Never blank.")

    kwargs = {k: v for k, v in row.items() if k not in NON_SCHEDULE_KEYS}
    for k in DATE_KEYS:
        kwargs[k] = _parse_date(kwargs.get(k), key=k, where=where)
    if kwargs["effective_from"] is None:
        raise CostConfigInvalid(f"{where}: effective_from may not be null")
    if kwargs["recorded_at"] is None:
        raise CostConfigInvalid(f"{where}: recorded_at may not be null")
    to = kwargs["effective_to"]
    if to is not None and to <= kwargs["effective_from"]:
        raise CostConfigInvalid(
            f"{where}: effective_to {to} is not after effective_from "
            f"{kwargs['effective_from']}. The interval is half-open "
            "[from, to), so an empty or inverted range covers no date at all "
            "and would resolve as CostScheduleAbsent rather than as an error.")

    # The provenance is not discarded: it joins the row's stated gaps, which is
    # the field `RegistryCostEstimate` already reports to a caller. A basis
    # kept only in a YAML comment is a basis no consumer can read.
    gaps = tuple(row.get("stated_gaps") or ())
    if not all(isinstance(g, str) for g in gaps):
        raise CostConfigInvalid(f"{where}: stated_gaps must be strings")
    kwargs["stated_gaps"] = (f"PROVENANCE: {provenance.strip()}",) + gaps

    try:
        return CostSchedule(**kwargs)
    except TypeError as exc:                      # pragma: no cover - guarded above
        raise CostConfigInvalid(f"{where}: {exc}") from exc


def schedules_from_config(config: dict) -> list:
    """Every row of `config["schedules"]`, validated. An absent key is empty.

    An EMPTY config is legitimate and means exactly what it says: no schedule
    is declared in data. It is the state the estate ships in, because
    registering a schedule is a measurement act and not a refactor's to take.
    """
    if config is None:
        return []
    if not isinstance(config, dict):
        raise CostConfigInvalid(
            f"cost schedule config must be a mapping, got {type(config).__name__}")
    rows = config.get("schedules")
    if rows is None:
        return []
    if not isinstance(rows, list):
        raise CostConfigInvalid(
            f"config['schedules'] must be a list, got {type(rows).__name__}")
    return [schedule_from_row(r, index=i) for i, r in enumerate(rows)]
