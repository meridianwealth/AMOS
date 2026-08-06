import os, json, yaml, hashlib

from pathlib import Path
import yaml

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
    with open(lock_path,"w") as f:
        json.dump({"config_hash":digest}, f, indent=2)
    return digest

def get_economics_config(cfg: dict) -> dict:
    gates = cfg.get("gates", {})
    economics = gates.get("economics", {})

    return {
        "enabled": bool(economics.get("enabled", True)),
        "min_net_edge_bps": float(economics.get("min_net_edge_bps", 25.0)),
        "min_edge_to_cost": float(economics.get("min_edge_to_cost", 3.5)),
        "min_confidence": float(economics.get("min_confidence", 0.55)),
        "require_long_direction": bool(economics.get("require_long_direction", True)),
        "edge_realization_haircut": float(
            economics.get("edge_realization_haircut", 0.25)
        ),
        "use_realistic_edge_gate": bool(
            economics.get("use_realistic_edge_gate", True)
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
    gates = cfg.get("gates", {})
    di = gates.get("data_integrity", {})
    return {
        "stale_bar_multiplier": float(di.get("stale_bar_multiplier", 2.0)),
        "outlier_sigma": float(di.get("outlier_sigma", 6.0)),
        "required_fields": tuple(di.get("required_fields", ())),
    }


def get_strategy_config(cfg: dict) -> dict:
    strategy = cfg.get("strategy", {})
    return {
        "active": str(strategy.get("active", "trend_breakout_v1")),
        "available": list(strategy.get("available", ["trend_breakout_v1"])),
    }

def get_governance_config(cfg: dict) -> dict:
    """Apex's declared position on the five progression axes.

    Returned raw; `governance.authority.position_from_config()` does the enum
    coercion and raises on anything it does not recognise. Defaults here match
    Apex's honest current position (Stage 0 / A1 / LOCAL / no gate passed) so
    a missing block behaves identically to the declared one rather than
    silently conferring more.
    """
    gov = cfg.get("governance", {})
    return {
        "program_stage": int(gov.get("program_stage", 0)),
        "environment": str(gov.get("environment", "LOCAL")),
        "authority_held": str(gov.get("authority_held", "A1")),
        "action_level": str(gov.get("action_level", "Research")),
        "gates_passed": list(gov.get("gates_passed") or []),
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
    compliance = cfg.get("compliance", {})
    return {
        "claim": str(compliance.get("claim", "NONE")),
        "audience": str(compliance.get("audience", "ENGINEERING")),
        "external_capital": bool(compliance.get("external_capital", False)),
        "surfaces": list(compliance.get("surfaces") or []),
        "traded_universe": tuple(compliance.get("traded_universe") or ()),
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