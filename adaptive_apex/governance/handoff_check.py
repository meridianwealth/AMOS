r"""Is a handed cluster actually DONE? The mechanical verifier (F91 / CL-305).

Addendum 773, Hussain verbatim: *"i dont mind if it gets closed by the
session as well. / what i dont want is for it to not leave any build
unfinished for the next session to pick it up"*.

DONE was defined on 2026-10-15 (FIX_DRILL.md, addendum 733) and, until this
module, was accepted on the session's word. Eight hand-offs on 2026-10-16
were accepted that way.

THE SIX CHECKS (all must hold; a FAIL names each one that did not)
====================================================================
  R  ROWS      every row of the cluster is folded (`CL_DISPOSITION`). This
               includes the rows added after the hand-out, which inherited
               the session.
  B  BOARD     `tools/fold_clusters.py`'s `done_keys()` holds the key: DONE as
               the board derives it.
  T  TESTS     the selected tests RUN and pass, on a tree where every cluster
               file equals HEAD. A cluster file that differs from HEAD is NOT
               a reading at HEAD and fails T. The selection:
               - a `tests/test_*.py` file that names a cluster file, as a path
                 or as a dotted module, or imports a tools/scripts file by its
                 stem;
               - the tests the closing addendum's FILES line names;
               - the tests the hand-off record declares.
               An EMPTY selection fails: a cluster no test reaches has
               nothing verified (R-F91-3, PROVISIONAL, chosen a priori).
  A  ADDENDUM  an addendum at HEAD that names the cluster key and is dated
               on or after the hand-out. Every commit it cites that resolves
               in this repository is an ancestor of HEAD, and at least one
               does. A token that resolves to no commit is not read: a vault
               commit or a file hash cannot be told from a mistyped commit,
               so a wrong repo commit that resolves to nothing is MISSED (a
               stated limit).
  L  LEFTOVERS that addendum carries a LEFTOVERS block. Every line starts
               with one of addendum 700's tags (`FIXED CL-n`, `RULING CL-n`,
               `CL-n`, `LIMIT — reason`, `ROW <Seq>`, or `none`), and every
               CL id it names is issued. A LIMIT is checked for a reason, never
               for its truth (FIX_DRILL's own known gap). Since CL-772, over the
               live fault log: every id still resolves (not struck), a
               `RULING CL-n` names a row the rulings sitting can see (not an
               OPEN row whose Needs-a-ruling cell reads NOT_OWED), and a
               `FIXED CL-n` row has a file in the build's own diff (the cited
               commits and the commit that landed the addendum).
  H  HAND-OFF  a record in the assistant's hand-off ledger for this cluster
               and this session, dated on or after the hand-out, with all
               five sections.

WHO RUNS IT
============
- The owning session, with `--close`: PASS writes `closed`; FAIL leaves the
  assignment OPEN and prints what is missing.
- The nightly, on every CLOSED assignment: FAIL writes `reopened`. This is the
  builder-closes / checker-reopens shape ruled for rows (addendum 665,
  ruling 2).

Every input is injectable, so the gate's plants PLANT each state and none is
read from the live estate. DETERMINISM: no clock. The date is threaded in.
"""
from __future__ import annotations

import contextlib
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from adaptive_apex.governance import git_env
from adaptive_apex.governance import accepted_reds as AR
from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import proof_commits as PC

REPO = Path(__file__).resolve().parents[2]
CHECKS = ("R", "B", "T", "A", "L", "H")
#: CL-421: the close adds G, the fold's gate rerun. It is NOT one of CHECKS,
#: which every verify carries: G exists only where `run_gates` ran it (the
#: close), so the nightly, `--closed` and every reader of CHECKS see the six
#: (found by G's own first run: mc_f91's mutant loop iterates CHECKS).
CLOSE_CHECKS = CHECKS + ("G",)
_HEADING = re.compile(r"^## Addendum (\d+)\b(.*)$", re.M)
_DATE = re.compile(r"\((\d{4}-\d{2}-\d{2})\)\s*$")
_HEX = re.compile(r"(?<![0-9a-fA-F])([0-9a-f]{7,40})(?![0-9a-fA-F])")
_EVIDENCE = re.compile(r"evidence@([0-9a-f]{7,40})(?![0-9a-fA-F])")
_LEFTOVERS = re.compile(r"^\**LEFTOVERS\**(?:[ \t]*\([^)\n]*\))?[ \t]*:?\**[ \t]*(.*)$", re.M)
_TAG = re.compile(r"^(?:\*\*)?(FIXED CL-\d+|RULING CL-\d+|CL-\d+|LIMIT\s*[—–-]\s*\S|"
                  r"ROW\s+\S+|none\b)", re.I)
#: addendum 700 fixes WHICH tag a line carries, not where: 776 writes it last,
#: in backticks ("... — `FIXED CL-309`"). A trailing tag must be backticked, so
#: a bare mention of an id in the text is never read as a tag.
_TRAILING_TAG = re.compile(r"`(FIXED CL-\d+|RULING CL-\d+|CL-\d+|LIMIT\s*[—–-][^`]+|"
                           r"ROW\s+[^`\s]+)`\s*[.;]?\s*$", re.I)
_CLID = re.compile(r"\bCL-(\d+)\b")
_CLID_FULL = re.compile(r"\bCL-\d+\b")
_TESTREF = re.compile(r"`?(tests/test_[A-Za-z0-9_]+\.py)`?")


# ------------------------------------------------------------- the inputs
def _tools_module(name: str):
    path = REPO / "tools" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_hc_{name}", path)
    if spec.name in sys.modules:
        return sys.modules[spec.name]
    mod = importlib.util.module_from_spec(spec)
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    # registered BEFORE exec: a dataclass in the module looks its own
    # module up in sys.modules (found by the live backfill, 2026-10-17)
    sys.modules[spec.name] = mod
    try:
        spec.loader.exec_module(mod)
    except BaseException:
        sys.modules.pop(spec.name, None)
        raise
    return mod


def cluster_table() -> Dict[str, object]:
    fc = _tools_module("fold_clusters")
    return {c.key: c for c in fc.CLUSTERS}


def live_open_rows() -> set:
    return _tools_module("fold_clusters").open_rows()


def register_copy_notes() -> Tuple[Dict[str, str], str]:
    """F238 / CL-890: ({bare fault id: the line naming its disagreement}, why the committed register could not
    be read or ""). `fold_clusters.register_copies`: the register in the vault working copy AND at the vault's
    HEAD. Checks R and B read the working copy (`live_open_rows`), so a cell there that the commit contradicts
    decided a close with nothing said: on 2026-11-19 F29's close read 'BAD R open row(s) [CL-292]' on a month-old
    residue, and an uncommitted FIXED cell would pass R the same silent way. A disputed row is not proven
    finished, so `verify` counts it open and R names both readings. Never raises: an unreadable committed copy
    is returned as the second value and R says the agreement is unverified."""
    try:
        copies = _tools_module("fold_clusters").register_copies()
    except Exception as exc:                                    # noqa: BLE001 - named, never read as agreement
        return {}, f"the register's two copies ({type(exc).__name__}: {exc})"
    return {d.row: d.line(copies.commit) for d in copies.disagreements}, copies.unread


def line_notes(repo=None) -> Dict[str, str]:
    """F238 / CL-1563: every fold note COMMITTED at the working line's tip, cluster key -> its text, never the
    caller's files; raises when no line can be read (R4 (b)).

    F238 / CL-1626: the reader is `fold_note.line_notes` (moved there, body unchanged), so `tools/fold_clusters.py`
    reads the same notes without importing this module, which the standing loops must not reach (CL-731). This
    name stays for its callers and tests; `repo` defaults to this code's estate as before."""
    from adaptive_apex.governance import fold_note as FN
    return FN.line_notes(repo if repo is not None else REPO)


def line_note_text(cluster: str, repo=None) -> Optional[str]:
    """F238 / CL-1563: `cluster`'s fold note as committed at the working line's tip (`line_notes`), or None."""
    return line_notes(repo).get(cluster)


def noted_rows(cluster: str, live: set, repo=None, *, line_notes_read: Optional[Dict[str, str]] = None) -> set:
    """F140 / CL-676 (RULED 1493bd2b: "the close runner folds a PASSED cluster"): the open rows of `live` that the
    cluster's committed fold note disposes, with no refusal, and whose register Status cell no longer reads OPEN.
    The close counts them as folded, so a cluster can PASS before its fold; the close runner then applies the note
    (`fold_runner`). Without this, checks R and B refused every close whose rows were not yet hand-folded, and the
    runner's fold could never fire. A row whose Status still reads OPEN is never counted: a note records a fold, the
    cell says whether the row is finished (CL-770).

    F238 / CL-1563: `line_notes_read` (the readers outside the close, `noted_reader`, give `line_notes()`) judges
    the note committed at the working line's tip; a cluster it does not carry has no note. None, the default, reads
    the file under `repo`: check R judges the tree it was handed."""
    from adaptive_apex.governance import fold_note as FN
    text = None
    if line_notes_read is not None:
        text = line_notes_read.get(cluster)
        if text is None:
            return set()
    try:
        note, why = (FN.check(cluster, root=repo or REPO) if text is None
                     else FN.check(cluster, root=repo or REPO, text=text))
        if note is None or why:
            return set()
        fc = _tools_module("fold_clusters")
        open_cell = {i.local for i in fc._index(None).issuances if i.prefix == "CL" and fc.status_reads_open(i)}
    except Exception:                                           # noqa: BLE001 - no note read: nothing is counted
        return set()
    return {r for r in live if r in note.dispositions and r not in open_cell}


def noted_reader(repo=None):
    """F265 / CL-1019: `noted(cluster, rows)` -> `noted_rows(cluster, rows, repo)`, the register indexed ONCE, at the
    first call, for every later call (the nightly's reading, CL-1002). For the readers outside the close that must
    read "is this row open" as check R does: the runner's stale test and the dispatcher's REOPENED reading.

    F238 / CL-1563: these readers judge the notes COMMITTED at the working line (`line_notes`, read once per
    reader, as the register is), so every tree asking reads the same record; `repo` only says which estate's line
    (default: this code's)."""
    idx: list = []
    notes: list = []

    def noted(cluster: str, rows: set) -> set:
        fc = _tools_module("fold_clusters")
        if not notes:
            notes.append(line_notes(repo))                  # raises when the line cannot be read: named, not nothing
        if not idx:
            from adaptive_apex.governance.id_registry import build_index
            idx.append(build_index())
        with fc.one_read(idx[0]):
            return noted_rows(cluster, set(rows), repo, line_notes_read=notes[0])
    return noted


def git(*args, repo: Path = REPO) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def head_commit(repo: Path = REPO) -> Optional[str]:
    r = git("rev-parse", "--short", "HEAD", repo=repo)
    return r.stdout.strip() if r.returncode == 0 else None


def ledger_at_head(repo: Path = REPO) -> str:
    r = git("show", "HEAD:MILESTONE_LEDGER.md", repo=repo)
    return r.stdout if r.returncode == 0 else ""


def is_commit(tok: str, repo: Path = REPO) -> bool:
    return git("cat-file", "-e", f"{tok}^{{commit}}", repo=repo).returncode == 0


def is_ancestor(tok: str, repo: Path = REPO) -> bool:
    return git("merge-base", "--is-ancestor", tok, "HEAD", repo=repo).returncode == 0


#: CL-420 / CL-431: a PROOF commit is built through a private index to prove
#: a fold before it lands and is on no branch by design. What declares one,
#: and the pin that keeps git gc from deleting it, are owned by
#: `adaptive_apex/governance/proof_commits.py`; read there.
PROOF_TRAILER = PC.PROOF_TRAILER


def is_proof(tok: str, repo: Path = REPO) -> str:
    """The proof reading of `tok`: PINNED, UNPINNED, OFF_LINE, NOT_DECLARED or
    NOT_A_COMMIT (`proof_commits.reading`)."""
    return PC.reading(tok, repo)[1]


def _leaves_git(p: str) -> bool:
    from adaptive_apex.governance.live_stores import leaves_git
    return leaves_git(p)


def _ignored(p: str, repo: Path) -> bool:
    """git's own answer (`check-ignore`): exit 0 ignored, 1 not, 128 fatal -
    anything but 0 reads NOT ignored, so a failure can never hide a file."""
    return git("check-ignore", "-q", "--", p, repo=repo).returncode == 0


def out_of_git_by_ruling(p: str, repo: Path = REPO) -> bool:
    """CL-400: a live store the CL-167 ruling took out of git - the estate's
    classifier says it leaves git, git does not track it, and git ignores
    it. No HEAD can carry its content, so a HEAD reading leaves it out and
    NAMES it. A tracked store, an unignored one (CL-237 drift), and an
    ignored file that is not a ruled store are compared as before."""
    p = str(p).replace("\\", "/")
    return (_leaves_git(p)
            and git("ls-files", "--error-unmatch", "--", p, repo=repo).returncode != 0
            and _ignored(p, repo))


def files_at_head(paths: Sequence[str], repo: Path = REPO,
                  out_of_git: Optional[List[str]] = None) -> Tuple[bool, List[str]]:
    """(all equal HEAD, the ones that differ). A file absent from both is
    equal. A live store out of git by ruling (CL-400) is neither: it goes
    into `out_of_git` when given, and the caller names it.

    CL-754: git is asked once per `FILES_AT_HEAD_CHUNK` paths (`diff --name-only HEAD` and `ls-files`), not twice
    per path, with the per-path answer unchanged; a failing batched call falls back to the per-path reading."""
    differ = []
    check = []
    for p in paths:
        if (repo / p).exists() and out_of_git_by_ruling(p, repo):
            if out_of_git is not None:
                out_of_git.append(p)
            continue
        check.append(p)
    batched = _files_at_head_batched(check, repo)
    for p in check:
        if batched is not None:
            changed, tracked = batched
            k = _path_key(p)
            if k in changed or ((repo / p).exists() and k not in tracked):
                differ.append(p)
            continue
        if git("diff", "--quiet", "HEAD", "--", p, repo=repo).returncode != 0:
            differ.append(p)
        elif (repo / p).exists() and git("ls-files", "--error-unmatch", p,
                                          repo=repo).returncode != 0:
            differ.append(p)                     # untracked: not at HEAD
    return not differ, differ


#: CL-754: paths per batched git call, chosen a priori to stay far below Windows' 32,767-character command line
#: at the estate's longest test paths (about 90 characters)
FILES_AT_HEAD_CHUNK = 150


def _path_key(p: str) -> str:
    k = str(p).replace("\\", "/")
    while k.startswith("./"):
        k = k[2:]
    return k.casefold() if os.name == "nt" else k


def _files_at_head_batched(paths: Sequence[str], repo: Path):
    """(the paths that differ from HEAD in the index or the working tree, the tracked paths), each as `_path_key`,
    or None when git cannot answer in batch (no HEAD, a refused path), so the caller reads path by path."""
    changed: set = set()
    tracked: set = set()
    for i in range(0, len(paths), FILES_AT_HEAD_CHUNK):
        chunk = list(paths[i:i + FILES_AT_HEAD_CHUNK])
        d = git("diff", "--name-only", "-z", "HEAD", "--", *chunk, repo=repo)
        t = git("ls-files", "-z", "--", *chunk, repo=repo)
        if d.returncode != 0 or t.returncode != 0:
            return None
        changed |= {_path_key(x) for x in d.stdout.split("\0") if x}
        tracked |= {_path_key(x) for x in t.stdout.split("\0") if x}
    return changed, tracked


#: A selected test file that carries ANOTHER session's uncommitted lines is
#: run at its HEAD version, written beside the tests under this prefix. Pytest's
#: default collection (test_*.py) never matches it, so no other session's run
#: can pick it up; it is removed after the run (addendum 1, prod-07's F10 close).
HEAD_COPY_PREFIX = "_handoff_head__"


def _own_head_copy(repo: Path, tf: str, text: str) -> Path:
    """CL-338: write HEAD's version of test file `tf` beside it under a name no
    other close uses - this process's id and a counter, created EXCLUSIVELY so
    an existing copy (another close's, live or left by a kill) is never
    overwritten. Returns the repo-relative path."""
    for n in range(1000):
        tmp = Path(tf).parent / f"{HEAD_COPY_PREFIX}{os.getpid()}_{n}__{Path(tf).name}"
        try:
            with open(repo / tmp, "x", encoding="utf-8", newline="") as fh:
                fh.write(text)
            return tmp
        except FileExistsError:
            continue
    raise RuntimeError(f"no free HEAD-copy name for {tf}")


#: F139 / CL-554: the close's parallel run. Chosen a priori: half the workers the
#: nightly's full suite takes (`tools/release.py` SUITE_ARGV), because several
#: closes run at once. A serial close is what made one take hours.
CLOSE_WORKERS = 8
#: Run only serially. F157 / CL-653: read from the ONE owner,
#: `suite_lanes.SERIAL_ONLY`, which carries each entry's measured basis; this
#: was a hand copy of `tools/release.py`'s literal before.
from adaptive_apex.governance.suite_lanes import serial_nodes as _serial_nodes  # noqa: E402
SERIAL_ONLY = _serial_nodes()

#: F155 / CL-648: pytest's own code for "No tests were collected"
#: (docs.pytest.org, Exit codes, code 5). A failure by default, and it stays one
#: unless the run's own lane report says the LANE deselected every collected test.
EXIT_NO_TESTS = 5
#: The variable the conftest writes its lane report to (`sealed_suite.LANE_REPORT_ENV`,
#: the same literal; not imported, because that module pulls in the release).
LANE_REPORT_ENV = "AMOS_SUITE_LANE_REPORT"


def _read_lane_report(path: Path) -> Optional[dict]:
    """The conftest's lane report for one run (`suite_lanes.write_report`), or
    None where none was written (no conftest loaded, or a torn file)."""
    import json
    try:
        with open(path, encoding="utf-8") as fh:
            rep = json.load(fh)
    except (OSError, ValueError):
        return None
    return rep if isinstance(rep, dict) else None


