"""CL-88 — did THIS run write into the counted-trials pool? Answered from
the rows, not from a digest of a file another loop appends to.

THE GAP, NAMED BEFORE THE BUILD (R3). The weekly cost-sensitivity run
(`scripts/cost_sensitivity_weekly.py`) proved the pool untouched by
sha256(whole file) before == after. The creation loop appends to
`data/trials/kc4_pool.jsonl` every cycle, so the digest changes on a normal
night: the summary read ``untouched: False`` on 2026-10-02, 2026-10-05 and
2026-10-06 (the nightly's `item10.cost_sensitivity` receipt RED on the
last two) and True on thirteen others — a reading decided by whether the loop
happened to append inside the run's window. A real leak into the pool would
read exactly like a normal night. Two owners of one file, one assuming
exclusive access (R4 clause a; fault log CL-88). And because the script
returns exit 2 on that RED, a false RED also ENDS the weekly daemon's
continuous loop.

WHAT THIS DOES — two independent layers (research/R-CL88-pool-witness.md):

  PREVENTION   `install_open_audit` adds, in each sandbox worker, a
               process-wide audit hook (PEP 578) that refuses EVERY
               write-capable Python-level open of the live pool — builtin,
               io, pathlib and os.open alike — matched by file IDENTITY, not
               by path string; fail-closed and irremovable. It counts every
               subprocess launch, because a child process is not mediated.
               `isolation_proof` records, per worker, that the hook guards
               the live pool, that no module-level path of the sandboxed loop
               still points into the live data folder, and that no subprocess
               was launched beyond a measured read-only allowlist (`git
               rev-parse`, which the real judge runs for its code hash). A first form wrapped the registry's one write
               function instead; the research refuted it before it shipped
               (Garfinkel 2003, Watson 2007: one wrapped call is not complete
               mediation, and a one-path refusal is a denylist).
  DETECTION    `mark` records the pool's length up to its last newline and
               the sha256 of exactly those bytes; `witness` proves the same
               bytes are still the file's prefix (history intact — the
               append-only property, which the whole-file digest could not
               separate from an append), then reads ONLY the appended
               complete lines and attributes each one:
                 run       carries the re-judge's own id marker (`CF-…`,
                           every spawn, batch and the sweep members that cite
                           it) or its origin text — a LEAK;
                 unmarked  a row KIND the re-judge writes WITHOUT a marker
                           and the loop also writes, content-identical
                           (the estimator-config registration: 700 of 65,290
                           real scratch rows, 1.07%, measured 2026-10-07) —
                           not attributable from content;
                 foreign   anything else — the creation loop's append.
               A partial last line is IN FLIGHT and is counted, never parsed.

THE VERDICT. ``untouched`` = history intact AND no run row AND no unreadable
complete line AND (no unmarked-kind row OR isolation PROVEN on every worker).
The unmarked kind is the detection layer's DECLARED blind spot; it is closed
by the prevention layer's proof, never by assuming the loop wrote it. Without
a proof such a row fails closed.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. It catches a REWRITE of the
pool's history by ANY writer (the digest could not tell that from an
append either), it names which rows leaked, and it stops a leak before it
lands rather than reporting it a week later.

WHAT IT CANNOT SEE, stated (the counter-sources, Garfinkel 2003 /
Watson 2007 / PEP 578's own warning that in-process sandboxing has always
failed): the hook mediates Python-level opens in the worker's own process. A
child process, a C extension writing without Python's open, or a writer
outside the run entirely is not mediated — a subprocess launch voids the
proof, and the detection layer stands behind the rest, blind only where a
leaked row carries no marker (the unmarked kind, measured). The marker
pattern and the unmarked kinds are measured on the re-judge's code as of
2026-10-07; a new row kind it writes must be added.

DETERMINISM: pure reads of the file; no clock, no randomness.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Mapping, Optional

#: The re-judge's id prefix (`scripts/counterfactual_cost_rejudge.py`:
#: ``sid = f"CF-{tag}-..."``; the batch is ``BG-{sid}``, each sweep member's
#: basis cites the batch). A token boundary, so "ABCF-" never matches.
#: Measured 2026-10-07: 0 of 166,270 live pool rows carry it.
RUN_MARKER = re.compile(r"(?<![A-Za-z0-9_])CF-")
#: The re-judge's spawn origin text (same file, ``origin_reference``).
RUN_ORIGIN = "COUNTERFACTUAL re-judge"
#: Row kinds the re-judge writes WITHOUT a marker and the creation loop
#: writes too, content-identical (`scripts/loop_background.py`
#: ``ESTIMATOR-CONFIG-{cls}-DAILY-{run_on}``). Measured 2026-10-07 over every
#: scratch pool under artifacts/counterfactual/: 700 of 65,290 rows, all
#: this kind, in five classes.
UNMARKED_KINDS = frozenset({"estimator config"})

_CHUNK = 1 << 20


class LivePoolWriteRefused(RuntimeError):
    """A sandboxed run tried to append to the live counted-trials pool."""


@dataclass(frozen=True)
class PoolMark:
    path: str
    exists: bool
    size: int               # bytes up to and including the last newline
    prefix_sha256: str      # sha256 of exactly those bytes
    rows: int               # complete lines in them


def _hash_prefix(fh, size: int):
    h = hashlib.sha256()
    left, rows = size, 0
    while left > 0:
        chunk = fh.read(min(_CHUNK, left))
        if not chunk:
            break
        h.update(chunk)
        rows += chunk.count(b"\n")
        left -= len(chunk)
    return h.hexdigest(), size - left, rows


def _last_newline_end(path: Path) -> int:
    """Offset just past the file's last newline (0 if none)."""
    size = path.stat().st_size
    with path.open("rb") as fh:
        pos = size
        while pos > 0:
            step = min(_CHUNK, pos)
            fh.seek(pos - step)
            chunk = fh.read(step)
            i = chunk.rfind(b"\n")
            if i >= 0:
                return pos - step + i + 1
            pos -= step
    return 0


