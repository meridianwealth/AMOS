"""Where a gate's report goes — never over a committed record.
CL-204 (F22 `HARNESS-HYGIENE`, 2026-10-09).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `scripts/mc_loop_stage_noop.py`
wrote its report to `artifacts/mc_loop_stage_noop.json` on EVERY run — the
file addendum 618 cites as the evidence for L13's no-op claim. On 2026-10-09
one plain run against a tree carrying F06's hub change rewrote it with a RED
verdict about F06's change, not L13's extraction (31 insertions, 60
deletions), and on the same evening the file was again modified in the
working tree. `artifacts/` is append-only by CLAUDE.md's standing rule, and
a harness that replaces the record it is cited by is CL-85's mechanism —
the measurement contaminating the store that records it. Measured the same
day: 109 of 206 gates under `scripts/` name `artifacts/` and carry no write
flag at all, and the nightly append-only monitor watches five ledgers and no
file under `artifacts/` — the class is logged as its own fault; this module
is what a gate uses to stop being an instance of it.

**WHAT THIS DOES.** `write_report(report, name)` writes the run's report to
a SCRATCH path outside the repo and returns it — every run, overwriting only
its own previous scratch. `write_report(report, name, record=PATH)` writes a
RECORD: `PATH` must lie under `artifacts/` and must NOT exist; it is created
with exclusive-create (`open(..., "x")`), so an existing record — the one a
ledger addendum cites — can never be replaced, by a race or by a mistake.
A new record takes a new name (a date, a seed); the old one stays.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It is shared: any gate can
use it, and the record path is refused when it falls outside `artifacts/`.

Determinism: no clock; the scratch path is derived from the name alone.
"""

from __future__ import annotations

import json
import os
import pathlib
import tempfile
from typing import Any, List, Optional, Tuple, Union

REPO = pathlib.Path(__file__).resolve().parents[2]
ARTIFACTS = REPO / "artifacts"


class RecordExists(FileExistsError):
    """The record path is taken: a committed record is never replaced."""


def scratch_path(name: str) -> pathlib.Path:
    """The per-name scratch file a run writes when it records nothing."""
    return pathlib.Path(tempfile.gettempdir()) / "amos_gate_runs" / name


def write_report(report: Any, name: str,
                 record: Optional[Union[str, os.PathLike]] = None
                 ) -> pathlib.Path:
    """Write `report` as JSON. Without `record`, to `scratch_path(name)`;
    with it, to `record`, which must be a NEW file under `artifacts/`.
    Returns the path written."""
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    if record is None:
        out = scratch_path(name)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        return out
    out = pathlib.Path(record)
    if not out.is_absolute():
        out = REPO / out
    try:
        out.resolve().relative_to(ARTIFACTS.resolve())
    except ValueError:
        raise ValueError(f"a record goes under artifacts/, not {record}") from None
    try:
        _publish(text, out)                      # whole or absent (CL-232)
    except FileExistsError:
        raise RecordExists(f"{out} exists and is a record: a new run takes a "
                           "new name (CL-204)") from None
    return out


# ---------------------------------------------------------------------------
# F66 / CL-205 (2026-10-12): the writer half for the gates that already have a
# record. `write_report(record=)` needs a NEW name, which a gate whose first
# run already created its record at a fixed path cannot give without a CLI
# change; `write_record` keeps the gate's own path and bytes and makes the
# re-run harmless instead.
# ---------------------------------------------------------------------------

def _norm(b: bytes) -> bytes:
    return b.replace(b"\r\n", b"\n")


# ---------------------------------------------------------------------------
# F66 second fold / CL-232 (2026-10-14): a record appears WHOLE or not at all,
# and a writer never deletes a path it did not create in the same call.
# Research note `research/R-F66b-scratch-and-sites.md` §3-§4.
# ---------------------------------------------------------------------------

#: The rename retry for a record FOLDER. Renaming a directory that "contains
#: open files ... MUST be failed with STATUS_ACCESS_DENIED" (A, MS-FSA
#: 2.1.5.15.11), and on this machine a plain reader inside the folder made 7
#: of 300 renames fail that way (D, research note §1). The first seven delays
#: are `adaptive_apex/runtime/durable_replace.py`'s own (Git's schedule, B);
#: the four further doublings, to about 5 s in all, are a SAFETY MARGIN
#: (R-F66b-5, RATIFIED by Hussain 2026-10-15, addendum 715): the break test
#: found no real hold above 0.031 s on this machine, and every budget from
#: 0.5 s to 30 s published 100% of its trials (D,
#: `artifacts/breaktest_provisionals_2026-10-14/thresholds/`). The margin is
#: cheap because the rename ends a run of minutes to hours; the earlier reason
#: given here, that an on-access scan holds a large rows file far longer than
#: a 2 ms reader, was REFUTED by that test and is not the ground.
FOLDER_RENAME_DELAYS_S = (0.0, 0.001, 0.010, 0.020, 0.040, 0.080, 0.160,
                          0.320, 0.640, 1.280, 2.560)


