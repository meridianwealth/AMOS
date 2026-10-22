"""F100 / CL-342 - the vault's one resolver, its committed copy, and the census.

Ruled by Hussain 2026-10-21 (ledger addendum 845, option (a), items 1 to 5).
`research/R-F100-vault-readers.md` is the evidence.

Three things are pinned here:
  1. `vault_root()` honours ONE setting, refuses a set-but-wrong one, refuses
     the retired variable, and refuses the charter's variable when it names a
     different folder;
  2. `committed_copy()` holds the COMMITTED bytes: a planted unsaved row, cell
     or deletion in the source working copy is not in the copy (the PLANT),
     while a committed row is (the TWIN);
  3. the CENSUS: no tracked Python file outside `vault_path.py` spells the
     vault's path or reads a vault variable by hand. Its plants are source
     texts the scanner must flag; its twins are the routed spellings.
"""
from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import vault_path as VP

REPO = Path(__file__).resolve().parents[1]


def _git(*a, cwd):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    r = subprocess.run(["git", *a], cwd=str(cwd), capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.fixture
def vault_repo(tmp_path):
    """A small vault repository: one committed register, nothing else."""
    v = tmp_path / "src" / "AMOS-vault"
    (v / "05-build").mkdir(parents=True)
    (v / "05-build" / "open-items.md").write_bytes(b"| **CL-1** | a |\n| **CL-2** | b |\n")
    _git("init", "-q", cwd=v)
    _git("-c", "user.email=t@example.invalid", "-c", "user.name=t", "add", "-A", cwd=v)
    _git("-c", "user.email=t@example.invalid", "-c", "user.name=t",
         "-c", "core.autocrlf=false", "commit", "-q", "-m", "one", cwd=v)
    return v


# ------------------------------------------------------------------ 1. the setting

def test_unset_reads_the_home_default():
    assert VP.vault_root({}) == Path.home() / "Documents" / "AMOS-vault"


def test_the_setting_names_the_vault(tmp_path):
    assert VP.vault_root({VP.ENV: str(tmp_path)}) == tmp_path


def test_a_set_but_missing_vault_is_refused_never_read_as_absent(tmp_path):
    with pytest.raises(VP.VaultSettingInvalid, match="names no directory"):
        VP.vault_root({VP.ENV: str(tmp_path / "nowhere")})


def test_the_retired_variable_refuses_naming_the_one_setting(tmp_path):
    with pytest.raises(VP.VaultSettingInvalid, match=VP.ENV):
        VP.vault_root({VP.RETIRED_ENVS[0]: str(tmp_path)})


def test_the_charters_variable_is_honoured_only_when_it_agrees(tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    agree = {VP.ENV: str(tmp_path), VP.AGREEING_ENVS[0]: str(tmp_path)}
    assert VP.vault_root(agree) == tmp_path
    with pytest.raises(VP.VaultSettingInvalid, match="disagrees"):
        VP.vault_root({VP.ENV: str(tmp_path), VP.AGREEING_ENVS[0]: str(other)})


def test_gate_env_names_the_copy_and_drops_the_other_variables(tmp_path):
    env = VP.gate_env(tmp_path, {"PATH": "x", VP.RETIRED_ENVS[0]: "y", VP.AGREEING_ENVS[0]: "z"})
    assert env[VP.ENV] == str(tmp_path) and env["PATH"] == "x"
    assert VP.RETIRED_ENVS[0] not in env and VP.AGREEING_ENVS[0] not in env


# ------------------------------------------------------------------ 2. the committed copy

def test_plant_an_unsaved_row_is_not_in_the_committed_copy(vault_repo):
    """THE PLANT (CL-342's shape): a peer's uncommitted door row, an
    uncommitted cell edit and a deleted register in the working copy."""
    reg = vault_repo / "05-build" / "open-items.md"
    committed = reg.read_bytes()
    reg.write_bytes(committed.replace(b"| b |", b"| FIXED |") + b"| **CL-9001** | planted |\n")
    with VP.committed_copy(vault_repo) as copy:
        assert (copy / "05-build" / "open-items.md").read_bytes() == committed
        assert VP.vault_mode(copy)["mode"] == "gate"
    reg.unlink()
    with VP.committed_copy(vault_repo) as copy:
        assert (copy / "05-build" / "open-items.md").read_bytes() == committed


def test_twin_a_committed_row_is_in_the_committed_copy(vault_repo):
    """THE TWIN: the same edit, COMMITTED, is read - the copy is not frozen."""
    reg = vault_repo / "05-build" / "open-items.md"
    reg.write_bytes(reg.read_bytes() + b"| **CL-3** | c |\n")
    _git("-c", "user.email=t@example.invalid", "-c", "user.name=t",
         "-c", "core.autocrlf=false", "commit", "-q", "-am", "two", cwd=vault_repo)
    with VP.committed_copy(vault_repo) as copy:
        assert b"**CL-3**" in (copy / "05-build" / "open-items.md").read_bytes()
        head = _git("rev-parse", "HEAD", cwd=vault_repo)
        assert VP.vault_mode(copy)["commit"] == head


def test_the_copy_keeps_history_so_a_pinned_reader_resolves(vault_repo):
    first = _git("rev-parse", "HEAD", cwd=vault_repo)
    reg = vault_repo / "05-build" / "open-items.md"
    reg.write_bytes(reg.read_bytes() + b"| **CL-3** | c |\n")
    _git("-c", "user.email=t@example.invalid", "-c", "user.name=t",
         "-c", "core.autocrlf=false", "commit", "-q", "-am", "two", cwd=vault_repo)
    with VP.committed_copy(vault_repo) as copy:
        shown = _git("show", f"{first}:05-build/open-items.md", cwd=copy)
        assert "CL-3" not in shown and "CL-2" in shown


def test_the_copy_is_removed_and_the_live_vault_is_untouched(vault_repo):
    before = sorted(p.relative_to(vault_repo).as_posix() for p in vault_repo.rglob("*")
                    if ".git" not in p.parts)
    with VP.committed_copy(vault_repo) as copy:
        made = copy
    assert not made.exists()
    after = sorted(p.relative_to(vault_repo).as_posix() for p in vault_repo.rglob("*")
                   if ".git" not in p.parts)
    assert before == after
    assert VP.vault_mode(vault_repo)["mode"] == "live"


def test_a_vault_that_is_not_a_repository_refuses_rather_than_falls_back(tmp_path):
    with pytest.raises(VP.VaultCopyFailed):
        with VP.committed_copy(tmp_path):
            pass


def test_gate_environment_yields_none_only_when_there_is_no_vault(tmp_path, vault_repo):
    with VP.gate_environment(tmp_path / "absent") as env:
        assert env is None
    with VP.gate_environment(vault_repo) as env:
        assert Path(env[VP.ENV]).is_dir() and Path(env[VP.ENV]) != vault_repo


# ------------------------------------------------------------------ 3. the census

#: Roots the census reads. tools/fold_pending/ holds dated ONE-OFF apply
#: scripts, each run once for one fold and kept as the record of what it
#: wrote; they are history, not readers, and are not re-run (research note
#: §6, LIMIT). research/ is notes and their throwaway harnesses.
CENSUS_ROOTS = ("adaptive_apex", "scripts", "tools", "tests")
CENSUS_SKIP_DIRS = (("tools", "fold_pending"),)
RESOLVER = "adaptive_apex/governance/vault_path.py"
#: The census's own file names the spellings it looks for, as data.
CENSUS_SELF = "tests/test_vault_path.py"

#: A string that NAMES the vault for a reader to open. Prose that merely
#: mentions it ("...under ~/Documents/AMOS-vault, written only after...")
#: starts elsewhere and is not a path.
VAULT_DIR_NAME = "AMOS-vault"
SETTINGS = ("AMOS_VAULT", "AMOS_VAULT_PATH", "APEX_VAULT_ROOT")

#: Each exemption: (file, the exact string) -> why it is not a reader.
EXEMPT = {
    ("adaptive_apex/reporting/l_emitter.py",
     "Documents/AMOS-vault/01-architecture/00-ARCH-06-index.md"):
        "a DISPLAY label in SECTION_SOURCES (the constitution key's declared source); "
        "nothing opens it - the reader is constitution_graph, through VAULT_ROOT",
    ("tests/test_claude_md_makes_no_stale_claims.py", "~/Documents/AMOS-vault"):
        "a PREFIX of text CLAUDE.md writes, matched as words, never opened",
}


def _docstring_nodes(tree) -> set:
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                out.add(id(body[0].value))
    return out


def hand_spellings(source: str):
    """(line, string) for every string in `source` that spells the vault's
    path or names a vault setting. Docstrings are prose and are skipped."""
    tree = ast.parse(source)
    docs = _docstring_nodes(tree)
    found = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)) or id(node) in docs:
            continue
        v = node.value
        path_like = (v == VAULT_DIR_NAME
                     or (VAULT_DIR_NAME in v and (v.startswith(("~", "/", "Documents"))
                                                 or (len(v) > 2 and v[1] == ":"))))
        if path_like or v in SETTINGS:
            found.append((node.lineno, v))
    return found