def mark(path) -> PoolMark:
    """The pool as it stands: its complete-line length and that prefix's
    digest. A partial last line (a write in flight) is left out, so a mark
    taken mid-append is still a prefix of every later state."""
    p = Path(path)
    if not p.exists():
        return PoolMark(str(p), False, 0, hashlib.sha256(b"").hexdigest(), 0)
    end = _last_newline_end(p)
    with p.open("rb") as fh:
        digest, got, rows = _hash_prefix(fh, end)
    return PoolMark(str(p), True, got, digest, rows)


def is_run_row(text: str) -> bool:
    return bool(RUN_MARKER.search(text)) or RUN_ORIGIN in text


def witness(path, before: PoolMark, *, isolation: Optional[Mapping] = None,
            unmarked_kinds: Iterable[str] = UNMARKED_KINDS) -> Dict[str, object]:
    """Compare the pool now with ``before``. Returns the record the summary
    carries; ``untouched`` is the verdict (see the module docstring)."""
    p = Path(path)
    kinds = set(unmarked_kinds)
    out: Dict[str, object] = {
        "before": asdict(before), "history_intact": True, "history_note": "",
        "appended_rows": 0, "run_rows": 0, "unmarked_kind_rows": 0,
        "foreign_rows": 0, "unreadable_rows": 0, "in_flight_bytes": 0,
        "run_row_ids": [], "isolation": dict(isolation) if isolation else None,
    }
    if not p.exists():
        if before.exists and before.size:
            out["history_intact"] = False
            out["history_note"] = "the pool existed with history before the run and is gone"
        return _verdict(out)
    size = p.stat().st_size
    if size < before.size:
        out["history_intact"] = False
        out["history_note"] = f"the pool shrank: {before.size} bytes before, {size} now"
        return _verdict(out)
    with p.open("rb") as fh:
        digest, got, _ = _hash_prefix(fh, before.size)
        if got != before.size or digest != before.prefix_sha256:
            out["history_intact"] = False
            out["history_note"] = ("the bytes the pool held before the run are not its "
                                   "prefix now — history was rewritten, not appended to")
            return _verdict(out)
        tail = fh.read()
    end = tail.rfind(b"\n") + 1
    out["in_flight_bytes"] = len(tail) - end
    ids: List[str] = []
    from adaptive_apex.governance import jsonl_rows as _jsonl_rows   # CL-672
    for raw in _jsonl_rows.lines(tail[:end].splitlines()):
        if not raw.strip():
            continue
        out["appended_rows"] += 1
        text = raw.decode("utf-8", "replace")
        try:
            row = json.loads(text)
        except json.JSONDecodeError:
            out["unreadable_rows"] += 1
            continue
        if is_run_row(text):
            out["run_rows"] += 1
            if len(ids) < 20:
                ids.append(str(row.get("trial_id") if isinstance(row, dict) else text[:80]))
        elif isinstance(row, dict) and row.get("trial_type") in kinds:
            out["unmarked_kind_rows"] += 1
        else:
            out["foreign_rows"] += 1
    out["run_row_ids"] = ids
    return _verdict(out)


