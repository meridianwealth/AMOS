"""THE VAULT'S ONE RESOLVER — where the AMOS vault is, and a SAVED copy of it.

F100 / CL-342, ruled by Hussain 2026-10-21 (ledger addendum 845, option (a),
items 1 to 5, verbatim *"yes"*). `research/R-F100-vault-readers.md` is the
evidence; read its §3 before changing what this module returns.

WHY ONE RESOLVER. Before this module the vault's path was spelled by hand in
eighty-odd files. Some honoured the `AMOS_VAULT` setting, most did not, and one
test read a third variable (`AMOS_VAULT_PATH`). Setting the variable therefore
moved SOME readers and left the rest on the live working copy, so no run could
say which vault its verdict stood on. Every reader now asks `vault_root()`;
`tests/test_vault_path.py`'s census refuses a hand-spelled vault path or a
hand-read vault variable anywhere outside this file.

TWO MODES, ONE SETTING.
  live  `AMOS_VAULT` unset: the vault working copy under the home folder, the
        copy Obsidian and every session's door write. The shared tree's suite
        runs here, so the F46 re-render guards still see a re-rendered
        register (item 5).
  gate  `AMOS_VAULT` names a COMMITTED copy made by `committed_copy()`: a clone
        of the vault checked out at one commit, with no other session's
        unsaved row in it. The hand-off close's HEAD rerun and the release
        gate run here (item 2), so their verdict is a function of the repo
        commit and the vault commit, never of a peer's working copy.

A SETTING THAT IS WRONG IS AN ERROR, NEVER ABSENCE. Most vault readers skip
when the vault is absent, which is right on a machine without it. A variable
that is SET but names no directory would read as absent and turn every one of
those checks into a skip that reports coverage it does not have
(`tests/test_register_row_reconciliation.py` states the same principle). So
`vault_root()` raises `VaultSettingInvalid` instead. The retired
`AMOS_VAULT_PATH` raises too, rather than being silently ignored, and the
charter's `APEX_VAULT_ROOT` is honoured only when it names the same folder.

RESOLVED AT CALL TIME. `vault_root()` reads the environment on every call. A
module that keeps a `DEFAULT_VAULT` constant evaluates it at import, as it
always has, so a process that changes `AMOS_VAULT` after import must also set
that module's constant (tests do this with monkeypatch). That is a LIMIT of
the constants, stated, not of the resolver.

Determinism: no wall clock and no randomness. The copy's folder name comes
from `tempfile`, which never enters a verdict.
"""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Iterator, Mapping, Optional

#: The one setting. Its value is the vault ROOT (the folder holding 05-build/).
ENV = "AMOS_VAULT"
#: Variables that once named the vault and now refuse, naming ENV.
RETIRED_ENVS = ("AMOS_VAULT_PATH",)
#: A variable a SIBLING program reads for the same vault (the charter bridge,
#: `apex_wiring_charter_v41/charter/bridge/serve.py`, and before F100
#: `reporting/l_emitter.py`). This repo cannot retire another repo's setting,
#: so it is honoured only when it AGREES with the one resolved here; set and
#: different, it refuses, because two settings naming two vaults is the
#: defect this module exists to end.
AGREEING_ENVS = ("APEX_VAULT_ROOT",)
#: Where the vault lives when ENV is unset, under the home folder.
HOME_PARTS = ("Documents", "AMOS-vault")
#: Written INSIDE a committed copy's .git folder, which no vault reader opens,
#: so marking the copy changes no file a test reads.
GATE_MARK = "amos_vault_gate.json"
#: git variables that would point a git call at another repository or index.
#: The 2026-10-22 incident (a benchmark copy left in core.worktree) is the
#: reason a copy is made with a scrubbed environment.
_GIT_ENV_SCRUB = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                  "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_CEILING_DIRECTORIES")


class VaultSettingInvalid(RuntimeError):
    """`AMOS_VAULT` is set but names no directory, or a retired variable is set."""


class VaultCopyFailed(RuntimeError):
    """A committed copy of the vault could not be made, named with git's words."""


def default_vault() -> Path:
    """The live vault's location when nothing is set."""
    return Path.home().joinpath(*HOME_PARTS)


def vault_root(environ: Optional[Mapping[str, str]] = None) -> Path:
    """THE vault root every reader uses: `AMOS_VAULT` if set, else the default.

    Raises `VaultSettingInvalid` when the variable is set and names no
    directory, or when a retired variable is set. An UNSET variable with no
    vault on the machine returns the default path; each reader's own absence
    check decides what that means.
    """
    env = os.environ if environ is None else environ
    for old in RETIRED_ENVS:
        if (env.get(old) or "").strip():
            raise VaultSettingInvalid(
                f"{old} is retired (F100 / CL-342): set {ENV} to the vault root instead")
    raw = (env.get(ENV) or "").strip()
    if not raw:
        p = default_vault()
    else:
        p = Path(raw).expanduser()
        if not p.is_dir():
            raise VaultSettingInvalid(
                f"{ENV}={raw!r} names no directory - a set but wrong vault is refused, "
                "never read as an absent one")
    for other in AGREEING_ENVS:
        val = (env.get(other) or "").strip()
        if val and not _same_place(Path(val).expanduser(), p):
            raise VaultSettingInvalid(
                f"{other}={val!r} disagrees with the vault resolved here ({p}); "
                f"set {ENV} to the same folder or unset {other}")
    return p


def _same_place(a: Path, b: Path) -> bool:
    try:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
    except (OSError, ValueError):
        return False


