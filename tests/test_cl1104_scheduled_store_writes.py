"""F140 / CL-1104 (R-CL1104-1, PROVISIONAL) — the SCHEDULED processes are in
the in-place-write census too, with a recorded backlog that may only shrink.

THE GAP (R3): `store_write_census.census` read only the daemon's `LOOPS`, so
the three processes the task scheduler starts — the Health Watcher every five
minutes, the nightly health checker and the nightly backup — could rewrite a
store in place with nothing naming it. Measured 2026-12-10 (research/
R-CL1103-1104-estate-census-selection.md section 7): 5, 3 and 85 undeclared
in-place sites, among them the watcher's own state file every five minutes.

WHAT THIS PINS, beyond the row's "add the nightly": the population is READ
from the tracked `scripts/*.cmd` (`scheduled_scripts`), so a fourth scheduled
task joins by its .cmd with no one listing it; a site NOT in `BACKLOG` fails
(no new torn-write route into a scheduled process can land); a `BACKLOG`
entry that no longer matches fails as stale (the record shrinks, never rots).
The backlog is a recorded debt, logged through the door as its own row
(CL-1418, cluster F98-IN-PLACE-STORE-WRITES), not a declaration that the
sites are safe: fixing them is that row's build.
`loop_scripts` and its five consumers are untouched (option O1 broken).
"""
from __future__ import annotations

import sys
import textwrap
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import store_write_census as C  # noqa: E402

#: (file, function, line text) -> how many undeclared IN_PLACE / MULTI_APPEND
#: sites with that key the scheduled processes reach. Recorded 2026-12-11 on
#: the tree at 1fbc6563 (derived from data: `C.census(REPO, loops=C.scheduled_scripts(REPO))`).
#: It may only SHRINK: lower or remove an entry in the same commit that fixes
#: or declares its site. Never add one: route the new write through
#: adaptive_apex.runtime.durable_replace, or declare it in DECLARED_SITES.
#: Shrunk 2026-12-21 (F98 / CL-1475, session A8, tree f6b073f4): 60 keys removed, every one reached
#: ONLY because `release_gates.GATE_BUDGETS_S` (gate -> seconds) was read as launches; the census now
#: skips a table of names mapped to numbers (`store_write_census._walk_launch`,
#: tests/test_cl1104_budget_table_not_a_launch.py). Derived from data: the census before and after
#: on that tree, 108 and 25 findings, 0 new (research/R-CL1418-budget-table-reach.md).
#: Emptied 2026-12-21 (F98 / CL-1418, session A8, tree 1c5c10c1): every entry below was struck by
#: the commit that fixed or declared its site: eight moved to adaptive_apex.runtime.durable_replace,
#: seventeen declared in DECLARED_SITES with the caller that makes each private
#: (research/R-CL1418-scheduled-backlog.md; tests/test_cl1418_scheduled_writes_kill_safe.py).
#: The former entries are kept below as `_BACKLOG_AT_23BA363D`, read by no test, as the record of
#: what was cleared; nothing was added.
BACKLOG = {}

_BACKLOG_AT_23BA363D = {
    ('adaptive_apex/governance/backup.py', '_put',
     'with open(dest, "wb") as fh:'): 1,
    ('adaptive_apex/governance/backup.py', 'store_restore_drill',
     'shutil.copyfile(src, dst)'): 1,
    ('adaptive_apex/governance/handoff_check.py', '_own_head_copy',
     'with open(repo / tmp, "x", encoding="utf-8", newline="") as fh:'): 1,
    ('adaptive_apex/governance/pytest_launch.py', 'selection_args',
     'with open(path, "wb") as fh:            # bytes: one test per line on every platform'): 1,
    ('adaptive_apex/governance/record_shield.py', '_scratch_copy',
     'shutil.copyfile(src, dest)'): 1,
    ('adaptive_apex/governance/refetch_record.py', 'write_record',
     'p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\\n", encoding="utf-8")'): 1,
    ('adaptive_apex/governance/release.py', 'export',
     'with open(dest / MANIFEST, "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/governance/release.py', 'export',
     'with open(dest / STAMP, "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/governance/scratch.py', 'make_root',
     '(root / OWNER_FILE).write_text('): 1,
    ('adaptive_apex/governance/sealed_suite.py', 'run',
     '(g / "sitecustomize.py").write_text(guard_source(root, work, fence_roots, lane), encoding="utf-8")'): 1,
    ('adaptive_apex/governance/suite_compare.py', '_write_guard_plugin',
     'path.write_text(src, encoding="utf-8")'): 1,
    ('adaptive_apex/governance/suite_compare.py', '_write_store_guard_plugin',
     'path.write_text(src, encoding="utf-8")'): 1,
    ('adaptive_apex/governance/suite_lanes.py', 'write_report',
     'with open(path, "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/governance/verify_record.py', 'write_record',
     'p.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\\n", encoding="utf-8")'): 1,
    ('adaptive_apex/health/backfill.py', 'backfill',
     'with open(ctx._chart_path, "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/health/backfill.py', 'backfill',
     'with open(marker_path, "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/health/checkers/grounded.py', 'halt',
     'with open(self.path, "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/health/checkers/grounded.py', 'lift',
     'with open(self.path, "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/health/crew_page.py', 'render_crew_page',
     'with open(path, "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/health/harmony_nightly.py', 'save_joints',
     'with open(os.path.join(health_root, JOINTS_BASENAME), "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/health/machine_probe.py', 'run',
     'with open(p, "wb") as fh:            # a private scratch file, removed below: not a store'): 1,
    ('adaptive_apex/health/self_test.py', 'world',
     'with open(_os.path.join(root, "data", "trials", "kc4_pool.jsonl"), "w",'): 1,
    ('adaptive_apex/runtime/kill_trial.py', '_seed',
     'with open(store + ".side", "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/runtime/kill_trial.py', '_seed',
     'with open(store, "w", encoding="utf-8") as fh:'): 1,
    ('adaptive_apex/runtime/kill_trial.py', 'arm_door',
     'p.write_text("date,value\\n2020-01-01,9.0", encoding="utf-8")'): 1,
}