def _verdict(out: Dict[str, object]) -> Dict[str, object]:
    iso = out.get("isolation") or {}
    proven = bool(iso.get("proven"))
    reasons = []
    if not out["history_intact"]:
        reasons.append(f"HISTORY NOT INTACT: {out['history_note']}")
    if out["run_rows"]:
        reasons.append(f"LEAK: {out['run_rows']} appended row(s) carry the run's own marker "
                       f"({', '.join(out['run_row_ids'][:3])})")
    if out["unreadable_rows"]:
        reasons.append(f"{out['unreadable_rows']} appended complete line(s) do not parse")
    if out["unmarked_kind_rows"] and not proven:
        reasons.append(f"{out['unmarked_kind_rows']} appended row(s) of a kind the run writes "
                       "without a marker, and no isolation proof covers the run — "
                       "not attributable, failed closed")
    out["untouched"] = not reasons
    out["reason"] = ("; ".join(reasons) if reasons else
                     f"history intact; {out['appended_rows']} row(s) appended during the run, "
                     f"none the run's ({out['foreign_rows']} foreign, "
                     f"{out['unmarked_kind_rows']} unmarked-kind under "
                     f"{'a proven isolation' if proven else 'no proof, none present'})")
    return out


# ------------------------------------------------------------- prevention
#
# R-CL88 §3 (research/R-CL88-pool-witness.md): a wrapper on the registry's
# one write function is NOT complete mediation — Garfinkel 2003 and Watson
# 2007 (A) show interposition on one call misses every other route (raw
# open, os.open, pathlib, a subprocess), and a one-path refusal is a
# denylist, which Saltzer & Schroeder's fail-safe defaults (A) reject. The
# guard is therefore a process-wide AUDIT HOOK (PEP 578, B): every
# Python-level open — builtin, io, pathlib, os.open — raises the "open"
# event, the hook compares the target with the live pool by FILE IDENTITY
# (device and inode, so case, a short name or a second spelling cannot
# alias past it), and refuses any write-capable open of it. A hook cannot be
# removed once added, so the code under test cannot take it down. A child
# process is NOT covered — the hook counts every subprocess launch, and a
# worker that launched one cannot prove isolation.

_WRITE_FLAGS = (os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC)
_AUDIT = {"installed": None, "refused": 0, "subprocesses": 0, "allowed_children": 0,
          "unmediated": []}

#: Children ALLOWED without voiding the proof: an allowlist (fail-safe
#: defaults), each entry measured. The real judge stamps its code hash with
#: `git rev-parse HEAD` (`scripts/run_specifications.py`); the first real
#: smoke (2026-10-07) voided a worker's proof on exactly that launch and the
#: worker then judged nothing. `git rev-parse` reads the repository's object
#: store and writes nothing. Anything else a worker launches voids the proof
#: and is recorded by argv.
READ_ONLY_CHILDREN = (("git", "rev-parse"),)
#: Children allowed only as their EXACT argv (a general-purpose shell may not
#: be admitted by prefix). The second real smoke (2026-10-07) voided both
#: workers on joblib/loky's physical-core count
#: (`joblib/externals/loky/backend/context.py` `_count_physical_cores_win32`,
#: read from the installed source): a CIM query, and its wmic fallback.
EXACT_READ_ONLY_CHILDREN = (
    ("powershell", "-command", "(get-ciminstance", "-classname", "win32_processor).numberofcores"),
    ("wmic", "cpu", "get", "numberofcores", "/format:csv"),
)


def _argv(argv) -> List[str]:
    """The child's argv as a list. On Windows `subprocess` flattens it to one
    command-line string BEFORE raising the audit event, so a string is split
    the way the shell would quote it (posix=False keeps backslashes)."""
    import shlex
    if isinstance(argv, (str, bytes)):
        try:
            return [a.strip('"') for a in shlex.split(os.fsdecode(argv), posix=False)]
        except ValueError:
            return [os.fsdecode(argv)]
    return [os.fsdecode(a) for a in list(argv)]


def _allowed_child(argv) -> bool:
    try:
        toks = [a.lower() for a in _argv(argv)]
    except (TypeError, ValueError):
        return False
    if not toks:
        return False
    toks[0] = os.path.basename(toks[0])
    if toks[0].endswith(".exe"):
        toks[0] = toks[0][:-4]
    return tuple(toks[:2]) in READ_ONLY_CHILDREN or tuple(toks) in EXACT_READ_ONLY_CHILDREN


