"""L07 `CR-SPAWN-PROVENANCE` (faults CL-80, CL-81, ledger addendum 595) — a
frozen spawn record says what actually produced the strategy.

THE GAP THESE TESTS PIN. `scripts/loop_background.py` built a `ScreenRecord`
carrying each family's true tier and its OWN hypothesis, then passed
`origin="mechanism-cited"` for every family and Faber's hypothesis for every
known-unknown. Measured 2026-10-06
(`scripts/measure_spawn_provenance.py`): **38,540 of 38,540** frozen records
read `tier known_known` while the loop's own progress rows read `known_unknown`
12,928 / `known_known` 6,152; **23,406** records cite Faber, **13,924** of them
on a shape that is not `ma_cross`.

WHY THE ORIGIN AND NOT THE TIER. `R-CL-05` (addendum 111): *"the tier is
DERIVED and cannot be supplied ... A caller who could pass `tier=` would upgrade
its own deflation hurdle; the parameter does not exist, and a test pins the
signature."* This file is that test, extended: the fix passes a truthful ORIGIN,
and the ruling it is governed by is pinned so the fix cannot quietly re-open it.

WHY IT IS ENGINEERING'S AND NOT A RULING. `known_known` carries 0.50 of the
research budget against `known_unknown`'s 0.35, so the old literal claimed the
MORE favourable tier. The correction is self-penalising — the opposite of the
gaming R-CL-05 guards against — and
`test_no_family_is_frozen_into_a_larger_budget_share` asserts the direction
rather than trusting it.

WHAT IS DELIBERATELY NOT HERE. No new Trial field: `RECORD_FIELDS` is a closed
set whose own docstring says a further member *"would be a governance act"*, so
CL-43's groupable-route key stays open. The 38,540 records already on disk keep
their wrong prose — rewriting a registered trial's basis is the outcome
switching the registry exists to prevent.
"""

from __future__ import annotations

import ast
import os
from pathlib import Path

import pytest

from adaptive_apex.research import known_knowns
from adaptive_apex.research.spawn import SpawnRefused, _derive_tier, spawn
from adaptive_apex.research.tier_budget import OPENING_SPLIT
from adaptive_apex.research.trial_registry import RECORD_FIELDS, read

REPO = Path(__file__).resolve().parents[1]
LOOP_SRC = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")


def _loop_tables() -> dict:
    """`EFFECTS`, `KU_HYPS` and `FABER_HYP`, read from the loop by AST.

    Importing `loop_background` would start a sweep; these are module-level
    literals, so they are evaluated alone.
    """
    tree = ast.parse(LOOP_SRC)
    want = {"EFFECTS", "KU_HYPS", "FABER_HYP", "E_COMMON", "E_FIELDS"}
    out: dict = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and getattr(node.targets[0], "id", None) in want:
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    return out


TABLES = _loop_tables()


def _truth(eff_name: str) -> tuple:
    """(tier, hypothesis) as the loop's own tables state it."""
    if eff_name == "faber_sma":
        return "known_unknown", TABLES["FABER_HYP"]
    if eff_name in TABLES["KU_HYPS"]:
        return "known_unknown", TABLES["KU_HYPS"][eff_name][2]
    eff = known_knowns.by_name(eff_name)
    return "known_known", eff.citation


# ------------------------------------------------- R-CL-05 is still in force
def test_the_tier_cannot_be_supplied():
    """Addendum 111's own pin, kept: the parameter does not exist."""
    import inspect
    assert "tier" not in inspect.signature(spawn).parameters


def test_the_ruled_derivation_is_unchanged():
    assert _derive_tier("mechanism-cited", True) == "known_known"
    assert _derive_tier("mechanism-cited", False) == "known_known"
    assert _derive_tier("lab-found", True) == "known_unknown"
    assert _derive_tier("lab-found", False) == "unknown_unknown"