#: F155 / CL-648: xdist's worker identity. A child pytest that inherits it
#: believes it is a worker: the conftest then writes no lane report unless the
#: name reads gw0 (found by running the plants under -n 8, where each inherited
#: gwN and the lane went unexplained). The child is its own run, never a worker.
XDIST_WORKER_ENV = ("PYTEST_XDIST_WORKER", "PYTEST_XDIST_WORKER_COUNT", "PYTEST_XDIST_TESTRUNUID")


def _child_env(env: Optional[Dict[str, str]], lane_file: Path) -> Dict[str, str]:
    """The close's pytest child environment: CL-358's scrubbed git variables,
    CL-628's terminal width, this run's own lane report, and no inherited
    xdist worker identity."""
    out = git_env.scrubbed(env, COLUMNS=str(PYTEST_COLUMNS), **{LANE_REPORT_ENV: str(lane_file)})
    for k in XDIST_WORKER_ENV:
        out.pop(k, None)
    return out


def lane_explains_empty(report: Optional[dict]) -> str:
    """F155 / CL-648: why a run that collected nothing is NOT a failure, or ""
    when it is one. Only one case is explained: the conftest collected tests and
    its lane deselected EVERY one of them by name (`suite_lanes.partition`),
    which is a deliberate empty selection, not a missing test. Anything else that
    collects nothing (an empty file, a deselection by any other means, no report)
    keeps pytest's default and fails."""
    from adaptive_apex.governance import suite_lanes as LN
    if not report:
        return ""
    lane = report.get("lane")
    collected = [str(n) for n in (report.get("collected_names") or [])]
    dropped = set(str(n) for n in (report.get("deselected_names") or []))
    if lane == LN.ALL or lane not in LN.LANES or not collected:
        return ""
    if not set(collected) <= dropped:
        return ""
    return (f"none ran here: lane {lane} deselected all {len(collected)} collected test(s) "
            f"by name ({LN.MANIFEST.as_posix()}); they run in the other lane")


def _parallel_args(tests: Sequence[str], workers: int) -> Optional[List[str]]:
    """The xdist arguments, or None for a serial run. One file is not worth a
    pool, and a run naming node ids is a re-run confirming reds, which stays serial
    so that a red seen only under parallel load is cleared (the note's B5)."""
    if workers <= 1 or len(tests) < 2 or any("::" in t for t in tests):
        return None
    out = ["-n", str(workers), "--dist", "worksteal"]
    for node in SERIAL_ONLY:
        if node.split("::")[0] in tests:
            out += ["--deselect", node]
    return out


def run_pytest(tests: Sequence[str], repo: Path = REPO,
               rename: Optional[Dict[str, str]] = None,
               env: Optional[Dict[str, str]] = None,
               workers: int = 0, empty_ok: bool = False,
               durations: bool = False) -> Tuple[bool, str, List[str]]:
    """(passed, the summary line, the FAILED/ERROR node ids). `rename` maps a
    HEAD-copy path back to the file it stands for, so a node id names the real
    test. `env`, when given, is the run's whole environment (gate mode passes
    one naming a committed vault copy). `workers` runs it under xdist (CL-554),
    then any SERIAL_ONLY test it deselected, serially, on the same verdict.
    F155 / CL-648: a run that collected nothing because its LANE deselected
    every test by name says so; it passes only with `empty_ok` (the serial
    tail, after a run that verified the rest), and otherwise fails as R-F91-3
    rules. The ids the lane did not run are on the result's `not_run`.
    F345 / CL-1540 O4 (R-CL1540, addendum 2047): `durations` asks pytest for
    every node's own setup, call and teardown seconds (`--durations=0
    --durations-min=0`), summed per node on the result's `node_seconds`, so a
    probe can tell pytest's start from the node itself. Off by default: the
    close's own runs are unchanged."""
    # CL-340: -v prints each test's id BEFORE it runs, so a run that dies names
    # the test it died in; -rfE's summary lines are unchanged
    par = _parallel_args(tests, workers)
    tail_nodes = [n for n in SERIAL_ONLY if par and n.split("::")[0] in tests]
    import tempfile
    with tempfile.TemporaryDirectory(prefix="amos_close_lane_") as lane_dir:
        # F155 / CL-648: the conftest says which lane it ran and what that lane
        # deselected, into this run's own file (never an outer runner's)
        lane_file = Path(lane_dir) / "lane.json"
        # F140 (session A9, 2026-11-16): every test runs under `test_deadline`'s per-test limit, so a
        # test that never returns is named and ends its worker instead of holding a close slot for days
        from adaptive_apex.governance import test_deadline as TDL
        # F241 / CL-899: the selection goes to pytest by FILE. As arguments, a selection near the
        # whole suite is longer than one Windows command line (32,767 characters) and the launch
        # died with WinError 206 before pytest started: F161's close, three runs, no verdict.
        from adaptive_apex.governance import pytest_launch as PL
        r = subprocess.run([sys.executable, "-m", "pytest", "-v", "-rfE", "-p", "no:cacheprovider",
                            *TDL.PLUGIN_ARGS, *(par or []),
                            *(["--durations=0", "--durations-min=0"] if durations else []),
                            *PL.selection_args(tests, lane_dir)],
                           cwd=str(repo), capture_output=True, text=True,
                           # CL-358: never a repository-locating git variable,
                           # inherited or given (the run is in a live worktree)
                           encoding="utf-8", errors="replace",
                           # F140 / CL-628: pytest drops a short-summary line's "- <reason>" when
                           # the node id alone fills the terminal; piped it is 80 columns wide,
                           # so a long node id lost CL-617's reason. Wide enough for any node id.
                           env=TDL.with_plugin_path(_child_env(env, lane_file)))
        lane_report = _read_lane_report(lane_file)

    def real(nid: str) -> str:
        for tmp, to in (rename or {}).items():
            nid = nid.replace(tmp, to)
        return nid

    lines = r.stdout.strip().splitlines()
    tail = (lines or [""])[-1].strip().strip("=").strip()
    failed = Reds()
    for line in lines:
        m = re.match(r"^(FAILED|ERROR) (\S+)(?: - (.*))?$", line)
        if m:
            node = real(m.group(2))
            failed.append(node)
            if m.group(3) and node not in failed.reasons:     # F140 / CL-617: pytest's own why
                failed.reasons[node] = m.group(3).strip()
        if durations:                                         # CL-1540 O4: pytest's own seconds per node
            d = _DURATION.match(line)
            if d:
                nid = real(d.group(3))
                failed.node_seconds[nid] = round(failed.node_seconds.get(nid, 0.0) + float(d.group(1)), 3)
    # F155 / CL-648: what the lane deselected was NOT RUN, which is neither a
    # pass nor a red; a re-run that reads it must never count it as cleared
    if lane_report and lane_report.get("lane") != "all":
        failed.not_run = [real(str(n)) for n in (lane_report.get("deselected_names") or [])]
    if r.returncode != 0 and not failed and not _SUMMARY.search(tail):
        tail = _run_died(r.returncode, lines, r.stderr, real)
    ok = r.returncode == 0
    if r.returncode == EXIT_NO_TESTS and not failed:
        why = lane_explains_empty(lane_report)
        if why and empty_ok:
            ok, tail = True, f"{tail} ({why})"
        elif why:
            # R-F91-3: a run that verifies nothing fails; it now says why
            tail = f"{tail} ({why}; a run in which no test ran verifies nothing, R-F91-3)"
    if tail_nodes:
        # F155 / CL-648: the tail follows a run that verified the rest of the
        # selection, so its lane deselecting it is not a failure (empty_ok)
        ok2, tail2, failed2 = run_pytest(tail_nodes, repo, rename, env, empty_ok=True, durations=durations)
        merged = Reds(failed + failed2)
        merged.node_seconds = {**getattr(failed, "node_seconds", {}), **getattr(failed2, "node_seconds", {})}
        merged.reasons.update(red_reasons(failed2))
        merged.reasons.update(red_reasons(failed))
        merged.not_run = list(not_run_of(failed)) + list(not_run_of(failed2))
        ok, tail, failed = ok and ok2, f"{tail}; then serially: {tail2}", merged
    return ok, tail, failed


#: F345 / CL-1540 O4: one line of pytest's `--durations` report, "0.31s call     tests/x.py::test_y".
_DURATION = re.compile(r"^\s*(\d+(?:\.\d+)?)s (setup|call|teardown)\s+(\S.*?)\s*$")


class Reds(list):
    """F140 / CL-617: the FAILED/ERROR node ids, a plain list to every caller,
    carrying `reasons` — pytest's own "- <reason>" from its -rfE summary, per
    node. Before this, the match kept only the node and the run file could not
    say why a test was red; both reds of 2026-11-10's F140 close (run
    F140-20261110T122716Z-20) ended in a guess for that reason."""

    def __init__(self, *a):
        super().__init__(*a)
        self.reasons: Dict[str, str] = {}
        #: F155 / CL-648: the collected node ids the run's LANE deselected by
        #: name - not run, so neither passed nor red
        self.not_run: List[str] = []
        #: F345 / CL-1540 O4: {node id: its setup + call + teardown seconds}, filled
        #: only when `run_pytest` was asked for `durations`; {} otherwise
        self.node_seconds: Dict[str, float] = {}


def not_run_of(failed) -> List[str]:
    """F155 / CL-648: the node ids a `run_pytest` result's lane did not run;
    [] for a plain list (a caller's stub) or None, never an error."""
    return list(getattr(failed, "not_run", None) or [])


def _was_not_run(node: str, not_run: Sequence[str]) -> bool:
    """Is a requested node id (a test, a function id covering its parameters,
    or a file) among the ids the lane did not run?"""
    for u in not_run:
        if u == node or u.split("[", 1)[0] == node or u.split("::")[0] == node:
            return True
    return False


def red_reasons(failed) -> Dict[str, str]:
    """{node: reason} from a `run_pytest` result's third element; {} for a
    plain list (a caller's stub) or None, never an error."""
    return dict(getattr(failed, "reasons", None) or {})


#: F140 / CL-617, chosen a priori: one red's reason in the run file, cut. A
#: pytest short-summary reason is one line already; 240 characters keeps an
#: exception's type and its first clause (a TimeoutExpired's command and
#: seconds) while five reds stay readable on one BAD line.
REASON_CHARS = 240
#: F140 / CL-628, chosen a priori: a terminal width no node id in this estate
#: reaches (the longest measured close red is under 200 characters), so pytest
#: always has room to print a red's reason after its node id
PYTEST_COLUMNS = 1000


#: a pytest summary line: what a run that ENDED prints last
_SUMMARY = re.compile(r"\b\d+ (?:passed|failed|errors?|skipped|deselected|xfailed|xpassed|"
                      r"warnings?)\b|no tests ran|Interrupted")
_TEST_LINE = re.compile(r"^(\S+::\S+)(?:\s+(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b)?")
#: CL-554: under xdist a line reads `[gw3] [ 12%] PASSED tests/x.py::y`
_XDIST_LINE = re.compile(r"^\[gw\d+\](?: \[\s*\d+%\])? (PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS) (\S+::\S+)")


def _run_died(code: int, lines: List[str], stderr: str, real) -> str:
    """CL-340 (addendum 12): a run that exited non-zero with no summary and no
    named failure DIED; say how, from what the process left: the exit code,
    the last test it started (or finished), and stderr's last lines."""
    where = "no test had started"
    for line in reversed(lines):
        x = _XDIST_LINE.match(line.strip())
        if x:
            where = f"last test finished {real(x.group(2))} ({x.group(1)}) on one worker of a parallel run"
            break
        m = _TEST_LINE.match(line.strip())
        if m:
            where = (f"last test finished {real(m.group(1))} ({m.group(2)})" if m.group(2)
                     else f"last test started {real(m.group(1))} (no outcome printed)")
            break
    err = [x for x in (stderr or "").strip().splitlines() if x.strip()]
    said = ("stderr: " + " | ".join(x.strip() for x in err[-3:])) if err else "stderr empty"
    return f"RUN DIED: pytest exited {code} with no summary; {where}; {said}"


#: The fault log in the vault: the door's own `VAULT_LOG_REL`, spelled here
#: because nothing under adaptive_apex/ may import the door (HC-39d). The two
#: are held equal by tests/test_f91_session_accountability.py.
FAULT_LOG_REL = os.path.join("05-build", "open-items.md")


def attribute_diff(path: str, head_text: str, work_text: str, claims, closer: str
                   ) -> Tuple[str, str]:
    """Addendum 5: whose are a CLUSTER file's lines that differ from HEAD?
    ("PEER", holders) only when EVERY touched top-level unit is held, granted,
    by another session and the closer neither holds NOR WAITS ON any of them;
    ("OWN", why) when the closer does; ("UNATTRIBUTED", why) for a unit nobody
    holds, the import block, or a file that does not parse. An unproven line is
    never read as a peer's."""
    from adaptive_apex.governance import fold_claims as FC
    p = FC.norm_path(path)
    if not p.endswith(".py"):
        return "UNATTRIBUTED", f"{p} is not Python: its lines cannot be mapped to units"
    try:
        touched, _new = FC.touched_symbols(head_text, work_text)
    except SyntaxError:
        return "UNATTRIBUTED", f"{p} does not parse: its lines cannot be mapped to units"
    if not touched:
        return "PEER", "no unit touched (whitespace only)"
    mine = set()
    for (s, _c), h in claims.active.items():
        if s == closer:
            mine |= {FC.split_unit(u) for u in h.units}
    for (s, _c), w in claims.waiting.items():
        if s == closer:
            mine |= {FC.split_unit(u) for u in w.get("want") or []}
    holders = set()
    for t in sorted(touched):
        if (p, t) in mine or (p, None) in mine:
            return "OWN", f"{p}::{t} is the closer's own (held or waited on)"
        if t == FC.IMPORTS:
            return "UNATTRIBUTED", f"{p}: the import block changed (a shared region, never claimed)"
        by = sorted({f"{h.session}/{h.cluster}" for h, n in claims.holdings_on(p)
                     if h.session != closer and n in (t, None)})
        if not by:
            return "UNATTRIBUTED", f"{p}::{t} changed and no session holds it"
        holders.update(by)
    return "PEER", ", ".join(sorted(holders))


def claims_state(repo: Path = REPO):
    from adaptive_apex.governance import fold_claims as FC
    return FC.fold(FC.load(str(repo / FC.LEDGER_REL)))


#: The temp-folder prefix of every `HeadWorktree`; `remove_head_worktree` deletes no other folder.
HEAD_TREE_PREFIX = "handoff_head_"


class HeadWorktree:
    """Addendum 6: a throwaway worktree of HEAD that reaches the LIVE stores
    the way a release does (CL-244): every path but `release.JUNCTIONS` is
    checked out from HEAD, and those folders are junctions onto the live tree.
    Cleanup removes each junction FIRST (the link only) and the worktree only
    once no junction remains; a junction that will not go leaves the worktree
    in place, named in `left`, and is never force-removed over."""

    def __init__(self, repo: Path = REPO, commit: str = "HEAD", link: bool = True):
        # F140 / CL-599: any commit, so the close queue can run a close at its PINNED commit.
        # CL-610: `link=False` checks out EVERY path, data/ and artifacts/ included, and links nothing, so a red
        # can be read once without the layout a release (and a close) reads the live stores through
        self.repo, self.commit, self.path, self.left = Path(repo), commit, None, None
        self.link = link

    def __enter__(self) -> Optional[Path]:
        import tempfile
        from adaptive_apex.governance import release as RL
        self._td = Path(tempfile.mkdtemp(prefix=HEAD_TREE_PREFIX))
        wt = self._td / "wt"
        if git("worktree", "add", "--detach", "--no-checkout", str(wt), self.commit,
               repo=self.repo).returncode != 0:
            return None
        self.path = wt
        git("read-tree", "HEAD", repo=wt)
        keep = [p for p in git("ls-files", repo=wt).stdout.splitlines()
                if not self.link or p.split("/", 1)[0] not in RL.JUNCTIONS]
        # NUL-separated bytes: a text-mode pipe on Windows turns "\n" into "\r\n",
        # and every path but the last would arrive with a stray "\r"
        r = subprocess.run(["git", "checkout-index", "-f", "-z", "--stdin"], cwd=str(wt),
                           input="\0".join(keep).encode("utf-8"), capture_output=True)
        if r.returncode != 0:
            raise RuntimeError("checkout-index failed: "
                               + r.stderr.decode("utf-8", errors="replace")[:300])
        for j in (RL.JUNCTIONS if self.link else ()):
            if (self.repo / j).is_dir():
                RL.make_junction(wt / j, self.repo / j)
        return wt

    def __exit__(self, *exc) -> None:
        self.left = remove_head_worktree(self.repo, self.path, self._td)


def remove_head_worktree(repo: Path, wt: Optional[Path], td: Optional[Path] = None) -> Optional[Path]:
    """`HeadWorktree`'s cleanup, callable from a RECORDED path (F140 / CL-599: the close
    queue's runner may die between a close's start and its end). Each junction goes FIRST
    (the link only); the worktree goes only once none remains. Returns the worktree when a
    junction would not go (left in place, never forced over), else None."""
    import shutil
    from adaptive_apex.governance import release as RL
    repo = Path(repo)
    wt = Path(wt) if wt is not None else None
    td = Path(td) if td is not None else (wt.parent if wt is not None else None)
    if wt is not None:
        for j in RL.JUNCTIONS:
            link = wt / j
            try:
                if RL._is_junction(link):
                    RL.remove_junction(link)
            except Exception:                              # noqa: BLE001
                pass
        if any(RL._is_junction(wt / j) for j in RL.JUNCTIONS):
            return wt                                      # never force over a junction
        git("worktree", "remove", "--force", str(wt), repo=repo)
    git("worktree", "prune", repo=repo)
    if td is not None and td.name.startswith(HEAD_TREE_PREFIX):   # only a folder this class made
        shutil.rmtree(td, ignore_errors=True)
    return None


