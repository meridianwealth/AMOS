r"""THE ONE GIT ENVIRONMENT for anything that runs git on behalf of a harness —
CL-358 (F22), 2026-10-23. Research note `research/R-CL358-git-isolation.md`.

THE GAP, NAMED (R3). Three launchers (`scripts/run_health_benchmark.py`,
`scripts/fix_blast.py`, `tests/test_health_nightly_smoke.py`) ran the real
nightly in an estate COPY with `GIT_DIR` set to the LIVE `.git`. git's own
manual: `GIT_DIR` *"turns off the repository discovery"*, so every git call a
child made — including a harness's "scratch" `git init` / `git config` /
`git commit -m base` (`scripts/mc_f21_commit_route.py`'s `World`) — landed in
the live repository: commit fb81af0 "base" (author t) and a live
`.git/config` rewritten to `core.worktree` = the copy, 2026-10-22. Before this
module nothing stopped a harness EXPORTING the live `GIT_DIR`, and nothing
stopped a scratch-repo builder INHERITING one: the only scrub was F100's
`vault_path._GIT_ENV_SCRUB`, local to the vault copy.

WHAT THIS DOES, and what the check does not require.
  `scrubbed`        every `GIT_*` variable removed except git's own harness
                    keep-list (trace, debug, test), then the caller's extras.
                    This is git's test suite's rule (`t/test-lib.sh` unsets
                    every `GIT_` variable but those), stricter than
                    `git rev-parse --local-env-vars` (which would keep
                    `GIT_CONFIG_GLOBAL`, `GIT_SSH` and the like).
  `scratch_env`     `scrubbed` plus `GIT_CEILING_DIRECTORIES` at the scratch
                    directory's parent, as git's harness pins it at
                    `$TRASH_DIRECTORY/..`: a scratch directory that is not yet
                    a repository can never discover one above it.
  `private_clone`   a copy's OWN repository at `<copy>/.git`: a bare `--local`
                    clone of the live repo (objects HARDLINKED, never shared
                    through alternates — git-clone's own warning: alternates
                    make the clone *"corrupt"* when the source prunes), turned
                    non-bare, its `origin` removed, its index read from HEAD.
                    Measured 2026-10-23: about 0.8 s and no object bytes
                    copied. Discovery finds it, so the copy's nightly needs no
                    `GIT_DIR` at all and every git write lands in the copy.
  `pointed`         the one way to set `GIT_DIR` / `GIT_WORK_TREE` for a
                    child, refusing (`LiveRepoRefused`) when the directory is
                    the live repository's git dir.
  `census`          the tree-wide reading `tests/test_git_env_census.py`
                    holds at zero: a `GIT_DIR` / `GIT_WORK_TREE` set anywhere
                    but here, and, in a file that builds scratch repositories,
                    a git subprocess whose environment is not taken from here.

LIMITS, stated. The census reads git argv written as a list literal starting
"git"; an argv built elsewhere and passed by name is not seen. A process
started from OUTSIDE the estate with `GIT_DIR` set (a user's shell, a git
hook) still passes it to any reader that does not scrub; the suite's
`conftest.py` scrubs its own process for that reason. The repo watcher
(`repo_watch.py`) is the detector behind both.
"""
from __future__ import annotations

import ast
import json
import re
import os
import subprocess
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional

#: git's own harness keep-list (t/test-lib.sh, 2026-10-23): variables that
#: change what git REPORTS, never which repository it acts on.
KEEP_PREFIXES = ("GIT_TRACE", "GIT_DEBUG", "GIT_TEST", "GIT_PROVE", "GIT_VALGRIND",
                 "GIT_PERF_", "GIT_CURL_VERBOSE", "GIT_BUILD_DIR")
