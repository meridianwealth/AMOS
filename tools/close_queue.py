r"""Submit a hand-off close and be free: it runs detached, and its result waits on a record (F140 / CL-572).

    py -3.14 tools/close_queue.py submit F91-SESSION-ACCOUNTABILITY --session ID   # the owner's act
    py -3.14 tools/close_queue.py status [--session ID]                            # what is waiting, running, done
    py -3.14 tools/close_queue.py report [--ack --by NAME]                         # finished, not yet relayed
    py -3.14 tools/close_queue.py start                                            # start the runner if work waits
    py -3.14 tools/close_queue.py cancel JOB --by NAME --why TEXT                  # a queued close only
    py -3.14 tools/close_queue.py trial-stop --by NAME --why TEXT                  # end trial E (F257 / CL-946)
    py -3.14 tools/close_queue.py wait --by NAME                                   # block until one finishes

THE RUNNER'S OWN CODE (F140 / CL-608). The runner always launches from the MAIN tree (`live_root`), never from the
tree of whichever session ran a command, and it watches the source files it loaded. When they change on disk it asks
`deploy_gate.restart_decision`, the standing loops' own rule: it hands over to a fresh runner only onto COMMITTED code
whose preflight is clean, and otherwise keeps the code it loaded (DEFER) and records why once in the deploy-decisions
record under the name `close_queue_runner`. A hand-over releases the lock, starts the successor and exits; closes
already running are separate processes, and the successor settles them from the record by pid and start time.

`wait` (F140 / CL-599) is the finish notice: it blocks, costing nothing, until a finished close no waiter has been
woken for exists, prints its report, records `noticed` and exits. The assistant runs it in the background and is
woken when it exits; `report --ack` still records the relay. Each close runs in a CLEAN worktree at its pinned
commit (`handoff_check.HeadWorktree`), never in the shared tree, which a worktree landing can leave behind HEAD.

`submit` runs the cheap checks now and refuses if they already fail, so a session fixes that while it
still has its context; otherwise it records the close against the current commit and returns at once,
and the session may clear. `tools/handoff_check.py --close` still does the closing, unchanged in what it
proves. `submit`, `wait` and `start` start the runner if work is waiting and none holds its lock, which is how
the queue recovers after a machine stop: the assistant's armed `wait` does it on every poll, and `start` is the
one act a person or session types for it. `status` and `report` are READS (F296 / CL-1286): a read
never starts the runner and writes no file (`report --ack` writes only the relay it records, and the peer drafts it names); each
prints the runner's state from its stamp, and when work waits with no runner alive, the `start` command. The
module's docstring is the design:
`adaptive_apex/governance/close_queue.py`.

Exit 0 done, 1 refused, 2 misuse.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import close_queue as CQ          # noqa: E402

POLL_S = 20.0
#: The name the runner's restart decisions carry in `deploy_gate`'s record (CL-608). Not a managed loop, so
#: `HC.daemon_code`, which reads only `daemon_manager.LOOPS`, never grades it.
RUNNER_LOOP = "close_queue_runner"
#: How often `wait` reads the record. A priori: a close runs an hour or more, so a minute's lag is nothing, and a
#: read costs no tokens because the waiting process is not a model.
WAIT_POLL_S = 60.0


def _iso(epoch: float) -> str:
    """An epoch as the record's time form (`_now`'s), so a passed clock can stand for the wall one."""
    return _dt.datetime.fromtimestamp(epoch, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _live() -> Path:
    from adaptive_apex.governance import live_root as LR
    return Path(LR.live_root(REPO))


def _create_time(pid) -> float | None:
    try:
        import psutil
        return psutil.Process(int(pid)).create_time()
    except Exception:                                           # noqa: BLE001 - read as gone
        return None


def process_alive(job: CQ.Job) -> bool:
    """The process the record names, and no other that later took its pid."""
    return _pid_alive(job.pid, job.create_time)


def _pid_alive(pid, create_time) -> bool:
    """`process_alive`'s reading for a bare (pid, create time): the runner's stamp carries no job (F296 / CL-1286)."""
    if not pid:
        return False
    got = _create_time(pid)
    if got is None:
        return False
    return create_time is None or abs(got - float(create_time)) < 2.0


def _try_runner_lock(live: Path):
    from adaptive_apex.governance.locked_append import _lock
    p = live / CQ.RUNNER_LOCK_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    fh = open(p, "a+b")
    try:
        _lock(fh)
    except OSError:
        fh.close()
        return None
    return fh


def ensure_runner(live: Path | None = None) -> bool:
    """Start the detached runner if work is waiting and no runner holds the lock. True if one was started."""
    live = live or _live()
    jobs = CQ.fold(CQ.read(live / CQ.RECORD_REL))
    if not any(j.state in CQ.ACTIVE for j in jobs.values()) and not CQ.pending_reruns(jobs, time.time()):
        return False
    fh = _try_runner_lock(live)
    if fh is None:
        return False
    fh.close()
    # CL-608: the runner is the MAIN tree's code, whichever tree ran the command, so "its own new code" is the
    # working line's, brought into the main tree by every landing (CL-598)
    home = Path(live)
    script = str(home / "tools" / "close_queue.py")
    if not Path(script).is_file():                              # a live root with no checkout: as before
        home, script = REPO, str(Path(__file__).resolve())
    launch(home, script)
    return True


def runner_state(live: Path, jobs: dict | None = None) -> tuple:
    """F296 / CL-1286: (state, waiting, pid) read from the record and the runner's stamp only - no lock is taken
    and no file is opened for writing, so a read never races a starting runner. state is UP (the stamped process
    is alive under its create time), IDLE (none alive, nothing waiting), DOWN (none alive, work waiting) or UNKNOWN
    (the stamp cannot be read: never read as UP)."""
    import json
    from adaptive_apex.governance import session_binding as SB
    if jobs is None:
        jobs = CQ.fold(CQ.read(Path(live) / CQ.RECORD_REL))
    waiting = sum(1 for j in jobs.values() if j.state in CQ.ACTIVE) + len(CQ.pending_reruns(jobs, time.time()))
    p = Path(live) / SB.RUNNER_STAMP_REL
    stamp = None
    if p.exists():
        try:
            stamp = json.loads(p.read_text(encoding="utf-8"))
            pid = int(stamp["pid"])
        except Exception:                                       # noqa: BLE001 - unreadable: UNKNOWN, never UP
            return "UNKNOWN", waiting, None
        if _pid_alive(pid, stamp.get("create_time")):
            return "UP", waiting, pid
    return ("DOWN" if waiting else "IDLE"), waiting, None


def runner_line(live: Path, jobs: dict | None = None) -> str:
    """The line `status` and `report` print about the runner (F296 / CL-1286)."""
    state, waiting, pid = runner_state(live, jobs)
    if state == "UP":
        return f"RUNNER: UP (pid {pid}), {waiting} close(s) waiting or running"
    if state == "IDLE":
        return "RUNNER: IDLE, nothing waiting"
    act = "start it: py -3.14 tools/close_queue.py start"
    if state == "UNKNOWN":
        return f"RUNNER: UNKNOWN (its stamp cannot be read), {waiting} close(s) waiting; if none is running, {act}"
    return f"RUNNER: DOWN, {waiting} close(s) waiting and no runner alive; this read started none - {act}"


def launch(home: Path, script: str) -> None:
    if os.name == "nt":
        # Start-Process leaves the shell's job object, which is what survives a session restart
        cmd = (f"Start-Process -WindowStyle Hidden -WorkingDirectory '{home}' -FilePath '{sys.executable}' "
               f"-ArgumentList '-u','{script}','run'")
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd], check=True,
                       capture_output=True, timeout=120)
    else:                                                       # pragma: no cover
        subprocess.Popen([sys.executable, "-u", script, "run"], cwd=str(home), start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def launch_blind_read(home: Path, job_id: str) -> None:
    """F149 / CL-619: start `tools/blind_read.py close JOB` detached, so a read that takes minutes never holds
    the runner. The read is idempotent on its own record, so a second start writes nothing. Under pytest, or with
    AMOS_NO_LIVE_CLAUDE set, nothing is started (CL-593's rule): a test injects its own starter."""
    if os.environ.get("PYTEST_CURRENT_TEST") or os.environ.get("AMOS_NO_LIVE_CLAUDE"):
        return
    script = str(home / "tools" / "blind_read.py")
    if os.name == "nt":
        cmd = (f"Start-Process -WindowStyle Hidden -WorkingDirectory '{home}' -FilePath '{sys.executable}' "
               f"-ArgumentList '-u','{script}','close','{job_id}'")
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd], check=True,
                       capture_output=True, timeout=120)
    else:                                                       # pragma: no cover
        subprocess.Popen([sys.executable, "-u", script, "close", job_id], cwd=str(home), start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def start_blind_reads(live: Path, launched: set, starter=None) -> list:
    """F149 / CL-619: start the blind read of every finished close that is due one (`blind_close.due`); returns
    the job ids started. A failure to start is printed and retried on the next pass, never raised."""
    from adaptive_apex.governance import blind_close as BC
    jobs = CQ.fold(CQ.read(live / CQ.RECORD_REL)).values()
    out = []
    for j in BC.due(jobs, BC.read_record(live / BC.RECORD_REL), launched):
        try:
            (starter or (lambda jid: launch_blind_read(REPO, jid)))(j.id)
        except Exception as exc:                                # noqa: BLE001 - a read never stops the runner
            print(f"runner: {j.id}'s blind read did not start ({type(exc).__name__}: {exc})")
            continue
        launched.add(j.id)
        out.append(j.id)
    return out


def loaded_sources(root: Path, modules=None) -> list:
    """The repository-relative .py files this process loaded from `root`, plus this script: the runner's code."""
    root = Path(root).resolve()
    out = set()
    for m in list((modules if modules is not None else sys.modules).values()):
        f = getattr(m, "__file__", None)
        if not f or not str(f).endswith(".py"):
            continue
        try:
            out.add(Path(f).resolve().relative_to(root).as_posix())
        except ValueError:
            continue
    try:
        out.add(Path(__file__).resolve().relative_to(root).as_posix())
    except ValueError:
        pass
    return sorted(out)


def _digest(root: Path, rel: str) -> str:
    import hashlib
    try:
        return hashlib.sha256((Path(root) / rel).read_bytes()).hexdigest()
    except OSError:
        return "ABSENT"


def watch(root: Path, known: dict, modules=None) -> dict:
    """`known` ({file: digest when first seen loaded}) widened by every file loaded since: a module imported
    lazily (handoff_check, red_cause) is watched from the moment the runner loaded it, as the bytes it loaded."""
    for rel in loaded_sources(root, modules):
        if rel not in known:
            known[rel] = _digest(root, rel)
    return known


def fingerprint(root: Path, rels, digests=None) -> str:
    """One digest over `rels`' per-file digests (as given, or as on disk now); a missing file is its absence."""
    import hashlib
    h = hashlib.sha256()
    for rel in sorted(rels):
        h.update(rel.encode("utf-8") + b"|" + (digests[rel] if digests else _digest(root, rel)).encode("ascii"))
    return h.hexdigest()


def code_decision(root: Path, known: dict, launch_commit, record: bool = True, record_root=None):
    """None while every file the runner loaded is unchanged on disk; else `deploy_gate`'s Decision for a running
    loop over those files, recorded once per (action, on-disk fingerprint)."""
    from adaptive_apex.governance import deploy_gate as DG
    rels = sorted(known)
    if all(_digest(root, r) == known[r] for r in rels):
        return None
    d = DG.restart_decision(str(root), RUNNER_LOOP, rels, launch_commit)
    if record:
        try:
            head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True,
                                  text=True).stdout.strip()
            DG.record(str(record_root or _live()), d, head=head, fp_running=fingerprint(root, rels, known),
                      fp_disk=fingerprint(root, rels))
        except Exception:                                       # noqa: BLE001 - a record never stops the runner
            pass
    return d


