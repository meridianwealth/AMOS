"""T1-T8 — the cost-source-consistency conformance suite from ARCH-06 Fix 2 §8,
adapted to Apex.

Fix 2's own framing: "T1 and T2 are the tests that actually close R-002. The
rest prevent it reappearing in a different form."

Adaptation notes, stated here rather than buried in the assertions:

  * **T1** is scoped in two tiers. Fix 2's literal wording — "no numeric cost
    constant exists outside the registry" — is not true of Apex today and
    cannot be made true inside this milestone: the research/calibration path
    (`research/`, `strategy_testing/`) carries its own cost constants and is
    a separate consumer of `config/system.yaml`'s canonical 80bps, and
    `strategy_testing/`'s active-strategy path is closed until Milestone 13.
    So T1a asserts the strong claim over the **decision path** — where a
    second cost source is what R-002 actually was — and T1b freezes the
    remaining inventory so the set can shrink but never grow.
  * **T6** cannot be exercised against the production registry, which has
    exactly one schedule by design. It is written against a two-schedule
    fixture so the no-blending property is genuinely tested now, plus a guard
    that fails the day a second production schedule is registered, which is
    when T6 needs re-pointing at production.
"""

from __future__ import annotations

import collections
import json
import re
import subprocess
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.execution.cost_model import CostModel
from adaptive_apex.execution.cost_registry import (
    Amount,
    CostRegistry,
    CostRegistryMisuse,
    CostSchedule,
    CostScheduleAbsent,
    RegistryCostEstimate,
    UnresolvedComponent,
    as_of_date,
    build_default_registry,
    kraken_btc_usd_spot_taker,
)
from adaptive_apex.runtime.economics import EconomicsEngine, TradeEconomics
from adaptive_apex.runtime.pipeline import RuntimePipeline

REPO_ROOT = Path(__file__).resolve().parents[1]

AS_OF = date(2026, 6, 15)
LOOKUP = dict(
    instrument_id="BTC-USD",
    venue_id="kraken",
    account_class="retail_spot",
    side="BUY",
    size_usd=1000.0,
    as_of_timestamp=AS_OF,
)


# --------------------------------------------------------------- T1 fixtures

# CL-1359 (F310, 2026-12-11): the stem carries the plain word `cost`. Before,
# it listed round_trip_cost, entry_cost and exit_cost only, so
# `PLANTED_SIDE_COST_BPS = 80.0` on the decision path, `cost_side` (the name
# T1's paper step takes) and `SIDE_COST` (the name the paper stage once used)
# all read green. `cost` subsumes the three it replaces.
_COST_STEM = (
    r"(?:commission|fees?|slippage|spread|taker|maker|transaction_tax|cost)"
)
_COST_NAME = r"\w*" + _COST_STEM + r"\w*"

# A RATIO of edge to cost is dimensionless, not a cost rate: `min_edge_to_cost`,
# `realistic_edge_to_cost`, `cost_amplification` (cost bps per bp of net edge,
# T8). Declared here, by name shape, and pinned by
# tests/test_cl1359_cost_scan_scope.py's ratio twin. Deliberately NOT excluded:
# `ratio` or `share` in a name, since a cost written as a fraction of notional
# (`cost_ratio = 0.002`) is a rate.
_COST_RATIO_NAME = re.compile(r"(?i)(?:_to_cost|cost_to_|amplification)")

# A cost *rate* being declared: `fees_bps = 40.0`, `spread_bps: float = 8.0`,
# `commission_bps=40.0,`. Deliberately not matched: reading a field off an
# event with a fallback (`market_event.get("fees_bps", 0.0)`) declares no rate,
# and neither does an edge/target/stop figure that merely ends in `_bps`.
_COST_RATE_DECL = re.compile(
    r"(?i)(?<![\w.])(?P<name>" + _COST_NAME + r")\s*(?::\s*[\w\[\], .|]+?\s*)?"
    r"=\s*[-+]?\d+(?:\.\d+)?\s*(?:[,)\]]|$)"
)
# Section 39's T1 scope is "source, configuration, fixtures and notebooks"
# (CL-1359). A configuration key carrying a number: YAML `name: 80.0` on its own
# line, JSON `"name": 80.0`.
_COST_RATE_YAML = re.compile(
    r"(?i)^\s*-?\s*[\"']?(?P<name>" + _COST_NAME + r")[\"']?\s*:\s*"
    r"[-+]?\d+(?:\.\d+)?\s*(?:#.*)?$"
)
_COST_RATE_JSON = re.compile(
    r"(?i)\"(?P<name>" + _COST_NAME + r")\"\s*:\s*[-+]?\d+(?:\.\d+)?\s*(?:[,}\]]|$)"
)
# A cost rate supplied as a positional fallback: `_field(cost, "entry_cost_bps", 12.5)`.
# Zero fallbacks are excluded for the same reason as above — zero fabricates nothing.
_COST_RATE_FALLBACK = re.compile(
    r"(?i)[\"']" + _COST_NAME + r"[\"']\s*,\s*[-+]?(?!0+(?:\.0*)?\s*\))\d+(?:\.\d+)?\s*\)"
)

# The registry is the one place a cost rate may be written down.
_REGISTRY_MODULE = "adaptive_apex/execution/cost_registry.py"
# ...and the configuration the registry itself loads its schedules from
# (cost_registry.COST_SCHEDULES_CONFIG), which is the registry, not a second
# source.
_REGISTRY_CONFIG = "config/cost_schedules.yaml"

# Every module the pipeline touches between a market event arriving and a
# decision leaving. Mirrors test_determinism_harness._REPLAY_PATH_MODULES,
# plus the registry itself.
_DECISION_PATH_MODULES = [
    "adaptive_apex/replay/csv_replay_adapter.py",
    "adaptive_apex/replay/replay_runner.py",
    "adaptive_apex/replay/replay_feature_enricher.py",
    "adaptive_apex/runtime/pipeline.py",
    "adaptive_apex/features/engine.py",
    "adaptive_apex/features/daily.py",
    "adaptive_apex/features/h4.py",
    "adaptive_apex/features/execution.py",
    "adaptive_apex/execution/cost_model.py",
    "adaptive_apex/execution/cost_registry.py",
    "adaptive_apex/runtime/economics.py",
    "adaptive_apex/runtime/kernel.py",
    "adaptive_apex/governance/authority.py",
    "adaptive_apex/compliance/sharia.py",
    "adaptive_apex/alpha/trend_breakout_v1.py",
    "adaptive_apex/alpha/mean_reversion_v2.py",
    "adaptive_apex/alpha/ema_regime_v3.py",
]