def _gate_vault():
    """F100 / CL-342 item 2 (addendum 845): a reading AT HEAD reads a SAVED
    vault - a committed copy (`vault_path.committed_copy`), never the working
    copy another session's door writes. None when no vault is on the machine."""
    from adaptive_apex.governance import vault_path as VP
    return VP.gate_environment()


def run_at_head(tests: Sequence[str], repo: Path = REPO) -> Tuple[bool, str, List[str]]:
    """The whole selection in a worktree of HEAD that reaches the live stores,
    over a committed copy of the vault (gate mode)."""
    from adaptive_apex.governance.vault_path import VaultCopyFailed
    with HeadWorktree(repo) as wt:
        if wt is None:
            return False, "a worktree of HEAD could not be made", []
        try:
            with _gate_vault() as env:
                return run_pytest(list(tests), wt, env=env, workers=CLOSE_WORKERS)
        except VaultCopyFailed as exc:
            return False, f"a committed copy of the vault could not be made: {exc}", []


def rerun_at_head(node_ids: Sequence[str], repo: Path = REPO) -> List[str]:
    """CL-325: the node ids that still FAIL in a worktree of HEAD, where no other
    session's uncommitted CODE exists and the live stores are reached as a
    release reaches them (addendum 6) - and, since F100 (addendum 845 item 2),
    over a committed copy of the vault, so no session's uncommitted VAULT row
    can keep a red red or clear it."""
    if not node_ids:
        return []
    from adaptive_apex.governance.vault_path import VaultCopyFailed
    with HeadWorktree(repo) as wt:
        if wt is None:
            return list(node_ids)                   # cannot read HEAD: nothing is cleared
        try:
            with _gate_vault() as env:              # F100 item 2: a saved vault, never a peer's
                _ok, _tail, failed = run_pytest(list(node_ids), wt, env=env)
        except VaultCopyFailed:
            return list(node_ids)                   # no saved vault: nothing is cleared
        if not _ok and not failed:
            return list(node_ids)                   # a run that names nothing clears nothing
        # F155 / CL-648: a red its lane did not run at HEAD is not cleared by
        # that run (a live-state red re-run in a hermetic worktree is deselected)
        unrun = not_run_of(failed)
        return [n for n in node_ids
                if _was_not_run(n, unrun) or any(n == f or f == n.split("::")[0] for f in failed)]


def open_fault_rows(vault: Optional[Path] = None) -> Dict[str, str]:
    """CL id -> the row's text, for every fault-log row with NO disposition.

    *Dated note, 2026-11-30 (F91 / CL-982, session A14):* ~~a row was kept only
    when written `| **CL-` and at `FAULT_LOG_HEADER`'s width~~ - struck. Open
    is read from the id (no disposition), never from the cells, so a row an
    editor re-rendered unpadded (`|**CL-n**|`) or one carrying a bare `|` was
    dropped in silence and its consumers (`_judge_reds`, `tools/promote.py`,
    the fold gates) read it as CLOSED. Every undisposed row is now returned,
    and `misshaped_open_rows` NAMES the ones whose cells cannot be read, as
    CL-788 made `alerts/rulings.misshaped_fault_rows` do."""
    return {cid: line for cid, line, _n in _fault_log_rows(vault, open_only=True)}


#: CL-982: a fault row is any line whose first cell is a bold CL id, padded or
#: not (the same grammar as `alerts/rulings._fault_rows`, CL-788).
_FAULT_ROW_ID = re.compile(r"^\|\s*\*\*(CL-\d+)\*\*")


def _fault_log_rows(vault: Optional[Path], *, open_only: bool) -> List[Tuple[str, str, int]]:
    """(CL id, the row's text, its cell count by `id_registry._cells`) per fault-log row."""
    from adaptive_apex.governance.id_registry import CL_DISPOSITION, _cells
    from adaptive_apex.governance.vault_path import vault_root
    v = Path(vault) if vault else vault_root()
    text = (v / FAULT_LOG_REL).read_text(encoding="utf-8")
    out = []
    for line in text.splitlines():
        m = _FAULT_ROW_ID.match(line)
        if not m:
            continue
        cid = m.group(1)
        if open_only and cid.replace("CL-", "") in CL_DISPOSITION:
            continue
        out.append((cid, line, len(_cells(line))))
    return out


def misshaped_open_rows(vault: Optional[Path] = None) -> List[Tuple[str, str, int]]:
    """F91 / CL-982: every OPEN fault-log row NOT at `FAULT_LOG_HEADER`'s width,
    as (id, text, cell count). Its cells cannot be read (a bare `|` is not
    told from a separator), so it is named for a person - repair it with
    `tools/register_shape.py` - and never guessed at; it is still OPEN."""
    from adaptive_apex.governance.id_registry import FAULT_LOG_HEADER
    return [r for r in _fault_log_rows(vault, open_only=True) if r[2] != len(FAULT_LOG_HEADER)]


#: E0 (R-F91-7's closure): a node id is named only as a whole token, so a
#: prefix, a wildcard, a superstring or a parametrised sibling names nothing.
_ID_CHARS = r"[\w./:\[\]-]"


def names_exactly(nid: str, text: str) -> bool:
    return re.search(rf"(?<!{_ID_CHARS}){re.escape(nid)}(?!{_ID_CHARS})", text) is not None


def _row_home(row: str, state, clusters) -> Tuple[Optional[str], Optional[dict]]:
    """(the row's cluster, the door event that logged it) - the assignments
    ledger first (where the door writes), then the board."""
    r = str(row).replace("CL-", "")
    home, ev = None, None
    for key, hist in (state or {}).items():
        for a in hist:
            for e in a.events:
                if e.get("event") == "row_added" and str(e.get("row", "")).replace("CL-", "") == r:
                    home, ev = key, e
                elif e.get("event") == "handed" and f"CL-{r}" in (e.get("rows") or []) \
                        and "door" in str(e.get("why", "")):
                    home, ev = key, e
    if home is None:
        for key, c in (clusters or {}).items():
            if r in {str(x).replace("CL-", "") for x in getattr(c, "rows", ())}:
                home = key
    moves = [e for hist in (state or {}).values() for a in hist for e in a.events
             if e.get("event") == "row_moved" and str(e.get("row", "")).replace("CL-", "") == r]
    if moves:                                    # CL-388: a recorded move names the home
        home = max(moves, key=lambda e: str(e.get("on", "")))["moved_to"]
    return home, ev


def check_ruled_acts(rows: Sequence[str], *, repo: Path = REPO, ledger: str = "",
                     acts_f=None) -> Tuple[bool, str]:
    """F345 / CL-1576 (addendum 1557 LEFTOVERS): part of check R. The declared held switches on `rows`
    (`ruled_acts.owed_by_rows`, read over `repo` against the `ledger` the close reads) fail R when one is
    UNAPPLIED (its ruling is recorded and the literal still reads held) or MISSING (the literal is gone: the
    registry is stale), the two states on which `tools/ruled_acts.py --cluster` exits 1. Each is named with the
    act it owes. HELD, ON_CONDITION and APPLIED owe nothing at the close.

    Returns (ok, detail); detail is "" when no switch sits on these rows, so R's line is unchanged for the many
    clusters with none. A census that cannot be read is SAID ("ruled acts UNREAD") and does not by itself refuse,
    as with R's other attribution legs (CL-890, CL-961): never read as "no act owed". `acts_f(rows, root,
    ledger_text)` is the seam; by default the module attribute is looked up at call time."""
    try:
        if acts_f is None:
            from adaptive_apex.governance import ruled_acts as _RA
            readings = _RA.owed_by_rows(rows, str(repo), ledger)
        else:
            readings = acts_f(rows, str(repo), ledger)
    except Exception as exc:                                    # noqa: BLE001 - named, never read as none owed
        return True, f"ruled acts UNREAD ({type(exc).__name__}: {exc}); run tools/ruled_acts.py --rows " \
                     + ",".join(rows)
    if not readings:
        return True, ""
    owed = [r for r in readings if r.state in ("UNAPPLIED", "MISSING")]
    lines = [r.line().split("; owner ")[0] for r in (owed or readings)]
    if owed:
        return False, (f"ruled act(s) owed on this hand's rows (CL-1045's census; the act is this hand's, "
                       f"`tools/ruled_acts.py --cluster` exits 1): " + " | ".join(lines))
    return True, f"ruled acts: none owed ({len(readings)} declared switch(es) read)"


def check_rows(c, a, live: set, clusters: Dict[str, object],
               state: Optional[Dict[str, list]] = None, *, copy_notes: Optional[Dict[str, str]] = None,
               copies_unread: str = "", orphans: Optional[List[dict]] = None) -> Tuple[bool, str]:
    """Check R: every row of the cluster (the board's) and of its current
    assignment (`all_rows`, after any `row_moved`) is folded. A failing row is
    named with what the record says of it (CL-388):
      - the board places it in another cluster and no move is recorded (the
        remedy is `move`);
      - a move out is recorded that the board contradicts (two owners
        disagree, R4(a));
      - the board places it HERE while another cluster's current assignment
        holds it and no move here is recorded - the same disagreement read
        from the other end (found by the Monte Carlo: a mistaken board edit
        left the receiving cluster unclosable with nothing said).
    None is a pass.

    F238 / CL-890: `copy_notes` (`register_copy_notes`) names a failing row the register's two copies read
    differently, with both readings, so a stale working-copy cell is no longer indistinguishable from an
    unfolded row; `copies_unread` is said on a pass and on a fail when the committed copy could not be read.

    F74 / CL-961: `orphans` (`fold_clusters.unowned_items` over the SAME live set) are the OPEN register items no
    open clustered row carries. One whose carriers include a row of THIS hand (`a.all_rows`) was left alone by
    this hand's fold, so R fails and names it with the two honest exits: close the item with its evidence, or give
    its residue an open carrier. An orphan only other hands' rows carried is not this close's: CL-771's `--check`
    and the board's nightly name it."""
    board = [str(r).replace("CL-", "") for r in getattr(c, "rows", ())]
    mine = {str(r).replace("CL-", "") for r in a.all_rows}
    rows = board + sorted(mine)
    unfolded = sorted({r for r in rows if r in live}, key=lambda s: int(s) if s.isdigit() else 0)
    unverified = (f" (UNVERIFIED against the committed register: {copies_unread})" if copies_unread else "")
    left = [(o["qid"], sorted(set(o.get("members") or ()) & mine, key=lambda s: int(s) if s.isdigit() else 0))
            for o in (orphans or ())]
    left = [(q, ms) for q, ms in left if ms]
    orphan_note = ("; ".join(f"{q} reads OPEN and its last open carrier(s) {['CL-' + m for m in ms]} were folded "
                             f"by this hand (CL-961): close it with its evidence (its Status cell, citing the "
                             f"build), or give its residue an open carrier (tools/log_fault.py, then CARRIES in "
                             f"tools/fold_clusters.py)" for q, ms in left))
    if not unfolded and not left:
        return True, "every row folded" + unverified
    if not unfolded:
        return False, f"register item(s) left with no open carrier - {orphan_note}" + unverified
    key = getattr(c, "key", None) or a.cluster
    notes = []
    for r in unfolded:
        if r in (copy_notes or {}):
            notes.append(f"{copy_notes[r]}: the register's two copies disagree (R4(a)), so the row is not "
                         f"proven finished - commit the working-copy cell through tools/safe_commit.py, or "
                         f"restore that one row to the committed bytes")
        mv = (getattr(a, "moved_out", None) or {}).get(r)
        elsewhere = sorted(k for k, cc in (clusters or {}).items() if k != key
                           and r in {str(x).replace("CL-", "") for x in getattr(cc, "rows", ())})
        if mv is not None and r in board:
            notes.append(f"CL-{r} moved to {mv.get('moved_to')} in the assignments ledger on "
                         f"{mv.get('on')}, but the board still places it here: the two owners "
                         f"disagree (R4(a)) - correct the board or record the move back")
        elif elsewhere and r not in board:
            notes.append(f"CL-{r} is on the board under {', '.join(elsewhere)} and no move is "
                         f"recorded: py -3.14 tools/assignments.py move {key} --row CL-{r} "
                         f"--to {elsewhere[0]} --by <who> --why <the ruling>")
        elif r in board and r not in mine:
            holders = sorted(k for k, hist in (state or {}).items() if k != key and hist
                             and hist[-1].state != "WITHDRAWN"
                             and r in {str(x).replace("CL-", "") for x in hist[-1].all_rows})
            if holders:
                notes.append(f"CL-{r} is on the board here, but {', '.join(holders)}'s "
                             f"assignment holds it and no move here is recorded: the board and "
                             f"the assignments ledger disagree (R4(a)) - if a ruling moved it, "
                             f"py -3.14 tools/assignments.py move {holders[0]} --row CL-{r} "
                             f"--to {key} --by <who> --why <the ruling>; if not, correct the board")
    return False, (f"open row(s) {['CL-' + r for r in unfolded]}"
                   + (" - " + "; ".join(notes) if notes else "")
                   + (f"; register item(s) left with no open carrier - {orphan_note}" if left else "")
                   + unverified)


def excuse_anchor(nid: str, state) -> Optional[dict]:
    """E4: the FIRST recorded excuse of `nid` on any `closed` verdict:
    {row, cluster (the debt holder), on, excused_cluster}."""
    first = None
    for key, hist in (state or {}).items():
        for a in hist:
            for e in a.events:
                x = ((e.get("verdict") or {}).get("excused") or {}).get(nid) \
                    if e.get("event") == "closed" else None
                if x and (first is None or str(e.get("on")) < first["on"]):
                    first = dict(x, on=str(e.get("on")), excused_cluster=key)
    return first


def debt_of(cluster: str, state) -> List[str]:
    """E5: node ids excused ONTO `cluster` (it is their anchor's holder)."""
    out = set()
    for key, hist in (state or {}).items():
        for a in hist:
            for e in a.events:
                for nid, x in ((e.get("verdict") or {}).get("excused") or {}).items():
                    anc = excuse_anchor(nid, state)
                    if anc and anc.get("cluster") == cluster:
                        out.add(nid)
    return sorted(out)


def judge_excuse(nid: str, row: str, text: str, *, closer: str, closer_session: str,
                 own_rows: Iterable[str], state, clusters) -> Tuple[bool, str]:
    """R-F91-7's closure, E0-E4 (pre-registration addendum 3). (accepted, code)."""
    if not names_exactly(nid, text):
        return False, "NOT_EXACT"
    r = str(row).replace("CL-", "")
    if r in {str(x).replace("CL-", "") for x in own_rows}:
        return False, "OWN_ROW"
    home, ev = _row_home(r, state, clusters)
    if home is None or home == closer:
        return False, "OWN_ROW" if home == closer else "NO_HOLDER"
    holder = AS.current(home, state=state)
    if holder is None or holder.state != "OPEN":
        return False, "NO_HOLDER"
    if holder.session == closer_session:
        return False, "HOLDER_IS_CLOSER"
    logged_by = (ev or {}).get("logged_by")
    tag = "ok"
    if logged_by:
        if logged_by == closer_session:
            return False, "LOGGER_IS_CLOSER"
    elif ev is not None and str(ev.get("on", "")) >= AS.LOGGER_STAMP_FROM:
        return False, "UNSTAMPED"                  # a door event after go-live, no stamp
    else:
        tag = "LEGACY"
    anc = excuse_anchor(nid, state)
    if anc is not None and anc.get("cluster") != home:
        return False, "RE_ROUTED"
    return True, tag


def owned_elsewhere(failed: Iterable[str], own_rows: Iterable[str],
                    open_rows_text: Dict[str, str]) -> Dict[str, str]:
    """R-F91-7 (PROVISIONAL): node id -> the OTHER cluster's OPEN row naming it
    VERBATIM. A file name alone owns nothing; this cluster's own rows never
    excuse its own reds."""
    own = {f"CL-{str(r).replace('CL-', '')}" for r in own_rows}
    out = {}
    for nid in failed:
        for cid, text in open_rows_text.items():
            if cid not in own and nid in text:
                out[nid] = cid
                break
    return out


# ------------------------------------------------------------- selection
#: F139 / CL-625: CL-554's pre-registered rule 3 read "retire the regex" at test-select-4 (9 nightly events,
#: none missed; `research/R-F139-selector-reach.md` §9), and every test the regex added beyond the closure,
#: read by hand on 146 clusters, was a file named in a comment, a docstring or a label. The close selects by
#: the closure alone; False puts the regex back beside it.
REGEX_RETIRED = True
#: CL-625: the nightly's per-cluster look (`closure=False`). "direct" is arm N1 of §9.3, chosen by its
#: pre-registered rule (budget 2,759 against the regex's 2,777, no direct test lost); "regex" reverts.
#: F140 / CL-677: the close also runs every test that SCANS a changed file's folder by glob
#: (`governance/test_scanners.py`), which no import closure reaches; False reverts it in one word.
SCANNER_RULE = True
NIGHTLY_ARMS = ("direct", "regex")
NIGHTLY_ARM = "direct"


