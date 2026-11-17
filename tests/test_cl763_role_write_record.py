"""F149 / CL-763: the shell hook records a write form run by a role that may not run it.

The ruled definition of role 3 (live-review, e7e94174) names "the PreToolUse hook's report-only lane"
as its enforcement; until this build nothing read the calling session's role
(`research/R-CL763-role-write-record.md`).

PLANTS (red on 3654799c, where the hook judged every session alike): live-review's real write forms
from its own transcripts: a door write, a vault commit through safe_commit, a git commit, a claim, and a
redirect into the live tree. Each must leave one `role_write` row and exit 0 (report-only, never a refusal).

TWINS (green before and after): live-review's reads that the registry's substring test misreads
(`assignments.py status`, `sed` over safe_commit.py, `safe_commit --dry-run`, `log_fault --draft`), a
scratch write outside the trees, and a builder session's commit (no role is mapped to it). None leaves a row.
Every repository is a scratch one."""
from __future__ import annotations

import datetime as _dt
import inspect
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import agent_roles as AR
from adaptive_apex.governance import git_env
from adaptive_apex.governance import sanction_ladder as LAD
from adaptive_apex.governance import shell_law as SL
from tools.hooks import pre_tool_use as HOOK

NOW = _dt.datetime(2026, 11, 17, 12, 0, tzinfo=_dt.timezone.utc)


@pytest.fixture
def trees():
    base = Path(tempfile.mkdtemp(prefix="cl763_"))
    repo, vault, scratch = base / "live", base / "vault", base / "scratch"
    for d in (repo, vault, scratch):
        d.mkdir()
    for r in (repo, vault):
        env = git_env.scratch_env(r)
        for args in (["init", "-q", "-b", "work"], ["config", "user.name", "t"],
                     ["config", "user.email", "t@example.invalid"], ["config", "commit.gpgsign", "false"]):
            subprocess.run(["git", "-C", str(r), *args], check=True, capture_output=True, env=env)
    (repo / "tools").mkdir()
    (repo / "tools" / "safe_commit.py").write_text("# stub\n", encoding="utf-8")
    yield {"live": str(repo), "vault": str(vault), "scratch": str(scratch)}
    shutil.rmtree(base, ignore_errors=True)


def _decide(t, command, session="live-review"):
    ev = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": t["live"], "session_id": "sid-t",
          "session_title": session}
    kw = {"vault": t["vault"]} if "vault" in inspect.signature(HOOK.decide).parameters else {}
    return HOOK.decide(ev, now=NOW, project=t["live"], estate=t["live"], env={},
                       sessions_dir=str(Path(t["live"]) / "no-sessions"), **kw)   # HEAD's hook has no vault


def _role_rows(t):
    p = Path(t["live"]) / SL.RECORD_REL
    if not p.exists():
        return []
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    return [r for r in rows if r.get("kind") == "role_write"]


# ----------------------------------------------------------------------------- plants
PLANTS = {
    "door_write": 'timeout 180 py -3.14 tools/log_fault.py --draft "$SP/fault_2.json" --write 2>&1',
    "vault_commit": 'timeout 180 py -3.14 tools/safe_commit.py --repo "{vault}" --session live-review '
                    '--base abc --blob "05-build/open-items.md=/x/oi" -F /x/m 05-build/open-items.md',
    "git_commit": 'git -C "{live}" commit -m x',
    "claim": "py -3.14 tools/fold_claim.py claim F1-X --session live-review --file a.py",
    "redirect_into_live": 'echo hi > "{live}/notes.md"',
}


@pytest.mark.parametrize("name", sorted(PLANTS))
def test_plant_a_live_review_write_form_is_recorded_and_not_refused(trees, name):
    code, err, rows = _decide(trees, PLANTS[name].format(**trees))
    assert code == 0 and err == ""
    got = _role_rows(trees)
    assert len(got) == 1, (name, got)
    r = got[0]
    assert r["agent_role"] == "live_review" and r["session"] == "live-review" and r["mode"] == SL.REPORT
    assert r["form"] and r["segment"]


# ----------------------------------------------------------------------------- twins
TWINS = {
    "board_status": "timeout 60 py -3.14 tools/assignments.py status 2>&1",
    "read_route_source": "sed -n 1,80p tools/safe_commit.py",
    "dry_run": 'timeout 300 py -3.14 tools/safe_commit.py --session live-review -m "x" --dry-run a.py 2>&1',
    "door_draft": 'py -3.14 tools/log_fault.py --draft "$SP/f.json"',
    "git_reads": 'git log --oneline -5 && git show HEAD:a.py | head',
    "scratch_write": 'echo hi > "{scratch}/plan.md"',
    "claim_status": "timeout 60 py -3.14 tools/fold_claim.py status 2>&1",
}


@pytest.mark.parametrize("name", sorted(TWINS))
def test_twin_a_live_review_read_leaves_no_row(trees, name):
    assert _decide(trees, TWINS[name].format(**trees)) == (0, "", [])
    assert _role_rows(trees) == []


def test_twin_a_builder_session_commit_leaves_no_role_row(trees):
    assert _decide(trees, PLANTS["git_commit"].format(**trees), session="A1") == (0, "", [])
    assert _role_rows(trees) == []


# ----------------------------------------------------------------------------- the mechanism, not the check
def test_a_role_route_it_declares_is_not_recorded():
    """The lane is keyed on the ROLE: a write through one of the role's own declared routes is its job."""
    coord = AR.ROLES["coordinator"]
    form = SL.WriteForm("route", "tools/safe_commit.py", "py tools/safe_commit.py -F m a.py")
    assert SL.role_breaches([form], coord) == []
    assert SL.role_breaches([form], AR.ROLES["live_review"]) == [form]


def test_every_mapped_session_names_a_defined_role():
    for name, role in AR.SESSION_ROLES.items():
        assert role in AR.ROLES, (name, role)
    assert AR.role_of_session("live-review") == "live_review"
    assert AR.role_of_session("A1") is None and AR.role_of_session(None) is None


def test_role_rows_move_neither_the_ladder_nor_the_cutover_reader(trees):
    for cmd in PLANTS.values():
        _decide(trees, cmd.format(**trees))
    rows = SL.read_rows(trees["live"])
    assert rows == []                       # read_rows is the ladder's and the cut-over's kind only
    assert LAD.standings(rows, on="2026-11-17") == LAD.standings([], on="2026-11-17")