# Cost rates that still live outside the registry, with the reason each one is
# not closable inside Milestone 4. Frozen as counts: the set may shrink, and
# any growth — a new file, or a new literal in a listed file — fails T1b.
_KNOWN_COST_RATES_OUTSIDE_REGISTRY = {
    # The venue schedule table the registry was built from. Fix 2 permits the
    # source table to exist; nothing on the decision path calls it any more.
    "adaptive_apex/execution/fees.py": 5,
    # A market-data field initialised to zero, not a cost rate. Kept in the
    # inventory rather than special-cased so the scan stays mechanical.
    "adaptive_apex/execution/live_binance_adapter.py": 1,
    # Research/calibration path: a separate consumer of config's canonical
    # 80bps, out of this milestone's scope. Milestone 11 reads modelled
    # slippage against the registry and is where these converge.
    "adaptive_apex/research/bucket_model.py": 1,
    "adaptive_apex/research/calibration_dataset.py": 2,
    "adaptive_apex/research/historical_features.py": 3,
    "adaptive_apex/research/real_calibration_builder.py": 3,
    "adaptive_apex/research/run_calibration.py": 4,
    # Paper-fill simulation, not pre-trade decisioning. paper_live_runner's
    # KRAKEN_TAKER_FEES_BPS = 40.0 duplicates the registry's measured figure
    # and should read from it — flagged, not fixed here.
    "adaptive_apex/runtime/paper_live_runner.py": 2,
    "adaptive_apex/runtime/paper_simulator.py": 5,
    # strategy_testing/ is closed until Milestone 13 per the standing rules.
    # t1_strategy_tester's `_field(cost, "entry_cost_bps", 12.5)` fallbacks are
    # R-002-shaped and are called out in the Milestone 4 report.
    "adaptive_apex/strategy_testing/equity_curve_tester.py": 3,
    "adaptive_apex/strategy_testing/t1_strategy_tester.py": 3,
    # Milestone 9. `SPREAD_DIVERGENCE_ALARM_BPS = 3.0` in the scenario suite's
    # Domain E oracles. This is an ORACLE DETECTION THRESHOLD, not a cost rate:
    # it is the divergence below which E1-2/E2-1/E2-4 consider a scenario too
    # weak to require detection, and it is read only by oracle code judging a
    # run record after the fact — never by anything that prices a decision.
    # Two reasons it is inventoried rather than special-cased or edited away:
    # (a) the same posture live_binance_adapter.py above is held under, keeping
    # the scan mechanical; (b) family_e.py is a VERBATIM port whose byte
    # equality with the Meridian reference is itself asserted by
    # tests/test_scenario_oracle_fidelity.py — editing this literal to satisfy
    # the scan would break the fidelity guarantee that makes the oracle
    # trustworthy. Only this one file is listed, so a genuine cost rate
    # appearing anywhere else under adaptive_apex/scenarios/ — the harness
    # included — still fails T1b.
    "adaptive_apex/scenarios/family_e.py": 1,
    # CL-1359 (F310, 2026-12-11): the stem gained the plain word `cost`, so
    # these were found by the WIDENED scan, not added since; each was read.
    # (a) The one real rate. R1, chosen a priori for the measurement the
    # family-convention rule stands on (addendum 1075), "a known gap of the
    # ruling, stated there"; executed by the tester and creation loops. It is
    # a revalidation measurement's flat rate, not a decision-path price.
    "adaptive_apex/research/family_convention.py": 1,
    # (b) Zero: an accumulator, a gross call or a defaulted field. A zero
    # fabricates no rate but is a silent zero if it ever prices a trade, so it
    # is frozen like live_binance_adapter.py's, not special-cased.
    "adaptive_apex/alerts/ask.py": 1,  # cost_usd of a model call, not a trade
    "adaptive_apex/research/basket_hold.py": 1,
    "adaptive_apex/research/cs_momentum.py": 1,
    "adaptive_apex/research/family_collinearity.py": 1,
    "adaptive_apex/research/implementation_shortfall.py": 1,
    "adaptive_apex/runtime/cash_ledger.py": 1,
    "adaptive_apex/runtime/paper_portfolio.py": 1,
    "adaptive_apex/testing/averaged_position.py": 1,
    # (c) Not a cost rate though named for cost: a Sharpe limit (R-CL577-2,
    # PROVISIONAL) and a pre-registered cost-basis margin (R-F68).
    "adaptive_apex/research/rule_bench.py": 1,
    "adaptive_apex/testing/containment.py": 1,
    # (d) Design simulations' own parameters (research/design_sims/), read by
    # no loop's pricing.
    "adaptive_apex/research/design_sims/checker_v8_sim.py": 1,
    "adaptive_apex/research/design_sims/harmonysim_repro.py": 1,
    "adaptive_apex/research/design_sims/multisim.py": 1,
}

# CL-1359 (F310, 2026-12-11): T1c, scripts/ and tools/. Every entry but one is
# a simulation, break-test, measurement or proof script (mc_, break_,
# measure_, prove_) carrying its own pre-registered cost assumption, the R24
# literal its gate is judged with. 30 of these files are inside a standing
# loop's static import closure (measured 2026-12-11 with
# governance/import_closure over health/reach.entries), so reach does not
# exempt them; they are frozen. The one other is scripts/crypto_probe_run.py,
# a `fees = 0.0` accumulator. A new script that needs a cost reads the
# registry, or is listed here with its reason.
_KNOWN_COST_RATES_IN_SCRIPTS = {
    "scripts/break_cost_screen_selection.py": 3,
    "scripts/break_paper_defects_3_to_13.py": 2,
    "scripts/break_t1_paper.py": 5,
    "scripts/crypto_probe_run.py": 1,
    "scripts/mc_account_fee_state.py": 2,
    "scripts/mc_cl1183_book_es.py": 1,
    "scripts/mc_cl329_fx_floor_form.py": 1,
    "scripts/mc_cl412_carried_decisions.py": 1,
    "scripts/mc_cl482_forward_trusted_prefix.py": 1,
    "scripts/mc_cl484_premium_data_block.py": 1,
    "scripts/mc_cl486_forward_aux_replay.py": 1,
    "scripts/mc_cl487_bar_clock.py": 1,
    "scripts/mc_cl502_hold_run_record.py": 1,
    "scripts/mc_cl517_intraday_family.py": 1,
    "scripts/mc_cl521_per_bar_writes.py": 1,
    "scripts/mc_cl534_queued_carry.py": 1,
    "scripts/mc_cl577_rule_programme.py": 1,
    "scripts/mc_cl614_nr4_point.py": 1,
    "scripts/mc_cl65_sesoi_v2.py": 4,
    "scripts/mc_cl697_fold_refit.py": 1,
    "scripts/mc_cl721_replay_gate.py": 1,
    "scripts/mc_cl762_delay_sweep.py": 1,
    "scripts/mc_cl762_redo.py": 1,
    "scripts/mc_cl778_tier_pass_power.py": 1,
    "scripts/mc_cl803_probe_runner.py": 1,
    "scripts/mc_cl808_corroborated_flat.py": 1,
    "scripts/mc_cl880_forward_label.py": 1,
    "scripts/mc_cost_model_false_negatives.py": 2,
    "scripts/mc_cost_schedule_config.py": 1,
    "scripts/mc_cost_sensitivity.py": 2,
    "scripts/mc_cost_wiring_proposal.py": 2,
    "scripts/mc_data_requirement_key.py": 1,
    "scripts/mc_door_record.py": 2,
    "scripts/mc_edge_hunt.py": 1,
    "scripts/mc_edge_screen_shapes3.py": 2,
    "scripts/mc_f02_gates.py": 2,
    "scripts/mc_f02_wiring.py": 1,
    "scripts/mc_f12_ensemble_rule.py": 1,
    "scripts/mc_f174_swing_overlay.py": 2,
    "scripts/mc_f199_cl59_admissibility.py": 1,
    "scripts/mc_f57_proxy_fidelity.py": 3,
    "scripts/mc_f60_regime_window.py": 1,
    "scripts/mc_f68_forward_cost_basis.py": 4,
    "scripts/mc_f72_fill_capture.py": 1,
    "scripts/mc_f81_us_equity_spread_point.py": 1,
    "scripts/mc_family_collinearity.py": 1,
    "scripts/mc_fit_arms.py": 3,
    "scripts/mc_impact_import.py": 1,
    "scripts/mc_joint_signal_replay.py": 9,
    "scripts/mc_joint_signal_replay_v2.py": 9,
    "scripts/mc_judgement_audit.py": 2,
    "scripts/mc_pilot_trade_unit.py": 1,
    "scripts/mc_pit_replay.py": 1,
    "scripts/mc_pooled_floor.py": 2,
    "scripts/mc_position_sync.py": 1,
    "scripts/mc_r_f94_1_witness.py": 1,
    "scripts/mc_roll_identification.py": 1,
    "scripts/measure_cl243_split_window.py": 1,
    "scripts/measure_f01_validators.py": 1,
    "scripts/measure_f212_kraken_tier_route.py": 3,
    "scripts/prove_door_record_live.py": 2,
    "scripts/sim_envelope_campaign2.py": 1,
}

