"""Every `config.py` getter, pinned to its behaviour BEFORE the G3 refactor.

**Written and made green against the UNREFACTORED getters, deliberately, and
this ordering is the whole point of the file** (operator amendment 1,
2026-08-13). A snapshot taken after a refactor pins whatever the refactor did,
including whatever it broke; a snapshot taken before pins what the system
actually did and turns the refactor into something checkable.

Milestone 14's G3 build moves the literal defaults out of the seven getters
and into `runtime/config_resolution.CONFIG_KEYS`, so that a value's PRESENCE
in the file can be distinguished from its absence — see that module's
docstring for why that distinction is the point. Every getter keeps its
signature, its return types and its edge-case behaviour exactly. This file is
what "exactly" means.

The expectations below are not hand-written guesses. They were computed by
running each getter against each config on 2026-08-13, before any line of
`config.py` was touched, and transcribed.

TWO CASES HERE ARE NOT ROUTINE COVERAGE
---------------------------------------
`test_the_cost_block_is_selected_whole_not_key_by_key` pins the semantics that
**caught a real defect in the replacement key table before it shipped**. The
first draft modelled cost keys as per-key ordered lookup paths — try
`gates.costs.account_class`, fall back to `costs.account_class`. That is NOT
what `config.py:134-135` does: it selects the BLOCK (`gates.costs`, else
top-level `costs`) and then reads every leaf from whichever block won. With
`gates.costs` present but carrying only `round_trip_cost_bps`, the real code
returns the LITERAL default for `account_class` and never consults the
top-level block; the per-key draft would have returned the top-level value.
A silent behaviour change in cost resolution is R-002's neighbourhood, and it
was caught here rather than in production because this file was written first.

`test_removing_the_cost_key_silently_halves_the_round_trip_assumption` pins
the hazard the operator registered as a finding on 2026-08-13: `system.yaml`
declares 160.0, the literal fallback is 80.0, and the two are indistinguishable
at the call site. This test does not fix that — it makes it impossible to
change it without noticing.
"""

import pytest

from adaptive_apex.config import (
    get_compliance_config,
    get_cost_config,
    get_data_integrity_config,
    get_economics_config,
    get_governance_config,
    get_strategy_config,
    get_traded_universe,
    load_yaml,
)


# ═══════════════════════════════════════════════════════════ the fixtures

EMPTY: dict = {}
GATES_EMPTY = {"gates": {}}
COSTS_TOPLEVEL_ONLY = {
    "costs": {"round_trip_cost_bps": 11.0, "account_class": "x",
              "placeholder_notional_usd": 7.0}}
COSTS_BOTH = {
    "gates": {"costs": {"round_trip_cost_bps": 22.0}},
    "costs": {"round_trip_cost_bps": 11.0, "account_class": "x",
              "placeholder_notional_usd": 7.0}}
NONE_VALUED = {"governance": {"gates_passed": None},
               "compliance": {"surfaces": None, "traded_universe": None}}
EMPTY_LISTS = {"governance": {"gates_passed": []},
               "compliance": {"surfaces": [], "traded_universe": []}}


# ═══════════════════════════════════════════ the defaults, on an empty config

DEFAULT_ECONOMICS = {
    # `min_edge_to_cost` 3.5 -> 2.0 and `edge_realization_haircut`
    # 0.25 -> 0.5, R-ECON-1 (Hussain, 2026-08-21). Effective bar
    # 14x -> 4x round-trip cost.
    "enabled": True, "min_net_edge_bps": 25.0, "min_edge_to_cost": 2.0,
    "min_confidence": 0.55, "require_long_direction": True,
    "edge_realization_haircut": 0.5, "use_realistic_edge_gate": True}
DEFAULT_DATA_INTEGRITY = {
    "stale_bar_multiplier": 2.0, "outlier_sigma": 6.0, "required_fields": ()}
DEFAULT_STRATEGY = {
    "active": "trend_breakout_v1", "available": ["trend_breakout_v1"]}
DEFAULT_GOVERNANCE = {
    "program_stage": 0, "environment": "LOCAL", "authority_held": "A1",
    "action_level": "Research", "gates_passed": []}
DEFAULT_COMPLIANCE = {
    "claim": "NONE", "audience": "ENGINEERING", "external_capital": False,
    "surfaces": [], "traded_universe": ()}
DEFAULT_COST = {
    "round_trip_cost_bps": 80.0, "account_class": "retail_spot",
    "placeholder_notional_usd": 1000.0}