#: Written inside a private clone's git dir, which no reader opens.
CLONE_MARK = "amos_private_clone.json"
#: Where the census looks: the code a harness, a gate, a tool or a test runs.
CENSUS_ROOTS = ("adaptive_apex", "scripts", "tools", "tests")
CENSUS_FILES = ("conftest.py",)
#: The setters the census refuses outside this module.
SETTER_VARS = ("GIT_DIR", "GIT_WORK_TREE")
#: The repository-building verbs that make a file a scratch-repo builder.
SCRATCH_VERBS = ("init", "clone")
_SELF = "adaptive_apex/governance/git_env.py"
#: SETTERS PLANTED ON PURPOSE, each READ and declared by its exact source line
#: (stripped) under its repo-relative path — never a whole file, so a new
#: setter beside a declared one is still a finding. Added 2026-10-23: the
#: fold's own gate and test reproduce the incident by setting GIT_DIR, and
#: the census first saw them when they became tracked (a clean worktree of
#: 6fea98b read RED). `stale_plants` refuses a declaration no line matches.
#: The declarations are DATA, in the JSON file beside this module, never a
#: dict here: `import_closure` follows any string constant ending in the
#: Python suffix as a RUN edge, so a declaration naming the gate's path here
#: pulled the gate and its imports into every standing loop's closure (the
#: tester's went from 200 files to 849, and loop_stages read an ambiguous
#: store) — measured 2026-10-23, F22 fifth fold.
PLANTED_SETTERS_FILE = Path(__file__).with_name("git_env_planted_setters.json")


def _planted_setters() -> Dict[str, Dict[str, str]]:
    try:
        with open(PLANTED_SETTERS_FILE, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}


PLANTED_SETTERS = _planted_setters()


class LiveRepoRefused(RuntimeError):
    """A harness asked to point a child's git at the live repository."""


def _kept(name: str) -> bool:
    return name.startswith(KEEP_PREFIXES) or (name.startswith("GIT_") and name.endswith("_TEST"))


def scrubbed(base: Optional[Mapping[str, str]] = None, **extra: str) -> Dict[str, str]:
    """A copy of `base` (default `os.environ`) with every GIT_* variable
    removed but git's harness keep-list, then `extra` applied."""
    env = dict(os.environ if base is None else base)
    for k in [k for k in env if k.upper().startswith("GIT_") and not _kept(k.upper())]:
        del env[k]
    env.update(extra)
    return env


def scratch_env(directory, base: Optional[Mapping[str, str]] = None, **extra: str) -> Dict[str, str]:
    """`scrubbed`, with discovery ceilinged at the scratch directory's parent."""
    parent = os.path.dirname(os.path.abspath(os.fspath(directory)))
    return scrubbed(base, GIT_CEILING_DIRECTORIES=parent, **extra)


def _norm(p) -> str:
    return os.path.normcase(os.path.realpath(os.path.abspath(os.fspath(p))))


def live_repo() -> Path:
    """The live working tree (a release answers for the tree its stamp names)."""
    from adaptive_apex.governance import live_root as LR
    return Path(LR.live_root())


def git_common_dir(repo) -> Optional[str]:
    """The common git dir of `repo`, asked with a scrubbed environment, or None."""
    r = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=os.fspath(repo),
                       capture_output=True, text=True, env=scrubbed())
    if r.returncode != 0:
        return None
    d = r.stdout.strip()
    return _norm(d if os.path.isabs(d) else os.path.join(os.fspath(repo), d))