def working_tip(live: Path) -> str | None:
    """The working line's tip: the main tree's HEAD (CL-673, CL-675). A worktree's own HEAD can be behind it."""
    r = subprocess.run(["git", "-C", str(live), "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() or None if r.returncode == 0 else None


def _same_commit(a: str | None, b: str | None) -> bool:
    return bool(a and b and (a.startswith(b) or b.startswith(a)))


def _carries_in(live: Path, pin: str, tip: str) -> bool:
    """Whether the working line's `tip` carries `pin` (git's `merge-base --is-ancestor`, asked of the live tree)."""
    return subprocess.run(["git", "-C", str(live), "merge-base", "--is-ancestor", pin, tip],
                          capture_output=True).returncode == 0


def _boot_time() -> float:
    """The machine's last boot, in seconds since the epoch (psutil's `boot_time`); a fact of the machine, read once
    per runner pass and passed into the pure `tick` (CL-861, S8)."""
    import psutil
    return float(psutil.boot_time())


def _quiet(fn, *args):
    """`fn(*args)`, or None when it raises: a lookup the runner makes for a close never stops the close (CL-861)."""
    try:
        return fn(*args)
    except Exception:                                           # noqa: BLE001 - the caller keeps what it had
        return None


def repin_at_start(path: Path, job: CQ.Job, tip: str | None, now, carries) -> str | None:
    """The pin a run starts at: the working-line TIP as of its start, when the tip carries the pin (CL-861, extending
    CL-673; `research/R-CL861-first-run-pin-and-machine-stop.md` P1, P2).

    CL-673 (`research/R-F140-rerun-pin-and-env-label.md` E2) moved a ruled RE-RUN to the tip at its start, because
    it waited hours for a slot on a frozen commit. ~~A first close keeps its submitted pin.~~ *(struck 2026-11-19,
    CL-861, Hussain via amos-assistant: "first runs at the tip, under CL-673's rule". The first close was left out
    only to keep git off the start path for a test that patches `Popen`, not by a ruling; on 2026-11-19 41 of 61
    active closes were pinned to 2026-11-17, a median of 466 commits behind the tip, and F125 -200 went NOT_CLOSED
    on reds fixed at 4deb6bfc.)* Every run now moves: a first run, a retry and a re-run alike.

    A move writes one `repinned` row naming both commits; a retry starts from its last repin. Nothing moves when
    the tip is unknown, already the pin, or does not carry the pin (`carries(pin, tip)` false or None: the tip would
    lack the pin's own commits), or when the owner named the commit with `--at` (`job.explicit_at`). The re-run cap,
    its eligibility and every verdict are untouched. Returns the pin to run at."""
    pin = job.at_head
    for r in CQ.read(path):                                     # a retried attempt starts from its last repin
        if r.get("event") == "repinned" and r.get("id") == job.id and r.get("at_head"):
            pin = r["at_head"]
    if job.explicit_at or not tip or not pin or _same_commit(pin, tip) or not carries(pin, tip):
        return pin
    CQ.write(path, {"event": "repinned", "id": job.id, "from": pin, "at_head": tip, "t": now(),
                    "by": "runner (CL-861, CL-673): a run starts at the working-line tip as of its start"})
    kind = f"re-run of {job.rerun_of}" if job.rerun_of else f"run {job.attempts + 1}"
    print(f"runner: {job.id} ({kind}) repinned from {str(pin)[:10]} to the tip {tip[:10]}")
    return tip


def clean_tree(commit: str):
    """A clean worktree of the repository at `commit`, reaching the live stores as a release does
    (`handoff_check.HeadWorktree`), left open for the close's life; its path, or None."""
    from adaptive_apex.governance import handoff_check as HC
    try:
        wt = HC.HeadWorktree(REPO, commit).__enter__()
    except Exception:                                           # noqa: BLE001 - recorded as DIED by the caller
        return None
    return str(wt) if wt is not None else None


def drop_tree(job: CQ.Job) -> None:
    """Remove a settled close's clean worktree from its RECORDED path: junctions first, never forced over one."""
    from adaptive_apex.governance import handoff_check as HC
    try:
        left = HC.remove_head_worktree(REPO, Path(job.tree))
        if left is not None:
            print(f"{job.id}: its clean worktree {left} still holds a junction; left in place")
    except Exception as exc:                                    # noqa: BLE001 - the verdict is already recorded
        print(f"{job.id}: its clean worktree was not removed ({type(exc).__name__}: {exc})")


def cleared_head(job: CQ.Job, repo: Path = REPO):
    """CL-611: the current head when EVERY red of `job` is green there, else None. A test red is probed in a clean
    worktree at the head over a saved vault at the vault's head; a gate red is cleared only by a GREEN the
    gate-verdict record holds for the head (no gate is run here). Any red that cannot be read keeps the job waiting."""
    from adaptive_apex.governance import red_cause_probe as RP
    from adaptive_apex.governance import vault_path as VP
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True,
                          text=True).stdout.strip()
    if not head:
        return None
    probe = None
    for c in job.causes:
        red = str(c.get("red") or "")
        if c.get("kind") == "gate":
            from adaptive_apex.governance import handoff_check as HC
            import datetime as _dt
            _todo, reused = HC._gates_to_run({"gates": {red: ["(CL-611 re-run check)"]}}, head,
                                             _dt.date.today().isoformat(), "head", repo, quiet=True)
            if (reused.get(red) or {}).get("verdict") != "GREEN":
                return None
            continue
        if probe is None:
            vroot = VP.vault_root()
            vhead = subprocess.run(["git", "-C", str(vroot), "rev-parse", "HEAD"], capture_output=True,
                                   text=True).stdout.strip()
            probe = (RP.default_probe(repo, vroot), vhead)
        if probe[0](red, head, probe[1]) is not False:
            return None
    return head


def _register_open():
    """F265 / CL-1001: (cluster key -> its open rows now) from the register as the dispatcher reads it (both copies,
    `dispatcher.open_rows_now`), or None when it cannot be read. IO."""
    from adaptive_apex.governance import dispatcher as D
    rows = D.open_rows_now()
    if rows is None:
        return None
    fc = D._tools_module("fold_clusters")
    return {c.key: list(fc.open_in(c, rows)) for c in fc.CLUSTERS}


def _fold_noted():
    """F265 / CL-1019: check R's own reader of the rows a committed fold note disposes (`handoff_check.noted_rows`,
    CL-676), with one register index per call of the returned reader's refresh, as the nightly reads it (CL-1002)."""
    from adaptive_apex.governance import handoff_check as HC
    return HC.noted_reader()


def stale_reader(clock, read=_register_open, noted=None):
    """F265 / CL-1001: `open_of(cluster)` for `CQ.tick`, the register re-read at most every `CQ.STALE_CHECK_S` by
    `clock`. A cluster not on the board, or a register that could not be read, answers None (never stale).

    CL-1019: `noted(cluster, rows)` is check R's own reading of the rows the cluster's committed fold note disposes
    (`handoff_check.noted_rows`); they are subtracted, so a cluster built, fold-noted and closed is not read stale
    and its close runs, as check R would pass it. A note that cannot be read answers None (never stale). None: the
    estate's reader (`_fold_noted`), made fresh at each register re-read."""
    memo = {"t": None, "by": None, "noted": None, "done": {}}

    def open_of(cluster):
        now = clock()
        if memo["t"] is None or now - memo["t"] >= CQ.STALE_CHECK_S:
            memo["t"], memo["done"] = now, {}
            try:
                memo["by"] = read()
                memo["noted"] = noted if noted is not None else _fold_noted()
            except Exception as exc:                            # noqa: BLE001 - unread is never stale
                print(f"runner: the register could not be read for stale closes ({type(exc).__name__}: {exc})")
                memo["by"] = None
        by = memo["by"]
        rows = None if by is None else by.get(cluster)
        if not rows:
            return rows
        if cluster not in memo["done"]:
            try:
                memo["done"][cluster] = set(memo["noted"](cluster, set(rows)) or ())
            except Exception as exc:                            # noqa: BLE001 - an unread note is never stale
                print(f"runner: {cluster}'s fold note could not be read ({type(exc).__name__}: {exc})")
                memo["done"][cluster] = None
        done = memo["done"][cluster]
        return None if done is None else [r for r in rows if r not in done]
    return open_of


def run_runner(live: Path | None = None, poll: float = POLL_S, argv_for=None, watch_code: bool = True,
               successor=None, cleared=None, clock=time.time, blind_starter=None, folder=None,
               open_of=None) -> int:
    """The runner: holds the lock, runs closes up to the cap, and exits when none is left. `folder(cluster, on)`
    (CL-676) folds a CLOSED cluster; the real runner folds through `fold_runner.live_seams`, a runner given
    `argv_for` (a test) folds only through a `folder` it is given. `open_of` (F265 / CL-1001) is the stale-close
    reading `CQ.tick` skips by; the real runner reads the register (`stale_reader`), a test only what it is given."""
    live = live or _live()
    if open_of is None and not argv_for:
        open_of = stale_reader(clock)
    fh = _try_runner_lock(live)
    if fh is None:
        print("a runner already holds the lock")
        return 0
    if not argv_for:
        stamp_runner(live)                                      # CL-676 step 4: the name close-runner is this process
    path = live / CQ.RECORD_REL
    runs = live / CQ.RUNS_REL
    runs.mkdir(parents=True, exist_ok=True)
    children: dict = {}
    # CL-608: what this process loaded, as it was on disk at start, and the commit it launched on
    known = watch(REPO, {})
    try:                                                        # the commit it launched on, for the preflight
        launch_commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                                       text=True).stdout.strip() or None
    except Exception:                                           # noqa: BLE001 - never stops the runner
        launch_commit = None

    def start(job: CQ.Job) -> dict:
        out = runs / f"{job.id}-run{job.attempts + 1}.txt"
        # CL-861 (extending CL-673): every run starts at the tip when it carries the pin; a failed lookup keeps the pin
        pin = repin_at_start(path, job, _quiet(working_tip, live), _now,
                             lambda a, b: _quiet(_carries_in, live, a, b))
        tree = None if argv_for else clean_tree(pin or "HEAD")
        if not argv_for and tree is None:
            # never fall back to the shared tree: that is the reading this replaces. The row reads DIED and retries.
            with open(out, "ab") as sink:
                sink.write(f"a clean worktree at {pin or 'HEAD'} could not be made\n".encode("utf-8"))
            return {"pid": None, "create_time": None, "output": str(out), "tree": None}
        where = Path(tree) if tree else REPO
        # F347 / CL-1463 (R-CL1463-1 W3): T re-reads an unexcused red at the head the SESSION submitted, never the tip
        sub = None if argv_for else _quiet(lambda: CQ.submitted_point(CQ.read(path), job.id))
        argv = (argv_for(job) if argv_for else
                [sys.executable, "-u", str(where / "tools" / "handoff_check.py"), job.cluster, "--close",
                 "--session", job.session] + (["--gates-at", pin] if pin else [])
                + (["--submitted-at", sub[0], "--submitted-t", sub[1]] if sub else []))
        with open(out, "ab") as sink:
            child = subprocess.Popen(argv, cwd=str(where), stdin=subprocess.DEVNULL, stdout=sink,
                                     stderr=subprocess.STDOUT,
                                     env={**os.environ, "PYTHONUTF8": "1", CQ.RUNNER_ENV: job.id})
        children[child.pid] = child
        return {"pid": child.pid, "create_time": _create_time(child.pid), "output": str(out), "tree": tree}

    def alive(job: CQ.Job) -> bool:
        child = children.get(job.pid)
        if child is not None and child.poll() is not None:      # ours and ended: its handle would read as alive
            return False
        return process_alive(job)

    def read_output(job: CQ.Job) -> str:
        from adaptive_apex.runtime import durable_replace as DR
        try:
            return DR.read_shared_bytes(str(job.output)).decode("utf-8", errors="replace")
        except (OSError, TypeError, ValueError):
            return ""

    handover = False
    folds_tried: dict = {}                                      # CL-676: job id -> when its fold was last tried
    checked: dict = {}
    blind_launched: set = set()                                 # F149 / CL-619: reads this runner started

    def reruns() -> bool:
        """CL-611: queue the ruled re-run of each eligible close whose causes have cleared; True while any waits."""
        now = clock()
        pending = CQ.pending_reruns(CQ.fold(CQ.read(path)), now)
        for j in pending:
            if now - checked.get(j.id, -CQ.RERUN_CHECK_S) < CQ.RERUN_CHECK_S:
                continue
            checked[j.id] = now
            try:
                head = (cleared or cleared_head)(j)
                if head:
                    # F140 (A9, 2026-11-16): the same clock that found it eligible, never the wall clock (S8);
                    # two clocks spun the runner forever once a frozen test clock fell out of the window
                    row = CQ.rerun(path, j, head=head, t=_iso(now))
                    print(f"runner: {j.id}'s causes cleared at {head[:10]}; queued its ruled re-run {row['id']}")
            except Exception as exc:                            # noqa: BLE001 - a re-run never stops the runner
                print(f"runner: {j.id}'s re-run check did not complete ({type(exc).__name__}: {exc})")
        return bool(pending)

    try:
        while True:
            active = CQ.tick(path, alive=alive, start=start, read_output=read_output, now=_now, cleanup=drop_tree,
                             boot_time=_quiet(_boot_time),      # CL-861: a machine stop is not the close dying
                             open_of=open_of)                   # F265 / CL-1001: a stale close is skipped
            waiting = reruns()                                  # every pass, busy or not (CL-611)
            try:                                                # every pass (CL-619); never stops a close
                start_blind_reads(live, blind_launched, blind_starter)
            except Exception as exc:                            # noqa: BLE001
                print(f"runner: the blind-read pass did not complete ({type(exc).__name__}: {exc})")
            if folder is not None or not argv_for:              # CL-676 step 3: never stops a close
                fold_pass(path, live, folder, folds_tried, clock)
            if not active and not waiting:
                break
            d = code_decision(REPO, watch(REPO, known), launch_commit, record_root=live) if watch_code else None
            if d is not None and d.action in ("RESTART", "NOT_JUDGED"):
                handover = True
                break
            time.sleep(poll)
    finally:
        fh.close()
    if handover:
        # the lock is released above; the successor takes it, loads the new code and settles our closes
        print(f"runner: handing over to the code now on disk ({d.action}: {d.note})")
        try:
            (successor or ensure_runner)(live)
        except Exception as exc:                                # noqa: BLE001 - submit, wait or start starts one
            print(f"runner: the successor did not start ({type(exc).__name__}: {exc}); the next submit or wait, "
                  "or py -3.14 tools/close_queue.py start, starts one")
    return 0


