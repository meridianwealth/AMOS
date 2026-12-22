"""One nonce sequence per Kraken API key, across every process on the machine
(F28 / CL-1109, audit V-106).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Three code paths sign Kraken private
calls with the one key in `KRAKEN_API_KEY`: the live adapter
(`execution/live_kraken_adapter.py`, through `venue_errors.NonceSource`, a
counter that is strictly increasing inside ONE process), the fill capture
(`connectors/venue_telemetry.fetch_kraken_fills`, `int(time.time() * 1000)`)
and the fee measure (`execution/venue_fee_measure.kraken_trade_volume`, the
same clock read). Kraken refuses a nonce that is not greater than the last one
it RECEIVED for the key (research `research/R-CL1109-one-nonce-per-key.md`).
Nothing orders the three across processes: the adapter's counter can run
ahead of the clock, a clock-based nonce issued later can sit below it, and two
requests issued in order can arrive out of order. What the system does today
in the mechanism's absence: whichever process loses the race is refused
`EAPI:Invalid nonce`, an order send included. Measured latent, not yet seen
(0 nonce errors in 1,315 Kraken capture runs, the row's measurement), because
no live strategy order has run beside the hourly capture.

**WHAT THIS DOES.** `KeyTurn(api_key).turn()` is a context manager that:
  1. takes an exclusive OS lock on a sidecar file for THIS key (the estate's
     own primitive, as `governance/locked_append.py` and
     `runtime/account_lock.py`: `msvcrt.locking` / `fcntl.flock`);
  2. reads the key's last issued nonce from a state file beside it, and issues
     `max(last + 1, clock_ms, this process's last + 1)`;
  3. writes the new last nonce whole (`runtime/durable_replace.write_text`)
     BEFORE yielding it, so a crash after the send cannot re-issue it;
  4. yields the nonce and KEEPS the lock while the caller signs and sends, and
     releases it when the caller's block exits, answer received or not.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** Holding the turn across the
send makes ARRIVAL order equal ISSUE order for every caller that takes it, so
not only are nonces unique and increasing, no later nonce can overtake an
earlier one on the wire. The state is keyed by a digest of the key, never the
key (S11), so a second key on the machine gets its own sequence and its own
lock and does not queue behind the first. A turn that cannot be had within
`ACQUIRE_TIMEOUT_S` raises `KeyTurnBusy` and the request is never signed, so
the caller knows for certain nothing was sent.

**WHERE THE STATE LIVES, AND WHY NOT UNDER `data/`.** The key belongs to the
machine, not to a code tree: the capture runs from the current release, a
probe may run from the main tree, a session from its worktree, and all three
sign with the same key. A path anchored to a tree (or to the working
directory) would give each tree its own lock, which is the defect again. So
the default is one per-user directory, `~/.amos/key_turn`, overridable by the
environment variable `AMOS_KEY_TURN_DIR` and by the `lock_dir` argument.

**WHAT IT DOES NOT DO, stated.**
  * It does not order a process that does not take the turn (a REPL, a new
    script, another machine, the venue's own website). A caller that injects
    its own `nonce` (the tests do) bypasses it by design.
  * It does not span machines or user profiles. Kraken's own remedy for
    separate bots is separate keys (the research note); that is an operator
    act on the account and is not taken here.
  * A HUNG holder blocks the key's other callers until its own transport
    timeout (at most 20 s in the three callers today); `ACQUIRE_TIMEOUT_S`
    is chosen above that so a waiter outlasts one hung request.
  * A request whose answer was lost (timeout) may still arrive later; if a
    newer nonce has arrived first the venue refuses the stale one. That is
    the safe direction for an order: refused, never doubled.

**DETERMINISM.** The clock is read here, at the I/O boundary, to seed the
nonce: transport, never a decision input (the same rule `NonceSource` and
`fetch_kraken_fills` state). It is injectable.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import threading
import time
from typing import Callable, Iterator, Optional

from adaptive_apex.runtime import durable_replace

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


ENV_DIR = "AMOS_KEY_TURN_DIR"
#: The code a refused turn carries on a `VenueError` (no venue code exists).
KEY_TURN_BUSY = "KEYTURN:Busy"
#: Chosen a priori: above the longest per-request transport timeout among the
#: three callers (20 s, `venue_telemetry._kraken_post` and
#: `venue_fee_measure.kraken_trade_volume`), so a waiter outlasts one hung
#: holder; below the hour between captures. Not a decision input.
ACQUIRE_TIMEOUT_S = 30.0
POLL_S = 0.01


class KeyTurnBusy(TimeoutError):
    """The key's turn was not had in time. Nothing was signed or sent."""