def _own_temp(parent: pathlib.Path, stem: str, directory: bool) -> pathlib.Path:
    """Create, EXCLUSIVELY, a sibling temporary `.<stem>.<pid>-<k>.partial`
    and return it. The counter is taken past any name that already exists,
    so debris a killed run left (a real kill skips every `finally`) is never
    reused and never deleted — before this, a later run that happened to
    draw the same pid would clear it, and if a sweep had committed it that
    was a record deletion."""
    import itertools
    parent.mkdir(parents=True, exist_ok=True)
    for k in itertools.count():
        p = parent / f".{stem}.{os.getpid()}-{k}.partial"
        try:
            if directory:
                p.mkdir()
            else:
                os.close(os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            return p
        except FileExistsError:
            continue
    raise AssertionError("unreachable")


def _remove_own(path: pathlib.Path) -> None:
    """Remove a temporary THIS call created; a sharing refusal is retried on
    `durable_replace`'s schedule and then left in place (named on stderr) —
    debris is harmless, a deletion of something else is not."""
    import shutil
    import sys
    import time
    from adaptive_apex.runtime.durable_replace import RETRY_DELAYS_S, is_sharing_refusal
    for d in RETRY_DELAYS_S:
        time.sleep(d)
        try:
            if path.is_dir():
                shutil.rmtree(path)
            elif path.exists():
                path.unlink()
            return
        except OSError as e:
            if not is_sharing_refusal(e):
                break
    print(f"[gate_report] could not remove this run's temporary {path}; it is "
          "debris, not a record (CL-232)", file=sys.stderr)


def _write_whole(path: pathlib.Path, text: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:   # our own exclusive temp
        fh.write(text)
        fh.flush()
        os.fsync(fh.fileno())


def _publish(text: str, out: pathlib.Path) -> None:
    """Create the record `out` holding `text` WHOLE or not at all, and never
    over an existing file (raises FileExistsError).

    `open(out, "x")` refused an existing record but then wrote in place, and
    file writes are "split at block-granularity" (A, Pillai et al., OSDI 2014
    §3.2): a run killed mid-write left a TORN record that exists, which every
    later `write_record` keeps while sending the whole run to scratch. Here the
    text goes to an exclusive sibling temporary, is flushed and synced, and is
    LINKED to `out` — "rename() and link() are seemingly atomic on all file
    systems that use techniques like journaling or copy-on-write" (same, §2.2.1)
    — and link, unlike a POSIX rename, refuses an existing target, so the
    no-replace rule holds on both platforms. Noble (A, PLoS Comput Biol 2009):
    a temporary name "prevents partial results from being mistaken for full
    results". Where the file system cannot link, the exclusive create it
    replaced is the fallback, which is never worse than before."""
    import time
    from adaptive_apex.runtime.durable_replace import RETRY_DELAYS_S, is_sharing_refusal
    # F118 / CL-1100 (session A4, 2026-12-24): LOOK BEFORE WRITING. A record that already exists is
    # refused here, before any temporary is made beside it, so `write_record`'s "nothing is written"
    # holds for a re-run: before, a `.partial` was written into artifacts/ and removed, and the
    # sealed suite's store guard refused that write, killing every gate a test ran whose record
    # existed. The link below still refuses a record made between this look and the link.
    if os.path.lexists(out):
        raise FileExistsError(str(out))
    tmp = _own_temp(out.parent, out.name, directory=False)
    try:
        _write_whole(tmp, text)
        for i, d in enumerate(RETRY_DELAYS_S):
            time.sleep(d)
            try:
                os.link(tmp, out)
                return
            except FileExistsError:
                raise
            except OSError as e:
                if _link_unsupported(e):
                    with open(out, "x", encoding="utf-8") as fh:   # the old route
                        fh.write(text)
                    return
                if not is_sharing_refusal(e) or i == len(RETRY_DELAYS_S) - 1:
                    raise
    finally:
        _remove_own(tmp)


def _link_unsupported(e: OSError) -> bool:
    """The file system has no hard links (FAT, some network shares): POSIX
    EPERM / ENOSYS / EOPNOTSUPP, Windows ERROR_INVALID_FUNCTION (1) or
    ERROR_NOT_SUPPORTED (50). A sharing refusal is NOT this — it is retried."""
    import errno
    if getattr(e, "winerror", None) is not None:
        return e.winerror in (1, 50)
    return e.errno in (errno.EPERM, errno.ENOSYS, errno.EOPNOTSUPP)


def _under_artifacts(path: pathlib.Path) -> bool:
    try:
        path.resolve().relative_to(ARTIFACTS.resolve())
        return True
    except ValueError:
        return False


def write_record(text: str, path: Union[str, os.PathLike]) -> pathlib.Path:
    """Write a gate's report `text` to its record `path`, never over an
    existing record that says something else.

      * `path` outside the artifacts folder (a test's tmp path, `--out`
        elsewhere): written as before — this guards records, not scratch;
      * the record does not exist: created EXCLUSIVELY (the gate's first run);
      * it exists with the same text (line endings aside): nothing is written;
      * it exists with other text: the record is LEFT, this run goes to
        `scratch_path(<basename>)`, and stderr says how to keep it as a NEW
        record (`python -m adaptive_apex.governance.gate_report keep ...`).

    Returns the path that now holds this run's text."""
    import sys
    out = pathlib.Path(path)
    if not out.is_absolute():
        out = REPO / out
    if not _under_artifacts(out):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        return out
    try:
        _publish(text, out)                      # whole or absent (CL-232)
        return out
    except FileExistsError:
        pass
    if _norm(out.read_bytes()) == _norm(text.encode("utf-8")):
        return out
    scratch = scratch_path(out.name)
    scratch.parent.mkdir(parents=True, exist_ok=True)
    scratch.write_text(text, encoding="utf-8")
    rel = out.relative_to(REPO).as_posix() if out.is_relative_to(REPO) else str(out)
    print(f"[gate_report] {rel} is a record and this run differs from it: the record is "
          f"kept and this run is at {scratch}. To keep this run as a NEW record: "
          f"py -3.14 -m adaptive_apex.governance.gate_report keep {out.name} "
          f"artifacts/<new name> (CL-205)", file=sys.stderr)
    return scratch


def keep(name: str, record: Union[str, os.PathLike]) -> pathlib.Path:
    """Promote the scratch run `name` to a NEW record under the artifacts
    folder — exclusive create, so it can never land on an existing one."""
    src = scratch_path(name)
    if not src.exists():
        raise FileNotFoundError(f"no scratch run named {name} at {src}")
    out = pathlib.Path(record)
    if not out.is_absolute():
        out = REPO / out
    if not _under_artifacts(out):
        raise ValueError(f"a record goes under artifacts/, not {record}")
    try:
        _publish(src.read_text(encoding="utf-8"), out)
    except FileExistsError:
        raise RecordExists(f"{out} exists and is a record: choose a new name (CL-205)") from None
    return out


def write_record_set(files: dict, directory: Union[str, os.PathLike]) -> dict:
    """Publish the record FOLDER `directory` holding `files` ({name: text})
    WHOLE, or leave the one already there WHOLE — never a mix (CL-232).

    One file at a time could pair one run's rows with another run's summary,
    or leave rows with no summary when a run dies between the two. So:

      * the folder is absent: every file goes into an exclusive sibling
        temporary folder, and that folder is RENAMED into place — one
        directory operation, refused if the target exists, so a racing run
        is never overwritten                                 -> "published";
      * it exists and every file it holds equals this run's (line endings
        aside): a file it lacks is added whole — a record finished, not
        changed                                     -> "same" / "completed";
      * any file differs: NOTHING is written there; the set goes to scratch
        under `record_sets/<folder>` and stderr says how to keep it
                                                         -> "kept_earlier";
      * the rename is still refused after `FOLDER_RENAME_DELAYS_S` (another
        process holds a file inside it open): the set goes to scratch, as
        above, so a long run's result is never lost       -> "unpublished".

    A folder outside the artifacts folder is written plainly. Returns
    {"status", "scratch"}; `scratch` is None unless the set went there."""
    import errno
    import time
    from adaptive_apex.runtime.durable_replace import is_sharing_refusal
    d = pathlib.Path(directory)
    if not d.is_absolute():
        d = REPO / d
    if not _under_artifacts(d):
        d.mkdir(parents=True, exist_ok=True)
        for n, t in files.items():
            (d / n).write_text(t, encoding="utf-8")
        return {"status": "published", "scratch": None}
    if not d.exists():
        tmp = _own_temp(d.parent, d.name, directory=True)
        published = False
        try:
            for n, t in files.items():
                _write_whole(tmp / n, t)
            for delay in FOLDER_RENAME_DELAYS_S:
                time.sleep(delay)
                try:
                    os.rename(tmp, d)
                    published = True
                    return {"status": "published", "scratch": None}
                except OSError as e:
                    if isinstance(e, FileExistsError) or e.errno in (errno.EEXIST, errno.ENOTEMPTY):
                        break                    # another run won: compare below
                    if not is_sharing_refusal(e):
                        raise
            else:
                return _to_scratch(files, d, "unpublished", [])
        finally:
            if not published:
                _remove_own(tmp)
    differ = sorted(n for n in files if (d / n).exists()
                    and _norm((d / n).read_bytes()) != _norm(files[n].encode("utf-8")))
    if not differ:
        missing = [n for n in files if not (d / n).exists()]
        for n in missing:
            try:
                _publish(files[n], d / n)
            except FileExistsError:              # a racer added it: re-read
                return write_record_set(files, d)
        return {"status": "completed" if missing else "same", "scratch": None}
    return _to_scratch(files, d, "kept_earlier", differ)


def _to_scratch(files: dict, d: pathlib.Path, status: str, differ: List[str]) -> dict:
    import sys
    rel = d.resolve().relative_to(ARTIFACTS.resolve()).as_posix()
    sc = scratch_path("record_sets").joinpath(*rel.split("/"))
    sc.mkdir(parents=True, exist_ok=True)
    for n, t in files.items():
        (sc / n).write_text(t, encoding="utf-8")
    why = (f"is a record and this run differs from it ({', '.join(differ)}): the record is "
           "kept whole" if status == "kept_earlier" else
           "could not be published: another process held a file in it open past the retry "
           "budget, and nothing was written there")
    print(f"[gate_report] artifacts/{rel} {why}; this run is at {sc}. To keep a file as a "
          f"NEW record: py -3.14 -m adaptive_apex.governance.gate_report keep "
          f"record_sets/{rel}/<file> artifacts/<new name> (CL-232)", file=sys.stderr)
    return {"status": status, "scratch": str(sc)}


# ---------------------------------------------------------------------------
# F66 second fold / CL-232: a writer's WORKING files never live in a record
# folder. `scripts/counterfactual_cost_rejudge.py` kept each worker's scratch
# pool, isolation proof and the loop paths its sandbox redirects inside
# `artifacts/counterfactual/<tag>/` and unlinked the last run's at each start,
# so a folder once committed read as record deletions (80 in the 2026-10-08
# folder, ruled under addendum 665). A run's working files now live outside
# the repository under one name, held by an OS lock while the run is live.
# ---------------------------------------------------------------------------

class ScratchBusy(RuntimeError):
    """Another live process holds this scratch run; clearing it would destroy
    that run's working files, so nothing was cleared."""


def scratch_dir(name: str) -> pathlib.Path:
    """The scratch DIRECTORY for the run named `name` (relative, may contain
    `/`): outside the repository, derived from the name alone."""
    rel = pathlib.PurePosixPath(name)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError(f"a scratch name is a relative name without '..': {name!r}")
    return scratch_path("runs").joinpath(*rel.parts)


class ScratchRun:
    """A run's working directory, outside the repository:

        with ScratchRun("counterfactual/2026-10-14/rt20") as d: ...

    or `d = run.start()` ... `run.close()` where a block cannot be indented.
    It is EMPTIED on entry — the previous run of this name is over — and KEPT
    on exit, so the last run's intermediates can be inspected (Sandve et al.,
    PLoS Comput Biol 2013, Rule 5: "archive any intermediate result files")
    until that name runs again. The emptying is safe only because nobody else
    is using it: an OS lock on the sibling `<name>.lock` (the estate's own
    non-blocking primitive in `adaptive_apex/governance/locked_append.py`,
    released by the OS if the process dies) is taken first, and a second live
    run of one name raises `ScratchBusy` instead of clearing the first one's
    files. A directory inside the repository is refused: this deletes."""

    def __init__(self, name: str):
        self.name = name
        self.path = scratch_dir(name)
        self.lock_path = self.path.with_name(self.path.name + ".lock")
        self._fh = None

    def start(self) -> pathlib.Path:
        import shutil
        from adaptive_apex.governance.locked_append import _lock
        if self.path.resolve().is_relative_to(REPO.resolve()):
            raise ValueError(f"scratch {self.path} lies inside the repository")
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(self.lock_path, "a+b")
        try:
            _lock(fh)
        except OSError:
            fh.close()
            raise ScratchBusy(f"scratch run {self.path} is held by another live "
                              "process; its working files were left alone") from None
        self._fh = fh
        if self.path.exists():
            shutil.rmtree(self.path)
        self.path.mkdir(parents=True)
        return self.path

    def close(self) -> None:
        from adaptive_apex.governance.locked_append import _unlock
        if self._fh is not None:
            try:
                _unlock(self._fh)
            except OSError:
                pass
            self._fh.close()
            self._fh = None

    def __enter__(self) -> pathlib.Path:
        return self.start()

    def __exit__(self, *exc) -> None:
        self.close()


#: A gate source that names the artifacts folder and writes a file, by the
#: same kind of source heuristic CL-205's row used; it is a LEAD, not a proof
#: that the gate rewrites a committed record (research note §1).
_WRITES = __import__("re").compile(
    r"""open\([^)\n]*,\s*["'](?:w|wb|w\+)["']|\.write_text\(|\.write_bytes\(|json\.dump\(""")


def in_place_writers(repo: Union[str, os.PathLike] = REPO, sources=None) -> List[str]:
    """TRACKED `scripts/mc_*.py` gates that name the artifacts folder, write a
    file, and do not go through this module — the backlog `LEGACY_IN_PLACE`
    holds. Tracked only: a gate another session has not committed yet is not
    this repository's gate, and a test whose verdict moved with a peer's
    working files would be the CL-156 hermeticity defect (measured 2026-10-12:
    two peers' untracked gates turned it red mid-work).

    `sources` (F21 / CL-275, 2026-10-17): a {repo-relative path: text}
    mapping read INSTEAD of the tree — a commit's blobs, before it lands
    (`commit_guard.census_regressions`) — as `record_writers` already takes."""
    import subprocess
    if sources is not None:
        texts = {rel.rsplit("/", 1)[-1]: s for rel, s in sources.items()
                 if rel.startswith("scripts/mc_") and rel.endswith(".py")
                 and "/" not in rel[len("scripts/"):]}
        paths = None
    else:
        r = subprocess.run(["git", "ls-files", "scripts/mc_*.py"], cwd=str(repo),
                           capture_output=True, text=True)
        paths = ([pathlib.Path(repo, n) for n in r.stdout.split()] if r.returncode == 0
                 else list(pathlib.Path(repo, "scripts").glob("mc_*.py")))
        texts = {p.name: p for p in paths if p.exists()}
    out = []
    for name in sorted(texts):
        s = (texts[name] if paths is None
             else texts[name].read_text(encoding="utf-8", errors="replace"))
        p = pathlib.PurePosixPath("scripts", name)
        if "artifacts" not in s:
            continue
        # CL-235 (F66 second fold, 2026-10-14): the unit is the WRITE SITE,
        # not the file. Naming this module used to exempt the whole gate, so
        # one in-place write beside a migrated one was unseen. A gate is in
        # the backlog while it has a site not READ and declared in
        # `NON_RECORD_SITES`; its calls into this module are not sites
        # (`_WRITES` does not match them).
        # CL-303 (2026-10-17): read through `_declared`, the widened census's
        # own reader, so a gate declared under its repo-relative key quiets
        # BOTH censuses. Before, this read the bare name only and the two
        # tests disagreed on one declaration.
        declared = _declared(f"scripts/{p.name}")
        if any(text not in declared for _, text in write_sites(s)):
            out.append(p.name)
    return out


def write_sites(source: str) -> List[tuple]:
    """(line number, stripped line text) for each line where `_WRITES` finds
    an in-place write — the census's unit since CL-235. Not a site: a match
    inside a comment (a struck write quoted as history), and a `json.dump`
    whose stream on that line is `sys.stdout` or `sys.stderr` (it writes no
    file). Where the source does not tokenize, comments are not told apart
    and every match counts: the census errs toward counting."""
    import io
    import tokenize
    comment_at = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT:
                comment_at[tok.start[0]] = tok.start[1]
    except (tokenize.TokenError, IndentationError, SyntaxError):
        comment_at = {}
    out = []
    for n, line in enumerate(source.splitlines(), 1):
        for m in _WRITES.finditer(line):
            if n in comment_at and m.start() >= comment_at[n]:
                continue
            if m.group(0) == "json.dump(" and _STD_STREAM.search(line, m.end()):
                continue
            out.append((n, line.strip()))
            break
    return out


_STD_STREAM = __import__("re").compile(r",\s*sys\.(?:stdout|stderr)\b")


def stale_site_declarations(repo: Union[str, os.PathLike] = REPO) -> List[str]:
    """`NON_RECORD_SITES` entries that match no write site in their gate — a
    declaration that suppresses nothing. Hu, Wang, Rubin & Pradel (A, FSE
    2025) found "50.8% of all suppressions do not affect any warning" and that
    one covering "a line, block, or file ... may unintentionally hide warnings
    introduced after the suppression itself"; a stale entry is refused so it
    cannot wait for a new write that happens to have the same text."""
    out = []
    for gate, sites in sorted(NON_RECORD_SITES.items()):
        # CL-390 (F66, 2026-10-26): the key is read by `declaration_path`, the
        # ONE reading `_declared` also derives from. Before, this line read every
        # slash-less key as `scripts/<key>` while `_declared` read a root file
        # under its bare name, so a root writer's only quieting key read here as
        # "the gate is gone".
        rel, why = declaration_path(gate)
        if rel is None:
            out.append(f"{gate}: {why}")
            continue
        p = pathlib.Path(repo, rel)
        if not p.exists():
            out.append(f"{gate}: the gate is gone")
            continue
        src = p.read_text(encoding="utf-8", errors="replace")
        # CL-255: a declaration may name a site only the widened census sees.
        have = {t for _, t in write_sites(src)} | {t for _, t in record_sites(src)}
        out.extend(f"{gate}: {t}" for t in sorted(sites) if t not in have)
    return out


# ---------------------------------------------------------------------------
# CL-255 (F66, 2026-10-15): the census's REACH. `in_place_writers` reads only
# `scripts/mc_*.py` files that name the artifacts folder, by `_WRITES`'s four
# verbs, so a writer anywhere else, a record path handed in by argv, a
# `Path.open("w")` or a copy/replace onto a record, and a gate whose record is
# its stdout redirected by hand all reach a committed record unseen. The old
# census and its test are left exactly as they are; this one is wider on all
# three axes and keeps its own backlog. Research note
# `research/R-CL255-census-reach.md`; gate `scripts/mc_cl255_census_reach.py`.
# ---------------------------------------------------------------------------

#: Write forms `_WRITES` does not match that can REPLACE a file: a path's own
#: `open` in a replacing mode, and the destination of a copy, move, replace or
#: rename. Append mode is the sanctioned route for an append-only folder
#: (`record_change` reads an append as kept) and exclusive create ("x") cannot
#: replace, so neither is a site.
_RECORD_VERBS = __import__("re").compile(
    r"""\.open\(\s*["'](?:w|wb|w\+|r\+|rb\+)["']|shutil\.(?:copy\w*|move)\(|os\.(?:replace|rename)\(""")

#: A record path written in a source: the artifacts folder followed by a file
#: name with a record's extension.
_RECORD_PATH = __import__("re").compile(r"""artifacts[/\\][\w./\\{}%-]*\.(?:json|jsonl|csv|md|txt)\b""")
_STDOUT_JSON = __import__("re").compile(r"""json\.dump\([^\n]*sys\.stdout|print\(\s*json\.dumps\(""")
#: An output verb on the docstring line that names the record (fixed before the
#: gate ran: "record" is not one — "on the record" is prose, not an output).
_OUTPUT_VERB = __import__("re").compile(r"""\b(?:output|outputs|writes|written|write)\b|>""", __import__("re").I)
_ROUTED = __import__("re").compile(r"""\b(?:write_record|write_record_set|write_report)\(""")


def record_sites(source: str) -> List[tuple]:
    """(line, stripped text) per line holding a replacing write: `write_sites`,
    the lines `_RECORD_VERBS` matches, and every replacing write CALL the
    syntax tree holds (`_write_calls`) - the tree sees an `open(` whose path
    has its own parentheses, which the line pattern cannot (measured: F70's
    `--out` write at ad56d74). One per line; `write_sites`' exclusions hold (a
    match inside a comment; a `json.dump` to a standard stream)."""
    import io
    import tokenize
    comment_at = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT:
                comment_at[tok.start[0]] = tok.start[1]
    except (tokenize.TokenError, IndentationError, SyntaxError):
        comment_at = {}
    lines = source.splitlines()
    out = dict(write_sites(source))
    for n, line in enumerate(lines, 1):
        if n in out:
            continue
        for m in _RECORD_VERBS.finditer(line):
            if n in comment_at and m.start() >= comment_at[n]:
                continue
            out[n] = line.strip()
            break
    calls, quiet = _write_calls(source)
    for n, v in calls.items():
        if v != "elsewhere" and n not in out and 0 < n <= len(lines):
            out[n] = lines[n - 1].strip()
    for n, v in calls.items():
        if v == "elsewhere":
            out.pop(n, None)
    for n in quiet:
        if calls.get(n) is None:
            out.pop(n, None)
    return sorted(out.items())


def argv_path_lines(source: str) -> set:
    """Lines holding a replacing write call whose PATH argument is built from
    the command line: `sys.argv`, an attribute of a `parse_args()` result, or
    a name assigned (anywhere in the module, to a fixpoint) from either. Only
    the path is read - a namespace value written as DATA (`{"seed": a.seed}`)
    is not a path. Scope-insensitive, so it over-reaches rather than misses.
    NOT followed, measured by the gate: a path returned from a function, and a
    namespace handed to a function as a parameter (research note section 1)."""
    return {n for n, v in _write_calls(source)[0].items() if v == "argv"}


#: Callables and attributes that only BUILD a path from their inputs: a path
#: made of them and of literals that never name the folder is "elsewhere".
_PATH_CALLS = frozenset(("Path", "PurePath", "join", "expanduser", "abspath", "dirname", "realpath",
                         "normpath", "fspath", "str", "home", "resolve", "joinpath", "with_suffix",
                         "with_name", "absolute", "expandvars", "cwd", "getcwd"))
_PATH_ATTRS = frozenset(("parent", "parents", "name", "stem", "suffix"))


def _write_calls(source: str):
    """({line: verdict}, quiet) for every replacing write call in the syntax
    tree - `open(p, mode)` and `p.open(mode)` in a mode with w or +,
    `p.write_text` / `p.write_bytes`, and the destination of `shutil.copy`,
    `copy2`, `copyfile`, `move`, `os.replace` and `os.rename`. A verdict is
    "argv" (the path comes from the command line), "elsewhere" (it resolves,
    through every assignment to every name in it, to literals and path
    operations only, none naming the artifacts folder) or "maybe" (anything
    else - an unresolved or imported name, a parameter, an attribute of an
    object, any other call). `quiet` holds the lines of a `json.dump` whose
    stream is a name bound to an `open` that is no site or is "elsewhere": the
    `open` line speaks for it. Empty when the source does not parse."""
    import ast
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}, set()
    ns = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and \
                isinstance(n.value.func, ast.Attribute) and \
                n.value.func.attr in ("parse_args", "parse_known_args"):
            for t in n.targets:
                for e in (t.elts if isinstance(t, ast.Tuple) else [t]):
                    if isinstance(e, ast.Name):
                        ns.add(e.id)
    assigned, params, taint_from, path_imports = {}, set(), {}, set()

    def unresolved(target):
        for e in ast.walk(target):
            if isinstance(e, ast.Name):
                assigned.setdefault(e.id, []).append(None)

    for n in ast.walk(tree):
        if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and n.value is not None:
            targets = n.targets if isinstance(n, ast.Assign) else [n.target]
            for t in targets:
                if isinstance(t, ast.Name):
                    assigned.setdefault(t.id, []).append(n.value)
                else:
                    unresolved(t)
                for e in ast.walk(t):
                    # taint over-reaches: `cfg.p = a.out` taints `cfg`
                    if isinstance(e, ast.Name):
                        taint_from.setdefault(e.id, []).append(n.value)
        elif isinstance(n, (ast.For, ast.AsyncFor, ast.comprehension)):
            unresolved(n.target)
        elif isinstance(n, ast.NamedExpr):
            unresolved(n.target)
        elif isinstance(n, ast.withitem) and n.optional_vars is not None:
            unresolved(n.optional_vars)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for al in n.names:
                bound = (al.asname or al.name).split(".")[0]
                # the path modules themselves resolve; any other import does not
                path_module = (isinstance(n, ast.Import) and al.name.split(".")[0] in ("os", "pathlib")
                               and al.asname is None) or \
                    (isinstance(n, ast.ImportFrom) and n.module in ("pathlib", "os", "os.path")
                     and al.name in ("Path", "PurePath", "path", "join") and al.asname is None)
                if path_module:
                    path_imports.add(bound)
                else:
                    assigned.setdefault(bound, []).append(None)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for arg in ast.walk(n.args):
                if isinstance(arg, ast.arg):
                    params.add(arg.arg)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            assigned.setdefault(n.name, []).append(None)
    tainted = set()

    def dirty(e) -> bool:
        for x in ast.walk(e):
            if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and (
                    x.value.id in ns or (x.value.id == "sys" and x.attr == "argv")):
                return True
            if isinstance(x, ast.Name) and x.id in tainted:
                return True
        return False

    grew = True
    while grew:
        grew = False
        for name, values in taint_from.items():
            if name not in tainted and any(dirty(v) for v in values):
                tainted.add(name)
                grew = True

    def elsewhere(e, seen=frozenset()) -> bool:
        if isinstance(e, ast.Constant):
            return not (isinstance(e.value, str) and "artifacts" in e.value)
        if isinstance(e, ast.Name):
            if e.id == "__file__":
                return True
            # a path module resolves only where this source imports it as one
            if e.id in path_imports and e.id not in assigned and e.id not in params:
                return True
            if e.id in seen or e.id in params or e.id in ns or e.id not in assigned:
                return False
            return all(v is not None and elsewhere(v, seen | {e.id}) for v in assigned[e.id])
        if isinstance(e, ast.JoinedStr):
            return all(elsewhere(v, seen) for v in e.values)
        if isinstance(e, ast.FormattedValue):
            return elsewhere(e.value, seen)
        if isinstance(e, ast.BinOp) and isinstance(e.op, (ast.Div, ast.Add, ast.Mod)):
            return elsewhere(e.left, seen) and elsewhere(e.right, seen)
        if isinstance(e, ast.Attribute):
            if e.attr in _PATH_ATTRS or e.attr in _PATH_CALLS or e.attr == "path":
                return elsewhere(e.value, seen)
            return False
        if isinstance(e, ast.Subscript):
            return elsewhere(e.value, seen) and elsewhere(e.slice, seen)
        if isinstance(e, ast.Call):
            f = e.func
            name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else None)
            if name not in _PATH_CALLS:
                return False
            if isinstance(f, ast.Attribute) and not elsewhere(f.value, seen):
                return False
            return all(elsewhere(x, seen) for x in e.args) and \
                all(elsewhere(k.value, seen) for k in e.keywords)
        return False

    def mode_of(call, pos):
        if len(call.args) > pos and isinstance(call.args[pos], ast.Constant):
            return call.args[pos].value
        for k in call.keywords:
            if k.arg == "mode" and isinstance(k.value, ast.Constant):
                return k.value.value
        return "r"

    def replacing(mode) -> bool:
        return isinstance(mode, str) and ("w" in mode or "+" in mode)

    rank = {"elsewhere": 0, "maybe": 1, "argv": 2}
    # F98 / CL-336 (2026-10-20): `durable_replace.write_text(dest, ...)` names
    # its DESTINATION first; the receiver is the module, not a path. Read as a
    # `Path.write_text` it resolved to "maybe" (an imported name) and counted
    # every migrated store write as a new record writer.
    durable = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
               for a in n.names if a.name == "durable_replace"}
    out = {}
    for c in ast.walk(tree):
        if not isinstance(c, ast.Call):
            continue
        f, path = c.func, None
        if isinstance(f, ast.Name) and f.id == "open" and c.args:
            if replacing(mode_of(c, 1)):
                path = c.args[0]
        elif isinstance(f, ast.Attribute):
            if f.attr in ("write_text", "write_bytes", "write_json") and \
                    isinstance(f.value, ast.Name) and f.value.id in durable:
                path = c.args[0] if c.args else None
            elif f.attr in ("write_text", "write_bytes"):
                path = f.value
            elif f.attr == "open" and replacing(mode_of(c, 0)):
                path = f.value
            elif f.attr in ("copy", "copy2", "copyfile", "move", "replace", "rename") \
                    and isinstance(f.value, ast.Name) and f.value.id in ("shutil", "os") and len(c.args) > 1:
                path = c.args[1]
        if path is None:
            continue
        v = "argv" if dirty(path) else ("elsewhere" if elsewhere(path) else "maybe")
        if rank[v] > rank.get(out.get(c.lineno), -1):
            out[c.lineno] = v
    quiet_streams = set()
    for n in ast.walk(tree):
        pairs = []
        if isinstance(n, ast.withitem) and isinstance(n.optional_vars, ast.Name):
            pairs.append((n.optional_vars.id, n.context_expr))
        elif isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            pairs.append((n.targets[0].id, n.value))
        for name, call in pairs:
            if isinstance(call, ast.Call) and (getattr(call.func, "id", None) == "open"
                                               or getattr(call.func, "attr", None) == "open"):
                if out.get(call.lineno) in (None, "elsewhere"):
                    quiet_streams.add(name)
    quiet = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "dump" and \
                len(n.args) > 1 and isinstance(n.args[1], ast.Name) and n.args[1].id in quiet_streams:
            quiet.add(n.lineno)
    return out, quiet


def _tracked_py(repo) -> List[str]:
    import subprocess
    r = subprocess.run(["git", "ls-files", "*.py"], cwd=str(repo), capture_output=True, text=True)
    if r.returncode != 0:
        return []
    return [f for f in r.stdout.split()
            if not f.startswith(("tests/", "legend/", "legacy/", "artifacts/"))]


def _sources(repo, sources):
    """(repo-relative path, text) pairs: the tracked tree read from disk, or
    a given mapping (a commit's blobs, a planted world) under the same
    scope rule."""
    if sources is not None:
        for rel in sorted(sources):
            if not rel.startswith(("tests/", "legend/", "legacy/", "artifacts/")) and rel.endswith(".py"):
                yield rel, sources[rel]
        return
    for rel in _tracked_py(repo):
        p = pathlib.Path(repo, rel)
        if p.exists():
            yield rel, p.read_text(encoding="utf-8", errors="replace")


#: What the census never reads (`_sources`' scope rule), so a declaration that
#: resolves under one of them suppresses nothing.
_OUT_OF_CENSUS = ("tests/", "legend/", "legacy/", "artifacts/")


def declaration_path(key: str) -> Tuple[Optional[str], str]:
    """The ONE reading of a `NON_RECORD_SITES` key (CL-390, F66, 2026-10-26):
    (the repo-relative path it declares, "") or (None, why it declares none).

    * a key with a slash is repo-relative (CL-255's census reads every folder);
    * a bare `mc_*` key is the old census's spelling of `scripts/<key>`
      (CL-235, kept: CL-303 pins it);
    * any other bare key is a file at the repository ROOT (`conftest.py`);
    * `./<name>` anchors a root file whose bare name would read as the legacy
      `scripts/` spelling, as git anchors a pattern at the root with a leading
      slash (gitignore(5)); spelt `./` because `pathlib` reads a leading `/`
      as the drive root on Windows.

    A key that names no file the census reads (absolute, `..`, a backslash, a
    folder `_sources` skips, not `.py`) resolves to None: it suppresses
    nothing, so `stale_site_declarations` refuses it by the same rule as a
    site that matches nothing (Hu et al., FSE 2025). `_declared` derives from
    this function, so the two readers cannot name different files."""
    if not key or "\\" in key or key.startswith("/") or ":" in key:
        return None, "not a repo-relative path"
    if key.startswith("./"):
        rel = key[2:]
        if not rel or "/" in rel:
            return None, "./ anchors a ROOT file only"
    elif "/" in key:
        rel = key
    elif key.startswith("mc_"):
        rel = f"scripts/{key}"
    else:
        rel = key
    parts = rel.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return None, "not a normal repo-relative path"
    if rel.startswith(_OUT_OF_CENSUS) or not rel.endswith(".py"):
        return None, "names a file the census never reads"
    return rel, ""


def _declared(rel: str) -> dict:
    """A file's declarations: every key whose `declaration_path` is `rel` —
    its repo-relative path, a `scripts/mc_*.py` gate's bare name (the old
    census's key), and `./<name>` for a root file (CL-390)."""
    d = {}
    for key in sorted(NON_RECORD_SITES):
        if declaration_path(key)[0] == rel:
            d.update(NON_RECORD_SITES[key])
    return d


def record_writers(repo: Union[str, os.PathLike] = REPO, sources=None) -> List[str]:
    """TRACKED non-test sources, anywhere in the repository, with a write site
    no declaration covers and that can reach a record: every `record_sites`
    site of a source that names the artifacts folder, and the
    `argv_path_lines` sites of any other (a path from the command line can be
    the folder whatever the source says). Repo-relative paths; tracked only,
    for the reason `in_place_writers` gives (CL-156). Not read: `tests/`,
    `legend/`, `legacy/`, and sources committed UNDER the artifacts folder,
    which are records themselves and are never edited (research note §2)."""
    out = []
    for rel, s in _sources(repo, sources):
        declared = _declared(rel)
        if "artifacts" in s:
            sites = record_sites(s)
        else:
            argv = argv_path_lines(s)
            if not argv:
                continue
            lines = s.splitlines()
            sites = [(n, lines[n - 1].strip()) for n in sorted(argv)]
        if any(t not in declared for _, t in sites):
            out.append(rel)
    return out


