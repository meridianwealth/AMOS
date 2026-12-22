r"""WHO IS ACTING — a session's declared name read against the Claude Code
process that actually runs the act. F119 / CL-643, ARCH-06 §28.F(i)-(iii)
(v1.7, ledger addendum 932), enforcing addendum 1004's explicit names.

THE GAP, NAMED BEFORE THE BUILD (R3). `shell_law.declared_session` took a
session's name from Claude Code's own session registry
(`~/.claude/sessions/<pid>.json`) whatever the registry said about where the
name came from. A session started without `-n` gets a GENERATED name
(`nameSource` "derived": the project folder plus two characters, measured on
this machine), and on 2026-11-11 a fresh session's generated name was a board
name holding open hands: the start hook printed that session another
session's binding and hands, and nothing on the commit or claim route could
tell the two apart, because the routes read only the `--session` the model
typed. Two windows running under one name were equally invisible.

THE MECHANISM.
  * A name is DECLARED when someone set it: the hook input's
    `session_title`, a registry entry whose `nameSource` is "user" (`-n`,
    `/rename`), or `AMOS_SESSION`. A name the registry records as GENERATED
    (any other recorded source; measured "derived") binds nothing, and the
    reading keeps it so it can be NAMED (`declared`).
  * A route act is OBSERVED: the act's own process ancestry is walked to the
    nearest live registry entry, the Claude Code session that runs it
    (`observed`). Liveness is the pid AND its creation time, which the
    registry records as `procStart` (a Windows FILETIME, measured equal to
    the process's own creation time), so a reused pid is not the session.
  * Two live sessions under one declared name: the commit, claim and close
    routes REFUSE the act (CL-656, RULED by Hussain, ledger addendum 1147),
    the acts that name a recipient only detect it.
  * The route REFUSES an act whose observed session has no declared name —
    28.F(ii) "by a session with no hand": hands are by declared name (28.F(i)),
    so a generated name holds none (R-CL643-1, provisional). It DETECTS,
    never refuses, an observed session declaring another name and a name two
    live sessions run under: 28.F(iii) classes those "DETECTED, not
    prevented, while one account runs everything", and moving them to
    refusals is an amendment, Hussain's.
  * Nothing observed (no Claude Code ancestor — Hussain's own terminal, a
    scheduled task — or a process table that cannot be read) is UNOBSERVED,
    allowed and named: the check can only read what the machine shows.

WHAT IT CANNOT DO (28.G). One Windows account types every command: a process
started outside a session's tree of processes is unobserved, and the
registry is undocumented (measured 2026-10-28 and 2026-11-11), so an entry
that stops recording its name's source reads "source unrecorded": it is
treated as declared, as the registry's older shape was, and NAMED on every
reading that rests on it, never silently "user".

DETERMINISM: no clock is read. The registry, the process table and process
creation times are read from the operating system by injectable readers.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field, replace
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

SESSIONS_DIR = os.path.join(os.path.expanduser("~"), ".claude", "sessions")
USER = "user"                    # the registry's word for a name someone set (measured)
#: F252 / CL-1553 (PROVISIONAL on R-CL643-1's extension, research/R-CL643-1-peer-name-four-steps.md section 7):
#: the registry's word for a name it records as set by a peer (measured 2026-12-22 on board-named background
#: sessions started with -n; undocumented). Declared ONLY when vouched by the board (`Entry.vouched`).
PEER = "peer"
CLAUSE = "ARCH-06 §28.F (v1.7, ledger addendum 932); addendum 1004's explicit names"
#: How far up the process tree an act may sit below its session: measured
#: 2026-11-11, six hops (python, py, three bash, claude); a priori headroom.
MAX_HOPS = 32
#: Set by a test that plants a reading; under pytest the live reading is
#: otherwise UNOBSERVED, because the test process descends from whatever
#: session runs the suite, which is not the session a planted act declares.
LIVE_UNDER_TEST = "AMOS_IDENTITY_LIVE"


@dataclass(frozen=True)
class Entry:
    file: str
    pid: Optional[int]
    name: Optional[str]
    name_source: Optional[str]
    session_id: Optional[str]
    proc_start: Optional[int]
    entrypoint: Optional[str] = None
    #: CL-767: the registry's `kind` ("interactive" or "bg"), `jobId` and
    #: `parkedJobId`, all undocumented (measured 2026-11-17 and 2026-11-18).
    kind: Optional[str] = None
    job_id: Optional[str] = None
    parked_job_id: Optional[str] = None
    #: F252 / CL-1553: the registry's `cwd` (the directory the session started in) and `spare` (a daemon process
    #: pre-started to become the next background session; it runs no conversation), both undocumented, measured
    #: 2026-12-22. `vouched` is set by `vouch`, never read from the registry.
    cwd: Optional[str] = None
    spare: bool = False
    vouched: bool = False
    #: F252 / CL-1558 (N0+, PROVISIONAL on R-CL1558-1): set by `vouch` on a source-less entry that bears a BOARD
    #: name but did not start in that name's bound worktree; it reads generated.
    unbound: bool = False

    @property
    def parked(self) -> bool:
        """CL-767: an INTERACTIVE terminal the registry records as parked on a
        background job: it displays that job and holds no tool calls of its
        own. Read by the field's presence, never by matching the job id: on
        2026-11-18 the daemon respawned the job 30 s after the terminal parked
        (25584 parked on a8cd58dd, the live job 4d40a3f0), so equality misses
        the case it is for."""
        return bool(self.parked_job_id) and self.kind != "bg"

    @property
    def generated(self) -> bool:
        """The registry SAYS the name was generated: a recorded source other
        than "user" (measured: "derived"). ~~An entry recording no source at
        all is an older registry shape and reads as declared, named by
        `source_word` (R-CL643-1).~~ *Dated note, 2026-12-22 (F252 / CL-1558,
        PROVISIONAL on R-CL1558-1, research/R-CL1558-1-no-source-four-steps.md):
        the source-less entries measured are daemon spares and NAMED sessions
        moved to the background (amos-assistant's own, 81736, whose job record
        reads "user"), not an older shape. They stay declared and named
        "source unrecorded"~~, except on the routes, where a source-less BOARD
        name outside its bound worktree reads generated (`unbound`, set by
        `vouch`)~~ (withdrawn the same day: it refused 81736; see `vouch`).*"""
        return (bool(self.name_source) and self.name_source != USER and not self.vouched) or self.unbound

    @property
    def declared(self) -> bool:
        return bool(self.name) and not self.generated

    @property
    def source_word(self) -> str:
        return ("declared" if self.name_source == USER else
                f"{self.name_source}, vouched by its bound tree (CL-1553, PROVISIONAL)" if self.vouched else
                "source unrecorded, a board name outside its bound tree (CL-1558, PROVISIONAL)" if self.unbound else
                f"generated ({self.name_source})" if self.generated else "source unrecorded")


def read_registry(sessions_dir: str = SESSIONS_DIR) -> Tuple[List[Entry], List[str]]:
    """(entries, unread). A file holding one object followed by other bytes is
    read for its first object and NAMED (measured 2026-11-11: one such file)."""
    entries, unread = [], []
    try:
        names = sorted(os.listdir(sessions_dir))
    except OSError as e:
        return [], [f"the session registry {sessions_dir} ({type(e).__name__})"]
    for name in names:
        if not name.endswith(".json"):
            continue
        p = os.path.join(sessions_dir, name)
        try:
            with open(p, encoding="utf-8") as fh:
                raw = fh.read()
            try:
                d = json.loads(raw)
            except ValueError:
                d, end = json.JSONDecoder().raw_decode(raw.lstrip())
                unread.append(f"{name}: bytes after its object, the object read")
        except (OSError, ValueError) as e:
            unread.append(f"{name} ({type(e).__name__})")
            continue
        if not isinstance(d, dict):
            unread.append(f"{name} (not an object)")
            continue
        pid = d.get("pid") if isinstance(d.get("pid"), int) else None
        ps = d.get("procStart")
        try:
            ps = int(ps) if ps is not None else None
        except (TypeError, ValueError):
            ps = None
        entries.append(Entry(name, pid, d.get("name") or None, d.get("nameSource"),
                             d.get("sessionId"), ps, d.get("entrypoint"),
                             kind=d.get("kind") or None, job_id=d.get("jobId") or None,
                             parked_job_id=d.get("parkedJobId") or None,
                             cwd=d.get("cwd") or None, spare=d.get("spare") is True))
    return entries, unread


# ------------------------------------------------------------- the operating system
def _win_table() -> Optional[Dict[int, int]]:
    import ctypes
    import ctypes.wintypes as W

    class PE(ctypes.Structure):
        _fields_ = [("dwSize", W.DWORD), ("cntUsage", W.DWORD), ("th32ProcessID", W.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", W.DWORD),
                    ("cntThreads", W.DWORD), ("th32ParentProcessID", W.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", W.DWORD),
                    ("szExeFile", ctypes.c_char * 260)]
    k = ctypes.windll.kernel32
    k.CreateToolhelp32Snapshot.restype = W.HANDLE
    h = k.CreateToolhelp32Snapshot(0x2, 0)          # TH32CS_SNAPPROCESS
    if not h or h == W.HANDLE(-1).value:
        return None
    try:
        e = PE()
        e.dwSize = ctypes.sizeof(PE)
        out = {}
        ok = k.Process32First(h, ctypes.byref(e))
        while ok:
            out[int(e.th32ProcessID)] = int(e.th32ParentProcessID)
            ok = k.Process32Next(h, ctypes.byref(e))
        return out or None
    finally:
        k.CloseHandle(h)


def _proc_table() -> Optional[Dict[int, int]]:
    out = {}
    try:
        for n in os.listdir("/proc"):
            if n.isdigit():
                try:
                    with open(f"/proc/{n}/stat") as fh:
                        s = fh.read()
                    out[int(n)] = int(s[s.rfind(")") + 2:].split()[1])
                except (OSError, ValueError, IndexError):
                    continue
    except OSError:
        return None
    return out or None


def process_table() -> Optional[Dict[int, int]]:
    """{pid: parent pid}, or None when it cannot be read."""
    try:
        return _win_table() if sys.platform == "win32" else _proc_table()
    except Exception:                               # noqa: BLE001 - unread, named by the caller
        return None


def creation_time(pid: int) -> Optional[int]:
    """The process's creation time as a Windows FILETIME (what the registry's
    `procStart` records, measured), 0 when the process exists but its time is
    not read here (POSIX), None when it does not exist or cannot be opened."""
    if sys.platform != "win32":
        try:
            os.kill(pid, 0)
            return 0
        except OSError:
            return None
    import ctypes
    import ctypes.wintypes as W
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = W.HANDLE
    h = k.OpenProcess(0x1000, False, int(pid))      # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        c, x, kk, u = W.FILETIME(), W.FILETIME(), W.FILETIME(), W.FILETIME()
        if not k.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(x), ctypes.byref(kk), ctypes.byref(u)):
            return None
        return (int(c.dwHighDateTime) << 32) | int(c.dwLowDateTime)
    finally:
        k.CloseHandle(h)


def is_alive(e: Entry, creation_f: Callable[[int], Optional[int]] = creation_time) -> bool:
    """The entry's process is running AND is the same process: its creation
    time equals `procStart` where both are known (a reused pid is not it)."""
    if e.pid is None:
        return False
    ct = creation_f(e.pid)
    if ct is None:
        return False
    if ct == 0 or e.proc_start is None:
        return True
    return ct == e.proc_start


def ancestors(pid: int, table: Dict[int, int]) -> List[int]:
    """`pid` and its parents, nearest first, cycle- and depth-safe."""
    out, seen = [], set()
    while pid in table and pid not in seen and len(out) < MAX_HOPS:
        out.append(pid)
        seen.add(pid)
        pid = table[pid]
    return out


# ------------------------------------------------------------------ the readings
def canon(path) -> str:
    """One spelling per tree, as `session_binding.canon` (no import: that module imports this one)."""
    return os.path.normcase(os.path.normpath(os.path.abspath(str(path))))


def vouch(entries: Sequence[Entry], bound: Optional[Mapping[str, str]]) -> List[Entry]:
    """F252 / CL-1553 (O2, PROVISIONAL): an entry whose name the registry records as set by a PEER is declared when
    it is a background session and its `cwd` is the worktree the board binds to that very name. `bound` is the
    board's ENGINEERING bindings ({name: tree}, the shared tree left out); None when the board could not be read,
    which vouches nothing. A generated name (a title, a directory plus two characters, `name (2)`) is bound to no
    tree, so it is never vouched."""
    if not bound:
        return list(entries)
    out = []
    for e in entries:
        b = bound.get(e.name or "")
        if (e.name_source == PEER and e.kind == "bg" and b and e.cwd
                and canon(e.cwd) == canon(b)):
            e = replace(e, vouched=True)
        # ~~elif not e.name_source and b and not (e.cwd and canon(e.cwd) == canon(b)): e = replace(e, unbound=True)~~
        # *Dated note, 2026-12-22 about 23:40Z (F252 / CL-1558, session A15): N0+'s guard WITHDRAWN. It refused
        # amos-assistant moved to the background (81736, no nameSource, cwd the shared tree) because the board binds
        # amos-assistant to wt-amos-assistant as an ENGINEERING binding, which R-CL1558-1 step 3 wrongly assumed it
        # did not. A backgrounded session's cwd is where it was first started, not its bound tree. Source-less
        # entries are back to N0 (declared, named "source unrecorded").*
        out.append(e)
    return out


def tree_mates(o: Entry, entries: Sequence[Entry], alive_f: Callable[[Entry], bool] = is_alive
               ) -> Tuple[List[Entry], List[Entry]]:
    """(other live NON-SPARE entries, live spares) whose `cwd` is `o`'s. Any name, any kind, any source."""
    if not o.cwd:
        return [], []
    here = [e for e in entries if e.cwd and canon(e.cwd) == canon(o.cwd) and alive_f(e)
            and not (e.pid == o.pid and e.file == o.file)]
    return [e for e in here if not e.spare], [e for e in here if e.spare]


