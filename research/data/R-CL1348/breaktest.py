"""Break test F233-CLOSE-LOCALISATION-COST#1 for CL-1348 (session A11, 2026-12-21). Read-only; re-runnable.

  B1  the real census nodes of the 19 causes: absent at the parent of the commit that added their file, present at
      that commit (node_absent_at on this repository, files I did not write)
  B2  every collected node of the real suite at HEAD reads PRESENT (no false absence; pytest's own node ids)
  B3  small and edge windows: n = 1, 2, 3 with absence at every possible add point, flake 0
  B4  the obvious fix (read a start probe that cannot run as green) names a wrong commit when the worktree fails
"""
import subprocess, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import red_cause as RC, red_cause_probe as RP  # noqa: E402

NODES = [
    "tests/test_f199_stepping_view.py::test_census_no_production_engine_steps_a_rule_unviewed",
    "tests/test_cl699_hermetic_aux.py::test_every_forward_reaching_gate_pins_the_aux_root_or_is_declared_price_only",
    "tests/test_cl853_tool_console_utf8.py::test_plant_every_tool_sets_utf8_before_its_main_can_print",
    "tests/test_f200_append_census.py::test_the_estate_has_no_bare_store_append",
    "tests/test_cl981_script_console_utf8.py::test_plant_every_script_that_prints_nonascii_sets_utf8_first",
    "tests/test_r24_landing_check.py::test_the_real_tree_surveys_without_crashing",
    "tests/test_cl875_gics_vintage.py::test_the_known_name_sets_are_exactly_the_sourced_artifacts",
    "tests/test_cl1104_scheduled_store_writes.py::test_no_scheduled_process_gains_an_in_place_write",
]
fails = []
for n in NODES:
    f = n.split("::")[0]
    add = subprocess.run(["git", "-C", str(REPO), "log", "--diff-filter=A", "--format=%H", "--", f],
                         capture_output=True, text=True).stdout.split()[-1]
    before, at = RP.node_absent_at(REPO, add + "^", n), RP.node_absent_at(REPO, add, n)
    ok = before is True and at is False
    print(f"B1 {'ok ' if ok else 'BAD'} {add[:8]} parent={before} add={at} {n}")
    fails += [] if ok else [f"B1 {n}"]

out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests"],
                     cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
ids = [l.strip() for l in out.splitlines() if "::" in l and not l.startswith(" ")]
texts, false_abs = {}, []
for nid in ids:
    f = nid.split("::")[0].replace("\\", "/")
    if f not in texts:
        p = REPO / f
        texts[f] = p.read_text(encoding="utf-8", errors="replace") if p.exists() else None
    if RC.node_absent_in(nid.replace("\\", "/"), texts[f]):
        false_abs.append(nid)
print(f"B2 {'ok ' if not false_abs and ids else 'BAD'} {len(ids)} collected node ids, {len(false_abs)} read absent "
      f"at HEAD {false_abs[:5]}")
fails += [] if not false_abs and ids else ["B2"]

for n in (1, 2, 3):
    for a in range(0, n):
        for k in range(max(a, 1), n + 1):
            r = RC.find_turn(n, lambda i: RC.ABSENT if i < a else i >= k)
            if r.get("turn") != k:
                fails.append(f"B3 n={n} a={a} k={k} {r}")
print(f"B3 {'ok ' if not any(x.startswith('B3') for x in fails) else 'BAD'} every (n<=3, add a, turn k)")

# B4: worktree fails (None) at states < 40, node present and red from 60. The obvious fix reads None as green.
red = lambda i: None if i < 40 else i >= 60
obvious = RC.find_turn(100, lambda i: False if red(i) is None else red(i))
shipped = RC.find_turn(100, red)
print(f"B4 obvious fix: {obvious.get('turn')} (true 60, but state 0..39 never ran: a red older than 40 would be "
      f"named 40); shipped: {shipped.get('label')} {shipped.get('why')}")
older = lambda i: None if i < 40 else True          # really red since before 40: the obvious fix names 40, wrongly
ob2 = RC.find_turn(100, lambda i: False if older(i) is None else older(i))
sh2 = RC.find_turn(100, older)
ok4 = ob2.get("turn") == 40 and sh2.get("label") == RC.UNKNOWN
print(f"B4 {'ok ' if ok4 else 'BAD'} red since before the failing states: obvious fix names state {ob2.get('turn')} "
      f"(wrong), shipped reads {sh2.get('label')}")
fails += [] if ok4 else ["B4"]
print("FAILS", fails)
print("PASS" if not fails else "FAIL")
