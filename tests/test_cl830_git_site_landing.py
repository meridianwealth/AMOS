"""F22 / CL-830, CL-849: the git_env census is read at LANDING, and it never names a correct site.

The gap (research/R-CL830-git-site-landing.md): the census
(`tests/test_git_env_census.py`) is a folder scanner, so no focused set selects
it for a new test or mc_ script and the commit route never ran it; four commits
on 2026-11-17 landed six unscrubbed scratch-repo git calls and the census stayed
red at HEAD. And (CL-849) the reader counted a module imported under an alias
(`git_env as GE`, `GE.scratch_env(...)`) as unscrubbed, so a correct site was
named a defect. `git_env.landing_regressions` gives the commit route the census
findings a commit ADDS (never one it inherits); `_helper_names` reads aliases.
The plants are RED on the parent of the fix; each has a GREEN twin.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env

REPO = Path(__file__).resolve().parents[1]
P = "tests/test_planted_scratch.py"

_BUILDER = '''import subprocess
{imp}

def make(root):
    subprocess.run(["git", "init", "-q"], cwd=root, env={env})
'''


def _src(imp: str, env: str) -> str:
    return _BUILDER.format(imp=imp, env=env)


# ---------------------------------------------------------------- CL-849: aliases
@pytest.mark.parametrize("imp", [
    "from adaptive_apex.governance import git_env as GE",
    "import adaptive_apex.governance.git_env as GE",
])
def test_plant_an_aliased_git_env_site_is_clean(imp):
    assert git_env.census_source(P, _src(imp, "GE.scratch_env(root)")) == []


def test_twin_the_plain_name_site_is_clean():
    imp = "from adaptive_apex.governance import git_env"
    assert git_env.census_source(P, _src(imp, "git_env.scratch_env(root)")) == []


def test_twin_an_alias_of_another_module_is_still_named():
    """The alias is read only for git_env: `os as GE` launders nothing."""
    got = git_env.census_source(P, _src("import os as GE", "GE.environ"))
    assert [f["kind"] for f in got] == ["SCRATCH_UNSCRUBBED"]


def test_twin_an_alias_of_a_module_merely_ending_git_env_is_still_named():
    got = git_env.census_source(P, _src("import my_git_env as GE", "GE.scratch_env(root)"))
    assert [f["kind"] for f in got] == ["SCRATCH_UNSCRUBBED"]


# ---------------------------------------------------------------- CL-830: at landing
CLEAN = _src("from adaptive_apex.governance import git_env", "git_env.scratch_env(root)")
DIRTY = _src("import os", "dict(os.environ)")


def test_plant_a_commit_adding_an_unscrubbed_site_is_named():
    got = git_env.landing_regressions({P: CLEAN}, {P: DIRTY})
    assert [(f["path"], f["kind"]) for f in got] == [(P, "SCRATCH_UNSCRUBBED")]


def test_plant_a_new_file_with_an_unscrubbed_site_is_named():
    got = git_env.landing_regressions({}, {P: DIRTY})
    assert [f["kind"] for f in got] == ["SCRATCH_UNSCRUBBED"]


def test_plant_a_new_git_dir_setter_is_named():
    src = 'import os\nos.environ["GIT_DIR"] = "x"\n'
    got = git_env.landing_regressions({}, {"scripts/mc_planted.py": src})
    assert [f["kind"] for f in got] == ["SETS_GIT_DIR"]


def test_twin_a_scrubbed_new_site_is_not_named():
    assert git_env.landing_regressions({}, {P: CLEAN}) == []


def test_twin_an_inherited_finding_is_never_named_even_when_its_line_moves():
    moved = DIRTY.replace("def make", "# a comment above\n\ndef make")
    assert git_env.landing_regressions({P: DIRTY}, {P: moved}) == []


def test_twin_a_second_copy_of_an_inherited_finding_is_named():
    two = DIRTY + '\n\ndef again(root):\n    subprocess.run(["git", "init", "-q"], cwd=root, env=dict(os.environ))\n'
    got = git_env.landing_regressions({P: DIRTY}, {P: two})
    assert len(got) == 1 and got[0]["line"] == 9


def test_twin_deletions_and_files_outside_the_census_are_not_read():
    assert git_env.landing_regressions({P: DIRTY}, {P: None}) == []
    assert git_env.landing_regressions({}, {"research/data/x.py": DIRTY, "notes.md": DIRTY}) == []


def test_the_census_module_itself_is_never_named():
    assert git_env.landing_regressions({}, {"adaptive_apex/governance/git_env.py": DIRTY}) == []


# ---------------------------------------------------------------- replay on git's own record
def _show(spec: str):
    r = subprocess.run(["git", "show", spec], cwd=REPO, capture_output=True,
                       env=git_env.scrubbed())
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


#: (commit, file, the census lines it landed): the row's four commits.
LANDED = [
    ("d998a297", "tests/test_cl754_submit_cost.py", 1),
    ("4d7969bf", "tests/test_cl755_eol_guards.py", 2),
    ("800bc5ee", "scripts/mc_cl737.py", 1),
]


@pytest.mark.parametrize("commit,path,n", LANDED)
def test_the_four_landings_replay_as_refused(commit, path, n):
    after = _show(f"{commit}:{path}")
    if after is None:
        pytest.skip(f"{commit} is not in this clone")
    before = _show(f"{commit}^:{path}")
    got = git_env.landing_regressions({path: before} if before else {}, {path: after})
    assert len(got) == n and {f["kind"] for f in got} == {"SCRATCH_UNSCRUBBED"}, got


def test_the_aliased_landing_replays_as_clean():
    """cb7dae30 landed test_cl750 with `git_env as GE`: correct code, and the
    census named it twice (CL-849). Read with aliases, it adds nothing."""
    path = "tests/test_cl750_sitting_root.py"
    after = _show(f"cb7dae30:{path}")
    if after is None:
        pytest.skip("cb7dae30 is not in this clone")
    assert "git_env as GE" in after
    assert git_env.landing_regressions({}, {path: after}) == []


# ---------------------------------------------------------------- declarations travel with the commit
SETTER = 'import os\nos.environ["GIT_DIR"] = str(decoy)\n'
DECL = '{"scripts/mc_planted.py": {"os.environ[\\"GIT_DIR\\"] = str(decoy)": "a planted decoy"}}'


def test_twin_a_setter_declared_in_the_same_commit_is_not_named():
    after = {"scripts/mc_planted.py": SETTER, git_env.PLANTED_REL: DECL}
    assert git_env.landing_regressions({git_env.PLANTED_REL: "{}"}, after) == []


def test_plant_a_setter_the_commit_does_not_declare_is_named():
    after = {"scripts/mc_planted.py": SETTER, git_env.PLANTED_REL: "{}"}
    got = git_env.landing_regressions({git_env.PLANTED_REL: "{}"}, after)
    assert [f["kind"] for f in got] == ["SETS_GIT_DIR"]


# ---------------------------------------------------------------- the route itself
import contextlib  # noqa: E402
import io  # noqa: E402
import os  # noqa: E402

from tools import safe_commit as TSC  # noqa: E402


def _g(d, *a):
    return subprocess.run(["git", *a], cwd=d, capture_output=True, text=True, encoding="utf-8",
                          env=git_env.scratch_env(d), check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    d = str(tmp_path / "r")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"), ("config", "user.name", "t"),
              ("config", "core.autocrlf", "false"), ("config", "commit.gpgsign", "false")):
        _g(d, *a)
    Path(d, "tests").mkdir()
    Path(d, "tests", "test_old.py").write_text(DIRTY, encoding="utf-8")
    _g(d, "add", "-A")
    _g(d, "commit", "-q", "-m", "base")
    return d


def _tool(d, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = TSC.main(["--claims", os.path.join(d, ".git", "claims.jsonl"), "--session", "s1", *args], repo=d)
    return code, buf.getvalue()


def test_plant_the_route_refuses_a_new_unscrubbed_site(repo):
    Path(repo, "tests", "test_new.py").write_text(DIRTY, encoding="utf-8")
    code, out = _tool(repo, "-m", "x", "tests/test_new.py")
    assert code == 1 and "tests/test_new.py:5: a NEW git_env census finding, SCRATCH_UNSCRUBBED" in out, out
    assert _g(repo, "rev-list", "--count", "HEAD") == "1"


def test_twin_the_route_lands_a_scrubbed_site(repo):
    Path(repo, "tests", "test_new.py").write_text(CLEAN, encoding="utf-8")
    code, out = _tool(repo, "-m", "x", "tests/test_new.py")
    assert code == 0 and "git_env census" not in out, out


def test_twin_the_route_never_refuses_an_inherited_site(repo):
    Path(repo, "tests", "test_old.py").write_text("# touched\n" + DIRTY, encoding="utf-8")
    code, out = _tool(repo, "-m", "x", "tests/test_old.py")
    assert code == 0 and "git_env census" not in out, out