def _regex_tests(files: List[str], tdir: Path) -> set:
    """The regex over test text: the selector before CL-554, kept as the fallback when the closure
    cannot be read, and as the arm a mini tests folder (`tests_dir`) is measured with."""
    pats = []
    for f in files:
        f = f.replace("\\", "/")
        pats.append(re.escape(f))
        if f.endswith(".py"):
            dotted = f[:-3].replace("/", ".")
            pats.append(re.escape(dotted) + r"\b")
            # CL-344: the estate's usual spelling, `from <package> import
            # <module>` (alone, in a list, or in a parenthesised block), which
            # the dotted pattern never matched - F91's own tests were outside
            # F91's selection. A sibling name sharing a prefix is not the module.
            if "." in dotted:
                pkg, stem = dotted.rsplit(".", 1)
                pats.append(rf"from\s+{re.escape(pkg)}\s+import\s+(?:\([^)]*?|[^\n]*?)"
                            rf"(?<![\w.]){re.escape(stem)}(?!\w)")
            if f.startswith(("tools/", "scripts/")):
                stem = Path(f).stem
                pats.append(rf"(?:^|\n)\s*(?:import\s+{re.escape(stem)}\b|from\s+{re.escape(stem)}\s+import)")
                pats.append(rf"[\"']{re.escape(stem)}\.py[\"']")
    rx = re.compile("|".join(pats)) if pats else None
    picked = set()
    if rx is not None and tdir.is_dir():
        for p in sorted(tdir.glob("test_*.py")):
            try:
                if rx.search(p.read_text(encoding="utf-8", errors="replace")):
                    picked.add(f"tests/{p.name}")
            except OSError:
                continue
    return picked


def select_tests(files: Iterable[str], extra: Iterable[str] = (),
                 tests_dir: Optional[Path] = None, closure: bool = True) -> List[str]:
    """The tests a cluster's files reach, plus `extra`.

    The close and the builder (`closure=True`): the import closure of
    `governance/test_select.py` (CL-554). Since CL-625 the regex is RETIRED there by
    CL-554's own rule 3 (`REGEX_RETIRED`), and is read only when the closure cannot be.
    The nightly's per-cluster look (`closure=False`, `health/assignment_health.py`) runs
    what it selects for every open cluster each night, so it takes `NIGHTLY_ARM`: the
    tests one step from a file (`test_select.direct`), the size of the regex it replaced.
    A mini `tests_dir` is read by the regex alone, as the gates measure it."""
    tdir = tests_dir or (REPO / "tests")
    files = list(files)
    if tests_dir is None and files and (closure or NIGHTLY_ARM == "direct"):
        try:
            from adaptive_apex.governance import test_select as TS
            idx = TS.index_for(REPO)
            got = set(TS.select(files, index=idx)["tests"]) if closure else set(TS.direct(files, idx))
            if closure and not REGEX_RETIRED:
                got |= _regex_tests(files, tdir)
            if closure and SCANNER_RULE:
                try:                                    # CL-677: the tests that scan a changed file's folder
                    from adaptive_apex.governance import test_scanners as TSC
                    got |= set(TSC.scanners(files, REPO))
                except Exception as exc:                # noqa: BLE001 - the closure's selection stands
                    print(f"  test selection: the folder scanners could not be read ({type(exc).__name__}: "
                          f"{exc}); the closure's selection stands", flush=True)
            return sorted(got | {t for t in extra if t})
        except Exception as exc:                        # noqa: BLE001
            # the regex stands in, and the close says what it lost
            print(f"  test selection: the closure could not be read ({type(exc).__name__}: {exc}); "
                  f"the regex stands in", flush=True)
    return sorted(_regex_tests(files, tdir) | {t for t in extra if t})


# -------------------------------------------------------------- addenda
def addendum_blocks(ledger: str) -> List[Tuple[int, str, str]]:
    """(number, heading date or '', block text) in ledger order."""
    hs = list(_HEADING.finditer(ledger))
    out = []
    for i, m in enumerate(hs):
        end = hs[i + 1].start() if i + 1 < len(hs) else len(ledger)
        d = _DATE.search(m.group(2).strip())
        out.append((int(m.group(1)), d.group(1) if d else "", ledger[m.start():end]))
    return out


_ISO = re.compile(r"(20\d\d-\d\d-\d\d)")


def git_landed(n: int, repo: Path = REPO) -> str:
    """CL-347: the author date of the commit that first ADDED addendum N's
    heading line to the ledger, or '' when no commit has (it is new)."""
    r = subprocess.run(["git", "log", "--reverse", "--format=%ad", "--date=short",
                        "-S", f"## Addendum {n} ", "--", "MILESTONE_LEDGER.md"],
                       cwd=str(repo), capture_output=True, text=True)
    days = [l.strip() for l in r.stdout.splitlines() if l.strip()]
    return days[0] if days else ""


def heading_date(n: int, date: str, text: str, landed_f=None) -> str:
    """CL-347: a block's date for the hand-out window. The heading's own date
    if the shipped pattern read one; else the LATEST ISO date anywhere in the
    heading line ('(Hussain, 2026-09-09)', '(...; 2026-10-20)'); else, given
    `landed_f`, the date its heading was first committed; else '' - in range,
    because a heading no commit has added is new by construction (prod-18's
    objection to dating from neighbours, which would drop it)."""
    if date:
        return date
    found = _ISO.findall(text.split("\n", 1)[0])
    if found:
        return max(found)
    return landed_f(n) if landed_f is not None else ""


def closing_addendum(ledger: str, cluster: str, since: str, landed_f=None
                     ) -> Optional[Tuple[int, str, str]]:
    """The cluster's own newest addendum dated on/after `since` (an undated
    heading is read as in range - named, not guessed).

    The HEADING decides first: the estate names a cluster there as
    "F21 `GOVERNANCE-TOOLING`" or by its full key. Only when no heading names it
    is the newest BODY mention of the full key taken. Without that order another
    cluster's addendum that merely mentions this one stood in for it (found on
    the live ledger, 2026-10-17: F21 was read from F35's addendum 782)."""
    key_rx = re.compile(rf"(?<![A-Za-z0-9-]){re.escape(cluster)}(?![A-Za-z0-9-])")
    by_head = by_body = None
    for n, d, text in addendum_blocks(ledger):
        heads = _heads_cluster(text, cluster)
        if not heads and not key_rx.search(text):
            continue
        # CL-347: dated lazily, only a candidate, so git is asked rarely
        d = heading_date(n, d, text, landed_f)
        if d and d < since:
            continue
        if heads:
            by_head = (n, d, text)
        else:
            by_body = (n, d, text)
    return by_head or by_body


def leftovers_lines(block: str) -> Optional[List[str]]:
    """Every LEFTOVERS item in the block - an addendum and its dated notes may
    each carry a block (776 does), and every one is read. An item is the rest
    of a marker line, or a bullet after it until a blank line followed by a
    non-bullet, or RULINGS:/FILES:. None when the block has no marker.

    *Dated note, 2026-11-30 (F91 / CL-1000, session A14):* ~~stops at
    `FILES:` with a colon only~~ - struck. FIX_DRILL.md step 19 names the seam
    `FILES.` and the ledger holds both spellings, so a last bullet followed
    directly by `FILES. ...` ran on into it and L read its trailing tag as
    gone (addendum 1446). The seams are read through their one owner,
    `ledger_stage.RULINGS_SEAM` and `FILES_SEAM` (`^FILES[.:]`)."""
    from adaptive_apex.governance.ledger_stage import FILES_SEAM, RULINGS_SEAM
    marks = list(_LEFTOVERS.finditer(block))
    if not marks:
        return None
    items: List[str] = []
    for m in marks:
        own: List[str] = []
        head = m.group(1).strip().strip("*").strip()
        if head:
            own.extend(x.strip() for x in re.split(r";\s+(?=\S)", head) if x.strip())
        for line in block[m.end():].splitlines()[1:]:
            s = line.strip()
            if not s:
                if own:
                    break
                continue
            if (RULINGS_SEAM.match(s) or FILES_SEAM.match(s) or s.startswith(("*Dated", "## "))
                    or _LEFTOVERS.match(s)):
                break
            if s.startswith(("- ", "* ")):
                own.append(s[2:].strip())
            elif own:
                own[-1] += " " + s                  # a wrapped bullet
            else:
                break
        items.extend(own)
    return items


def _tagged(item: str) -> bool:
    return bool(_TAG.match(item) or _TRAILING_TAG.search(item))


def _tag_of(item: str) -> str:
    m = _TAG.match(item) or _TRAILING_TAG.search(item)
    return re.sub(r"\s+", " ", m.group(1)).upper() if m else ""


def check_leftovers(block: str, known_cl: Callable[[str], bool], *,
                    active_f: Optional[Callable[[str], Optional[bool]]] = None,
                    ruling_f: Optional[Callable[[str], Optional[bool]]] = None,
                    where_f: Optional[Callable[[str], Sequence[str]]] = None,
                    diff_f: Optional[Callable[[], Optional[set]]] = None) -> Tuple[bool, str]:
    """Check L. Addendum 700's tags, read for SHAPE and, since CL-772 / CL-773
    (F91, register I60 and I61), for what each tag CLAIMS
    (FIX_DRILL.md's 2026-10-13 addition; research/R-CL772-773-leftover-claims.md):

    - every CL id RESOLVES: issued (`known_cl`) and, given `active_f`, not
      struck since (an id `active_f` reads False is dead);
    - a `RULING CL-n` names a row the rulings sitting can SEE: given
      `ruling_f`, a row it reads False (OPEN, with a Needs-a-ruling cell that
      reads NOT_OWED, `ruling_reader`) holds its ask only in a ledger sentence,
      which rule 2 forbids;
    - a `FIXED CL-n` lands in the build's OWN diff (rule 1(a)): given `diff_f`
      (the files the build changed, `build_diff`) and `where_f` (the row's
      Where paths), at least one of the row's files is in that diff.

    A leg whose reader is not given is not applied, so a planted world reads
    only what it plants. A reader answering None (a row it does not know) is
    left to `known_cl`."""
    items = leftovers_lines(block)
    if items is None:
        return False, "the addendum carries no LEFTOVERS block (addendum 700)"
    if not items:
        return False, "the LEFTOVERS block is empty: write 'none' when there is nothing"
    bad = [i for i in items if not _tagged(i)]
    ids = {f"CL-{n}" for i in items for n in _CLID.findall(i)}
    dead = sorted(i for i in ids if not known_cl(i))
    struck = sorted(i for i in ids if i not in dead and active_f is not None
                    and active_f(i) is False)
    unseen, outside, nofile = [], [], []
    diff: Optional[set] = None
    for item in items:
        tag = _tag_of(item)
        kind, _, cl = tag.partition(" ")
        if kind == "RULING" and ruling_f is not None and ruling_f(cl) is False:
            unseen.append(cl)
        if kind == "FIXED" and diff_f is not None and where_f is not None:
            if diff is None:
                diff = set(diff_f() or ())
            paths = {_path_key(p) for p in (where_f(cl) or ())}
            if not paths:
                nofile.append(cl)
            elif not paths & {_path_key(p) for p in diff}:
                outside.append(cl)
    why = []
    if bad:
        why.append(f"{len(bad)} untagged LEFTOVERS line(s): " + " | ".join(b[:60] for b in bad[:3]))
    if dead:
        why.append(f"LEFTOVERS names unissued id(s) {dead}")
    if struck:
        why.append(f"LEFTOVERS names id(s) {struck} that no longer resolve (struck since issue)")
    if unseen:
        why.append("; ".join(f"RULING {c} names an OPEN row whose Needs a ruling cell asks for "
                             f"none, so the sitting cannot see the ask (FIX_DRILL 2026-10-13 rule 2)"
                             for c in sorted(set(unseen))))
    if nofile:
        why.append(", ".join(f"FIXED {c}" for c in sorted(set(nofile)))
                   + ": the row names no file, so the fix cannot be shown inside the build's own diff")
    if outside:
        why.append(", ".join(f"FIXED {c}" for c in sorted(set(outside)))
                   + ": none of the row's files is in the build's own diff (FIX_DRILL 2026-10-13 rule 1(a))")
    return (not why), ("; ".join(why) or f"{len(items)} line(s), each tagged")


def ruling_reader(cell_f: Callable[[str], Optional[str]], open_rows: Iterable
                  ) -> Callable[[str], Optional[bool]]:
    """CL-772: can the rulings sitting see the ask a `RULING CL-n` leftover
    makes? False only for an OPEN row whose Needs-a-ruling cell reads NOT_OWED,
    read by `alerts/rulings.ruling_cell`, the sitting's own reader (CL-641).
    A settled row's ask is moot (True). None for a row `cell_f` does not know.

    Measured on the ledger at eb1510a2 (research/measure_cl772_leftover_tags.py):
    168 RULING tags, 142 on a cell that asks, 25 on a settled row, ONE on an
    open row whose cell reads `no` (CL-676, addendum 1230)."""
    from adaptive_apex.alerts.rulings import NOT_OWED, ruling_cell
    live = {str(r).replace("CL-", "") for r in open_rows}

    def needs(cl: str) -> Optional[bool]:
        cell = cell_f(cl)
        if cell is None:
            return None
        if cl.replace("CL-", "") not in live:
            return True
        return ruling_cell(cell)[0] != NOT_OWED
    return needs


def git_landing(n: int, repo: Path = REPO) -> str:
    """The commit that first ADDED addendum N's heading to the ledger, or ''."""
    r = subprocess.run(["git", "log", "--reverse", "--format=%H", "-S", f"## Addendum {n} ",
                        "--", "MILESTONE_LEDGER.md"], cwd=str(repo), capture_output=True, text=True)
    shas = r.stdout.split()
    return shas[0] if shas else ""


def commit_files(sha: str, repo: Path = REPO) -> set:
    r = git("show", "--name-only", "--format=", sha, repo=repo)
    return {l.strip() for l in r.stdout.splitlines() if l.strip()}


def build_diff(text: str, n: int, *, is_commit_f: Callable[[str], bool],
               landing_f: Callable[[int], str], files_f: Callable[[str], Iterable[str]]) -> set:
    """CL-772: the files the build changed - every commit of this repository
    the addendum cites, and the commit that LANDED it. An addendum usually lands
    in the build's own commit and cannot cite its own sha: measured, 27 of the
    ledger's 33 FIXED tags sit inside the cited commits' diff and 32 once the
    landing commit counts."""
    evidence = set(_EVIDENCE.findall(text))
    shas = [t for t in sorted(set(_HEX.findall(text)) - evidence) if is_commit_f(t)]
    land = landing_f(n)
    if land:
        shas.append(land)
    out: set = set()
    for s in dict.fromkeys(shas):
        out |= set(files_f(s))
    return out


#: A Where cell's backticked paths, the fault door's own form (`fault_intake._PATH`).
#: Copied, not imported: nothing unattended may import the door (HC-39d,
#: tests/test_fault_intake.py), and the nightly reaches this module.
#: tests/test_cl772_leftover_tags.py pins the two patterns equal.
WHERE_PATH = re.compile(r"`([^`]+\.(?:py|jsonl|json|yaml|csv|md))(?!\w)[^`]*`")


def where_paths(where: str) -> List[str]:
    return WHERE_PATH.findall(where or "")


def live_leftover_readers(open_rows: Iterable, index=None) -> dict:
    """known_cl, active_f, ruling_f and where_f over the live fault log: the
    one set the close (`verify`) and the nightly (`assignment_health`) read."""
    from adaptive_apex.governance.id_registry import build_index
    idx = index or build_index()
    rows = {f"CL-{i.local}": i for i in idx.issuances if i.prefix == "CL"}
    return {"known_cl": rows.__contains__,
            "active_f": lambda c: rows[c].is_active if c in rows else None,
            "ruling_f": ruling_reader(lambda c: rows[c].cell("Needs a ruling") if c in rows else None,
                                      open_rows),
            "where_f": lambda c: where_paths(rows[c].cell("Where")) if c in rows else []}


#: a standalone F-number: never the F67 inside R-F67-1
_F_NUMBER = re.compile(r"(?<![A-Za-z0-9-])(F\d+)(?![0-9A-Za-z])")


def _heads_cluster(text: str, cluster: str) -> bool:
    """CL-339 (addendum 11): a heading HEADS `cluster` when it carries the full
    key, or when the cluster's F-number is the FIRST standalone F-number in the
    heading's subject (after the first em dash). A heading names one cluster
    as its subject and may mention others - "so the F91 verifier can read it"
    in F74's 805 is a mention, and the bare-number rule read it as F91's own."""
    first = text.split(chr(10), 1)[0]
    if re.search(rf"(?<![A-Za-z0-9-]){re.escape(cluster)}(?![A-Za-z0-9-])", first):
        return True
    num = re.match(r"(F\d+)-", cluster)
    subject = first.split("\u2014", 1)[1] if "\u2014" in first else first
    m = _F_NUMBER.search(subject)
    return bool(num and m and m.group(1) == num.group(1))


def builder_addendum(ledger: str, cluster: str, record: Optional[dict]
                     ) -> Optional[Tuple[int, str, str]]:
    """Addendum 7: the highest addendum the builder's report names whose
    HEADING names the cluster - never a body mention, never a date window."""
    if not record:
        return None
    named = {int(n) for n in re.findall(r"[Aa]ddendum (\d+)",
                                        " ".join(str(v) for v in (record.get("sections") or {}).values()))}
    hits = [b for b in addendum_blocks(ledger) if b[0] in named and _heads_cluster(b[2], cluster)]
    return max(hits, key=lambda b: b[0]) if hits else None