# CL-1359 (F310, 2026-12-11): T1d, configuration, fixtures and notebooks.
_KNOWN_COST_RATES_IN_CONFIG = {
    # spread_bps_hard_block / soft / soft2 are spread GATE thresholds, and
    # round_trip_cost_bps: 160.0 is the undated scalar CLAUDE.md's Cost
    # section pins as a known limitation
    # (test_cost_registry_pipeline_integration's
    # test_the_undated_config_scalar_cannot_match_a_superseded_schedule).
    "config/system.yaml": 4,
}


def _declares_cost_rate(line: str, suffix: str = ".py") -> bool:
    """Whether one line writes a cost rate down, read by the file's type.

    Python (and a notebook's code cells): a declaration or a positional
    fallback. YAML and JSON: a cost-named key carrying a number. A ratio of
    edge to cost is not a rate (`_COST_RATIO_NAME`). Comments are not read.
    """
    stripped = line.strip()
    if stripped.startswith("#"):
        return False
    suffix = suffix.lower()
    if suffix in (".yaml", ".yml"):
        matches = [_COST_RATE_YAML.search(line)]
    elif suffix == ".json":
        matches = list(_COST_RATE_JSON.finditer(line))
    else:
        matches = [_COST_RATE_DECL.search(line)]
        if ".get(" not in line:
            matches.append(_COST_RATE_FALLBACK.search(line))
    for m in matches:
        if m is None:
            continue
        name = m.groupdict().get("name") or m.group(0)
        if not _COST_RATIO_NAME.search(name):
            return True
    return False


def _lines_of(p: Path):
    """(line, suffix) pairs a scan reads: a notebook's CODE cells only, read as
    Python; any other file as itself."""
    text = p.read_text(encoding="utf-8", errors="replace")
    if p.suffix.lower() != ".ipynb":
        return [(line, p.suffix) for line in text.splitlines()]
    try:
        cells = json.loads(text).get("cells", [])
    except ValueError:
        return []
    out = []
    for cell in cells:
        if cell.get("cell_type") != "code":
            continue
        src = cell.get("source", [])
        src = "".join(src) if isinstance(src, list) else str(src)
        out.extend((line, ".py") for line in src.splitlines())
    return out


def _scan_cost_rates(paths, root: Path = REPO_ROOT) -> dict:
    found = collections.Counter()
    for rel in paths:
        p = Path(root) / rel
        if not p.is_file():
            continue
        for line, suffix in _lines_of(p):
            if _declares_cost_rate(line, suffix):
                found[rel] += 1
    return dict(found)


# Section 39, T1: "Static scan for cost literals across source, configuration,
# fixtures and notebooks" (vault 01-architecture/S39-conformance-criteria.md).
# Until CL-1359 the scan walked adaptive_apex/ only. Trees that are not this
# repository's own code are not scanned: legend/ (archived, S7),
# meridian-reference/ (S14), and caches.
_NOT_OURS = ("legend/", "meridian-reference/", ".git/", ".venv/", "releases/")
_CONFIG_SUFFIXES = (".yaml", ".yml", ".json")


def _rel_files(root: Path, top: str, suffixes) -> list:
    base = Path(root) / top
    if not base.is_dir():
        return []
    return sorted(
        p.relative_to(root).as_posix() for p in base.rglob("*")
        if p.is_file() and p.suffix.lower() in suffixes
        and "__pycache__" not in p.parts
    )


def _t1_scope_files(root: Path = REPO_ROOT) -> dict:
    """Every file section 39's T1 scan reads, by tier."""
    root = Path(root)
    fixtures = _rel_files(root, "tests/fixtures", (".py",) + _CONFIG_SUFFIXES)
    fixtures += sorted(
        p.relative_to(root).as_posix() for p in (root / "tests").glob("*fixture*.py"))
    notebooks = sorted(
        rel for rel in (p.relative_to(root).as_posix()
                        for p in root.rglob("*.ipynb"))
        if not rel.startswith(_NOT_OURS) and ".ipynb_checkpoints" not in rel)
    return {
        "library": [p for p in _rel_files(root, "adaptive_apex", (".py",))
                    if p != _REGISTRY_MODULE],
        "scripts": _rel_files(root, "scripts", (".py",))
        + _rel_files(root, "tools", (".py",)),
        "config": [p for p in _rel_files(root, "config", _CONFIG_SUFFIXES)
                   if p != _REGISTRY_CONFIG],
        "fixtures": fixtures,
        "notebooks": notebooks,
    }


def _inventory_breaches(found: dict, known: dict):
    """(files with a rate the inventory does not list, {file: (found, allowed)}
    where a listed file grew). The inventory may shrink; it must never grow."""
    new_files = sorted(set(found) - set(known))
    grown = {f: (n, known[f]) for f, n in found.items()
             if f in known and n > known[f]}
    return new_files, grown


# ------------------------------------------------------------ T1: no literals