def test_an_origin_outside_the_ruled_vocabulary_is_refused():
    with pytest.raises(SpawnRefused):
        spawn("unused.jsonl", strategy_id="X", spawned_on="2026-10-06",
              shape="trend", convention_cutoff="2026-08-25",
              instrument="BTC-USD.CC", bar_size="1d", origin="made-up",
              origin_reference="x" * 30, mechanism_stated=True, e_fields={},
              route="harness")


def test_the_closed_record_set_is_untouched():
    """A provenance key of its own would be a governance act — CL-43 stays
    open, deliberately.

    *Dated note 2026-10-17 (F05, CL-43 folded).* The record set version 1 is
    still untouched: no `origin` or `tier` key, `event` first, `basis` present.
    What changed is that the registry gained a SECOND version
    (`RECORD_FIELDS_V2`) carrying exactly one more key, `route` — CL-43's
    record half, which the fault row itself marked engineering's ("no for the
    record"). The tier and origin stay prose in `basis`, by this test's own
    reasoning: a tier key would be a governance act (R-CL-05)."""
    from adaptive_apex.research.trial_registry import RECORD_FIELDS_V2
    assert "origin" not in RECORD_FIELDS and "tier" not in RECORD_FIELDS
    assert RECORD_FIELDS[0] == "event" and "basis" in RECORD_FIELDS
    assert RECORD_FIELDS_V2 == RECORD_FIELDS + ("route",)
    assert "origin" not in RECORD_FIELDS_V2 and "tier" not in RECORD_FIELDS_V2


# ------------------------------------------------------- the loop's call site
def test_the_loop_derives_the_origin_from_the_screen_record():
    """Pinned on the source: the spawn is built inline in `main()`.

    The screen record owns the provenance; the call must read it rather than
    re-derive or assert it.
    """
    assert 'origin = ("mechanism-cited" if srec.tier == "known_known"' in LOOP_SRC
    assert 'else "lab-found")' in LOOP_SRC
    assert "basis = (srec.hypothesis" in LOOP_SRC
    assert "origin=origin," in LOOP_SRC
    # and the two literals that were the fault are gone from the call
    assert 'bar_size=hunt_iv, origin="mechanism-cited"' not in LOOP_SRC
    assert "FABER_HYP if tier ==" not in LOOP_SRC


def test_the_tier_rule_has_one_derivation_in_the_sweep():
    """It was written out five times; the duplicate beside the spawn is struck.

    `eff_name` is bound only by the sweep's own `for`, so the removal was
    provably a no-op — asserted here rather than asserted in prose.
    """
    tree = ast.parse(LOOP_SRC)
    binds = [n.lineno for n in ast.walk(tree)
             if isinstance(n, ast.Name) and n.id == "tier"
             and isinstance(n.ctx, ast.Store)]
    assert len(binds) == 1, f"tier is assigned at {sorted(set(binds))}"
    eff_binds = [n.lineno for n in ast.walk(tree)
                 if isinstance(n, ast.Name) and n.id == "eff_name"
                 and isinstance(n.ctx, ast.Store)]
    assert len(set(eff_binds)) == 1, sorted(set(eff_binds))


# --------------------------------------------- the record, through the shipped spawn
#: family -> the six E-fields, from the loop's own tables. R-CL-24 refuses a
#: blank E-field, so a provenance test that passed `{}` would be refused by the
#: station before it could say anything about provenance.
def _e_fields(family: str) -> dict:
    return {**TABLES["E_COMMON"], **TABLES["E_FIELDS"][family]}


def _spawn_family(pool, eff_name, family, n):
    tier, hyp = _truth(eff_name)
    origin = "mechanism-cited" if tier == "known_known" else "lab-found"
    return spawn(pool, strategy_id=f"S-T-{n:04d}", spawned_on="2026-10-06",
                 shape="trend", convention_cutoff="2026-08-25",
                 instrument="BTC-USD.CC", bar_size="1d", origin=origin,
                 origin_reference=f"background sweep; screen SCREEN-T-01; {hyp}",
                 mechanism_stated=True, e_fields=_e_fields(family),
                 route="harness")


