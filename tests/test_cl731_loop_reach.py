"""CL-731 (F140-CLOSE-COST, session A9, 2026-11-16): the standing loops must not reach the close.

CL-601's mechanism by a second route (logged by A3): `alerts/rules.py` imports `clear_rule`, whose
`red_returned` lazily imports `dispatcher` (bd42c7ad), and `dispatcher.read_world` lazily imported
`handoff_check` (2c408339) only to borrow `_tools_module("fold_clusters")`. That put `release_gates` and
28 `scripts/mc_` gates into the alerts and executor loops' closure, and turned
`tests/test_f98_store_writes.py`'s census red on the working line. The walker is the census's own
(`import_closure.closure`), so this pins the exact reach the census reads."""
from pathlib import Path

from adaptive_apex.governance.import_closure import closure

REPO = Path(__file__).resolve().parents[1]
CLOSE = {"adaptive_apex/governance/handoff_check.py", "adaptive_apex/governance/release_gates.py"}


def _reach(rel: str) -> set:
    got, _ = closure([REPO / rel], REPO, follow_subprocesses=False)
    out = set()
    for f in got:
        try:
            out.add(Path(f).resolve().relative_to(REPO).as_posix())
        except ValueError:
            pass
    return out


def test_plant_the_dispatcher_does_not_reach_the_close():
    """RED on dba19475: read_world's lazy import of handoff_check."""
    assert not (_reach("adaptive_apex/governance/dispatcher.py") & CLOSE)


def test_plant_clear_rule_which_the_alerts_loop_imports_does_not_reach_the_close():
    assert not (_reach("adaptive_apex/governance/clear_rule.py") & CLOSE)


def test_twin_the_close_still_reaches_itself():
    """The walker is not blind: the close's own entry still reaches handoff_check and release_gates."""
    assert CLOSE <= _reach("tools/handoff_check.py")