@pytest.mark.parametrize("cfg", [EMPTY, GATES_EMPTY],
                         ids=["empty", "gates_present_but_empty"])
def test_every_getter_returns_its_literal_defaults_on_an_absent_block(cfg):
    """An absent block and an empty `gates:` block behave identically.

    Both must, because `cfg.get("gates", {}).get("economics", {})` cannot tell
    them apart — and after the refactor a block-path lookup must not start to.
    """
    assert get_economics_config(cfg) == DEFAULT_ECONOMICS
    assert get_data_integrity_config(cfg) == DEFAULT_DATA_INTEGRITY
    assert get_strategy_config(cfg) == DEFAULT_STRATEGY
    assert get_governance_config(cfg) == DEFAULT_GOVERNANCE
    assert get_compliance_config(cfg) == DEFAULT_COMPLIANCE
    assert get_cost_config(cfg) == DEFAULT_COST
    assert get_traded_universe(cfg) == frozenset()


def test_the_real_system_yaml_resolves_to_exactly_these_values():
    """The live config, pinned. Anything that moves these moves what Apex
    trades on, and should have to say so in a diff of this file."""
    cfg = load_yaml("config/system.yaml")
    assert get_economics_config(cfg) == DEFAULT_ECONOMICS
    assert get_data_integrity_config(cfg) == {
        "stale_bar_multiplier": 2.0, "outlier_sigma": 6.0,
        "required_fields": ("ts", "symbol", "venue", "close_d", "spread_bps",
                            "volume_4h")}
    assert get_strategy_config(cfg) == {
        "active": "trend_breakout_v1",
        "available": ["trend_breakout_v1", "mean_reversion_v2",
                      "ema_regime_v3"]}
    assert get_governance_config(cfg) == DEFAULT_GOVERNANCE
    # `traded_universe` EXPANDED 2026-08-20, ratified by Hussain: BTC-USD
    # alone -> BTC-USD and XRP-USD. This pin firing is the mechanism working —
    # it forced the expansion to state itself in a diff of this file, which is
    # what the docstring above asks of it. XRP-USD is DERIVED (lowest measured
    # correlation to BTC across §8's Group A) and screened CONDITIONAL/S4,
    # never APPROVED. Predictions were recorded before the edit in
    # artifacts/traded_universe_expansion_predictions_2026-08-20.md.
    assert get_compliance_config(cfg) == {
        "claim": "NONE", "audience": "ENGINEERING", "external_capital": False,
        "surfaces": [], "traded_universe": ("BTC-USD", "XRP-USD")}
    assert get_cost_config(cfg) == {
        "round_trip_cost_bps": 160.0, "account_class": "retail_spot",
        "placeholder_notional_usd": 1000.0}
    assert get_traded_universe(cfg) == frozenset({"BTC-USD", "XRP-USD"})


def test_the_governance_and_compliance_defaults_are_the_weakest_position():
    """Not a restatement of the case above — an assertion about WHICH values
    the defaults are, which is a safety property rather than an accident.

    A missing governance block must not confer authority and a missing
    compliance block must not declare a Sharia claim. Both are stated in
    `config.py`'s own docstrings as deliberate; pinned here so a refactor of
    where the literals live cannot quietly strengthen either.
    """
    gov = get_governance_config(EMPTY)
    assert (gov["program_stage"], gov["authority_held"], gov["environment"]) \
        == (0, "A1", "LOCAL")
    assert gov["gates_passed"] == []

    comp = get_compliance_config(EMPTY)
    assert (comp["claim"], comp["audience"]) == ("NONE", "ENGINEERING")
    assert comp["external_capital"] is False
    assert comp["traded_universe"] == ()


def test_the_cost_block_is_selected_whole_not_key_by_key():
    """`gates.costs` present means the top-level `costs` block is NOT consulted.

    See this module's docstring: the first draft of the replacement key table
    got this wrong, and this case is what found it. With `gates.costs` holding
    only `round_trip_cost_bps`, the other two keys resolve to their LITERAL
    defaults — not to the top-level block's values, which are ignored entirely.
    """
    assert get_cost_config(COSTS_BOTH) == {
        "round_trip_cost_bps": 22.0,       # from gates.costs
        "account_class": "retail_spot",    # literal default, NOT "x"
        "placeholder_notional_usd": 1000.0}  # literal default, NOT 7.0


def test_the_top_level_cost_block_is_the_fallback_when_gates_costs_is_absent():
    """The other half of the same selection rule."""
    assert get_cost_config(COSTS_TOPLEVEL_ONLY) == {
        "round_trip_cost_bps": 11.0, "account_class": "x",
        "placeholder_notional_usd": 7.0}