def stamp_runner(live: Path) -> None:
    """CL-676 step 4: write the runner's pid and create time beside its lock, so `session_binding` admits the
    declared name `close-runner` from this process and its children only. The lock itself is held locked."""
    import json
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.runtime import durable_replace as DR
    try:
        p = live / SB.RUNNER_STAMP_REL
        p.parent.mkdir(parents=True, exist_ok=True)
        DR.write_bytes(str(p), json.dumps({"pid": os.getpid(), "create_time": _create_time(os.getpid())},
                                          sort_keys=True).encode("utf-8"))
    except Exception as exc:                                    # noqa: BLE001 - no stamp: close-runner is refused
        print(f"runner: the runner stamp was not written ({type(exc).__name__}: {exc}); folds will be refused")


def fold_pass(path: Path, live: Path, folder, tried: dict, clock=time.time) -> None:
    """CL-676 step 3: fold each close finished CLOSED whose fold the record has not settled, one at a time, under
    the runner lock (serial by construction). A deferred fold is tried again at most once per `CQ.RERUN_CHECK_S`.
    Every outcome is one row on the close record; nothing here stops a close."""
    from adaptive_apex.governance import fold_runner as FR
    now = clock()
    for jid, cluster in FR.owed(CQ.read(path)):
        if not cluster or now - tried.get(jid, -CQ.RERUN_CHECK_S) < CQ.RERUN_CHECK_S:
            continue
        tried[jid] = now
        on = _iso(now)[:10]
        try:
            out = (folder(cluster, on) if folder is not None else
                   FR.fold_closed(cluster, FR.live_seams(live, cluster, on=on), on=on))
        except Exception as exc:                                # noqa: BLE001 - deferred, never dropped
            out = {"event": FR.DEFERRED, "cluster": cluster, "why": [f"{type(exc).__name__}: {exc}"]}
        CQ.write(path, {**out, "id": jid, "t": _iso(now)})
        print(f"runner: {jid} ({cluster}) {out['event']}" + (f" at {out['commit'][:10]}" if out.get("commit") else
                                                              f": {'; '.join(out.get('why') or [])[:300]}"))


