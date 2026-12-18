"""Break test #3 of F336 (the O-B reader, CL-1416), items 1, 3, 4 and 7. Read-only; run from the worktree:
    py -3.14 research/data/R-CL1416/breaktest_ob.py --live <live root>
Prints one line per check, PASS or FAIL, and exits 1 on any FAIL.
"""
from __future__ import annotations

import argparse
import ast
import json
import pathlib
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from adaptive_apex.prospecting import creation_universe_sync as cus  # noqa: E402
from adaptive_apex.prospecting.emission import carried_mode  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f" :: {detail}" if detail else ""))
    if not ok:
        FAILS.append(name)


def write(d, payload):
    p = pathlib.Path(d) / f"t{time.perf_counter_ns()}.json"
    p.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")
    return str(p)


def item1_attack(d):
    """Attack the claim: adversarial tables never bind wrongly and never crash."""
    row = {"instrument": "BTC-USD", "venue": "kraken", "index_value": 1}
    cases = {
        "ref is a number": ({"mode": "sole_source", "cutover_ref": 123, "rows": [row]}, True),
        "mode missing": ({"cutover_ref": "r", "rows": [row]}, False),
        "mode null": ({"mode": None, "cutover_ref": "r", "rows": [row]}, False),
        "mode upper case": ({"mode": "SOLE_SOURCE", "cutover_ref": "r", "rows": [row]}, False),
        "rows a dict": ({"mode": "sole_source", "cutover_ref": "r", "rows": {"x": row}}, False),
        "rows without instrument": ({"mode": "sole_source", "cutover_ref": "r", "rows": [{"venue": "x"}]}, False),
        "bare list table": ([row], False),
        "truncated json": ('{"mode": "sole_source", "cutover_ref": "r", "rows": [', False),
        "empty file": ("", False),
    }
    for name, (payload, expect_bind) in cases.items():
        try:
            v = cus.load_targeting_view(write(d, payload))
            bind, why = cus.source_binding(v)
            check(f"item1 {name}: bind={bind}", bind == expect_bind, why)
        except Exception as exc:  # noqa: BLE001
            check(f"item1 {name}: no crash", False, f"{type(exc).__name__}: {exc}")
    # FOUND by this break test's first run (2026-12-18): rows naming no instrument bound creation and kept
    # no cell. Fixed in source_binding (named rows only); the case above now expects no bind.
    for name, payload in {"emitter: ref only spaces": {"mode": "sole_source", "cutover_ref": "  "},
                          "emitter: unknown mode": {"mode": "live", "cutover_ref": "r"},
                          "emitter: truncated json": '{"mode": "sole_'}.items():
        mode, ref, why = carried_mode(write(d, payload))
        check(f"item1 {name} -> shadow", (mode, ref) == ("shadow", None), why)
    kept, dropped = cus.bind_to_table([{"no_symbol": 1}, {"symbol": None}], [row])
    check("item1 cells without a symbol are dropped, never crash", (len(kept), dropped) == (0, 2))


def item3_world_size(d, live):
    """Vary the world size: 0, 1, the live table, and 100,000 cells."""
    rows = cus.load_targeting_rows(str(pathlib.Path(live) / "data/prospecting/targeting_table.json"))
    cells = [{"symbol": f"X{i}.US"} for i in range(100_000)] + [{"symbol": "BTC-USD.CC"}]
    t = time.perf_counter()
    kept, dropped = cus.bind_to_table(cells, rows)
    dt = time.perf_counter() - t
    check("item3 100,001 cells against the live table in under 1 s", dt < 1.0, f"{dt:.3f}s kept {len(kept)}")
    kept, dropped = cus.bind_to_table([], rows)
    check("item3 zero cells", (kept, dropped) == ([], 0))
    one = [{"instrument": "BTC-USD", "venue": "kraken"}]
    kept, dropped = cus.bind_to_table([{"symbol": "BTC-USD.CC"}, {"symbol": "BTC-USD"}], one)
    check("item3 one-row table keeps exactly the bridge spelling", [c["symbol"] for c in kept] == ["BTC-USD.CC"])


def item4_obvious_fix(d):
    """The obvious fix, a reader alone, is wrong: on the base emitter a flip is overwritten on the next tick.
    Shown by the base line itself (git show 1aa41359:adaptive_apex/prospecting/emission.py) and by
    saving a table the way the base emitter did, then reading it back."""
    import subprocess
    base = subprocess.run(["git", "show", "1aa41359:adaptive_apex/prospecting/emission.py"],
                          capture_output=True, text=True, cwd=ROOT).stdout
    check("item4 base emitter hard-codes shadow", 'mode="shadow",' in base)
    from adaptive_apex.prospecting.targeting_table import TargetingTable, save
    p = write(d, {"mode": "sole_source", "cutover_ref": "pre-reg#1", "rows": [
        {"instrument": "BTC-USD", "venue": "kraken"}]})
    save(TargetingTable(generated_on="2027-01-02", ledger_ref="x", mode="shadow"), p)   # the base tick
    v = cus.load_targeting_view(p)
    check("item4 reader alone: flip lost after one base tick", v["mode"] == "shadow")
    p2 = write(d, {"mode": "sole_source", "cutover_ref": "pre-reg#1", "rows": []})
    m, r, _ = carried_mode(p2)
    save(TargetingTable(generated_on="2027-01-02", ledger_ref="x", mode=m, cutover_ref=r), p2)   # this build
    v2 = cus.load_targeting_view(p2)
    check("item4 with carried_mode: flip survives the tick", (v2["mode"], v2["cutover_ref"]) == ("sole_source", "pre-reg#1"))


def item7_ast():
    """Walk loop_background.main on the AST: bind_to_table is called only under `if _bind`, before
    attention_order, and attention_order reads the same rows."""
    src = (ROOT / "scripts/loop_background.py").read_text(encoding="utf-8")
    main = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "main")
    calls = [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    line = {c.func.id: c.lineno for c in calls if c.func.id in ("bind_to_table", "attention_order",
                                                                "source_binding", "load_targeting_view")}
    check("item7 all four calls present", len(line) == 4, str(line))
    check("item7 bind before attention_order", line.get("bind_to_table", 1e9) < line.get("attention_order", 0))
    guarded = any(isinstance(n, ast.If) and isinstance(n.test, ast.Name) and n.test.id == "_bind"
                  and any(isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "bind_to_table"
                          for c in ast.walk(n)) for n in ast.walk(main))
    check("item7 bind_to_table only under `if _bind`", guarded)
    loads_rows = [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                  and n.func.id == "load_targeting_rows"]
    check("item7 no second rows reader in main", not loads_rows, f"{len(loads_rows)} found")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as d:
        item1_attack(d)
        item3_world_size(d, a.live)
        item4_obvious_fix(d)
    item7_ast()
    print(f"{len(FAILS)} FAIL")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