def declared(event: dict, env, entries: Sequence[Entry]) -> Tuple[Optional[str], str, Optional[str]]:
    """(declared name, where it was read, a generated name that was NOT taken).
    Order: the hook input's `session_title`; the registry entry for the
    hook's `session_id` when its name was set by someone; `AMOS_SESSION`."""
    t = (event or {}).get("session_title")
    if t:
        return str(t), "session_title", None
    generated = None
    sid = (event or {}).get("session_id")
    if sid:
        for e in entries:
            if e.session_id == sid and e.name:
                if e.declared:
                    return e.name, "session_registry", None
                generated = e.name
                break
    if env.get("AMOS_SESSION"):
        return str(env["AMOS_SESSION"]), "AMOS_SESSION", generated
    return None, ("generated" if generated else "none"), generated


def observed(entries: Sequence[Entry], chain: Sequence[int],
             alive_f: Callable[[Entry], bool] = is_alive) -> Optional[Entry]:
    """The nearest ancestor of the act that is a LIVE registry entry."""
    by_pid: Dict[int, List[Entry]] = {}
    for e in entries:
        if e.pid is not None:
            by_pid.setdefault(e.pid, []).append(e)
    for pid in chain:
        for e in by_pid.get(pid, ()):
            if alive_f(e):
                return e
    return None