def submit_pin(at: str | None, tree_head: str | None, tip: str | None, is_ancestor) -> tuple:
    """CL-675 (`research/R-F140-rerun-pin-and-env-label.md` E3): (the commit a submitted close is pinned at, the
    words to print or None), or (None, the refusal). A worktree's HEAD can be behind the working line, and the
    close then read old code (F158 -74 pinned at 447d72eb). An explicit `--at` stands; a tree at the tip pins it; a
    tree BEHIND the tip pins the TIP, since every commit it carries is on the tip already; a tree holding commits
    the tip lacks is refused, because the tip would not carry them and the tree's HEAD is not the working line.
    Pure: `is_ancestor(a, b)` is asked of git by the caller."""
    if at:
        return at, None
    if not tip or not tree_head or _same_commit(tree_head, tip):
        return tree_head or tip, None
    if is_ancestor(tree_head, tip):
        return tip, (f"pinned the working-line tip {tip[:10]}: this tree's HEAD {tree_head[:10]} is behind it, and "
                     "every commit it carries is on the tip (CL-675)")
    return None, (f"REFUSED: this tree's HEAD {tree_head[:10]} holds commits the working-line tip {tip[:10]} lacks, "
                  "so neither is the code this close should read: land them through tools/safe_commit.py, or bring "
                  "the tree up with tools/worktree.py sync, then submit again (CL-675). Nothing was queued.")