def _census_files():
    for root in CENSUS_ROOTS:
        for p in sorted((REPO / root).rglob("*.py")):
            rel = p.relative_to(REPO)
            if any(rel.parts[:len(s)] == s for s in CENSUS_SKIP_DIRS):
                continue
            if rel.as_posix() in (RESOLVER, CENSUS_SELF):
                continue
            yield rel.as_posix(), p


def test_census_no_reader_spells_the_vault_or_reads_its_setting_by_hand():
    offenders, used = [], set()
    for rel, p in _census_files():
        try:
            src = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if VAULT_DIR_NAME not in src and not any(s in src for s in SETTINGS):
            continue
        for line, v in hand_spellings(src):
            if (rel, v) in EXEMPT:
                used.add((rel, v))
                continue
            offenders.append(f"{rel}:{line} {v!r}")
    assert offenders == [], (
        "a vault path or setting spelled by hand - route it through "
        "adaptive_apex/governance/vault_path.py (vault_root / vault_file):\n  "
        + "\n  ".join(offenders))
    assert used == set(EXEMPT), f"an exemption no longer matches anything: {set(EXEMPT) - used}"


@pytest.mark.parametrize("plant", [
    'V = Path.home() / "Documents" / "AMOS-vault"',
    'V = os.path.join(os.path.expanduser("~"), "Documents", "AMOS-vault")',
    'V = os.path.expanduser("~/Documents/AMOS-vault/05-build/open-items.md")',
    'V = os.environ.get("AMOS_VAULT") or "x"',
    'V = os.environ.get("AMOS_VAULT_PATH")',
    'V = os.environ.get("APEX_VAULT_ROOT", "x")',
    'V = r"C:\\Users\\x\\Documents\\AMOS-vault"',
])
def test_census_plant_each_hand_spelling_is_flagged(plant):
    assert hand_spellings(plant), plant