def namesakes(name: str, entries: Sequence[Entry], alive_f: Callable[[Entry], bool] = is_alive,
              *, besides: Optional[Entry] = None, parked: Optional[bool] = None) -> List[Entry]:
    """The LIVE entries whose declared name is `name`, other than `besides`;
    with `parked` True or False, only the parked viewers or only the others
    (CL-767); None keeps every one, as before."""
    return [e for e in entries if e.declared and e.name == name and alive_f(e)
            and not (besides is not None and e.pid == besides.pid and e.file == besides.file)
            and (parked is None or e.parked == parked)]


def counted_namesakes(name: str, entries: Sequence[Entry], alive_f: Callable[[Entry], bool] = is_alive,
                      *, actor: Optional[Entry] = None) -> Tuple[List[Entry], List[Entry]]:
    """CL-767's counting rule, in ONE place (CL-883): `(viewers, others)` for
    an act under `name` by `actor`.

    A terminal parked on a background job is a VIEWER, not a second window
    doing work, so it is not counted against an actor that is not itself
    parked; it is returned separately so a reader can still NAME it. A parked
    actor counts every namesake: if it works while the bg session lives, it is
    the one refused. An actor not found in the registry (`None`, as at a start
    whose own file is not written yet) reads as an actor that is not parked.

    The route (`reading`) and the SessionStart hook's collision line
    (`tools/hooks/session_start.py` `collision_lines`) both read this, so the
    two owners of "does another live session run under this name?" cannot
    give two answers again, as they did when CL-767 changed only the route."""
    parked = bool(actor is not None and actor.parked)
    viewers = [] if parked else namesakes(name, entries, alive_f, besides=actor, parked=True)
    others = namesakes(name, entries, alive_f, besides=actor, parked=None if parked else False)
    return viewers, others