def is_live_git_dir(git_dir, live=None) -> bool:
    """Does `git_dir` name the live repository's git directory?"""
    live = live if live is not None else live_repo()
    common = git_common_dir(live)
    if common is None:
        return False
    # Compare COMMON dirs, resolved by git itself (2026-10-23, found running
    # the fold's own tests in a worktree): a worktree's `.git` is a gitfile and
    # a worktree's own git dir shares the live config and refs, so a raw path
    # comparison passed both while they reach the live repository. A path git
    # cannot open (a scratch repository not yet made) is compared as written.
    r = subprocess.run(["git", f"--git-dir={os.fspath(git_dir)}", "rev-parse", "--path-format=absolute",
                        "--git-common-dir"], capture_output=True, text=True, env=scrubbed())
    target = _norm(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else _norm(git_dir)
    return target == common


def pointed(git_dir, work_tree, base: Optional[Mapping[str, str]] = None, *, live=None,
            **extra: str) -> Dict[str, str]:
    """The ONE way a child gets an explicit GIT_DIR / GIT_WORK_TREE. Refuses
    the live repository's git dir."""
    if is_live_git_dir(git_dir, live):
        raise LiveRepoRefused(f"{git_dir} is the live repository's git dir (CL-358)")
    return scrubbed(base, GIT_DIR=os.fspath(git_dir), GIT_WORK_TREE=os.fspath(work_tree), **extra)


# ------------------------------------------------- a harness's OWN scratch git (F118 / CL-550, CL-627)
#: THE GAP (R3). A gate or test that drives git in its OWN scratch repository read a git failure there as a
#: code RED or a crash with no verdict: `unable to write file .git/objects/..: Permission denied` (mc_cl368,
#: mc_f66, test_backup, test_commit_guard) and `git add` / `git tag` exiting 128 (mc_f21, mc_git_promotion),
#: only under close and promotion load, GREEN alone. Git for Windows retries a held file itself for only
#: about 71 ms (compat/mingw.c, `delay[] = { 0, 1, 10, 20, 40 }` in `retry_ask_yes_no`, read 2026-11-17),
#: then fails when no terminal can answer its "Should I try again?". `run_scratch` gives the harness's own
#: call a bounded retry on exactly that signature, and when the retries are spent raises `ScratchGitError`,
#: which a gate's `main` catches, prints and turns into `release_gates.HARNESS_ERROR_RC` (read ERROR,
#: attributed ENV, never RED; imported by the gate, not here, so no standing loop's closure grows).
#: NEVER for the code under test's own git: a fault there is the verdict. Research:
#: `research/R-CL550-627-scratch-git-retry.md`.
#: The waits between attempts, seconds (chosen a priori: about 100 times git's own 71 ms series in total,
#: doubling as git's does; 7.5 s at most per call, small beside a gate's 900 s budget, and the observed
#: failures were single calls in runs of thousands, research note section 3).
SCRATCH_RETRY_DELAYS_S = (0.5, 1.0, 2.0, 4.0)
#: The stderr marks of a write or rename refused on a held file: the two texts the CL-550 record quotes, and
#: the two real git printed when this build held `.git/index` and `.git/refs/heads/main` open during a
#: `git add` and a `git commit` (exit 128 each; measured 2026-11-17, Git for Windows, research note section 2;
#: CL-627's own stderr was never kept). `index.lock': File exists` is deliberately NOT here: it means a
#: second git in the same repository, differential (b), which a retry would hide.
TRANSIENT_MARKS = ("Permission denied", "unable to write file", "unable to write new index file",
                   "couldn't set 'refs/")


class ScratchGitError(subprocess.CalledProcessError):
    """A harness's own scratch git failed, after `run_scratch`'s retries where the failure was transient.
    A `CalledProcessError`, so a caller that caught the plain error before still catches it."""

    def __init__(self, returncode, cmd, output=None, stderr=None, attempts: int = 1,
                 transient: bool = False):
        super().__init__(returncode, cmd, output, stderr)
        self.attempts, self.transient = attempts, transient

    def __str__(self) -> str:
        err = self.stderr.decode("utf-8", "replace") if isinstance(self.stderr, bytes) else (self.stderr or "")
        kind = "transient (held file), retries spent" if self.transient else "not transient"
        return (f"HARNESS: scratch git {self.cmd[1:]!r} exited {self.returncode} after {self.attempts} "
                f"attempt(s), {kind}: {err.strip()[-300:]}")


def is_transient(stderr) -> bool:
    text = stderr.decode("utf-8", "replace") if isinstance(stderr, bytes) else (stderr or "")
    return any(m in text for m in TRANSIENT_MARKS)


#: F118 / CL-1446. git's OWN words when it could not remove a lock file it had taken: `unlink_or_warn`
#: prints "warning: unable to unlink '<path>': <reason>" (git wrapper.c). Measured 2026-12-11, Git for
#: Windows 2.53.0, 40 of 40 trials (research/R-CL1446-scratch-lock-residue.md section 8): a holder on
#: `.git/config.lock` or `.git/index.lock` makes git fail with a TRANSIENT_MARKS text AND leave that lock
#: behind, so every retry then fails "could not lock config file ..: File exists" / "Unable to create
#: '..index.lock': File exists." until the lock goes. Only a `.lock` path git named this way, in an attempt
#: of the same `run_scratch` call that failed on a held file, is ever removed: a lock git did not name is
#: another git's or a crash's (CL-550's differential (b)) and is still refused at once.
_UNLINK_WARNING = re.compile(r"unable to unlink '([^'\r\n]+\.lock)'")


def own_lock_residue(stderr, cwd) -> List[str]:
    """The lock files git said, in `stderr`, that it could not remove: absolute paths, a relative one read
    against `cwd` (the directory git ran in)."""
    text = stderr.decode("utf-8", "replace") if isinstance(stderr, bytes) else (stderr or "")
    out = []
    for p in _UNLINK_WARNING.findall(text):
        q = Path(p)
        if not q.is_absolute() and cwd is not None:
            q = Path(cwd) / q
        out.append(os.fspath(q))
    return out


def _git_cwd(argv: List[str], kw: Mapping) -> Optional[str]:
    """Where git runs: `-C <dir>` (itself read against `cwd=`), else `cwd=`, else this process's cwd."""
    base = kw.get("cwd")
    if "-C" in argv[:-1]:
        c = Path(argv[argv.index("-C") + 1])
        return os.fspath(c if c.is_absolute() or base is None else Path(base) / c)
    return os.fspath(base) if base is not None else None


def _names_residue(stderr, residue: Mapping[str, int]) -> bool:
    """True when a failure names a lock still in `residue` (removal refused: its holder kept it)."""
    text = (stderr.decode("utf-8", "replace") if isinstance(stderr, bytes) else (stderr or "")).replace("\\", "/")
    for p in residue:
        s = p.replace("\\", "/")
        if s in text or s[:-len(".lock")] + ": File exists" in text:
            return True
    return False


def run_scratch(argv: List[str], *, check: bool = True, delays=SCRATCH_RETRY_DELAYS_S,
                sleep=None, log=None, **kw) -> "subprocess.CompletedProcess":
    """`subprocess.run(argv, capture_output=True, **kw)` for a harness's OWN scratch git, retried after each
    of `delays` while it fails with a `TRANSIENT_MARKS` text. Returns the run; raises `ScratchGitError` when
    `check` and it failed, and ALWAYS when the retries were spent on a transient failure (a held file says
    nothing about the repository, so even a caller reading the exit code must not read it). Each retry is
    written to `log` (default stderr), so a retried run is never silent.

    CL-1446: a lock file git said it could not remove on a held-file failure (`own_lock_residue`) is this
    call's own residue, removed before the next attempt; while its holder keeps it, a failure naming it is
    read as held-file too. A lock git did not name is never touched."""
    import sys
    import time
    sleep = time.sleep if sleep is None else sleep
    kw["capture_output"] = True
    out = log or sys.stderr
    where = _git_cwd(argv, kw)
    residue: Dict[str, int] = {}
    attempts = 0
    while True:
        for p in list(residue):
            try:
                os.remove(p)
            except FileNotFoundError:
                pass
            except OSError as e:
                print(f"SCRATCH GIT RESIDUE: {p} (left by attempt {residue[p]}) still held: {e}", file=out)
                continue
            else:
                print(f"SCRATCH GIT RESIDUE: removed {p}, the lock git said attempt {residue[p]} could not "
                      f"unlink", file=out)
            del residue[p]
        r = subprocess.run(argv, **kw)
        attempts += 1
        transient = r.returncode != 0 and (is_transient(r.stderr) or _names_residue(r.stderr, residue))
        if transient:
            for p in own_lock_residue(r.stderr, where):
                residue.setdefault(p, attempts)
        if transient and attempts <= len(delays):
            err = r.stderr.decode("utf-8", "replace") if isinstance(r.stderr, bytes) else (r.stderr or "")
            print(f"SCRATCH GIT RETRY {attempts} of {len(delays)}: {argv[1:]!r} exited {r.returncode} "
                  f"on a held file; waiting {delays[attempts - 1]} s: {' | '.join(err.strip().splitlines())[-400:]}",
                  file=out)
            sleep(delays[attempts - 1])
            continue
        if r.returncode != 0 and (check or transient):
            raise ScratchGitError(r.returncode, argv, r.stdout, r.stderr, attempts=attempts, transient=transient)
        return r


def _git(args: List[str], cwd, env) -> str:
    r = subprocess.run(["git", *args], cwd=os.fspath(cwd), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()[-400:]}")
    return r.stdout


def archive_tree(repo, commit: str, dest) -> Path:
    """One commit's tree as plain files under `dest`, written by nothing but this
    call: no worktree is registered, so nothing needs removing from any repository
    (ARCH-06 section 28.F(iv); F118 / CL-478). For a gate that reads OLD code."""
    import tarfile
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(["git", "-C", str(repo), "archive", "--format=tar", commit],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=scrubbed())
    try:
        with tarfile.open(fileobj=p.stdout, mode="r|") as tar:
            tar.extractall(dest, filter="data")
    finally:
        p.stdout.close()
    if p.wait() != 0:
        raise RuntimeError(f"git archive {commit} exited {p.returncode}")
    return dest


def private_clone(source, work) -> Path:
    """Give the copy at `work` its OWN repository at `work/.git`, cloned from
    `source` (a working tree). Returns the git dir. Refuses a `work` inside the
    source tree, and a `work` that already holds a `.git`."""
    work, source = Path(work), Path(source)
    if _norm(work) == _norm(source) or _norm(work).startswith(_norm(source) + os.sep):
        raise LiveRepoRefused(f"{work} is inside the source tree {source}")
    gd = work / ".git"
    if gd.exists():
        raise FileExistsError(gd)
    common = git_common_dir(source)
    commit = None
    branch = None
    if common is not None:
        # F251 / CL-950 (2026-11-20): a bare clone of the COMMON git dir takes the MAIN checkout's HEAD, so a
        # copy made from a session's worktree was judged against another branch's tree (measured: copy HEAD
        # 9b5b236a, worktree a48124c7). The source's OWN HEAD is read here: its branch when on one, else its
        # commit, exactly as a release's stamp already names its commit below.
        src_env = scrubbed()
        commit = _git(["rev-parse", "--verify", "HEAD^{commit}"], source, src_env).strip()
        r = subprocess.run(["git", "symbolic-ref", "-q", "HEAD"], cwd=os.fspath(source), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", env=src_env)
        branch = r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
    else:
        # A RELEASE is a non-git export (CL-244): its stamp names the repository
        # and the commit it was cut from, so the copy clones that repository and
        # takes THAT commit as its HEAD, never the live branch's (found by
        # CL-370's real comparison, 2026-10-23: the nightly smoke test and the
        # benchmark refused to run from a release)
        from adaptive_apex.governance import live_root as LR
        st = LR.stamp(source) or {}
        if st.get("git_root") and st.get("commit"):
            common = git_common_dir(st["git_root"])
            commit = st["commit"]
        if common is None:
            raise RuntimeError(f"{source} is not a git working tree")
    work.mkdir(parents=True, exist_ok=True)
    env = scratch_env(work)
    _git(["clone", "-q", "--bare", "--local", common, str(gd)], work.parent, env)
    for args in (["config", "core.bare", "false"], ["remote", "remove", "origin"]):
        _git(["--git-dir", str(gd), *args], work, env)
    on_branch = False
    if branch:
        r = subprocess.run(["git", "--git-dir", str(gd), "rev-parse", "--verify", "-q", branch],
                           cwd=os.fspath(work), capture_output=True, text=True, env=env)
        on_branch = r.returncode == 0 and r.stdout.strip() == commit
    if on_branch:
        _git(["--git-dir", str(gd), "symbolic-ref", "HEAD", branch], work, env)
    elif commit:
        _git(["--git-dir", str(gd), "update-ref", "--no-deref", "HEAD", commit], work, env)
    _git(["read-tree", "HEAD"], work, env)
    mark = {"source": str(source), "cl": "CL-358"}
    declared = _declare_uncopied(work, env)
    if declared is not None:
        mark.update(uncopied_declared=declared, scope=COPY_SCOPE, scope_cl="CL-931")
    from adaptive_apex.runtime import durable_replace      # F98: kill-safe, never in place
    durable_replace.write_text(gd / CLONE_MARK, json.dumps(mark))
    return gd


#: F251 / CL-931 (2026-11-20): what an estate copy TOOK, declared by its copier at the copy's root
#: (`health/benchmark.make_estate_copy`) and honoured by `private_clone`. Without it the clone's index, read
#: whole from HEAD, claimed every tracked file, and each one the copier never took read as DELETED: 3,833
#: paths in a copy of wt-A12, 2,577 of them committed artifact records that `HC.arch.artifact_records` read
#: as lost in every copy, planted or not (`research/R-CL931-copy-scope.md`).
COPY_SCOPE = ".estate_scope.json"


def write_copy_scope(work, folders: Iterable[str], root_files: Iterable[str],
                     vanished: Iterable[str] = ()) -> None:
    """Declare, at `work`'s root, the folders (repo-relative, `/`-separated) and the root files a copier took,
    and (F118 / CL-1452) the paths it listed but lost to a live writer before copying them. A vanished path is
    NOT marked anywhere: inside the scope it still reads as deleted, as the source itself had deleted it."""
    from adaptive_apex.runtime import durable_replace
    body = {"folders": sorted(set(folders)), "root_files": sorted(set(root_files)),
            "vanished": sorted(set(vanished)), "cl": "CL-931"}
    durable_replace.write_bytes(Path(work) / COPY_SCOPE, (json.dumps(body, indent=1) + "\n").encode("utf-8"))


def read_copy_scope(work) -> Optional[dict]:
    """The scope `work` declares, or None: not a copy, or a declaration that cannot be read whole (which then
    declares nothing, so every absence still reads as a deletion: seen, never hidden)."""
    try:
        with open(Path(work) / COPY_SCOPE, encoding="utf-8") as fh:
            d = json.load(fh)
        return {"folders": [str(f).strip("/") for f in d["folders"]], "root_files": [str(f) for f in d["root_files"]]}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _declare_uncopied(work: Path, env) -> Optional[int]:
    """Mark skip-worktree every tracked path that is OUTSIDE the copy's declared scope AND absent on disk;
    return how many, or None when the copy declares no scope.

    Both conditions on purpose. Inside the scope nothing is marked, so a record the source itself lost still
    reads deleted in the copy (the scope is declared, never inferred from what is missing). A path on disk is
    never marked, so a caller that copies more (the release gate's `_copy_artifacts`) is read as before. git's
    own purpose for the bit: *"to have working directories with only a subset of paths present"* and to
    *"avoid treating the lack of such files as an intentional deletion"* (git-update-index, SKIP-WORKTREE BIT)."""
    scope = read_copy_scope(work)
    if scope is None:
        return None
    folders, roots = tuple(scope["folders"]), set(scope["root_files"])

    def inside(p: str) -> bool:
        return p in roots or any(p == f or p.startswith(f + "/") for f in folders)

    listed = _git(["ls-files", "-z"], work, env)
    absent = [p for p in listed.split("\0") if p and not inside(p) and not os.path.lexists(Path(work) / p)]
    if absent:
        subprocess.run(["git", "update-index", "-z", "--skip-worktree", "--stdin"],
                       input=("\0".join(absent) + "\0").encode("utf-8"), cwd=os.fspath(work), env=env,
                       check=True, capture_output=True)          # bytes: text mode writes CRLF on Windows
        # git's maintainer, on the bit without a sparse checkout (R-CL931 source 4): *"status, diff, grep, etc.
        # all ignore it"*, so a marked path a planter writes AFTER the clone would be hidden. With sparse
        # checkout on, git clears the bit from any marked path present on disk when it reads the index, so it
        # is read again. The pattern is every path (non-cone `/*`): a checkout in the copy restores a file,
        # never hides one. Measured on git 2.53: tests/test_cl931_copy_scope.py, the reappearing twin.
        info = Path(work) / ".git" / "info"
        info.mkdir(parents=True, exist_ok=True)
        from adaptive_apex.runtime import durable_replace
        durable_replace.write_bytes(info / "sparse-checkout", b"/*\n")
        for k, v in (("core.sparseCheckout", "true"), ("core.sparseCheckoutCone", "false")):
            _git(["config", k, v], work, env)
    return len(absent)


# ------------------------------------------------------------------ census
def _const_strs(tree: ast.AST) -> set:
    return {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def _refs_helper(node: ast.AST, clean: set) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and (n.id == "git_env" or n.id in clean):
            return True
        if isinstance(n, ast.Attribute) and (n.attr == "git_env" or n.attr in clean):
            return True
    return False


def _helper_names(tree: ast.AST) -> set:
    """Names imported from git_env, names assigned from an expression that
    uses the helper, and functions or methods that RETURN one (fixed point
    over the file)."""
    clean = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and n.module.endswith("git_env"):
            clean.update(a.asname or a.name for a in n.names)
        # F22 / CL-849: the module itself bound under an alias
        # (`from adaptive_apex.governance import git_env as GE`,
        # `import adaptive_apex.governance.git_env as GE`) is the helper too;
        # only a dotted name whose LAST part is git_env, so `my_git_env` is not
        elif isinstance(n, ast.ImportFrom):
            clean.update(a.asname for a in n.names if a.name == "git_env" and a.asname)
        elif isinstance(n, ast.Import):
            clean.update(a.asname for a in n.names
                         if a.asname and a.name.split(".")[-1] == "git_env")
    # EVERY binding of a name must use the helper: one clean assignment must
    # not launder an unscrubbed one of the same name elsewhere in the file
    values: Dict[str, list] = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                if isinstance(t, ast.Name):
                    values.setdefault(t.id, []).append(n.value)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            rets = [r.value for r in ast.walk(n) if isinstance(r, ast.Return) and r.value is not None]
            values.setdefault(n.name, []).extend(rets or [ast.Constant(None)])
    changed = True
    while changed:
        changed = False
        for name, vals in values.items():
            if name not in clean and vals and all(_refs_helper(v, clean) for v in vals):
                clean.add(name)
                changed = True
    return clean


def _git_argv(call: ast.Call) -> bool:
    if not call.args or not isinstance(call.args[0], (ast.List, ast.Tuple)):
        return False
    elts = call.args[0].elts
    return bool(elts) and isinstance(elts[0], ast.Constant) and elts[0].value == "git"


def _sets_git_dir(tree: ast.AST) -> List[int]:
    lines = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            if any(k.arg in SETTER_VARS for k in n.keywords):
                lines.append(n.lineno)
        elif isinstance(n, ast.Dict):
            if any(isinstance(k, ast.Constant) and k.value in SETTER_VARS for k in n.keys):
                lines.append(n.lineno)
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                if (isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant)
                        and t.slice.value in SETTER_VARS):
                    lines.append(n.lineno)
    return sorted(set(lines))


def census_source(rel: str, src: str,
                  planted: Optional[Mapping[str, Mapping[str, str]]] = None) -> List[dict]:
    """The findings in one file's source. `planted` is the setter declarations
    to read it with (default: this tree's `PLANTED_SETTERS`)."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    out = []
    if rel != _SELF:
        lines = src.splitlines()
        planted = (PLANTED_SETTERS if planted is None else planted).get(rel, {})
        for ln in _sets_git_dir(tree):
            if ln <= len(lines) and lines[ln - 1].strip() in planted:
                continue
            out.append({"path": rel, "line": ln, "kind": "SETS_GIT_DIR",
                        "why": "GIT_DIR / GIT_WORK_TREE set outside git_env.pointed"})
    consts = _const_strs(tree)
    if "git" in consts and consts & set(SCRATCH_VERBS) and rel != _SELF:
        clean = _helper_names(tree)
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and _git_argv(n):
                env = next((k.value for k in n.keywords if k.arg == "env"), None)
                if env is None or not _refs_helper(env, clean):
                    out.append({"path": rel, "line": n.lineno, "kind": "SCRATCH_UNSCRUBBED",
                                "why": "a git call in a scratch-repo builder whose env is not from git_env"})
    return out


def tracked_sources(root) -> List[str]:
    """The census population: tracked .py files under CENSUS_ROOTS, plus
    CENSUS_FILES. A root with no git (a release export) is walked instead."""
    root = Path(root)
    r = subprocess.run(["git", "ls-files", "-z", "--", *CENSUS_ROOTS, *CENSUS_FILES], cwd=str(root),
                       capture_output=True, text=True, env=scrubbed())
    if r.returncode == 0 and r.stdout:
        names = [n for n in r.stdout.split("\0") if n.endswith(".py")]
    else:
        names = [p.relative_to(root).as_posix() for d in CENSUS_ROOTS for p in (root / d).rglob("*.py")]
        names += [f for f in CENSUS_FILES if (root / f).is_file()]
    return sorted(n for n in names if not n.startswith("legend/"))


def census(root, paths: Optional[Iterable[str]] = None) -> List[dict]:
    """Every finding in the tree at `root` (or in `paths` under it)."""
    root = Path(root)
    out = []
    for rel in (paths if paths is not None else tracked_sources(root)):
        p = root / rel
        if p.is_file():
            out.extend(census_source(rel, p.read_text(encoding="utf-8", errors="replace")))
    return out


def _in_census(rel: str) -> bool:
    return (rel.endswith(".py") and not rel.startswith("legend/")
            and (rel.split("/")[0] in CENSUS_ROOTS or rel in CENSUS_FILES))


#: the declarations file, repo-relative, as a commit carries it
PLANTED_REL = "adaptive_apex/governance/git_env_planted_setters.json"


def _declared(texts: Mapping[str, Optional[str]]) -> Optional[Dict[str, Dict[str, str]]]:
    txt = texts.get(PLANTED_REL)
    if txt is None:
        return None
    try:
        d = json.loads(txt)
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def landing_regressions(before: Mapping[str, Optional[str]],
                        after: Mapping[str, Optional[str]]) -> List[dict]:
    """The census findings a commit ADDS (F22 / CL-830): `before` and `after`
    are {repo-relative path: source text, or None when absent}, for the paths
    the commit changes. A finding is matched to the commit's parent by its
    kind and its stripped source line, as a multiset, so a finding the parent
    already had is inherited and never named, however its line number moved;
    a SECOND copy of an inherited line is named. Paths outside the census
    population, deletions and this module are not read. Pure: no git, no
    clock. Setter declarations are read from `PLANTED_REL` when a side
    carries it (a declaration in the same commit counts, as CL-275 reads the
    commit's own gate_report), else from this tree's.

    Why at landing: the census reads a folder, so no import edge selects it
    for a new test or mc_ script, and four commits on 2026-11-17 landed six
    unscrubbed sites that held it red at HEAD (CL-830). A blocking check must
    not name correct code (CL-849, Sadowski et al., CACM 2018: a compiler
    check "should never stop the build for correct code")."""
    out: List[dict] = []
    dec_new = _declared(after)
    dec_old = _declared(before) if PLANTED_REL in before else dec_new
    for rel in sorted(after):
        new = after[rel]
        if new is None or not _in_census(rel):
            continue
        got = census_source(rel, new, dec_new)
        if not got:
            continue
        old = before.get(rel)
        had: Dict[tuple, int] = {}
        if old:
            old_lines = old.splitlines()
            for f in census_source(rel, old, dec_old):
                k = (f["kind"], old_lines[f["line"] - 1].strip() if f["line"] <= len(old_lines) else "")
                had[k] = had.get(k, 0) + 1
        new_lines = new.splitlines()
        for f in got:
            k = (f["kind"], new_lines[f["line"] - 1].strip() if f["line"] <= len(new_lines) else "")
            if had.get(k, 0) > 0:
                had[k] -= 1
            else:
                out.append(f)
    return out


def stale_plants(root) -> List[str]:
    """`PLANTED_SETTERS` declarations that no setter line in the tree at
    `root` matches: a declaration outliving its line would exempt whatever
    line is written to match it next."""
    root, out = Path(root), []
    for rel, declared in PLANTED_SETTERS.items():
        p = root / rel
        src = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        try:
            hits = {src.splitlines()[ln - 1].strip() for ln in _sets_git_dir(ast.parse(src))}
        except SyntaxError:
            hits = set()
        out.extend(f"{rel}: {line}" for line in declared if line not in hits)
    return out