def _is_ancestor(a: str, b: str) -> bool:
    return subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", a, b],
                          capture_output=True).returncode == 0


def _submit_context(session):
    """CL-692: the submitting session's context window, or None (his own terminal, or unreadable)."""
    try:
        from adaptive_apex.governance import clear_rule as CR
        return CR.observed_context(session)
    except Exception:                                   # noqa: BLE001 - a submit never fails on this
        return None


def cmd_submit(a) -> int:
    from adaptive_apex.governance import assignments as AS
    # F119 / CL-643 (Hussain via amos-assistant, 2026-11-11): a close is submitted under
    # the submitting session's own name, so it asks the commit and claim routes' one call
    from adaptive_apex.governance import session_binding as SB
    why_not = SB.route_refusal(a.session, os.getcwd())
    if why_not:
        print(why_not)
        return 1
    from adaptive_apex.governance import handoff_check as HC
    live = _live()
    cur = AS.current(a.cluster, state=AS.load())
    verdict = HC.verify(a.cluster, run_tests=False, run_gates=False, static_tests=True) if cur else {}
    head = HC.head_commit()
    tree_head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                               text=True).stdout.strip() or head
    pin, said = submit_pin(a.at, tree_head, working_tip(live), _is_ancestor)   # CL-675
    if pin is None:
        print(said)
        return 1
    if said:
        print(said)
    head = pin
    try:
        row = CQ.submit(live / CQ.RECORD_REL, cluster=a.cluster, session=a.session,
                        owner=cur.session if cur else None, state=cur.state if cur else None,
                        at_head=head, t=_now(), preflight=CQ.preflight_failures(verdict),
                        hand=cur.key if cur else None,          # CL-668: the close names its hand
                        explicit_at=bool(a.at))                 # CL-861: an owner's --at is never moved
    except CQ.QueueRefused as e:
        print(f"REFUSED: {e}")
        return 1
    ctx = _submit_context(a.session)                    # CL-692: the context window that now wants a clear
    if ctx:
        try:
            CQ.write(live / CQ.RECORD_REL, {"event": "context", "id": row["id"], "context": ctx, "t": _now()})
        except Exception:                               # noqa: BLE001 - a submit never fails on this
            pass
    ensure_runner(live)
    print(f"QUEUED {row['id']}: {a.cluster} at {(a.at or head)[:10]}. This session may clear its context. "
          "amos-assistant reads the result from `tools/close_queue.py report`.")
    if row.get("place_of"):                             # F265 / CL-1001 R3
        print(f"  it keeps the queue place of {row['place_of']}, cancelled while stale (R-CL1001-1 R3, PROVISIONAL)")
    for ln in submit_hand(a.session, owner=cur.session if cur else None, job_id=row["id"], live=live,
                          close_only=bool(getattr(cur, "close_only", False)),   # F160 / CL-1491
                          built_by=getattr(cur, "built_by", None)):
        print(ln)
    for ln in told_wait(live / CQ.RECORD_REL, row["id"], _now()):      # F257 / CL-946: the wait, told (O6),
        print(ln)                                     # after the hand, which follows QUEUED (CL-667 H2)
    return 0