def redirect_records(repo: Union[str, os.PathLike] = REPO, sources=None) -> List[str]:
    """TRACKED sources whose record exists only as their STDOUT redirected
    into the artifacts folder by hand: a module DOCSTRING line that names a
    record path under the folder beside an output verb, a JSON dump to
    stdout, no file written at a site, and nothing called in this module. A shell `>` truncates the file it names
    (POSIX Shell Command Language §2.7.2), so a re-run with the same redirect
    replaces the record; no write site exists to declare, which is why this is
    its own list (R-F66b-3 keeps a stdout dump from being a site)."""
    out = []
    for rel, s in _sources(repo, sources):
        if not (_STDOUT_JSON.search(s) and not _ROUTED.search(s) and not record_sites(s)):
            continue
        if any(_RECORD_PATH.search(l) and _OUTPUT_VERB.search(l)
               for l in _module_doc(s).splitlines()):
            out.append(rel)
    return out


#: The writers the widened census counts, MEASURED 2026-10-15 on HEAD 65a9f23's
#: blobs plus this act's own two files by `record_writers` (220 sources: every
#: `LEGACY_IN_PLACE` gate under its repo path, and 96 the old census never read).
#: A backlog of LEADS, not of proven rewriters (research note section 3 measured
#: 12 of 22 sampled new members able to write under the folder). It may only
#: SHRINK: `tests/test_cl255_census_reach.py` fails on a source that joins it and
#: on one that has left it.
#: Dated 2026-11-17 (F53 / CL-747, session A10): `scenarios/gate_artifact.py`
#: LEFT the set: its writer now goes through `durable_replace.write_text`.
#: Dated 2026-12-23 (F66 / CL-1561, session A2): `scripts/fix_blast.py` LEFT the
#: set: its record goes through `write_record` and its one other site (a
#: scratch tarball) is declared in NON_RECORD_SITES.
LEGACY_RECORD_WRITERS = frozenset((
    'adaptive_apex/alerts/ask.py', 'adaptive_apex/config.py', 'adaptive_apex/governance/evidence_snapshot.py',
    'adaptive_apex/governance/gate_report.py', 'adaptive_apex/governance/live_stores.py', 'adaptive_apex/health/backfill.py',
    'adaptive_apex/health/benchmark.py', 'adaptive_apex/health/checkers/architecture.py', 'adaptive_apex/research/pool_witness.py',
    'adaptive_apex/run_strategy_tester.py', 'adaptive_apex/runtime/cross_asset_panel.py', 'adaptive_apex/runtime/reconcile.py',
    'adaptive_apex/scenarios/apex_harness.py', 'adaptive_apex/scenarios/apex_harness_m11.py',
    'scripts/break_broker_paper_twin.py', 'scripts/break_impact_answer.py', 'scripts/break_invariance_depth.py',
    'scripts/break_paper_cost_fix.py', 'scripts/break_paper_defects_3_to_13.py', 'scripts/break_t1_paper.py',
    'scripts/build_breadth_series.py', 'scripts/build_cross_asset_panel.py', 'scripts/counterfactual_cost_rejudge.py',
    'scripts/daemon_manager.py', 'scripts/derive_cl65_sesoi.py', 'scripts/derive_intraday_spread_profile.py',
    'scripts/emit_register_rows.py', 'scripts/extract_arch_sections.py', 'scripts/extract_milestone_dependencies.py',
    'scripts/f23_race_triangle.py', 'scripts/fetch_and_screen_named_instruments.py', 'scripts/fetch_constituent_volume.py',
    'scripts/mc_ai_governance_compare.py', 'scripts/mc_alert_value.py',
    'scripts/mc_alerts.py', 'scripts/mc_allocator_learning.py', 'scripts/mc_append_only_monitor.py',
    'scripts/mc_ask_dialogue.py', 'scripts/mc_ask_plants.py', 'scripts/mc_bar_latency_edge.py',
    'scripts/mc_barclose.py', 'scripts/mc_boundary_owner.py', 'scripts/mc_breadth_rulings.py',
    'scripts/mc_breadth_target_ratchet.py', 'scripts/mc_bucket_concentration.py', 'scripts/mc_cache_pair_write.py',
    'scripts/mc_capital_basis.py', 'scripts/mc_capital_formulation_breaktest.py', 'scripts/mc_cell_prediction.py',
    'scripts/mc_cited_values.py', 'scripts/mc_cl118_rejudge_ids.py', 'scripts/mc_cl123_regime_loops.py',
    'scripts/mc_cl134_salted_seeds.py', 'scripts/mc_cl136_shuffle_plant.py', 'scripts/mc_cl140_holdout_discipline.py',
    'scripts/mc_cl163_promotion_judge_check.py', 'scripts/mc_cl167_live_stores.py', 'scripts/mc_cl172_frozen_stop.py',
    'scripts/mc_cl172_retire_option.py', 'scripts/mc_cl196_ledger_raises.py', 'scripts/mc_cl199_forward_stopout.py',
    'scripts/mc_cl230_kill_switch_missing_file.py', 'scripts/mc_cl251_switch_observers.py', 'scripts/mc_cl30_martingale_shape.py',
    'scripts/mc_cl39_data_gate_breaktest.py', 'scripts/mc_cl40_attribution_breaktest.py', 'scripts/mc_cl41_required_depth.py',
    'scripts/mc_cl41_tiered_park.py', 'scripts/mc_cl65_sesoi_v2.py', 'scripts/mc_cl88_pool_witness.py',
    'scripts/mc_closure_chain.py', 'scripts/mc_cluster_intake.py', 'scripts/mc_cluster_status.py',
    'scripts/mc_commit_route.py', 'scripts/mc_component_grade.py', 'scripts/mc_component_vetting.py',
    'scripts/mc_connectivity.py', 'scripts/mc_cost_by_instrument_and_size.py', 'scripts/mc_cost_corrections.py',
    'scripts/mc_cost_wiring_proposal.py', 'scripts/mc_data_requirement_key.py', 'scripts/mc_data_thresholds.py',
    'scripts/mc_decay_pooled.py', 'scripts/mc_decay_predictors.py', 'scripts/mc_diagnosability.py',
    'scripts/mc_discrimination.py', 'scripts/mc_door_record.py', 'scripts/mc_drill_compliance.py',
    'scripts/mc_edge_hunt.py', 'scripts/mc_edge_hunting.py', 'scripts/mc_edge_screen.py',
    'scripts/mc_edge_screen_shapes.py', 'scripts/mc_edge_screen_shapes3.py', 'scripts/mc_effective_n_floor.py',
    'scripts/mc_exception_handling.py', 'scripts/mc_f02_gates.py', 'scripts/mc_f04_rulings.py',
    'scripts/mc_f06_trial_slots.py', 'scripts/mc_f10_rulings.py', 'scripts/mc_f11_regime_modules.py',
    'scripts/mc_f18_statistical_policy.py', 'scripts/mc_f21_governance_tooling.py', 'scripts/mc_f22_harness_hygiene.py',
    'scripts/mc_f23_testing_engine.py', 'scripts/mc_f25_cited_rulings.py', 'scripts/mc_f28_live_path.py',
    'scripts/mc_f30_lens_reach.py', 'scripts/mc_f33_cross_asset_panel.py', 'scripts/mc_f40_cross_asset_scales.py',
    'scripts/mc_f41_struck_heading_parse.py', 'scripts/mc_f44_merged_correction.py', 'scripts/mc_f45_citation_paths.py',
    'scripts/mc_f46_register_shape.py', 'scripts/mc_f48_cited_evidence.py', 'scripts/mc_f49_windowed_rho.py',
    'scripts/mc_f51_register_order_eol.py', 'scripts/mc_f52_executor_writes.py', 'scripts/mc_f53_milestone_score.py',
    'scripts/mc_f54_opportunity_stage.py', 'scripts/mc_f55_order_admission.py', 'scripts/mc_f56_done_credit.py',
    'scripts/mc_f58_live_stores.py', 'scripts/mc_f58_ratified_followups.py', 'scripts/mc_f59_regime_proposals.py',
    'scripts/mc_f60_regime_window.py', 'scripts/mc_f63_execution_delay.py', 'scripts/mc_f77_breadth_schedule.py',
    'scripts/mc_family_collinearity.py', 'scripts/mc_fault_fix_loop.py', 'scripts/mc_fault_to_fix_loop.py',
    'scripts/mc_fit_arms.py', 'scripts/mc_fix_loop_detector.py', 'scripts/mc_forgets_correctly.py',
    'scripts/mc_forward_exposure.py', 'scripts/mc_gap_escalation.py', 'scripts/mc_gate_power_ceiling.py',
    'scripts/mc_governance_balance.py', 'scripts/mc_governance_interval.py', 'scripts/mc_hunt_by_shape.py',
    'scripts/mc_joint_signal_replay.py', 'scripts/mc_joint_signal_replay_v2.py', 'scripts/mc_judge_fill_cost_configs.py',
    'scripts/mc_judgement_audit.py', 'scripts/mc_live_edge_monitor.py', 'scripts/mc_optimal_loss_tolerance.py',
    'scripts/mc_order_races.py', 'scripts/mc_per_strategy_limits.py', 'scripts/mc_pilot_trade_unit.py',
    'scripts/mc_pit_replay.py', 'scripts/mc_portfolio_risk_thresholds.py', 'scripts/mc_position_sync.py',
    'scripts/mc_prior_ratchet.py', 'scripts/mc_prior_update.py', 'scripts/mc_question_proof.py',
    'scripts/mc_reading_breaks.py', 'scripts/mc_reading_breaks2.py', 'scripts/mc_regime_lag_statistic.py',
    'scripts/mc_register_row_shape.py', 'scripts/mc_roll_identification.py', 'scripts/mc_rulings_queue.py',
    'scripts/mc_screen_core.py', 'scripts/mc_sharpe_serial.py', 'scripts/mc_sign_aware_flip.py',
    'scripts/mc_size_by_evidence.py', 'scripts/mc_spawn_provenance.py', 'scripts/mc_splice_seam_repair.py',
    'scripts/mc_strategy_risk_fit.py', 'scripts/mc_throttle_reliability.py', 'scripts/mc_uu_cue.py',
    'scripts/mc_uu_finder.py', 'scripts/mc_uu_none_path.py', 'scripts/mc_uu_none_path_real.py',
    'scripts/mc_wave_claims.py', 'scripts/measure_barclose.py', 'scripts/measure_boundary_sites.py',
    'scripts/measure_cache_write.py', 'scripts/measure_creation_funnel_by_gate.py', 'scripts/measure_door_record.py',
    'scripts/measure_execution_delay.py', 'scripts/measure_f01_permutation_null.py', 'scripts/measure_f01_validators.py',
    'scripts/measure_f48_cited_evidence_history.py', 'scripts/measure_loop_main_stages.py', 'scripts/measure_pilot_trade_unit.py',
    'scripts/measure_pit_replay.py', 'scripts/measure_register_row_shape.py', 'scripts/measure_screen_core.py',
    'scripts/measure_spawn_provenance.py', 'scripts/plant_buckets.py', 'scripts/plant_strategies.py',
    'scripts/prove_door_record_live.py', 'scripts/purge_baseline_nonobservations.py', 'scripts/rebase_alive_baselines_to_spacing.py',
    'scripts/rebuild_breadth_pit.py', 'scripts/run_module_selftest.py', 'scripts/run_presample_rejudge.py',
    'scripts/supersede_duplicate_orders.py', 'tools/data_acts.py', 'tools/data_gaps.py',
    'tools/fold_pending/F08_apply_fold.py', 'tools/fold_pending/F08_cl254_cl269_fold.py', 'tools/fold_pending/F08_ratified_limits_L64.py',
    'tools/fold_pending/F46_apply_fold.py', 'tools/fold_pending/F53_apply_fold.py', 'tools/fold_pending/L02_apply_fold.py',
    'tools/fold_pending/L03_apply_fold.py', 'tools/fold_pending/L04_apply_fold.py', 'tools/fold_pending/L05_apply_fold.py',
    'tools/fold_pending/L06_apply_fold.py', 'tools/fold_pending/L07_apply_fold.py', 'tools/fold_pending/L08_apply_fold.py',
    'tools/fold_pending/L19_apply_fold.py', 'tools/fold_pending/L29_apply_fold.py', 'tools/fold_pending/L31_apply_fold.py',
    'tools/fold_pending/L34_apply_fold.py', 'tools/r24_run_gates.py', 'tools/register_order.py',
    'tools/sectiongraph.py',
))
#: The redirect-only gates, MEASURED the same way (2); same rule.
LEGACY_REDIRECT_RECORDS = frozenset((
    'scripts/mc_uu_regime_target.py', 'scripts/mc_uu_shuffle.py',
))


def _module_doc(source: str) -> str:
    import ast
    try:
        return ast.get_docstring(ast.parse(source)) or ""
    except SyntaxError:
        return ""


#: The gates that still write in place, MEASURED 2026-10-12 by `in_place_writers`
#: after this act's migration (124 of 207 `scripts/mc_*.py`). A backlog,
#: not a licence: it may only SHRINK — `tests/test_artifact_records.py` fails
#: on a gate that joins it and on one that has left it. The nightly
#: `HC.arch.artifact_records` sees any of them that does rewrite a record.
LEGACY_IN_PLACE = frozenset((
    "mc_ai_governance_compare.py", "mc_alert_value.py", "mc_alerts.py",
    "mc_append_only_monitor.py", "mc_ask_dialogue.py", "mc_bar_latency_edge.py",
    "mc_barclose.py", "mc_boundary_owner.py", "mc_breadth_rulings.py",
    "mc_breadth_target_ratchet.py", "mc_bucket_concentration.py", "mc_cache_pair_write.py",
    "mc_capital_basis.py", "mc_capital_formulation_breaktest.py", "mc_cell_prediction.py",
    "mc_cited_values.py", "mc_cl118_rejudge_ids.py", "mc_cl123_regime_loops.py",
    "mc_cl134_salted_seeds.py", "mc_cl136_shuffle_plant.py",
    "mc_cl140_holdout_discipline.py", "mc_cl163_promotion_judge_check.py",
    "mc_cl167_live_stores.py", "mc_cl172_frozen_stop.py", "mc_cl172_retire_option.py",
    "mc_cl196_ledger_raises.py", "mc_cl199_forward_stopout.py",
    "mc_cl39_data_gate_breaktest.py", "mc_cl40_attribution_breaktest.py",
    "mc_cl41_required_depth.py", "mc_cl41_tiered_park.py", "mc_cl65_sesoi_v2.py",
    "mc_cl88_pool_witness.py", "mc_closure_chain.py", "mc_cluster_status.py",
    "mc_commit_route.py", "mc_component_vetting.py", "mc_connectivity.py",
    "mc_cost_by_instrument_and_size.py", "mc_cost_corrections.py",
    "mc_cost_wiring_proposal.py", "mc_data_requirement_key.py", "mc_data_thresholds.py",
    "mc_decay_pooled.py", "mc_decay_predictors.py", "mc_diagnosability.py",
    "mc_discrimination.py", "mc_door_record.py", "mc_drill_compliance.py",
    "mc_edge_hunt.py", "mc_edge_hunting.py", "mc_edge_screen.py",
    "mc_edge_screen_shapes.py", "mc_exception_handling.py", "mc_f02_gates.py",
    "mc_f04_rulings.py", "mc_f06_trial_slots.py", "mc_f10_rulings.py",
    "mc_f11_regime_modules.py", "mc_f18_statistical_policy.py",
    "mc_f21_governance_tooling.py", "mc_f23_testing_engine.py", "mc_f25_cited_rulings.py",
    "mc_f28_live_path.py", "mc_f30_lens_reach.py", "mc_f33_cross_asset_panel.py",
    "mc_f40_cross_asset_scales.py", "mc_f41_struck_heading_parse.py",
    "mc_f44_merged_correction.py", "mc_f45_citation_paths.py", "mc_f46_register_shape.py",
    "mc_f48_cited_evidence.py", "mc_f49_windowed_rho.py", "mc_f51_register_order_eol.py",
    "mc_f53_milestone_score.py", "mc_f54_opportunity_stage.py", "mc_f55_order_admission.py",
    "mc_f56_done_credit.py", "mc_f59_regime_proposals.py", "mc_f60_regime_window.py",
    "mc_f63_execution_delay.py", "mc_family_collinearity.py", "mc_fault_fix_loop.py",
    "mc_fault_to_fix_loop.py", "mc_fit_arms.py", "mc_fix_loop_detector.py",
    "mc_forgets_correctly.py", "mc_forward_exposure.py", "mc_gate_power_ceiling.py",
    "mc_governance_balance.py", "mc_governance_interval.py", "mc_hunt_by_shape.py",
    "mc_joint_signal_replay.py", "mc_joint_signal_replay_v2.py",
    "mc_judge_fill_cost_configs.py", "mc_judgement_audit.py", "mc_live_edge_monitor.py",
    "mc_optimal_loss_tolerance.py", "mc_order_races.py", "mc_per_strategy_limits.py",
    "mc_pilot_trade_unit.py", "mc_pit_replay.py", "mc_portfolio_risk_thresholds.py",
    "mc_position_sync.py", "mc_prior_ratchet.py", "mc_prior_update.py",
    "mc_question_proof.py", "mc_reading_breaks.py", "mc_reading_breaks2.py",
    "mc_regime_lag_statistic.py", "mc_register_row_shape.py", "mc_rulings_queue.py",
    "mc_screen_core.py", "mc_sharpe_serial.py", "mc_sign_aware_flip.py",
    "mc_size_by_evidence.py", "mc_spawn_provenance.py", "mc_splice_seam_repair.py",
    "mc_strategy_risk_fit.py", "mc_throttle_reliability.py", "mc_uu_cue.py",
    "mc_uu_none_path.py", "mc_uu_none_path_real.py", "mc_wave_claims.py",
))

#: Migrated by F66 because HISTORY caught each rewriting its committed dict
#: record (research/R-F66-artifact-records.md §1: 6 swept by 346b10c, 7 re-run in their own act). The four that
#: accumulate a JSON list (`prev + [run]`) are appends and were left alone.
MIGRATED_F66 = (
    "mc_cl132_sitting_route.py", "mc_cost_model_false_negatives.py",
    "mc_cost_sensitivity.py", "mc_design_absence.py", "mc_f01_selection_overfit.py",
    "mc_f36_stage_report_notes.py", "mc_f50_forward_judge.py", "mc_fault_intake.py",
    "mc_orchestration.py", "mc_shadow_proposals.py", "mc_size_verdict.py",
    "mc_tiered_cost_pass_rate.py", "mc_two_log_register.py",
)


#: Migrated by the F66 second fold (2026-10-14): the five gates committed after
#: the first fold that JOINED the backlog rewriting a dated record in place
#: (mode "w"); each now goes through `write_record` with byte-identical text.
#: The four other joiners were census false positives: two `json.dump` to
#: stdout (no longer sites at all) and two exclusive creates (declared below).
MIGRATED_F66B = (
    "mc_f03_data_gate.py", "mc_f04_provisional.py", "mc_f04_shape_map.py",
    "mc_f13_breadth.py", "mc_f64_return_units.py",
)