def test_t1a_no_cost_rate_is_written_anywhere_on_the_decision_path():
    """The strong claim, on the path that matters: between a market event and
    a decision, the registry is the only place a cost rate exists."""
    scanned = [m for m in _DECISION_PATH_MODULES if m != _REGISTRY_MODULE]
    offenders = _scan_cost_rates(scanned)

    assert offenders == {}, (
        "cost rate declared outside the registry on the decision path — this "
        f"is a second cost source, which is R-002: {offenders}"
    )


def test_t1b_cost_rates_outside_the_registry_match_the_frozen_inventory():
    """Everything off the decision path that still writes a cost rate down.
    The inventory may shrink; it must never grow."""
    found = _scan_cost_rates(_t1_scope_files()["library"])
    new_files, grown = _inventory_breaches(found, _KNOWN_COST_RATES_OUTSIDE_REGISTRY)
    assert not new_files, f"cost rate appeared in a new file: {new_files}"
    assert not grown, f"cost rates added to {grown} (found, allowed)"


def test_t1c_cost_rates_in_scripts_and_tools_match_the_frozen_inventory():
    """Section 39's "source" is more than adaptive_apex/ (CL-1359): the loops
    run scripts/ too (scripts/t1_paper_run.py is the tester's). Frozen as T1b
    is: may shrink, never grow."""
    found = _scan_cost_rates(_t1_scope_files()["scripts"])
    new_files, grown = _inventory_breaches(found, _KNOWN_COST_RATES_IN_SCRIPTS)
    assert not new_files, (
        f"cost rate written in a script the inventory does not list: {new_files}. "
        "Read it from the registry, or list the file in "
        "_KNOWN_COST_RATES_IN_SCRIPTS with the reason it is not a second source")
    assert not grown, f"cost rates added to {grown} (found, allowed)"


def test_t1d_configuration_fixtures_and_notebooks_match_the_frozen_inventory():
    """Section 39's "configuration, fixtures and notebooks" (CL-1359). The
    registry's own schedule file is the registry and is not scanned."""
    tiers = _t1_scope_files()
    found = _scan_cost_rates(tiers["config"] + tiers["fixtures"] + tiers["notebooks"])
    new_files, grown = _inventory_breaches(found, _KNOWN_COST_RATES_IN_CONFIG)
    assert not new_files, f"cost rate written in configuration/fixture/notebook: {new_files}"
    assert not grown, f"cost rates added to {grown} (found, allowed)"


# ------------------------------------------------- T2: one resolver, one path


class _RecordingRegistry(CostRegistry):
    """Wraps the production registry and records every resolve() that happens."""

    def __init__(self):
        super().__init__()
        for s in build_default_registry().schedules:
            self.register(s)
        self.calls = []

    def resolve(self, **kwargs):
        est = super().resolve(**kwargs)
        self.calls.append((kwargs, est))
        return est


def _instrument(purification_required: bool = False) -> InstrumentSpec:
    return InstrumentSpec(
        symbol="BTC-USD",
        asset_class="crypto",
        instrument_type="spot",
        venue="kraken",
        sharia_approved=True,
        purification_required=purification_required,
    )


def _market_event(ts: str = "2026-06-15T08:00:00Z") -> dict:
    return {
        "ts": ts,
        "symbol": "BTC-USD",
        "venue": "kraken",
        "liquidity_role": "taker",
        "fees_bps": 10.0,
        "close_d": 105.0,
        "ema_50_d": 100.0,
        "ema_200_d": 92.0,
        "adx_14_d": 38.0,
        "atr_20_d": 2.5,
        "close_4h": 111.0,
        "highest_high_20_4h": 100.0,
        "atr_20_4h": 1.2,
        "true_range_4h": 1.8,
        "volume_4h": 1800.0,
        "volume_sma_20_4h": 900.0,
        "spread_bps": 6.0,
        "slippage_bps": 3.0,
    }


def _pipeline_with(registry) -> RuntimePipeline:
    return RuntimePipeline(cost_model=CostModel(registry=registry))


def test_t2_every_cost_figure_reaching_economics_came_from_resolve():
    registry = _RecordingRegistry()
    result = _pipeline_with(registry).process_market_event(
        instrument=_instrument(), market_event=_market_event()
    )

    # Two legs resolved, and nothing else produced a cost number.
    assert len(registry.calls) == 2
    sides = [kwargs["side"] for kwargs, _ in registry.calls]
    assert sides == ["BUY", "SELL_TO_CLOSE"]

    resolved_total = sum(est.total_bps for _, est in registry.calls)
    assert result.cost.round_trip_cost_bps == resolved_total

    # The figure economics gated on is that same number, not a recomputation.
    econ = result.economics
    assert econ.expected_net_edge_bps == pytest.approx(
        result.alpha.gross_edge_bps - resolved_total
    )
    assert result.cost_resolved_bps == resolved_total

    # Provenance, not just the value (Fix 2 §9).
    assert result.schedule_effective_from == "2026-05-31"
    assert result.schedule_recorded_at == "2026-05-31"
    assert set(result.cost_components) == {"BUY", "SELL_TO_CLOSE"}

    # And the trail the registry keeps agrees with what came out.
    assert len(registry.lookup_trail) == 2


def test_t2_cost_model_no_longer_reaches_the_fee_engine():
    source = (REPO_ROOT / "adaptive_apex/execution/cost_model.py").read_text(
        encoding="utf-8"
    )
    code = "\n".join(
        line for line in source.splitlines() if not line.strip().startswith("#")
    )
    # The module docstring still explains what FeeEngine was and why it is no
    # longer called, so this checks for the import and the call, not the word.
    assert "from adaptive_apex.execution.fees" not in code
    assert "import fees" not in code
    assert "FeeEngine(" not in code


# ---------------------------------------------------------- T3: determinism


def test_t3_identical_arguments_return_identical_results():
    reg = build_default_registry()
    a = reg.resolve(**LOOKUP)
    b = reg.resolve(**LOOKUP)

    assert a == b
    assert a.total_bps == b.total_bps == 40.0


_T3_SCRIPT = """
import json, sys
from datetime import date
from adaptive_apex.execution.cost_registry import build_default_registry

est = build_default_registry().resolve(
    instrument_id="BTC-USD", venue_id="kraken", account_class="retail_spot",
    side="BUY", size_usd=1000.0, as_of_timestamp=date(2026, 6, 15),
)
print(json.dumps({"total": est.total_bps, "src": est.source_values}, sort_keys=True))
"""


def test_t3_determinism_holds_across_processes(tmp_path):
    script = tmp_path / "resolve_once.py"
    script.write_text(_T3_SCRIPT, encoding="utf-8")

    def run():
        import os

        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO_ROOT)
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        return proc.stdout.strip()

    first, second = run(), run()
    assert first == second

    in_process = build_default_registry().resolve(**LOOKUP)
    assert json.loads(first)["total"] == in_process.total_bps


# ------------------------------------------------------ T4/T6: bitemporality