@pytest.mark.parametrize("twin", [
    "V = vault_root()",
    'V = vault_file("05-build", "open-items.md")',
    'V = "05-build/open-items.md under ~/Documents/AMOS-vault, written only after"',
    'def f():\n    """Reads ~/Documents/AMOS-vault/05-build/open-items.md."""\n    return 1',
])
def test_census_twin_the_routed_spelling_and_prose_are_not_flagged(twin):
    assert hand_spellings(twin) == [], twin


def test_census_reads_the_files_it_claims_to():
    """The census is not vacuous: it reaches the resolver's own consumers and
    would have flagged the pre-F100 spelling in one of them."""
    rels = {rel for rel, _ in _census_files()}
    assert {"adaptive_apex/governance/id_registry.py", "tools/register_order.py",
            "tests/test_health_benchmark.py", "scripts/mc_fault_intake.py"} <= rels
    assert RESOLVER not in rels and CENSUS_SELF not in rels
    assert hand_spellings('DEFAULT_VAULT = Path.home() / "Documents" / "AMOS-vault"')


# ------------------------------------------------------------------ 4. gate mode, wired (item 2)

def _planted_live(vault_repo):
    """The vault working copy carries a peer's UNSAVED row, CL-9001."""
    reg = vault_repo / "05-build" / "open-items.md"
    reg.write_bytes(reg.read_bytes() + b"| **CL-9001** | planted, unsaved |\n")
    return reg


