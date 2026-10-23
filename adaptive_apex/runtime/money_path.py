"""Where the money path's singletons live, and whether THIS code may send an
order — F105 `MONEY-PATH-ROOT-ANCHOR` (CL-369, CL-373, CL-374, CL-375).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The money path's singletons — the
account lock (`data/live/locks`), the kill switch (`data/kill_switch.json`),
the order journal (`data/live/order_events.jsonl`) and the live state
(`data/live_state.json`) — were named by RELATIVE paths, which Python resolves
against the process's current directory (`os.path.abspath` is *"equivalent to
calling normpath(join(os.getcwd(), path))"*, Python docs). The runners passed
those literals, so which lock a runner took and which switch it read was a
property of the shell it was started from. Measured 2026-10-22 (prod-18,
`research/SPLIT-breaktest.md` §5): a runner whose cwd saw a second `data/`
ACQUIRED the Kraken lock another runner held, and read `enabled: true` while a
stop had been written in the first root. It was safe only because a release's
`data/` is a junction onto the working copy's. And nothing told a COPY of the
estate from the estate: the probe loop arms on a data file (CL-374), every
copier carries `data/` whole (CL-375), and paper reads live's switch and holds
live's credentials with no lock (CL-373).

**WHAT THIS DOES — four things, one place.**
  1. `anchor_root()` — the live tree of the code THIS module belongs to,
     never the cwd: `live_root(root_of(__file__))`. In the working tree it is
     the tree; in a release it is the tree the stamp names (whose `data/` the
     junction reaches anyway); in an estate copy it is the copy.
  2. `paths(mode)` — every singleton as an ABSOLUTE path under that root, per
     MODE: `live` and `paper` have different switches, locks and state, so a
     paper stop never halts live and the reverse (CL-373).
  3. `live_root_verdict()` / `require_live_root()` — an order may be sent only
     by code whose anchor IS the live root registered for this MACHINE, in a
     file outside every tree (`REGISTRY`). A copy anchors to itself and is
     refused; so is a second clone, a hermetic release (its stamp names the
     copy), and a restored tree until it is registered again. The registry
     cannot travel with `data/`, a `git archive`, a clone or an estate copy,
     because it is in none of them (CL-369, CL-374, CL-375).
  4. `scrub_copy()` — what every estate copier calls last: the arm files and
     any `.env` are removed, and the lock-holder records, which describe a
     process that is not in the copy (CL-375).

**WHY A MACHINE REGISTRY AND NOT A MARKER IN THE TREE** (research
`research/R-F105-money-path-root-anchor.md` §3, simulated in
`scripts/mc_f105_money_path_root.py`). A marker inside the tree travels with
any whole-tree copy and must be judged by the path it names; a deliberately
marked second clone passes it. A registry outside the tree has ONE answer per
machine by construction: registering a second root replaces the first, so two
roots can never both be order-capable. FHS (B, standard) puts locks for
*"resources shared by multiple applications"* in one system location, not an
application's data — the venue account is such a resource.

**WHAT IT DOES NOT DO — stated.**
* It does not span machines: a second machine with the same API key is F23's
  venue-side account sync, as before (`runtime/account_sync.py`).
* It does not stop a person who registers a copy on purpose. Registering is a
  deliberate act with `by` and `on` recorded, and replacing a registered root
  is refused unless named.
* A validate-only send is NOT gated: it places nothing, and the weekly probe's
  preflight runs it in every root, copies included, by design.
* It reads no clock. `register_live_root` takes its date from the caller.
"""
from __future__ import annotations

import json
import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from adaptive_apex.governance import live_root as _LR

MODES = ("live", "paper")

#: The machine's registry of THE live root. Outside every tree, so no copy,
#: clone, archive or release carries it. Windows: the machine-wide program
#: data folder (FOLDERID_ProgramData, default `C:\ProgramData`), where Users
#: may create a folder (measured with icacls on this machine, 2026-10-23).
#: Elsewhere: the user's config folder. Tests pass `registry=` explicitly.
if os.name == "nt":                                    # pragma: no cover - platform branch
    REGISTRY = Path(os.environ.get("ProgramData") or r"C:\ProgramData") / "AMOS" / "live_root.json"
else:                                                  # pragma: no cover - platform branch
    REGISTRY = Path.home() / ".config" / "amos" / "live_root.json"

#: The files that ARM an order: their presence turns a loop into an order
#: sender. Never copied into another root (`scrub_copy`).
ARM_FILES = ("data/governance/probe_authorisation.json",)
#: The paper mode's kill-switch scope. A scoped switch: a missing file reads
#: never fired (`KillSwitch.check`), and it is never the live GLOBAL file.
PAPER_SCOPE = "PAPER"


class NotLiveRoot(RuntimeError):
    """This code's root is not the machine's registered live root. Nothing
    was sent."""


@dataclass(frozen=True)
class MoneyPaths:
    mode: str
    root: Path
    kill_switch: Path
    lock_dir: Path
    state: Path
    journal: Optional[Path]
    arm: Path


def anchor_root(start=None) -> Path:
    """The live tree of the code at `start` (default: this module). Never the
    process's current directory."""
    return Path(os.path.abspath(str(_LR.live_root(_LR.root_of(start or __file__)))))