@dataclass
class Reading:
    session: Optional[str]
    observed: Optional[Entry] = None
    refusal: Optional[str] = None
    detections: List[str] = field(default_factory=list)
    unread: List[str] = field(default_factory=list)

    @property
    def word(self) -> str:
        if self.refusal:
            return "REFUSED"
        if self.observed is None:
            return "UNOBSERVED"
        return "DETECTED" if self.detections else "AGREES"

    def trailer(self) -> str:
        """One line for a commit's trailer block: what the route saw."""
        o = self.observed
        if o is None:
            return "Session-Observed: unobserved"
        return f"Session-Observed: {o.name} ({o.source_word}, pid {o.pid})"


def reading(session: Optional[str], entries: Sequence[Entry], chain: Optional[Sequence[int]],
            alive_f: Callable[[Entry], bool] = is_alive, unread: Iterable[str] = (),
            refuse_namesakes: bool = False, bound: Optional[Mapping[str, str]] = None,
            one_tree: bool = False) -> Reading:
    """The route's reading for an act declared as `session` (see the module
    docstring for what refuses and what is only detected).

    `refuse_namesakes` (CL-656, RULED by Hussain in ledger addendum 1147,
    *"recommendation taken and ruling given"*): the commit, claim and close
    routes REFUSE an act while another live session runs under the acting
    session's own declared name. Off for the acts that name a recipient
    (`session_binding.actor_refusal`), which the ruling does not reach. A
    session declaring ANOTHER name stays DETECTED under either setting.

    `bound` (F252 / CL-1553, PROVISIONAL): the board's engineering bindings, which vouch a peer-named background
    session in its own bound tree (`vouch`). `one_tree` (Hussain's condition, 2026-12-22, *"one builder in one
    worktree at one time at the time of claim"*): the claim, commit and close routes REFUSE an act whose session
    started in a worktree `bound` names while another live NON-SPARE entry has that worktree as its cwd. A daemon
    spare is named and never counted. The shared tree is not in `bound`, so its roles are outside the rule."""
    r = Reading(session, unread=list(unread))
    entries = vouch(entries, bound)
    if chain is None:
        r.unread.append("the process table")
        return r
    o = observed(entries, chain, alive_f)
    r.observed = o
    if o is None:
        return r
    if not o.declared:
        why = f"no name set (registry nameSource {o.name_source!r})"
        r.refusal = (f"REFUSED under {CLAUSE}: the Claude Code session running this act (pid {o.pid}, "
                     f"named {o.name!r}) has {why}. A generated name is not a declared one and "
                     f"holds no hand: start the session with claude -n <its board name>, or "
                     f"/rename it, then act (R-CL643-1)")
        return r
    if one_tree and bound and o.cwd and any(canon(o.cwd) == canon(t) for t in bound.values()):
        mates, spares = tree_mates(o, entries, alive_f)
        if spares:
            r.detections.append(f"{len(spares)} daemon spare(s) share this worktree "
                                f"({', '.join(f'pid {e.pid} {e.file}' for e in spares)}): a spare, not a session, "
                                f"not counted (CL-1553)")
        if mates:
            r.refusal = (f"REFUSED under {CLAUSE}, one builder in one worktree (CL-1553, PROVISIONAL on "
                         f"R-CL643-1's extension): {len(mates) + 1} live sessions have {o.cwd} as their working "
                         f"tree: this one (pid {o.pid}, {o.name!r}) and "
                         f"{', '.join(f'pid {e.pid} {e.name!r} ({e.kind}, {e.file})' for e in mates)}. "
                         f"Close the other, then act")
            return r
    if session and o.name != session:
        holders = namesakes(session, entries, alive_f, besides=o)
        held = (f"; the live session named {session!r} is pid {', '.join(str(e.pid) for e in holders)}"
                if holders else f"; no live session is named {session!r}")
        r.detections.append(f"declared {session!r} from the session named {o.name!r} (pid {o.pid}){held} "
                            f"- 28.F(iii): detected, not prevented")
        return r
    # CL-767: a terminal parked on a background job is a VIEWER, not a second
    # window doing work, so it does not count toward the refusal of a session
    # that is not itself parked. It stays NAMED. A parked terminal that acts
    # counts every namesake: if it works while the bg session lives, it is the
    # one refused. The rule is `counted_namesakes`, shared with the start hook
    # (CL-883).
    viewers, others = counted_namesakes(o.name, entries, alive_f, actor=o)
    if viewers:
        r.detections.append(f"{len(viewers)} terminal(s) named {o.name!r} parked on a background job "
                            f"({', '.join(f'pid {e.pid} on job {e.parked_job_id}' for e in viewers)}): "
                            f"a viewer, not counted as a second session (CL-767)")
    if others and refuse_namesakes:
        r.refusal = (f"REFUSED under {CLAUSE}, as amended by ledger addendum 1147 (CL-656): "
                     f"{len(others)} other live session(s) also run as {o.name!r} (pid "
                     f"{', '.join(str(e.pid) for e in others)}). Two windows under one name collide on "
                     f"claims, commits and closes: close one, or /rename it, then act")
        return r
    if others:
        r.detections.append(f"{len(others)} other live session(s) also run as {o.name!r} "
                            f"(pid {', '.join(str(e.pid) for e in others)}) - two windows under one "
                            f"name collide on claims, commits and hands; close or /rename one "
                            f"- 28.F(iii): detected, not prevented")
    return r