def _probe(tmp_path):
    """A test file that reads THE vault through the resolver and fails if a
    peer's unsaved row is in it - the CL-342 shape in one assertion."""
    d = tmp_path / "probe_repo"
    d.mkdir()
    (d / "test_probe.py").write_text(
        "from adaptive_apex.governance.vault_path import vault_file\n"
        "def test_no_unsaved_row():\n"
        "    assert b'CL-9001' not in vault_file('05-build', 'open-items.md').read_bytes()\n",
        encoding="utf-8")
    return d


def test_plant_the_close_rerun_reads_a_saved_vault_not_a_peers_unsaved_row(tmp_path, vault_repo, monkeypatch):
    """PLANT: the live working copy holds an unsaved row; the close's HEAD
    rerun (`handoff_check._gate_vault`, used by run_at_head / rerun_at_head)
    reads a committed copy, so the probe passes."""
    from adaptive_apex.governance import handoff_check as HC
    _planted_live(vault_repo)
    monkeypatch.setenv(VP.ENV, str(vault_repo))
    probe = _probe(tmp_path)
    env = dict(os.environ, PYTHONPATH=str(REPO))
    with HC._gate_vault() as genv:
        genv = dict(genv, PYTHONPATH=str(REPO))
        ok, tail, failed = HC.run_pytest(["test_probe.py"], probe, env=genv)
    assert ok, tail
    # TWIN: the same probe reading the LIVE working copy goes red - the gate,
    # not the probe, is what keeps the unsaved row out
    ok_live, _tail, failed_live = HC.run_pytest(["test_probe.py"], probe, env=env)
    assert not ok_live and failed_live


def test_plant_the_release_gate_runs_its_suite_over_a_committed_copy(tmp_path, vault_repo, monkeypatch):
    """The release gate's suite (and its simulation gates, which inherit the
    same environment) run with AMOS_VAULT naming a GATE-mode copy, restored
    after; a vault that cannot be copied FAILS the gate."""
    import sys as _sys
    _sys.path.insert(0, str(REPO / "tools"))
    import release as REL
    _planted_live(vault_repo)
    monkeypatch.setenv(VP.ENV, str(vault_repo))
    monkeypatch.setattr(REL.LR, "release_state", lambda live: {})
    seen = {}

    def fake_suite(root, *, python):
        seen["mode"] = VP.vault_mode()
        seen["has_unsaved"] = b"CL-9001" in VP.vault_file("05-build", "open-items.md").read_bytes()
        return {"failed_names": [], "exit": 0}
    monkeypatch.setattr(REL, "run_suite", fake_suite)
    out = REL.gate(tmp_path, tmp_path, python="py", run_tests=True, run_mc=False)
    assert seen["mode"]["mode"] == "gate" and seen["has_unsaved"] is False
    assert out["vault"]["mode"] == "gate" and len(out["vault"]["commit"]) == 40
    assert os.environ[VP.ENV] == str(vault_repo)          # restored after the gate

    # TWIN of the failure path: a vault that is not a repository refuses
    notrepo = tmp_path / "plain"
    (notrepo / "05-build").mkdir(parents=True)
    monkeypatch.setenv(VP.ENV, str(notrepo))
    bad = REL.gate(tmp_path, tmp_path, python="py", run_tests=True, run_mc=False)
    assert bad["status"] == "FAIL" and "committed copy" in bad["note"]