def vault_file(*parts: str, environ: Optional[Mapping[str, str]] = None) -> Path:
    """A path inside the vault root, e.g. `vault_file("05-build", "open-items.md")`."""
    return vault_root(environ).joinpath(*parts)


def vault_mode(root: Optional[Path] = None) -> Dict[str, Optional[str]]:
    """Which vault a run reads: {"root", "mode": "gate"|"live", "commit", "source"}.

    `gate` only for a copy `committed_copy()` made (its mark), never inferred
    from the path."""
    r = Path(root) if root is not None else vault_root()
    mark = r / ".git" / GATE_MARK
    if mark.is_file():
        try:
            m = json.loads(mark.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            m = {}
        return {"root": str(r), "mode": "gate", "commit": m.get("commit"),
                "source": m.get("source")}
    return {"root": str(r), "mode": "live", "commit": None, "source": None}


def _git_env() -> Dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in _GIT_ENV_SCRUB}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _git(*args: str, cwd: Optional[Path] = None) -> str:
    r = subprocess.run(["git", *args], cwd=str(cwd) if cwd else None, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=_git_env())
    if r.returncode != 0:
        raise VaultCopyFailed(f"git {' '.join(args[:4])} failed: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout.strip()


def _rmtree(path: Path) -> None:
    def _writable(func, p, _exc):                 # git marks object files read-only
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    shutil.rmtree(path, onexc=_writable)


def committed_bytes(rel: str, commit: str, vault: Optional[Path] = None) -> bytes:
    """One vault file AS COMMITTED at `commit` (`git show`), never the working
    copy. Raises `VaultCopyFailed` naming the commit when the vault does not
    hold it - a pin is refused, never read as empty (the CL-335 rule)."""
    root = Path(vault) if vault is not None else vault_root()
    r = subprocess.run(["git", "-C", str(root), "show", f"{commit}:{rel}"],
                       capture_output=True, env=_git_env())
    if r.returncode != 0:
        raise VaultCopyFailed(f"{rel} is not readable at vault commit {commit[:12]}: "
                              + r.stderr.decode("utf-8", "replace").strip()[:200])
    return r.stdout


@contextlib.contextmanager
def pointed_at(vault: Path) -> Iterator[Path]:
    """THIS process reads `vault` as THE vault for the block, restored after.
    For a gate that drives in-process readers that resolve at call time; a
    module constant read at import is not moved (see the module docstring)."""
    saved = {k: os.environ.get(k) for k in (ENV,) + RETIRED_ENVS + AGREEING_ENVS}
    try:
        for k in RETIRED_ENVS + AGREEING_ENVS:
            os.environ.pop(k, None)
        os.environ[ENV] = str(vault)
        yield Path(vault)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


@contextlib.contextmanager
def committed_copy(source: Optional[Path] = None, rev: str = "HEAD",
                   parent: Optional[Path] = None) -> Iterator[Path]:
    """Yield a SAVED copy of the vault: a clone of `source` checked out at `rev`.

    The bytes are the committed ones exactly (`core.autocrlf=false`, the same
    bytes `id_registry.build_index_at` reads through `git show`), so no
    session's unsaved row, cell or re-render is in it. The clone carries the
    vault's whole history, so a reader that pins a commit (`build_index_at`,
    the ratchet pin) still resolves. Removed on exit. Raises `VaultCopyFailed`
    rather than yield a copy it could not verify clean.
    """
    src = Path(source) if source is not None else vault_root()
    if not (src / ".git").exists():
        raise VaultCopyFailed(f"{src} is not a git repository - no committed copy can be made")
    sha = _git("-C", str(src), "rev-parse", "--verify", f"{rev}^{{commit}}")
    td = Path(tempfile.mkdtemp(prefix="amos_vault_gate_", dir=str(parent) if parent else None))
    dest = td / HOME_PARTS[-1]
    try:
        _git("-c", "core.autocrlf=false", "clone", "--quiet", "--no-checkout", str(src), str(dest))
        _git("-C", str(dest), "config", "core.autocrlf", "false")
        _git("-C", str(dest), "checkout", "--quiet", "--detach", sha)
        dirty = _git("-C", str(dest), "status", "--porcelain")
        if dirty:
            raise VaultCopyFailed(f"the committed copy at {sha[:7]} is not clean: {dirty[:200]}")
        from adaptive_apex.runtime.durable_replace import write_text as _durable_write
        _durable_write(dest / ".git" / GATE_MARK,
                       json.dumps({"source": str(src), "commit": sha, "rev": rev}, sort_keys=True))
        yield dest
    finally:
        _rmtree(td)


def gate_env(copy: Path, base: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
    """An environment for a subprocess that reads `copy` as THE vault."""
    env = dict(os.environ if base is None else base)
    for old in RETIRED_ENVS + AGREEING_ENVS:
        env.pop(old, None)
    env[ENV] = str(copy)
    return env


@contextlib.contextmanager
def gate_environment(source: Optional[Path] = None, rev: str = "HEAD") -> Iterator[Optional[Dict[str, str]]]:
    """Gate mode for a block of work: yields a subprocess environment naming a
    committed copy of the vault, or None when there is NO vault on this machine
    (every reader then skips by absence, exactly as in the live tree). A vault
    that exists but cannot be copied RAISES - a gate never silently falls back
    to the live working copy."""
    src = Path(source) if source is not None else vault_root()
    if not src.is_dir():
        yield None
        return
    with committed_copy(src, rev) as copy:
        yield gate_env(copy)
