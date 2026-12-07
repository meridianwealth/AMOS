"""Which code APPENDS to a store without the estate's append lock? — F200 / CL-100.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Two processes appending to one file
on this machine tear and LOSE rows (`scripts/mc_two_log_register.py` A1,
2026-10-05: 4 writers x 400 rows, up to ~400 of 1,600 rows missing on 4 of 5
seeds). I53 built the remedy, `governance/locked_append.py`, and moved four
health stores onto it; CL-100 was left to name the rest. Nothing did: no
census named which stores more than one process appends, about 150 append
sites stayed bare, and nothing stopped a new one. In its absence the estate
added appenders freely, each one safe only while nobody else happened to
write the same file — a property no code states and no test reads.

**WHY THE CENSUS DOES NOT TRY TO NAME "MULTI-WRITER" STORES.** Whether a store
has one appending process is not readable from the code: the same script runs
as a daemon and under a session's hand, the executor launches scripts on
request, two sessions run one tool at once, and a store's path is often handed
in by a caller. The F98 reach (`store_write_census.loop_reach`) puts most
library appenders under twelve or more loops at once, which over-approximates
what runs and still misses every tool a session runs. A census that declared a
store SINGLE-writer would be asserting the one thing it cannot check. So the
default is reversed: **every append to a store goes through the lock**
(`append_line` for a row, `open_append` for a handle — the same `<path>.lock`
sidecar, so the two serialise against each other), and a bare append is a
FINDING unless it is one of the declared kinds below. The lock costs one
sidecar open and one OS lock call per append.

**WHAT IT DOES.** Over every `.py` under `adaptive_apex/`, `scripts/` and
`tools/` it takes the APPEND and MULTI_APPEND sites of F98's own walker
(`store_write_census.write_sites`, so the two censuses read one syntax) and
classes each:
  LOCK       the opened file's own expression names a lock (`lock` in it):
             the handle IS an OS lock, and no row is written to it
  DECLARED   listed in `DECLARED_SITES` by (file, function, line text) with
             one of `DECL_CLASSES` and a reason checked by reading the code:
               OWN_LOCK  the append runs inside a lock on the same store that
                         the site's own code takes (named)
               SINK      a child process's stdout/stderr sink, written by the
                         OS, not by rows
               NO_WRITE  opened only to fsync or to hold; nothing written
               OWED      the file is held by another session's build claim;
                         the holder is named and the move is theirs to land
             A declaration whose site is gone is STALE and fails its test,
             except an OWED one, which is paid by the site leaving.
  FINDING    any other bare append.
Calls to `append_line` and `open_append` are counted as LOCKED sites.
`scripts/mc_*.py` are research harnesses (their bare arms ARE the attacks,
and they write scratch) and are not scanned; `tests/` is not scanned.

**THE HONEST LIMITS, CARRIED.** Static: a write reached through an object
attribute or a callable passed in is invisible, and a store written by a
third-party library (`to_csv(mode="a")`) is not read as an append. A locked
site is safe only against other LOCKED writers: one bare writer on the same
store reopens the exposure, which is why the census refuses bare sites
estate-wide and not per store. The lock does not fsync (a power cut can lose
the newest row, a different fault). Measured on the live stores 2026-11-19:
0 torn lines in 1,934,293 rows over 304 JSONL files, so the exposure was
latent at that day's write rates — and a row wholly overwritten by a longer
one leaves no tear, so that count does not bound the loss at zero.

DETERMINISM: pure functions over files; no clock, no randomness.
"""
from __future__ import annotations

import ast
import pathlib
import re
from typing import Dict, Iterable, List, Optional, Tuple

from adaptive_apex.governance import store_write_census as _swc

REPO = pathlib.Path(__file__).resolve().parents[2]

ROOTS = ("adaptive_apex", "scripts", "tools")
LOCKED_CALLS = frozenset(("append_line", "open_append"))
DECL_CLASSES = ("OWN_LOCK", "SINK", "NO_WRITE", "OWED")
LOCK, DECLARED, FINDING = "LOCK", "DECLARED", "FINDING"