def told_wait(path: Path, job_id: str | None, now: str) -> list:
    """F257 / CL-946 (O6): the wait for `job_id` (None: for a close submitted now), read from the record by
    `close_queue.wait_figures` and stated as a rate, not a promise. It never fails the command that prints it."""
    try:
        return CQ.wait_lines(CQ.wait_figures(CQ.read(path), now_t=now, job_id=job_id))
    except Exception as exc:                                # noqa: BLE001 - a submit or status stands without it
        return [f"WAIT: not read - {type(exc).__name__}: {exc}"]


def submit_hand(session: str, *, owner, job_id: str, live: Path, close_only: bool = False,
                built_by=None) -> list:
    """CL-667: the dispatcher's hand at an ACCEPTED submit, reached only after the queue row is written. It
    never fails the submit: `dispatcher.hand_on_submit` turns every failure into one NEXT line, and an import
    failure here is caught the same way. `close_only` and `built_by` are the submitted hand's (F160 / CL-1491):
    the dispatcher hands nothing at a close-only submit."""
    try:
        from adaptive_apex.governance import dispatcher as DSP
        try:
            from adaptive_apex.governance import promotion as P
            line = P.read_line(live, live)
        except Exception:                                   # noqa: BLE001 - the hand records no line, as before 28.D
            line = None
        try:                                                # CL-751: the research record the pick reads
            from adaptive_apex.health import fix_loop as FL
            notes = FL.recorded_notes(live)
        except Exception as exc:                            # noqa: BLE001 - raised at first lookup, named there
            def notes(_key, exc=exc):
                raise exc
        try:                                                # F247 / CL-947: the provisional admission
            from adaptive_apex.governance import provisional_build as PB
            provisional = PB.dispatch_reader(str(live))
        except Exception as exc:                            # noqa: BLE001 - raised at first admission, named there
            def provisional(*_a, exc=exc, **_k):
                raise exc
        try:                                                # F265 / CL-1019: check R's reading of fold-noted rows
            noted = _fold_noted()
        except Exception:                                   # noqa: BLE001 - the reading of before
            noted = None
        return DSP.hand_on_submit(session, owner=owner, job_id=job_id, on=_now()[:10], main=live, live=live,
                                  line=line, notes=notes, provisional=provisional, noted=noted,
                                  close_only=close_only, built_by=built_by)
    except Exception as exc:                                # noqa: BLE001 - H7: the submit stands
        return [f"NEXT: nothing handed - {type(exc).__name__}: {exc}; the submit stands"]