def _identity(path) -> Optional[tuple]:
    try:
        st = os.stat(path)
    except (OSError, TypeError, ValueError):
        return None
    return (st.st_dev, st.st_ino)


def _writes(mode, flags) -> bool:
    if isinstance(mode, str) and any(c in mode for c in "wax+"):
        return True
    return isinstance(flags, int) and bool(flags & _WRITE_FLAGS)


def install_open_audit(live_pool) -> Dict[str, object]:
    """Install, once per process, the hook that refuses any write-capable
    open of ``live_pool`` (by identity) and counts subprocess launches.
    Returns the state. Idempotent: a second call names the same pool or
    raises (a process cannot guard two pools with one irremovable hook)."""
    live = str(Path(live_pool).resolve())
    ident = _identity(live)
    if _AUDIT["installed"] is not None:
        if _AUDIT["installed"] != live:
            raise RuntimeError(f"an open-audit for {_AUDIT['installed']} is already "
                               f"installed in this process; cannot guard {live}")
        return dict(_AUDIT)

    def hook(event, args):
        if event == "open":
            path, mode, flags = (tuple(args) + (None, None, None))[:3]
            if isinstance(path, int) or not _writes(mode, flags):
                return
            same = (ident is not None and _identity(path) == ident)
            if not same:
                try:
                    same = str(Path(os.fsdecode(path)).resolve()).lower() == live.lower()
                except (OSError, TypeError, ValueError):
                    same = False
            if same:
                _AUDIT["refused"] += 1
                raise LivePoolWriteRefused(
                    f"a sandboxed run tried to open the live pool {live} for writing")
        elif event == "subprocess.Popen" and len(args) > 1 and _allowed_child(args[1]):
            _AUDIT["allowed_children"] += 1
        elif event in ("subprocess.Popen", "os.system", "os.spawn", "os.exec",
                       "os.startfile", "os.posix_spawn"):
            _AUDIT["subprocesses"] += 1
            if len(_AUDIT["unmediated"]) < 5:
                try:
                    shown = _argv(args[1])[:4] if len(args) > 1 else []
                except (TypeError, ValueError):
                    shown = [repr(args)[:80]]
                _AUDIT["unmediated"].append([event] + shown)

    import sys
    sys.addaudithook(hook)
    _AUDIT["installed"] = live
    return dict(_AUDIT)


def isolation_proof(loop_module, data_root, live_pool) -> Dict[str, object]:
    """One worker's proof: the audit hook guards the live pool, no
    module-level path of the sandboxed loop is still bound under the live
    data folder, and no subprocess was launched (a child is not mediated)."""
    from adaptive_apex.research.loop_sandbox import live_paths_left
    left = live_paths_left(loop_module, data_root)
    live = str(Path(live_pool).resolve())
    on = _AUDIT["installed"] == live
    return {"pid": os.getpid(), "live_paths_left": left, "audit_on": on,
            "refused": _AUDIT["refused"], "subprocesses": _AUDIT["subprocesses"],
            "allowed_children": _AUDIT["allowed_children"],
            "unmediated": list(_AUDIT["unmediated"]),
            "proven": (not left) and on and _AUDIT["subprocesses"] == 0}


def write_proof(directory, proof: Mapping) -> None:
    """Each worker overwrites its own proof file after every cell, so the
    last state of the process is what the run reads."""
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(d / f"isolation_{proof.get('pid')}.json", json.dumps(dict(proof)), encoding="utf-8")


def read_proofs(directory) -> List[dict]:
    out = []
    for p in sorted(Path(directory).glob("isolation_*.json")):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            out.append({"pid": p.name, "proven": False, "unreadable": True})
    return out


def combine_proofs(proofs: Iterable[Mapping]) -> Dict[str, object]:
    """Fold per-worker proofs: proven only if at least one worker reported and
    every one proved. An empty set is NOT a proof."""
    ps = list(proofs)
    bad = [p for p in ps if not p.get("proven")]
    return {"workers": len(ps), "proven": bool(ps) and not bad,
            "refused_writes": sum(int(p.get("refused") or 0) for p in ps),
            "failed": [{"pid": p.get("pid"), "live_paths_left": p.get("live_paths_left"),
                        "audit_on": p.get("audit_on"), "subprocesses": p.get("subprocesses"),
                        "unmediated": p.get("unmediated")} for p in bad][:10]}
