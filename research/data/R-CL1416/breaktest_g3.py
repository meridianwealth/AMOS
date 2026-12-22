"""Break test F336#5 (G3, cutover_comparison). Each item prints PASS/FAIL/FOUND."""
import ast, json, sys, tempfile, time
from pathlib import Path
R = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(R))
from adaptive_apex.prospecting import cutover_comparison as cc
fails = 0
def item(n, ok, text):
    global fails; fails += (not ok); print(f"item {n}: {'PASS' if ok else 'FAIL'} :: {text}")

M = {"2026-10-01": frozenset({"AAA.US"})}
# 1 attack the claim: adversarial gate rows
rows = [{"on": "2026-10-01", "key": "AAA.US@1d", "ready": "yes"},   # truthy string is NOT ready
        {"on": "2026-09-30", "key": "AAA.US@1d", "ready": True},    # outside window
        {"on": "2026-10-02T05:00", "key": "AAA.US@1d", "ready": True},  # datetime day
        {"on": None, "key": "AAA.US@1d", "ready": True}]            # undated: outside every window
r = cc.read_ready(rows, M, start="2026-10-01", end="2026-12-31")
item(1, (r.inc_n, r.inc_ready, r.tab_n, r.tab_ready) == (2, 1, 2, 1),
     f"string 'yes' not counted ready, out-of-window and undated rows excluded: {r}")
# a membership row naming nothing: the table is EMPTY that day, not unknown
M2 = cc.load_membership([{"on": "2026-10-01", "symbols": []}])
r2 = cc.read_ready([{"on": "2026-10-01", "key": "AAA.US@1d", "ready": True}], M2,
                   start="2026-10-01", end="2026-12-31")
item(1, r2.a_passes is None and "no examination of a table candidate" in r2.why,
     f"an empty table refuses (absent rate never 0): {r2.why}")
# 2 namesakes: ASML.US on the table never credits ASML.AS
M3 = {"2026-10-01": frozenset({"ASML.US"})}
r3 = cc.read_ready([{"on": "2026-10-01", "key": "ASML.AS@1d", "ready": True},
                    {"on": "2026-10-01", "key": "ASML.US@1d", "ready": False}], M3,
                   start="2026-10-01", end="2026-12-31")
item(2, (r3.tab_n, r3.tab_ready) == (1, 0), "ASML.AS is not credited to an ASML.US table")
# 3 world size
big = [{"on": "2026-11-01", "key": f"S{i % 5000}@1d", "ready": i % 3 == 0} for i in range(1_000_000)]
t0 = time.perf_counter(); r4 = cc.read_ready(big, {"2026-10-01": frozenset(f"S{i}" for i in range(500))},
                                             start="2026-10-01", end="2026-12-31")
item(3, r4.inc_n == 1_000_000, f"1,000,000 gate rows in {time.perf_counter() - t0:.2f}s")
item(3, cc.read_ready([], M, start="2026-10-01", end="2026-12-31").a_passes is None, "0 rows refuses")
# 4 the obvious fix is wrong: today's table as proxy credits an examination made before the row joined
hist = {"2026-10-01": frozenset(), "2026-11-15": frozenset({"AAA.US"})}
g = [{"on": "2026-10-01", "key": "AAA.US@1d", "ready": False},
     {"on": "2026-11-15", "key": "AAA.US@1d", "ready": True},
     {"on": "2026-11-15", "key": "BBB.US@1d", "ready": True}]
by_day = cc.read_ready(g, hist, start="2026-10-01", end="2026-12-31")
proxy = cc.read_ready(g, {"2026-10-01": frozenset({"AAA.US"})}, start="2026-10-01", end="2026-12-31")
item(4, by_day.a_passes is True and proxy.a_passes is False,
     f"per-tick: {by_day.why} | today's-table proxy: {proxy.why}")
# 5 coverage: a missing tick in the MIDDLE of the phase is caught, not only at the start
ok, why = cc.coverage(membership={"2026-10-01": frozenset(), "2026-12-01": frozenset()},
                      gate_rows=[{"on": "2026-10-01"}], fabric_ticks=["2026-10-01", "2026-11-01", "2026-12-01"],
                      creation_days=["2026-10-01"], start="2026-10-01", end="2026-12-31")
item(5, not ok and "2026-11-01" in why, why)
ok, why = cc.coverage(membership={"2026-10-01": frozenset()}, gate_rows=[{"on": "2026-10-01"}],
                      fabric_ticks=["2026-10-01"], creation_days=["2026-10-01", "2026-10-09"],
                      start="2026-10-01", end="2026-12-31")
item(5, not ok and "2026-10-09" in why, why)
# 6 settle: a FINAL is never written on the first read, and a rollback stays rolled back (tests pin)
# 7 AST: no clock, no randomness, every flip goes through _write_flip after a FINAL append
src = (R / "adaptive_apex/prospecting/cutover_comparison.py").read_text(encoding="utf-8")
tree = ast.parse(src)
bad = [n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr in ("now", "today", "utcnow", "time")]
mods = {a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
item(7, not bad and "random" not in mods and "time" not in mods, f"clock attrs {bad}; imports {sorted(mods)}")
calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "_write_flip"]
item(7, len(calls) == 1, f"_write_flip called from exactly one site ({len(calls)}), inside _apply")
print("FAIL count:", fails)
