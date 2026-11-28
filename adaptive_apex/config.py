"""Configuration loading and the typed getters over it.

THE DEFAULTS MOVED OUT ON 2026-08-13 (Milestone 14, family G3).

Every literal default these getters used to carry now lives in
`runtime/config_resolution.CONFIG_KEYS`, and the getters read through
`resolve_value`. The reason is not tidiness: `dict.get(key, literal)` returns
the same object whether the file carried the value or not, so nothing in Apex
could distinguish a configured value from a defaulted one. A decision could
not record which configuration produced it. See that module's docstring.

**Coercion deliberately stayed here.** `float(...)`, `str(...)`, `tuple(...)`
and the `or []` idioms are untouched, so every getter's return type and
edge-case behaviour — including the `AttributeError` a null block raises — is
what it was. `tests/test_config_getters_unchanged.py` was written and made
green against the unrefactored getters first, and is the control on that
claim.

**`get_cost_config` KEEPS ITS OWN LITERALS and is not refactored.**
`tests/test_cost_registry_conformance.py::test_t1b_...` holds a frozen
inventory of files permitted to write a cost rate down, with the rule that it
may shrink but never grow. Moving `80.0` into the new module put a cost-rate
literal in a new file, which is a second source for a cost figure — R-002's
shape, the defect this programme exists to have fixed. The cost keys are still
fully versioned (presence, source and the file's value are all recorded); only
the fallback number stays here.
"""

import os, json, yaml, hashlib

from pathlib import Path
import yaml

from adaptive_apex.runtime.config_resolution import resolve_value

BASE_DIR = Path(__file__).resolve().parent.parent

def load_yaml(path):
    full_path = BASE_DIR / path
    with open(full_path, "r") as f:
        return yaml.safe_load(f)

def ensure_dirs(cfg:dict):
    for k in ["artifacts","logs","secrets","data"]:
        os.makedirs(cfg["paths"][k], exist_ok=True)

def config_hash(config_dir):
    config_path = BASE_DIR / config_dir

    h = hashlib.sha256()
    for p in config_path.glob("*.yaml"):
        with open(p, "rb") as f:
            h.update(f.read())

    return h.hexdigest()

def write_lock(cfg:dict, config_dir:str):
    digest=config_hash(config_dir)
    lock_path=os.path.join(cfg["paths"]["artifacts"],"config.lock.json")
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(lock_path, json.dumps({"config_hash":digest}, indent=2))
    return digest

def get_economics_config(cfg: dict) -> dict:
    return {
        "enabled": bool(resolve_value(cfg, "gates.economics.enabled")),
        "min_net_edge_bps": float(
            resolve_value(cfg, "gates.economics.min_net_edge_bps")),
        "min_edge_to_cost": float(
            resolve_value(cfg, "gates.economics.min_edge_to_cost")),
        "min_confidence": float(
            resolve_value(cfg, "gates.economics.min_confidence")),
        "require_long_direction": bool(
            resolve_value(cfg, "gates.economics.require_long_direction")),
        "edge_realization_haircut": float(
            resolve_value(cfg, "gates.economics.edge_realization_haircut")
        ),
        "use_realistic_edge_gate": bool(
            resolve_value(cfg, "gates.economics.use_realistic_edge_gate")
        ),
    }

def get_data_integrity_config(cfg: dict) -> dict:
    """`gates.data_integrity` — read for the first time on 2026-08-06.

    The block had sat in `config/system.yaml` unread since it was written
    (open item #47). There is deliberately **no default for
    `required_fields`**: an empty tuple means the field check passes on every
    event, and a gate that silently checks nothing because a config key went
    missing is worse than no gate. `RuntimePipeline` treats an empty list as a
    configuration error rather than as "nothing to check".
    """
    return {
        "stale_bar_multiplier": float(
            resolve_value(cfg, "gates.data_integrity.stale_bar_multiplier")),
        "outlier_sigma": float(
            resolve_value(cfg, "gates.data_integrity.outlier_sigma")),
        "required_fields": tuple(
            resolve_value(cfg, "gates.data_integrity.required_fields")),
    }


def get_strategy_config(cfg: dict) -> dict:
    return {
        "active": str(resolve_value(cfg, "strategy.active")),
        "available": list(resolve_value(cfg, "strategy.available")),
    }

def get_governance_config(cfg: dict) -> dict:
    """Apex's declared position on the five progression axes.

    Returned raw; `governance.authority.position_from_config()` does the enum
    coercion and raises on anything it does not recognise. Defaults here match
    Apex's honest current position (Stage 0 / A1 / LOCAL / no gate passed) so
    a missing block behaves identically to the declared one rather than
    silently conferring more.
    """
    return {
        "program_stage": int(resolve_value(cfg, "governance.program_stage")),
        "environment": str(resolve_value(cfg, "governance.environment")),
        "authority_held": str(resolve_value(cfg, "governance.authority_held")),
        "action_level": str(resolve_value(cfg, "governance.action_level")),
        "gates_passed": list(
            resolve_value(cfg, "governance.gates_passed") or []),
    }


def get_compliance_config(cfg: dict) -> dict:
    """Apex's declared Sharia claim posture (ARCH-06 amendment §3, G1-CERT).

    Returned raw; `compliance.g1_cert.posture_from_config()` does the enum
    coercion and raises on anything it does not recognise. Defaults are the
    weakest claim available — no claim, to nobody, on own capital — so a
    missing block can never read as a stronger assertion than one actually
    made. The failure mode worth avoiding here is a config omission that
    silently declares compliance.
    """
    return {
        "claim": str(resolve_value(cfg, "compliance.claim")),
        "audience": str(resolve_value(cfg, "compliance.audience")),
        "external_capital": bool(
            resolve_value(cfg, "compliance.external_capital")),
        "surfaces": list(resolve_value(cfg, "compliance.surfaces") or []),
        "traded_universe": tuple(
            resolve_value(cfg, "compliance.traded_universe") or ()),
    }


def get_traded_universe(cfg: dict) -> frozenset:
    """The instruments G1's evidence question is scoped to (ARCH-06 §43).

    Returns a frozenset of asset ids. **An absent or empty key returns an
    empty set, and callers must treat that as "scope unknown", never as
    "scope is everything".** `g1_ready()` takes the conservative reading —
    an unconfigured universe falls back to checking every record, which can
    only ever report MORE blockers, never fewer. A missing config key must
    not be able to make a gate look readier than it is.
    """
    return frozenset(get_compliance_config(cfg)["traded_universe"])


def get_cost_config(cfg: dict) -> dict:
    # THE ONE GETTER THAT KEEPS ITS OWN LITERALS (2026-08-13). Not an
    # oversight in the G3 refactor — see this module's docstring. Moving these
    # three numbers into `runtime/config_resolution.CONFIG_KEYS` put a cost
    # rate in a new file and failed
    # `test_cost_registry_conformance.py::test_t1b_...`, whose frozen
    # inventory may shrink but never grow. A second home for a cost figure is
    # R-002's shape. The keys are still versioned by that module; only the
    # fallback numbers live here.
    #
    # `costs` lives under `gates:` in config/system.yaml. This previously read
    # the top level, found nothing, and returned the hardcoded default on every
    # call — the yaml value happened to match, so it never surfaced.
    gates = cfg.get("gates", {})
    costs = gates.get("costs", cfg.get("costs", {}))

    return {
        "round_trip_cost_bps": float(costs.get("round_trip_cost_bps", 80.0)),
        "account_class": str(costs.get("account_class", "retail_spot")),
        "placeholder_notional_usd": float(
            costs.get("placeholder_notional_usd", 1000.0)
        ),
    }