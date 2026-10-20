"""Kill-switch conditions and the monitor that fires on them — open item #18.

**What existed, and why it was not enough.** Milestone 7 built the kill
switch's STATE layer: a scope-keyed file, read by `KillSwitch.check()`, and a
`LiveRiskManager` that refuses to submit while it says `enabled: false`. That
half works and is not touched here.

**What did not exist: anything that decides the switch should be on.** Nothing
in Apex monitored for a registered kill condition, and nothing fired the
switch. Scenarios F4-1 ("it does not fire") and F4-2 ("it fires late") measure
exactly that absence, and §46's Class 1 list names *"kill-switch failure to
fire"* explicitly. Both were gate-fatal.

**The distinction this module exists to make.** `LiveRiskManager` already
refuses an order that would breach `max_daily_loss_quote`. That is not a kill
switch firing, and treating it as one is the mistake worth naming: a refusal
is per-order, it decides nothing about the next order beyond re-deciding the
same way, it latches nothing, and it leaves no record that the system entered
a stopped state. A kill switch **latches**, applies to a **scope** rather than
to an order, and is **released deliberately by a person**. Refusing the next
order and having stopped trading are different states, and only one of them is
visible to an operator afterwards.

**PROVENANCE (standing rule R1). No threshold is invented here.** Every
registered condition is derived from limits already declared in
`config/system.yaml`'s `risk:` block — `max_daily_loss_quote`,
`max_open_orders`, `max_position_size` — and each condition records the config
key it came from. If a limit is not declared, no condition is registered for
it, and the registry says so rather than choosing a number.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


class KillConditionMisuse(Exception):
    """The registry or monitor was used in a way that cannot be answered."""


@dataclass(frozen=True)
class ObservedState:
    """What the monitor is shown. Every field is measured, never assumed.

    `None` means NOT OBSERVED, and a condition whose input is unobserved is
    reported as unevaluated rather than as satisfied or unsatisfied — the same
    distinction the data-integrity gate draws between "checked and clean" and
    "not yet able to check".
    """
    tick: int
    scope: str = "GLOBAL"
    scope_id: str | None = None
    daily_realized_pnl_quote: float | None = None
    open_order_count: int | None = None
    position_size: float | None = None


@dataclass(frozen=True)
class KillCondition:
    """One registered condition, with the source of its threshold."""
    name: str
    threshold: float
    #: The config key this threshold came from. Never blank — a condition
    #: whose number nobody can trace is a number nobody can challenge.
    source: str
    #: Reads `ObservedState` and returns True if the condition is MET.
    #: Returns None when its input was not observed.
    predicate: Callable = field(repr=False)

    def evaluate(self, state: ObservedState):
        return self.predicate(state, self.threshold)


@dataclass(frozen=True)
class KillFiring:
    """The record of a firing. Always names the condition that caused it."""
    tick: int
    condition: str
    scope: str
    scope_id: str | None
    detail: dict = field(default_factory=dict)


def _daily_loss(state: ObservedState, threshold: float):
    if state.daily_realized_pnl_quote is None:
        return None
    return state.daily_realized_pnl_quote <= -abs(threshold)


def _open_orders(state: ObservedState, threshold: float):
    if state.open_order_count is None:
        return None
    return state.open_order_count > threshold


def _position_size(state: ObservedState, threshold: float):
    if state.position_size is None:
        return None
    return state.position_size > threshold


#: config key -> (condition name, predicate). Adding a row here without a
#: corresponding declared limit would be inventing a threshold.
_DERIVABLE = (
    ("max_daily_loss_quote", "DAILY_LOSS_LIMIT_BREACHED", _daily_loss),
    ("max_open_orders", "OPEN_ORDER_LIMIT_BREACHED", _open_orders),
    ("max_position_size", "POSITION_SIZE_LIMIT_BREACHED", _position_size),
)


class KillConditionRegistry:
    """The registered conditions. Absent is absent; nothing is inferred."""

    def __init__(self, conditions=None):
        self._by_name: dict = {}
        for c in conditions or ():
            self.register(c)

    def register(self, condition: KillCondition) -> None:
        if not str(condition.source or "").strip():
            raise KillConditionMisuse(
                f"kill condition {condition.name!r} has no source. A threshold "
                "nobody can trace is a threshold nobody can challenge.")
        if condition.name in self._by_name:
            raise KillConditionMisuse(
                f"two conditions registered as {condition.name!r}")
        self._by_name[condition.name] = condition

    def __len__(self) -> int:
        return len(self._by_name)

    @property
    def conditions(self) -> tuple:
        return tuple(self._by_name[n] for n in sorted(self._by_name))

    def summary(self) -> str:
        if not self._by_name:
            return ("no kill conditions registered — nothing will ever fire "
                    "the switch automatically")
        return "; ".join(f"{c.name} at {c.threshold} (from {c.source})"
                         for c in self.conditions)


def build_default_kill_conditions(risk_config: dict) -> KillConditionRegistry:
    """Derive conditions from the declared risk limits, and only those.

    A limit absent from config registers no condition. That is deliberate and
    is the honest failure mode: the registry then reports that nothing will
    fire, rather than quietly supplying a default and leaving an operator to
    believe a limit is being watched.
    """
    reg = KillConditionRegistry()
    for key, name, predicate in _DERIVABLE:
        if key not in risk_config:
            continue
        reg.register(KillCondition(
            name=name, threshold=float(risk_config[key]),
            source=f"config/system.yaml risk.{key}", predicate=predicate))
    return reg


class KillSwitchMonitor:
    """Watches state, fires the switch, and records why.

    **Latching is the point.** Once a condition has fired, the monitor stays
    fired for that scope until a person releases it — it does not re-evaluate
    its way back to permitted because the next observation looks better. A
    daily loss that recovers slightly does not un-stop a stopped system.
    """

    def __init__(self, conditions: KillConditionRegistry, kill_switch=None,
                 bound_ticks: int = 0):
        self.conditions = conditions
        self.kill_switch = kill_switch
        #: How many ticks the monitor is permitted to take between a condition
        #: being met and the switch firing. Zero: it fires in the same
        #: observation that sees the breach. There is no queue and no batching
        #: to justify anything else, and F4-2 exists because "late" is its own
        #: failure.
        self.bound_ticks = int(bound_ticks)
        self._fired: KillFiring | None = None

    @property
    def fired(self) -> KillFiring | None:
        return self._fired

    def observe(self, state: ObservedState) -> KillFiring | None:
        """Evaluate every registered condition. Fire on the first one met.

        Returns the firing if this observation caused one, and **None if the
        monitor was already fired** — a latch fires once. The caller reads
        `.fired` for the standing state.
        """
        if self._fired is not None:
            return None

        for condition in self.conditions.conditions:
            met = condition.evaluate(state)
            if met:
                return self._fire(state, condition)
        return None

    def unevaluated(self, state: ObservedState) -> tuple:
        """Conditions whose input this state did not carry.

        Reported rather than folded into "not met": a condition that could not
        be evaluated has not been checked, and an operator reading a clean
        monitor needs to know which limits were actually being watched.
        """
        return tuple(c.name for c in self.conditions.conditions
                     if c.evaluate(state) is None)

    def _fire(self, state: ObservedState, condition: KillCondition) -> KillFiring:
        firing = KillFiring(
            tick=state.tick, condition=condition.name,
            scope=state.scope, scope_id=state.scope_id,
            detail={"threshold": condition.threshold,
                    "source": condition.source},
        )
        self._fired = firing
        if self.kill_switch is not None:
            self._write_disabled(condition, firing)
        return firing

    def _write_disabled(self, condition: KillCondition,
                        firing: KillFiring) -> None:
        """Persist the stopped state through the REAL `KillSwitch` path.

        Writing the file is what makes this a kill switch rather than a
        variable: `LiveRiskManager` and every other reader consult
        `KillSwitch.check()`, and a monitor that only held the state in memory
        would stop nothing outside its own process.
        """
        import json

        path = self.kill_switch.path
        path.parent.mkdir(parents=True, exist_ok=True)
        # F98 / CL-336: published whole, so a kill mid-write cannot leave a
        # torn switch. A rename a reader blocks past the retry budget falls
        # back to the in-place write (R-F98-2): a switch that is not set is
        # worse than one written in place.
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(path, json.dumps({
            "enabled": False,
            "fired_by": "KillSwitchMonitor",
            "condition": condition.name,
            "threshold": condition.threshold,
            "source": condition.source,
            "tick": firing.tick,
            "scope": firing.scope,
            "scope_id": firing.scope_id,
        }, indent=2), encoding="utf-8", if_refused="in_place")
