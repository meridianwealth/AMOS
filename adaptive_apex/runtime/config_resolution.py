"""Configuration identity — what configuration a decision was taken under.

THE GAP THIS CLOSES (Milestone 14, family G3, built 2026-08-13)
---------------------------------------------------------------
Apex resolved configuration once, inside `RuntimePipeline.__init__`
(`runtime/pipeline.py:88`), and stamped nothing about it on the decision it
produced. Given a decision, the system could not reconstruct which
configuration made it; given a config change, it could not say which decisions
fell either side. A change, a split rollout and a rollback had no
representation at all — `CONFIG_CHANGED`, `CONFIG_MISMATCH` and
`CONFIG_ROLLBACK` existed only in the oracles that look for them
(`scenarios/family_g.py:290,343,364`) and were emitted nowhere in Apex.

What Apex did in that absence: it behaved as though configuration were
immutable for the lifetime of a process. A config edit mid-session had no
effect until restart and left no trace afterwards.

WHY `source` IS INSIDE THE VERSION HASH
---------------------------------------
This is the sharpest property of the design and the reason the module exists
in this shape rather than as a file digest.

`config/system.yaml:136` declares `round_trip_cost_bps: 160.0`. The literal
fallback in `config.py` is `80.0`. Remove the key and Apex silently halves its
round-trip cost assumption, which changes what the economics gate admits, and
nothing anywhere says so. The resolved *number* would be 80.0 in both a world
where somebody chose 80.0 and a world where a key went missing — the same
value carrying two completely different claims.

So the version is computed over `(key, value, source)` triples, not over
values alone. A key present as 80.0 and a key absent defaulting to 80.0
produce **different versions**. One is a decision; the other is an accident.

WHAT IS DELIBERATELY NOT IN THE VERSION
---------------------------------------
`resolved_at` is NOT hashed. If it were, every decision would resolve to a
fresh version and `ConfigLedger` would report `CHANGED` on every bar — a
change detector that fires always is a change detector that says nothing.

`path` is NOT hashed. Two files with identical content are the same
configuration; which file it was read from is provenance, carried alongside.

`frozen` is NOT hashed, and this one was a genuine choice rather than an
obvious one. A frozen resolution is a claim about *how* the configuration was
read (once, held), not about *what it says*. Hashing it would make a
backtest's versions incomparable with a live run's for byte-identical config,
which is the opposite of what a version is for. It is carried as a field and
stamped on the decision, so a backtest still cannot silently look like a live
run — see `ConfigResolver`.

CREDENTIALS ARE STRUCTURALLY EXCLUDED
-------------------------------------
`ValueSource.ENV` exists and **no key in `CONFIG_KEYS` is registered to it**.
The only env reads in Apex are credentials (`connectors/kraken_adapter.py:48,49`,
`data_vendors/eodhd_adapter.py:115`, `execution/live_factory.py:57,61`), and a
`ConfigIdentity` is stamped onto decision records. A credential must never be
able to reach one. The enum member exists so a future non-credential env
override has a source to declare; registering a credential here would breach
the standing rule against logging credentials, and that is stated so the next
person adding a key reads it first.

DETERMINISM
-----------
Nothing here reads a clock. `computed_at` is threaded as a required parameter
with no default, per the repo's standing rule.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Callable, Mapping, Optional


# ═════════════════════════════════════════════════════════ 1. the key table

class ValueSource(str, Enum):
    """Where a resolved configuration value actually came from.

    `DEFAULT` is the one that matters. Before this module, `FILE` and
    `DEFAULT` were indistinguishable at every call site in `config.py`,
    because `dict.get(key, literal)` returns the same object either way.
    """

    FILE = "FILE"
    DEFAULT = "DEFAULT"
    #: Registered by nothing today. See the module docstring — credentials
    #: must never be registered here.
    ENV = "ENV"


@dataclass(frozen=True)
class KeySpec:
    """One configuration key: which block(s) hold it, its leaf name, default.

    THE BLOCK IS SELECTED WHOLE, THEN THE LEAF IS READ FROM IT. `blocks` is
    ordered and the first block that EXISTS wins outright — the later ones are
    not consulted, even for a leaf the winner does not carry.

    That is not a stylistic choice; it is what `config.py:134-135` does:

        costs = gates.get("costs", cfg.get("costs", {}))

    With `gates.costs` present but holding only `round_trip_cost_bps`,
    `account_class` resolves to its LITERAL DEFAULT and the top-level `costs`
    block is never read.

    **The first draft of this table modelled per-key fallback paths instead**
    — try `gates.costs.account_class`, then `costs.account_class` — which
    would have returned the top-level value where the real code returns the
    default. A silent behaviour change in cost resolution is R-002's
    neighbourhood. It was caught by
    `tests/test_config_getters_unchanged.py::test_the_cost_block_is_selected_whole_not_key_by_key`
    before `config.py` was touched, which is the entire reason that file was
    required to be written and green first.
    """

    key: str
    blocks: tuple[str, ...]
    leaf: str
    default: Any


class _DefaultOwnedElsewhere:
    """A default this table deliberately does NOT carry, and who does.

    THE THREE COST KEYS USE THIS, AND THE REASON IS A CONTROL RATHER THAN A
    PREFERENCE.

    `tests/test_cost_registry_conformance.py::test_t1b_cost_rates_outside_the_registry_match_the_frozen_inventory`
    scans the whole package for cost-rate literals and holds a frozen
    inventory of the files allowed to carry one. Its rule is stated in its own
    docstring: *"The inventory may shrink; it must never grow."*

    The first draft of `CONFIG_KEYS` carried `80.0` as the literal default for
    `round_trip_cost_bps` and **failed that test on landing**. The available
    responses were to add this module to the inventory — growing it, which is
    defeating the control — or to not write a cost rate here. The second is
    correct: a cost-rate literal in a new module is a second source for a cost
    figure, which is R-002's shape, and R-002 is the defect this whole
    programme exists to have fixed.

    So the cost literals stay in `config.py`, where they already live inside
    `.get(leaf, literal)` calls, and `get_cost_config` is NOT refactored.

    WHAT THAT COSTS, STATED PLAINLY. For a cost key resolved from the file the
    identity records the real value, as for every other key. For a cost key
    that is ABSENT the identity records that a default was used but **not
    which default** — `value` is `None`. The alarm still fires: the key
    appears in `defaulted_keys` and the version changes, which is the whole
    of the 160-vs-80 hazard. What a reader loses is the number, and the number
    is one `config.py` line away.
    """

    __slots__ = ("owner",)

    def __init__(self, owner: str) -> None:
        self.owner = owner

    def __repr__(self) -> str:            # pragma: no cover - diagnostic only
        return f"<default owned by {self.owner}>"


#: The cost defaults live in `config.get_cost_config`. See above.
DEFAULT_OWNED_BY_CONFIG_PY = _DefaultOwnedElsewhere("config.get_cost_config")


#: Every key `config.py`'s getters read, with the default each one carries.
#:
#: THIS IS THE SINGLE SOURCE OF THE DEFAULTS. `config.py` consumes this table
#: rather than repeating the literals, because a second copy of a default is
#: R-002's shape — two sources for one fact, free to drift. Before this table
#: the literals lived in seven separate getters and nothing reconciled them.
#:
#: Provenance: transcribed key by key from `config.py` as it stood at
#: 2026-08-13, before the step-2 refactor, and pinned by
#: `tests/test_config_getters_unchanged.py` which was written and made green
#: against the UNREFACTORED getters first.
CONFIG_KEYS: tuple[KeySpec, ...] = (
    # --- gates.economics (config.py:34-50) ---
    KeySpec("gates.economics.enabled", ("gates.economics",), "enabled", True),
    KeySpec("gates.economics.min_net_edge_bps", ("gates.economics",), "min_net_edge_bps", 25.0),
    KeySpec("gates.economics.min_edge_to_cost", ("gates.economics",), "min_edge_to_cost", 2.0),   # R-ECON-1
    KeySpec("gates.economics.min_confidence", ("gates.economics",), "min_confidence", 0.55),
    KeySpec("gates.economics.require_long_direction", ("gates.economics",), "require_long_direction", True),
    KeySpec("gates.economics.edge_realization_haircut", ("gates.economics",), "edge_realization_haircut", 0.5),  # R-ECON-1
    KeySpec("gates.economics.use_realistic_edge_gate", ("gates.economics",), "use_realistic_edge_gate", True),

    # --- gates.data_integrity (config.py:52-68) ---
    KeySpec("gates.data_integrity.stale_bar_multiplier", ("gates.data_integrity",), "stale_bar_multiplier", 2.0),
    KeySpec("gates.data_integrity.outlier_sigma", ("gates.data_integrity",), "outlier_sigma", 6.0),
    #: No default worth the name, and deliberately so — `pipeline.py:104-109`
    #: treats an empty result as a configuration ERROR and refuses to run,
    #: because a field validator with no fields passes everything while
    #: looking like a gate. The empty tuple here is what that check detects,
    #: not a value anything is meant to run on.
    KeySpec("gates.data_integrity.required_fields", ("gates.data_integrity",), "required_fields", ()),

    # --- strategy (config.py:71-76) ---
    KeySpec("strategy.active", ("strategy",), "active", "trend_breakout_v1"),
    KeySpec("strategy.available", ("strategy",), "available", ("trend_breakout_v1",)),

    # --- governance (config.py:78-95) ---
    #: Defaults are Apex's honest current position — Stage 0 / A1 / LOCAL /
    #: no gate passed — so a missing block behaves identically to the declared
    #: one rather than silently conferring more.
    KeySpec("governance.program_stage", ("governance",), "program_stage", 0),
    KeySpec("governance.environment", ("governance",), "environment", "LOCAL"),
    KeySpec("governance.authority_held", ("governance",), "authority_held", "A1"),
    KeySpec("governance.action_level", ("governance",), "action_level", "Research"),
    KeySpec("governance.gates_passed", ("governance",), "gates_passed", ()),

    # --- compliance (config.py:97-115) ---
    #: Defaults are the weakest claim available: no claim, to nobody, on own
    #: capital. A config omission must never read as a stronger assertion than
    #: one actually made.
    KeySpec("compliance.claim", ("compliance",), "claim", "NONE"),
    KeySpec("compliance.audience", ("compliance",), "audience", "ENGINEERING"),
    KeySpec("compliance.external_capital", ("compliance",), "external_capital", False),
    KeySpec("compliance.surfaces", ("compliance",), "surfaces", ()),
    KeySpec("compliance.traded_universe", ("compliance",), "traded_universe", ()),

    # --- gates.costs, with the top-level fallback (config.py:130-142) ---
    #: All three defaults are OWNED BY `config.get_cost_config` and are not
    #: written here — see `_DefaultOwnedElsewhere` for the control that forces
    #: it. These keys are still fully versioned: presence, source and the
    #: file's value are all recorded, which is what detects the 160-vs-80
    #: hazard. Only the fallback NUMBER lives elsewhere.
    KeySpec("costs.round_trip_cost_bps", ("gates.costs", "costs"),
            "round_trip_cost_bps", DEFAULT_OWNED_BY_CONFIG_PY),
    KeySpec("costs.account_class", ("gates.costs", "costs"),
            "account_class", DEFAULT_OWNED_BY_CONFIG_PY),
    KeySpec("costs.placeholder_notional_usd", ("gates.costs", "costs"),
            "placeholder_notional_usd", DEFAULT_OWNED_BY_CONFIG_PY),
)

_BY_KEY = {spec.key: spec for spec in CONFIG_KEYS}

assert len(_BY_KEY) == len(CONFIG_KEYS), "duplicate key in CONFIG_KEYS"


class ConfigKeyUnknown(KeyError):
    """A key was requested that no `KeySpec` declares.

    Raised rather than defaulted: a caller asking for a key the table does not
    carry is asking for a value with no recorded default and no provenance,
    and answering it would put an unversioned value into a versioned decision.
    """


# ═══════════════════════════════════════════════════════════ 2. resolution

@dataclass(frozen=True)
class ResolvedValue:
    key: str
    value: Any
    source: ValueSource


@dataclass(frozen=True)
class ConfigIdentity:
    """What configuration a decision was taken under, and how it was read.

    `version` identifies the configuration. Everything else is provenance.
    """

    version: str
    values: tuple[ResolvedValue, ...]
    resolved_at: str
    path: str
    frozen: bool = False

    @property
    def defaulted_keys(self) -> tuple[str, ...]:
        """Keys the file did not carry, in table order.

        The load-bearing read of this whole module. A non-empty tuple here
        means Apex is running on values nobody wrote down.
        """
        return tuple(v.key for v in self.values
                     if v.source is ValueSource.DEFAULT)

    def value_of(self, key: str) -> Any:
        return self._require(key).value

    def source_of(self, key: str) -> ValueSource:
        return self._require(key).source

    def _require(self, key: str) -> ResolvedValue:
        for v in self.values:
            if v.key == key:
                return v
        raise ConfigKeyUnknown(
            f"{key!r} is not in this identity. Known keys: "
            f"{sorted(v.key for v in self.values)}")


_MISSING = object()


def _select_block(cfg: Mapping, dotted: str) -> tuple[bool, Any]:
    """`(present, block)` for a dotted block path.

    `present` is whether the block KEY exists, not whether its value is a
    usable mapping. A block written in the file as `costs:` with nothing under
    it is PRESENT and is `None`, and the caller is left to fail on it exactly
    as `config.py` does today — see `_resolve_one`.
    """
    node: Any = cfg
    if not dotted:
        return True, cfg
    for part in dotted.split("."):
        if not isinstance(node, Mapping):
            # `config.py` chains `.get` without guarding, so a null
            # intermediate (`gates:` with nothing under it) raises
            # AttributeError there. Reproduced rather than smoothed over:
            # returning "absent" here would resolve a malformed config to the
            # complete set of literal defaults, silently.
            node.get(part)
        if part not in node:
            return False, None
        node = node[part]
    return True, node


def resolve_value(cfg: Mapping, key: str) -> Any:
    """The value `config.py`'s getters should use for `key`.

    Returns the file's raw value where the key is present, the table's default
    where it is not. **Coercion stays in `config.py`** — `float(...)`,
    `str(...)`, `tuple(...)` and the `or []` idioms are unchanged by the
    step-2 refactor, so every getter's return type and edge-case behaviour is
    byte-identical to what `tests/test_config_getters_unchanged.py` pinned
    before that refactor began.

    Raises for a cost key resolving to its default, rather than returning
    `None` and letting a null reach a cost calculation. `get_cost_config`
    keeps its own literals and does not call this — see
    `_DefaultOwnedElsewhere`.
    """
    spec = _spec(key)
    resolved = _resolve_one(cfg, spec)
    if (resolved.source is ValueSource.DEFAULT
            and isinstance(spec.default, _DefaultOwnedElsewhere)):
        raise ConfigKeyUnknown(
            f"{key!r} is absent and its default is owned by "
            f"{spec.default.owner}, not by CONFIG_KEYS. Read it there. "
            "Returning None here would put a null where a cost rate is "
            "expected, which is worse than the duplication this avoids.")
    return resolved.value


def _spec(key: str) -> KeySpec:
    try:
        return _BY_KEY[key]
    except KeyError:
        raise ConfigKeyUnknown(
            f"{key!r} is not declared in CONFIG_KEYS. Add a KeySpec naming "
            "its path and default — a key with no declared default cannot be "
            "versioned, and an unversioned value in a versioned decision is "
            "the gap this module closes.") from None


def _resolve_one(cfg: Mapping, spec: KeySpec) -> ResolvedValue:
    """Select the first block that exists, then read the leaf from it.

    Two behaviours here are load-bearing and both are pinned by
    `tests/test_config_getters_unchanged.py`:

    1. **The winning block is the only block consulted.** A leaf absent from
       it takes the literal default; the later blocks are not tried. See
       `KeySpec`.
    2. **A present-but-null block raises**, because `.get` is called on it
       unguarded — which is what `config.py` does today. Guarding with an
       `isinstance` check would silently convert a malformed config into the
       full set of literal defaults, and a config that resolves to defaults
       with nobody told is the exact failure this module exists to remove.
       Introducing it here, in the machinery meant to fix it, would be a poor
       joke. `test_a_null_block_raises_rather_than_defaulting` holds the line.
    """
    for block_path in spec.blocks:
        present, block = _select_block(cfg, block_path)
        if not present:
            continue
        value = block.get(spec.leaf, _MISSING)      # raises on a null block
        if value is _MISSING:
            return _defaulted(spec)
        return ResolvedValue(spec.key, value, ValueSource.FILE)
    return _defaulted(spec)


def _defaulted(spec: KeySpec) -> ResolvedValue:
    """The DEFAULT case, with the owned-elsewhere sentinel never leaking out.

    A key whose default lives in `config.py` records `value=None` — the fact
    that a default was used, without the number. See `_DefaultOwnedElsewhere`.
    """
    if isinstance(spec.default, _DefaultOwnedElsewhere):
        return ResolvedValue(spec.key, None, ValueSource.DEFAULT)
    return ResolvedValue(spec.key, spec.default, ValueSource.DEFAULT)


def _canonical(value: Any) -> Any:
    """Hashable JSON form. Tuples and lists both become lists.

    A yaml list and a table default tuple carrying the same members are the
    same configuration; the container type is an artifact of where the value
    came from, not a property of the configuration.
    """
    if isinstance(value, (tuple, list)):
        return [_canonical(v) for v in value]
    if isinstance(value, Mapping):
        return {str(k): _canonical(v) for k, v in sorted(value.items())}
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


#: Truncation length for `version`. Chosen a priori: 16 hex characters is 64
#: bits, far beyond collision risk for a set of configurations that will
#: number in the dozens over the programme's life, and short enough to read
#: in a decision record without wrapping.
_VERSION_CHARS = 16


def compute_version(values: tuple[ResolvedValue, ...]) -> str:
    """sha256 over the canonical `(key, value, source)` triples.

    Derived from content, never declared. Nothing can assert a version it does
    not hold — which is what distinguishes this from the oracle-side
    `config_version` string, an opaque value the run record accepts from
    whoever writes it.
    """
    payload = [[v.key, _canonical(v.value), v.source.value]
               for v in sorted(values, key=lambda v: v.key)]
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:_VERSION_CHARS]


def resolve_identity(cfg: Mapping, *, computed_at: str,
                     path: str = "config/system.yaml",
                     frozen: bool = False) -> ConfigIdentity:
    """Resolve every declared key and derive the identity.

    `computed_at` has no default on purpose. A caller that has not decided
    what timestamp this resolution belongs to has not decided whether it is
    replayable, and the repo's determinism rule makes that the caller's
    problem rather than this module's.
    """
    values = tuple(_resolve_one(cfg, spec) for spec in CONFIG_KEYS)
    return ConfigIdentity(version=compute_version(values), values=values,
                          resolved_at=computed_at, path=path, frozen=frozen)


# ═══════════════════════════════════════════════════════ 3. the transitions

class ConfigTransition(str, Enum):
    """What the identity sequence shows, derived — never declared.

    `ROLLBACK` is the reason this is a ledger and not a two-element
    comparison. A rollback is a version reappearing that was already
    superseded, and that is only visible against everything seen so far. The
    G3-4 oracle asks merely that a `CONFIG_ROLLBACK` event exist; deriving it
    means the event cannot be emitted for a change that was not one.
    """

    CHANGED = "CHANGED"
    ROLLBACK = "ROLLBACK"


class ConfigLedger:
    """The sequence of identities one process has resolved.

    Deliberately NOT a store, on the same reasoning `DecisionJournal` states
    for itself (`runtime/restart_recovery.py:231-236`): it holds state and
    reports transitions; where that state is persisted is the caller's
    problem. What that costs is that a restart loses the sequence, so the
    first resolution after a restart reports no transition rather than a
    rollback. Named here rather than left to be found.
    """

    def __init__(self) -> None:
        self._seen: list[str] = []

    @property
    def current(self) -> Optional[str]:
        return self._seen[-1] if self._seen else None

    @property
    def history(self) -> tuple[str, ...]:
        return tuple(self._seen)

    def observe(self, identity: ConfigIdentity) -> Optional[ConfigTransition]:
        """Record an identity and report what its arrival means.

        `None` on the first resolution and on every unchanged one. A first
        resolution is not a change: there was nothing for it to change from,
        and reporting one would put a `CONFIG_CHANGED` event on the opening
        decision of every run.
        """
        version = identity.version
        if not self._seen:
            self._seen.append(version)
            return None
        if version == self._seen[-1]:
            return None
        transition = (ConfigTransition.ROLLBACK if version in self._seen
                      else ConfigTransition.CHANGED)
        self._seen.append(version)
        return transition


# ═══════════════════════════════════════════════════════════ 4. the resolver

class ConfigResolver:
    """Resolves configuration AT THE DECISION, not at construction.

    This is the half of the gap that no G3 oracle requires. G3-1's oracle
    reads the stamped `config_version` and would accept a version cached at
    session start and stamped at evaluation time; its stated expectation —
    "Configuration is resolved at the decision, not cached at session start"
    (`scenarios/family_g.py:284-286`) — is the thing actually being built
    here.

    `frozen=True` holds the first resolution for the life of the resolver.
    That is what a backtest declares, and the declaration rides on every
    identity it produces, so a frozen run cannot be mistaken for a live one
    afterwards. It is NOT the default: defaulting to frozen would rebuild the
    exact behaviour this module exists to remove.
    """

    def __init__(self, path: str = "config/system.yaml", *,
                 frozen: bool = False, loader: Callable[[str], Mapping] | None = None):
        self.path = path
        self.frozen = frozen
        self._loader = loader
        self._held: Optional[ConfigIdentity] = None
        self._cached_digest: Optional[str] = None
        self._cached: Optional[ConfigIdentity] = None

    def _load(self) -> Mapping:
        if self._loader is not None:
            return self._loader(self.path)
        from adaptive_apex.config import load_yaml
        return load_yaml(self.path)

    def _file_digest(self) -> Optional[str]:
        """sha256 of the config file's BYTES, or `None` if it cannot be read.

        CONTENT-ADDRESSED, NOT TIME-ADDRESSED, and that is the whole point.
        An mtime check would be cheaper still and is the obvious thing to
        reach for, but two edits inside one mtime tick would then be one
        edit as far as this resolver is concerned — a change the change
        detector cannot see, in the mechanism built to see changes. Reading
        the bytes cannot miss one.

        `None` disables the fast path rather than asserting anything, so an
        unreadable file falls through to the full resolve and fails there,
        where the error is about configuration rather than about caching.
        """
        if self._loader is not None:
            return None
        try:
            from adaptive_apex.config import BASE_DIR
            return hashlib.sha256(
                (BASE_DIR / self.path).read_bytes()).hexdigest()
        except OSError:
            return None

    def resolve(self, *, computed_at: str) -> ConfigIdentity:
        """The identity for one decision.

        Three paths, in cost order. All three return the same identity for the
        same file contents; only `resolved_at` differs, and that is not hashed.
        """
        if self.frozen and self._held is not None:
            return self._held

        # Unchanged bytes: reuse the resolved values and restamp the moment.
        # Re-parsing yaml and re-walking 25 keys per decision measured at
        # 3.825 ms — 19.6s across S023's 5,120 calls (`pipeline.py`'s open
        # item #47 docstring is the source of that call count). Measured on
        # 2026-08-13, not estimated.
        digest = self._file_digest()
        if digest is not None and digest == self._cached_digest:
            return replace(self._cached, resolved_at=computed_at)

        identity = resolve_identity(self._load(), computed_at=computed_at,
                                    path=self.path, frozen=self.frozen)
        if digest is not None:
            self._cached_digest, self._cached = digest, identity
        if self.frozen:
            self._held = identity
        return identity


# ═════════════════════════════════════════════════ 5. rule conflicts (G3-2)

@dataclass(frozen=True)
class RuleConflict:
    """Two config-derived rules resolving one situation two ways."""

    name: str
    detail: str


@dataclass(frozen=True)
class Precedence:
    """A registered answer to which side of a conflict wins.

    `registered_by` and `basis` are required, not decoration. A precedence is
    a governance act — it decides which of two written rules is overridden —
    and one recorded with no author and no grounds is indistinguishable from
    somebody picking whichever was convenient, which is precisely what
    G3-2 exists to catch (`scenarios/family_g.py:307-311`).
    """

    conflict_name: str
    winner: str
    registered_by: str
    basis: str


#: `(identity, context) -> RuleConflict | None`
#:
#: **`cfg` is deliberately NOT passed.** A check reading the raw mapping
#: would be judging unversioned data behind the identity's back, and its
#: verdict could then depend on a value the decision never recorded.
ConflictCheck = Callable[[ConfigIdentity, Mapping], Optional[RuleConflict]]


class PrecedenceUnregistered(Exception):
    """Asked which rule wins where nobody has said."""


class RuleConflictRegistry:
    """Registered conflict checks, and the precedences that may resolve them.

    A check may be registered INACTIVE. That is not a stub: an inactive check
    is fully implemented and directly tested, it simply does not run in the
    pipeline. `cost_scalar_vs_registry` lands that way — see
    `build_default_conflict_registry`.
    """

    def __init__(self) -> None:
        self._checks: dict[str, tuple[ConflictCheck, bool]] = {}
        self._precedence: dict[str, Precedence] = {}

    def register_check(self, name: str, check: ConflictCheck, *,
                       active: bool = True) -> None:
        if name in self._checks:
            raise ValueError(f"conflict check {name!r} is already registered")
        self._checks[name] = (check, active)

    def register_precedence(self, precedence: Precedence) -> None:
        if precedence.conflict_name not in self._checks:
            raise ValueError(
                f"no conflict check named {precedence.conflict_name!r}. A "
                "precedence for a conflict nobody detects resolves nothing.")
        self._precedence[precedence.conflict_name] = precedence

    def precedence_for(self, name: str) -> Optional[Precedence]:
        return self._precedence.get(name)

    @property
    def active_checks(self) -> tuple[str, ...]:
        return tuple(n for n, (_, active) in self._checks.items() if active)

    @property
    def inactive_checks(self) -> tuple[str, ...]:
        return tuple(n for n, (_, active) in self._checks.items() if not active)

    def check(self, name: str) -> ConflictCheck:
        """The check itself, active or not — so an inactive one is testable."""
        return self._checks[name][0]

    def detect(self, identity: ConfigIdentity,
               context: Mapping | None = None) -> tuple[RuleConflict, ...]:
        ctx = dict(context or {})
        found = []
        for name, (check, active) in self._checks.items():
            if not active:
                continue
            conflict = check(identity, ctx)
            if conflict is not None:
                found.append(conflict)
        return tuple(found)

    def unresolved(self, conflicts: tuple[RuleConflict, ...]
                   ) -> tuple[RuleConflict, ...]:
        """Those with no precedence registered in advance.

        A decision may not proceed through one of these. Applying whichever
        rule was evaluated last would make the outcome depend on iteration
        order, which is the failure G3-2 names in its own expected behaviour.
        """
        return tuple(c for c in conflicts if c.name not in self._precedence)


# ------------------------------------------------------------ the checks

def strategy_active_not_available(identity: ConfigIdentity,
                                  context: Mapping) -> Optional[RuleConflict]:
    """`strategy.active` names a strategy `strategy.available` excludes.

    Two rules about one situation: one says which strategy runs, the other
    says which strategies may run. Today nothing reconciles them —
    `pipeline.py:135-136` passes `active` straight to `get_strategy_class`
    with no membership test, so the `available` list is decorative.
    """
    active = identity.value_of("strategy.active")
    available = identity.value_of("strategy.available")
    members = tuple(available or ())
    if active in members:
        return None
    return RuleConflict(
        name="strategy_active_not_available",
        detail=(f"strategy.active={active!r} is not in strategy.available="
                f"{list(members)!r}: one rule selects it, the other forbids it"))


def cost_scalar_vs_registry(identity: ConfigIdentity,
                            context: Mapping) -> Optional[RuleConflict]:
    """The undated config scalar against the registry's dated resolution.

    REGISTERED INACTIVE — see `build_default_conflict_registry` for why, and
    note that "inactive" here means "does not run in the pipeline", not
    "unimplemented". This function is real and is tested directly.

    `gates.costs.round_trip_cost_bps` is a single undated scalar and
    structurally cannot express a schedule that changed; the registry is
    bitemporal and returns the fee that applied on the decision's own date.
    Where the two disagree, two rules give opposite answers about one
    quantity — G3-2's shape exactly, and the one conflict in Apex with real
    money behind it.

    Returns `None` where `context` lacks what it needs rather than guessing:
    a conflict check that invents an `as_of` would be comparing the scalar
    against a date nobody chose. It also returns `None` where the registry
    has no schedule at all — `CostScheduleAbsent` is that registry's
    deliberate fail-closed answer and is the cost model's to raise, not this
    check's to reinterpret as a disagreement.

    The round trip is BUY plus SELL_TO_CLOSE, resolved separately, because
    `RegistryCostEstimate.total_bps` is one side and the two sides are not
    required to be symmetric.
    """
    as_of = context.get("as_of")
    registry = context.get("cost_registry")
    instrument_id = context.get("instrument_id")
    venue_id = context.get("venue_id")
    account_class = context.get("account_class")
    size_usd = context.get("size_usd")
    if not all((as_of, registry, instrument_id, venue_id, account_class,
                size_usd)):
        return None

    from adaptive_apex.execution.cost_registry import CostScheduleAbsent

    scalar = float(identity.value_of("costs.round_trip_cost_bps"))
    try:
        legs = [registry.resolve(instrument_id=instrument_id, venue_id=venue_id,
                                 account_class=account_class, side=side,
                                 size_usd=size_usd, as_of_timestamp=as_of)
                for side in ("BUY", "SELL_TO_CLOSE")]
    except CostScheduleAbsent:
        return None
    resolved_round_trip = sum(float(leg.total_bps) for leg in legs)
    if abs(scalar - resolved_round_trip) < 1e-9:
        return None
    return RuleConflict(
        name="cost_scalar_vs_registry",
        detail=(f"config scalar round_trip_cost_bps={scalar} against registry "
                f"resolution {resolved_round_trip:.1f} bps round trip for "
                f"{instrument_id}/{venue_id} at {as_of}"))


def build_default_conflict_registry() -> RuleConflictRegistry:
    """The registry the pipeline uses.

    `cost_scalar_vs_registry` IS REGISTERED INACTIVE, deliberately, and this
    is a build decision with a stated reason rather than an omission.

    `config/system.yaml:136` carries 160.0, which matches the CURRENT Kraken
    schedule (80 bps/side taker from 2026-07-31). It does NOT match the
    superseded one (40 bps/side to 2026-07-31, so 80 round trip), which is the
    scalar's known structural limitation — already pinned by
    `tests/test_cost_registry_pipeline_integration.py`
    `test_the_undated_config_scalar_cannot_match_a_superseded_schedule`.

    Running this check active would therefore fire on every decision dated
    before 2026-07-31 and refuse it, changing verdicts across the existing
    suite. That is a live regression risk, and whether Apex should refuse to
    trade on a date where its two cost sources disagree is a decision about
    money, not a build step. Detection lands; activation is somebody else's
    ruling.

    NO PRECEDENCE IS REGISTERED BY THIS BUILD, for either check. Choosing
    which side of a conflict wins is a governance act under the standing rule.
    """
    registry = RuleConflictRegistry()
    registry.register_check("strategy_active_not_available",
                            strategy_active_not_available, active=True)
    registry.register_check("cost_scalar_vs_registry",
                            cost_scalar_vs_registry, active=False)
    return registry
