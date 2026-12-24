"""The declared shape of `config/system.yaml`: every key, its type, who reads it (F288 / CL-1233, CL-1325).

THE GAP THIS CLOSES (session A7, 2026-12-24; research/R-F288-config-schema.md)
------------------------------------------------------------------------------
Nothing declared which keys the decision configuration may carry, of what type, or which code acts
on each. `RuntimePipeline` loaded whatever the file said and `config_resolution` versioned 25 of its
leaves, so:

  * a mistyped key was ignored, and the default it was meant to override ran in its place;
  * a value of the wrong type was coerced: `bool("false")` is True (`config.get_economics_config`);
  * a key read by nothing still changed the configuration version. Measured on this tree
    (`scripts/measure_f288_config_keys.py`, `research/data/R-F288/measured.txt`): 7 of the file's 52
    leaves are read by no code. `gates.economics.enabled` and `require_long_direction` are two
    (CL-1233): setting `enabled: false` leaves the gate running, and the long-only rule is
    `EconomicsEngine.evaluate`'s own `if alpha.direction != "long"`. The whole
    `gates.execution_quality` block is the other five (STRATEGY_HISTORY.md records it unread since
    the EQS gate was removed from `Kernel`).

WHAT THIS DOES
--------------
`SYSTEM_SCHEMA` declares every leaf the file carries or the code reads, with one of three statuses:

  READ         a code file acts on it, and `readers` names that file. Any value of its kind.
  INERT        no code reads it. It is legal only at `pinned`, the behaviour the code has without it:
               a different value would read as a decision and decide nothing. To change what it
               says, wire a reader (and make it READ) or remove the key from the file.
  DOCUMENTARY  read by people, not code (`ibkr.gateway_install_path`, X04 CP-INSTALL). Any value of
               its kind.

`validate` returns every violation: UNKNOWN_KEY (a typo, or a key nothing declares), WRONG_TYPE
(strict: a bool is a bool, a number is an int or float that is not a bool and is finite),
INERT_VALUE, NOT_A_BLOCK. An ABSENT key is never a violation here: defaults and their provenance are
`config_resolution`'s, and a key read with `cfg[...]` already raises where it is read.
`require_valid` raises `ConfigInvalid` naming each one; `RuntimePipeline.__init__` calls it before it
builds anything, so every bot that builds a pipeline (live, paper, replay) refuses a malformed
decision configuration at construction rather than running on part of it.

`switches` is the census of every on/off key: declared status, and the file's value or ABSENT.

WHAT IT DOES NOT DO, said so nobody reads it as more
-----------------------------------------------------
  * NO RANGES. A bound on a value is a number in a decision path and is not chosen here. The bounds
    that exist stay with their owners (`EconomicsEngine.__init__`, `DataIntegrityGate`).
  * It does not wire `enabled: false` or `require_long_direction: false`. Turning the economics gate
    off is a governance act (S10), and admitting a short direction is a compliance one (S13); both
    stay INERT at the value the code implements until someone with that authority rules otherwise.
  * Only `config/system.yaml`'s shape. The other files under `config/` have their own loaders.
  * Code-level switches (module constants, dataclass defaults) are not configuration and are not
    counted here; the module-level ones are `governance/switch_census.py`'s census.

Values are never printed for a string key: a venue block may carry a credential (S11).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Optional

READ, INERT, DOCUMENTARY = "READ", "INERT", "DOCUMENTARY"
STATUSES = (READ, INERT, DOCUMENTARY)

#: The kinds a leaf may be declared with. `mapping[str,str]` is an open mapping (its keys are data,
#: such as a symbol), so its entries are type-checked but not declared one by one.
KINDS = ("bool", "int", "number", "str", "list[str]", "mapping[str,str]")


@dataclass(frozen=True)
class Leaf:
    path: str
    kind: str
    status: str
    readers: tuple = ()
    pinned: Any = None
    nullable: bool = False
    why: str = ""


_PIPE = "adaptive_apex/runtime/pipeline.py"
_AUTH = "adaptive_apex/governance/authority.py"
_CERT = "adaptive_apex/compliance/g1_cert.py"
_BOT = "adaptive_apex/run_live_bot.py"
_PAPER = "adaptive_apex/run_paper_live_loop.py"
_FACTORY = "adaptive_apex/execution/live_factory.py"
_IBKR_ACCT = "adaptive_apex/connectors/ibkr_account.py"
_CALIB = "adaptive_apex/research/run_calibration.py"


def _r(path, kind, *readers, nullable=False):
    return Leaf(path, kind, READ, tuple(readers), nullable=nullable)


def _inert(path, kind, pinned, why):
    return Leaf(path, kind, INERT, (), pinned, why=why)


_EQS_WHY = ("read by no code since the EQS/tradeability check left Kernel.decide (STRATEGY_HISTORY.md: "
            "'never actually read by any code'); wire a reader or remove the block")

_COST_KEYS = (("round_trip_cost_bps", "number", _CALIB), ("account_class", "str", _PIPE),
              ("placeholder_notional_usd", "number", _PIPE))

SYSTEM_SCHEMA: tuple = (
    _r("governance.program_stage", "int", _AUTH),
    _r("governance.environment", "str", _AUTH),
    _r("governance.authority_held", "str", _AUTH),
    _r("governance.action_level", "str", _AUTH),
    _r("governance.gates_passed", "list[str]", _AUTH),

    _r("compliance.claim", "str", _CERT),
    _r("compliance.audience", "str", _CERT),
    _r("compliance.external_capital", "bool", _CERT),
    _r("compliance.surfaces", "list[str]", _CERT),
    _r("compliance.traded_universe", "list[str]", "adaptive_apex/runtime/universe_applicability.py"),

    _r("strategy.active", "str", _PIPE),
    _r("strategy.available", "list[str]", "adaptive_apex/runtime/config_resolution.py"),

    _r("gates.data_integrity.stale_bar_multiplier", "number", _PIPE),
    _r("gates.data_integrity.outlier_sigma", "number", _PIPE),
    _r("gates.data_integrity.required_fields", "list[str]", _PIPE),

    _inert("gates.execution_quality.eqs_trade_min", "int", 65, _EQS_WHY),
    _inert("gates.execution_quality.eqs_market_min", "int", 80, _EQS_WHY),
    _inert("gates.execution_quality.spread_bps_hard_block", "int", 18, _EQS_WHY),
    _inert("gates.execution_quality.spread_bps_soft", "int", 10, _EQS_WHY),
    _inert("gates.execution_quality.spread_bps_soft2", "int", 14, _EQS_WHY),

    # The cost block is selected whole from `gates.costs`, else the top-level `costs`
    # (config_resolution.KeySpec); both spellings are declared.
    *(_r(f"{blk}.{leaf}", kind, reader) for blk in ("gates.costs", "costs")
      for leaf, kind, reader in _COST_KEYS),

    _inert("gates.economics.enabled", "bool", True,
           "EconomicsEngine runs on every decision whatever this says (CL-1233); switching the gate "
           "off is a governance act (S10), not a configuration edit"),
    _r("gates.economics.min_net_edge_bps", "number", _PIPE),
    _r("gates.economics.min_edge_to_cost", "number", _PIPE),
    _r("gates.economics.min_confidence", "number", _PIPE),
    _inert("gates.economics.require_long_direction", "bool", True,
           "EconomicsEngine.evaluate refuses every direction but long whatever this says (CL-1233); "
           "admitting another direction is a compliance and governance act (S10, S13)"),
    _r("gates.economics.edge_realization_haircut", "number", _PIPE),
    _r("gates.economics.use_realistic_edge_gate", "bool", _PIPE),

    _r("live.enabled", "bool", _BOT),
    _r("live.quantity", "number", _BOT),

    _r("risk.max_position_size", "number", _BOT),
    _r("risk.max_open_orders", "int", _BOT),
    _r("risk.max_daily_loss_quote", "number", _BOT),
    _r("risk.kill_switch", "bool", _BOT),

    _r("broker.name", "str", _BOT),

    _r("paper.poll_interval_seconds", "int", _PAPER),
    _r("paper.warmup_bars", "int", _PAPER),
    _r("paper.output_dir", "str", _PAPER),

    _r("kraken.api_base_url", "str", _FACTORY),
    _r("kraken.api_key_env_var", "str", _FACTORY),
    _r("kraken.api_secret_env_var", "str", _FACTORY),
    _r("kraken.api_key", "str", _FACTORY),
    _r("kraken.api_secret", "str", _FACTORY),
    _r("kraken.timeout_s", "number", _FACTORY),
    _r("kraken.verify_tls", "bool", _FACTORY),
    _r("kraken.account_label", "str", _BOT),

    _r("ibkr.gateway_url", "str", _FACTORY),
    _r("ibkr.timeout_s", "number", _FACTORY),
    _r("ibkr.verify_tls", "bool", _FACTORY),
    _r("ibkr.account_id", "str", _IBKR_ACCT, nullable=True),
    _r("ibkr.account_id_env_var", "str", _IBKR_ACCT),
    _r("ibkr.account_label", "str", _BOT),
    Leaf("ibkr.gateway_install_path", "str", DOCUMENTARY,
         why="X04 CP-INSTALL: recorded so a person finds the gateway; no code reads it"),
    _r("ibkr.symbol_to_conid", "mapping[str,str]", _FACTORY),
)

_BY_PATH = {leaf.path: leaf for leaf in SYSTEM_SCHEMA}
assert len(_BY_PATH) == len(SYSTEM_SCHEMA), "duplicate path in SYSTEM_SCHEMA"
assert all(l.kind in KINDS and l.status in STATUSES for l in SYSTEM_SCHEMA)


def _blocks(schema) -> frozenset:
    out = set()
    for leaf in schema:
        parts = leaf.path.split(".")
        out.update(".".join(parts[:i]) for i in range(1, len(parts)))
    return frozenset(out)


@dataclass(frozen=True)
class Violation:
    kind: str          # UNKNOWN_KEY | WRONG_TYPE | INERT_VALUE | NOT_A_BLOCK
    path: str
    detail: str


class ConfigInvalid(ValueError):
    """The decision configuration does not match its declared shape. Raised, never defaulted."""

    def __init__(self, violations, source: str = "config"):
        self.violations = tuple(violations)
        lines = "\n".join(f"  {v.kind} {v.path}: {v.detail}" for v in self.violations)
        super().__init__(
            f"{source} has {len(self.violations)} configuration violation(s) against "
            f"adaptive_apex/runtime/config_schema.py SYSTEM_SCHEMA; refusing to build on it:\n{lines}")


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _kind_ok(kind: str, v) -> bool:
    if kind == "bool":
        return type(v) is bool
    if kind == "int":
        return isinstance(v, int) and not isinstance(v, bool)
    if kind == "number":
        return _is_number(v)
    if kind == "str":
        return isinstance(v, str)
    if kind == "list[str]":
        return isinstance(v, list) and all(isinstance(x, str) for x in v)
    if kind == "mapping[str,str]":
        return isinstance(v, Mapping) and all(isinstance(k, str) and isinstance(x, str)
                                              for k, x in v.items())
    raise ValueError(f"undeclared kind {kind!r}")


def _shown(kind: str, v) -> str:
    """A value for a message: only bools and numbers are printed (S11: a string may be a secret)."""
    if kind in ("bool", "int", "number") and (isinstance(v, (bool, int, float))):
        return repr(v)
    return f"<{type(v).__name__}>"


def validate(cfg, schema: tuple = SYSTEM_SCHEMA) -> tuple:
    """Every violation of `schema` in `cfg`, in file order. Empty means the shape is sound."""
    by_path = {l.path: l for l in schema}
    blocks = _blocks(schema)
    out = []

    def walk(node, prefix):
        if not isinstance(node, Mapping):
            out.append(Violation("NOT_A_BLOCK", prefix or "<root>",
                                 f"a block is declared here; the file has <{type(node).__name__}>"))
            return
        for key, value in node.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            leaf = by_path.get(path)
            if leaf is not None:
                if value is None and leaf.nullable:
                    continue
                if not _kind_ok(leaf.kind, value):
                    out.append(Violation("WRONG_TYPE", path,
                                         f"declared {leaf.kind}, the file has {_shown(leaf.kind, value)}"))
                elif leaf.status == INERT and not (type(value) is type(leaf.pinned)
                                                    and value == leaf.pinned):
                    out.append(Violation("INERT_VALUE", path,
                                         f"read by no code; legal only at {leaf.pinned!r}, the file has "
                                         f"{_shown(leaf.kind, value)} ({leaf.why})"))
            elif path in blocks:
                walk(value, path)
            else:
                out.append(Violation("UNKNOWN_KEY", path,
                                     "no code is declared to read this key: a typo, or a key to "
                                     "declare (with its reader) in SYSTEM_SCHEMA"))

    walk(cfg, "")
    return tuple(out)


def require_valid(cfg, source: str = "config", schema: tuple = SYSTEM_SCHEMA) -> None:
    violations = validate(cfg, schema)
    if violations:
        raise ConfigInvalid(violations, source)


def switches(cfg, schema: tuple = SYSTEM_SCHEMA) -> tuple:
    """Every on/off key: (path, status, the file's value or 'ABSENT'). The census CL-1325 asks for."""
    rows = []
    for leaf in schema:
        if leaf.kind != "bool":
            continue
        node: Optional[Any] = cfg
        for part in leaf.path.split("."):
            node = node.get(part, _ABSENT) if isinstance(node, Mapping) else _ABSENT
            if node is _ABSENT:
                break
        rows.append((leaf.path, leaf.status, "ABSENT" if node is _ABSENT else node))
    return tuple(rows)


_ABSENT = object()