_LOCKNAME = re.compile(r"lock", re.I)

_OWED_A3 = ("OWED", "A3's F176 claim holds scripts/loop_background.py::main and ::run_cell_pipeline "
            "(2026-11-19); the move is one call, open_append(<path>, \"a\", encoding=\"utf-8\")")
_OWED_A14 = ("OWED", "A14's F201 claim holds this file (2026-11-19); the move is one call, open_append")
# _OWED_A2 retired 2026-11-19 (A2, F03): scripts/t2_live_run.py's three LIVE_ORDERS
# appends moved to open_append, so their OWED declarations are gone with it.
_LB = "scripts/loop_background.py"

#: (file, function, line text) -> (class, reason). A SITE, never a file waiver.
#: Each reason was checked by reading the code on 2026-11-19 (F200 / CL-100).
DECLARED_SITES: Dict[Tuple[str, str, str], Tuple[str, str]] = {
    # ---- OWN_LOCK: the append runs inside a lock its own code takes
    ("adaptive_apex/governance/locked_append.py", "append_line", 'with open(path, "ab") as fh:'):
        ("OWN_LOCK", "the lock itself: written inside _append_lock(path), the <path>.lock sidecar"),
    ("adaptive_apex/governance/locked_append.py", "open_append", 'with open(path, "ab") as fh:'):
        ("OWN_LOCK", "the lock itself: open_append's binary branch, inside _append_lock(path)"),
    ("adaptive_apex/governance/locked_append.py", "open_append",
     'with open(path, "a", encoding=encoding, newline=newline) as fh:'):
        ("OWN_LOCK", "the lock itself: open_append's text branch, inside _append_lock(path)"),
    ("adaptive_apex/reporting/receipts.py", "_append_bytes", 'with open(path, "ab") as fh:'):
        ("OWN_LOCK", "every caller holds pair_lock(path) (append, _sync_anchor's heal): the chain's "
                     "own <path>.rwlock, taken by all its writers (CL-393)"),
    ("adaptive_apex/runtime/order_event_log.py", "append", 'with open(self.path, "ab") as fh:'):
        ("OWN_LOCK", "inside `with pair_lock(self.path):` in the same function, which re-reads the "
                     "tail's seq under it"),
    ("tools/fold_pending/append_addendum.py", "<module>", 'with open(LEDGER, "ab") as fh:'):
        ("OWN_LOCK", "inside its own msvcrt lock on str(LEDGER) + '.lock', the sidecar append_line "
                     "and open_append take, so all three serialise on the ledger"),
    ("tools/fold_pending/append_note.py", "<module>", 'with open(LEDGER, "ab") as fh:'):
        ("OWN_LOCK", "inside its own msvcrt lock on str(LEDGER) + '.lock', the sidecar append_line "
                     "and open_append take"),
    # ---- NO_WRITE: opened to hold an OS lock or to fsync; no row is written
    ("adaptive_apex/governance/fault_intake.py", "door_lock", 'with open(path, "a+b") as lk:'):
        ("NO_WRITE", "the door's lock handle (DOOR_LOCK); _lock(lk) on it, nothing written"),
    ("adaptive_apex/governance/close_queue.py", "waiter_alive", 'fh = open(p, "a+b")'):
        ("NO_WRITE", "probes the waiter lock (WAITER_LOCK_REL) with _lock; nothing written"),
    ("tools/close_queue.py", "_try_runner_lock", 'fh = open(p, "a+b")'):
        ("NO_WRITE", "the runner lock handle (RUNNER_LOCK_REL); nothing written"),
    ("tools/close_queue.py", "cmd_wait", 'fh = open(lp, "a+b")'):
        ("NO_WRITE", "the waiter lock handle (WAITER_LOCK_REL); nothing written"),
    ("adaptive_apex/research/loop_record.py", "event", 'with path.open("ab") as fh:'):
        ("NO_WRITE", "opened only to os.fsync after the row went through append_line"),
    # ---- SINK: a child process's output file, one per run
    ("adaptive_apex/health/plant_weekly.py", "launch_harness",
     'log = open(os.path.join(log_dir or plants, f"run_{seed}.log"), "a", encoding="utf-8")'):
        ("SINK", "stdout of the detached plant run for this seed: run_<seed>.log"),
    ("adaptive_apex/health/release_promotion.py", "start_daily_attempt", 'fh = open(log, "a", encoding="utf-8")'):
        ("SINK", "stdout of the day's promotion run: promotion_runs/<day>.log"),
    # F257 / CL-946 (session A9, 2026-12-05): the nightly's detached batched-close shadow run, the same shape
    ("scripts/run_health_watcher.py", "main", '_bfh = open(_blog, "a", encoding="utf-8")'):
        ("SINK", "stdout of the detached batched-close shadow run, launched by the watcher (section 41): batch_close_runs/<day>.log"),
    ("adaptive_apex/health/ruled_behaviour.py", "start_due_rerun", 'fh = open(log, "a", encoding="utf-8")'):
        ("SINK", "stdout of the night's detached ruled-behaviour renewal (F256 / CL-944): "
                 "data/health/ruled_behaviour/rerun.log, a log (L); its record goes through append_line"),
    ("scripts/daemon_manager.py", "start", 'fh = open(logpath, "a", encoding="utf-8")'):
        ("SINK", "the started daemon's stdout/stderr; the child owns the handle"),
    ("tools/close_queue.py", "start", 'with open(out, "ab") as sink:'):
        ("SINK", "the close job's own output file: its child's stdout, or one line when no worktree "
                 "could be made, written by the runner that holds RUNNER_LOCK_REL"),
    # ---- OWED: held by another session's build claim
    ("adaptive_apex/health/false_alarms.py", "_append", 'with open(path, "a", encoding="utf-8") as fh:'): _OWED_A14,
    ("adaptive_apex/health/freeze_board.py", "write_board",
     'with open(os.path.join(health_root, HISTORY_BASENAME), "a", encoding="utf-8") as fh:'): _OWED_A14,
    ("adaptive_apex/health/freeze_board.py", "record_refusal",
     'with open(os.path.join(health_root, REFUSALS_BASENAME), "a", encoding="utf-8") as fh:'): _OWED_A14,
    (_LB, "main", 'with _store.open("a", encoding="utf-8") as fh:'): _OWED_A3,
    (_LB, "main", "with (STATE / _ccm.REGISTRATION_NEEDS_BASENAME).open("): _OWED_A3,
    (_LB, "main", 'with BATCH_CONTROL.open("a", encoding="utf-8") as fh:'): _OWED_A3,
    (_LB, "main", 'with FAILURES.open("a", encoding="utf-8") as fh:'): _OWED_A3,
    (_LB, "main", 'with (STATE / _bc.REJUDGE_BASENAME).open("a", encoding="utf-8") as fh:'): _OWED_A3,
    (_LB, "main", 'with _bl_store.open("a", encoding="utf-8") as fh:'): _OWED_A3,
    (_LB, "_relook_write", 'with (STATE / _crl.RELOOK_BASENAME).open("a", encoding="utf-8") as fh:'): _OWED_A3,
    (_LB, "run_cell_pipeline", 'with (STATE / _bcm.REJUDGE_BASENAME).open("a", encoding="utf-8") as fh:'): _OWED_A3,
    (_LB, "run_cell_pipeline", 'with FAILURES.open("a", encoding="utf-8") as fh:'): _OWED_A3,
    (_LB, "run_cell_pipeline", 'with PENDING.open("a", encoding="utf-8") as fh:'): _OWED_A3,
}