#: family for each effect name, so a test can reach its E-fields
FAMILY_OF = {e: f for e, f in TABLES["EFFECTS"]}


@pytest.mark.parametrize("eff_name", [e for e, _ in TABLES["EFFECTS"]])
def test_every_family_freezes_the_tier_its_own_tables_state(tmp_path, eff_name):
    pool = str(tmp_path / "pool.jsonl")
    s = _spawn_family(pool, eff_name, FAMILY_OF[eff_name], 1)
    want_tier, want_hyp = _truth(eff_name)
    assert s.tier == want_tier, (eff_name, s.tier, want_tier)
    assert want_hyp[:40] in s.origin_reference, eff_name


def test_no_family_is_frozen_into_a_larger_budget_share(tmp_path):
    """THE DIRECTION, asserted. R-CL-05's hazard is a caller claiming a better
    position; `known_known` is 0.50 against `known_unknown`'s 0.35."""
    pool = str(tmp_path / "pool.jsonl")
    for n, (eff_name, family) in enumerate(TABLES["EFFECTS"], start=1):
        s = _spawn_family(pool, eff_name, family, n)
        want_tier, _ = _truth(eff_name)
        assert OPENING_SPLIT[s.tier] <= OPENING_SPLIT[want_tier], (
            f"{eff_name}: frozen {s.tier} ({OPENING_SPLIT[s.tier]}) against a "
            f"true {want_tier} ({OPENING_SPLIT[want_tier]})")


def test_only_faber_sma_cites_faber(tmp_path):
    """CL-81's whole content: 23,406 records cited a moving-average paper,
    13,924 of them on shapes that are not `ma_cross`."""
    pool = str(tmp_path / "pool.jsonl")
    citing = []
    for n, (eff_name, family) in enumerate(TABLES["EFFECTS"], start=1):
        s = _spawn_family(pool, eff_name, family, n)
        if "Faber" in s.origin_reference:
            citing.append(eff_name)
    assert citing == ["faber_sma"], citing


def test_the_widened_families_each_carry_their_OWN_hypothesis(tmp_path):
    """Ten families, ten different hypotheses — not one borrowed."""
    pool = str(tmp_path / "pool.jsonl")
    refs = {}
    for n, eff_name in enumerate(TABLES["KU_HYPS"], start=1):
        s = _spawn_family(pool, eff_name, FAMILY_OF[eff_name], n)
        refs[eff_name] = s.origin_reference
    assert len(set(refs.values())) == len(refs), "two families share a reference"
    for eff_name, ref in refs.items():
        assert TABLES["KU_HYPS"][eff_name][2][:40] in ref, eff_name


def test_the_tier_reaches_disk_in_the_basis_and_says_the_same_thing(tmp_path):
    """The frozen tier's only route to disk is the Trial's `basis` prose, which
    is why a field grep over the pool finds no `tier` key at all."""
    pool = str(tmp_path / "pool.jsonl")
    s = _spawn_family(pool, "stoch_rsi", FAMILY_OF["stoch_rsi"], 1)
    rows = list(read(pool))
    assert len(rows) == 1
    assert f"tier {s.tier}" in rows[0].basis
    assert "origin lab-found" in rows[0].basis
    assert TABLES["KU_HYPS"]["stoch_rsi"][2][:30] in rows[0].basis


def test_one_spawn_registers_exactly_one_trial(tmp_path):
    """The fix must not re-register anything: the pool's trial count is a
    function of spawns alone, or the pre-registration count is corrupted."""
    pool = str(tmp_path / "pool.jsonl")
    for n, (eff_name, family) in enumerate(TABLES["EFFECTS"], start=1):
        _spawn_family(pool, eff_name, family, n)
    ids = [t.trial_id for t in read(pool)]
    assert len(ids) == len(TABLES["EFFECTS"]) == len(set(ids))
