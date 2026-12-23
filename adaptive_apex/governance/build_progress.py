"""F148 / CL-615 — the continuity spine's readers: the status cache and the
dead-holder detector (research/R-CL615-continuity-spine.md).

The RECORD is not here: it is the fix loop's one builder log
(`adaptive_apex/health/fix_loop.py`, `hand_event` / `hand_progress`), opened by
the board's hand. This module holds what reads it fast and what reads the
session registry:

* **the status cache** — one small JSON file per session under the governance
  data folder, written by the progress verb and the start hook, read by the
  status line. The status line must read a cache: the board and queue readers
  take 0.5 to 0.9 s (R-CLAUDE-CODE-FEATURES-2026-11-10 §10, leg X), and Claude
  Code re-runs a status line after every assistant message (debounced 300 ms,
  statusline docs, read 2026-11-10).
* **dead holders** — a claim whose holding session has no live entry in
  Claude Code's own session registry (`~/.claude/sessions/<pid>.json`). It
  REPORTS and frees nothing: a release of another session's claim is a
  separate act (R-CL615 Classification). The registry is UNDOCUMENTED and was
  measured on this machine (shell_law.declared_session's note, 2026-10-28;
  this build, 2026-11-10), so a reading it cannot make is UNREAD, never DEAD.

DETERMINISM: no clock is read here; callers pass `on`/`at`. Liveness is read
from the operating system by the caller's `alive_f`, injected, so tests plant it.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional

STATUS_REL = os.path.join("data", "governance", "status_cache")


def status_path(live, session: str) -> Path:
    safe = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in str(session))
    return Path(live) / STATUS_REL / f"{safe}.json"


def write_status(live, session: str, **fields) -> dict:
    """Merge `fields` into the session's cache, written whole through a
    temporary file and a replace, so a reader sees the old file or the new
    one, never a torn one. None values are kept out."""
    p = status_path(live, session)
    p.parent.mkdir(parents=True, exist_ok=True)
    cur = read_status(live, session) or {}
    cur.update({k: v for k, v in fields.items() if v is not None})
    cur["session"] = session
    from adaptive_apex.runtime.durable_replace import write_texts
    write_texts([(str(p), json.dumps(cur, sort_keys=True))])
    return cur


def read_status(live, session: str) -> Optional[dict]:
    try:
        with open(status_path(live, session), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------ dead holders

def registry_names(sessions_dir: str, alive_f: Callable[[dict], Optional[bool]]) -> Dict[str, str]:
    """{session name: "LIVE" | "UNREAD"} over the registry's entries. A name
    with ANY live entry is LIVE: a restart under the same name is a new pid,
    and the old entry may linger (R-CL615 pre-mortem 4). An entry whose
    liveness cannot be read makes its name UNREAD unless another is LIVE."""
    out: Dict[str, str] = {}
    try:
        names = os.listdir(sessions_dir)
    except OSError:
        return out
    for n in names:
        if not n.endswith(".json"):
            continue
        try:
            with open(os.path.join(sessions_dir, n), encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        name = d.get("name") if isinstance(d, dict) else None
        if not name:
            continue
        a = alive_f(d)
        if a:
            out[name] = "LIVE"
        elif a is None and out.get(name) != "LIVE":
            out[name] = "UNREAD"
    return out


def dead_holders(claims: Iterable[dict], registry: Dict[str, str], waiting=None) -> List[dict]:
    """Every HELD claim (`fold_claim`'s fold, one dict per claim with `session`,
    `cluster`, `units`; a dict or `fold_claims.Holding`) whose session the registry does not show LIVE.
    `state` is DEAD when the registry has no live entry for the name, UNREAD
    when it could not tell. Nothing is released.

    F247 / CL-1603: `waiting` (the fold's `waiting`, {(session, cluster): {"want": [...], ...}}) adds every
    WAITING claim read the same way, `role` WAITING and `units` the units it wants; until then a stopped waiter,
    which holds the queue behind it, was never read here. Each entry carries `role` (HELD or WAITING). This
    report releases nothing; `fold_claims.drop_gone` is the act, on the registry's creation-time reading."""
    def get(c, k):
        return c.get(k) if isinstance(c, dict) else getattr(c, k, None)
    out = []
    items = [(c, "HELD", get(c, "session"), get(c, "cluster"), get(c, "units")) for c in claims]
    items += [(w, "WAITING", k[0], k[1], w.get("want")) for k, w in (waiting or {}).items()]
    for c, role, s, cl, units in items:
        st = registry.get(s)
        if st == "LIVE":
            continue
        out.append({"session": s, "cluster": cl, "role": role,
                    "units": sorted(units or []),
                    "state": "UNREAD" if st == "UNREAD" else "DEAD"})
    return out


def pid_alive(entry: dict) -> Optional[bool]:
    """The operating system's word on a registry entry: True or False, None
    when it cannot be read. On Windows, `tasklist` by PID (never by image name,
    the estate's rule); a reused pid is not told apart here — the registry's
    `procStart` would need the process's start time, which tasklist does not
    print, so a reused pid reads LIVE (the conservative direction: a claim is
    left held, never freed wrongly)."""
    pid = entry.get("pid")
    if not isinstance(pid, int):
        return None
    import subprocess
    import sys
    try:
        if sys.platform == "win32":
            r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"],
                               capture_output=True, text=True, timeout=10)
            return f'"{pid}"' in r.stdout
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except (OSError, subprocess.SubprocessError):
        return None
