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

*Dated note 2026-10-17 (F05, fault CL-56).* "Recorded" above was the FORM
only: every spawn read `w_form="flat"` and the edge map's VALUES — the
spec's `edge_map` station writes *"F20.regime_weight_values (recorded, not
acted on)"* BEFORE spawn — reached no birth record; the loop computed them
at the judge and wrote them on the judged row alone. `regime_weight_values`
now rides on the frozen record: the in-sample edge-map estimate as the
caller fitted it (`creation_feedback.regime_weights`, PSR per FILTERED regime
cell, held-out refused by `edge_map` itself). `None` means NO estimate was
supplied at spawn — a stated absence, distinct from an estimate whose cells
all read CANNOT-ESTIMATE. Still not acted on: the form stays what the caller
passes, and the nested regime test station applies weights, never this module
(its module is not named here: the reach checker reads a name in prose as a
call, fault logged 2026-10-17).

THE ROUTE — HOW THE STRATEGY WAS BORN (F05: CL-42, CL-43)
============================================================
`route` is REQUIRED, with no default, and is read against
`creation_route.ROUTES` (`route-v1`): a closed, versioned vocabulary where
every entry carries the ruling that opened or shut it. The door admits an
OPEN route, refuses a SHUT or UNRULED one by name quoting its basis, and
refuses a blank. Why no default: L07 found 38,540 of 38,540 frozen records
reading one tier because a call site passed one literal for everyone; a
default route would be that defect built into the signature. The route is
frozen on the strategy and written as a FIELD of the KC4 trial row
(`trial_registry.RECORD_FIELDS_V2`), so a fold by route reads a key and
never prose. A respawn carries its predecessor's route and refuses to change
it — a re-spawn is the same rule under a new id, not a new birth.