def cmd_status(a) -> int:
    """A READ (F296 / CL-1286): never starts the runner, writes nothing; says whether one is alive."""
    live = _live()
    jobs = CQ.fold(CQ.read(live / CQ.RECORD_REL))
    shown = [j for j in jobs.values() if not a.session or j.session == a.session]
    for j in shown:
        if j.state == CQ.DONE and j.reported and not a.all:
            continue
        print(f"{j.id:34s} {j.state:8s} {j.cluster} ({j.session}) run {j.attempts}"
              + (f" {j.outcome}" if j.state == CQ.DONE else "") + (f" output {j.output}" if j.output else ""))
        if j.state == CQ.DONE and j.outcome != CQ.CLOSED:
            print("\n".join(f"    {ln}" for ln in j.lines))
    for ln in told_wait(live / CQ.RECORD_REL, None, _now()):          # F257 / CL-946: the queue's lag, measured
        print(ln.replace("before this one", "before a close submitted now"))
    print(runner_line(live, jobs))
    return 0


def peer_drafts(live: Path, job: CQ.Job, write: bool = True) -> list:
    """Write the exact-node fault draft each PEER red owes beside the close's output, and return the lines that
    name them. A draft is for a session to complete through the door; nothing is logged here. `write=False` is the
    read's form (F296 / CL-1286): a draft not yet on disk is named as written by the relay, and none is written."""
    import json
    from adaptive_apex.governance import red_cause as RC
    out = []
    for n, c in enumerate(x for x in job.causes if x.get("label") == RC.PEER):
        p = live / CQ.RUNS_REL / f"{job.id}-peer{n + 1}.json"
        if not p.exists():
            if not write:
                out.append(f"  PEER draft for {c.get('red')}: not written yet - `report --ack --by NAME` writes it "
                           f"at {p}")
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(RC.peer_draft(c, closer_cluster=job.cluster), indent=1), encoding="utf-8")
        out.append(f"  PEER draft for {c.get('red')}: py -3.14 tools/log_fault.py --draft {p}  (fill each <decide>)")
    return out


def cmd_report(a) -> int:
    """A READ unless `--ack` (F296 / CL-1286): never starts the runner; without `--ack` it writes nothing, and
    with it writes only the relay rows and the peer drafts the relay owes."""
    live = _live()
    path = live / CQ.RECORD_REL
    if a.ack and not a.by:
        print("REFUSED: --ack needs --by")
        return 2
    jobs = CQ.fold(CQ.read(path))
    done = [j for j in jobs.values() if j.state == CQ.DONE and not j.reported]
    from adaptive_apex.governance import blind_close as BC
    blind = BC.read_record(live / BC.RECORD_REL)
    for j in done:
        print("\n".join(CQ.report_lines(j) + peer_drafts(live, j, write=bool(a.ack)) + BC.report_lines(blind, j.id)))
        if a.ack:
            CQ.write(path, {"event": "reported", "id": j.id, "by": a.by, "t": _now()})
    if not done:
        print("no finished close waits to be relayed")
    print(runner_line(live, jobs))
    return 0


def cmd_start(a) -> int:
    """F296 / CL-1286: the one typed act that starts the close runner - what `status` and `report` used to do as a
    side effect of reading. Starts one only if work waits and no runner holds the lock, and says which."""
    live = _live()
    jobs = CQ.fold(CQ.read(live / CQ.RECORD_REL))
    if not any(j.state in CQ.ACTIVE for j in jobs.values()) and not CQ.pending_reruns(jobs, time.time()):
        print("nothing waits: no close is queued or running and no rerun is due; no runner started")
        return 0
    if ensure_runner(live):
        print(f"STARTED: a close runner was launched from {live}")
    else:
        print("a runner already holds the lock; none started. " + runner_line(live, jobs))
    return 0


#: F151 / CL-632: the exit codes of a wait that stopped without a finished close. The self-arming hook
#: (`tools/hooks/close_rearm.py`) runs this same wait and passes both callbacks; a person's `wait` passes neither.
WAIT_SESSION_GONE, WAIT_DEADLINE = 4, 5


def cmd_wait(a, poll: float = WAIT_POLL_S, max_polls=None, *, still_wanted=None, deadline_s=None,
             clock=time.monotonic) -> int:
    """Block until a finished close no waiter was woken for exists; print its report, record `noticed`, exit 0.
    Exit 1 when another waiter holds the lock (one is enough), 3 when `max_polls` ran out (tests only).
    F151 / CL-632: exit 4 (`WAIT_SESSION_GONE`) once `still_wanted()` reads False - the session the notice
    would wake has ended, so the lock is released for the next one - and 5 (`WAIT_DEADLINE`) once `deadline_s`
    has passed on `clock`, before the hook's own timeout can kill the process mid-write."""
    from adaptive_apex.governance.locked_append import _lock
    live = _live()
    lp = live / CQ.WAITER_LOCK_REL
    lp.parent.mkdir(parents=True, exist_ok=True)
    fh = open(lp, "a+b")
    try:
        _lock(fh)
    except OSError:
        fh.close()
        print("a waiter is already armed; its exit wakes whoever started it")
        return 1
    try:
        path = live / CQ.RECORD_REL
        n = 0
        started = clock()
        while True:
            ensure_runner(live)
            ready = CQ.unnoticed(CQ.fold(CQ.read(path)))
            if ready:
                for j in ready:
                    print("\n".join(CQ.report_lines(j) + peer_drafts(live, j)))
                    CQ.write(path, {"event": "noticed", "id": j.id, "by": a.by, "t": _now()})
                print("RELAY these, then record it: py -3.14 tools/close_queue.py report --ack --by " + a.by
                      + "  (and re-arm: py -3.14 tools/close_queue.py wait --by " + a.by + ")")
                return 0
            n += 1
            if max_polls is not None and n >= max_polls:
                return 3
            if still_wanted is not None and not still_wanted():
                return WAIT_SESSION_GONE
            if deadline_s is not None and clock() - started >= deadline_s:
                return WAIT_DEADLINE
            time.sleep(poll)
    finally:
        fh.close()