@pytest.mark.parametrize("cfg", [NONE_VALUED, EMPTY_LISTS],
                         ids=["key_present_valued_none", "key_present_empty"])
def test_the_or_idiom_flattens_none_and_empty_to_the_same_result(cfg):
    """`list(x or [])` makes a present-but-null key indistinguishable from an
    absent one, at the getter's boundary.

    Pinned because the G3 module CAN tell them apart and must not start
    changing what the getters return on the strength of it. The new
    distinction lives in the config identity, where it is evidence; it does
    not reach these return values, where it would be a behaviour change.
    """
    assert get_governance_config(cfg)["gates_passed"] == []
    assert get_compliance_config(cfg)["surfaces"] == []
    assert get_compliance_config(cfg)["traded_universe"] == ()
    assert get_traded_universe(cfg) == frozenset()


def test_removing_the_cost_key_silently_halves_the_round_trip_assumption():
    """THE REGISTERED HAZARD, pinned (operator ruling 3, 2026-08-13).

    `config/system.yaml:136` declares 160.0. Delete that one key and Apex
    resolves 80.0 — half the assumed round-trip cost — which changes what the
    economics gate admits, and nothing at the call site says a default was
    used. This test asserts the hazard EXISTS; it is not a claim that it is
    acceptable. It should start failing and be retired deliberately if the
    getter is ever made to refuse or announce a defaulted cost.
    """
    import copy
    cfg = load_yaml("config/system.yaml")
    assert get_cost_config(cfg)["round_trip_cost_bps"] == 160.0

    without = copy.deepcopy(cfg)
    del without["gates"]["costs"]["round_trip_cost_bps"]
    assert get_cost_config(without)["round_trip_cost_bps"] == 80.0
    # And the getter's own return value carries no trace of the substitution.
    assert set(get_cost_config(without)) == set(get_cost_config(cfg))


def test_required_fields_is_an_empty_tuple_when_absent_which_the_pipeline_rejects():
    """The one default that is not a usable value, and is not meant to be.

    `pipeline.py:104-109` treats this empty tuple as a configuration ERROR and
    refuses to construct, because a field validator with no fields passes
    everything while looking like a gate. Pinned so the refactor cannot turn
    the empty tuple into some more 'helpful' default.
    """
    assert get_data_integrity_config(EMPTY)["required_fields"] == ()
    assert isinstance(get_data_integrity_config(EMPTY)["required_fields"], tuple)


@pytest.mark.parametrize("cfg,getter", [
    ({"gates": {"costs": None}}, get_cost_config),
    ({"gates": None}, get_cost_config),
    ({"gates": {"economics": None}}, get_economics_config),
    ({"governance": None}, get_governance_config),
], ids=["gates.costs_null", "gates_null", "gates.economics_null",
        "governance_null"])
def test_a_null_block_raises_rather_than_defaulting(cfg, getter):
    """A block written in the file as `costs:` with nothing under it RAISES.

    Pinned because the refactor has an obvious wrong turn available: guarding
    the block lookup with an `isinstance(..., Mapping)` check would convert
    every one of these into a silent fall-through to the literal defaults.
    That is the failure this whole build exists to remove — a malformed
    config resolving to defaults with nobody told — so it must not be
    introduced by the machinery meant to fix it.

    `AttributeError` is not a good error here. It is the CURRENT error, and
    this file's job is to pin current behaviour, not to improve it. Improving
    it is a separate act with its own reasoning.
    """
    with pytest.raises(AttributeError):
        getter(cfg)


def test_return_types_are_pinned_not_just_values():
    """`available` is a list, `traded_universe` a tuple, `required_fields` a
    tuple, `get_traded_universe` a frozenset. Callers depend on all four, and
    a refactor that returned a tuple where a list was expected would pass an
    equality check written carelessly."""
    cfg = load_yaml("config/system.yaml")
    assert isinstance(get_strategy_config(cfg)["available"], list)
    assert isinstance(get_compliance_config(cfg)["traded_universe"], tuple)
    assert isinstance(get_data_integrity_config(cfg)["required_fields"], tuple)
    assert isinstance(get_traded_universe(cfg), frozenset)
    assert isinstance(get_governance_config(cfg)["program_stage"], int)
    assert isinstance(get_cost_config(cfg)["round_trip_cost_bps"], float)
    assert isinstance(get_compliance_config(cfg)["external_capital"], bool)