F17's WORD, STATED (F05, fault CL-47)
======================================
`origin` takes the spec's two literals (`amos_creation_loop_v21.yaml` line
164: *"stamps: origin (mechanism-cited | lab-found)"*), and the word
"mechanism" in `mechanism-cited` is the SPEC's, meaning *the strategy cites a
published EFFECT from the known-knowns inventory* (`known_knowns.py`, the KK
contract in `edge_screen.py`). It is NOT `family_mechanism`'s structural
class (time_series / cross_sectional / event) and NOT `edge_screen`'s
`hypothesis` (the causal story a known-unknown states). `ORIGINS` below
carries the three senses in one place; renaming the literal is a §51 change
to the spec and is not taken here. The chain, in the estate's own words:
EFFECT (published, cited) → MECHANISM (causal: the hypothesis) → SHAPE
(the rule's form) → FAMILY (the rule; carries a structural MECHANISM) →
STRATEGY (the frozen spawn, born by a ROUTE).

DETERMINISM
===========
No clock — `spawned_on` is threaded in, on the standing rule. No randomness.
The only I/O is the registry append, through the registry's own guarded path.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional

from adaptive_apex.research import creation_route
from adaptive_apex.research.shape_family_map import (FamilyBinding, bind,
                                                     bind_rule)
from adaptive_apex.research.trial_registry import Trial, TrialType, register

#: R-CL-09's admissible w-forms, closed.
W_FORMS = ("flat", "volatility-scaled", "extremes-only", "binary")

#: F17's two literals (the spec's, v21 line 164) and what each MEANS — the
#: three senses of "mechanism" in this estate, stated once (CL-47).
ORIGINS = {
    "mechanism-cited": (
        "the strategy cites a PUBLISHED EFFECT from the known-knowns inventory "
        "(`known_knowns.py`; the KK contract in `edge_screen.py`). The spec's "
        "word 'mechanism' here means that citation — not `family_mechanism`'s "
        "structural class (time_series / cross_sectional / event) and not "
        "`edge_screen.hypothesis` (the causal story). Derives tier known_known."),
    "lab-found": (
        "found by the estate's own search. With a stated hypothesis (the causal "
        "mechanism, `edge_screen.hypothesis`, 20+ chars written before the test) "
        "it derives known_unknown; without one, unknown_unknown."),
}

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
    #: F05 (CL-42, CL-43): HOW the strategy was born — a name in
    #: `creation_route.ROUTES`. `spawn()` never leaves it None; None marks a
    #: record constructed directly, before the vocabulary existed.
    route: Optional[str] = None
    #: F05 (CL-56): F20's regime weight VALUES as the caller fitted them in
    #: sample (`creation_feedback.regime_weights`), recorded and not acted on.
    #: None = no estimate was supplied at spawn, a stated absence.
    regime_weight_values: Optional[Mapping] = None
    #: F88 (CL-298): the digest of the §E form record the spawn was given
    #: (`research/creation_form.digest`); None = no form was supplied.
    form_digest: Optional[str] = None

    def __post_init__(self):
        # F05 / CL-80: one record, one answer. `mechanism-cited` derives
        # known_known and nothing else does; a record built directly with the
        # two disagreeing (the side loops' pilot predecessors) is refused.
        if (self.origin == "mechanism-cited") != (self.tier == "known_known"):
            raise SpawnRefused(
                f"origin {self.origin!r} contradicts tier {self.tier!r}: the "
                "tier is derived from the origin (R-CL-05), so a record "
                "carrying both cannot say two things (CL-80)")


def _form_note(form: Mapping) -> str:
    """F88 (CL-298): the basis suffix naming the §E form, its digest and
    shadow verdict (`research/creation_form.basis_note`)."""
    from adaptive_apex.research import creation_form
    return creation_form.basis_note(form)


def _derive_tier(origin: str, mechanism_stated: bool) -> str:
    if origin == "mechanism-cited":
        return "known_known"
    return "known_unknown" if mechanism_stated else "unknown_unknown"


def cites_inventory(shape: str, family: Optional[str] = None) -> bool:
    """F05 / CL-80: can a strategy of this SHAPE, filed under this FAMILY, cite
    a published effect from the known-knowns inventory?

    `ORIGINS` defines `mechanism-cited` as exactly that citation, so this is the
    claim's own test: an inventory entry of the same shape whose family is this
    family (an entry that names no family, `carry`, binds by shape alone).
    `family=None` reads the shape's canonical family, as `bind()` files it.
    The edge screen's known_known contract (`edge_screen.ScreenRecord`) checks
    the same pair; this is that check at the spawn, where the origin is frozen.
    """
    from adaptive_apex.research import known_knowns
    from adaptive_apex.research.shape_family_map import SHAPE_TO_FAMILY
    fam = family if family is not None else SHAPE_TO_FAMILY.get(shape)
    return any(e.shape == shape and (e.family is None or e.family == fam)
               for e in known_knowns.INVENTORY)


def origin_for(shape: str, family: Optional[str] = None) -> str:
    """F05 / CL-80: the TRUTHFUL origin for a strategy of this shape and
    family — `mechanism-cited` only where it can cite an inventory effect,
    else `lab-found`. The one derivation callers use instead of a literal or
    an origin lifted from an older record (which, before L07, carried the
    `mechanism-cited` literal on every spawn)."""
    return "mechanism-cited" if cites_inventory(shape, family) else "lab-found"


def spawn(pool_path, *, strategy_id: str, spawned_on: str, shape: str,
          convention_cutoff: str, instrument: str, bar_size: str,
          origin: str, origin_reference: str, mechanism_stated: bool,
          e_fields: Mapping, route: str, w_form: str = "flat",
          respawn_of: Optional[str] = None,
          regime_label: Optional[str] = None,
          family: Optional[str] = None,
          regime_weight_values: Optional[Mapping] = None,
          form: Optional[Mapping] = None,
          registered_on: Optional[str] = None) -> SpawnedStrategy:
    """Bind, stamp, freeze, and register the one trial. R-CL-24 enforced.

    `registered_on` (F335 / CL-1415): the day this spawn is WRITTEN, the
    calling run's own day, recorded on the trial row beside `spawned_on`
    (`trial_registry.RECORD_FIELDS_V4`). A caller whose `spawned_on` is a
    DATA date (the creation loop's continuous mode keys a cell by its latest
    bar) must pass it, or every reader of the pool takes that bar date for
    the birth day. Omitted, the row says None: not recorded. It is a fact of
    the act, so a respawn never inherits it.

    `form` (F88 / CL-298, RULED, addendum 799): the §E form record
    the caller built and assessed in SHADOW (`research/creation_form.record`).
    Its digest and verdict ride on the trial's BASIS, so the registered
    identity (and the tester's spec hash over it) covers the form; it is
    frozen on the strategy as `form_digest`. It refuses nothing: an
    INCOMPLETE form spawns exactly as before. Omitted, the basis is unchanged.

    `family` (F04 / CL-30, `shape-family-map-2`): the RULE being spawned. When
    given, the binding — and so the KC4 trial row — files that rule's family,
    checked against its declared shape; omitted, the shape's canonical family
    is filed exactly as before. Before this, ten of the sixteen hunted
    families were registered under another rule's family.

    `route` (F05 / CL-42, CL-43): HOW this strategy is being born, a name in
    `creation_route.ROUTES`. Required and keyword-only; the door admits an
    OPEN route and refuses a SHUT, UNRULED, unlisted or blank one by name.

    `regime_weight_values` (F05 / CL-56): F20's values, the in-sample edge-map
    estimate the caller fitted BEFORE this call, frozen on the record and
    acted on by nothing here. Omitted, the record says no estimate was
    supplied — never a guessed flat map.
    """
    try:
        creation_route.admit(route, family=family)
    except creation_route.RouteRefused as exc:
        raise SpawnRefused(str(exc)) from None
    if origin not in ORIGINS:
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
    # F05 / CL-80: the origin is CHECKED here, at its one owner, not trusted
    # from each caller. Refusing (rather than correcting) is deliberate: a
    # silent correction would hide which caller claimed what it cannot cite.
    if origin == "mechanism-cited" and not cites_inventory(binding.shape,
                                                           binding.family):
        raise SpawnRefused(
            f"origin 'mechanism-cited' on shape {binding.shape!r} filed as "
            f"{binding.family!r}: no known-knowns inventory effect has that "
            "shape and family, so there is no published effect to cite "
            "(CL-80). Derive the origin with spawn.origin_for(shape, family).")
    tier = _derive_tier(origin, mechanism_stated)
    silent = any(str(e_fields[f]).strip() == SPEC_SILENT
                 for f in REQUIRED_E_FIELDS)

    strategy = SpawnedStrategy(
        strategy_id=strategy_id, spawned_on=spawned_on, binding=binding,
        instrument=instrument, bar_size=bar_size, origin=origin,
        origin_reference=origin_reference, tier=tier, w_form=w_form,
        e_fields=dict(e_fields), has_silent_e_field=silent,
        respawn_of=respawn_of, route=route,
        regime_weight_values=(None if regime_weight_values is None
                              else dict(regime_weight_values)),
        form_digest=(form or {}).get("digest") if form is not None else None)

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
        # F05 (CL-43): the route as a FIELD of the row, never prose.
        route=route,
        # F12 / CL-783 (I30 (3)): the weight form the strategy was FROZEN
        # with, read off the strategy (never a literal), so K02's
        # constant-field rule can see the trial row's form.
        w_form=strategy.w_form,
        # F335 / CL-1415: the day of the act, beside the day it is about.
        registered_on=registered_on,
        basis=(f"spawned from shape {binding.shape!r} via "
               f"{binding.map_version} (cutoff {binding.convention_cutoff}); "
               f"origin {origin}: {origin_reference}; tier {tier}"
               + (f"; respawn of {respawn_of}" if respawn_of else "")
               + (_form_note(form) if form is not None else ""))))
    return strategy