def check_addendum(block: Optional[Tuple[int, str, str]], *, is_commit_f, is_ancestor_f,
                   is_proof_f=None) -> Tuple[bool, str]:
    if block is None:
        return False, "no addendum at HEAD names the cluster on or after the hand-out"
    n, _d, text = block
    # F231 / CL-1033: struck text is retracted. The stager admits a correction only as a strike that keeps its
    # words, so a reader that counted struck tokens could never be cured of a wrong one (a live-lane snapshot id
    # in addendum 1506). Read with the citation gate's own reading of a strike (`citation_check.live_text`).
    from adaptive_apex.governance.citation_check import live_text
    text = live_text(text)
    # CL-167 requires an addendum citing a dedup or evidence store to carry
    # `evidence@<commit>` - a commit on the evidence/live-stores branch, never
    # an ancestor of HEAD by design. Read by its own form, it is not a cited
    # code commit (found by prod-e0 on addendum 777, 2026-10-17).
    evidence = set(_EVIDENCE.findall(text))
    toks = sorted(set(_HEX.findall(text)) - evidence)
    commits = [t for t in toks if is_commit_f(t)]
    if not commits:
        return False, f"addendum {n} cites no commit of this repository"
    off = [t for t in commits if not is_ancestor_f(t)]
    # CL-420: a self-declared proof commit off HEAD is evidence, not a lost
    # landing; it never stands in for one, so a landed commit is still owed.
    # CL-431: it counts only PINNED - an unpinned proof is named while it still
    # exists to be pinned, because once git gc prunes it the citation silently
    # reads as no commit at all. A bool reading (a stub) means PINNED or not.
    def _verdict(t):
        v = is_proof_f(t) if is_proof_f is not None else False
        return ("PINNED" if v else "NOT_DECLARED") if isinstance(v, bool) else v
    verdicts = {t: _verdict(t) for t in off}
    proofs = [t for t in off if verdicts[t] == "PINNED"]
    unpinned = [t for t in off if verdicts[t] == "UNPINNED"]
    stray = [t for t in off if verdicts[t] not in ("PINNED", "UNPINNED")]
    if stray:
        return False, f"addendum {n} cites {stray} not in HEAD's history"
    if unpinned:
        return False, (f"addendum {n} cites proof commit(s) {unpinned} not pinned under "
                       f"refs/proofs/ - run tools/pin_proof.py on each before git gc prunes it")
    landed = len(commits) - len(proofs)
    if not landed:
        return False, f"addendum {n} cites only proof commits {proofs}, none in HEAD's history"
    return True, (f"addendum {n}, {landed} cited commit(s) at HEAD"
                  + (f", {len(proofs)} proof commit(s) off HEAD by design" if proofs else ""))


def newest_handoff(records: Iterable[dict], cluster: str, session: str, since: str) -> Optional[dict]:
    """The hand-off record the close reads: `session`'s NEWEST five-section record for `cluster` on or after
    `since`, or None: what check H reads. F272 / CL-1438: NOT what check A's PROVISIONALS read; the reports of one
    hand add to each other, so check A reads every record no later record corrects (`AS.uncorrected_handoffs`)."""
    ok = [r for r in records if r.get("cluster") == cluster and r.get("session") == session
          and str(r.get("on", "")) >= since
          and all(str((r.get("sections") or {}).get(s, "")).strip() for s in AS.SECTIONS)]
    return ok[-1] if ok else None


def check_handoff(records: Iterable[dict], cluster: str, session: str, since: str
                  ) -> Tuple[bool, str, List[str]]:
    r = newest_handoff(records, cluster, session, since)
    if r is None:
        return False, (f"no five-section hand-off record from {session} for {cluster} "
                       f"on or after {since}"), []
    return True, f"report received {r['on']}", list(r.get("tests") or [])


def _note_text(repo: Path, note: str) -> Optional[str]:
    """F272 / CL-1043: a research note's text as committed at `repo`'s HEAD, None when HEAD has none (an
    uncommitted note is not on the record the close reads)."""
    r = git("show", f"HEAD:{note}", repo=repo)
    return r.stdout if r.returncode == 0 else None


def _note_ready(repo: Path, note: str) -> Tuple[bool, List[str]]:
    """F272 / CL-1043: the ask-readiness verdict on `note` at `repo`'s HEAD; unreadable reads NOT READY."""
    from adaptive_apex.governance import provisional_build as PB
    return PB.readiness_of(str(repo))(note)


def _claim_provisional_notes(cluster: str, session: str, since: str, repo: Path) -> List[str]:
    """F272 / CL-1043: the notes `session`'s PROVISIONAL claims on `cluster`, made on or after `since`, were
    admitted on (the live claims ledger, `fold_claims`). Raises when the ledger cannot be read: the caller says so."""
    from adaptive_apex.governance import fold_claims as FCL
    from adaptive_apex.governance import live_root as LR
    rows = FCL.load(os.path.join(str(LR.live_root(str(repo))), FCL.LEDGER_REL))
    out: List[str] = []
    for r in rows:
        p = r.get("provisional") or {}
        if (r.get("cluster") == cluster and r.get("session") == session and str(r.get("on", "")) >= since
                and isinstance(p, dict)):
            out.extend(str(n) for n in (p.get("notes") or []))
    return list(dict.fromkeys(out))


def provisional_readiness(block: Optional[Tuple[int, str, str]], records: Iterable[dict], cluster: str,
                          session: str, since: str, *, repo: Path = REPO) -> Optional[Tuple[bool, str]]:
    """F272 / CL-1043: does every self-resolved reading this build declares rest on a READY four-step note, read
    NOW, at the close's HEAD? None when nothing is owed: no addendum, or no id declared and no provisional claim.
    The ids are read from the addendum's RULINGS paragraphs and the hand-off's PROVISIONALS
    (`self_resolved_ids`); the notes from both texts and from the session's PROVISIONAL claim rows, so a note
    READY at the claim is read again here (CL-914). Fails closed: an unreadable claims ledger fails. `verify`
    asks it of an OPEN hand only (the pre-check and the close, the act it guards); a CLOSED hand's re-verify
    does not re-apply it, so no close made before it existed is reopened by it."""
    from adaptive_apex.governance import ask_readiness as AR
    from adaptive_apex.governance import provisional_build as PB
    from adaptive_apex.governance.citation_check import live_text
    if block is None:
        return None
    n, _date, text = block
    text = live_text(text)
    records = list(records)
    mine = [r for r in records if r.get("cluster") == cluster and r.get("session") == session
            and str(r.get("on", "")) >= since]
    secs = [(r.get("sections") or {}) for r in mine]
    # F272 / CL-1438: the ids are declared by every record of the hand that no later record CORRECTS by name
    # (`AS.uncorrected_handoffs`). The reports of one hand add to each other (one per landing), so the union stands
    # and a later "none" retracts nothing; a record filed with `corrects` takes the one it names out. Notes are read
    # from every record: each is re-read READY at HEAD, so an older citation admits nothing undeclared.
    standing = [r for r in AS.uncorrected_handoffs(records) if r.get("cluster") == cluster
                and r.get("session") == session and str(r.get("on", "")) >= since]
    prov = " ".join(str((r.get("sections") or {}).get("provisionals") or "") for r in standing)
    # F272 / CL-1051: an id the ledger at HEAD records as HIS ruling (ratified later) is not self-resolved;
    # an unreadable ledger gives no ids, so every declared id is still owed its note (fails closed)
    ids = PB.self_resolved_ids(text, prov, his=PB.his_ruled_ids(ledger_at_head(repo)))
    notes = AR.cited_notes(text, *[" ".join(str(v) for v in s.values()) for s in secs])
    try:
        claimed = _claim_provisional_notes(cluster, session, since, repo)
    except Exception as exc:                                    # noqa: BLE001 - said, and it fails closed
        return False, (f"the provisional claims could not be read ({type(exc).__name__}: {exc}), so whether "
                       "each four-step note still reads READY is unknown (F272 / CL-1043)")
    if not ids and not claimed:
        return None
    ok, bad = PB.readiness_owed(ids, notes, claimed, text_of=lambda p: _note_text(repo, p),
                                ready=lambda p: _note_ready(repo, p))
    if ok:
        return True, (f"{len(ids)} self-resolved reading(s) and {len(claimed)} provisional claim note(s), "
                      "each on a note READY now")
    return False, (f"addendum {n} rests on self-resolved readings whose four steps are not shown READY now "
                   "(F272 / CL-1043): " + "; ".join(bad))


def _files_line_tests(block: Optional[Tuple[int, str, str]]) -> List[str]:
    """The test files the addendum's FILES line names. *Dated note, 2026-11-30
    (F91 / CL-1000):* ~~`^FILES:` only~~ - struck: the seam is read through its
    one owner, `ledger_stage.FILES_SEAM`, so a `FILES.` line (185 addenda
    measured naming tests on one) reaches the close's selection too."""
    if block is None:
        return []
    from adaptive_apex.governance.ledger_stage import FILES_SEAM
    m = re.search(FILES_SEAM.pattern + r"(.*)$", block[2], re.M | re.I)
    return sorted(set(_TESTREF.findall(m.group(1)))) if m else []


def _deleted_at(path: str, repo: Path = REPO) -> Optional[str]:
    """The commit in HEAD's history that deleted `path`, or None when git never recorded a deletion."""
    p = git("log", "-1", "--format=%H", "--diff-filter=D", "HEAD", "--", path, repo=repo)
    sha = (p.stdout or "").strip() if p.returncode == 0 else ""
    return sha or None


def retired_tests(sel, *, repo: Path = REPO, exists_f=None, deleted_f=None) -> Tuple[List[str], Dict[str, str]]:
    """F38 / CL-1052: split T's selection into (kept, {retired file: the commit that deleted it}).

    A selected test file that is absent from disk and whose deletion git records in HEAD's history is RETIRED:
    a true name (addendum 1237's FILES line names `tests/test_cl135_dial_seed.py` "(deleted)", retired on purpose
    by f9f3313c), not a wrong one, and pytest cannot run it. It leaves the selection and T names it. A name git
    never knew is KEPT, so `_tests_static` still fails it as a wrong name. Only an absent file costs a git call."""
    exists = exists_f or (lambda t: (repo / t).exists())
    deleted = deleted_f or (lambda t: _deleted_at(t, repo))
    kept, retired = [], {}
    for t in sel:
        sha = None if exists(t) else deleted(t)
        if sha:
            retired[t] = sha
        else:
            kept.append(t)
    return kept, retired


def _judge_reds(failed, c, a, *, open_rows_f, state, clusters):
    """R-F91-7 (RATIFIED, E0-E6): each red is excused only by an OPEN fault row
    that passes `judge_excuse`; returns (excused, refused, unowned)."""
    own = list(getattr(c, "rows", ())) + a.all_rows
    rows_text = (open_rows_f or open_fault_rows)()
    excused, refused = {}, {}
    for nid in failed:
        reasons = []
        for cid, text in rows_text.items():
            if nid.split("::")[0] not in text:
                continue                         # the row does not even name the file
            ok_, code = judge_excuse(nid, cid, text, closer=c.key if hasattr(c, "key") else a.cluster,
                                     closer_session=a.session, own_rows=own, state=state,
                                     clusters=clusters)
            if ok_:
                home, _ev = _row_home(cid, state, clusters)
                excused[nid] = {"row": cid, "cluster": home, "tag": code}
                break
            reasons.append(f"{cid} {code}")
        if nid not in excused and reasons:
            refused[nid] = reasons
    return excused, refused, [f for f in failed if f not in excused]


#: CL-337 (addendum 9): where each red T met was read red, in words; the
#: verdict carries the code per node id in `reds`, and no list of reds is cut
READING_WORDS = {
    "HEAD_AND_LIVE": "red at HEAD and in the live tree",
    "LIVE_ONLY": "red only in the live tree, green at HEAD",
    "HEAD_WORKTREE": "read only in a worktree of HEAD",
    "LIVE_NOT_RERUN": "red in the live tree, not re-run at HEAD",
    # F347 / CL-1463 (R-CL1463-1 RULED W3, addendum 1905): a red NAMED, never blocking, with when it began
    "OLDER_THAN_FOLD": "red at the fold's base with the same failure: older than the fold, named, not blocking",
    "AFTER_SUBMIT": "green at the submitted head: arrived after the submit, named, not blocking",
}


def _three_point(unowned, why_red, three_point_f, reds_out, named_out, repo):
    """F347 / CL-1463, W3 (`t_three_point`): the unowned reds that still BLOCK, after each is read at the fold's
    base and at the submitted head; the named ones go to `reds_out` (their reading) and `named_out`. Without a
    `three_point_f` (no submitted head: a close off the queue, or a planted run) every unowned red blocks, as
    before. Returns (blocking, {node: why it blocks})."""
    if three_point_f is None or not unowned:
        return list(unowned), {}
    from adaptive_apex.governance import t_three_point as TP
    reasons = {n: TP.normalise(why_red.get(n, ""), [str(repo)]) for n in unowned}
    v = three_point_f(list(unowned), reasons)
    for n, d in v.named.items():
        reds_out[n] = d["reading"]
        named_out[n] = d
    return list(v.blocking), dict(v.why)


def default_three_point(repo: Path, *, handed_on: str, submitted_at: Optional[str],
                        submitted_t: Optional[str], vault=None, probe=None):
    """The close's W3 reader: `(unowned, reasons) -> t_three_point.Verdict`, probing each red in a clean UNLINKED
    worktree at the fold's base and at the submitted head (`red_cause_probe.three_points`, `reason_probe`). The
    points are read only when a red needs them; a point that cannot be read fails closed in `judge`."""
    from adaptive_apex.governance import red_cause_probe as RCP
    from adaptive_apex.governance import t_three_point as TP

    def judge(unowned, reasons):
        pts = RCP.three_points(repo, handed_on=handed_on, submitted_at=submitted_at, submitted_t=submitted_t,
                               vault=vault)
        if vault is None:
            from adaptive_apex.governance import vault_path as VP
            vroot = VP.vault_root()
        else:
            vroot = vault
        run = probe or RCP.reason_probe(repo, vroot)
        base, sub = pts["base"], pts["submit"]
        for w in pts["why"]:
            print(f"  T three points: {w}", flush=True)
        return TP.judge(unowned, reasons=reasons,
                        at_base=(lambda n: run(n, base[0], base[1])) if base else None,
                        at_submit=(lambda n: run(n, sub[0], sub[1])) if sub else None)
    return judge


def _named_note(named_out) -> str:
    if not named_out:
        return ""
    return ("; named, not blocking (R-CL1463-1, W3): "
            + "; ".join(f"{n} [{d['reading']}: {d['detail']}]" for n, d in named_out.items()))


def _named_reds(ids, reds, reasons=None) -> str:
    """Each red with its reading and, F140 / CL-617, pytest's reason when the
    run kept one (cut at REASON_CHARS, the cut said)."""
    reasons = reasons or {}

    def why(n):
        w = reasons.get(n)
        if not w:
            return ""
        return " - " + (w if len(w) <= REASON_CHARS else w[: REASON_CHARS - 3] + "...")
    return "; ".join(f"{n} [{READING_WORDS[reds[n]]}]{why(n)}" for n in ids)


def _tests_static(files, sel, a, *, repo, at_head_f=None, exists_f=None, claims_f=None, head_text_f=None,
                  work_text_f=None, with_head_blobs: bool = True):
    """T's half that runs no test, moved verbatim out of `_check_tests` (F140 / CL-592 (f)) so the queue's
    submit can refuse on it: ((False, why) or None, {peer-held cluster file: why}). In the record of
    2026-11-06..09, two of five NOT CLOSED closes failed on exactly this, after hours of gates."""
    exists = exists_f or (lambda t: (repo / t).exists())
    missing = [t for t in sel if not exists(t)]
    if missing:
        return (False, (f"declared test file(s) that do not exist: {missing[:4]} - a wrong "
                        f"name is named, never read as 'no tests ran'")), {}
    same, differ = (at_head_f or (lambda fs: files_at_head(fs, repo)))(list(files))
    peer_files = {}
    if not same:
        # addendum 5: a cluster file another session's HELD lines alone make
        # differ is read at HEAD and named; the closer's own, or unproven, fail
        claims = (claims_f or (lambda: claims_state(repo)))()
        head_text = head_text_f or (lambda f: git("show", f"HEAD:{f}", repo=repo).stdout)
        work_text = work_text_f or (lambda f: (repo / f).read_text(encoding="utf-8"))
        bad = []
        for f in differ:
            try:
                kind, why = attribute_diff(f, head_text(f), work_text(f), claims, a.session)
            except (OSError, UnicodeDecodeError) as exc:
                kind, why = "UNATTRIBUTED", f"{f} could not be read ({type(exc).__name__})"
            if kind == "PEER":
                peer_files[f] = why
            else:
                bad.append(f"{f} ({kind}: {why})")
        if bad:
            return (False, f"not a reading at HEAD: cluster file(s) differ from HEAD - "
                           f"{'; '.join(bad[:3])}"), peer_files
    if with_head_blobs and not peer_files:
        _same, test_differ = (at_head_f or (lambda fs: files_at_head(fs, repo)))(list(sel))
        for tf in test_differ:
            if git("show", f"HEAD:{tf}", repo=repo).returncode != 0:
                return (False, f"{tf} is not at HEAD at all (untracked or new)"), peer_files
    return None, peer_files


@contextlib.contextmanager
def _phase(phase_f, name: str):
    """F237 / CL-891: tell the caller a phase of the close started and, if it returns, finished. The caller
    reads the clock (S8: nothing here does). A phase that RAISES is left started and unfinished, which is
    what happened; `close_phases.read` keeps that reading apart from a finished one."""
    if phase_f is not None:
        phase_f(f"{name} started")
    yield
    if phase_f is not None:
        phase_f(f"{name} finished")


