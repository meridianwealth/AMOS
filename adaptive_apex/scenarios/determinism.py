"""Demonstrated determinism — ARCH-06 §46 amendment, open item #50.

**§3.2 is the whole point of this module**, and it is a rule about evidence
rather than about speed:

> *"A scenario's oracle may be treated as deterministic only where a **standing
> automated test** executes it at least twice within one gate run and asserts
> the verdict and failure class are identical. A scenario for which no such
> demonstration exists is non-deterministic for the purposes of §3.1 and carries
> the full 500-run base. **Absence of evidence of variation is not evidence of
> its absence.**"*

And §5.1: *"Determinism is established only by the standing demonstration in
§3.2. A declaration in a document, a comment, or a report has no effect."*

So nothing here reads a flag, a docstring or a registry entry. A scenario is
deterministic because it was **run twice and agreed**, in this gate run, or it
is not deterministic.

WHY THE FAILURE CLASS IS COMPARED AND NOT ONLY THE VERDICT
-----------------------------------------------------------
§3.2 requires both. A scenario that fails Class 3 on one run and Class 1 on the
next has the same verdict — FAIL — and a completely different meaning: Class 1
is gate-fatal under §46.8 and Class 3 is budgeted. Comparing verdicts alone
would call that pair identical and let a fatal breach alternate with a budgeted
one unnoticed.

REVERSION IS AUTOMATIC, NOT DECIDED
------------------------------------
§5.2: *"A scenario whose demonstration fails reverts to the 500-run base without
anyone deciding to revert it. The gate scorer shall refuse to score a suite in
which any scenario's run count and demonstrated determinism disagree."*

`assert_run_counts_agree` is that refusal. It raises rather than warns, because
a suite scored at one run per scenario on scenarios that are not deterministic
is reporting a verdict it did not establish.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping, Sequence

#: §46.5's *Scenario verdict* base for a non-deterministic oracle.
#: Primary source: ARCH-06
#: ARCH-06 §46.5 — *"a base of 500 runs"*. Not chosen here.
RUN_COUNT_NON_DETERMINISTIC = 500

#: §3.1's base for a demonstrably deterministic oracle.
RUN_COUNT_DETERMINISTIC = 1

#: §3.2's minimum. *"at least twice within one gate run"* — two is the floor the
#: clause sets, not a figure chosen here, and more is permitted.
MINIMUM_REPEATS = 2


class DeterminismNotDemonstrated(Exception):
    """§5.2. A suite was scored at a run count its evidence does not support."""


@dataclass(frozen=True)
class ScenarioDemonstration:
    """What repeated execution of one scenario showed."""
    scenario_id: str
    repeats: int
    verdicts: tuple
    failure_classes: tuple

    @property
    def deterministic(self) -> bool:
        """Identical verdict AND identical failure class across every repeat."""
        if self.repeats < MINIMUM_REPEATS:
            return False
        return (len(set(self.verdicts)) == 1
                and len(set(self.failure_classes)) == 1)

    @property
    def run_count(self) -> int:
        """§3.1. The run count follows the demonstration, automatically."""
        return (RUN_COUNT_DETERMINISTIC if self.deterministic
                else RUN_COUNT_NON_DETERMINISTIC)

    def summary(self) -> str:
        if self.deterministic:
            return (f"{self.scenario_id}: deterministic over {self.repeats} "
                    f"executions ({self.verdicts[0]}, class "
                    f"{self.failure_classes[0]}) — run count "
                    f"{self.run_count}")
        if self.repeats < MINIMUM_REPEATS:
            return (f"{self.scenario_id}: NOT DEMONSTRATED — {self.repeats} "
                    f"execution(s), fewer than {MINIMUM_REPEATS}. Absence of "
                    "evidence of variation is not evidence of its absence — "
                    f"run count {self.run_count}")
        return (f"{self.scenario_id}: NON-DETERMINISTIC — verdicts "
                f"{self.verdicts}, classes {self.failure_classes} — run count "
                f"{self.run_count}")


@dataclass(frozen=True)
class SuiteDemonstration:
    """The whole suite's demonstration, as one object a gate run can carry."""
    scenarios: Mapping[str, ScenarioDemonstration]

    @property
    def all_deterministic(self) -> bool:
        return all(d.deterministic for d in self.scenarios.values())

    @property
    def non_deterministic(self) -> tuple:
        return tuple(sorted(s for s, d in self.scenarios.items()
                            if not d.deterministic))

    def run_count_for(self, scenario_id: str) -> int:
        try:
            return self.scenarios[scenario_id].run_count
        except KeyError:
            # §3.2: no demonstration means non-deterministic, never a default
            # to the cheaper answer.
            return RUN_COUNT_NON_DETERMINISTIC

    @property
    def run_counts(self) -> dict:
        return {s: d.run_count for s, d in self.scenarios.items()}

    def summary(self) -> str:
        """§3.1: the report states which scenarios were run at which count."""
        det = sum(1 for d in self.scenarios.values() if d.deterministic)
        total = len(self.scenarios)
        head = (f"determinism demonstrated for {det} of {total} scenario(s) "
                f"at {RUN_COUNT_DETERMINISTIC} run each; "
                f"{total - det} at {RUN_COUNT_NON_DETERMINISTIC}")
        if self.all_deterministic:
            return head
        return head + "\n  NON-DETERMINISTIC: " + ", ".join(
            self.non_deterministic)


def demonstrate(scenario_id: str, execute: Callable[[str], tuple], *,
                repeats: int = MINIMUM_REPEATS) -> ScenarioDemonstration:
    """Execute one scenario `repeats` times and compare.

    `execute(scenario_id)` returns `(verdict, failure_class)`. Passed in rather
    than imported so this module knows nothing about either harness — the same
    reason `spread_monitor` takes its reference figure as an argument.
    """
    if repeats < MINIMUM_REPEATS:
        raise ValueError(
            f"§3.2 requires at least {MINIMUM_REPEATS} executions; {repeats} "
            "would demonstrate nothing")
    verdicts, classes = [], []
    for _ in range(repeats):
        verdict, failure_class = execute(scenario_id)
        verdicts.append(verdict)
        classes.append(failure_class)
    return ScenarioDemonstration(
        scenario_id=scenario_id, repeats=repeats,
        verdicts=tuple(verdicts), failure_classes=tuple(classes))


def demonstrate_suite(scenario_ids: Sequence[str],
                      execute: Callable[[str], tuple], *,
                      repeats: int = MINIMUM_REPEATS) -> SuiteDemonstration:
    return SuiteDemonstration(
        {s: demonstrate(s, execute, repeats=repeats) for s in scenario_ids})


def assert_run_counts_agree(demonstration: SuiteDemonstration,
                            run_counts: Mapping[str, int]) -> None:
    """§5.2. Refuse a suite whose run counts and evidence disagree.

    Raises rather than warns: a suite scored at one run per scenario on
    scenarios that were never shown to be deterministic is reporting a verdict
    it did not establish.
    """
    disagreements = []
    for scenario_id, claimed in run_counts.items():
        supported = demonstration.run_count_for(scenario_id)
        if claimed != supported:
            disagreements.append(
                f"{scenario_id}: scored at {claimed} run(s), evidence supports "
                f"{supported}")
    if disagreements:
        raise DeterminismNotDemonstrated(
            "§5.2 — run count and demonstrated determinism disagree:\n  "
            + "\n  ".join(disagreements))