def _cancel_reading(cluster: str, read=None, noted=None):
    """F265 / CL-1001 R4: (the cluster's open rows now in BOTH register copies, the lines naming its disputed rows),
    each None when the register could not be read. `read(cluster)` is the raw register reading (None: the estate's,
    `_cancel_register`).

    CL-1489: the rows the cluster's committed fold note disposes (`noted(cluster, rows)`, check R's own reading,
    `handoff_check.noted_rows`; None: the estate's `_fold_noted`) are subtracted, so the cancel's `stale` list is the
    runner's (`stale_reader`, CL-1019) and never names a row a landed fold disposed. A note that cannot be read
    subtracts nothing and says so: the raw rows stand, as the dispatcher reads an unread note (CL-1019)."""
    open_now, disputed = (read or _cancel_register)(cluster)
    if not open_now:
        return open_now, disputed
    try:
        done = set((noted if noted is not None else _fold_noted())(cluster, set(open_now)) or ())
    except Exception as exc:                            # noqa: BLE001 - an unread note folds nothing
        print(f"{cluster}'s fold note could not be read ({type(exc).__name__}: {exc}); "
              "the register's open rows stand as read")
        return open_now, disputed
    return [r for r in open_now if r not in done], disputed


def _cancel_register(cluster: str):
    """F265 / CL-1001 R4: the raw reading `_cancel_reading` folds (CL-1489). IO; read once, under `one_read`, as the
    dispatcher reads it."""
    try:
        from adaptive_apex.governance import dispatcher as D
        fc = D._tools_module("fold_clusters")
        with fc.one_read():
            rows = set(fc.open_rows())
            copies = D.copies_view(fc)
        if copies.unread or copies.open_committed is None:
            return None, None
        c = next((c for c in fc.CLUSTERS if c.key == cluster), None)
        if c is None:
            return None, None
        return list(fc.open_in(c, rows | set(copies.open_committed))), list(
            copies.by_cluster(fc.CLUSTERS).get(cluster) or [])
    except Exception as exc:                            # noqa: BLE001 - unread: a stale cancel is then refused
        print(f"the register could not be read ({type(exc).__name__}: {exc})")
        return None, None


def cmd_cancel(a, reading=_cancel_reading) -> int:
    path = _live() / CQ.RECORD_REL
    j = CQ.fold(CQ.read(path)).get(a.job)
    if j is None or j.state != CQ.QUEUED:
        print(f"REFUSED: {a.job} is {j.state if j else 'unknown'}; only a QUEUED close can be canceled")
        return 1
    open_now, disputed = reading(j.cluster)
    try:
        row = CQ.cancel(path, job_id=j.id, by=a.by, why=a.why, t=_now(), open_now=open_now, disputed=disputed)
    except CQ.QueueRefused as e:
        print(f"REFUSED: {e}")
        return 1
    print(f"CANCELED {j.id}" + (f" while stale ({', '.join('CL-' + r for r in row['stale'])}): the cluster's next "
                                "close keeps its queue place (R-CL1001-1 R3, PROVISIONAL)" if row.get("stale") else ""))
    return 0


def cmd_trial_stop(a) -> int:
    """F257 / CL-946: record that trial E ends now (its stopping rule fired, or a person ended it); the runner takes
    CLOSE_SLOTS at its next pass. Refuses a second stop, so the record holds one."""
    path = _live() / CQ.RECORD_REL
    if any(r.get("event") == CQ.TRIAL_STOPPED for r in CQ.read(path)):
        print("REFUSED: trial E is already stopped on the record")
        return 1
    CQ.stop_trial(path, by=a.by, why=a.why, now=_now())
    print(f"TRIAL STOPPED: the runner takes {CQ.CLOSE_SLOTS} slots at its next pass")
    return 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("submit")
    s.add_argument("cluster")
    s.add_argument("--session", required=True)
    s.add_argument("--at", help="the commit to read the gates at, spelled as the earlier close's record spells it, "
                                "so a close restarted from a hand-run one keeps that run's GREEN gates")
    st = sub.add_parser("status", help="a read: what is waiting, running, done, and whether a runner is alive; "
                                       "never starts the runner (F296 / CL-1286)")
    st.add_argument("--session")
    st.add_argument("--all", action="store_true", help="also closes already relayed")
    r = sub.add_parser("report", help="finished closes not yet relayed; a read unless --ack; never starts the runner")
    r.add_argument("--ack", action="store_true")
    r.add_argument("--by")
    c = sub.add_parser("cancel")
    c.add_argument("job")
    c.add_argument("--by", required=True)
    c.add_argument("--why", required=True)
    ts = sub.add_parser("trial-stop", help="F257 / CL-946: end trial E now (its stopping rule fired)")
    ts.add_argument("--by", required=True)
    ts.add_argument("--why", required=True)
    w = sub.add_parser("wait", help="block until a close finishes; run it in the background")
    w.add_argument("--by", required=True)
    sub.add_parser("start", help="start the close runner if work waits and none holds its lock (F296 / CL-1286)")
    sub.add_parser("run", help="the detached runner; submit, wait or start launches it, not a person")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    return {"submit": cmd_submit, "status": cmd_status, "report": cmd_report, "cancel": cmd_cancel, "trial-stop": cmd_trial_stop,
            "wait": cmd_wait, "start": cmd_start, "run": lambda _a: run_runner()}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
