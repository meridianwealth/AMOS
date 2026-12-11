"""F326 / CL-1406 break test (FIX_DRILL step 14), one section per prescribed item.

Run from the worktree root:  py -3.14 research/data/R-CL1406/breaktest.py <live fabric_ledger.jsonl> <envelope.json>
Reads the live stores READ ONLY. Prints one PASS/FAIL line per item and exits 1 on any FAIL.
"""
from __future__ import annotations

import ast
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, ".")
sys.path.insert(0, "tests")

from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
from adaptive_apex.prospecting.fabric_ledger import FabricLedger, FabricEvent

LEDGER, ENVELOPE = sys.argv[1], sys.argv[2]
fails = []


def say(item, ok, detail):
    print(f"{'PASS' if ok else 'FAIL'} [{item}] {detail}")
    if not ok:
        fails.append(item)


# 1 + 2. attack the claim on a file I did not write: the WHOLE live ledger through the new
# reader (legacy rows must still parse) and the new folds.
rows = FabricLedger.read_all(LEDGER)
spend = BudgetGovernor.spend_from_ledger(LEDGER)
env = Envelope.load(ENVELOPE)
by_period = BudgetGovernor.spend_by_period(env, LEDGER, "2026-12-11")
old_dfc = sum(float((e.cost_vector or {}).get("data_fetch_cost", 0.0) or 0.0) for e in rows)
say("attack the claim / files I did not write", spend["compute"] is None
    and by_period["compute"] is None and spend["data_fetch_cost"] == old_dfc,
    f"{len(rows)} live rows parsed; compute spend {spend['compute']!r} (was 0.0); "
    f"data_fetch_cost {spend['data_fetch_cost']} == raw sum {old_dfc}; tokens {spend['tokens']}")
gov = BudgetGovernor.for_tick(env, LEDGER, "2026-12-11")
say("dual prices unmoved", all(v == 0.0 or k in ("calendar_time", "pilot_capital")
                                for k, v in gov.dual_prices.items()),
    f"prices {gov.dual_prices}")

# 4. the obvious fix (write None, fold by SKIPPING None) still reads compute 0.0 on the legacy store.
skip = sum(float(v) for e in rows if e.cost_vector
           for k, v in e.cost_vector.items() if k == "compute" and v is not None)
say("obvious fix is wrong", skip == 0.0 and spend["compute"] is None,
    f"skip-None fold reads compute {skip} over {len(rows)} rows: the defect survives it")

# 3. vary the world size: proposals vs shortfalls as the cut widens, through the real run_tick.
import test_cl1406_unmetered_cost as T  # noqa: E402

prev_short = None
mono = True
seen = []
for top_n in (1, 2, 3, 4, 5, 6, 50):
    with tempfile.TemporaryDirectory() as d:
        ents = T._tick(pathlib.Path(d), provider="governed", top_n=top_n)
    props = [e for e in ents if e.event is FabricEvent.ACQUISITION_PROPOSAL]
    short = sum("SHORTFALL" in (e.reason or "") for e in props)
    costed = all(e.cost_vector and e.cost_vector["data_fetch_cost"] == 1.0 for e in props)
    seen.append((top_n, len(props), short, costed))
    mono &= costed and len(props) == 2 and (prev_short is None or short <= prev_short)
    prev_short = short
say("vary the world size", mono, f"(top_n, proposals, shortfalls, all costed): {seen}")

# 7. walk the AST: every cost_vector= keyword in the prospecting package and its source.
zero_writers = []
for f in sorted(pathlib.Path("adaptive_apex/prospecting").glob("*.py")):
    tree = ast.parse(f.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "cost_vector":
            src = ast.unparse(node.value)
            if "ZERO" in src or "0.0" in src:
                zero_writers.append(f"{f.name}:{node.value.lineno} {src}")
say("walk it on the AST", not zero_writers,
    "cost_vector= sources built from a zero literal: " + (", ".join(zero_writers) or "none"))

sys.exit(1 if fails else 0)