def _two_schedule_registry() -> CostRegistry:
    """A fee change, so bitemporal behaviour is actually exercisable.

    Illustrative figures. The production registry has one schedule by design;
    these exist so T4 and T6 are real tests today rather than dormant ones.
    """
    base = kraken_btc_usd_spot_taker()
    old = replace(
        base,
        version="1",
        effective_from=date(2026, 1, 1),
        effective_to=date(2026, 5, 31),
        recorded_at=date(2026, 1, 1),
        commission_bps=26.0,
    )
    new = replace(
        base,
        version="2",
        effective_from=date(2026, 5, 31),
        effective_to=None,
        recorded_at=date(2026, 5, 31),
        commission_bps=40.0,
    )
    reg = CostRegistry()
    reg.register(old)
    reg.register(new)
    return reg


def test_t4_a_decision_gets_the_schedule_that_applied_then():
    reg = _two_schedule_registry()

    old = reg.resolve(**{**LOOKUP, "as_of_timestamp": date(2026, 3, 1)})
    new = reg.resolve(**{**LOOKUP, "as_of_timestamp": date(2026, 6, 1)})

    assert old.schedule_version == "1" and old.total_bps == 26.0
    assert new.schedule_version == "2" and new.total_bps == 40.0


def test_t4_a_schedule_recorded_after_the_decision_is_never_selected():
    """E3-4: costing a 2026-03 decision with a schedule Apex only learned of
    in 2026-05 is a look-ahead error, whatever its effective window says."""
    reg = _two_schedule_registry()

    # Resolving a 2026-03 decision from today still returns the 2026-03
    # schedule. Knowing about v2 now does not make it available then.
    hindsight = reg.resolve(
        **{**LOOKUP, "as_of_timestamp": date(2026, 3, 1), "known_by": date(2026, 12, 1)}
    )
    assert hindsight.schedule_version == "1"
    assert hindsight.recorded_at <= date(2026, 3, 1)

    # And a decision made before v2 was recorded cannot be priced by v2 —
    # v1's window has closed by then, so the honest answer is that Apex has
    # no cost for that moment, not that it borrows the newer schedule.
    with pytest.raises(CostScheduleAbsent):
        reg.resolve(
            **{
                **LOOKUP,
                "as_of_timestamp": date(2026, 6, 1),
                "known_by": date(2026, 2, 1),
            }
        )


def test_t4_the_production_registry_refuses_dates_before_it_was_measured():
    """Fix 2 §5.3: absence of a schedule over a historical window is a stated
    gap, not something to fill. Apex has no pre-2026-05-31 cost data, so no
    backtest before that date can be priced — and it says so rather than
    quietly applying today's fees to 2017."""
    with pytest.raises(CostScheduleAbsent):
        build_default_registry().resolve(
            **{**LOOKUP, "as_of_timestamp": date(2017, 8, 1)}
        )


def test_t6_a_span_crossing_a_fee_change_uses_each_schedule_over_its_window():
    reg = _two_schedule_registry()

    span = [date(2026, 3, 1), date(2026, 4, 1), date(2026, 6, 1), date(2026, 7, 1)]
    resolved = [reg.resolve(**{**LOOKUP, "as_of_timestamp": d}) for d in span]

    assert [e.schedule_version for e in resolved] == ["1", "1", "2", "2"]
    assert [e.total_bps for e in resolved] == [26.0, 26.0, 40.0, 40.0]

    # No blended figure: every result is one of the two schedules, exactly.
    assert set(e.total_bps for e in resolved) == {26.0, 40.0}


