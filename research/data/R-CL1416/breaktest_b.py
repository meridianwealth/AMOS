"""Break test F336-CREATION-OFF-TABLE-SOURCE#4: the (b) reader, adaptive_apex/prospecting/cutover_yield.py.

    py -3.14 research/data/R-CL1416/breaktest_b.py --live <live root>
"""
from __future__ import annotations

import argparse
import ast
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from adaptive_apex.prospecting import cutover_yield as CY  # noqa: E402
from adaptive_apex.prospecting.long_leg import read_pool  # noqa: E402

SP = "edge present: on 4.00 vs off -1.00 bps/day"
SA = "edge absent: on -1.00 vs off 2.00 bps/day"
CP = "p=0.0100 (floor 0.0010, 999 draws, null block, seed 7) edge present at level 0.050: x"
CA = "p=0.4100 (floor 0.0010, 999 draws, null block, seed 7) edge absent at level 0.050: x"
FAILS = []


def ok(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" -- {detail}" if detail else ""))
    if not cond:
        FAILS.append(name)


def row(i, inst, line, date="2026-12-10", **kw):
    r = {"event": "RESOLVED", "trial_id": f"SCREEN-{i}", "date": date,
         "instrument_bar_size": None if inst is None else f"{inst} 1 day", "result_summary": line}
    r.update(kw)
    return r


T = lambda s: s == "T"  # noqa: E731
W = dict(start="2026-12-01", end="2026-12-31")


def item1():
    print("== 1 attack the check's own claim: adversarial rows")
    base = [row(1, "T", SP), row(2, "O", SA), row(3, "T", CP), row(4, "O", CA)]
    cases = {
        "summary None": row(9, "O", None),
        "summary with leading space": row(9, "O", " " + SP),
        "calibrated line, no verdict words": row(9, "O", "p=0.3 (floor ...) inconclusive"),
        "instrument missing": row(9, None, SP),
        "instrument blank string": dict(row(9, "O", SP), instrument_bar_size=""),
    }
    for name, extra in cases.items():
        r = CY.read_yield(base + [extra], on_table=T, **W)
        ok(f"{name} refuses", r.b_passes is None, r.why[:90])
    r = CY.read_yield(base + [row(9, "O", SP, date="2026-12-10T23:59:59Z")], on_table=T, **W)
    ok("ISO datetime date reads by its day", r.incumbent[CY.SIGN].n == 3)
    r = CY.read_yield(base + [row(9, "O", SP, date=None)], on_table=T, **W)
    ok("date None is outside every window", r.incumbent[CY.SIGN].n == 2)
    r = CY.read_yield(base + [dict(row(9, "O", SP), event="OPENED")], on_table=T, **W)
    ok("an OPENED row is not an episode", r.incumbent[CY.SIGN].n == 2)
    r = CY.read_yield(base + [dict(row(1, "T", SA))], on_table=T, **W)
    ok("a later RESOLVED of the same trial wins", r.table[CY.SIGN] == CY.Cell(1, 0))
    legs = CP.replace(": x", ": x; legs: on 3.00 vs off -2.00 bps/day (reported, not the verdict)")
    ok("the legs clause does not flip a calibrated verdict", CY.screen_verdict(legs) == (CY.PRESENT, CY.CALIBRATED))


def item3():
    print("== 3 vary the world size")
    r = CY.read_yield([], on_table=T, **W)
    ok("0 rows refuses", r.b_passes is None)
    r = CY.read_yield([row(1, "T", SP)], on_table=T, **W)
    ok("1 row, a table equal to the incumbent, passes (tie)", r.b_passes is True)
    big = [row(i, "T" if i % 10 == 0 else "O", (SP, SA, CP, CA)[i % 4]) for i in range(1_000_000)]
    t0 = time.perf_counter()
    r = CY.read_yield(big, on_table=T, **W)
    dt = time.perf_counter() - t0
    ok("1,000,000 rows read", r.b_passes is not None and dt < 30, f"{dt:.2f} s, {r.why[:60]}")


def item4():
    print("== 4 try the obvious fix and show it is wrong")
    rows = ([row(f"t{i}", "T", SP if i < 8 else SA) for i in range(10)]
            + [row(f"c{i}", "T", CP if i < 1 else CA) for i in range(5)]
            + [row(f"o{i}", "O", SP if i < 70 else SA) for i in range(90)]
            + [row(f"k{i}", "O", CP if i < 50 else CA) for i in range(195)])
    r = CY.read_yield(rows, on_table=T, **W)
    unweighted = lambda cells: sum(c.rate for c in cells.values()) / len(cells)  # noqa: E731
    ok("pooled (the literal Q-0 read) passes this table", r.b_passes_pooled is True)
    ok("an unweighted mean of version rates (the other obvious fix) is not the incumbent's own rate",
       abs(unweighted(r.incumbent) - r.inc_pooled) > 0.01,
       f"unweighted {unweighted(r.incumbent):.3f} vs pooled {r.inc_pooled:.3f}")
    ok("standardised fails it: worse within the calibrated stratum, level-ish within sign", r.b_passes is False,
       f"tab {r.tab_std:.4f} inc {r.inc_std:.4f}")


def item5(live):
    print("== 5 run it where I did not write the tests: the live pool")
    rows = read_pool(pathlib.Path(live) / "data" / "trials" / "kc4_pool.jsonl")
    r = CY.read_yield(rows, start="2026-10-01", end="2026-12-21", on_table=lambda s: False)
    ok("live window reads; the empty table refuses on its missing strata",
       r.b_passes is None and r.unclassified == 0 and "table ran no episode" in r.why, r.why[:80])
    ok("live incumbent episodes classified", sum(c.n for c in r.incumbent.values()) > 10_000,
       str({v: (c.present, c.n) for v, c in r.incumbent.items()}))


def item7():
    print("== 7 walk it on the AST, not on a string")
    tree = ast.parse((ROOT / "adaptive_apex/prospecting/cutover_yield.py").read_text(encoding="utf-8"))
    mods = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    mods |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    ok("no clock or randomness imported", not (mods & {"time", "datetime", "random", "numpy", "os"}), str(sorted(mods)))
    calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    ok("no open() call: a pure reader of rows supplied", "open" not in calls)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "read_yield")
    # run 1 counted every Return under ast.walk and FAILED at 6: the walk includes the nested refused()'s
    # own return and each `return refused(...)`. The claim is that every return builds a YieldRead.
    rets = [n for n in ast.walk(fn) if isinstance(n, ast.Return)]
    names = [n.value.func.id for n in rets if isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name)]
    ok("every return of read_yield builds a YieldRead or calls refused()",
       len(names) == len(rets) and set(names) <= {"YieldRead", "refused"} and names.count("YieldRead") == 2,
       f"{len(rets)} returns: {names}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    a = ap.parse_args(argv)
    item1(); item3(); item4(); item5(a.live); item7()
    print(f"{len(FAILS)} FAIL" + (": " + "; ".join(FAILS) if FAILS else ""))


if __name__ == "__main__":
    main()
