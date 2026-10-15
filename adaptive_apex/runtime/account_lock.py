"""One live runner per venue account — held by the OS for the life of the
process, released by the OS when the process dies.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `L23 CR-LIVE-PATH-RESIDUE` / fault
CL-122, logged by F23's triangle (addendum 615). Nothing stopped two live
runners trading one account. Measured 2026-10-07: TWO entry points build an
order-sending `LiveBot` on the configured broker — `adaptive_apex/run_live_loop.py`
(the row names it) and `adaptive_apex/run_live_bot.py` (the row does not; it
passes no `validate_only` and gates only on `live.enabled`). Two of them, or
one of each, start with their own order book, token registry and lifecycle
against the same venue account; each reads the other's orders as foreign, and
both can enter — a double send by construction, which F23's quarantine then
answers by blocking BOTH.

**WHAT THIS DOES.** `AccountLock(venue)` takes an exclusive OS lock on one
byte of a sidecar file, `data/live/locks/live-<key>.lock` (Windows
`msvcrt.locking`; POSIX `fcntl.flock` — the estate's own primitive,
`adaptive_apex/governance/locked_append.py`), and HOLDS it until `release()`
or process death. A second runner that cannot take it within
`ACQUIRE_TIMEOUT_S` raises `AccountLockHeld` naming the holder. The holder's
pid, entry point and start stamp are written to a SEPARATE file beside it
(`.holder.json`), because a Windows byte lock is mandatory — "denies all
other processes both read and write access to the specified region" — so
the holder could not be read from the locked bytes.

**WHY A LOCK AND NOT A PID FILE** (research `research/R-F28-live-path-residue.md`):
* the OS removes the lock when the holder terminates, crash included —
  POSIX (A, The Open Group, `fcntl`): locks "shall be removed when ... the
  process holding that file descriptor terminates"; Microsoft (B, vendor
  documentation, `LockFileEx`): "the locks are unlocked by the operating
  system". A pid file outlives a crash and must be judged stale, which
  daemon(7) (B, systemd project) says "must be implemented in race-free
  fashion" — the race this avoids rather than implements.
* Microsoft adds that the release time "depends upon available system
  resources". MEASURED on this machine (grade E, pre-registered in the note,
  40 trials): after a force-kill the lock was takeable in median 0.306 s,
  max 0.380 s, `taskkill`'s own start-up included; after a clean exit, median
  0.004 s. ACQUIRE_TIMEOUT_S = 5.0 is chosen a priori as more than ten times
  that maximum, so a runner restarted straight after a crash is not refused
  by its own predecessor's lag.

**THE KEY IS THE VENUE, NOT THE API KEY.** Kraken (B, venue support) advises
"a different key for each ... trading bot", so a lock keyed on the API key
would let two keys on one account pass — the very case. The estate runs one
account per venue; keying on the venue over-excludes only a second ACCOUNT
at the same venue, which is refused by name and can be separated with an
explicit `account` label. Over-exclusion fails closed; under-exclusion is
the defect.

**WHAT IT DOES NOT DO — stated, each with what covers it instead.**
* It does not stop a process that never asks for it (a REPL, a new script).
  `tests/test_f28_live_path_residue.py` pins that every module building an
  order-sending `LiveBot` from `build_live_adapter` takes this lock, so a new
  entry point that forgets fails the suite.
* It does not span machines, user profiles, or network/synced folders, and
  cannot see a second API key used elsewhere. The venue-side backstop is F23's
  account sync (`adaptive_apex/runtime/account_sync.py`): an order the book
  does not own is foreign and quarantines entries.
* A HUNG holder keeps the lock while doing nothing. That is the kill switch's
  and the operator's, not this module's: a lease would let a paused holder
  wake and trade after its lease passed (Kleppmann 2016, C, practitioner
  blog — read, and shaping nothing here).

POSIX note: `flock`, not `fcntl` record locks — the latter are dropped when
the process closes ANY descriptor on the file (Linux man-pages, B). Python
opens files non-inheritable (PEP 446), so a child process never carries the
lock past its parent.

Determinism: the bounded wait reads a monotonic clock — orchestration, as in
`locked_append`; nothing here sits in a decision path. The holder's start
stamp is passed in by the caller.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

if os.name == "nt":                      # pragma: no cover - platform branch
    import msvcrt

    def _lock(fh):
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)

    def _unlock(fh):
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
else:                                    # pragma: no cover - platform branch
    import fcntl

    def _lock(fh):
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(fh):
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


DEFAULT_DIR = os.path.join("data", "live", "locks")
#: Chosen a priori: > 10x the measured worst release after a force-kill
#: (0.380 s, 40 trials, this machine, 2026-10-07; see the module docstring).
ACQUIRE_TIMEOUT_S = 5.0
POLL_S = 0.05


class AccountLockHeld(RuntimeError):
    """Another live runner holds this venue account. Nothing was started."""


def account_key(venue: str, account: str | None = None) -> str:
    """The lock's identity: the venue, plus an explicit account label when a
    second account at one venue is deliberately run. Never derived from a
    credential."""
    raw = venue if not account else f"{venue}-{account}"
    key = re.sub(r"[^A-Za-z0-9_.-]", "_", raw.strip().lower())
    if not key or key.strip("._-") == "":
        raise ValueError(f"no venue to lock: {venue!r}")
    return key


class AccountLock:
    """Exclusive, process-lifetime claim on one venue account.

    ``acquire(started)`` takes it or raises AccountLockHeld; ``release()``
    gives it back. A context manager too. Re-acquiring in the process that
    holds it is refused rather than silently nested."""

    def __init__(self, venue: str, account: str | None = None, *,
                 lock_dir: str = DEFAULT_DIR,
                 timeout: float = ACQUIRE_TIMEOUT_S, poll: float = POLL_S):
        self.key = account_key(venue, account)
        self.lock_dir = lock_dir
        self.lock_path = os.path.join(lock_dir, f"live-{self.key}.lock")
        self.holder_path = os.path.join(lock_dir, f"live-{self.key}.holder.json")
        self.timeout = float(timeout)
        self.poll = float(poll)
        self._fh = None

    @property
    def held(self) -> bool:
        return self._fh is not None

    def holder(self) -> dict | None:
        """The holder record beside the lock — diagnostic only, never the
        guard. None when absent or unreadable."""
        try:
            with open(self.holder_path, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return None

    def acquire(self, started: str, entry_point: str | None = None) -> dict:
        if self._fh is not None:
            raise RuntimeError(f"{self.lock_path} is already held by this process")
        os.makedirs(self.lock_dir, exist_ok=True)
        fh = open(self.lock_path, "a+b")
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                _lock(fh)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    fh.close()
                    h = self.holder()
                    raise AccountLockHeld(
                        f"venue account {self.key!r} is held by another live "
                        f"runner ({_describe(h)}); refusing to start a second "
                        "book on one account (CL-122)") from None
                time.sleep(self.poll)
        self._fh = fh
        record = {"pid": os.getpid(), "key": self.key,
                  "entry_point": entry_point or os.path.basename(sys.argv[0] or "?"),
                  "started": started}
        tmp = self.holder_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as out:
            json.dump(record, out, sort_keys=True)
        os.replace(tmp, self.holder_path)
        return record

    def release(self) -> None:
        if self._fh is None:
            return
        try:
            # holder record first, lock second: a successor writes its own
            # record only after it holds the lock, so it is never removed.
            try:
                os.remove(self.holder_path)
            except OSError:
                pass
            _unlock(self._fh)
        finally:
            self._fh.close()
            self._fh = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.release()
        return False


def holders_elsewhere(lock_dir: str = DEFAULT_DIR) -> list:
    """The account keys whose lock is held RIGHT NOW — a read-only question
    for observers (F73: R-CL251-1, ratified with this wording in addendum
    715, pages at P0 only "while a live order runner holds the account
    lock").

    Probes each `live-*.lock` in `lock_dir` without waiting: a lock that
    cannot be taken is held. One that CAN be taken is released at once, so a
    runner starting in that instant waits at most one `POLL_S` inside its own
    bounded `acquire` (ACQUIRE_TIMEOUT_S is 100x that). It never creates a
    lock file and never writes a holder record. A Windows byte lock is per
    handle, so a lock held by THIS process also reads held — the alerts loop,
    the caller, never holds one."""
    try:
        names = sorted(n for n in os.listdir(lock_dir)
                       if n.startswith("live-") and n.endswith(".lock"))
    except OSError:
        return []
    held = []
    for name in names:
        try:
            fh = open(os.path.join(lock_dir, name), "r+b")
        except OSError:
            continue
        try:
            try:
                _lock(fh)
            except OSError:
                held.append(name[len("live-"):-len(".lock")])
            else:
                _unlock(fh)
        finally:
            fh.close()
    return held


def _describe(h: dict | None) -> str:
    if not h:
        return "holder record absent"
    return (f"pid {h.get('pid')}, {h.get('entry_point')}, "
            f"started {h.get('started')}")