def _check_tests(files, sel, c, a, *, repo, at_head_f, tests_f, exists_f, open_rows_f,
                 head_rerun_f=None, claims_f=None, head_text_f=None, work_text_f=None,
                 head_run_f=None, state=None, clusters=None, excused_out=None,
                 reds_out=None, phase_f=None, three_point_f=None, named_out=None) -> Tuple[bool, str]:
    excused_out = excused_out if excused_out is not None else {}
    reds_out = reds_out if reds_out is not None else {}
    named_out = named_out if named_out is not None else {}
    failed_static, peer_files = _tests_static(files, sel, a, repo=repo, at_head_f=at_head_f, exists_f=exists_f,
                                              claims_f=claims_f, head_text_f=head_text_f,
                                              work_text_f=work_text_f, with_head_blobs=tests_f is None)
    if failed_static is not None:
        return failed_static
    if peer_files:
        # the live tree carries a peer's lines in this cluster's own files: they
        # could hide a red as well as cause one, so the reading IS at HEAD
        ok, tail, failed = (head_run_f or (lambda ts: run_at_head(ts, repo)))(list(sel))
        named = "; ".join(f"{f} (held by {w})" for f, w in peer_files.items())
        note = f"; read in a worktree of HEAD - cluster file(s) differ only by peers' held lines: {named}"
        if ok:
            return True, f"{len(sel)} file(s): {tail}{note}"
        if not failed:
            return False, f"{len(sel)} file(s): {tail}{note}"
        reds_out.update({n: "HEAD_WORKTREE" for n in failed})
        why_red = red_reasons(failed)                         # F140 / CL-617
        excused, refused, unowned = _judge_reds(failed, c, a, open_rows_f=open_rows_f,
                                                state=state, clusters=clusters)
        excused_out.update(excused)
        with _phase(phase_f, "T three points"):                 # F347 / CL-1463, W3
            unowned, tp_why = _three_point(unowned, why_red, three_point_f, reds_out, named_out, repo)
        note += _named_note(named_out)
        if unowned:
            why = "; ".join(f"{n}: " + ", ".join(refused[n]) for n in unowned if n in refused)
            return False, (f"{len(unowned)} failing test(s) at HEAD: "
                           f"{_named_reds(unowned, reds_out, why_red)}{note}"
                           + (f"; excuse REFUSED - {why}" if why else "")
                           + (f"; three points: {'; '.join(f'{n}: {w}' for n, w in tp_why.items())}"
                              if tp_why else ""))
        if not excused:
            return True, f"{len(sel)} file(s) pass at HEAD but for named red(s){note}"
        return True, (f"{len(sel)} file(s) pass at HEAD but for {len(excused)} red(s) another "
                      f"OPEN fault owns (R-F91-7): "
                      + "; ".join(f"{n} [{READING_WORDS[reds_out[n]]}] -> {x['row']} "
                                  f"({x['cluster']}, {x['tag']})"
                                  for n, x in excused.items()) + note)
    _same, test_differ = (at_head_f or (lambda fs: files_at_head(fs, repo)))(list(sel))
    run, rename, made = list(sel), {}, []
    try:
        if test_differ and tests_f is None:
            for tf in test_differ:
                blob = git("show", f"HEAD:{tf}", repo=repo)
                if blob.returncode != 0:
                    return False, f"{tf} is not at HEAD at all (untracked or new)"
                tmp = _own_head_copy(repo, tf, blob.stdout)
                made.append(repo / tmp)
                rename[tmp.as_posix()] = tf
                run[run.index(tf)] = tmp.as_posix()
        res = (tests_f or (lambda ts: run_pytest(ts, repo, rename, workers=CLOSE_WORKERS)))(run)
    finally:
        for m in made:
            try:
                m.unlink()
            except OSError:
                pass
    ok, tail = res[0], res[1]
    failed = list(res[2]) if len(res) > 2 else []
    why_red = red_reasons(res[2]) if len(res) > 2 else {}     # F140 / CL-617: kept before any filter
    note = (f"; read at HEAD's version: {test_differ[:3]}" if test_differ else "")
    if ok:
        return True, f"{len(sel)} file(s): {tail}{note}"
    if not failed:
        return False, f"{len(sel)} file(s): {tail}{note}"
    # CL-325: a red the live tree's OTHER uncommitted lines cause is not this
    # cluster's - re-run exactly the reds at HEAD and keep only those still red
    if head_rerun_f is not None or tests_f is None:
        with _phase(phase_f, "T rerun at head"):                # CL-891: a second run, in its own worktree
            at_head = (head_rerun_f or (lambda ns: rerun_at_head(ns, repo)))(failed)
        live_only = [f for f in failed if f not in at_head]
        failed = [f for f in failed if f in at_head]
        reds_out.update({n: "LIVE_ONLY" for n in live_only})
        reds_out.update({n: "HEAD_AND_LIVE" for n in failed})
        if live_only:
            note += (f"; red only in the live tree (green at HEAD, another session's "
                     f"uncommitted lines): {live_only}")
        if not failed:
            return True, f"{len(sel)} file(s): green at HEAD{note}"
    else:
        reds_out.update({n: "LIVE_NOT_RERUN" for n in failed})
    excused, refused, unowned = _judge_reds(failed, c, a, open_rows_f=open_rows_f,
                                            state=state, clusters=clusters)
    excused_out.update(excused)
    with _phase(phase_f, "T three points"):                     # F347 / CL-1463, W3
        unowned, tp_why = _three_point(unowned, why_red, three_point_f, reds_out, named_out, repo)
    note += _named_note(named_out)
    if unowned:
        why = "; ".join(f"{n}: " + ", ".join(refused[n]) for n in unowned if n in refused)
        return False, (f"{len(unowned)} failing test(s) of this cluster's selection: "
                       f"{_named_reds(unowned, reds_out, why_red)}{note}"
                       + (f"; excuse REFUSED - {why}" if why else "")
                       + (f"; three points: {'; '.join(f'{n}: {w}' for n, w in tp_why.items())}"
                          if tp_why else ""))
    if not excused:
        return True, f"{len(sel)} file(s) pass but for named red(s){note}"
    return True, (f"{len(sel)} file(s) pass but for {len(excused)} red(s) another OPEN fault "
                  f"owns (R-F91-7): "
                  + "; ".join(f"{n} [{READING_WORDS[reds_out[n]]}] -> {x['row']} "
                              f"({x['cluster']}, {x['tag']})"
                              for n, x in excused.items()) + note)


# ------------------------------------------------ G: the fold's gates (CL-421)
#: F118 / CL-421, RULED by Hussain (ledger addendum 937): the fold's close
#: reruns `release_gates.select`'s selection for the fold's changed paths on the
#: fold's commit and on its base. RED on both is NAMED with its fault id and
#: never blocks; RED on the fold and GREEN on the base blocks the close as the
#: fold's own regression. Run at `--close` only: the nightly and `--closed`
#: call `verify` for every cluster, and G reads None there (not run, not a pass).
#: `research/R-CL421-fold-close-gates.md` carries the design and its break test.
_SESSION_TRAILER = "Commit-Session"


def fold_commits(session: str, since: str, repo: Path = REPO) -> List[str]:
    """The fold's own commits, newest first: every commit since the hand whose
    `Commit-Session` trailer names the session (the commit route stamps it)."""
    out = git("log", f"--since={since} 00:00", "--first-parent",
              f"--format=%H%x00%(trailers:key={_SESSION_TRAILER},valueonly)", "HEAD",
              repo=repo).stdout
    keep = []
    for line in out.split("\n"):
        if "\x00" in line:
            sha, who = line.split("\x00", 1)
            if who.strip() == session:
                keep.append(sha.strip())
    return keep


def fold_range(session: str, since: str, repo: Path = REPO) -> dict:
    """{commits, changed, base, head}: the union of the fold's changed paths, the
    first parent of its oldest commit, and HEAD."""
    commits = fold_commits(session, since, repo)
    changed: set = set()
    for c in commits:
        changed |= set(git("show", "--name-only", "--format=", c, repo=repo).stdout.split())
    base = (git("rev-parse", f"{commits[-1]}^", repo=repo).stdout.strip()
            if commits else None)
    return {"commits": commits, "changed": sorted(changed), "base": base,
            "head": head_commit(repo)}


def own_commits(cluster: str, rows: Iterable[str], files: Iterable[str], commits: Sequence[dict],
                others: Sequence[dict]) -> Tuple[List[str], List[dict]]:
    """F140 / CL-573: which of a session's commits since the hand are THIS cluster's. Pure.

    `fold_range` takes every commit the session made since the hand, so a session
    holding several clusters reran the other clusters' gates in each close: on
    2026-11-06, F91 selected 164 gates against 47 for its own commits, F109 285
    against 2. A commit is set aside only on POSITIVE evidence that another close
    answers for it: it names another cluster of this session whose close has not
    yet happened or happened on or after that commit, and it does not name this
    cluster or its rows, or touch its files. Anything else stays, so a commit naming
    nothing, or naming a cluster nobody's close will read, is never lost.

    `commits`: {"sha", "message", "paths", "day"}; `others`: {"cluster", "rows", "closed_on"}."""
    own_rows, own_files = set(rows), set(files)
    mine = cluster.split("-")[0]
    keep: List[str] = []
    aside: List[dict] = []
    for c in commits:
        named = set(_F_NUMBER.findall(c["message"]))
        faults = set(_CLID_FULL.findall(c["message"]))
        cover = None
        if mine not in named and not (faults & own_rows) and not (set(c["paths"]) & own_files):
            for o in others:
                closes_later = o.get("closed_on") is None or str(o["closed_on"]) >= str(c["day"])
                if closes_later and (o["cluster"].split("-")[0] in named or faults & set(o.get("rows") or ())):
                    cover = o["cluster"]
                    break
        if cover:
            aside.append({"commit": c["sha"], "covered_by": cover})
        else:
            keep.append(c["sha"])
    return keep, aside


def _commit_facts(sha: str, repo: Path) -> dict:
    return {"sha": sha, "message": git("log", "-1", "--format=%B", sha, repo=repo).stdout,
            "paths": git("show", "--name-only", "--format=", sha, repo=repo).stdout.split(),
            "day": git("log", "-1", "--format=%cs", sha, repo=repo).stdout.strip()}


def close_range(a, *, repo: Path = REPO, at: Optional[str] = None, state=None, clusters=None) -> dict:
    """The range check G reads: this cluster's own commits (`own_commits`), and the
    head PINNED to `at` when the close queue fixed one, so a close resumed after a
    kill finds its gates' records under the same commit however far HEAD has moved.
    A pin older than the fold's newest commit, or off this line, is ignored and said so:
    the newest head is the safe reading. A close-only hand, and a narrowing that would
    leave nothing, read the session's whole range as before."""
    rng = fold_range(a.session, a.handed_on, repo)
    if rng["commits"] and not getattr(a, "close_only", False):
        state = state if state is not None else AS.load()
        clusters = clusters if clusters is not None else cluster_table()
        cc = clusters.get(a.cluster)
        others = []
        for key, hist in state.items():
            x = hist[-1]
            if key != a.cluster and x.session == a.session and x.state in ("OPEN", "CLOSED"):
                others.append({"cluster": key, "rows": list(x.rows) + list(x.added),
                               "closed_on": x.closed_on if x.state == "CLOSED" else None})
        facts = [_commit_facts(c, repo) for c in rng["commits"]]
        keep, aside = own_commits(a.cluster, list(a.rows) + list(a.added),
                                  getattr(cc, "files", ()) or (), facts, others)
        if keep and aside:
            changed: set = set()
            for f in facts:
                if f["sha"] in keep:
                    changed |= set(f["paths"])
            rng.update(commits=keep, changed=sorted(changed), set_aside=aside,
                       base=git("rev-parse", f"{keep[-1]}^", repo=repo).stdout.strip())
    if at:
        on_line = is_commit(at, repo) and is_ancestor(at, repo)
        covers = on_line and all(
            git("merge-base", "--is-ancestor", c, at, repo=repo).returncode == 0 for c in rng["commits"])
        if covers:
            rng["head"] = at
            rng["pinned"] = at
        else:
            rng["pin_ignored"] = f"{at[:10]} is not on this line, or the fold has a commit after it"
    return rng


def _owning_fault(gate: str, rows: Dict[str, str]) -> Optional[str]:
    stem = Path(gate).stem
    hits = sorted(cid for cid, text in rows.items() if stem in text)
    return ", ".join(hits) if hits else None


#: CL-444 (RULED by Hussain, "yes", option (A), ledger addendum 979): a gate RED
#: under a RATIFIED ruling is NAMED at the close by that ruling's id and does not
#: block. gate -> (ruling id, the date the entry was declared). An entry needs a
#: ruling id the COMMITTED ledger records RULED or RATIFIED by Hussain
#: (`adopt_authority.ruled_index`, the reader the adopt route trusts): a
#: self-resolved provisional or no ruling still blocks, and the suite refuses an
#: entry whose id does not resolve. An entry is removed when its gate is GREEN
#: again; the close names one whose gate passes as STALE. F75's
#: mc_cl245_weekly_cadence is NOT here: R-CL245-1 is a self-resolved provisional
#: (addendum 974), admitted only by the id of a ratifying addendum.
#: *(Dated note, 2026-10-30, F118 / CL-474, RULED as R-CL474-1 in addendum 1010,
#: session prod-07: the entries now live in ONE list, `accepted_reds.ACCEPTED`,
#: which the release gate reads too, each with the clauses its ruling accepts;
#: this name is that list's (ruling id, declared date) view, and the close
#: accepts a listed gate's RED only when `accepted_reds.judge` accepts its
#: clauses. The three entries and the cl415 removal note moved there unchanged.)*
ACCEPTED_REDS: Dict[str, Tuple[str, str]] = {g: (e.ruling, e.declared) for g, e in AR.ACCEPTED.items()}


def accepted_reds(ledger_text: str, accepted: Optional[Dict[str, Tuple[str, str]]] = None
                  ) -> Dict[str, Tuple[str, Optional[int]]]:
    """gate -> (ruling id, the addendum recording it RULED or RATIFIED by
    Hussain), or (ruling id, None) where the committed ledger records no such
    ruling."""
    from adaptive_apex.governance import adopt_authority as AA
    _, by_id, _ = AA.ruled_index(ledger_text or "")
    out: Dict[str, Tuple[str, Optional[int]]] = {}
    for g, (rid, _on) in (ACCEPTED_REDS if accepted is None else accepted).items():
        r = by_id.get(rid)
        out[g] = (rid, r.addendum if r is not None else None)
    return out


#: CL-450: what of one gate's run the close keeps — enough to say which limit a
#: TIMEOUT ran out and why a gate failed, after the process is gone.
RUN_KEYS = ("verdict", "budget_s", "seconds", "rc", "why")
RUN_TAIL_CHARS = 600


def _run_record(r: Optional[dict]) -> Optional[dict]:
    if r is None:
        return None
    out = {k: r[k] for k in RUN_KEYS if k in r}
    if r.get("tail"):
        out["tail"] = str(r["tail"])[-RUN_TAIL_CHARS:]
    return out


def _run_note(h: Optional[dict], b: Optional[dict]) -> str:
    """` [head: budget 8670 s, ran 8670.6 s, rc None; base: ...]`, from the
    runs' own dicts; empty when neither side carries a budget."""
    def one(r):
        if not r or "budget_s" not in r:
            return None
        return f"budget {r['budget_s']} s, ran {r.get('seconds')} s, rc {r.get('rc')}"
    parts = [f"{side}: {t}" for side, t in (("head", one(h)), ("base", one(b))) if t]
    return f" [{'; '.join(parts)}]" if parts else ""


def read_fold_gates(selected: Iterable[str], head: Dict[str, dict], base: Dict[str, dict],
                    rows: Dict[str, str],
                    accepted: Optional[Dict[str, Tuple[str, Optional[int]]]] = None,
                    attribution: Optional[Dict[str, dict]] = None
                    ) -> Tuple[bool, str, dict]:
    """The ruled reading. A gate absent at base (new in the fold) is read at
    head alone. Never a pass on a gate whose head result is missing. A RED
    `accepted` under a resolved ruling is named by its id (CL-444); one whose
    ruling does not resolve, and a TIMEOUT or ERROR under any entry, is read
    as if it had no entry.

    *(Dated note, 2026-10-29, F118 / CL-450, session prod-07: every failing
    line now ends with each side's budget, seconds and exit code, and the
    detail keeps every selected gate's run under `runs` (`RUN_KEYS` and the
    tail's last `RUN_TAIL_CHARS`), so a TIMEOUT says which limit it ran out
    after the run is gone. The reading itself is unchanged.)*

    *(Dated note, 2026-10-29, F118 / CL-441, session prod-07: a gate failing at
    the head and passing at the window's base is the fold's own regression
    only if `attribution` says so. `NOT_FOLD` (no fold commit turns it
    failing against its own parent) moves it to `peer`, named and not
    blocking. `FOLD`, `UNATTRIBUTED` or no attribution keeps it blocking, with
    the attribution written on its line.)*"""
    from adaptive_apex.governance import release_gates as RG
    selected = sorted(selected)
    accepted = accepted or {}
    attribution = attribution or {}
    blocks, named, ok, under, stale, unresolved, peer = [], [], [], [], [], [], []
    clause_refused: List[str] = []
    for g in selected:
        h = (head.get(g) or {}).get("verdict")
        b = (base.get(g) or {}).get("verdict")
        absent_at_base = _is_absent(base.get(g))
        rid, add = accepted.get(g, (None, None))
        if rid is not None and add is None:
            unresolved.append(f"{g}: listed under {rid}, which the committed ledger does not "
                              "record RULED or RATIFIED by Hussain")
        # CL-474 (R-CL474-1, addendum 1010): a gate in the one list is accepted only on its
        # ruled clauses; an entry passed in for a gate the list does not hold reads as before
        c_ok, c_why = (AR.judge(g, head.get(g)) if g in AR.ACCEPTED else (True, ""))
        if add is not None and h == RG.RED and not c_ok:
            clause_refused.append(f"{g}: {c_why}")
        if h is None:
            blocks.append(f"{g}: no result at the fold's head")
        elif h not in RG.FAILING:
            ok.append(g)
            if rid is not None:
                stale.append(f"{g}: GREEN at the fold's head - its entry under {rid} is to be removed")
        elif add is not None and h == RG.RED and c_ok:
            # only a RED: a ruling that accepts a gate RED on a stated criterion
            # says nothing of a TIMEOUT or an ERROR, which may hide a new failure
            under.append(f"{g} ({h} at the fold's head; accepted under {rid}, addendum {add})")
        elif b in RG.FAILING and not absent_at_base:
            fid = _owning_fault(g, rows)
            named.append(f"{g} ({h} at base and head; {fid or 'NO fault row names it'})")
        elif (attribution.get(g) or {}).get("verdict") == NOT_FOLD:
            fid = _owning_fault(g, rows)
            peer.append(f"{g} ({h} at the fold's head, {'absent' if absent_at_base else b} at its base; no fold commit turns it "
                        f"failing against its own parent: {_attr_note(attribution[g])}; "
                        f"{fid or 'NO fault row names it'})")
        else:
            at_base = "new in the fold" if absent_at_base or b is None else b
            att = attribution.get(g)
            blocks.append(f"{g}: {h} at the fold's head, {at_base} at its base"
                          + (f" ({att['verdict']}: {_attr_note(att)})" if att else ""))
        for lst in (blocks, named, under, peer):     # CL-450: the failing line carries its run
            if lst and lst[-1].startswith(g) and h in RG.FAILING:
                lst[-1] += _run_note(head.get(g), base.get(g))
    detail = {"blocks": blocks, "named": named, "green": ok, "accepted": under, "peer": peer,
              "attribution": attribution,
              "stale_accepted": stale, "unresolved_accepted": unresolved,
              "clause_refused": clause_refused,
              "runs": {g: {"head": _run_record(head.get(g)), "base": _run_record(base.get(g))}
                       for g in selected}}
    # F140 / CL-689 part 2 (2026-11-16, session A9): the decisive clause first, after the count. It
    # came last, so a reader keeping a line's head lost exactly the gates that failed the close
    # (research/R-CL689-close-line-room.md). Only the order moved; no clause's words did.
    why = (f"{len(ok)} of {len(selected)} selected gate(s) pass at the fold's head"
           + (f"; the FOLD'S OWN regression: {'; '.join(blocks)}" if blocks else "")
           + (f"; RED before the fold, named: {'; '.join(named)}" if named else "")
           + (f"; RED under a ratified ruling, named: {'; '.join(under)}" if under else "")
           + (f"; NOT the fold's (CL-441), named: {'; '.join(peer)}" if peer else "")
           + (f"; STALE entry: {'; '.join(stale)}" if stale else "")
           + (f"; NOT accepted: {'; '.join(unresolved)}" if unresolved else "")
           + (f"; NOT accepted by clause (CL-474): {'; '.join(clause_refused)}" if clause_refused else ""))
    return (not blocks, why, detail)