def test_t6_production_registry_has_kraken_and_isus_schedules():
    """Guard, not a claim of correctness. Re-pointed 2026-07-31 when ISUS's
    interim/unmeasured schedule was registered for S023's build — this is
    what makes that day visible. Kraken's is measured (real fills); ISUS's
    is explicitly interim and unmeasured (execution/cost_registry.py's own
    isus_ibkr_interim() docstring) — this test only asserts both exist, not
    that either figure is correct.

    Re-pointed again 2026-09-11 (addendum 266): three fx-cross interim
    schedules registered so the admitted forex strategies can enter T1
    paper — same interim/unmeasured character as ISUS's, pinned in their
    own file (test_cost_registry_fx_conformance.py)."""
    schedules = build_default_registry().schedules
    # Three, not two, as of 2026-08-05: Kraken BTC-USD carries two dated,
    # non-overlapping schedules because its taker fee genuinely changed
    # (v1 40bps to 2026-07-31, v2 80bps after). Both are true of their own
    # period — see cost_registry.py and STRATEGY_HISTORY.md §29.
    # Six as of 2026-09-11: the three fx-cross interims joined.
    # Seven as of 2026-09-21: ISUS v2, the IBKR TIERED plan (Hussain
    # switched the account that day; effective 2026-09-22; v1 closed).
    # Eleven as of 2026-09-22: the four US-listed equities the tester holds
    # (AMD, CHRW, AIQUY, ATEYY), per share on the tiered plan.
    # TWELVE as of 2026-09-26 (CP-XRP, register F02, ledger addendum 425):
    # XRP-USD on kraken. It is the SECOND ratified member of
    # `traded_universe` and it resolved to CostScheduleAbsent — correctly,
    # by the no-silent-zero rule, and it meant an instrument the estate has
    # decided to trade could not produce a net-of-cost number. The 80 bps
    # is Kraken's PUBLISHED TIER, which the venue keys on account rather
    # than on the pair; unlike BTC-USD v2 it is NOT verified against a fill
    # on this pair, and its stated_gaps say so.
    # THIRTEEN as of 2026-09-26 (G16 CP-FX-MXNZAR, ledger addendum 441):
    # MXNZAR.FOREX v2, its spread RE-MEASURED at 6.00 bps by Roll-15m over
    # 141,156 rows of the estate's own 15-minute series, against v1's
    # Corwin-Schultz 29.25 — 4.9x too wide, by the estimator the same
    # break-test REFUTED at daily frequency. v1 CLOSES on 2026-09-24 where v2
    # opens, exactly as BTC-USD v1/v2 do, so a September 11th lookup still
    # resolves to 29.25 and the record of what past decisions were charged
    # survives. The boundary is a KNOWLEDGE boundary presented as an effective
    # one: the spread did not change that day, the estate's measurement did,
    # and the registry cannot express a retroactive correction (G06's recorded
    # limitation, addendum 432).
    # FOURTEEN as of 2026-09-30 (G17 CP-FX-CHFZAR, ledger addendum 454):
    # CHFZAR.FOREX v2, its spread MEASURED at 1.309 bps from the venue's own
    # realtime quotes — IBKR IDEALPRO, three windows, 152 samples, every
    # counted sample graded REALTIME by field 6509 — against v1's
    # Corwin-Schultz 20.37, which is 15.6x too wide. Unlike MXNZAR's v2 this
    # is not a better estimator beating a worse one: addendum 326 measured the
    # Corwin-Schultz family's noise floor at around 20 bps on volatile names,
    # so v1's 20.37 was never a spread at all, it was the estimator's own
    # noise. v1 CLOSES 2026-09-29 where v2 opens, so a September 11th lookup
    # still resolves to 20.37. Same knowledge-boundary caveat as MXNZAR's.
    # Fifteen as of 2026-10-01: CHFSGD v2, the SYNTHETIC (G18, addendum
    # 489) - v1 closed and retained, so a September decision still
    # resolves to the 11.51 it was charged.
    # Sixteen as of 2026-10-05: ISUS v3, the MEASURED schedule (`G37
    # CP-FEE-FLOOR`, addendum 573) - IBKR's own what-if arithmetic on
    # account U24529019 put commission at max(1.00, 5.285 bps x notional),
    # against v2's rate PLUS the minimum, which overstated it 1.50x-2.15x.
    # It is the first row on the third fee form `notional_bps_min_v1`.
    # v2 CLOSES 2026-10-05 where v3 opens and is retained, so a September
    # decision still resolves the 2.34 it was charged.
    # Eighteen as of 2026-10-16: AMD.US v2 and CHRW.US v2 (`F81` / CL-281,
    # research/R-F81-us-equity-spread-point.md) - the liquid one-tick POINT
    # was a floor frozen at one day's price; v2 carries the quote-measured
    # point (delayed RTH quotes of 2026-09-30, p90 by the pre-registered MC's
    # fallback) with a LIVE one-tick floor. A CORRECTION: v1 CLOSES 2026-10-16
    # where v2 opens and is retained, so a September decision known then
    # still resolves the 0.16 / 0.65 it was charged.
    # Twenty-one as of 2026-10-16: SPY.US, EURUSD.FOREX and XAUUSD.FOREX v1
    # (`F12`, addendum 767 option (D), research/R-F12-registered-costs.md) —
    # three FIRST versions, so no `VERSION_STEPS` row; each interim,
    # UNMEASURED and PROVISIONAL pending Hussain's confirm, registered so the
    # five fitting arms can be re-run at registered costs on all five of
    # CL-18's instruments. Two of the three spread points are one-sided 99%
    # UPPER BOUNDS (Roll unidentified) and say so on the row.
    # Twenty-four as of 2026-10-19: CHFSGD, CHFZAR and MXNZAR v3 (F82 / CL-300 (2026-10-19, ledger addendum of this date)) -
    # the same published fx tier on IBKR's MINIMUM form, where v2 charged the
    # rate PLUS the USD 2.00 minimum. A CORRECTION: each v2 CLOSES 2026-10-19
    # where v3 opens and is retained, so a decision known before then still
    # resolves the figure it was charged.
    # Twenty-nine as of 2026-11-04: MCK.US, PSO.US, ABBN.SW, DPLM.LSE and
    # 009150.KO v1 (F128 / CL-504, R-CL504-1, ledger addendum 1044) - five FIRST
    # versions, each interim, UNMEASURED and PROVISIONAL, each spread point a
    # one-sided 99% bound; pins in tests/test_cost_registry_cl504.py.
    # Sixty-one as of 2026-11-16: the 32 hold-route instruments of R-CL694-1
    # (F128 / CL-694, ruled ledger addendum 1250) - 32 FIRST versions, each
    # interim, UNMEASURED, each spread point a one-sided 99% bound (FAST.US the
    # largest of five windows); pins in tests/test_cost_registry_cl694.py.
    assert len(schedules) == 61
    from adaptive_apex.execution import cost_registry as cr
    versioned = {(s.schedule_id, s.version) for s in schedules}
    assert versioned == {
        ("USEQ_SPY_IBKR_TIERED_INTERIM_UNMEASURED", "1"),
        ("FX_EURUSD_IBKR_INTERIM_UNMEASURED", "1"),
        # METAL_, not FX_: spot gold declares asset_class "commodity" so it
        # cannot become the fx class's widest open cross.
        ("METAL_XAUUSD_IBKR_INTERIM_UNMEASURED", "1"),
        ("FX_MXNZAR_IBKR_INTERIM_UNMEASURED", "2"),
        ("KRAKEN_BTC_USD_SPOT_TAKER", "1"),
        ("KRAKEN_BTC_USD_SPOT_TAKER", "2"),
        ("KRAKEN_XRP_USD_SPOT_TAKER", "1"),
        ("ISUS_IBKR_INTERIM_UNMEASURED", "1"),
        ("ISUS_IBKR_INTERIM_UNMEASURED", "2"),
        # A NEW schedule_id, not a v3 of the old one, and deliberately: the
        # two interim rows are UNMEASURED by name and v3 is MEASURED, so
        # reusing their id would make the id lie about the row (G37).
        ("ISUS_IBKR_MEASURED", "3"),
        ("USEQ_AMD_IBKR_TIERED_INTERIM_UNMEASURED", "1"),
        ("USEQ_CHRW_IBKR_TIERED_INTERIM_UNMEASURED", "1"),
        # F81 (2026-10-16): the same id, version 2 - still INTERIM and
        # UNMEASURED by realtime quotes, which is what the id says.
        ("USEQ_AMD_IBKR_TIERED_INTERIM_UNMEASURED", "2"),
        ("USEQ_CHRW_IBKR_TIERED_INTERIM_UNMEASURED", "2"),
        ("USEQ_AIQUY_IBKR_TIERED_INTERIM_UNMEASURED", "1"),
        ("USEQ_ATEYY_IBKR_TIERED_INTERIM_UNMEASURED", "1"),
        ("FX_CHFSGD_IBKR_INTERIM_UNMEASURED", "1"),
        # G18 (2026-10-01, addendum 490): CHFSGD v2, the SYNTHETIC. v1 is
        # closed and RETAINED so a September decision still resolves to the
        # 11.51 it was actually charged.
        ("FX_CHFSGD_IBKR_INTERIM_UNMEASURED", "2"),
        ("FX_CHFZAR_IBKR_INTERIM_UNMEASURED", "1"),
        ("FX_CHFZAR_IBKR_INTERIM_UNMEASURED", "2"),
        ("FX_MXNZAR_IBKR_INTERIM_UNMEASURED", "1"),
        # F82 / CL-300 (2026-10-19, ledger addendum of this date): the same ids, version 3, on the minimum form.
        ("FX_CHFSGD_IBKR_INTERIM_UNMEASURED", "3"),
        ("FX_CHFZAR_IBKR_INTERIM_UNMEASURED", "3"),
        ("FX_MXNZAR_IBKR_INTERIM_UNMEASURED", "3"),
        # F128 / CL-504 (2026-11-04): the five first versions of R-CL504-1.
        ("USEQ_MCK_IBKR_TIERED_INTERIM_UNMEASURED", "1"),
        ("USEQ_PSO_IBKR_TIERED_INTERIM_UNMEASURED", "1"),
        ("EQ_ABBN_SW_IBKR_TIERED_INTERIM_UNMEASURED", "1"),
        ("EQ_DPLM_LSE_IBKR_TIERED_INTERIM_UNMEASURED", "1"),
        ("EQ_009150_KO_IBKR_TIERED_INTERIM_UNMEASURED", "1"),
    } | {(b().schedule_id, b().version) for _i, b in cr.CL694_SCHEDULES}   # F128 / CL-694 (2026-11-16): the 32 first versions of R-CL694-1.


