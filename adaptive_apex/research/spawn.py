"""Spawn — the freeze point. After this, nothing changes but the record.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spec's spawn node binds the
family convention, instrument, bar size and regime weights; stamps origin,
tier and timestamp; writes ONE KC4 trial entry; and freezes. Nothing
implemented it — strategies entered the estate by session judgement, which is
how 74 of them came to be tested as the wrong KIND of rule.

WHAT FREEZING MEANS HERE, CONCRETELY
=====================================
`SpawnedStrategy` is a frozen dataclass whose every field is set in this one
act. There is no setter, no amend path, and no re-spawn-in-place:
**R-CL-22 — the pilot permits NO parameter change; any change to window, bar
size or parameter is a NEW spawn under a NEW id, and a new counted trial.**
`respawn()` below is that path, and it requires the predecessor's id so the
lineage is a chain rather than a claim (R-CL-20: a retired strategy returns
only as a new spawn citing the old row).

THE STATION'S CHECKLIST FIELDS, ENFORCED (R-CL-24)
====================================================
The v23 spec's `checklist_fields_by_station.spawn` requires E9-E16 complete,
the E15a convention cited, F17 origin, F18 tier, F19 binding, F20 w-form, and
the timestamp — and R-CL-24 rules that *"a strategy cannot leave a station
until every checklist field owned by that station is written — a concrete
value with R1 provenance, or SPEC SILENT. The runner refuses to advance on a
blank."* So `spawn()` refuses a blank in any required field. `SPEC SILENT` is
an admissible VALUE for the E-fields a convention would normally fill — the
strategy advances but is barred from `passed` while any E-field is silent
(that bar is the scorecard's to enforce; the flag is recorded here).

F17/F18, AND WHY THE TIER IS DERIVED
=====================================
R-CL-05 fixes the tiers and the spec fixes the derivation: mechanism-cited →
known_known; lab-found with a stated mechanism → known_unknown; lab-found
without one → unknown_unknown. The tier is therefore COMPUTED from origin and
mechanism rather than accepted as an argument — a caller who could pass
`tier="known_known"` for a mechanism-free lab find would be upgrading its own
deflation hurdle. R-CL-05 also rules the tier cannot be RAISED after spawn
except by a ruling citing new evidence; freezing makes lowering impossible
too, which is the conservative side of the same coin.

THE ONE TRIAL
==============
Every spawn registers exactly one PROSPECTIVE trial in the KC4 pool — the
strategy's own episode, registered before any result exists (the registry
refuses a registration carrying a result, so this ordering is enforced, not
promised). The trial id IS the strategy id, so the pool and the scorecard can
never disagree about which act a row belongs to.

W(REGIME): RECORDED, NOT ACTED ON
==================================
The spec's spawn node: *"binds ... regime weights (recorded, not acted on
here)"*. The w-form is one of R-CL-09's cases — flat, volatility-scaled,
extremes-only, or {0,1} — recorded as a string. The default is flat; a
non-default form arriving at spawn is fine (it is pre-registered before
data), but no weight is APPLIED here. Application is the nested test's job.

DETERMINISM
===========
No clock — `spawned_on` is threaded in, on the standing rule. No randomness.
The only I/O is the registry append, through the registry's own guarded path.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional

from adaptive_apex.research.shape_family_map import (FamilyBinding, bind,
                                                     bind_rule)
from adaptive_apex.research.trial_registry import Trial, TrialType, register

#: R-CL-09's admissible w-forms, closed.
W_FORMS = ("flat", "volatility-scaled", "extremes-only", "binary")

#: The E-fields spawn owns per checklist_fields_by_station. E14 benchmark and
#: E15 sweep ride with the convention; E16 duplicate-of is the scorecard's.
REQUIRED_E_FIELDS = ("E9_entry", "E10_exit", "E11_holding", "E12_lookback",
                     "E13_sizing", "E14_benchmark")

SPEC_SILENT = "SPEC SILENT"


class SpawnRefused(Exception):
    """The station refuses to let the strategy advance. R-CL-24."""


@dataclass(frozen=True)
class SpawnedStrategy:
    """One frozen strategy. Every field set in one act; none ever changes."""

    strategy_id: str
    spawned_on: str
    #: F19 — the binding, carrying the map version and convention cutoff.
    binding: FamilyBinding
    instrument: str
    bar_size: str
    #: F17 — "mechanism-cited" with a citation, or "lab-found" with a trial id.
    origin: str
    origin_reference: str
    #: F18 — DERIVED, never supplied. See the module docstring.
    tier: str
    #: F20's form — recorded, not acted on.
    w_form: str
    #: E9-E14, each a concrete value or SPEC SILENT.
    e_fields: Mapping
    #: True where any E-field is SPEC SILENT — bars `passed` at the scorecard.
    has_silent_e_field: bool
    #: The predecessor this spawn cites, where it is a re-spawn (R-CL-20).
    respawn_of: Optional[str] = None


def _derive_tier(origin: str, mechanism_stated: bool) -> str:
    if origin == "mechanism-cited":
        return "known_known"
    return "known_unknown" if mechanism_stated else "unknown_unknown"


def spawn(pool_path, *, strategy_id: str, spawned_on: str, shape: str,
          convention_cutoff: str, instrument: str, bar_size: str,
          origin: str, origin_reference: str, mechanism_stated: bool,
          e_fields: Mapping, w_form: str = "flat",
          respawn_of: Optional[str] = None,
          regime_label: Optional[str] = None,
          family: Optional[str] = None) -> SpawnedStrategy:
    """Bind, stamp, freeze, and register the one trial. R-CL-24 enforced.

    `family` (F04 / CL-30, `shape-family-map-2`): the RULE being spawned. When
    given, the binding — and so the KC4 trial row — files that rule's family,
    checked against its declared shape; omitted, the shape's canonical family
    is filed exactly as before. Before this, ten of the sixteen hunted
    families were registered under another rule's family.
    """
    if origin not in ("mechanism-cited", "lab-found"):
        raise SpawnRefused(
            f"origin {origin!r} is neither mechanism-cited nor lab-found "
            "(R-CL-04); a strategy with no origin is a strategy nobody can "
            "defend")
    if not (origin_reference or "").strip():
        raise SpawnRefused(
            "origin without a reference: mechanism-cited needs its citation, "
            "lab-found needs its trial id. F17 is never blank.")
    if w_form not in W_FORMS:
        raise SpawnRefused(
            f"w_form {w_form!r} is not one of R-CL-09's cases {W_FORMS}; a "
            "free-text form is a regime response nobody pre-registered")
    if not (strategy_id or "").strip() or not (spawned_on or "").strip():
        raise SpawnRefused("a spawn without an id and a date cannot be frozen")
    if not (instrument or "").strip() or not (bar_size or "").strip():
        raise SpawnRefused(
            "instrument and bar size are bound AT spawn (single bar size per "
            "strategy, ref R-BV-1); blank is not a binding")

    missing = [f for f in REQUIRED_E_FIELDS
               if not str(e_fields.get(f, "") or "").strip()]
    if missing:
        raise SpawnRefused(
            f"blank E-fields {missing}: R-CL-24 — the runner refuses to "
            "advance on a blank. A field a convention cannot fill is written "
            f"as {SPEC_SILENT!r}, which is a value, not an absence.")

    binding = (bind(shape, convention_cutoff=convention_cutoff)
               if family is None else
               bind_rule(shape, family=family,
                         convention_cutoff=convention_cutoff))
    tier = _derive_tier(origin, mechanism_stated)
    silent = any(str(e_fields[f]).strip() == SPEC_SILENT
                 for f in REQUIRED_E_FIELDS)

    strategy = SpawnedStrategy(
        strategy_id=strategy_id, spawned_on=spawned_on, binding=binding,
        instrument=instrument, bar_size=bar_size, origin=origin,
        origin_reference=origin_reference, tier=tier, w_form=w_form,
        e_fields=dict(e_fields), has_silent_e_field=silent,
        respawn_of=respawn_of)

    # The one trial — PROSPECTIVE by construction: the registry refuses a
    # registration carrying a result, so the ordering is enforced here rather
    # than promised.
    # F06 (CL-55): `regime_label` is `trial_registry.join_regime_label` over
    # the in-sample window the strategy will be piloted and judged on — the
    # regimes this trial looks at. It is not frozen on the strategy: a
    # respawn passes its own, because a respawn is a new look.
    register(pool_path, Trial(
        trial_id=strategy_id, date=spawned_on, trial_type=TrialType.EPISODE,
        strategy_id=strategy_id, family=binding.family,
        instrument_bar_size=f"{instrument} {bar_size}",
        regime_label=regime_label,
        basis=(f"spawned from shape {binding.shape!r} via "
               f"{binding.map_version} (cutoff {binding.convention_cutoff}); "
               f"origin {origin}: {origin_reference}; tier {tier}"
               + (f"; respawn of {respawn_of}" if respawn_of else ""))))
    return strategy


def respawn(pool_path, *, predecessor: SpawnedStrategy, new_strategy_id: str,
            spawned_on: str, **changes) -> SpawnedStrategy:
    """The ONLY way anything about a spawned strategy changes.

    R-CL-22: any change to window, bar size or parameter is a NEW spawn under
    a NEW id and a new counted trial. The predecessor is cited (R-CL-20), the
    new id must differ, and anything not overridden carries forward.
    """
    if new_strategy_id == predecessor.strategy_id:
        raise SpawnRefused(
            "a respawn under the SAME id is an amendment wearing a spawn's "
            "clothes; the whole point of the new id is that it costs a trial")
    merged = dict(
        shape=predecessor.binding.shape,
        convention_cutoff=predecessor.binding.convention_cutoff,
        instrument=predecessor.instrument, bar_size=predecessor.bar_size,
        origin=predecessor.origin,
        origin_reference=predecessor.origin_reference,
        mechanism_stated=predecessor.tier != "unknown_unknown",
        e_fields=dict(predecessor.e_fields), w_form=predecessor.w_form)
    # F04: a respawn is the same RULE under a new id. A predecessor bound
    # under version 2 carries its rule's family forward; one bound under
    # version 1 keeps version 1's shape-only filing (F19 pins it).
    if predecessor.binding.map_version != "shape-family-map-1":
        merged["family"] = predecessor.binding.family
    merged.update(changes)
    return spawn(pool_path, strategy_id=new_strategy_id,
                 spawned_on=spawned_on,
                 respawn_of=predecessor.strategy_id, **merged)