#: F118 / CL-441 (2026-10-29, session prod-07): who turned a gate failing.
#: The window (the parent of the fold's oldest commit to HEAD) holds every
#: peer commit landed meanwhile: F91's close read five peer gates as its own,
#: F67's thirteen. A gate the window reads as the fold's regression is rerun
#: on each fold commit that SELECTS it (by that commit's own changed paths)
#: and on that commit's parent: FOLD when one of them turns it failing,
#: NOT_FOLD when none does and every pair read a verdict, UNATTRIBUTED when a
#: pair TIMED OUT or ERRORED (which keeps the close blocked). The row's other
#: form, HEAD with the fold's commits reverted, was REFUTED by its break-test:
#: 5 of 5 real folds conflict on revert, on the shared registries the estate
#: appends to (the ledger, benchmark.py, fold_clusters.py, id_registry.py).
#: Known gap: a fold commit that is GREEN on its own parent and RED only with
#: a LATER peer commit reads NOT_FOLD. PROVISIONAL, with the assistant (CL-105).
#: *(Dated note, 2026-12-02, F233 / CL-987, session A5:)* a turn a LATER pair contradicts (its parent or its commit,
#: a state carrying the turn, read GREEN) does not make the gate the fold's: with every turn contradicted the gate
#: reads UNATTRIBUTED, which blocks as FOLD does (`red_cause.contradicted_turns`).
FOLD, NOT_FOLD, UNATTRIBUTED = "FOLD", "NOT_FOLD", "UNATTRIBUTED"
#: F118 / CL-567 (2026-11-06): a gate the commit does not hold. A gate peers added after a long fold's
#: base read "new in the fold" and blocked its close unattributed, because a missing gate read as ERROR
#: fell outside the set attributed. Attribution reads absence as absence: not failing, so a fold commit
#: that ADDS a failing gate still reads FOLD, and one before the gate existed says nothing against it.
ABSENT_AT_COMMIT = "ABSENT"


def _is_absent(result: Optional[dict]) -> bool:
    """A gate its export does not hold: `run_gates`' own ERROR for one, never a gate that errored."""
    from adaptive_apex.governance import release_gates as RG
    r = result or {}
    return r.get("verdict") == RG.ERROR and "absent" in str(r.get("why", ""))


def _pair_verdict(result: Optional[dict]) -> Optional[str]:
    return ABSENT_AT_COMMIT if _is_absent(result) else (result or {}).get("verdict")


def _attr_note(att: dict) -> str:
    pairs = att.get("pairs") or []
    return ", ".join(f"{p['commit'][:8]} {p['at_parent']}->{p['at_commit']}" for p in pairs) or "no pair ran"


def attribution_of(pairs: List[dict]) -> str:
    """Pure: FOLD, NOT_FOLD or UNATTRIBUTED from one gate's (parent, commit) pairs."""
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance import red_cause as RC
    turns = [p for p in pairs if p["at_parent"] not in RG.FAILING and p["at_commit"] in RG.FAILING]
    if turns:
        # F233 / CL-987: a turn a LATER pair contradicts (a state carrying it read GREEN) does not make the gate
        # the fold's; with every turn contradicted it is UNATTRIBUTED, which blocks exactly as FOLD does
        return FOLD if len(RC.contradicted_turns(pairs, failing=RG.FAILING)) < len(turns) else UNATTRIBUTED
    if not pairs or any(v in (RG.TIMEOUT, RG.ERROR) for p in pairs
                        for v in (p["at_parent"], p["at_commit"])):
        return UNATTRIBUTED
    return NOT_FOLD


def fold_pairs(rng: dict, gates: Iterable[str], index: Dict[str, set], repo: Path = REPO
               ) -> Dict[str, List[str]]:
    """commit -> the gates in `gates` its OWN changed paths select, oldest first."""
    from adaptive_apex.governance import release_gates as RG
    gates = set(gates)
    out: Dict[str, List[str]] = {}
    for c in reversed(rng["commits"]):
        changed = git("show", "--name-only", "--format=", c, repo=repo).stdout.split()
        hit = sorted(gates & set(RG.select(changed, index)["gates"]))
        if hit:
            out[c] = hit
    return out


def attribute_fold_gates(rng: dict, gates: Iterable[str], on: str, repo: Path = REPO,
                         index: Optional[Dict[str, set]] = None, run_f=None) -> Dict[str, dict]:
    """gate -> {verdict, pairs}. `run_f(commit, gates) -> {gate: result}` runs
    gates on one commit; by default its own hermetic export, history carried."""
    import datetime as _dt
    from adaptive_apex.governance import release_gates as RG
    if run_f is None:
        from adaptive_apex.governance import repo_watch
        from adaptive_apex.governance import sealed_suite as SS
        rt = _tools_module("release")

        def run_f(commit, gs):
            from adaptive_apex.governance import estate_copies as EC
            # F137 / CL-537: each attribution side's estate copy is removed when its gates end
            with EC.collected():
                where = rt._hermetic_release(commit, _dt.date.fromisoformat(on), with_artifacts=True)
                SS.carry_history(repo, where, commit)
                # F140 / CL-592 (c): the attribution's runs are written to the gate-verdict record (write-only)
                rec = RG._record_writer(repo, where, commit, on, sys.executable, source="attribution")
                with repo_watch.watched("fold_close_attribution", repo):
                    return RG.run_gates(where, {"gates": {g: ["(CL-441 attribution)"] for g in gs}},
                                        python=sys.executable, on=on, on_result=rec)
    plan = fold_pairs(rng, gates, index if index is not None else RG.gate_index(repo), repo)
    pairs: Dict[str, List[dict]] = {g: [] for g in gates}
    for c, gs in plan.items():
        parent = git("rev-parse", f"{c}^", repo=repo).stdout.strip()
        at_p, at_c = run_f(parent, gs), run_f(c, gs)
        for g in gs:
            pairs[g].append({"commit": c, "parent": parent,
                             "at_parent": _pair_verdict(at_p.get(g)),
                             "at_commit": _pair_verdict(at_c.get(g))})
    return {g: {"verdict": attribution_of(ps), "pairs": ps} for g, ps in pairs.items()}


#: F140 / CL-573 (Hussain at the terminal, 2026-11-06, approving this reading of addendum 937):
#: the base side runs only the gates failing at the head, because `read_fold_gates` and `check_gates`
#: read a base verdict only for those. "all" reverts it in one word to every selected gate on both sides.
BASE_RUNS = "failing"
#: F140 / CL-592 (e), R-CL592-3 (self-resolved, provisional): check G is skipped once another check failed.
FAIL_FAST = True


def _base_selection(selection: dict, head: Dict[str, dict]) -> dict:
    """The selection the base side runs. A gate with no head result stays, so a missing
    result is never read as a pass by having skipped its other side."""
    from adaptive_apex.governance import release_gates as RG
    if BASE_RUNS == "all":
        return selection
    gates = {g: w for g, w in selection["gates"].items()
             if (head.get(g) or {}).get("verdict") in RG.FAILING or g not in head}
    print(f"  base: {len(gates)} of {len(selection['gates'])} gate(s), those failing at the head", flush=True)
    return {**selection, "gates": gates}


def run_fold_gates(rng: dict, selection: dict, on: str, repo: Path = REPO, *, phase_f=None
                   ) -> Tuple[dict, dict]:
    """Each side in its OWN hermetic export over its OWN estate copy, history
    carried (CL-425), never the live tree; the live repository is watched.

    F140 / CL-573: the head first, then the base for what failed there, and each gate's
    record written as that gate ends, so a killed close keeps what it finished."""
    import datetime as _dt
    from adaptive_apex.governance import gate_verdicts as GV
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance import repo_watch
    from adaptive_apex.governance import sealed_suite as SS
    rt = _tools_module("release")
    out: Dict[str, dict] = {}

    def recorder(commit: str, side: str):
        def write_one(gate: str, result: dict) -> None:
            GV.write(GV.rows_for({gate: result}, commit=commit, on=on, side=side,
                                 read_blob=lambda c, g: _blob_at(c, g, repo),
                                 signal=lambda t: RG.signal_of(t), keys=_closure_keys(commit, repo),
                                 source="close"))
        return write_one

    def guards(commit: str, side: str):
        """F140 / CL-592 (c): one run per closure key across sessions; inside it, the record is read again,
        so a gate a peer finished on the same bytes while this one waited is not run twice."""
        def guard(gate: str):
            k = _closure_keys(commit, repo).get(gate) or {}
            return GV.in_flight(gate, k.get("digest"), on if k.get("dated") else None)

        def before(gate: str):
            _todo, again = _gates_to_run({"gates": {gate: ["(re-read)"]}}, commit, on, side, repo, quiet=True)
            return again.get(gate)
        return guard, before

    with repo_watch.watched("fold_close_gates", repo):
        for side in ("head", "base"):
            commit = rng[side]
            # F237 / CL-891: each side is stamped whole (its record read, its export, its history carry and
            # its gate runs), because a side's gates run several at once and their own seconds do not add up
            with _phase(phase_f, f"G {side}"):
                sel = selection if side == "head" else _base_selection(selection, out["head"])
                todo, reused = _gates_to_run(sel, commit, on, side, repo)
                ran: dict = {}
                if todo["gates"]:                               # all on record: not even an export
                    from adaptive_apex.governance import estate_copies as EC
                    # F137 / CL-537: each side's estate copy (about 2 GB, measured) is removed when its
                    # gates end, raised or not; a killed close's copy is swept by the next make
                    with EC.collected():
                        where = rt._hermetic_release(commit, _dt.date.fromisoformat(on), with_artifacts=True)
                        SS.carry_history(repo, where, commit)
                        guard, before = guards(commit, side)
                        ran = RG.run_gates(where, todo, python=sys.executable, on=on,
                                           on_result=recorder(commit, side), guard=guard, before=before)
                out[side] = dict(sorted({**ran, **reused}.items()))
    return out["head"], out["base"]


def _blob_at(commit: str, path: str, repo: Path = REPO) -> Optional[bytes]:
    r = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=str(repo), capture_output=True,
                       env=git_env.scrubbed())
    return r.stdout if r.returncode == 0 else None


_KEYS: Dict[Tuple[str, str], dict] = {}


def _closure_keys(commit: str, repo: Path = REPO) -> dict:
    """F140 / CL-592 (a): `gate_closure.keys_at` for `commit`, or {} (the commit key only, as before).
    Kept per (commit, repo) for the life of the process: a commit's bytes cannot change."""
    k = (str(commit), str(repo))
    if k in _KEYS:
        return _KEYS[k]
    try:
        from adaptive_apex.governance import gate_closure as GC
        _KEYS[k] = GC.keys_at(commit, repo)
    except Exception as exc:                            # noqa: BLE001 - a key never stops a close
        print(f"  gate record: no closure keys for {commit[:10]} ({type(exc).__name__}: {exc}); "
              "the commit key only", flush=True)
        _KEYS[k] = {}
    return _KEYS[k]


def _gates_to_run(selection: dict, commit: str, on: str, side: str,
                  repo: Path = REPO, quiet: bool = False) -> Tuple[dict, dict]:
    """CL-554: split a side's gates into those to run and those whose GREEN is on
    record for this commit (`governance/gate_verdicts.py`, which says what is never
    read). A record that cannot be read runs every gate, which is today's cost.
    F140 / CL-592: with the commit's closure keys, a GREEN on any commit with the same closure digest is read
    too, and at the base a RED on the same base commit (R-CL592-2)."""
    import json as _json
    from adaptive_apex.governance import gate_verdicts as GV
    from adaptive_apex.governance import release_gates as RG
    try:
        raw = _blob_at(commit, RG.GATE_STATE_MANIFEST, repo)
        declared = {e["gate"] for e in _json.loads(raw)["entries"]} if raw else set()
        todo, reused = GV.split(selection, commit=commit, on=on, side=side,
                                read_blob=lambda c, g: _blob_at(c, g, repo),
                                signal=lambda t: RG.signal_of(t), declared=declared, rows=GV.read(),
                                keys=_closure_keys(commit, repo))
    except Exception as exc:                            # noqa: BLE001
        print(f"  gate record: not read ({type(exc).__name__}: {exc}); running every gate", flush=True)
        return selection, {}
    if reused and not quiet:
        other = sum(1 for r in reused.values() if (r.get("reused") or {}).get("key") == "closure")
        print(f"  gate record: {len(reused)} of {len(selection['gates'])} {side} gate(s) read from the "
              f"record for {commit[:10]} ({other} by closure key), not re-run", flush=True)
    return todo, reused


def _head_index(rng: dict, repo: Path = REPO) -> Dict[str, set]:
    """The gate index of the fold's head commit (`gate_closure.tree_at`), or of the working copy when that
    tree cannot be made (the reading before F140, said so)."""
    from adaptive_apex.governance import gate_closure as GC
    from adaptive_apex.governance import release_gates as RG
    try:
        return RG.gate_index(GC.tree_at(rng["head"], repo))
    except Exception as exc:                            # noqa: BLE001
        print(f"  gate index: head tree not made ({type(exc).__name__}: {exc}); read from the working copy",
              flush=True)
        return RG.gate_index(repo)


def check_gates(a, *, repo: Path = REPO, on: Optional[str] = None, gates_f=None,
                rows_f=None, range_f=None, index_f=None, accepted_f=None,
                attr_f=None, at: Optional[str] = None, phase_f=None) -> Tuple[bool, str, dict]:
    """Check G for the current assignment `a`. The CL-444 entries are resolved
    on the committed ledger only when a selected gate carries one. A gate the
    window reads as the fold's regression is attributed (CL-441) by `attr_f`,
    by default `attribute_fold_gates` when the gates are really run; with an
    injected `gates_f` and no `attr_f`, nothing is attributed and it blocks."""
    import datetime as _dt
    from adaptive_apex.governance import release_gates as RG
    rng = (range_f(a.session, a.handed_on) if range_f else close_range(a, repo=repo, at=at))
    if not rng["commits"]:
        return (False, f"no commit by {a.session} since the hand ({a.handed_on}): "
                       "no fold to rerun the gates of", {"range": rng})
    # F140 / CL-591: the head commit's OWN tree, never the live working copy, which carries peers' edits
    index = (index_f or (lambda: _head_index(rng, repo)))()
    sel = RG.select(rng["changed"], index)
    if not sel["gates"]:
        return (True, f"no gate is selected by the fold's {len(rng['changed'])} changed "
                      "path(s): nothing to rerun", {"range": rng, "selection": sel})
    on = on or _dt.date.today().isoformat()
    head, base = (gates_f or (lambda r, s, d: run_fold_gates(r, s, d, repo, phase_f=phase_f)))(rng, sel, on)
    if accepted_f is not None:
        accepted = accepted_f()
    else:
        mine = {g: e for g, e in ACCEPTED_REDS.items() if g in sel["gates"]}
        accepted = accepted_reds(ledger_at_head(repo), mine) if mine else {}
    bad = [g for g in sorted(sel["gates"])
           if (head.get(g) or {}).get("verdict") in RG.FAILING
           and ((base.get(g) or {}).get("verdict") not in RG.FAILING | {None}
                or _is_absent(base.get(g)))                                     # CL-567
           and not ((head.get(g) or {}).get("verdict") == RG.RED and (accepted.get(g) or (None, None))[1]
                    and (g not in AR.ACCEPTED or AR.judge(g, head.get(g))[0]))]   # CL-474
    if attr_f is None and gates_f is None:
        attr_f = lambda r, gs, d: attribute_fold_gates(r, gs, d, repo, index=index)  # noqa: E731
    attribution: dict = {}
    if bad and attr_f:
        with _phase(phase_f, "G attribution"):                  # CL-891: re-runs along the fold, CL-441
            attribution = attr_f(rng, bad, on)
    ok, why, detail = read_fold_gates(sel["gates"], head, base, (rows_f or open_fault_rows)(),
                                      accepted, attribution)
    if rng.get("set_aside"):                                    # CL-573: what this close did not read, named
        by = sorted({x["covered_by"] for x in rng["set_aside"]})
        why += f"; {len(rng['set_aside'])} commit(s) set aside for their own close: {', '.join(by)}"
    if rng.get("pin_ignored"):
        why += f"; pin ignored: {rng['pin_ignored']}"
    return (ok, why, {"range": rng, "selection": sel, **detail})