EXPECTED = {"scripts/run_health_watcher.py", "scripts/run_health_checker.py", "scripts/run_backup.py"}


def _key(s):
    return (s["file"], s["fn"], s["text"])


@pytest.fixture(scope="module")
def scheduled():
    return C.census(REPO, loops=C.scheduled_scripts(REPO))


# ------------------------------------------------------------ the live tree --
def test_every_scheduled_cmd_names_the_script_it_runs():
    got = C.scheduled_scripts(REPO)
    assert EXPECTED <= set(got.values()), got
    loops = set(C.loop_scripts(REPO).values())
    assert not (set(got.values()) & loops), "a scheduled script is also a daemon loop; census it once"


def test_no_scheduled_process_gains_an_in_place_write(scheduled):
    have = Counter(_key(s) for s in scheduled["findings"])
    new = [f"{k[0]} {k[1]}: {k[2]}  (x{n - BACKLOG.get(k, 0)})"
           for k, n in sorted(have.items()) if n > BACKLOG.get(k, 0)]
    assert not new, (
        "a scheduled process (scripts/*.cmd) gained a store write in place or an append of one "
        "record in several writes. The watcher runs every five minutes and the nightly is killed "
        "at its task limit, so a kill mid-write leaves the store EMPTY or TORN (F98 / CL-336, "
        "F140 / CL-1104). Route it through adaptive_apex.runtime.durable_replace, or — only if no "
        "reader reads it — declare it in store_write_census.DECLARED_SITES with its class and "
        "reason. Never add it to BACKLOG:\n  " + "\n  ".join(new))


def test_the_backlog_only_shrinks(scheduled):
    have = Counter(_key(s) for s in scheduled["findings"])
    stale = [f"{k[0]} {k[1]}: {k[2]}  (recorded {n}, found {have.get(k, 0)})"
             for k, n in sorted(BACKLOG.items()) if have.get(k, 0) < n]
    assert not stale, ("a BACKLOG site was fixed, declared or moved: lower or remove its entry "
                       "in the same commit, so the record cannot rot:\n  " + "\n  ".join(stale))
    assert all(n >= 1 for n in BACKLOG.values())


# ------------------------------------------------------------ plants / twins --
def _estate(tmp_path, cmd_lines, script_body):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "job.py").write_text(textwrap.dedent(script_body), encoding="utf-8")
    (tmp_path / "scripts" / "job.cmd").write_text("\r\n".join(cmd_lines) + "\r\n", encoding="utf-8")
    return tmp_path


_CMD = ['@echo off', 'rem runs scripts\\not_this.py on a remark line',
        'cd /d "C:\\somewhere"', '"C:\\py\\python.exe" scripts\\job.py --flag >> data\\x.log 2>&1']


def test_a_cmd_names_its_script_and_a_remark_names_nothing(tmp_path):
    repo = _estate(tmp_path, _CMD, "x = 1\n")
    (tmp_path / "scripts" / "not_this.py").write_text("y = 2\n", encoding="utf-8")
    assert C.scheduled_scripts(repo) == {"job": "scripts/job.py"}


def test_a_cmd_running_two_scripts_yields_both(tmp_path):
    repo = _estate(tmp_path, _CMD + ['"C:\\py\\python.exe" scripts/other.py'], "x = 1\n")
    (tmp_path / "scripts" / "other.py").write_text("y = 2\n", encoding="utf-8")
    assert C.scheduled_scripts(repo) == {"job:scripts/job.py": "scripts/job.py",
                                         "job:scripts/other.py": "scripts/other.py"}


def test_plant_an_in_place_write_in_a_scheduled_script_is_a_finding(tmp_path):
    repo = _estate(tmp_path, _CMD, '''
        def persist(p, text):
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(text)
        ''')
    got = C.census(repo, loops=C.scheduled_scripts(repo))
    assert [(f["file"], f["fn"], f["kind"]) for f in got["findings"]] == [
        ("scripts/job.py", "persist", C.IN_PLACE)]


def test_twin_the_temp_then_rename_shape_in_the_same_script_is_not(tmp_path):
    repo = _estate(tmp_path, _CMD, '''
        import os
        def persist(p, text):
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(text)
            os.replace(tmp, p)
        ''')
    got = C.census(repo, loops=C.scheduled_scripts(repo))
    assert got["findings"] == [] and C.scheduled_scripts(repo) == {"job": "scripts/job.py"}