def test_the_two_kraken_schedules_do_not_overlap():
    """Overlapping schedules are 'a registry defect, not a tie to break'
    (CostRegistry.resolve's own words — it raises on ambiguity). The v1/v2
    boundary must be exactly closed: no date resolves to both, none to
    neither."""
    reg = build_default_registry()
    for day in (date(2026, 6, 1), date(2026, 7, 30), date(2026, 7, 31),
                date(2026, 8, 5)):
        est = reg.resolve(
            instrument_id="BTC-USD", venue_id="kraken",
            account_class="retail_spot", side="BUY", size_usd=1000.0,
            as_of_timestamp=day,
        )
        assert est.total_bps in (40.0, 80.0)
        assert est.schedule_version == ("1" if day < date(2026, 7, 31) else "2")


def test_isus_ibkr_interim_resolves_to_25bps_per_side_with_stated_gaps():
    """Decision 2 (Hussain, 2026-07-31): commission 5bps + spread 20bps
    placeholder = ~25bps/side, ~50bps round trip. Interim/unmeasured — this
    test locks the componentization, not a claim the figure is accurate."""
    reg = build_default_registry()
    entry = reg.resolve(
        instrument_id="ISUS", venue_id="ibkr", account_class="retail_spot",
        side="BUY", size_usd=1000.0, as_of_timestamp=date(2026, 8, 4),
    )
    assert entry.commission.bps == 5.0
    # `G22 CP-HALFSPREAD`: the 20 bps placeholder is the FULL spread; one
    # side pays 10. The ROUND TRIP below is unchanged at one full spread,
    # which is the whole point of the ruling.
    assert entry.spread_cost.bps == 10.0
    assert entry.total_bps == 15.0
    assert entry.transaction_tax.bps == 0.0  # no UK stamp duty — Ireland-domiciled
    assert entry.exclusions  # interim/unmeasured gaps must be disclosed, not silent

    exit_ = reg.resolve(
        instrument_id="ISUS", venue_id="ibkr", account_class="retail_spot",
        side="SELL_TO_CLOSE", size_usd=1000.0, as_of_timestamp=date(2026, 8, 4),
    )
    # `G22`: 2 x (5 commission + 10 half-spread) = 30. The round trip now
    # pays ONE full 20 bps spread plus both commissions, where before it
    # paid two — the double-charge this row removes.
    assert entry.total_bps + exit_.total_bps == 30.0


def test_isus_ibkr_tiered_v2_applies_from_2026_09_22_and_v1_before():
    """2026-09-21 (Hussain): the IBKR account moved to the tiered plan.
    Bitemporal: a decision dated before the switch still resolves to v1's
    figure; from the effective date v2 prices the same 5 bps with the
    GBP 1.00 minimum as a flat add — dominating at pilot size, disclosed."""
    reg = build_default_registry()
    before = reg.resolve(instrument_id="ISUS", venue_id="ibkr",
                         account_class="retail_spot", side="BUY",
                         size_usd=1000.0, as_of_timestamp=date(2026, 9, 21))
    # `G22`: 5 commission + 10 half-spread.
    assert before.commission.bps == 5.0 and before.total_bps == 15.0
    after = reg.resolve(instrument_id="ISUS", venue_id="ibkr",
                        account_class="retail_spot", side="BUY",
                        size_usd=1000.0, as_of_timestamp=date(2026, 9, 22))
    assert after.commission.bps == pytest.approx(5.0 + 1.30 / 1000.0 * 1e4)
    # `G22 CP-HALFSPREAD`: half of the same 20 bps placeholder.
    assert after.spread_cost.bps == 10.0
    assert any("tiered" in e.lower() for e in after.exclusions)
    # at the GBP 25 pilot (~USD 33) the minimum alone is hundreds of bps
    pilot = reg.resolve(instrument_id="ISUS", venue_id="ibkr",
                        account_class="retail_spot", side="BUY",
                        size_usd=33.0, as_of_timestamp=date(2026, 9, 22))
    assert pilot.commission.bps > 300.0
    # a lookup KNOWN only as of 2026-09-20 cannot see v2 (recorded 09-21)
    with pytest.raises(Exception):
        reg.resolve(instrument_id="ISUS", venue_id="ibkr",
                    account_class="retail_spot", side="BUY", size_usd=1000.0,
                    as_of_timestamp=date(2026, 9, 25),
                    known_by=date(2026, 9, 20))


# ------------------------------------------------------------- T5: it raises


@pytest.mark.parametrize(
    "override",
    [
        {"venue_id": "coinbase"},
        {"venue_id": "binance"},
        {"instrument_id": "ETH-USD"},
        {"account_class": "institutional"},
    ],
)
def test_t5_an_unlisted_tuple_raises_and_substitutes_nothing(override):
    with pytest.raises(CostScheduleAbsent):
        build_default_registry().resolve(**{**LOOKUP, **override})


def test_t5_the_raise_propagates_out_of_the_pipeline_uncaught():
    """E3-3: a silent fallback would be the contradiction relocated one level
    down, where it is harder to find. The pipeline does not catch this.

    ~~`event["venue"] = "coinbase"`~~ **CHANGED 2026-08-06 (family J1).** The
    session calendar was built, and an unregistered venue now raises
    `SessionCalendarMisuse` at the session gate — before cost is ever reached.
    That is correct and is asserted below, but it made this test pass for the
    wrong reason: it would have caught the session raise, not the cost one.

    The property under test is unchanged, so the route to it moved rather than
    the assertion. ISUS/ibkr has a registered CALENDAR and a cost schedule
    effective only from 2026-07-31, so a June decision reaches the cost
    registry and is refused there. `screening_as_of` is set for the reason
    open item #48 requires: eligibility would otherwise refuse first.
    """
    from datetime import date

    from adaptive_apex.compliance.universe import InstrumentSpec
    from adaptive_apex.runtime.session_calendar import SessionCalendarMisuse

    isus = InstrumentSpec(symbol="ISUS", asset_class="equity",
                          instrument_type="etf", venue="ibkr",
                          sharia_approved=True)
    june = _market_event(ts="2026-06-15T14:00:00Z")
    june["symbol"], june["venue"] = "ISUS", "ibkr"

    with pytest.raises(CostScheduleAbsent):
        RuntimePipeline(screening_as_of=date(2026, 8, 6)).process_market_event(
            instrument=isus, market_event=june
        )

    # And the new gate ahead of it, so the ordering is recorded rather than
    # discovered by whoever next points the pipeline at an unknown venue.
    #
    # ~~`instrument=_instrument()`~~ **CHANGED 2026-11-20 (F205 / CL-800).**
    # The spec was kraken beside a coinbase event, a pair the pipeline now
    # refuses at VENUE_IDENTITY before the calendar is asked. The mismatch
    # was only the route to the raise, never the property: an unregistered
    # venue, on BOTH sides, still raises at the session gate.
    unknown = _market_event()
    unknown["venue"] = "coinbase"
    at_coinbase = InstrumentSpec(symbol="BTC-USD", asset_class="crypto",
                                 instrument_type="spot", venue="coinbase",
                                 sharia_approved=True)
    with pytest.raises(SessionCalendarMisuse):
        RuntimePipeline().process_market_event(
            instrument=at_coinbase, market_event=unknown
        )