#: CL-235 (F66 second fold, 2026-10-14): write sites READ one by one and found
#: to target no record (research note section 1). Keyed by the site's stripped
#: line text, so an EDITED site is a new, undeclared one and returns its gate
#: to the backlog until it is read again; an entry that matches no site fails
#: `stale_site_declarations`. Generated from `write_sites` itself, never typed.
#: `mc_cl230_kill_switch_missing_file.py` and `mc_cl251_switch_observers.py`
#: (F73, committed during this fold at b64b435 and f5b865d) and
#: `mc_f70_data_acts.py`'s two fixture writes (F70, on prod-18's ask) and
#: `mc_f77_breadth_schedule.py`'s temp-estate dumps (F77) were read and declared
#: the same way. Two LIVE CL-235 instances this census found - an explicit --out
#: written in place beside a migrated default, in `mc_cl225_containment_fidelity.py`
#: and `mc_f77_breadth_schedule.py` - were fixed in this fold with their owners' word. Two sites with IDENTICAL text
#: share one declaration - a stated limit of the text key (research note §7).
NON_RECORD_SITES = {
    # F107 / CL-1238 (2026-12-25, A5): a standing loop's OS lock file. Opened append-binary only to hold a
    # byte lock for the process's life (account_lock's primitive); no byte is written to it, and the holder
    # record and refusal rows beside it go through durable_replace and locked_append, never under artifacts/
    'adaptive_apex/runtime/loop_lock.py': {
        'fh = open(self.lock_path, "a+b")':
            "a loop's lock file under <store>/daemon/loop_locks, opened only to hold a byte lock; nothing is written to it; never a record, never under artifacts/",
    },
    # F288 / CL-1233, CL-1325 (2026-12-24, A7): the config-schema gate writes each sampled mutation of the
    # shipped config into its own tempfile.TemporaryDirectory so RuntimePipeline can be built on it; the folder
    # is removed when the sample ends, and the record goes only through write_record
    'scripts/mc_f288_config_schema.py': {
        'p.write_text(yaml.safe_dump(cfg), encoding="utf-8")':
            "one sampled config mutation, inside the run's tempfile.TemporaryDirectory, removed with it; never a live store, never under artifacts/",
    },
    # F118 / CL-1666 (2026-12-24, A4): the T2 unknown-order gate's planted world cache. Each world's daily bar,
    # OHLCV and GBP cross are written into `<tmp>/cache`, where `run` makes tmp with tempfile.mkdtemp and removes
    # it after scoring (a test passes its own tmp_path); the record goes only through write_record
    'scripts/mc_cl536_t2_unknown_order.py': {
        '(folder / f"{safe}_daily.csv").write_text(':
            "one world's planted daily decision bar, inside the run's tempfile.mkdtemp cache folder, removed with it; never a live store, never under artifacts/",
        '(folder / f"{safe}_ohlcv.csv").write_text(':
            "one world's planted OHLCV for the auction cap, inside the run's tempfile.mkdtemp cache folder; never a live store, never under artifacts/",
        '(folder / "GBPUSD_FOREX_daily.csv").write_text("date,close\\n2020-01-01,1.0\\n", encoding="utf-8")':
            "one world's planted GBP cross at parity, inside the run's tempfile.mkdtemp cache folder; never a live store, never under artifacts/",
    },
    # F280 / CL-1129 O2 (2026-12-23, A2): the one `.env` writer. It targets the live tree's untracked credential
    # file (or a path a caller names), never a record and never under artifacts/; refused under a test
    'adaptive_apex/secret_env.py': {
        'durable_replace.write_bytes(p, (nl.join(out) + nl).encode("utf-8"))':
            "the credential file .env (gitignored, the live tree's or a caller-named path), one key set in place; never a record, never under artifacts/, refused under a test",
    },
    # F66 / CL-1561 (2026-12-23, A2): the blast's git-archive tarball, written inside the tempfile.mkdtemp
    # estate copy and removed once extracted; the blast record goes only through write_record (write_result)
    'scripts/fix_blast.py': {
        'with open(tar, "wb") as fh:':
            "the git-archive tarball of the BEFORE/AFTER revision, inside the blast's own tempfile.mkdtemp estate copy, removed after extraction; never a live store, never under artifacts/ (the record goes through write_record)",
    },
    # F70 / R-F70-S4-S5 (2026-12-21, A7): the wording gate's planted cache. Each world's split, daily and
    # sidecar file is written inside a tempfile.TemporaryDirectory removed after the world is read; the record
    # goes only through write_record
    'scripts/mc_f70_s4s5_wording.py': {
        '_dr.write_text(str(path), text, encoding=encoding)':
            "one planted world's cache file, inside the run's TemporaryDirectory, removed with it; never a live store, never under artifacts/",
    },
    # F204 / CL-1473 (2026-12-21, A6): the gate's temp roots. Each GLOBAL and scoped kill-switch file is written
    # inside a directory the run made with tempfile.mkdtemp and removed after scoring; the record goes only through
    # write_record, and the live tree is only read (scoped_states)
    'scripts/mc_rcl796_scoped_readings.py': {
        'sp.write_text(json.dumps({"enabled": False}), encoding="utf-8")':
            "one pair's scoped stop file, inside the run's tempfile.mkdtemp root, unlinked after the read; never a live store, never under artifacts/",
        '(tmp / "kill_switch.json").write_text(json.dumps({"enabled": True}), encoding="utf-8")':
            "the temp root's GLOBAL file, inside tempfile.mkdtemp, removed after scoring; never a live store, never under artifacts/",
        'gp.write_text(json.dumps({"enabled": True}), encoding="utf-8")':
            "M4's temp GLOBAL file, inside tempfile.mkdtemp, removed after scoring; never a live store, never under artifacts/",
        'K.scoped_path(gp, "INSTRUMENT", "BTC-USD.CC").write_bytes(b"{not json")':
            "M4's planted corrupted scoped file, inside tempfile.mkdtemp, removed after scoring; never a live store, never under artifacts/",
    },
    # F120 / CL-1476 (2026-12-21, A6): the gate's planted charter. M4's L.json and plant (c)'s duplicated store row
    # are written inside a tempfile.TemporaryDirectory removed after scoring; the record goes only through
    # write_record, and the live L.json and run store are only read
    'scripts/mc_rcl1476_headroom.py': {
        'dr.write_text(lp, json.dumps({"meta": {"seq": seq, "emitted_at": at}}))':
            "M4's planted L.json, inside the run's TemporaryDirectory, removed with it; never a live store, never under artifacts/",
        'dr.write_text(lp, bad)':
            "M4's torn or meta-less planted L.json, inside the run's TemporaryDirectory; never a live store, never under artifacts/",
        'dr.write_text(store, dup)':
            "plant (c)'s duplicated sample row, in the TemporaryDirectory's own store; never a live store, never under artifacts/",
    },
    # F211 / CL-1248 (2026-12-18, A6): the gate's planted progress ledgers. Each world's ledger, the empty
    # ledgers of a planted root, the 50 MB tail-read ledger and the alternating-tail ledger are written inside the
    # run's own tempfile.TemporaryDirectory and removed with it; the record is written only through write_record
    'scripts/mc_cl1248_loop_error.py': {
        'p.write_bytes(_ledger_bytes(rng, rng.randint(1, 400), rng.choice([.05, .3, .7, .95])))':
            "a planted world's progress ledger inside the run's TemporaryDirectory, unlinked after scoring; never under artifacts/",
        '(root / spec["progress"]).write_bytes(b"")':
            "a planted root's empty progress ledger inside the run's TemporaryDirectory; never under artifacts/",
        'with open(p, "wb") as fh:':
            "the planted 50 MB ledger (M5) and the alternating-tail ledger (M7), inside the run's TemporaryDirectory; never under artifacts/",
    },
    # F74 / CL-1457 (2026-12-15, A6): the standing-drafts tool's door JSON, one per drafted node, rewritten in
    # place under the live tree's data/governance/standing_drafts/ (durable_replace); a draft for the door, never a
    # record of a run, never under artifacts/. Its events go through locked_append
    'tools/standing_drafts.py': {
        'DR.write_text(str(live / DRAFTS_REL / f"{slug(d.node)}.json"),':
            "data/governance/standing_drafts/<node>.json, a door draft rewritten in place (durable_replace); never under artifacts/",
    },
    # F58 / CL-1423 (2026-12-11, A4): the gate's seeded throwaway repositories. Each world's stores and code.py are
    # written inside a directory the same function made with tempfile.mkdtemp, removed after scoring; the
    # record is written only through write_record
    'scripts/mc_cl1423_cache_walk.py': {
        'with open(os.path.join(d, rel), "wb") as fh:':
            "a world's store or cache file, inside its own tempfile.mkdtemp directory, removed after scoring; never under artifacts/",
        'with open(os.path.join(d, "code.py"), "wb") as fh:':
            "a world's code.py, inside its own tempfile.mkdtemp directory, removed after scoring; never under artifacts/",
    },
    # F130 / CL-1194 (2026-12-10, A4): the regime accuracy writer's one snapshot, replaced whole each run through
    # durable_replace; read by health check c19 as the CURRENT score and named by its labeller_version, never a
    # dated record of a run, never under artifacts/
    'scripts/regime_estimator_accuracy.py': {
        '_dr.write_text(dest, json.dumps(out, indent=1), encoding="utf-8")':
            "data/loop_state/regime_estimator_accuracy.json, the live snapshot c19 reads, replaced whole (durable_replace); never under artifacts/",
    },
    # F192 / CL-1069 (2026-12-04, A5): the commit route's ledger rebase. One temp file inside the landing's own
    # tempfile.TemporaryDirectory, read once by `git hash-object`; and the linked tree's ledger copy replaced by the
    # landed bytes only when it is byte for byte the caller's own change. Neither is a record of a run
    'tools/safe_commit.py': {
        'DR.write_bytes(out, r.data)':
            "the rebased ledger's temp file inside the landing's TemporaryDirectory (ledger_rebase, CL-1069); never a live store, never under artifacts/",
        'DR.write_bytes(rb.wc, landed)':
            "a linked tree's MILESTONE_LEDGER.md brought to the landed commit's bytes when it held exactly the caller's change (_ledger_forward, CL-1069); the tracked ledger, never under artifacts/",
    },
    # F118 / CL-1024 (2026-12-02, A7): done_index's on-disk blame cache, one JSON entry per (resolved commit,
    # path), written to a temp name and replaced; it lives outside the tree (AMOS_BLAME_CACHE, default the
    # user's local cache folder), never under data/ or artifacts/, and is no record of a run
    'adaptive_apex/governance/done_index.py': {
        'tmp.write_text(json.dumps({"format": _BLAME_FORMAT, "commit": full, "path": rel,':
            "a blame-cache entry's temp file outside the tree (CL-1024); a cache, not a record",
        'os.replace(tmp, target)':
            "the blame-cache entry's atomic rename into place outside the tree (CL-1024); a cache, not a record",
    },
    # F177 / CL-702 (2026-12-02, A10): the gate's synthetic source stores, written inside its own
    # tempfile.TemporaryDirectory and removed per world; the live store is only ever read
    'scripts/mc_cl702_store_archive.py': {
        'with open(path, "wb") as f:':
            "a synthetic world's source file under the gate's TemporaryDirectory (make_file); never a live store, never under artifacts/",
        'with open(os.path.join(d3, n), "wb") as f:':
            "plant P3's copy of a synthetic world, under the gate's TemporaryDirectory, removed per world; never a live store",
        'with open(os.path.join(d6, n), "wb") as f:':
            "plant P6's copy of a synthetic world, under the gate's TemporaryDirectory, removed per world; never a live store",
    },
    # F177 / CL-702 (2026-12-02, A10): an archive folder published WHOLE by one rename of an exclusive
    # sibling; refused before it runs when the destination exists, and the rename itself refuses an existing one
    'adaptive_apex/governance/store_archive.py': {
        'os.rename(tmp, dest_dir)                        # refused if dest_dir appeared meanwhile':
            "publishes a NEW archive folder, never over one: publish() refuses an existing dest_dir and os.rename refuses one that appeared meanwhile (write_record's create-exclusive rule, for binary frames); never a live store",
    },
    # F251 / CL-931 (2026-11-20, A12): an estate copy's declared scope and its private clone's own files. The
    # file names the artifacts folder only in prose (the question this fixes); none of its writes is a record
    'adaptive_apex/governance/git_env.py': {
        'durable_replace.write_text(gd / CLONE_MARK, json.dumps(mark))':
            "the private clone's mark, inside the copy's own .git (CL-358); never a live store, never under artifacts/",
        'durable_replace.write_bytes(Path(work) / COPY_SCOPE, (json.dumps(body, indent=1) + "\\n").encode("utf-8"))':
            "the copy's declared scope at the root of an estate COPY, written by its copier; make_estate_copy refuses a copy inside the estate, so never a live store, never under artifacts/",
        'durable_replace.write_bytes(info / "sparse-checkout", b"/*\\n")':
            "the copy's sparse-checkout pattern, inside the copy's own .git/info; never a live store, never under artifacts/",
    },
    # F251 / CL-931 (2026-11-20, A12): the measurement's plants, written into the estate copy it makes under --scratch
    'research/measure_r_cl931_copy_scope.py': {
        'with open(os.path.join(work, out_scope), "wb") as fh:':
            "a planted record inside the estate copy under the caller's --scratch (make_estate_copy refuses a copy inside the estate); never a live store, never under the estate's artifacts/",
        'with open(os.path.join(work, rewrite), "wb") as fh:':
            "a planted rewrite of a copied record inside the same scratch copy; never a live store, never under the estate's artifacts/",
    },
    # F246 / CL-920 (2026-11-20, A13): the ruled-behaviour driver plants into an EXPORT of one commit
    # (governance/release.export, under a tempfile.mkdtemp scratch it removes); its record goes through
    # locked_append.append_line to artifacts/ruled_behaviour/history.jsonl and is not among these sites
    'scripts/run_ruled_behaviour.py': {
        'fp.write_bytes(planted_bytes)':
            "the plant: one source file of the scratch export rewritten for one run; never a live store, never under artifacts/",
        'fp.write_bytes(orig)':
            "the same file of the scratch export put back to its exported bytes after the run",
        'shutil.copytree(work, w)':
            "one more copy of the scratch export per extra worker, inside the same scratch folder",
        # F256 / CL-944 (2026-11-20, A1): the renewal's state file, its one write site (_put_state)
        'with open(path, "w", encoding="utf-8") as fh:':
            "the renewal's state file data/health/ruled_behaviour/rerun_state.json (a live store, M): the pid "
            "holding the run, written whole at start and removed at the end; never under artifacts/",
        'json.dump(doc, fh)':
            "the same state file's one document, inside the open above",
    },
    # F193 (2026-11-19, A11, CL-748): one world's sealed plants, written into a tempfile.TemporaryDirectory
    'scripts/mc_cl748_gate_measurement.py': {
        'with open(os.path.join(plants, f"truth_{seed}.json"), "w", encoding="utf-8") as fh:':
            "one world's planted truth, inside the tempfile.TemporaryDirectory arm M opens per world and removes; never a live store, never under artifacts/",
        'with open(os.path.join(plants, f"manifest_{seed}.json"), "w", encoding="utf-8") as fh:':
            "that world's manifest (the truth's hash), same scratch folder; never a live store, never under artifacts/",
        'with open(os.path.join(plants, f"verdicts_{seed}.jsonl"), "w", encoding="utf-8") as fh:':
            "that world's judged rows, same scratch folder; the gate's record goes through write_record; never a live store, never under artifacts/",
    },
    # F10 R-CL845-P1 step 4 (2026-11-18, A8): E1's arm B, a research reader of Kraken's public book
    'research/data/R-CL845-P1/o5_read.py': {
        'with open(a.out, "w", encoding="utf-8") as f:':
            "the O5' scratch read written to the caller's --out (E1 used C:/t/a8e1); the script refuses a path under data/, so never a live store, never under artifacts/",
    },
    # F119 shared-copy sync (2026-11-17, A10, CL-737): the gate's throwaway repositories and their lock
    'scripts/mc_cl737.py': {
        'with open(full + ".lock", "a+b") as lk:':
            "the injected appender's sidecar lock beside the world's ledger copy, inside a tempfile.mkdtemp repository the gate removes; never a live store, never under artifacts/",
        'with open(os.path.join(d, PATH), "w", encoding="utf-8", newline="\\n") as fh:':
            "a ledger version or the shared copy written into one world's tempfile.mkdtemp repository (built from real ledger tails), removed by the gate; never a live store, never under artifacts/",
    },
    # F45 root and struck citations (2026-11-16, A10, CL-397 / CL-581): the gate's planted worlds
    'scripts/mc_f45_root_and_struck.py': {
        'f.write_bytes(b"x = 1\\n")':
            "a planted cited file inside one world's own git repository, under the run's tempfile.TemporaryDirectory that the with-block removes; never a live store, never under artifacts/ (the record goes through write_record)",
        '(root / ".gitignore").write_bytes(b"*.local.py\\n")':
            "the planted world's .gitignore, in the same tempfile.TemporaryDirectory world; never a live store, never under artifacts/",
    },
    # F149 RP-COORD-1 (2026-11-13, A1, CL-616): the S3 labeller's input, written to the caller's --out
    'tools/coord_speed.py': {
        'with open(a.out, "w", encoding="utf-8") as fh:':
            "the S3 candidates for the independent labeller (id, time, message text), written to the path the caller passes as --out (a hand-off file); not a gate record, never a live store, never under artifacts/",
        'json.dump(C.candidates(C.window(E, a.day0, C.BLOCK_DAYS)), fh, indent=1)':
            "the same --out candidates' body, written through the handle opened on the line above",
    },
    # F173 cut-over reader (2026-11-13, A7, CL-693): not a gate; its one write is the caller's --out report
    'scripts/measure_cutover.py': {
        'with open(a.out, "w", encoding="utf-8") as fh:':
            "the measurement's own report of counts and statistics, written to the path the caller passes as --out (a scratch file); not a gate record, never a live store, never under artifacts/",
        'json.dump(rep, fh, indent=1, sort_keys=True, default=str)':
            "the same --out report's body, written through the handle opened on the line above",
    },
    # F137 release temp estates (2026-11-13, A3, CL-537): the gate's planted estate copy and live store
    'scripts/mc_cl537_release_temp_estates.py': {
        'd = Path(dest) / "data"; d.mkdir(parents=True); (d / "row.jsonl").write_text("c\\n")':
            "the planted estate copy's one row, written by the gate's own child process inside the world's fake temp folder (a tempfile.mkdtemp folder that run removes in its finally); never a live store, never under artifacts/ (the record goes through write_record)",
        'o = Path(dest) / ".git" / "objects" / "ab"; o.mkdir(parents=True); f = o / "cd"; f.write_text("x")':
            "a planted read-only git object inside the same planted estate copy, in the world's own tempfile.mkdtemp folder; never a live store, never under artifacts/",
        '(live / "data" / f"store{i}.jsonl").write_text("live\\n", encoding="utf-8")':
            "the world's FAKE live store, planted inside its own tempfile.mkdtemp folder so the invariant I5 can check nothing behind a junction is lost; never the real live store, never under artifacts/",
    },
    # F161 scratch root (2026-11-13, A4, CL-664): the gate's planted child and held file
    'scripts/mc_cl664_scratch_root.py': {
        'open(f, "w").write("x")':
            "a planted read-only object file written by the gate's own child process inside the run's scratch root, under the world's own tempfile.mkdtemp folder that run_world removes in its finally; never a live store, never under artifacts/ (the record goes through write_record)",
        'f.write_text("x")':
            "the held file that tests remove_tree's report (I5), inside the world's own tempfile.mkdtemp folder that run_world removes in its finally; never a live store, never under artifacts/",
    },
    # F110 learned gate (2026-11-12, A4, CL-381): the gate's planted fabric ledger
    'scripts/mc_cl381_learned_gate.py': {
        'p.write_text(text, encoding="utf-8")':
            "the gate's planted fabric ledger, under each world's own tempfile.mkdtemp root that run_world removes in its finally; never a live store, never under artifacts/ (the record goes through write_record)",
    },
    # F149 RP-BUILD-1 (2026-11-12, A1, CL-616): the replay puts the fix's hidden tests into its own export
    'scripts/run_build_replay.py': {
        '(before / t).write_text(body, encoding="utf-8")':
            "the fix commit's own test files written into the replay's tempfile.mkdtemp export of the tree before the fix, which validate removes in its finally; never a live store, never under artifacts/ (the cases record goes through write_record)",
    },
    # F149 RP-BUILD-1 (2026-11-12, A1, CL-616): the build sandbox's seal probe
    'scripts/mc_build_sandbox.py': {
        'with open(path, "w") as fh:':
            "the sandbox seal probe's own attempted writes: run at LOW integrity, every target outside the sandbox is refused by the OS (that refusal is what the gate measures), and the gate reads afterwards that nothing was left; never a live store, never under artifacts/",
        'run("child_live_tree", [sys.executable, "-c", "open(%r, \'w\').write(\'x\')" % os.path.join(LIVE, MARK + "_child.txt")])':
            "the sandbox seal probe's own attempted writes: run at LOW integrity, every target outside the sandbox is refused by the OS (that refusal is what the gate measures), and the gate reads afterwards that nothing was left; never a live store, never under artifacts/",
        '(root / "probe.py").write_text(PROBE, encoding="utf-8")':
            "the probe script written into the gate's own tempfile.mkdtemp sandbox, which main removes in its finally; never a live store, never under artifacts/",
    },
    # F149 SZZ challenge set (2026-11-12, A1, CL-616): the conflict resolution written into the planted repository
    'scripts/mc_cl616_szz_challenges.py': {
        '(w.root / f).write_text(B(fault), encoding="utf-8", newline="\\n")':
            "the gate's planted git repository (a merge's conflict resolution), under its own tempfile.mkdtemp root that main removes in its finally; never a live store, never under artifacts/ (the records go through write_record)",
    },
    # F58 third fold (2026-11-12, A4, CL-636/637): the gate's throwaway repositories
    'scripts/mc_cl636_ignore_at_birth.py': {
        'with open(os.path.join(tmp, ".gitignore"), "w", encoding="utf-8", newline="\\n") as fh:':
            "the patterns under test, written into a throwaway git repository under its own tempfile.mkdtemp root that check_ignored removes in its finally; never a live store, never under artifacts/",
        'with open(os.path.join(r, ".gitignore"), "w", encoding="utf-8", newline="\\n") as fh:':
            "a planted repository's committed block, under k4's own tempfile.mkdtemp root removed in its finally; never a live store",
        'with open(os.path.join(r, p), "w") as fh:':
            "a planted store and a planted staying file in that same throwaway repository, removed with it",
        'with open(ex, "w", encoding="utf-8", newline="") as fh:':
            "the throwaway repository's own .git/info/exclude, seeded with hand lines before the writer runs; never the live repository's (the writer refuses a tree that is not its own live tree)",
    },
    # F149 robust SZZ (2026-11-12, A1, CL-616): the gate's planted repository
    'scripts/mc_cl616_robust_szz.py': {
        'fp.write_text(body, encoding="utf-8", newline="\\n")':
            "the gate's planted git repository, under its own tempfile.mkdtemp root that simulate removes in its finally; never a live store, never under artifacts/ (the records go through write_record)",
    },
    # F22 sixth fold (2026-11-11, A2, CL-546/644/659/661): the gate's planted worlds
    'scripts/mc_f22_sixth_fold.py': {
        '(root / REGISTRY_REL).write_text(':
            "the gate's planted world, under the run's own tempfile.mkdtemp root that run_seed removes in its finally; never a live store, never under artifacts/ (the record goes through write_record)",
        '(root / "data/tester/t2_status.json").write_text(json.dumps(':
            "the gate's planted world, under the run's own tempfile.mkdtemp root that run_seed removes in its finally; never a live store, never under artifacts/ (the record goes through write_record)",
        '(root / "data/tester/t2_status.json").write_text("{not json", encoding="utf-8")':
            "the gate's planted world, under the run's own tempfile.mkdtemp root that run_seed removes in its finally; never a live store, never under artifacts/ (the record goes through write_record)",
        '(decoy / "d.py").write_text("d = 1\\n")':
            "the gate's planted world, under the run's own tempfile.mkdtemp root that run_seed removes in its finally; never a live store, never under artifacts/ (the record goes through write_record)",
        '(repo / nm).write_text(f"{nm} = 0\\n")':
            "the gate's planted world, under the run's own tempfile.mkdtemp root that run_seed removes in its finally; never a live store, never under artifacts/ (the record goes through write_record)",
        '(repo / nm).write_text(f"{nm} = 1\\n")':
            "the gate's planted world, under the run's own tempfile.mkdtemp root that run_seed removes in its finally; never a live store, never under artifacts/ (the record goes through write_record)",
        'with open(f, "w", encoding="utf-8", newline="") as fh:':
            "the gate's planted world, under the run's own tempfile.mkdtemp root that run_seed removes in its finally; never a live store, never under artifacts/ (the record goes through write_record)",
        'with open(f, "rb+") as fh:':
            "A659 truncates its planted store back to its first size between the fold's and the pre-fold's run, in the run's own mkdtemp root; never a live store",
    },
    'scripts/mc_f129_activity_feed.py': {
        'DR.write_text(p, text)':
            "the gate's planted estate, under the tempfile.mkdtemp root `run` removes in its finally; never a live store, never under artifacts/ (the record goes through write_record)",
        'DR.write_text(p, "{not json")':
            'I4 corrupts a record of the planted estate, in its mkdtemp root; never a live store',
        'DR.write_text(p, keep)':
            'I4 restores that record, in the same mkdtemp root; never a live store',
        'shutil.move(p, hold)':
            'I1 takes a record of the planted estate aside, in its mkdtemp root; never a live store',
        'shutil.move(hold, p)':
            'I1 puts it back, in the same mkdtemp root; never a live store',
        'shutil.copytree(os.path.join(root, "data"), os.path.join(d, "data"))':
            'I6 copies the planted estate into another mkdtemp root for a cycle; never a live store',
        'shutil.copytree(os.path.join(root, "data"), os.path.join(d2, "data"))':
            "I6's second copy, likewise",
    },
    # prod-c5's F16 / CL-490 gate (2026-11-03). Read before declaring: its one
    # site is plant P2's truncated copy of one world's parity record, written
    # beside that record inside the world's tempfile.mkdtemp root (removed in
    # drive's finally) and unlinked after the call; the record goes through
    # write_record and an audit hook (J5) refuses any write outside the root.
    'scripts/mc_cl490_whole_window.py': {
        'tmp.write_text("".join(_j.dumps(r) + "\\n" for r in rows[ok[-1]:]), encoding="utf-8")':
            "plant P2's truncated parity copy beside one world's temp parity record, unlinked after the call; never data/tester/",
    },
    # A3's F125 / CL-486 gate (2026-11-11). Read before declaring: its one site
    # writes a planted cache CSV inside one world's tempfile.TemporaryDirectory
    # (removed when the world ends), or inside the I4 perturbation's own
    # TemporaryDirectory; the record goes through write_record.
    'scripts/mc_cl486_forward_aux_replay.py': {
        'with open(path, "w", newline="", encoding="utf-8") as fh:':
            "one world's planted cache CSV under its TemporaryDirectory, removed after the world; never data/cache/",
    },
    # prod-c5's F43 / CL-482 gate (2026-11-03). Read before declaring: its two
    # sites write one world's planted cache file and sidecar inside that
    # world's tempfile.mkdtemp root (removed in run_world's finally); the
    # record goes through write_record, and an audit hook (I10) refuses any
    # open-for-write outside the temp root.
    'scripts/mc_cl482_forward_trusted_prefix.py': {
        'path.write_text("date,value\\n", encoding="utf-8")':
            "one world's planted cache CSV under its tempfile.mkdtemp root, removed after the world; never data/cache/",
        'path.with_suffix(pv.SIDECAR_SUFFIX).write_text(json.dumps(body),':
            "one world's planted provenance sidecar under its tempfile.mkdtemp root, removed after the world; never data/cache/",
        'shutil.copyfile(seed_state, s.state)':
            "the oracle's paper state, copied from the switch-state copy to the oracle's store, both under the world's tempfile.mkdtemp root; no command-line path reaches it",
    },
    # prod-8a's F15 / CL-481 gate (2026-11-02). Read before declaring: its one
    # site writes a planted universe snapshot inside one world's
    # tempfile.mkdtemp root (removed in run's finally); the record goes through
    # write_record.
    'scripts/mc_cl481_hold_selection.py': {
        '(pdir / f"universe_u-{d}.json").write_text(':
            "one world's planted universe snapshot under its tempfile.mkdtemp root, removed after the world; never data/prospecting/",
    },
    # prod-c5's F75 / CL-245 gate (2026-10-28). Read before declaring: its two
    # sites are the stub re-judge's summary and latest copy inside one world's
    # tempfile.mkdtemp folder (removed in simulate's finally); the record goes
    # through write_record.
    'scripts/mc_cl245_weekly_cadence.py': {
        '(d / name).write_text(json.dumps({"run_on": run_on, "sample": {"dry_run": dry}}),':
            "one world's stub summary in the world's tempfile.mkdtemp folder, removed after the world",
        'latest.write_text(json.dumps({"run_on": run_on, "sample": {"dry_run": dry}}), encoding="utf-8")':
            "one world's stub latest copy in the same temporary folder, removed after the world",
    },
    # prod-8a's F14 / CL-416 gate (2026-10-28). Read before declaring: its three
    # sites write the synthetic cache of one world inside the seed's
    # tempfile.mkdtemp folder (removed in run_seed's finally); the records go
    # through write_record.
    'scripts/mc_cl416_clock_joins.py': {
        'p.write_text("date,value\\n" + "".join(f"{k},{rows[k]:.10f}\\n" for k in sorted(rows)),':
            "one world's synthetic daily file in the world's tempfile.mkdtemp folder, removed after the seed",
        '(self.folder / f"{self._stem(s)}_1h.csv").write_text("date,value\\n" + "".join(lines),':
            "one world's synthetic 1h file in the world's tempfile.mkdtemp folder, removed after the seed",
        'p.write_text("date,value\\n" + "".join(f"{k},{v:.10f}\\n" for k, v in seamed), encoding="utf-8")':
            "the seamed copy of a world's daily file inside that world's temporary folder",
        'shutil.copytree(folder, cp)':
            "a copy of one world's temporary cache, a sibling inside the seed's tempfile.mkdtemp folder",
    },
    # prod-7a's F116 / CL-405 vault fold script (2026-10-28). Read before declaring:
    # its one write is the vault register 05-build/open-items.md through
    # durable_replace.write_bytes; "artifacts" appears only inside the row text.
    'tools/fold_pending/F116_apply_fold.py': {
        'DR.write_bytes(str(path), built.encode("utf-8"))          # temp, flush, replace (F52)':
            "the vault register, written whole and replaced durably; never under artifacts/",
    },
    # prod-2f's F119 / CL-426 + CL-427 (2026-10-28). Read before declaring:
    # the gate's two sites write a scratch repository's tracked file and its
    # carried set inside the world's own tempfile.mkdtemp root (`_repo`,
    # removed after every world); the record goes through write_record. The
    # promotion tool's one site writes a dry-run gate record to the path its
    # caller names with --out, never under artifacts/.
    'scripts/mc_git_promotion.py': {
        '(r / "a.txt").write_text(f"{n}\\n", encoding="utf-8")':
            "a scratch repository's tracked file under the world's tempfile.mkdtemp root",
        '(r / P.CARRIED_REL).write_text(json.dumps({"carried": carried}), encoding="utf-8")':
            "a scratch repository's carried set under the world's tempfile.mkdtemp root",
    },
    # prod-2f's F119 / CL-429 gate (2026-10-28). Read before declaring: the one
    # site is the gate's `_write` helper, which writes scratch repository files
    # and a scratch store under each world's own tempfile.mkdtemp root (removed
    # after every world); the record goes through write_record.
    'scripts/mc_s28f_worktree_tool.py': {
        'with open(p, "w", encoding="utf-8", newline="\\n") as fh:':
            "a scratch repository file or scratch store under the world's tempfile.mkdtemp root",
    },
    # prod-8a's F119 CL-594 / CL-605 gate (2026-11-10). Read before declaring: `_write` writes a scratch
    # repository file under a world's tempfile.mkdtemp root (removed after every world) and, in `--e2e` only,
    # the planted gate as an UNTRACKED file in the session's own worktree `scripts/`, deleted in a finally
    # after the run; `prior_module` writes the base commit's worktrees.py into its own tempfile.mkdtemp
    # folder. None of the three is a record; the records go through write_record.
    'scripts/mc_cl594_cl605_tree_lifecycle.py': {
        'with open(p, "w", encoding="utf-8", newline="\\n") as fh:':
            "a scratch repository file under a world's tempfile.mkdtemp root, or the --e2e plant, untracked in "
            "the session's own worktree and deleted after the run",
        'path.write_bytes(src)':
            "P0's module, the base commit's worktrees.py, into its own tempfile.mkdtemp folder",
        # the two below are TEXT of the e2e plant (a string), run only by `--e2e`: inside the ESTATE COPY, where
        # `data/` and `artifacts/` are the copy's, and once directly in the session's own worktree (the twin),
        # whose two files `e2e` deletes straight after; the run asserts neither reaches the live tree
        '(root / "data" / "governance" / "plant_cl605_e2e.txt").write_text("written by the CL-605 plant\\n")':
            "the e2e plant's own write, inside the estate copy or the session's worktree, never the live tree",
        '(root / "artifacts" / "plant_cl605_e2e.txt").write_text("written by the CL-605 plant\\n")':
            "the e2e plant's own write, inside the estate copy or the session's worktree, never the live tree",
    },
    # prod-2f's F121 gate (2026-10-28). Read before declaring: the one site
    # writes the scratch live tree's first tracked file under the seed's own
    # tempfile.mkdtemp root (`estate`, removed after every seed); the hook's
    # rows go under that scratch tree; the record goes through write_record.
    'scripts/mc_f121_agent_law.py': {
        '(live / "a.txt").write_text("1\\n", encoding="utf-8")':
            "the scratch live tree's first tracked file under the seed's tempfile.mkdtemp root",
    },
    # prod-2f's F119 / CL-428 gate (2026-10-28). Read before declaring: the one
    # site writes the scratch repository's first tracked file under the seed's
    # own tempfile.mkdtemp root (`estate`, removed after every seed); the
    # record goes through write_record.
    'scripts/mc_s28f_tree_binding.py': {
        '(main / "a.txt").write_text("1\\n", encoding="utf-8")':
            "a scratch repository's tracked file under the seed's tempfile.mkdtemp root",
    },
    'tools/promote.py': {
        'Path(a.out).write_text(json.dumps(rec, indent=1, sort_keys=True), encoding="utf-8")':
            "a --dry-run gate record at the caller's --out path; the promotion's record is its chain row",
    },
    # prod-2f's F58 / CL-404 gate (2026-10-27). Read before declaring: the one
    # site is the skip-fixture-walk plant's empty chain, created inside the
    # plant's own tempfile.mkdtemp root (`_fixture_walk_plant`, removed after);
    # every world's stores live in their own mkdtemp roots too, written through
    # the receipts module; the record goes through write_record.
    'scripts/mc_cl404_receipt_chain_anchor.py': {
        'open(os.path.join(d, "data", "receipts", "chain.jsonl"), "w").close()':
            "an empty planted chain under the plant's tempfile.mkdtemp root; never data/receipts/",
    },
    # prod-18's F50 / CL-395 gate (2026-10-26). Read before declaring: each site
    # writes a planted store inside a tempfile.TemporaryDirectory root the gate
    # creates per plant (`_in_tmp`); the record goes through write_record.
    'scripts/mc_cl395_void_reach.py': {
        'path.write_text("".join(json.dumps(r) + "\\n" for r in rows), encoding="utf-8")':
            "a planted jsonl store under the plant's tempfile.TemporaryDirectory root; never the shared tree",
        '(tmp / "config" / "void_evidence.yaml").write_text(':
            "the plant's own void list under its temporary root; never config/void_evidence.yaml",
        '(tmp / "envelope.json").write_text(json.dumps({"pilot_notional_gbp": 25.0}),':
            "T2's planted envelope under the temporary root, read through the patched ENVELOPE; never data/",
    },
    # prod-18's F91 / CL-400 gate (2026-10-26). Read before declaring: each site
    # writes a planted file inside the gate's own tempfile.TemporaryDirectory
    # git repository; the record goes through write_record.
    'scripts/mc_cl400_live_store_head.py': {
        '(repo / ".gitignore").write_text("".join(f"/{p}\\n" for p in ignore), encoding="utf-8")':
            "the planted repository's .gitignore, inside its tempfile.TemporaryDirectory; never the shared tree",
        '(repo / p).write_text("v1\\n", encoding="utf-8")':
            "a planted path's first content, inside the temporary repository; never the shared tree",
        '(repo / p).write_text("v2\\n", encoding="utf-8")':
            "a planted path modified after the commit, inside the temporary repository; never the shared tree",
    },
    # prod-18's F106 / CL-378 build (2026-10-23). Read before declaring: every site
    # writes a scratch or planted file, or the one record its caller names; none
    # writes under artifacts/ (the gate's record goes through write_record).
    # suite_compare's key also covers prod-2f's CL-370 plugin site (same text).
    'scripts/mc_cl378_sealed_suite.py': {
        '"    (tmp_path / \'x.json\').write_text(\'ok\')\\n")':
            'source TEXT of a planted test (a string literal the arena writes into its temporary tree), not a write by this gate',
        '"    src = tmp_path / \'s.json\'; src.write_text(\'x\')\\n"':
            'source TEXT of a planted test (a string literal the arena writes into its temporary tree), not a write by this gate',
        '"    try: p.write_text(\'x\')\\n"':
            'source TEXT of a planted test (a string literal the arena writes into its temporary tree), not a write by this gate',
        '(r / "data" / store).write_text("live", encoding="utf-8")':
            "the planted store of an arena 'copy' root, inside its tempfile.TemporaryDirectory; never the shared tree",
        '(r / "tests" / "live_state_tests.json").write_text(json.dumps({"tests": man, "measured": "plant"}))':
            'the planted manifest of an arena root, inside its tempfile.TemporaryDirectory; never the shared tree',
        '(root / "tests" / "test_x.py").write_text(body, encoding="utf-8")':
            "a planted test module inside the arena's tempfile.TemporaryDirectory; never the shared tree, never under artifacts/ (the record goes through write_record)",
        'f"    try: os.replace(src, os.path.join(\'data\', \'r_{store}\'))\\n"':
            'source TEXT of a planted test (a string literal the arena writes into its temporary tree), not a write by this gate',
    },
    'adaptive_apex/governance/sealed_suite.py': {
        '"                json.dump({\'argv\': sys.argv[:4], \'refused\': rec[\'refused\'],\\n"':
            "source TEXT of the guard sitecustomize the runner generates (each process's fence refusals land under the run's own work folder), not a write by this module",
        '(g / "sitecustomize.py").write_text(guard_source(root, work, fence_roots, lane), encoding="utf-8")':
            "the generated guard sitecustomize, inside the run's work folder (a tempfile.mkdtemp or the caller's --work); never the live tree, never under artifacts/",
    },
    'adaptive_apex/governance/record_shield.py': {
        'shutil.copyfile(src, dest)':
            "the scratch stand-in of an EXISTING record, copied FROM it into the run's own scratch folder (`dest` is under the runner's scoped root or the sweep's mkdtemp); the record is read, never written (CL-1010)",
    },
    'tools/sealed_suite.py': {
        'out.write_text(json.dumps(rec, indent=1, sort_keys=True), encoding="utf-8")':
            "the sealed run's JSON record at --out, default inside the run's own temporary work folder; the tool writes nothing under the live tree",
    },
    'tools/fold_pending/F106_sealed_suite_vault.py': {
        'os.replace(tmp, path)':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing proof that every other line is byte-identical; never under artifacts/, and the tool writes no record',
        'with open(tmp, "wb") as fh:':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing proof that every other line is byte-identical; never under artifacts/, and the tool writes no record',
    },
    # prod-c5's F109 / CL-367 build (2026-10-26). Read before declaring: the gate's sites
    # all write its own throwaway estate; the vault script is F106's shape.
    'scripts/mc_f109_adopt_authority.py': {
        '(live / "data" / "f.csv").write_bytes(b"a\\n"); (live / "artifacts" / "r.json").write_bytes(b"{}\\n")':
            "a file of the gate's throwaway live tree (code, fixture data, its ledger, its snapshot restored per world), inside its own tempfile.mkdtemp estate and removed after; never the shared tree, never under artifacts/ (the record goes through write_record)",
        '(live / "scripts" / "x.py").write_bytes(f"v = \'{name}\'\\n".encode())':
            "a file of the gate's throwaway live tree (code, fixture data, its ledger, its snapshot restored per world), inside its own tempfile.mkdtemp estate and removed after; never the shared tree, never under artifacts/ (the record goes through write_record)",
        '(live / AA.LEDGER_NAME).write_text((live / AA.LEDGER_NAME).read_text(encoding="utf-8") + NL.join(':
            "a file of the gate's throwaway live tree (code, fixture data, its ledger, its snapshot restored per world), inside its own tempfile.mkdtemp estate and removed after; never the shared tree, never under artifacts/ (the record goes through write_record)",
        '(live / AA.LEDGER_NAME).write_text(led, encoding="utf-8")':
            "a file of the gate's throwaway live tree (code, fixture data, its ledger, its snapshot restored per world), inside its own tempfile.mkdtemp estate and removed after; never the shared tree, never under artifacts/ (the record goes through write_record)",
        'p.write_bytes(b)':
            "a file of the gate's throwaway live tree (code, fixture data, its ledger, its snapshot restored per world), inside its own tempfile.mkdtemp estate and removed after; never the shared tree, never under artifacts/ (the record goes through write_record)",
    },
    'tools/fold_pending/F109_adopt_authority_vault.py': {
        'os.replace(tmp, path)':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing proof that every other line is byte-identical; never under artifacts/, and the tool writes no record',
        'with open(tmp, "wb") as fh:':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing proof that every other line is byte-identical; never under artifacts/, and the tool writes no record',
    },
    'adaptive_apex/governance/suite_compare.py': {
        'path.write_text(src, encoding="utf-8")':
            "a gate plugin (the network guard, CL-370; the store guard, CL-378) written from a module's own source into the comparison's tempfile.mkdtemp plugin folder, removed after the run; never the live tree, never under artifacts/",
    },
    # prod-07's F104 / CL-368 gate (2026-10-23, addendum 877). Read before
    # declaring: every scratch write goes through `_put` (a file of a synthetic
    # repository, live tree, vault or copy) and `_copytree` (a synthetic copy
    # duplicated to plant a flipped byte or a deleted bundle), all under the
    # tempfile.mkdtemp root `run` removes in its finally; the real-size arm
    # writes its copy there too, never D: and never the shared tree. None writes
    # a record: the record goes through write_record.
    'scripts/mc_cl368_nightly_backup.py': {
        'with open(path, "wb") as fh:':
            'a file of a synthetic world under the tempfile.mkdtemp root the gate removes; never the shared tree, never D:, never under artifacts/ (the record goes through write_record)',
        'shutil.copytree(src, dst)':
            'a synthetic copy duplicated inside the same temp root to plant a fault; never the shared tree, never under artifacts/',
    },
    # prod-8a's F100 / CL-342 gate (2026-10-22). Read before declaring: `_put`
    # is the gate's one write, and its three callers (`_clone`'s copied
    # .gitconfig, `_plant`'s planted register, `_probes`' two probe files) all
    # write under the tempfile.mkdtemp root `run` removes; none writes a record.
    'scripts/mc_f100_vault_readers.py': {
        'p.write_bytes(data)':
            'a private vault clone, a temp home\'s copied .gitconfig, or a probe test, all under the tempfile.mkdtemp root the gate removes in its finally; never the shared tree or the live vault, never under artifacts/ (the record goes through write_record)',
    },
    # prod-07's F20 / CL-349 gate (2026-10-22). Read before declaring: every
    # site builds one seeded world (judged rows, a pid record, the running
    # code's text, a batch file for F9) inside a temporary directory the
    # gate removes; none writes a record.
    'scripts/mc_cl349_station_footprint.py': {
        'p.write_text("# station\\n", encoding="utf-8")':
            'a synthetic judged-row world written into a tempfile.TemporaryDirectory the gate deletes when it returns; never the shared tree, never under artifacts/ (the record goes through write_record)',
        '(ls / name).write_text("".join(json.dumps(r) + "\\n" for r in mine), encoding="utf-8")':
            'a synthetic judged-row world written into a tempfile.TemporaryDirectory the gate deletes when it returns; never the shared tree, never under artifacts/ (the record goes through write_record)',
        '(rel / "loop_background.py").write_text(writer, encoding="utf-8")':
            'a synthetic judged-row world written into a tempfile.TemporaryDirectory the gate deletes when it returns; never the shared tree, never under artifacts/ (the record goes through write_record)',
        '(d / "creation.pid.json").write_text(json.dumps(':
            'a synthetic judged-row world written into a tempfile.TemporaryDirectory the gate deletes when it returns; never the shared tree, never under artifacts/ (the record goes through write_record)',
        '(root / "data" / "batches" / "batch_001.jsonl").write_text(\'{"b": 1}\\n\', encoding="utf-8")':
            'a synthetic judged-row world written into a tempfile.TemporaryDirectory the gate deletes when it returns; never the shared tree, never under artifacts/ (the record goes through write_record)',
    },
    # prod-49's F100 / CL-342 combined-fix research (2026-10-20). Read before
    # declaring: every site writes into a throwaway worktree or a private vault
    # clone under a temp root; none writes a record.
    'research/cl342_vault_readers/combined_proto.py': {
        'p.write_text(s.replace(a, b), encoding="utf-8", newline="")':
            'a patch written into a THROWAWAY git worktree of repo HEAD the caller names (the combined fix, prototyped); never the shared tree, never under artifacts/',
        'rep("tests/test_fault_intake.py", \'\'\'    v.write_bytes(VAULT_LOG.read_bytes())\'\'\', \'\'\'    import subprocess as _sp':
            'a patch written into a THROWAWAY git worktree of repo HEAD the caller names (the combined fix, prototyped); never the shared tree, never under artifacts/',
        'v.write_bytes(_sp.run(["git", "-C", str(VAULT_LOG.parents[1]), "show",':
            'a patch written into a THROWAWAY git worktree of repo HEAD the caller names (the combined fix, prototyped); never the shared tree, never under artifacts/',
    },
    'research/cl342_vault_readers/combined_proto_fix5.py': {
        'p.write_text(s, encoding="utf-8", newline="")':
            'a patch written into the same THROWAWAY worktree (fix 5); never the shared tree',
    },
    'research/cl342_vault_readers/combined_replay.py': {
        'p.write_text(t2, encoding="utf-8")':
            "_plant's states written into a private vault clone under a tempfile.mkdtemp root the script removes; nothing lands under artifacts/",
        'p.write_text("\\n".join(lines), encoding="utf-8")':
            "_plant's states written into a private vault clone under a tempfile.mkdtemp root the script removes; nothing lands under artifacts/",
    },
    # prod-49's F100 / CL-342 break test (2026-10-20). Read before declaring:
    # both sites write a PLANTED register into a private clone of the vault
    # under a tempfile.mkdtemp scratch root the script removes; nothing lands
    # under artifacts/ and the script writes no record.
    'research/cl342_vault_readers/replay.py': {
        'p.write_text(t2, encoding="utf-8")':
            "_plant's S3 state: the re-rendered register written into the private clone "
            "under the temp root, removed per run",
        'p.write_text("\\n".join(lines), encoding="utf-8")':
            "_plant's S1 and S2 states: the planted row or cell written into the private "
            "clone under the temp root, removed per run",
    },
    # prod-e0's F82 NON-US-EQUITY-COST gate (2026-10-19). Read before declaring:
    # one writer, a planted 15-minute series (and the copied exchange rates)
    # inside a tempfile.TemporaryDirectory scratch root, removed per run.
    'scripts/mc_f82_non_us_equity_cost.py': {
        'with open(path, "w", encoding="utf-8", newline="\\n") as fh:':
            "_write_series' one writer: a planted series or exchange-rate CSV inside a "
            "tempfile.TemporaryDirectory scratch root, removed per run; the gate's record "
            "goes through gate_report.write_record only",
    },
    # prod-49's F14 VENDOR-FETCH-AND-TIME (2026-10-19). Read before declaring.
    # Neither file writes a record under artifacts/: both name the folder only
    # to leave its originals FROZEN.
    'scripts/mc_f14_fetch_and_time.py': {
        'frozen.write_text(",hash-rate\\n2026-08-24,1.0\\n", encoding="utf-8")':
            "I6's planted frozen original inside a tempfile.TemporaryDirectory scratch root, "
            "removed per run; the gate's record goes through gate_report.write_record only",
    },
    'tools/fold_pending/F14_apply_fold.py': {
        'with open(a.out, "w", encoding="utf-8", newline="") as fh:':
            "the F14 vault apply script's one writer: the vault register (or a scratch "
            "copy of it) named by --out; it mentions the artifacts folder only inside a "
            "register cell's prose and writes no record there",
    },
    # prod-7a's F67 LIBRARY-RULE-FIDELITY register apply script (2026-10-19,
    # addendum 801). Read before declaring: one writer, the vault register.
    'tools/fold_pending/F67_apply_fold.py': {
        'io.open(REG, "w", encoding="utf-8", newline="").write(data)':
            "the F67 vault apply script's one writer: the vault register "
            "05-build/open-items.md under ~/Documents/AMOS-vault, written only after the "
            "byte-identical proof; it names the artifacts folder only inside a register "
            "cell's prose and writes no record there",
    },
    # prod-7a's F88 CREATION-E-FORM register apply script (2026-10-19,
    # addendum 807). Read before declaring: one writer, the vault register.
    'tools/fold_pending/F88_apply_fold.py': {
        'io.open(REG, "w", encoding="utf-8", newline="").write(data)':
            "the F88 vault apply script's one writer: the vault register "
            "05-build/open-items.md under ~/Documents/AMOS-vault, written only after the "
            "byte-identical proof; no record under artifacts/ is written",
    },
    # prod-07's F35 fourth fold register apply script (2026-10-19, addendum
    # 795). Read before declaring: one writer, the vault register.
    'tools/fold_pending/F35_apply_fold_307_313.py': {
        'with open(tmp, "wb") as fh:':
            "the F35 vault apply script's one writer: a temp file beside the vault register "
            "05-build/open-items.md under ~/Documents/AMOS-vault, landed by durable_replace only "
            "after the two-rows-only proof and a SOUND shape read; it writes no record under "
            "artifacts/",
    },
    # prod-07's F10 / CL-329 register apply script (2026-10-19). Read before
    # declaring: one writer, the vault register.
    'tools/fold_pending/F10_cl329_apply_fold.py': {
        'with open(tmp, "wb") as fh:':
            "the CL-329 vault apply script's one writer: a temp file beside the vault register "
            "05-build/open-items.md under ~/Documents/AMOS-vault, landed by durable_replace only "
            "after the one-row-only proof and a SOUND shape read; it writes no record under "
            "artifacts/",
    },
    'adaptive_apex/data_vendors/aux_feeds.py': {
        'with open(tmp, "w", encoding="utf-8", newline="") as fh:':
            "the aux producers' one writer (_durable_write): a temp file beside its target "
            "under data/aux, landed by durable_replace; the artifacts originals are read, "
            "never written",
    },
    # prod-2f's CL-312 citation-site gate (2026-10-19, F20-HEALTH-ESTATE).
    # Read before declaring. Every scratch write goes through ONE helper
    # (_put): planted repositories under tempfile.mkdtemp, removed per run;
    # its record goes through gate_report.write_record only.
    'scripts/mc_cl312_citation_site.py': {
        'path.write_text(text, encoding="utf-8")':
            "the gate's one scratch writer (_put): a planted repository's spec, modules, loop, test and "
            "ledger under tempfile.mkdtemp, removed per run; no record under artifacts/ is written here",
    },
    # prod-2f's F20 / CL-312 register apply script (2026-10-19, addendum 794):
    # the F05 apply script's two sites, same form — a temp copy of the VAULT
    # register beside its target (or a scratch blob) and os.replace landing it.
    'tools/fold_pending/F20_cl312_apply_fold.py': {
        'tmp.write_bytes(out)':
            "the vault register's temp copy (target.with_suffix) beside its target under ~/Documents/AMOS-vault or a scratch copy; no record under artifacts/ is written",
        'os.replace(tmp, target)':
            "the same temp copy landed onto its target (the vault register or a scratch copy); no record under artifacts/ is written",
    },
    # prod-c5's CL-244 release model (2026-10-17, addendum 786). Read before
    # declaring. The gate's scratch writes all go through ONE helper: tiny
    # repositories and planted releases under tempfile, removed per run; its
    # record goes through gate_report.write_record. The second site is a
    # planted loop's SOURCE LINE appended to a list (the write the inventory
    # must catch), written into that scratch release by the same helper.
    'scripts/mc_cl244_release_model.py': {
        'with open(path, "wb") as fh:':
            "the gate's one scratch writer (_put): tiny git repositories, planted releases and planted loop scripts under tempfile.mkdtemp, removed per run; no record under artifacts/ is written here",
        "lines.append(f\"open(REPO/'scripts'/'w{i}.txt','w').write('bad')\")":
            "a planted loop's SOURCE LINE (the write into a frozen copy the inventory must catch), appended to a list and written to the scratch release through _put; not a write of this process",
        'shutil.copyfile(src, dest / rel)           # the WORKING copy, dirty edits included':
            "the PLANT copy-working-tree: a scratch repository's working-copy files copied into a scratch release under tempfile, so the export check can refuse them; no record under artifacts/ is written",
    },
    # The release module writes the RELEASE's own identity files — its
    # manifest and stamp under <parent of the live tree>/releases/<id>, beside
    # the repository and never under artifacts/, which a release reaches only
    # through a junction it never writes through here. Read before declaring.
    'adaptive_apex/governance/release.py': {
        # F98 / CL-1486 (2026-12-21, session A8): export's two writes moved to durable_replace, same files
        '_dr.write_text(dest / MANIFEST, json.dumps(man, sort_keys=True), encoding="utf-8")':
            "the release's own manifest (RELEASE.manifest.json) under <releases>/<id>, written once at export, whole (durable_replace); not under artifacts/",
        '_dr.write_text(dest / STAMP, json.dumps(st, indent=1, sort_keys=True), encoding="utf-8")':
            "the release's version stamp (RELEASE.json) under <releases>/<id>, written last at export, whole (durable_replace); not under artifacts/",
        'json.dump(st, fh, indent=1, sort_keys=True)':
            "the stamp's content at export, and again in update_stamp (the gate's readings added to the same stamp); not under artifacts/",
        'with open(tmp, "w", encoding="utf-8") as fh:':
            "update_stamp's temp copy of the stamp beside it under <releases>/<id>, os.replace'd onto the stamp; not under artifacts/",
        'os.replace(tmp, root / STAMP)':
            "the same temp copy landed onto the release's stamp under <releases>/<id>; not under artifacts/",
        # F108 / CL-1243 (2026-12-24, session A9): charter_copy, read before declaring
        'shutil.copytree(src, dest / rel, ignore=shutil.ignore_patterns("__pycache__"))':
            "the charter's bridge/scripts/contract folders copied into the release gate's tempfile.mkdtemp folder (tools/release.py _charter_for_gate, removed when the gate ends; a test's tmp path); never a live store, never under artifacts/",
    },
    # prod-c5's F22 / CL-244 fold apply script (2026-10-17, addendum 790): its
    # one site writes a temp copy of the VAULT register (or of a HEAD copy
    # named on the command line) beside its target and durable_replaces it
    # there; no record under artifacts/ is written. Read before declaring.
    'tools/fold_pending/F22_cl244_apply_fold.py': {
        'tmp.write_bytes(nl.join(lines).encode("utf-8"))':
            "the vault register's temp copy (reg.with_suffix) beside its target under ~/Documents/AMOS-vault or a scratch HEAD copy; no record under artifacts/ is written",
    },
    # The decision replay (CL-244, ruling 3) writes ONE file: the replay a
    # caller named with --out — `tools/release.py build` names a temp folder
    # and keeps the reading on the release's stamp; no record under
    # artifacts/ is written. Read before declaring.
    'scripts/replay_decisions.py': {
        'p.write_text(json.dumps(r, indent=1, sort_keys=True), encoding="utf-8")':
            "the replay file at the caller's --out (a temp folder under tools/release.py build, a tmp path in tests); the reading travels on the release stamp, never under artifacts/",
    },
    # The path inventory's one write is each loop's stdout/stderr LOG in the
    # caller's out_dir: data/health/release_inventory/ (class L) under
    # tools/release.py, or a test's tmp path; the inventory's summary record
    # goes through gate_report.write_record in tools/release.py.
    'adaptive_apex/governance/path_inventory.py': {
        'with open(log, "w", encoding="utf-8") as lf:':
            "the loop's log in the caller's out_dir (data/health/release_inventory/ in life, a tmp path in tests); the summary record is written by tools/release.py through write_record",
    },
    # prod-c5's R-CL244-7 build (2026-10-20): `_copy_artifacts` copies the live
    # tree's artifacts/ INTO the hermetic gate estate under a tempfile.mkdtemp
    # base, so the simulation gates rewrite the COPY's records, never the live
    # ones; it reads artifacts/ and writes none. Read before declaring.
    'tools/release.py': {
        # F118 / CL-424 (prod-07, 2026-10-28; ruled addendum 951): `_copy_declared`
        # carries a DECLARED live-state file into the same hermetic estate.
        'dst.write_bytes(DR.read_shared_bytes(src))':
            "a declared live-state file (scripts/gate_state_manifest.json, CL-424) copied INTO the hermetic gate estate under a tempfile.mkdtemp base (amos-release-inventory-*), read shared; no record under the live artifacts/ is written",
        'shutil.copy2(sp, dp)':
            "a copy of a live artifacts/ file INTO the hermetic gate estate under a tempfile.mkdtemp base (amos-release-inventory-*); no record under the live artifacts/ is written",
    },
    # prod-2f's F05 gate (2026-10-17): its one site seeds the gate's OWN
    # temporary pool (tempfile.TemporaryDirectory, removed per run) with
    # planted version-1 trial rows — rows that must LACK the `route` key, which
    # `trial_registry._append` cannot write; the gate's record goes through
    # gate_report.write_record. Read before declaring.
    'scripts/mc_f05_spawn_route.py': {
        'with open(pool, "w", encoding="utf-8") as fh:':
            "the gate's own temporary pool under tempfile.TemporaryDirectory, seeded with planted version-1 rows (no route key) and removed per run; no record under artifacts/ is written here",
    },
    # prod-2f's F05 register apply script (2026-10-17): its two sites write a
    # temp copy of the VAULT register (or of a HEAD-plus-mine copy named by
    # --target) beside its target and os.replace it there; no record under
    # artifacts/ is written. Read before declaring.
    'tools/fold_pending/F05_apply_fold.py': {
        'tmp.write_bytes(out)':
            "the vault register's temp copy (target.with_suffix) beside its target under ~/Documents/AMOS-vault or a scratch copy; no record under artifacts/ is written",
        'os.replace(tmp, target)':
            "the same temp copy landed onto its target (the vault register or a scratch copy); no record under artifacts/ is written",
    },
    # prod-c5's F12 register apply script (2026-10-16, addendum 772): its one
    # site writes a temp copy of the VAULT register beside the register (two
    # dated status notes in CL-45 / CL-51) and durable_replace lands it there;
    # no record under artifacts/ is written. Declared after the census named it.
    # (Entry verbatim from prod-c5, carried in prod-49's F21 commit at their word.)
    'tools/fold_pending/F12_apply_registration.py': {
        'tmp.write_bytes(nl.join(lines).encode("utf-8"))':
            "the vault register's temp copy (REG.with_suffix), under ~/Documents/AMOS-vault, landed by durable_replace; no record under artifacts/ is written",
    },
    # prod-49's F21 second fold (2026-10-17, CL-238/CL-275/CL-302): every site
    # below was READ - the gate's throwaway repositories and commit_guard's merge
    # temps, sync temp and git-directory records; none writes a record
    'mc_f21_commit_route.py': {
        'Path(f).write_text(blob, encoding="utf-8", newline="\\n")':
            "a file inside the gate's own throwaway git repository (tempfile.mkdtemp, removed per world); the gate's record goes through gate_report.write_record",
        'Path(f).write_text(blob_text, encoding="utf-8", newline="\\n")':
            "a file inside the gate's own throwaway git repository (tempfile.mkdtemp, removed per world); the gate's record goes through gate_report.write_record",
        'Path(f).write_text(peer, encoding="utf-8", newline="\\n")':
            "a file inside the gate's own throwaway git repository (tempfile.mkdtemp, removed per world); the gate's record goes through gate_report.write_record",
        "g.write_text('from adaptive_apex.governance import gate_report\\n'":
            "a file inside the gate's own throwaway git repository (tempfile.mkdtemp, removed per world); the gate's record goes through gate_report.write_record",
        'g.write_text(\'open("artifacts/x.json", "w").write("1")\\n\', encoding="utf-8")':
            "a file inside the gate's own throwaway git repository (tempfile.mkdtemp, removed per world); the gate's record goes through gate_report.write_record",
        'gr.write_text((ROOT / CG.GATE_REPORT).read_text(encoding="utf-8"), encoding="utf-8",':
            "a file inside the gate's own throwaway git repository (tempfile.mkdtemp, removed per world); the gate's record goes through gate_report.write_record",
        'p.write_text(text, encoding="utf-8", newline="\\n")':
            "a file inside the gate's own throwaway git repository (tempfile.mkdtemp, removed per world); the gate's record goes through gate_report.write_record",
    },
    'adaptive_apex/governance/commit_guard.py': {
        # F21 / CL-453 (2026-11-13, A5): the appenders' own lock sidecar, opened to be LOCKED, never written
        'with open(full + ".lock", "a+b") as lk:':
            "the `<path>.lock` sidecar the ledger's appenders already open the same way (locked_append.append_line); opened in append mode only so it exists to be OS-locked, and nothing is written to it; never a record under artifacts/",
        'json.dump(rec, fh, indent=1)':
            "a merge input in its own tempfile.mkdtemp, the sync's temp file beside the working-tree file it replaces (durable_replace), or a pin / unsynced record under the repository's git directory; never a record under artifacts/",
        'json.dump({"session": session, "head": expected, "paths": entries}, fh,':
            "a merge input in its own tempfile.mkdtemp, the sync's temp file beside the working-tree file it replaces (durable_replace), or a pin / unsynced record under the repository's git directory; never a record under artifacts/",
        'with open(f, "w", encoding="utf-8") as fh:':
            "a merge input in its own tempfile.mkdtemp, the sync's temp file beside the working-tree file it replaces (durable_replace), or a pin / unsynced record under the repository's git directory; never a record under artifacts/",
        'with open(names[k], "w", encoding="utf-8", newline="\\n") as fh:':
            "a merge input in its own tempfile.mkdtemp, the sync's temp file beside the working-tree file it replaces (durable_replace), or a pin / unsynced record under the repository's git directory; never a record under artifacts/",
        'with open(p, "w", encoding="utf-8") as fh:':
            "a merge input in its own tempfile.mkdtemp, the sync's temp file beside the working-tree file it replaces (durable_replace), or a pin / unsynced record under the repository's git directory; never a record under artifacts/",
        'with os.fdopen(fd, "wb") as fh:':
            "a merge input in its own tempfile.mkdtemp, the sync's temp file beside the working-tree file it replaces (durable_replace), or a pin / unsynced record under the repository's git directory; never a record under artifacts/",
        # F119 / CL-1564 (2026-12-23, A15): the synced record, READ: one small JSON per path beside the unsynced record
        'DR.write_json(f, {"path": path, "commits": commits[-SYNCED_KEEP:]}, indent=1)':
            "the synced record (the landings the merge-forward delivered into the copy) under the repository's git directory, beside the CL-238 unsynced record, written whole by durable_replace; never a record under artifacts/",
    },
    # prod-2f's F29 register apply script (2026-10-16): its one site writes a
    # temp copy of the VAULT register beside the register, under the vault
    # path, and durable_replace lands it there; the script's text names the
    # artifacts folder only because the L68 row it writes cites the gate's
    # record by path, so the census reads it as artifacts-bound
    'tools/fold_pending/F29_apply_fold.py': {
        'tmp.write_bytes(nl.join(lines).encode("utf-8"))':
            "the vault register's temp copy (REG.with_suffix), under ~/Documents/AMOS-vault, landed by durable_replace; no record under artifacts/ is written",
    },
    # prod-49's F22 third-fold register apply script (2026-10-16, addendum 762):
    # its one site writes a temp copy of the register it was handed (the vault
    # working copy, or a HEAD copy in the scratchpad for a blob) and os.replace
    # lands it on that same path; declared after the census named it
    'tools/fold_pending/F22_third_fold_vault.py': {
        'with open(tmp, "wb") as fh:':
            "a temp copy of the open-items register passed on the command line, written beside it and os.replace'd onto it; no record under artifacts/ is written",
        'os.replace(tmp, path)':
            "lands that temp copy on the register path it was handed (the vault working copy, or a scratchpad HEAD copy); never a path under artifacts/",
    },
    # prod-8a's CL-259 gate (F13, 2026-10-16): every site is write_world's, inside
    # run_worlds' tempfile.TemporaryDirectory; declared after the census named it
    'mc_cl259_adjusted_source.py': {
        'json.dump({"symbol": w["symbol"], "vendor": "EODHD", "fields": "ohlcv+adj",':
            "a synthetic world's cache file planted in a tempfile.TemporaryDirectory (write_world, run_worlds), removed with it; the gate's own report goes through write_report / write_record",
        'json.dump({"symbol": w["symbol"], "vendor": "EODHD", "field": field,':
            "a synthetic world's cache file planted in a tempfile.TemporaryDirectory (write_world, run_worlds), removed with it; the gate's own report goes through write_report / write_record",
        'with open(os.path.join(cache, f"{stem}_ohlcv.csv"), "w", encoding="utf-8", newline="") as fh:':
            "a synthetic world's cache file planted in a tempfile.TemporaryDirectory (write_world, run_worlds), removed with it; the gate's own report goes through write_report / write_record",
        'with open(os.path.join(cache, f"{stem}_ohlcv.provenance.json"), "w", encoding="utf-8") as fh:':
            "a synthetic world's cache file planted in a tempfile.TemporaryDirectory (write_world, run_worlds), removed with it; the gate's own report goes through write_report / write_record",
        'with open(os.path.join(cache, f"{stem}_daily.csv"), "w", encoding="utf-8", newline="") as fh:':
            "a synthetic world's cache file planted in a tempfile.TemporaryDirectory (write_world, run_worlds), removed with it; the gate's own report goes through write_report / write_record",
        'with open(os.path.join(cache, f"{stem}_daily.provenance.json"), "w", encoding="utf-8") as fh:':
            "a synthetic world's cache file planted in a tempfile.TemporaryDirectory (write_world, run_worlds), removed with it; the gate's own report goes through write_report / write_record",
    },
    'mc_f77_breadth_schedule.py': {
        'json.dump({"as_of": d, "never_fall": "HOLDS"}, fh)':
            'a breadth record planted in the mkdtemp estate (_estate, or a runner handed that estate)',
        'json.dump({"as_of": day, "never_fall": "HOLDS"}, fh)':
            'a breadth record planted in the mkdtemp estate (_estate, or a runner handed that estate) - an exclusive create (open mode x) there',
    },
    'mc_f70_data_acts.py': {
        'loop_file.write_text("date,value\\n2000-01-03,1.0\\n2000-01-04,1.1\\n", encoding="utf-8")':
            "the loop's series file planted in a tempfile.mkdtemp cache (part_p), removed after",
        'srec.path_for(sym).write_text("date,split\\nnot-a-date,x/y\\n", encoding="utf-8")':
            'a corrupt split-record file planted in a tempfile.mkdtemp cache (part_s5), removed after',
    },
    # prod-07's two gates (CL-275's census, 2026-10-15): every site is inside a mkdtemp tree
    'mc_cl265_cl270_rung.py': {
        'open(p, "wb").write(src)':
            "HEAD's ask.py loaded as a module from a tempfile.mkdtemp folder (head_module), never a record",
        'rung_file.write_text(\'{"rung": "CO\', encoding="utf-8")':
            "a torn rung file planted in a world's tempfile.mkdtemp git tree (world, loss torn_rung), removed after",
        'p.write_text("".join(lines[:cut]), encoding="utf-8")':
            "a plants ledger rewound inside a world's tempfile.mkdtemp git tree (world, loss rewind), removed after",
    },
    'mc_f58_ratified_followups.py': {
        'open(ready, "w").close()':
            "the holder process's ready marker in the trial's tempfile.mkdtemp folder (worker_holder)",
        'with open(full, "w") as fh:':
            "an evidence store planted in a trial's tempfile.mkdtemp git tree (worker_drift), removed after",
    },
    'mc_cl251_switch_observers.py': {
        'json.dump(res, fh, indent=1, default=str)':
            'the stream of an exclusive create (open mode x) under its dated folder: it cannot replace a record',
        'json.dump({"authority": "planted"}, fh)':
            'a planted file under the mkdtemp scratch root (_scratch_root / run_seed), never the artifacts folder',
        'json.dump({"enabled": True, "tripped_by": "planted drill"}, fh)':
            'a planted file under the mkdtemp scratch root (_scratch_root / run_seed), never the artifacts folder',
        'path.write_bytes(body)':
            'a planted file under the mkdtemp scratch root (_scratch_root / run_seed), never the artifacts folder',
    },
    'mc_cl230_kill_switch_missing_file.py': {
        'json.dump(res, fh, indent=1, default=str)':
            'the stream of an exclusive create (open mode x) under its dated folder: it cannot replace a record',
        'path.write_bytes(body)':
            'a kill-switch file inside a tempfile.TemporaryDirectory (compare_readers, the fixed-state check)',
        'stripped.write_bytes(body[3:])':
            'the BOM-stripped copy inside the same TemporaryDirectory (_ruled_bom_rearm, CL-267, addendum 727); removed in its finally',
    },
    'mc_cl267_cl268_bom_and_reread.py': {
        'p.write_bytes(body)':
            'a kill-switch file inside a tempfile.TemporaryDirectory (B1 seeded states; B2 scripted reads)',
        'p.write_bytes(BOM + body)':
            'the BOM-prefixed variant inside the same TemporaryDirectory (B1)',
        'p.write_text(\'{"enabled": true}\', encoding="utf-8")':
            'the armed switch each B3 trial starts from, inside a TemporaryDirectory',
        'p.write_text(json.dumps({"enabled": True}), encoding="utf-8")':
            'the person\'s rewrite B3 races against the poll, inside a TemporaryDirectory',
    },
    'mc_cl132_sitting_route.py': {
        '(d / "open-items.md").write_text(HEADER + "".join(lines), encoding="utf-8")':
            "a planted vault and ledger under the run's temp directory (write_vault / write_ledger take tmp)",
        '(repo / "MILESTONE_LEDGER.md").write_text("".join(f"## Addendum {n} — x\\n\\nbody\\n\\n" for n in sorted(held)),':
            "a planted vault and ledger under the run's temp directory (write_vault / write_ledger take tmp)",
    },
    'mc_f02_wiring.py': {
        'tmp.write_text("versions:\\n  - version: 1\\n    effective_from: \'2026-10-09\'\\n"':
            'a plant yaml under data/plants (f02_blank_framework.yaml), never the artifacts folder',
    },
    'mc_f22_harness_hygiene.py': {
        'live[kind].write_text("x")':
            "the gate's planted leak under data/ (F22_PLANT_*), never the artifacts folder",
        'with open(live[kind], "w") as fh:':
            "the gate's planted leak under data/ (F22_PLANT_*), never the artifacts folder",
        't.write_text("x")':
            'a temp file under the system temp directory',
        'with open(path, "w", encoding="utf-8") as fh:':
            'emit_seq.txt under the mkdtemp charter root passed in argv (_seq_trial)',
        '(root / "data" / "prospecting" / "targeting_table.json").write_text(':
            "the FX arm's fixture targeting table inside its own tempfile.TemporaryDirectory (CL-1669)",
    },
    'mc_f36_stage_report_notes.py': {
        'with open(p, "w", encoding="utf-8", newline="\\n") as fh:':
            'two files inside a tempfile.TemporaryDirectory for git diff --no-index',
    },
    'mc_f66_artifact_records.py': {
        'f.write_bytes(data)':
            "throwaway git repositories under the run's temp directory",
        '(repo / p).write_bytes(b)':
            "throwaway git repositories under the run's temp directory",
        '(repo / p).write_bytes(first[p]); continue':
            "throwaway git repositories under the run's temp directory",
        '(repo / p).write_bytes(new)':
            "throwaway git repositories under the run's temp directory",
    },
    'mc_f69_ghost_identity.py': {
        '(t / "scripts" / "__init__.py").write_text("", encoding="utf-8")':
            "stub trees under the run's temp base (build_trees)",
        '(t / "tests" / "test_venue_fee_measure.py").write_text(STUB, encoding="utf-8")':
            "stub trees under the run's temp base (build_trees)",
        '(t / argv[0]).write_text(STUB, encoding="utf-8")':
            "stub trees under the run's temp base (build_trees)",
    },
    'mc_fault_intake.py': {
        'e["vault"].write_bytes(VAULT_LOG.read_bytes())':
            'a copied estate and drafts inside a tempfile.TemporaryDirectory (_estate takes tmp)',
        'e["benchmark"].write_bytes((REPO / "adaptive_apex/health/benchmark.py").read_bytes())':
            'a copied estate and drafts inside a tempfile.TemporaryDirectory (_estate takes tmp)',
        'e["clusters"].write_bytes((REPO / "tools/fold_clusters.py").read_bytes())':
            'a copied estate and drafts inside a tempfile.TemporaryDirectory (_estate takes tmp)',
        '"sys.exit(3) if v.stat().st_mtime_ns != m else v.write_bytes(out.encode(\'utf-8\'))")':
            'a copied estate and drafts inside a tempfile.TemporaryDirectory (_estate takes tmp)',
        'dp.write_text(json.dumps(dict(HEALTHY, fault=f"**[GOVERNANCE]** race {k}")),':
            'a copied estate and drafts inside a tempfile.TemporaryDirectory (_estate takes tmp)',
        'd.write_text(json.dumps(HEALTHY if twin else dict(HEALTHY, **over)),':
            'a copied estate and drafts inside a tempfile.TemporaryDirectory (_estate takes tmp)',
        # F27 / CL-657 (2026-11-11): the --cl657 race leg's planted worktrees
        'mine.write_text(FI.add_cluster(src, {{"key": key, "mechanism": "m", "files": ["a.py"],':
            "a planted worktree's clusters file inside a tempfile.TemporaryDirectory (cl657_world)",
        '(tree / "clusters.py").write_text(CL657_SEED_SRC % CL657_BASE, encoding="utf-8")':
            "a planted worktree's clusters file inside a tempfile.TemporaryDirectory (cl657_world)",
        'd.write_text(json.dumps(HEALTHY), encoding="utf-8")':
            'a copied estate and drafts inside a tempfile.TemporaryDirectory (_estate takes tmp)',
        'e["vault"].write_bytes(e["vault"].read_bytes() + b"\\r\\n")':
            'a copied estate and drafts inside a tempfile.TemporaryDirectory (_estate takes tmp)',
        # prod-49's --cl363 legs (CL-363, 2026-10-23). Read before declaring:
        # `cl363_put` is the legs' one write; its callers write the S3 render,
        # the planted B registers and the door drafts, every one under the
        # tempfile.mkdtemp root `cl363_run` removes in its finally.
        'p.write_bytes(data)':
            'private register copies and door drafts under the tempfile.mkdtemp root cl363_run removes; never the shared tree or the live vault, never under artifacts/ (the record goes through write_record)',
        # the six copies below build the legs' private registers and estates;
        # every destination is under that same mkdtemp root (b, e[...], vb and
        # b_vault are all built from it), and every source is only READ
        'shutil.copyfile(live.joinpath(*IR.BUILD_DIR, reg), b / reg)':
            'a private copy of one vault register into the S0/S3 vault under the tempfile.mkdtemp root cl363_run removes; the live vault is only read',
        'shutil.copyfile(clean.joinpath(*IR.BUILD_DIR, "open-items.md"), e["vault"])':
            'the planted estate\'s fault log, copied from the private S0 vault into a mkdtemp directory under the same root',
        'shutil.copyfile(REPO / "adaptive_apex" / "health" / "benchmark.py", e["benchmark"])':
            'the planted estate\'s benchmark.py copy under the same mkdtemp root; the repo file is only read',
        'shutil.copyfile(REPO / "tools" / "fold_clusters.py", e["clusters"])':
            'the planted estate\'s fold_clusters.py copy under the same mkdtemp root; the repo file is only read',
        'shutil.copytree(vault, vb)':
            'register B for the read-skew leg, a copy of a private vault into a mkdtemp directory under the same root',
        'shutil.copytree(v0, b_vault)':
            'plant P2\'s other register, a copy of the private S0 vault into a mkdtemp directory under the same root',
    },
    'mc_loop_stage_noop.py': {
        'path.write_text(source, encoding="utf-8")':
            "the sandboxed world under root: the loop's source copy and its config inputs",
        '(root / "config" / "instrument_universe.yaml").write_text(':
            "the sandboxed world under root: the loop's source copy and its config inputs",
        '(root / rel).write_text(committed_input(rel), encoding="utf-8")':
            "the sandboxed world under root: the loop's source copy and its config inputs",
        '(root / "config" / "hunt_config.yaml").write_text(':
            "the sandboxed world under root: the loop's source copy and its config inputs",
        # CL-894 (F239, session A3, 2026-11-20): plant_data_cache's two writes
        'path.write_bytes(text.encode("utf-8"))':
            "the sandboxed world under root: a planted daily cache CSV under <world>/data/cache (plant_data_cache, CL-894)",
        'path.with_suffix(".provenance.json").write_bytes(':
            "the sandboxed world under root: the planted CSV's sidecar under <world>/data/cache (plant_data_cache, CL-894)",
    },
    'mc_tier_floor.py': {
        'json.dump(out, fh, indent=1, sort_keys=True)':
            'the stream of an exclusive create (open mode x) after an exists-refusal: it cannot replace a record',
    },
    'mc_two_log_register.py': {
        'open(p, "w").close()':
            "a jsonl under the arm's temp directory (a2 takes tmp)",
    },
    'mc_uu_improvements.py': {
        'json.dump(out, fh, indent=1, sort_keys=True, default=str)':
            'the stream of an exclusive create (open mode x) after an exists-refusal: it cannot replace a record',
    },
    'mc_f66b_scratch_and_sites.py': {
        '(d / "bg_regime_dials.json").write_text(json.dumps({"pid": STATE.pid}), encoding="utf-8")':
            "a planted loop file in a world's scratch run (the writer arm's driver), under the mkdtemp base (main), inside one World's root, never the artifacts folder",
        'path.write_text(source, encoding="utf-8")':
            "the driver module copied into a world (load_driver), under the mkdtemp base (main), inside one World's root, never the artifacts folder",
        '(d / n).write_text(t, encoding="utf-8")':
            "arm A1's plain per-file record set, written into a world's repo, under the mkdtemp base (main), inside one World's root, never the artifacts folder",
        'Path(marker).write_text("x"); time.sleep(300)':
            "the kill child's marker file (a string literal: CHILD's source), written into a world's root",
        'child.write_text(CHILD, encoding="utf-8")':
            "the kill child's script (real_kill), under the mkdtemp base (main), inside one World's root, never the artifacts folder",
        '\'open("artifacts/c1/extra.json", "w").write(t)\\n\',':
            "a string literal: a planted gate's SOURCE in CENSUS_GATES / CENSUS_DECL, read by the census arm and never executed",
        '\'Path(tmp, "w.json").write_text(t, encoding="utf-8")  # now points elsewhere\\n\',':
            "a string literal: a planted gate's SOURCE in CENSUS_GATES / CENSUS_DECL, read by the census arm and never executed",
        '\'# was: open("artifacts/t1.json", "w") - struck, history\\n\'':
            "a string literal: a planted gate's SOURCE in CENSUS_GATES / CENSUS_DECL, read by the census arm and never executed",
        '\'Path(tmp, "w.json").write_text(t, encoding="utf-8")\\n\',':
            "a string literal: a planted gate's SOURCE in CENSUS_GATES / CENSUS_DECL, read by the census arm and never executed",
        '"mc_c2.py": {\'Path(tmp, "w.json").write_text(t, encoding="utf-8")\': "a temp world"},':
            "a string literal: a planted gate's SOURCE in CENSUS_GATES / CENSUS_DECL, read by the census arm and never executed",
        '"mc_c3.py": {\'open("artifacts/c3/old.json", "w").write(t)\': "a site since removed"},':
            "a string literal: a planted gate's SOURCE in CENSUS_GATES / CENSUS_DECL, read by the census arm and never executed",
        '"mc_t3.py": {\'Path(tmp, "w.json").write_text(t, encoding="utf-8")\': "a temp world"},':
            "a string literal: a planted gate's SOURCE in CENSUS_GATES / CENSUS_DECL, read by the census arm and never executed",
        '(r / "scripts" / n).write_text(s, encoding="utf-8")':
            "a planted gate written into the census arm's own mkdtemp repo (arm_census), never this repo's scripts",
    },
    'mc_cl242_sitting_reach.py': {
        'path.write_text(text, encoding="utf-8")':
            "a world's ledger written into the mkdtemp tmp of run_l1, never the repo ledger or the artifacts folder",
        '(snap / "MILESTONE_LEDGER.md").write_text(text, encoding="utf-8")':
            'a snapshot of the ledger under the mkdtemp tmp (tmp/l3), never the repo ledger or the artifacts folder',
    },
    'mc_cl105_presentation_route.py': {
        '(repo / "MILESTONE_LEDGER.md").write_text(ledger, encoding="utf-8")':
            "a world's seeded ledger written into the TemporaryDirectory of main (_estate), never the repo ledger",
        '(repo / "data" / "health" / f).write_text("", encoding="utf-8")':
            "an empty health store of a world's estate under the TemporaryDirectory (_estate), never a live store",
        '(vault / "05-build" / "open-items.md").write_text(HEADER, encoding="utf-8")':
            "a world's register header under the TemporaryDirectory (_estate), never the vault",
        '(vault / "05-build" / "health-checker-closure-build-order.md").write_text("# build order\\n", encoding="utf-8")':
            "a world's empty build order under the TemporaryDirectory (_estate), never the vault",
    },
    'mc_cl255_census_reach.py': {
        'Plants: a writer in tools/ or adaptive_apex/; Path.open("w"); shutil.copy and':
            "the module docstring's prose naming the write forms the gate plants, never executed",
        'f\'import json\\nOUT = "{rec}"\\nwith open(OUT, "w") as {fh}:\\n    json.dump({{}}, {fh})\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'w["P_mc_names"] = (mcname, f\'import json\\nopen("{rec}", "w").write("x")\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'f\'from pathlib import Path\\nwith Path("{rec}").open("w") as {fh}:\\n    {fh}.write("x")\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        "f'    json.dump({{}}, {fh})\\n')":
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'f\'({var.upper()} / "r.json").write_text("x", encoding="utf-8")\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'r.choice([f\'open({ns}.{opt}, "w").write("x")\\n\',':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'f\'from pathlib import Path\\nPath({ns}.{opt}).write_text("x")\\n\']))':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'f\'{var}.write_text("x", encoding="utf-8")\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'f\'import json, sys\\njson.dump({{}}, open(sys.argv[{1 + r.randrange(2)}], "w"))\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'f\'class C: pass\\ncfg = C()\\ncfg.p = {ns}.{opt}\\nopen(cfg.p, "w").write("x")\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'f\'import argparse\\ndef run(o):\\n    open(o.{opt}, "w").write("x")\\n\'':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'f\'import json\\njson.dump({{"seed": {ns}.seed}}, open("data/{_name(r)}.json", "w"))\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'f\'{ns} = ap.parse_args()\\njson.dump({{}}, open("data/{_name(r)}.json", "w"))\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        "f'    import json\\n    json.dump({{}}, {fh})\\n'":
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'f\'VAULT.write_bytes(b"x")\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'w["T_declared"] = (dpath, f\'open("{rec}", "w").write("x")\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'w["T_tests"] = (f"tests/test_{_name(r)}.py", f\'open("{rec}", "w").write("x")\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
        'w["T_comment"] = (f"{top}/{_name(r)}.py", f\'# was: open("{rec}", "w") - struck\\nx = 1\\n\')':
            "a string literal: a planted source the gate's world() generates and the census reads, never executed",
    },
    # prod-2f's F22 / CL-358 gate (2026-10-23). Read before declaring: every site builds a planted
    # repository or its files inside the mkdtemp root the gate removes; none writes a record.
    'scripts/mc_cl358_git_isolation.py': {
        '(L / ".gitignore").write_text("data/\\n", encoding="utf-8")':
            "a file of the gate's planted repositories (`fake_live`, the copied work tree, the child script, the pre-fold tar), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree or the live repository, never under artifacts/ (the record goes through write_record)",
        '(L / "a.py").write_text("x = 1\\n", encoding="utf-8")':
            "a file of the gate's planted repositories (`fake_live`, the copied work tree, the child script, the pre-fold tar), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree or the live repository, never under artifacts/ (the record goes through write_record)",
        '(L / "a.py").write_text("x = 2\\n", encoding="utf-8")':
            "a file of the gate's planted repositories (`fake_live`, the copied work tree, the child script, the pre-fold tar), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree or the live repository, never under artifacts/ (the record goes through write_record)",
        '(L / "a.py").write_text("x = 3\\n", encoding="utf-8")':
            "a file of the gate's planted repositories (`fake_live`, the copied work tree, the child script, the pre-fold tar), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree or the live repository, never under artifacts/ (the record goes through write_record)",
        '(L / "data" / "store.jsonl").write_text("{}\\n", encoding="utf-8")':
            "a file of the gate's planted repositories (`fake_live`, the copied work tree, the child script, the pre-fold tar), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree or the live repository, never under artifacts/ (the record goes through write_record)",
        '(L / "data" / "store.jsonl").write_text("{}\\n{}\\n", encoding="utf-8")':
            "a file of the gate's planted repositories (`fake_live`, the copied work tree, the child script, the pre-fold tar), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree or the live repository, never under artifacts/ (the record goes through write_record)",
        'f.write_text(script, encoding="utf-8")':
            "a file of the gate's planted repositories (`fake_live`, the copied work tree, the child script, the pre-fold tar), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree or the live repository, never under artifacts/ (the record goes through write_record)",
        'shutil.copytree(L, dest, ignore=shutil.ignore_patterns(".git"))':
            "a file of the gate's planted repositories (`fake_live`, the copied work tree, the child script, the pre-fold tar), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree or the live repository, never under artifacts/ (the record goes through write_record)",
        'with open(tar, "wb") as fh:':
            "a file of the gate's planted repositories (`fake_live`, the copied work tree, the child script, the pre-fold tar), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree or the live repository, never under artifacts/ (the record goes through write_record)",
    },
    # prod-2f's F22 / CL-365, CL-366 gate (2026-10-23). Read before declaring: its one site writes the
    # pre-fold module into a TemporaryDirectory; none writes a record.
    'scripts/mc_cl365_366_release_reading.py': {
        'f.write_text(src, encoding="utf-8")':
            "the pre-fold release_gates source, written into the gate's TemporaryDirectory to be imported and compared; never the shared tree, never under artifacts/ (the record goes through write_record)",
    },
    # prod-2f's F22 fourth-fold vault cells (2026-10-23). Read before declaring: its one write is the
    # register copy it is handed, after its own proof; none writes a record.
    'tools/fold_pending/F22_fourth_fold_vault.py': {
        'os.replace(tmp, path)':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing five-line proof; never under artifacts/, and the tool writes no record',
        'with open(tmp, "wb") as fh:':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing five-line proof; never under artifacts/, and the tool writes no record',
    },
    # prod-2f's F22 fifth-fold vault cells (2026-10-23). Read before declaring: its one write is the
    # register copy it is handed, after its own proof; none writes a record.
    'tools/fold_pending/F22_fifth_fold_vault.py': {
        'os.replace(tmp, path)':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing three-line proof; never under artifacts/, and the tool writes no record',
        'with open(tmp, "wb") as fh:':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing three-line proof; never under artifacts/, and the tool writes no record',
    },
    # prod-2f's F22 sixth-fold vault cells (2026-10-23). Read before declaring: its one write is the
    # register copy it is handed, after its own proof; none writes a record.
    'tools/fold_pending/F22_sixth_fold_vault.py': {
        'os.replace(tmp, path)':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing two-line proof; never under artifacts/, and the tool writes no record',
        'with open(tmp, "wb") as fh:':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing two-line proof; never under artifacts/, and the tool writes no record',
    },
    # prod-2f's F22 seventh-fold vault cells (2026-10-23). Read before declaring: its one write is the
    # register copy it is handed, after its own proof; none writes a record.
    'tools/fold_pending/F22_seventh_fold_vault.py': {
        'os.replace(tmp, path)':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing two-line proof; never under artifacts/, and the tool writes no record',
        'with open(tmp, "wb") as fh:':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing two-line proof; never under artifacts/, and the tool writes no record',
    },
    # prod-2f's F22 eighth-fold vault cells (2026-10-26). Read before declaring: its one write is the
    # register copy it is handed, after its own proof; none writes a record.
    'tools/fold_pending/F22_eighth_fold_vault.py': {
        'os.replace(tmp, path)':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing two-line proof; never under artifacts/, and the tool writes no record',
        'with open(tmp, "wb") as fh:':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing two-line proof; never under artifacts/, and the tool writes no record',
    },
    # prod-2f's F22 / CL-391 gate (2026-10-26). Read before declaring: every site writes inside the
    # mkdtemp root `run` removes in its finally; the record goes through write_record.
    'scripts/mc_cl391_fence_long_path.py': {
        'f.write_text(src, encoding="utf-8")':
            "the pre-fold write_fence source (and its blind-strip mutation), written into the gate's mkdtemp root to be imported and compared; never the shared tree, never under artifacts/ (the record goes through write_record)",
        'with open(spell(base), "w") as fh:':
            "one drawn path spelling opened inside a planted folder under the gate's mkdtemp root, once with no fence (Windows' own answer) and once per fence under test; every folder is removed in run's finally; never under artifacts/ (the record goes through write_record)",
    },
    # prod-2f's F22 ninth-fold vault cells (2026-10-26). Read before declaring: its one write is the
    # register copy it is handed, after its own proof; none writes a record.
    'tools/fold_pending/F22_ninth_fold_vault.py': {
        'os.replace(tmp, path)':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing two-line proof; never under artifacts/, and the tool writes no record',
        'with open(tmp, "wb") as fh:':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing two-line proof; never under artifacts/, and the tool writes no record',
    },
    # prod-2f's F22 / CL-392 gate (2026-10-26). Read before declaring: every site writes inside the
    # mkdtemp root `run` removes in its finally; the record goes through write_record.
    'scripts/mc_cl392_store_guard_spelling.py': {
        'f.write_text(src, encoding="utf-8")':
            "the pre-fold suite_store_guard source, written into the gate's mkdtemp root to be armed in a child and compared; never the shared tree, never under artifacts/ (the record goes through write_record)",
        'with open(spell(base), "w") as fh:':
            "one drawn path spelling opened inside a planted estate under the gate's mkdtemp root, once with no guard (Windows' own answer) and once per guard under test in its own child; every folder and junction is removed in run's finally; never under artifacts/ (the record goes through write_record)",
    },
    # A11's R-F193-1 / R-F193-2 gates (2026-12-03; v1 superseded by v2, research/R-F193-readings-four-steps.md
    # section 5). Read before declaring: the one site is `_put`, called only by `_write_seed` with a path under
    # the world's tempfile.TemporaryDirectory; the record goes through write_record.
    'scripts/mc_rf193_readings.py': {
        'with open(path, "w", encoding="utf-8") as fh:':
            "`_put` writes one world's sealed plant file (truth, manifest or verdicts) under the TemporaryDirectory each world opens and removes; never a live store, never under artifacts/ (the record goes through write_record)",
    },
    'scripts/mc_rf193_readings_v2.py': {
        'with open(path, "w", encoding="utf-8") as fh:':
            "`_put` writes one world's sealed plant file (truth, manifest or verdicts) under the TemporaryDirectory each world opens and removes; never a live store, never under artifacts/ (the record goes through write_record)",
    },
    # A6's F211 / CL-780 (b) gate (2026-12-03). Read before declaring: the one site is `_touch`, which
    # plants an empty store file inside a world under the gate's TemporaryDirectory; the record goes
    # through write_record.
    'scripts/mc_cl780_2_panel_alarm.py': {
        'with open(p, "w", encoding="utf-8") as fh:':
            "`_touch` creates an empty planted store (the panel, or the unadopted twin store) inside a world under the gate's TemporaryDirectory, only so its mtime can be set; never the shared tree, never under artifacts/ (the record goes through write_record)",
    },
    # A6's F104 / CL-1073 gate (2026-12-04). Read before declaring: both sites write inside the gate's
    # TemporaryDirectory (`j4`'s own, and the per-run base `run` opens and removes); the record goes
    # through write_record.
    'scripts/mc_cl1073_backup_told.py': {
        'with open(out, "wb") as fh:':
            "`j4` streams `git log -p -G...` of the branch history into a patch file inside its own TemporaryDirectory, read back and removed; never the shared tree, never under artifacts/ (the record goes through write_record)",
        'with open(p, "wb") as fh:':
            "`_root` plants one world's backup run record (data/governance/backup/runs.jsonl) under a world folder inside the TemporaryDirectory `run` opens and removes; never the live store, never under artifacts/ (the record goes through write_record)",
    },
    # prod-f7's F22 / CL-417 gate (2026-10-28). Read before declaring: every site writes inside the
    # mkdtemp root under C:\t that `run` removes in its finally; the record goes through write_record.
    'scripts/mc_cl417_fence_identity.py': {
        'f.write_text(src, encoding="utf-8")':
            "the pre-fold write_fence source and its ADMIN and BLIND mutations, written into the gate's mkdtemp root to be imported and compared; never the shared tree, never under artifacts/ (the record goes through write_record)",
        'with open(spell(base), "w") as fh:':
            "one drawn path spelling (drive, long-path, admin share by any host name, GLOBALROOT) opened inside a planted folder under the gate's mkdtemp root, once with no fence (Windows' own answer) and once per fence under test; every folder and junction is removed in run's finally; never under artifacts/ (the record goes through write_record)",
    },
    # prod-8a's F105 MONEY-PATH-ROOT-ANCHOR gate (2026-10-23). Read before declaring: every site
    # builds a planted root or copy inside the mkdtemp root the gate removes; none writes a record.
    'scripts/mc_f105_money_path_root.py': {
        'with open(path, "w", encoding="utf-8") as fh:':
            "a file of the gate's planted roots (built modules copied into them, a planted switch, arm, .env and holder record, the whole-tree and unscrubbed copies), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree, never under artifacts/ (the record goes through write_record)",
        'shutil.copytree(L, W)':
            "a file of the gate's planted roots (built modules copied into them, a planted switch, arm, .env and holder record, the whole-tree and unscrubbed copies), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree, never under artifacts/ (the record goes through write_record)",
        'shutil.copytree(L / "data", U / "data")':
            "a file of the gate's planted roots (built modules copied into them, a planted switch, arm, .env and holder record, the whole-tree and unscrubbed copies), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree, never under artifacts/ (the record goes through write_record)",
    },
    # prod-c5's F107 CODE-IDENTITY gate (2026-10-23). Read before declaring: every planted
    # file goes through the gate's one helper `_put`; the copy reads the live ledger into temp.
    'scripts/mc_f107_code_identity.py': {
        'path.write_bytes(data)':
            "a file of the gate's planted worlds (a scratch git repository, a planted release folder with its manifest, ledger copies it rewrites or truncates, the pre-fold reader's source), all under the tempfile.mkdtemp root `run` removes in its finally; never the shared tree or the live ledger, never under artifacts/ (the record goes through write_record)",
        'shutil.copyfile(live, root / LG.LEDGER_BASENAME)':
            "a READ of the live harness ledger into the gate's mkdtemp root for H5 (the live file is opened only to be copied, never written); the copy is removed with the root, never under artifacts/",
    },
    'tools/fold_pending/F107_code_identity_vault.py': {
        'with open(tmp, "wb") as fh:':
            'the vault register copy named on the command line (the working copy or a HEAD copy for a blob), written whole through a temp file and os.replace after a refusing proof (three cells, one inserted row, every other line identical); never under artifacts/, and the tool writes no record',
        'os.replace(tmp, path)':
            'the same register copy: the temp file above replaces it whole, after the proof; never under artifacts/, and the tool writes no record',
    },
    # F10 / CL-913 (2026-11-30, A3): I8's own planted world, the T2 status file of five ABSENT refusals
    'scripts/mc_f10_cost_input.py': {
        '(Path(td) / "data" / "tester" / "t2_status.json").write_text(':
            "I8's planted T2 status file, inside the tempfile.TemporaryDirectory i8 opens and removes; never a live store, never under artifacts/ (the record goes through write_record)",
    },
}


def _main(argv: Optional[List[str]] = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="gate_report")
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keep", help="keep a scratch run as a NEW record")
    k.add_argument("name")
    k.add_argument("record")
    sub.add_parser("backlog", help="list the gates that still write in place")
    a = ap.parse_args(argv)
    if a.cmd == "keep":
        print(keep(a.name, a.record))
    else:
        print("\n".join(in_place_writers()))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