def respawn(pool_path, *, predecessor: SpawnedStrategy, new_strategy_id: str,
            spawned_on: str, **changes) -> SpawnedStrategy:
    """The ONLY way anything about a spawned strategy changes.

    R-CL-22: any change to window, bar size or parameter is a NEW spawn under
    a NEW id and a new counted trial. The predecessor is cited (R-CL-20), the
    new id must differ, and anything not overridden carries forward.

    F05 (CL-43): the ROUTE carries forward and cannot be overridden — a
    respawn is the same rule under a new id, not a new birth. A predecessor
    constructed before `route-v1` (its `route` is None) must be given one in
    `changes`, truthfully, by the caller who knows how it was born.
    `regime_weight_values` carries forward unless the respawn fits its own
    (a respawn is a new look, F06).
    """
    if new_strategy_id == predecessor.strategy_id:
        raise SpawnRefused(
            "a respawn under the SAME id is an amendment wearing a spawn's "
            "clothes; the whole point of the new id is that it costs a trial")
    if (predecessor.route is not None and "route" in changes
            and changes["route"] != predecessor.route):
        raise SpawnRefused(
            f"a respawn cannot change its route ({predecessor.route!r} -> "
            f"{changes['route']!r}): it is the same rule under a new id, and "
            "how it was born is a fact about the predecessor (CL-43)")
    merged = dict(
        shape=predecessor.binding.shape,
        convention_cutoff=predecessor.binding.convention_cutoff,
        instrument=predecessor.instrument, bar_size=predecessor.bar_size,
        origin=predecessor.origin,
        origin_reference=predecessor.origin_reference,
        mechanism_stated=predecessor.tier != "unknown_unknown",
        e_fields=dict(predecessor.e_fields), w_form=predecessor.w_form,
        regime_weight_values=predecessor.regime_weight_values)
    if predecessor.route is not None:
        merged["route"] = predecessor.route
    # F04: a respawn is the same RULE under a new id. A predecessor bound
    # under version 2 carries its rule's family forward; one bound under
    # version 1 keeps version 1's shape-only filing (F19 pins it).
    if predecessor.binding.map_version != "shape-family-map-1":
        merged["family"] = predecessor.binding.family
    merged.update(changes)
    return spawn(pool_path, strategy_id=new_strategy_id,
                 spawned_on=spawned_on,
                 respawn_of=predecessor.strategy_id, **merged)