def _skipped(rel: str) -> bool:
    name = rel.rsplit("/", 1)[-1]
    return rel.startswith("scripts/") and name.startswith("mc_")


def _calls_at(tree) -> Dict[int, List[ast.Call]]:
    out: Dict[int, List[ast.Call]] = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            out.setdefault(n.lineno, []).append(n)
    return out


def _target_text(call: ast.Call) -> str:
    f = call.func
    if isinstance(f, ast.Attribute) and not _swc._is_builtin_open(f) and f.attr == "open" \
            and not (isinstance(f.value, ast.Name) and f.value.id in ("io", "os", "gzip")):
        return ast.unparse(f.value)               # Path(...).open("a")
    return ast.unparse(call.args[0]) if call.args else ""


def sites(source: str, rel: str = "<src>") -> List[dict]:
    """Every append site in one file: bare (classed LOCK, DECLARED or FINDING)
    and LOCKED (a call to `append_line` / `open_append`)."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return [{"file": rel, "line": 0, "fn": "<module>", "kind": FINDING,
                 "text": "unparseable", "shape": "unparseable"}]
    calls = _calls_at(tree)
    out = []
    for s in _swc.write_sites(source, rel):
        if s.kind not in (_swc.APPEND, _swc.MULTI_APPEND):
            continue
        target = ""
        for c in calls.get(s.line, ()):
            f = c.func
            if (f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")) == "open":
                target = _target_text(c)
                break
        row = {"file": rel, "line": s.line, "fn": s.fn, "shape": s.shape, "text": s.text}
        key = (rel, s.fn, s.text)
        if _LOCKNAME.search(target):
            row["kind"] = LOCK
        elif key in DECLARED_SITES:
            row["kind"] = DECLARED
            row["declared"] = DECLARED_SITES[key]
        else:
            row["kind"] = FINDING
        out.append(row)
    lines = source.splitlines()
    parent = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
        if name not in LOCKED_CALLS:
            continue
        fn = n
        while fn in parent and not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn = parent[fn]
        out.append({"file": rel, "line": n.lineno,
                    "fn": fn.name if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) else "<module>",
                    "shape": name, "kind": "LOCKED",
                    "text": lines[n.lineno - 1].strip() if 0 < n.lineno <= len(lines) else ""})
    return sorted(out, key=lambda r: r["line"])


def files(repo=REPO) -> Iterable[str]:
    repo = pathlib.Path(repo)
    for root in ROOTS:
        for p in sorted((repo / root).rglob("*.py")):
            rel = p.relative_to(repo).as_posix()
            if "__pycache__" in rel or _skipped(rel):
                continue
            yield rel


def census(repo=REPO, declared: Optional[Dict] = None) -> dict:
    """Every append site in the estate. `findings` are the bare ones neither a
    lock handle nor declared; `stale` the declarations matching no site (an
    OWED one excepted: paid, its site leaves); `bad_class` declarations whose
    class is not one of DECL_CLASSES."""
    global DECLARED_SITES
    saved = DECLARED_SITES
    if declared is not None:
        DECLARED_SITES = declared
    try:
        repo = pathlib.Path(repo)
        every: List[dict] = []
        for rel in files(repo):
            src = (repo / rel).read_text(encoding="utf-8", errors="replace")
            every.extend(sites(src, rel))
        matched = {(s["file"], s["fn"], s["text"]) for s in every if s["kind"] == DECLARED}
        stale = sorted(list(k) for k, v in DECLARED_SITES.items()
                       if k not in matched and v[0] != "OWED")
        bad_class = sorted(list(k) for k, v in DECLARED_SITES.items() if v[0] not in DECL_CLASSES)
    finally:
        DECLARED_SITES = saved
    return {"sites": every,
            "findings": [s for s in every if s["kind"] == FINDING],
            "locked": [s for s in every if s["kind"] == "LOCKED"],
            "stale": stale, "bad_class": bad_class}


if __name__ == "__main__":                    # pragma: no cover - a reader's view
    r = census()
    for s in r["findings"]:
        print(f"FINDING {s['file']}:{s['line']} {s['fn']} :: {s['text']}")
    print(f"{len(r['findings'])} findings, {len(r['locked'])} locked, "
          f"{sum(1 for s in r['sites'] if s['kind'] == DECLARED)} declared, "
          f"{sum(1 for s in r['sites'] if s['kind'] == LOCK)} lock handles, {len(r['stale'])} stale")