def default_dir() -> str:
    """`AMOS_KEY_TURN_DIR`, else `~/.amos/key_turn`. Under pytest with no
    override, a directory private to the test process, so a test that drives
    an adapter with a made-up key never writes the machine's real turn
    directory (measured 2026-12-22: the adapter tests did, for the key "k")."""
    env = os.environ.get(ENV_DIR)
    if env:
        return env
    if os.environ.get("PYTEST_CURRENT_TEST"):
        import tempfile
        return os.path.join(tempfile.gettempdir(), f"amos-key-turn-test-{os.getpid()}")
    return os.path.join(os.path.expanduser("~"), ".amos", "key_turn")


def key_digest(api_key: str) -> str:
    """The key's identity on disk: a digest, never the key (S11)."""
    if not api_key:
        raise ValueError("a key turn needs an API key")
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16]


#: Per-process: one thread at a time per key, ahead of the OS lock (a Windows
#: byte lock is per-handle, so two threads of one process would otherwise
#: both pass it through two handles).
_THREAD_LOCKS: dict = {}
_THREAD_LOCKS_GUARD = threading.Lock()
_PROCESS_LAST: dict = {}


def _thread_lock(path: str) -> threading.Lock:
    with _THREAD_LOCKS_GUARD:
        lk = _THREAD_LOCKS.get(path)
        if lk is None:
            lk = _THREAD_LOCKS[path] = threading.Lock()
        return lk


class KeyTurn:
    """The one nonce sequence of one API key, on this machine."""

    def __init__(self, api_key: str, *, venue: str = "kraken",
                 lock_dir: Optional[str] = None,
                 clock: Callable[[], float] = time.time,
                 timeout: float = ACQUIRE_TIMEOUT_S, poll: float = POLL_S):
        self.digest = key_digest(api_key)
        self.lock_dir = lock_dir or default_dir()
        base = os.path.join(self.lock_dir, f"{venue}-{self.digest}")
        self.lock_path = base + ".lock"
        self.state_path = base + ".nonce.json"
        self._clock = clock
        self._timeout = timeout
        self._poll = poll

    def last(self) -> int:
        """The last nonce issued for this key, 0 when none is recorded."""
        try:
            with open(self.state_path, "r", encoding="utf-8") as fh:
                return int(json.load(fh).get("last", 0))
        except FileNotFoundError:
            return 0

    @contextlib.contextmanager
    def turn(self) -> Iterator[int]:
        """Yield the next nonce, holding the key until the block exits."""
        os.makedirs(self.lock_dir, exist_ok=True)
        deadline = time.monotonic() + self._timeout
        tl = _thread_lock(self.lock_path)
        if not tl.acquire(timeout=self._timeout):
            raise KeyTurnBusy(f"key {self.digest}: no turn within {self._timeout}s "
                              "(this process); nothing was sent")
        try:
            with open(self.lock_path, "a+b") as lk:
                while True:
                    try:
                        _lock(lk)
                        break
                    except OSError:
                        if time.monotonic() > deadline:
                            raise KeyTurnBusy(
                                f"key {self.digest}: no turn within {self._timeout}s "
                                "(another process holds it); nothing was sent")
                        time.sleep(self._poll)
                try:
                    n = max(self.last() + 1, int(self._clock() * 1000),
                            _PROCESS_LAST.get(self.state_path, 0) + 1)
                    durable_replace.write_text(
                        self.state_path, json.dumps({"last": n}) + "\n")
                    _PROCESS_LAST[self.state_path] = n
                    yield n
                finally:
                    _unlock(lk)
        finally:
            tl.release()


def turn_for(api_key: str, **kw) -> KeyTurn:
    return KeyTurn(api_key, **kw)
