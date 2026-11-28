"""CL-358 (F22): THE CENSUS — no harness may set GIT_DIR / GIT_WORK_TREE except
through `git_env.pointed`, and in a file that builds scratch repositories
(git `init` or `clone`) every git subprocess takes its environment from
`git_env`.

Why a census and not a review: on 2026-10-22 the three launchers exported the
live GIT_DIR, and 41 files that build scratch repositories inherited whatever
environment they were given; one of them (`mc_f21_commit_route.py`'s World)
committed "base" to the live branch (fb81af0). Zero at HEAD is the pin; a NEW
unscrubbed site fails here, named by file and line.

The census reads git argv written as a list literal starting "git" — an argv
built elsewhere and passed by name is not seen (stated in `git_env`).
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import git_env

REPO = Path(__file__).resolve().parents[1]


def test_no_unscrubbed_git_site_and_no_git_dir_setter_in_the_tree():
    found = git_env.census(REPO)
    assert found == [], "\n".join(f"{f['path']}:{f['line']} {f['kind']} — {f['why']}" for f in found)


def test_the_census_finds_an_unscrubbed_scratch_builder_and_passes_its_twin():
    plant = "import subprocess\nsubprocess.run(['git', 'init', '-q'], cwd='x')\n"
    twin = ("import subprocess\nfrom adaptive_apex.governance import git_env\n"
            "subprocess.run(['git', 'init', '-q'], cwd='x', env=git_env.scratch_env('x'))\n")
    assert [f["kind"] for f in git_env.census_source("scripts/p.py", plant)] == ["SCRATCH_UNSCRUBBED"]
    assert git_env.census_source("scripts/t.py", twin) == []


def test_the_census_finds_a_git_dir_setter_in_every_spelling():
    for src in ("import os\nos.environ['GIT_DIR'] = 'x'\n",
                "env = {}\nenv.update(GIT_DIR='x')\n",
                "env = {'GIT_WORK_TREE': 'x'}\n",
                "env = dict(GIT_DIR='x')\n"):
        assert [f["kind"] for f in git_env.census_source("tests/x.py", src)] == ["SETS_GIT_DIR"], src


def test_one_clean_binding_does_not_launder_an_unscrubbed_one():
    src = ("import os, subprocess\nfrom adaptive_apex.governance import git_env\n"
           "def a():\n    e = git_env.scrubbed()\n    subprocess.run(['git', 'init'], env=e)\n"
           "def b():\n    e = dict(os.environ)\n    subprocess.run(['git', 'commit'], env=e)\n")
    found = git_env.census_source("scripts/x.py", src)
    assert len(found) == 2, found               # e has an unscrubbed binding, so neither call is clean


def test_a_runner_function_returning_the_helper_counts_as_scrubbed():
    src = ("import subprocess\nfrom adaptive_apex.governance import git_env\n"
           "def _env():\n    return git_env.scrubbed(X='1')\n"
           "subprocess.run(['git', 'init'], env=_env())\n")
    assert git_env.census_source("scripts/x.py", src) == []


def test_a_declared_plant_is_exempt_and_a_new_setter_beside_it_is_not(monkeypatch):
    """A declaration covers its exact line, never its file (2026-10-23)."""
    line = "env = dict(GIT_DIR='x')   # planted"
    monkeypatch.setattr(git_env, "PLANTED_SETTERS", {"scripts/p.py": {line: "a test plant"}})
    assert git_env.census_source("scripts/p.py", line + "\n") == []
    beside = line + "\nenv2 = dict(GIT_WORK_TREE='y')\n"
    assert [f["line"] for f in git_env.census_source("scripts/p.py", beside)] == [2]
    assert [f["kind"] for f in git_env.census_source("scripts/q.py", line + "\n")] == ["SETS_GIT_DIR"]


def test_no_planted_setter_declaration_is_stale():
    assert git_env.stale_plants(REPO) == []


def test_a_stale_declaration_is_named(monkeypatch, tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "p.py").write_text("x = 1\n", encoding="utf-8")
    monkeypatch.setattr(git_env, "PLANTED_SETTERS", {"scripts/p.py": {"env = dict(GIT_DIR='x')": "gone"}})
    assert git_env.stale_plants(tmp_path) == ["scripts/p.py: env = dict(GIT_DIR='x')"]


def test_git_env_pulls_no_script_into_the_loops_it_serves(tmp_path):
    """git_env is imported by code the standing loops run, so whatever its
    closure reaches is code those loops "run" for the deploy gate and the
    loop-stage census. A string constant ending in the Python suffix is a
    RUN edge to `import_closure` (2026-10-23: a declaration dict naming the
    gate's path took the tester's closure from 200 files to 849). Plant: the
    same module with one such constant reaches the script."""
    import pathlib
    from adaptive_apex.governance.import_closure import closure
    src = REPO / "adaptive_apex" / "governance" / "git_env.py"
    files, _ = closure([src], REPO.resolve())
    rels = {pathlib.Path(f).resolve().relative_to(REPO.resolve()).as_posix() for f in files}
    gates = sorted(r for r in rels if r.startswith("scripts/mc_"))
    assert gates == [], gates                                   # no gate runs inside a loop
    assert not rels & set(git_env.PLANTED_SETTERS), rels & set(git_env.PLANTED_SETTERS)
    gov = tmp_path / "adaptive_apex" / "governance"
    gov.mkdir(parents=True)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "mc_x.py").write_text("x = 1\n", encoding="utf-8")
    (gov / "m.py").write_text('DECL = {"scripts/mc_x.py": {"line": "why"}}\n', encoding="utf-8")
    planted, _ = closure([gov / "m.py"], tmp_path.resolve())
    assert any(pathlib.Path(f).name == "mc_x.py" for f in planted)
