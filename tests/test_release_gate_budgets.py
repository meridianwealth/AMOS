"""F118 / CL-423 (RULED by Hussain, ledger addendum 950): nine gates carry a
declared, dated per-gate budget, twice the runtime measured 2026-10-28; every
other gate keeps `TIMEOUT_S`, and a gate past its budget still reads TIMEOUT.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import release_gates as G

GATE = ("import sys\n\n\ndef main():\n    return 0 if len(sys.argv) > 99 else 1\n\n\n"
        "if __name__ == '__main__':\n    sys.exit(main())\n")


def _release(tmp_path, names):
    for n in names:
        p = tmp_path / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(GATE, encoding="utf-8")
    return {"gates": {n: "test" for n in names}, "changed_modules": ["adaptive_apex/x.py"],
            "ungated": [], "gated": [], "harness_changed": False}


def _recording_runner(seen):
    def run(argv, cwd, timeout):
        seen[argv[1]] = timeout
        return {"rc": 0, "tail": "ok", "seconds": 0.0}
    return run


def test_the_nine_named_gates_get_their_declared_budget_and_every_other_gate_the_default(tmp_path):
    named = sorted(G.GATE_BUDGETS_S)
    other = "scripts/mc_unbudgeted.py"
    sel = _release(tmp_path, [*named, other])
    seen = {}
    out = G.run_gates(tmp_path, sel, python="py", on="2026-10-28", runner=_recording_runner(seen))
    # ~~9~~ -> 11, dated 2026-10-28 (session prod-49): mc_cl242_sitting_reach and
    # mc_f56_done_credit budgeted under the same rule on Hussain's "yes" (relayed
    # by amos-assistant); the criterion below is unchanged
    # ~~11~~ -> 12, dated 2026-10-28 (session prod-07): mc_f21_commit_route
    # budgeted under the same rule on prod-18's measurement; criterion unchanged
    # ~~12~~ -> 13, dated 2026-10-28 (session prod-07): mc_cl410_series_clock
    # budgeted under the same rule on this session's measurement; criterion unchanged
    # ~~13~~ -> 14, dated 2026-10-29 (session prod-07): mc_cl415_sibling_identity
    # budgeted under the same rule on this session's measurement; criterion unchanged
    assert len(named) == 14
    for g in named:
        assert seen[g] == G.GATE_BUDGETS_S[g] == out[g]["budget_s"] > G.TIMEOUT_S
    assert seen[other] == G.TIMEOUT_S == out[other]["budget_s"]


def test_each_budget_is_twice_its_dated_measurement_rounded_up():
    """The provenance is on the line: each budget's comment carries the
    measured runtime, and the budget is that figure doubled, rounded up."""
    import math
    import re
    src = Path(G.__file__).read_text(encoding="utf-8")
    pairs = re.findall(r'"(scripts/mc_\w+\.py)": (\d+),\s+# measured ([\d.]+) s', src)
    assert G.GATE_BUDGETS_MEASURED_ON == "2026-10-28"
    assert {g for g, _, _ in pairs} == set(G.GATE_BUDGETS_S)
    for g, budget, measured in pairs:
        assert int(budget) == G.GATE_BUDGETS_S[g] == math.ceil(2 * float(measured))


def test_plant_a_budgeted_gate_past_its_budget_still_reads_timeout_and_fails(tmp_path):
    g = sorted(G.GATE_BUDGETS_S)[0]
    sel = _release(tmp_path, [g])

    def slow(argv, cwd, timeout):
        return {"rc": None, "timed_out": True, "tail": "TIMEOUT", "seconds": float(timeout)}
    out = G.run_gates(tmp_path, sel, python="py", on="2026-10-28", runner=slow)
    assert out[g]["verdict"] == G.TIMEOUT
    assert G.reading(sel, out)["status"] == G.FAIL