def board_bindings(unread: List[str]) -> Optional[Dict[str, str]]:
    """F252 / CL-1553: {name: tree} of the board's ENGINEERING bindings, the shared tree left out; None (and NAMED
    in `unread`) when the board cannot be read, which vouches nothing and applies no one-tree rule (R1, R6)."""
    try:
        from pathlib import Path
        from adaptive_apex.governance import assignments as AS
        from adaptive_apex.governance import live_root as LR
        from adaptive_apex.governance import session_binding as SB
        main = LR.live_root(Path(__file__).resolve().parents[2])
        out = {}
        for name, b in SB.bindings(AS._rows(AS.ledger_path()), main).items():
            if b.role == SB.ENGINEERING and b.tree and canon(b.tree) != canon(main):
                out[name] = b.tree
        return out
    except Exception as e:                          # noqa: BLE001 - fail closed, named
        unread.append(f"the board's bindings ({type(e).__name__}): no peer name vouched, no one-tree rule")
        return None


def live_reading(session: Optional[str], *, env=None, sessions_dir: str = SESSIONS_DIR,
                 pid: Optional[int] = None, refuse_namesakes: bool = False) -> Reading:
    """`reading` against this machine, for the act this process is running. The claim, commit and close routes
    (`refuse_namesakes`) also apply the one-tree rule (CL-1553)."""
    env = os.environ if env is None else env
    if env.get("PYTEST_CURRENT_TEST") and not env.get(LIVE_UNDER_TEST):
        return Reading(session, unread=["the live reading (under pytest, by design)"])
    entries, unread = read_registry(sessions_dir)
    bound = board_bindings(unread)
    table = process_table()
    chain = ancestors(os.getpid() if pid is None else pid, table) if table else None
    return reading(session, entries, chain, unread=unread, refuse_namesakes=refuse_namesakes, bound=bound,
                   one_tree=refuse_namesakes)