def paths(mode: str = "live", root=None) -> MoneyPaths:
    """Every money-path singleton for `mode`, absolute under `root` (default
    `anchor_root()`)."""
    if mode not in MODES:
        raise ValueError(f"mode {mode!r} is not one of {MODES}")
    r = Path(os.path.abspath(str(root))) if root is not None else anchor_root()
    data = r / "data"
    if mode == "live":
        return MoneyPaths(mode, r, data / "kill_switch.json", data / "live" / "locks",
                          data / "live_state.json", data / "live" / "order_events.jsonl",
                          r / ARM_FILES[0])
    # Paper's locks live in their OWN folder: the alert rule pages P0 while
    # any lock in `data/live/locks` is held (R-CL251-1, "while a live order
    # runner holds the account lock"), and a paper runner is not one.
    return MoneyPaths(mode, r, data / f"kill_switch_{PAPER_SCOPE}.json", data / "paper" / "locks",
                      data / "paper_live_state.json", None, r / ARM_FILES[0])


def paper_account(account: Optional[str] = None) -> str:
    """Paper's account-lock label: the venue's own label plus `paper`, so a
    paper runner never contends with live's key and two paper runners on one
    root refuse each other (`paper_live_state.json` has one writer)."""
    return f"paper-{account}" if account else "paper"


# ------------------------------------------------------------- the registry
def read_registry(registry=None) -> dict:
    """{"ok": bool, "live_root"?, "reason"?, ...}. Never raises."""
    p = Path(registry) if registry is not None else REGISTRY
    try:
        text = p.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return {"ok": False, "reason": f"no live root is registered on this machine ({p})"}
    except OSError as exc:
        return {"ok": False, "reason": f"the live-root registry {p} is unreadable ({type(exc).__name__})"}
    try:
        d = json.loads(text)
    except ValueError:
        return {"ok": False, "reason": f"the live-root registry {p} is not JSON"}
    if not isinstance(d, dict) or not isinstance(d.get("live_root"), str) or not d["live_root"]:
        return {"ok": False, "reason": f"the live-root registry {p} names no live_root"}
    return {"ok": True, **d}


def _same_dir(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(str(a), str(b))
    except OSError:
        return False


def live_root_verdict(root=None, registry=None) -> dict:
    """May code anchored at `root` (default: this code) send an order?
    {"ok", "anchor", "registered", "reason"}. Pure apart from reading the
    registry and asking whether two folders are one."""
    try:
        anchor = Path(os.path.abspath(str(root))) if root is not None else anchor_root()
    except (LookupError, ValueError) as exc:
        return {"ok": False, "anchor": None, "registered": None,
                "reason": f"this code has no live root ({exc}); it never sends an order"}
    reg = read_registry(registry)
    if not reg["ok"]:
        return {"ok": False, "anchor": str(anchor), "registered": None,
                "reason": reg["reason"] + "; an order runner refuses until the live tree is "
                          "registered (py -3.14 tools/money_path.py register)"}
    registered = Path(reg["live_root"])
    if not _same_dir(anchor, registered):
        return {"ok": False, "anchor": str(anchor), "registered": str(registered),
                "reason": (f"this code's live root {anchor} is not the machine's registered "
                           f"live root {registered}: a copy or a second root never sends an "
                           "order (F105)")}
    return {"ok": True, "anchor": str(anchor), "registered": str(registered),
            "reason": f"anchored at the registered live root {registered}"}


def require_live_root(entry_point: str, root=None, registry=None) -> dict:
    """Raise NotLiveRoot unless `live_root_verdict` is ok. Called FIRST by
    every order-sending entry point, before the lock and the adapter."""
    v = live_root_verdict(root, registry)
    if not v["ok"]:
        raise NotLiveRoot(f"{entry_point}: {v['reason']}")
    return v


def register_live_root(root, *, by: str, on: str, registry=None, replace: bool = False,
                       why: str = "") -> dict:
    """Name `root` as this machine's live root. It must be a git working tree
    (a release names its live root in its stamp and is never registered
    itself). A different registered root is replaced only with `replace` and
    a `why`."""
    r = Path(os.path.abspath(str(root)))
    if _LR.is_release(r):
        raise ValueError(f"{r} is a release; register the live tree its stamp names")
    if not (r / ".git").is_dir():
        raise ValueError(f"{r} is not a git working tree with its own .git folder")
    if not by or not on:
        raise ValueError("a registration names who (by) and when (on)")
    p = Path(registry) if registry is not None else REGISTRY
    cur = read_registry(p)
    if cur["ok"] and not _same_dir(Path(cur["live_root"]), r):
        if not (replace and why):
            raise ValueError(f"{p} already names {cur['live_root']}; replacing it needs "
                             "replace=True and a why")
    rec = {"live_root": str(r), "by": by, "on": on, "machine": platform.node()}
    if cur["ok"] and replace and why:
        rec["replaces"] = cur["live_root"]
        rec["why"] = why
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1, sort_keys=True)
    from adaptive_apex.runtime import durable_replace as _DR
    _DR.replace(str(tmp), str(p))
    return rec


# ------------------------------------------------------------- the scrub
def scrub_copy(copy_root) -> list:
    """Make an estate COPY unable to inherit authority: remove the arm files,
    every `.env*` at its root, and the lock-holder records (they describe a
    process that is not in the copy). Returns the repo-relative paths removed.
    The kill switch is KEPT: the copy's observers grade it, and the copy
    cannot send an order whatever it reads (`require_live_root`)."""
    c = Path(os.path.abspath(str(copy_root)))
    removed = []
    for rel in ARM_FILES:
        f = c / rel
        if f.is_file():
            f.unlink()
            removed.append(rel)
    for f in sorted(c.glob(".env*")):
        if f.is_file():
            f.unlink()
            removed.append(f.name)
    locks = c / "data" / "live" / "locks"
    if locks.is_dir():
        for f in sorted(locks.glob("live-*.holder.json")):
            f.unlink()
            removed.append(f.relative_to(c).as_posix())
    return removed