def t_scope(declared: Iterable[str], changed: Iterable[str],
            bookkeeping: Optional[Iterable[str]] = None) -> dict:
    """F139 / CL-1329: the paths check T selects from. Pure.

    T selected from the cluster's DECLARED write claim alone while G selected gates from the fold's own changed
    paths, so a file the fold changed outside its claim (a shared library module, another cluster's commit kept in
    the range) was certified CLOSED with its tests unrun: A13 measured 28 of 39 CLOSED closes so. T now reads both.
    `closure`: the declared files and every other changed path, selected by the import closure as a declared file
    is. `bookkeeping` (`role_cases.BOOKKEEPING`: id_registry, benchmark, fold_clusters): changed by every fold for
    the door's own lines, selected ONE step out (`select_tests(closure=False)`), which holds the door's pins and
    every direct importer, and not through their closure (~500 test files, the same for every close whatever it
    built). A declared bookkeeping file stays in `closure`, as before."""
    from adaptive_apex.governance import role_cases as RC
    book_set = set(RC.BOOKKEEPING if bookkeeping is None else bookkeeping)
    decl = sorted({str(f).replace("\\", "/") for f in declared})
    ch = {str(f).replace("\\", "/") for f in changed} - set(decl)
    fold_only = sorted(ch - book_set)
    return {"declared": decl, "fold_only": fold_only, "bookkeeping": sorted(ch & book_set),
            "closure": sorted(set(decl) | set(fold_only))}


# ------------------------------------------------------------------ verify
def verify(cluster: str, *, root=None, repo: Path = REPO,
           state=None, clusters: Optional[Dict[str, object]] = None,
           open_rows: Optional[set] = None, done: Optional[set] = None,
           ledger: Optional[str] = None, handoff_rows: Optional[List[dict]] = None,
           known_cl: Optional[Callable[[str], bool]] = None,
           is_commit_f=None, is_ancestor_f=None, is_proof_f=None,
           at_head_f=None, tests_f=None, select_f=None, head: Optional[str] = None,
           run_tests: bool = True, exists_f=None, open_rows_f=None,
           head_rerun_f=None, claims_f=None, head_text_f=None, work_text_f=None,
           head_run_f=None, run_gates: bool = False, gates_f=None, rows_f=None,
           gates_at: Optional[str] = None, static_tests: bool = False, phase_f=None,
           copies_f=None, orphans_f=None, fold_f=None, book_f=None,
           submitted_at: Optional[str] = None, submitted_t: Optional[str] = None,
           three_point_f=None, acts_f=None) -> dict:
    """The six checks for `cluster`'s CURRENT assignment. Returns
    {passed, missing, checks: {X: (ok, detail)}, session, head, tests}.

    F237 / CL-891: `phase_f(word)` is told when check T and check G each start and finish, and the long
    parts inside them ("T rerun at head", "G head", "G base", "G attribution"), so a close's record says
    which of them its hours went to. It only reports; no verdict reads it, and this module reads no clock.

    F139 / CL-1329: T selects from `t_scope` over the declared files and the fold's changed paths, read by
    `fold_f()` (default: `close_range`, the reader G uses, whenever T runs or reads its static half and no
    `select_f` is planted). `out["t_scope"]` records the scope; a fold that cannot be read FAILS T, because
    narrowing to the claim is the defect. `book_f(paths)` selects the bookkeeping files' one-step tests."""
    state = state if state is not None else AS.load(root)
    a = AS.current(cluster, state=state)
    out = {"cluster": cluster, "passed": False, "missing": [], "checks": {},
           "session": a.session if a else None, "head": head, "tests": []}
    if a is None:
        out["missing"] = ["no assignment recorded for this cluster"]
        return out
    clusters = clusters if clusters is not None else cluster_table()
    c = clusters.get(cluster)
    if c is None:
        out["missing"] = [f"no cluster {cluster!r} on the board"]
        return out
    live = open_rows if open_rows is not None else live_open_rows()
    copy_notes: Dict[str, str] = {}
    copies_unread = ""
    if open_rows is None:                                       # CL-676: a committed fold note's rows count folded
        live = set(live) - noted_rows(cluster, set(live), repo)
        # F238 / CL-890: after the note's subtraction, so a disputed row stays open whatever its working cell says
        copy_notes, copies_unread = (copies_f or register_copy_notes)()
        live |= set(copy_notes)
    if done is None:
        done = {k for k, cc in clusters.items() if cc.rows and all(r not in live for r in cc.rows)}
    legs: dict = {}
    if known_cl is None:
        # CL-772: the live fault log answers the claim legs too; a planted
        # known_cl plants a world those legs do not read, so they stay off
        legs = live_leftover_readers(live)
        known_cl = legs.pop("known_cl")
    ledger = ledger if ledger is not None else ledger_at_head(repo)
    out["head"] = head if head is not None else head_commit(repo)
    checks: Dict[str, Tuple[bool, str]] = {}
    if is_commit_f is None:
        # CL-772: checks A and L's diff leg ask git about the same tokens; ask once
        _commits: Dict[str, bool] = {}

        def is_commit_f(t: str) -> bool:
            if t not in _commits:
                _commits[t] = is_commit(t, repo)
            return _commits[t]
        _proof_default = True
    else:
        _proof_default = False

    # F74 / CL-961: the orphans are read over R's OWN live set (after the note's subtraction), so a fold the runner
    # has not landed yet is judged as the fold it will be. A reading that fails is said, never read as "none".
    if orphans_f is None and open_rows is None:
        def orphans_f(lv):
            return _tools_module("fold_clusters").unowned_items(live=lv)
    orphans: List[dict] = []
    orphans_unread = ""
    if orphans_f is not None:
        try:
            orphans = list(orphans_f(set(live)))
        except Exception as exc:                                # noqa: BLE001 - named, never read as no orphan
            orphans_unread = f"the register items' carriers ({type(exc).__name__}: {exc})"
    copies_unread = "; ".join(x for x in (copies_unread, orphans_unread) if x)
    checks["R"] = check_rows(c, a, live, clusters, state, copy_notes=copy_notes, copies_unread=copies_unread,
                             orphans=orphans)
    # F345 / CL-1576: the acts a recorded ruling owes on R's own rows (the board's and the hand's) refuse R too
    acts_rows = sorted({"CL-" + str(r).replace("CL-", "") for r in tuple(getattr(c, "rows", ())) + tuple(a.all_rows)})
    acts_ok, acts_why = check_ruled_acts(acts_rows, repo=repo, ledger=ledger, acts_f=acts_f)
    if acts_why:
        checks["R"] = (checks["R"][0] and acts_ok, f"{checks['R'][1]}; {acts_why}")
    checks["B"] =((cluster in done), "board DONE" if cluster in done
                   else "the board does not read the cluster DONE")
    records = handoff_rows if handoff_rows is not None else AS.handoffs(root)
    block = closing_addendum(ledger, cluster, a.handed_on,
                             landed_f=lambda n: git_landed(n, repo))
    h_ok, h_why, declared = check_handoff(records, cluster, a.session, a.handed_on)
    p_session, p_since = a.session, a.handed_on            # F272 / CL-1043: whose build check A's readiness reads
    if getattr(a, "close_only", False) and a.built_by:
        # addendum 7: a close-only hand reads the BUILD - the builder's report
        # and the addendum it names - unless the cluster was built again later.
        # F144 / CL-583: the builder is RE-RESOLVED here over the hands before
        # this one, by addendum 8's rule, because the stamp on the hand row was
        # resolved when the hand was made and a builder who reported after it
        # (section 28.F's report file) was unreachable. The stamp is the
        # fallback, and a re-resolution that differs from it is named.
        from types import SimpleNamespace as _NS
        earlier = [x for x in ((state or {}).get(cluster) or []) if x.number < a.number]
        built_by, built_on = AS.builder_from(earlier, records, cluster) or (a.built_by, a.built_on)
        restamp = ("" if (built_by, built_on) == (a.built_by, a.built_on) else
                   f"; the hand stamped {a.built_by} (handed {a.built_on}), re-resolved at "
                   f"the close (F144 / CL-583)")
        b_ok, b_why, b_decl = check_handoff(records, cluster, built_by, built_on or "")
        builder = _NS(session=built_by, handed_on=built_on or "")
        mine = [r for r in records if r.get("cluster") == cluster and AS.reports_hand(r, builder)
                and all(str((r.get("sections") or {}).get(s, "")).strip() for s in AS.SECTIONS)]
        built = builder_addendum(ledger, cluster, mine[-1] if mine else None)
        later = [b for b in addendum_blocks(ledger)
                 if built is not None and b[0] > built[0] and _heads_cluster(b[2], cluster)]
        if later:
            out["close_only"] = (f"NOT applied: addendum {later[-1][0]} is headed by the cluster "
                                 f"after the builder's {built[0]} - the strict rule reads it")
        else:
            out["close_only"] = f"built by {built_by} (handed {built_on}){restamp}"
            block = built
            p_session, p_since = built_by, built_on or ""
            h_ok, h_why, declared = b_ok, f"close-only hand, the builder's {b_why}" if b_ok else \
                f"close-only hand: {b_why}", b_decl
            if built is None and b_ok:
                checks["A"] = (False, "close-only hand: the builder's report names no addendum "
                                      "headed by this cluster")
    if "A" not in checks:
        checks["A"] = check_addendum(block, is_commit_f=is_commit_f,
                                     is_ancestor_f=is_ancestor_f or (lambda t: is_ancestor(t, repo)),
                                     is_proof_f=is_proof_f or (
                                         (lambda t: is_proof(t, repo)) if _proof_default
                                         else None))
    if checks["A"][0] and getattr(a, "state", "OPEN") == "OPEN":
        # F272 / CL-1043: a build resting on a self-resolved reading shows its four steps READY at the close
        pr = provisional_readiness(block, records, cluster, p_session, p_since, repo=repo)
        if pr is not None:
            checks["A"] = (pr[0], f"{checks['A'][1]}; {pr[1]}" if pr[0] else pr[1])
    if legs and block is not None:
        legs["diff_f"] = lambda: build_diff(
            block[2], block[0], is_commit_f=is_commit_f,
            landing_f=lambda n: git_landing(n, repo), files_f=lambda s: commit_files(s, repo))
    checks["L"] = (check_leftovers(block[2], known_cl, **legs) if block is not None
                   else (False, "no addendum to read a LEFTOVERS block from"))
    checks["H"] = (h_ok, h_why)

    files = list(getattr(c, "files", ()) or ())
    debt = debt_of(cluster, state)                  # E5: reds excused ONTO this cluster
    # F139 / CL-1329: T reads what the fold CHANGED, through the reader G reads, not only what the cluster declared
    if fold_f is None and select_f is None and (run_tests or static_tests):
        fold_f = lambda: close_range(a, repo=repo, at=gates_at)["changed"]      # noqa: E731
    scope, fold_unread = None, ""
    if fold_f is not None:
        try:
            scope = t_scope(files, list(fold_f()))
        except Exception as exc:                    # noqa: BLE001 - named in T, never read as "the claim only"
            fold_unread = f"{type(exc).__name__}: {exc}"
    book_tests: List[str] = []
    if scope and scope["bookkeeping"]:
        book_tests = list((book_f or (lambda fs: select_tests(fs, closure=False)))(scope["bookkeeping"]))
    out["t_scope"] = (dict(scope, unread="") if scope else
                      {"declared": files, "fold_only": [], "bookkeeping": [], "closure": files,
                       "unread": fold_unread or "not read: T neither runs nor reads its static half"})
    pick = scope["closure"] if scope else files
    sel = (select_f or select_tests)(pick, extra=_files_line_tests(block) + declared + book_tests)
    sel = list(dict.fromkeys(list(sel) + [d.split("::")[0] for d in debt]))
    # F38 / CL-1052: a test file the record deleted on purpose is retired, not a wrong name; it is named in T
    sel, retired = retired_tests(sel, repo=repo, exists_f=exists_f)
    out["retired_tests"] = retired
    out["tests"] = sel
    out["debt"] = debt
    excused: Dict[str, dict] = {}
    reds: Dict[str, str] = {}
    named: Dict[str, dict] = {}                      # F347 / CL-1463: W3's named reds
    if three_point_f is None and submitted_at and tests_f is None and head_run_f is None:
        three_point_f = default_three_point(repo, handed_on=a.handed_on, submitted_at=submitted_at,
                                            submitted_t=submitted_t)
    if fold_unread:
        checks["T"] = (False, f"the fold's changed paths could not be read ({fold_unread}): T would select from "
                              "the cluster's declared files alone, which misses what the fold changed outside "
                              "them (CL-1329); not run")
    elif not sel:
        checks["T"] = (False, "no test reaches the cluster's files (an empty selection verifies nothing)")
    elif not run_tests and not static_tests:
        # F140 / CL-600: the cheap reading every board-wide reader relies on (the F91 gate verifies all ~95
        # clusters this way); T's static half costs two git calls per selected test file, 77.7 s against 2.9 s
        # for one cluster, measured 2026-11-10, so it runs only when a caller asks (`static_tests`)
        checks["T"] = (False, f"{len(sel)} test file(s) selected, NOT RUN")
    elif not run_tests:
        # F140 / CL-592 (f): what T can see without running a test is read now, so the queue's submit refuses
        # it; otherwise T reads NOT RUN, which the submit leaves out by design
        static = None
        try:
            static, _peers = _tests_static(files, sel, a, repo=repo, at_head_f=at_head_f, exists_f=exists_f,
                                           claims_f=claims_f, head_text_f=head_text_f, work_text_f=work_text_f,
                                           with_head_blobs=tests_f is None)
        except Exception as exc:                        # noqa: BLE001 - a preflight never decides a close
            print(f"  T static half not read ({type(exc).__name__}: {exc})", flush=True)
        checks["T"] = static or (False, f"{len(sel)} test file(s) selected, NOT RUN")
    else:
        with _phase(phase_f, "T"):
            checks["T"] = _check_tests(files, sel, c, a, repo=repo, at_head_f=at_head_f,
                                       tests_f=tests_f, exists_f=exists_f,
                                       open_rows_f=open_rows_f, head_rerun_f=head_rerun_f,
                                       claims_f=claims_f, head_text_f=head_text_f,
                                       work_text_f=work_text_f, head_run_f=head_run_f,
                                       state=state, clusters=clusters, excused_out=excused,
                                       reds_out=reds, phase_f=phase_f, three_point_f=three_point_f,
                                       named_out=named)
    if scope and scope["fold_only"] and checks["T"][0] is not None:
        ok_t, why_t = checks["T"]
        shown = ", ".join(scope["fold_only"][:5]) + (f" and {len(scope['fold_only']) - 5} more"
                                                     if len(scope["fold_only"]) > 5 else "")
        checks["T"] = (ok_t, f"{why_t}; selected from the fold's changed paths too (CL-1329), "
                             f"{len(scope['fold_only'])} outside the claim: {shown}")
    if retired and checks["T"][0] is not None:
        ok_t, why_t = checks["T"]
        checks["T"] = (ok_t, f"{why_t}; retired on purpose, not run (CL-1052): "
                             + ", ".join(f"{t} (deleted at {s[:8]})" for t, s in sorted(retired.items())))
    stores = [f for f in files if (repo / f).exists() and out_of_git_by_ruling(f, repo)]
    if stores and checks["T"][0] is not None:
        ok_t, why_t = checks["T"]
        checks["T"] = (ok_t, f"{why_t}; read LIVE, out of git by ruling (CL-167, CL-400): "
                             f"{', '.join(stores)}")
    out["live_stores"] = stores
    # CL-421: G runs at --close only; None is "not run", never a pass
    # F140 / CL-592 (e), R-CL592-3: G runs only when every other check passed, because the close's verdict is
    # already NOT CLOSED and G cannot change it; in the record 4 of 5 NOT CLOSED closes ran G to the end after
    # T had failed (38.2 h, 14.9 h, 2.0 h, 1.1 h). `FAIL_FAST = False` reverts it in one word.
    already = [k for k, (ok, _w) in checks.items() if not ok]
    if run_gates and FAIL_FAST and already:
        checks["G"] = (False, f"NOT RUN: {', '.join(already)} already failed, so the close cannot pass; "
                              "G runs when every other check passes")
    elif run_gates:
        with _phase(phase_f, "G"):
            g_ok, g_why, out["gates"] = check_gates(a, repo=repo, gates_f=gates_f, rows_f=rows_f, at=gates_at,
                                                    phase_f=phase_f)
        checks["G"] = (g_ok, g_why)
    out["excused"] = excused
    out["reds"] = reds                              # CL-337: {node id: reading}
    out["named_reds"] = named                       # F347 / CL-1463: carried to CL-1457's drafter
    ran = CLOSE_CHECKS if "G" in checks else CHECKS
    out["checks"] = {k: checks[k] for k in ran}
    out["missing"] = [f"{k}: {checks[k][1]}" for k in ran if not checks[k][0]]
    out["passed"] = not out["missing"]
    return out


def render(v: dict) -> List[str]:
    lines = [f"HANDOFF CHECK {v['cluster']} (session {v.get('session')}, HEAD {v.get('head')}): "
             + ("PASS" if v["passed"] else "FAIL")]
    for k, (ok, why) in (v.get("checks") or {}).items():
        lines.append(f"  {'ok ' if ok else 'BAD'} {k}  {why}")
    for m in ([] if v.get("checks") else v.get("missing") or []):
        lines.append(f"  BAD {m}")
    return lines