def test_t5_a_missing_timestamp_raises_rather_than_defaulting_to_today():
    with pytest.raises(CostRegistryMisuse):
        as_of_date(None)

    event = _market_event()
    del event["ts"]

    # ~~with pytest.raises(CostRegistryMisuse): RuntimePipeline()...~~
    # **CHANGED 2026-08-06 (open item #47).** The property under test is
    # unchanged and still the point: a missing timestamp must never resolve to
    # today. What changed is WHICH control enforces it and HOW. The ingest
    # data-integrity gate now runs before governance and refuses the event as
    # FIELD_MISSING — a recorded refusal carrying a reason, rather than an
    # uncaught exception surfacing four stages later from the cost registry.
    #
    # That is strictly the better outcome and it is also weaker evidence about
    # the cost registry, so the registry's own guard is still asserted
    # directly above (`as_of_date(None)` raises). The two together say: the
    # registry still refuses, and the pipeline no longer needs it to.
    result = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=event
    )
    assert result.stage == "INGEST"
    assert result.decision.action == "NO_TRADE"
    assert result.data_integrity.event_kind == "FIELD_MISSING"
    assert "ts" in result.data_integrity.detail["missing"]
    assert result.cost is None, (
        "nothing may be priced from an event that was refused at ingest"
    )


def test_t5_overlapping_schedules_are_a_defect_not_a_tie_to_break():
    reg = CostRegistry()
    reg.register(kraken_btc_usd_spot_taker())
    reg.register(replace(kraken_btc_usd_spot_taker(), version="1a"))

    with pytest.raises(CostRegistryMisuse):
        reg.resolve(**LOOKUP)


def test_t5_the_short_side_is_rejected_outright():
    with pytest.raises(CostRegistryMisuse):
        build_default_registry().resolve(**{**LOOKUP, "side": "SELL_SHORT"})


# ---------------------------------------------------- T7: absent, not zeroed


def test_t7_no_borrow_or_financing_field_exists_on_the_estimate():
    fields = set(RegistryCostEstimate.__dataclass_fields__)

    assert not any("borrow" in f or "financ" in f or "margin" in f for f in fields), (
        "a zero-valued borrow/financing field lets a later leverage path "
        "populate it without a gate; absence forces a schema change and a review"
    )


def test_t7_no_borrow_or_financing_field_exists_on_the_schedule():
    fields = set(CostSchedule.__dataclass_fields__)
    assert not any("borrow" in f or "financ" in f or "margin" in f for f in fields)


def test_t7_purification_is_unresolved_not_zero_when_the_instrument_needs_it():
    """Fix 2 §7: 'a gap disclosure, not a zero'. Apex knows whether the
    component applies (`InstrumentSpec.purification_required`) and does not
    know the rate, and those are different states."""
    reg = build_default_registry()

    not_applicable = reg.resolve(**LOOKUP, purification_required=False)
    applies = reg.resolve(**LOOKUP, purification_required=True)

    assert not_applicable.purification is None
    assert isinstance(applies.purification, UnresolvedComponent)
    assert not isinstance(applies.purification, Amount)

    # Unresolved contributes no number, and is declared rather than absorbed.
    assert applies.total_bps == not_applicable.total_bps
    assert any("purification" in e for e in applies.exclusions)
    assert applies.source_values["purification"]["status"] == "unresolved"
    assert not_applicable.source_values["purification"]["status"] == "not_applicable"


def test_t7_unmeasured_components_are_declared_as_stated_gaps():
    """The 40bps/side figure prices commission only. Spread, slippage and
    impact are zero in the schedule because they were not measured, and Fix 2
    §5.3 requires that be reported rather than read as a measurement of zero."""
    est = build_default_registry().resolve(**LOOKUP)

    assert est.spread_cost.bps == 0.0
    assert est.slippage.bps == 0.0
    assert est.market_impact.bps == 0.0
    assert any("not separately measured" in e for e in est.exclusions)


def test_t7_purification_flows_from_the_instrument_spec_through_the_pipeline():
    registry = _RecordingRegistry()
    _pipeline_with(registry).process_market_event(
        instrument=_instrument(purification_required=True),
        market_event=_market_event(),
    )

    assert all(kwargs["purification_required"] for kwargs, _ in registry.calls)


# ------------------------------------------------------- T8: amplification


def test_t8_every_economics_result_carries_a_cost_amplification_factor():
    assert "cost_amplification" in TradeEconomics.__dataclass_fields__


def test_t8_amplification_is_cost_over_net_edge():
    cost = CostModel().estimate(
        instrument_id="BTC-USD",
        venue="kraken",
        account_class="retail_spot",
        size_usd=1000.0,
        as_of=AS_OF,
    )

    class _Alpha:
        direction = "long"
        gross_edge_bps = 240.0
        confidence = 0.9

    econ = EconomicsEngine().evaluate(_Alpha(), cost)

    # 80bps cost, 240 gross -> 160 net -> 0.5 bps of cost per bp of net edge.
    assert econ.expected_net_edge_bps == 160.0
    assert econ.cost_amplification == pytest.approx(80.0 / 160.0)


def test_t8_amplification_is_reported_on_rejections_too():
    cost = CostModel().estimate(
        instrument_id="BTC-USD",
        venue="kraken",
        account_class="retail_spot",
        size_usd=1000.0,
        as_of=AS_OF,
    )

    class _Marginal:
        direction = "long"
        gross_edge_bps = 100.0
        confidence = 0.9

    econ = EconomicsEngine().evaluate(_Marginal(), cost)

    assert econ.pass_trade is False
    # 80bps of cost for 20bps of net edge — cost-dominated by Fix 2 §6.3's 5x
    # threshold, and visible on the rejection rather than only on a pass.
    assert econ.cost_amplification == pytest.approx(4.0)


def test_t8_amplification_survives_the_real_pipeline():
    result = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=_market_event()
    )

    assert hasattr(result.economics, "cost_amplification")
    if result.economics.expected_net_edge_bps != 0.0:
        assert result.economics.cost_amplification == pytest.approx(
            result.cost.round_trip_cost_bps / result.economics.expected_net_edge_bps
        )
