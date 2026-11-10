"""A gate's GREEN on record, read instead of run again (F139 / CL-554).

THE GAP. A close runs every selected gate on the head commit and again on the
base commit, each in its own export over its own estate copy. A close that
restarts runs all of it again, on commits that cannot change: a restart costs
the whole wait (research/R-SUITE-TIME-modular-tests-one-runner.md §3 gap 3).

THE KEY. (gate, commit, the gate file's digest at that commit, the run date if
the gate takes one, the interpreter). The commit alone would read a stale
verdict for a gate edited since (the note's B4), so the digest is in the key;
line endings are normalised, because an export carries CRLF and git LF. A gate
whose flags take a date is a function of that date, and the date is in the key.

WHAT IS NEVER READ FROM THE RECORD, each found by break-testing the note's
proposal:
  * a verdict other than GREEN. A cached RED at the base would EXCUSE a head
    RED as "red before this fold" (`read_fold_gates`), and the state it was red
    on may have cleared since. A cached GREEN can only send a head RED on to the
    per-commit attribution, which runs the gates for real: the safe direction.
    A TIMEOUT says only how loaded the machine was.
  * a gate that declares live state (`scripts/gate_state_manifest.json`): its
    verdict is a function of files outside the commit, so the key would lie.
  * a verdict older than its bound. Gates read a committed vault copy made when
    they ran, which the key does not hold. The base is bounded loosely, because
    a stale GREEN there can only cause a real rerun; the head is bounded tightly,
    because a stale GREEN there would be believed.

~~**LIMIT.** Only the close writes and reads this record. The nightly promotion
and the release gate run the same gates and neither feeds it yet, so the first
close on a commit still pays (the release tools are outside this build's claim).~~
*(struck 2026-11-09, F140 / CL-592: `release_gates.gate_release`, which the nightly
promotion and the release build both call, and the close's attribution now write
here; they never READ it, so a promotion stays a run on its own commit's bytes.)*

F140 / CL-592 (2026-11-09). THE CLOSURE KEY, beside the commit key above: a row
carries `closure_digest` (`gate_closure.closure_digest`: the git blob ids of the
gate, its wide import-and-string closure and the global inputs), and a GREEN is
read on ANY commit whose digest is equal, because then every file the reader can
see the gate load is byte-identical. A gate whose text reads the clock or names a
live store carries the RUN DATE in its key (R-CL592-1). Replayed on the record:
48.1 of 139.4 gate-hours, no recorded RED hidden; keying on the gate's own digest
alone would have hidden 57 (artifacts/close_speed_replay_2026-11-09). Rows from
before carry no digest and keep the commit key.
A FAILING BASE is read too (R-CL592-2), and only this one: a RED written by a
base side on the SAME base commit and the same closure key, within the base
bound. The base commit's bytes cannot change, so it re-runs what cannot move
except by flake; a TIMEOUT or ERROR is never read (load, not code).
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

RECORD_REL = "data/governance/gate_verdicts.jsonl"
#: Chosen a priori. The head's bound covers a close re-run after a restart; the
#: base's covers closes that share a base over about two weeks, and a stale
#: GREEN there is checked by attribution before it can pass anything wrongly.
MAX_AGE_DAYS = {"head": 2, "base": 14}
#: F140 / CL-604: whether a GREEN may be read on a later day than it was earned. True is the design approved under
#: R-SUITE-TIME section 4 (cross-day reuse inside MAX_AGE_DAYS), pinned by the CL-554 gate's I6. Replayed on the
#: record 2026-11-10 through this module's own lookup (`scripts/mc_cl604_cl606_reuse.py`): 7 hidden reds in 493
#: reuses with True, 2 in 390 with False, at 2.5% more runs. Flipping it re-opens that approved design, so it is
#: Hussain's to rule; False is the one word that applies it.
CROSS_DAY_REUSE = True
GREEN = "GREEN"


def record_path(live=None) -> Path:
    from adaptive_apex.governance import git_env
    return Path(live if live is not None else git_env.live_repo()) / RECORD_REL


def digest(blob: bytes) -> str:
    return hashlib.sha256(blob.replace(b"\r\n", b"\n")).hexdigest()


def python_id() -> str:
    return ".".join(str(x) for x in sys.version_info[:3])


def read(path=None) -> List[dict]:
    p = Path(path) if path is not None else record_path()
    if not p.is_file():
        return []
    out = []
    with p.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict) and r.get("gate"):
                out.append(r)
    return out


def write(rows: Iterable[dict], path=None) -> bool:
    """Append rows. Never raises: a record must not break the close it serves."""
    try:
        from adaptive_apex.governance import locked_append
        p = Path(path) if path is not None else record_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        for r in rows:
            locked_append.append_line(p, json.dumps(r, sort_keys=True))
        return True
    except Exception:                                   # noqa: BLE001
        return False


def key_of(gate: str, commit: str, blob: bytes, date_flags, on: str,
           python: Optional[str] = None) -> Tuple[str, str, str, Optional[str], str]:
    return (gate, commit, digest(blob), on if date_flags else None, python or python_id())


def _row_key(r: dict) -> tuple:
    return (r.get("gate"), r.get("commit"), r.get("gate_digest"), r.get("date"), r.get("python"))


def _age_days(earlier: str, on: str) -> Optional[int]:
    try:
        return (_dt.date.fromisoformat(on) - _dt.date.fromisoformat(earlier)).days
    except (TypeError, ValueError):
        return None


def find(rows: Iterable[dict], key: tuple, on: str, side: str) -> Optional[dict]:
    """The newest usable record for `key`, or None. Records newest last; a newer
    non-GREEN on the same key cancels an older GREEN."""
    limit = MAX_AGE_DAYS[side]
    newest = None
    for r in rows:
        if _row_key(r) == key:
            newest = r
    if newest is None or newest.get("verdict") != GREEN:
        return None
    age = _age_days(newest.get("on"), on)
    if age is None or age < 0 or age > limit:
        return None
    return newest


#: R-CL592-2: the one failing verdict read from the record, and only for a base side
FAILING_BASE_READ = frozenset({"RED"})


def find_closure(rows: Iterable[dict], gate: str, digest: str, date: Optional[str], on: str, side: str,
                 commit: str, python: Optional[str] = None) -> Optional[dict]:
    """CL-592: the newest usable record for `gate` under closure key (digest, date, python) on ANY commit, or
    None. The newest matching row decides, so a later failure on the same bytes cancels an earlier GREEN. A
    failing row is usable only by a base side, on the same commit, written by a base side (R-CL592-2)."""
    py = python or python_id()
    newest = None
    for r in rows:
        if (r.get("gate") == gate and r.get("closure_digest") == digest and r.get("date") == date
                and r.get("python") == py):
            newest = r
    if newest is None:
        return None
    age = _age_days(newest.get("on"), on)
    if age is None or age < 0 or age > MAX_AGE_DAYS[side]:
        return None
    v = newest.get("verdict")
    if v == GREEN:
        return newest
    if (v in FAILING_BASE_READ and side == "base" and newest.get("side") == "base"
            and str(newest.get("commit", "")) and str(commit).startswith(str(newest.get("commit")))):
        return newest
    return None


def _key_date(gate_key: Optional[dict], flags, on: str) -> Optional[str]:
    return on if (flags or (gate_key or {}).get("dated")) else None


def split(selection: dict, *, commit: str, on: str, side: str,
          read_blob: Callable[[str, str], Optional[bytes]],
          signal: Callable[[str], dict], declared: Iterable[str],
          rows: Iterable[dict], python: Optional[str] = None,
          keys: Optional[Dict[str, dict]] = None) -> Tuple[dict, Dict[str, dict]]:
    """(the selection still to run, {gate: its result read from the record}).

    Pure but for its seams. A gate this cannot key (absent at the commit) stays
    to be run, and the runner says what is wrong with it. `keys` is
    `gate_closure.keys_at` for `commit`: with a gate's digest the closure key is
    tried first, else (and for rows written before it) the commit key."""
    rows = list(rows)
    declared = set(declared)
    keys = keys or {}
    todo: Dict[str, list] = {}
    reused: Dict[str, dict] = {}
    for gate, why in selection["gates"].items():
        blob = None if gate in declared else read_blob(commit, gate)
        hit, how = None, None
        if blob is not None:
            flags = signal(blob.decode("utf-8", errors="replace")).get("date_flags") or ()
            k = keys.get(gate)
            if k and k.get("digest"):
                hit = find_closure(rows, gate, k["digest"], _key_date(k, flags, on), on, side, commit, python)
                how = "closure"
            if hit is None and not (k and k.get("dated")):
                hit, how = find(rows, key_of(gate, commit, blob, flags, on, python), on, side), "commit"
        if hit is not None and not CROSS_DAY_REUSE and hit.get("verdict") == GREEN and hit.get("on") != on:
            hit = None                  # CL-604, when ruled: no GREEN crosses a day
        if hit is None:
            todo[gate] = why
        else:
            v = hit.get("verdict")
            reused[gate] = {"verdict": v, "selected_for": why,
                            "reused": {"on": hit.get("on"), "side_was": hit.get("side"),
                                       "commit_was": hit.get("commit"), "key": how},
                            "seconds": 0, "rc": 0 if v == GREEN else None,
                            "tail": "read from the gate-verdict record"}
    return {**selection, "gates": todo}, reused


def rows_for(results: Dict[str, dict], *, commit: str, on: str, side: str,
             read_blob: Callable[[str, str], Optional[bytes]],
             signal: Callable[[str], dict], python: Optional[str] = None,
             keys: Optional[Dict[str, dict]] = None, source: Optional[str] = None) -> List[dict]:
    """One record per gate that really ran. A reused result is not re-recorded,
    so its age stays the age of the run that earned it. With `keys` a row also
    carries its closure key; `source` names the writer (close, promotion, attribution)."""
    keys = keys or {}
    out = []
    for gate, res in sorted(results.items()):
        if res.get("reused"):
            continue
        blob = read_blob(commit, gate)
        if blob is None:
            continue
        flags = signal(blob.decode("utf-8", errors="replace")).get("date_flags") or ()
        k = keys.get(gate) or {}
        g, c, d, dated, py = key_of(gate, commit, blob, flags, on, python)
        # F140 / CL-602: the row's date is key_of's own, widened only by the closure key's `dated`, so the date has
        # ONE owner on the write side as on the read side (`find`); with a second computation here the CL-554
        # gate's date plant (P4) could no longer fire
        row = {"gate": g, "commit": c, "gate_digest": d, "date": dated or (on if k.get("dated") else None), "python": py,
               "on": on, "side": side, "verdict": res.get("verdict"), "seconds": res.get("seconds")}
        if k.get("digest"):
            row["closure_digest"] = k["digest"]
        if source:
            row["source"] = source
        out.append(row)
    return out


@contextlib.contextmanager
def in_flight(gate: str, digest: Optional[str], date: Optional[str], directory=None):
    """CL-592 (c): one run at a time per closure key across sessions, so two closes on the same bytes do not
    both run the gate; the second waits, then reads the first's record. A key-less gate is not held. The lock
    is `gate_slots.gate_slot` with a cap of one, beside the live tree, freed by the OS if the holder dies."""
    if not digest:
        yield None
        return
    from adaptive_apex.governance import gate_slots as GS
    base = Path(directory) if directory is not None else GS.slot_dir() / "inflight"
    d = base / Path(gate).stem / hashlib.sha256(f"{digest}|{date}".encode()).hexdigest()[:16]
    with GS.gate_slot(d, cap=1, label=f"{gate} (same bytes in flight)") as slot:
        yield slot
