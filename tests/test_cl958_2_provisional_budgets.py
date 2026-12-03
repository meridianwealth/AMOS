"""F74 / CL-958, R-CL958-2, PROVISIONAL (session A6, 2026-12-02; Hussain's standing rule, ledger 0766b79b):
the two never-GREEN default-budget gates that read GREEN alone carry addendum 984's budget (three times one
solo measurement), held OFF until the ruling: they are not in GATE_BUDGETS_S while R_CL958_2_ADDENDUM is
None. Research: research/R-CL958-2-never-green-timeouts-four-steps.md (step 3 f24bf2d5, results f6ec3faa).
"""
from __future__ import annotations

import math
from pathlib import Path

from adaptive_apex.governance import release_gates as G

REPO = Path(G.__file__).resolve().parents[2]


def test_the_provisional_budgets_are_984s_rule_on_their_solo_measurements():
    assert set(G.PROVISIONAL_BUDGETS_S) == {"scripts/mc_cl616_robust_szz.py", "scripts/mc_cl894_world_inputs.py"}
    for g, (budget, solo) in G.PROVISIONAL_BUDGETS_S.items():
        assert (REPO / g).is_file(), g
        assert solo > G.TIMEOUT_S                       # 984's scope: outruns the default alone
        assert budget == math.ceil(G.BUDGET_MULTIPLE * solo)


def test_plant_none_is_in_force_before_the_ruling():
    # 2026-12-03 (F120, session A6): R-CL958-2 RATIFIED in addendum 1542, so both budgets are now IN FORCE,
    # each in GATE_BUDGETS_S at exactly its provisional figure (the name stays: a test is edited, never renamed away)
    assert G.R_CL958_2_ADDENDUM == 1542
    assert {g: G.GATE_BUDGETS_S[g] for g in G.PROVISIONAL_BUDGETS_S} ==         {g: b for g, (b, _s) in G.PROVISIONAL_BUDGETS_S.items()}


def test_twin_before_the_ruling_each_runs_on_the_default_budget(tmp_path):
    seen = {}

    def runner(argv, cwd, timeout):
        seen[argv[1].replace("\\", "/")] = timeout
        return {"rc": 0, "seconds": 1.0, "tail": "ok", "out": "ok"}

    sel = {"gates": {g: ["test"] for g in G.PROVISIONAL_BUDGETS_S}, "changed_modules": [], "ungated": [],
           "gated": [], "harness_changed": False}
    for g in G.PROVISIONAL_BUDGETS_S:
        p = tmp_path / g
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("import sys\n\n\ndef main():\n    return 1\n\n\nif __name__ == '__main__':\n"
                     "    sys.exit(main())\n", encoding="utf-8")
    G.run_gates(tmp_path, sel, python="python", on="2026-12-02", runner=runner, slots=None)
    # 2026-12-03 (F120): in force since addendum 1542, each runs on its own budget, never the default
    assert seen == {g: b for g, (b, _s) in G.PROVISIONAL_BUDGETS_S.items()}
    assert all(t > G.TIMEOUT_S for t in seen.values())
