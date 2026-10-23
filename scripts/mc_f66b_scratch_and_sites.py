r"""F66 second fold gate - CL-232 (a writer's working files in the record
folder, and a record published a file at a time) and CL-235 (the in-place
census exempting a whole gate). Research note `research/R-F66b-scratch-and-sites.md`.

WRITER ARM (in-process). The REAL re-judge driver - HEAD's, read with
`git show PRE_FOLD:scripts/counterfactual_cost_rejudge.py`, and the shipped one -
runs in throwaway git repositories with only what would judge a real cell
replaced: the worker pool (serial, round-robin over fake pids), the worker
initialiser (writes a real `pool_witness` proof and a redirected loop file,
as the sandbox does) and the per-cell judge (appends a scratch-pool line and
returns a row whose text depends on the world's VERSION, so a re-run after
the world moved differs). Where the working files go, what is deleted and how
the record is published are the code under test, unmodified.

  HEAD   the driver as committed BEFORE this fold (`PRE_FOLD`; CL-262's
         twin, 2026-10-15: read from a moving HEAD, this plant became the
         fix itself once the fold landed and W_head_red went RED)
  BUILD  the shipped driver and the shipped `gate_report`
  A1     BUILD with the record written a file at a time, in place - what
         moving the scratch alone buys
  A2     BUILD with the scratch lock removed - what the lock buys

Each world is a random sequence of: a complete run, a version bump, a run
killed at a random cell (an exception), a commit SWEEP of the artifacts folder
(as 346b10c did), and a second run of the same tag started from inside a live
one. Every path ever committed under the artifacts folder is scored, commit by
commit and against the final working tree, by the SHIPPED classifier
`architecture.record_change`, plus two run-level defects: a PARTIAL record
(rows without a summary, or a summary whose count disagrees with its rows) and
a summary folding FOREIGN proofs (a worker count other than its own).

REAL-KILL ARM (a child process, TerminateProcess). The in-process kill is an
exception, so every `finally` runs; a real kill runs none and leaves the
publish's temporary on disk. The child is killed while it holds the temporary
(folder, then single file); the folder is swept into a commit; then the next
publish runs with the KILLED child's pid and thread id - Windows reuses pids.
  twin   the shipped `gate_report`
  plant  the crash residue's `gate_report` (pid.tid temporary names, a
         pre-existing one cleared as "this thread's own debris") - loaded from
         the copy kept outside the repository, or skipped if it is absent

SHARING ARM. A reader holds a plain handle (no FILE_SHARE_DELETE) on a file
inside the temporary folder for H seconds while the folder is renamed - "If
Open.File contains open files ... the operation MUST be failed with
STATUS_ACCESS_DENIED" (MS-FSA 2.1.5.15.11). H is drawn short, medium, or past
the whole retry budget. A run's result is LOST when neither the record nor a
scratch copy holds it.
  BUILD  the shipped retry and the unpublished-to-scratch fallback
  A4     no retry
  plant  the residue's single rename, raising when it is refused

CENSUS ARM (CL-235). Planted gates in a throwaway git repository, read by the
shipped `in_place_writers` and by the pre-fold whole-file rule W0:
  C1  a gate naming gate_report keeps one raw write into the artifacts folder
  C2  a declared site's text is edited
  C3  a declared site is removed (the declaration goes stale)
  twins: a write quoted in a comment; a json.dump to sys.stdout; a declared
  site unchanged.
REPLAY. The live tree: no stale declaration; every gate the census counts
beyond `LEGACY_IN_PLACE` is named, with whether its COMMITTED blob counts.

Usage:
    py -3.14 scripts/mc_f66b_scratch_and_sites.py [--seed N ...] [--worlds N]
        [--sharing N] [--residue DIR] [--record PATH]
Without --record the report goes to scratch (`gate_report.write_report`).
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import gate_report                    # noqa: E402
from adaptive_apex.health.checkers.architecture import (            # noqa: E402
    RECORD_LOST, record_change)
from adaptive_apex.research import pool_witness as pw              # noqa: E402

R24 = {
    "red": [
        "HEAD: the committed driver loses committed records (sweep then re-run) and leaves partial records (killed mid-run)",
        "A1: the shipped driver with the record written a file at a time rewrites a committed record on a differing re-run",
        "A2: the shipped driver without the scratch lock lets a second live run fold foreign proofs into the first's summary",
        "REAL-KILL plant: the residue's pid.tid temporary, reused after a real kill and a sweep, deletes committed debris or crashes",
        "SHARING plant: the residue's single folder rename loses a run's result when a reader holds a file inside it",
        "CENSUS C1/C2/C3: a raw write beside gate_report, an edited declared site, a stale declaration",
    ],
    "green": [
        "BUILD: the shipped driver and gate_report over the same worlds, 0 defects",
        "REAL-KILL twin: the shipped gate_report after the same kill, sweep and pid reuse: published whole, debris untouched",
        "SHARING: the shipped retry and scratch fallback lose no run",
        "CENSUS twins: a commented write, a stdout dump and an unchanged declared site count nothing",
    ],
    "same_path": "every design runs the same driver source over the same world operations; a plant "
                 "and its twin differ in one function (the publish, the lock, the temporary's name, "
                 "the retry) or one planted line",
    "seeds": {"fixed": [20261014, 7], "fresh": "the run day"},
}

TAG, RUN_ON, WORKERS = "2026-10-08/rt20", "2026-10-08", 3
CELLS = [(f"I{i:02d}.CC", "1h", "fam") for i in range(10)]
REC_REL = "artifacts/counterfactual/2026-10-08/rt20"
GIT_ENV = {"GIT_AUTHOR_DATE": "2026-10-14T12:00:00", "GIT_COMMITTER_DATE": "2026-10-14T12:00:00",
           "GIT_AUTHOR_NAME": "mc", "GIT_AUTHOR_EMAIL": "mc@x", "GIT_COMMITTER_NAME": "mc",
           "GIT_COMMITTER_EMAIL": "mc@x"}
DEFAULT_RESIDUE = Path(tempfile.gettempdir()) / "claude"   # searched for crash_residue_F66


class Killed(Exception):
    pass


# ----------------------------------------------------------------- worlds

class World:
    def __init__(self, base: Path, name: str):
        self.root = base / name
        self.repo, self.systemp = self.root / "repo", self.root / "systemp"
        self.repo.mkdir(parents=True)
        self.systemp.mkdir()
        self.version, self.pidbase, self.runs = 0, 9000, 0
        self.returned = []                       # summaries the driver returned
        self.git("init", "-q")
        self.git("commit", "-q", "--allow-empty", "-m", "root")

    def git(self, *a) -> str:
        r = subprocess.run(["git", "-c", "core.autocrlf=false", *a], cwd=self.repo,
                           capture_output=True, env=git_env.scrubbed(**GIT_ENV))
        return r.stdout.decode("utf-8", "replace")

    def sweep(self):
        if (self.repo / "artifacts").exists():
            self.git("add", "-A", "artifacts")
        self.git("commit", "-q", "--allow-empty", "-m", "sweep")


def committed_losses(w: World) -> list:
    """Every artifacts path a commit held, compared with each later commit
    and with the final working tree by the shipped `record_change`."""
    shas = w.git("rev-list", "--reverse", "HEAD").split()
    states = []
    for s in shas:
        files = {}
        for p in w.git("ls-tree", "-r", "--name-only", s, "--", "artifacts").split("\n"):
            if p:
                files[p] = subprocess.run(["git", "show", f"{s}:{p}"], cwd=w.repo,
                                          capture_output=True, env=git_env.scrubbed()).stdout
        states.append(files)
    wt = {}
    art = w.repo / "artifacts"
    if art.exists():
        for f in art.rglob("*"):
            if f.is_file():
                wt[f.relative_to(w.repo).as_posix()] = f.read_bytes()
    states.append(wt)
    lost = set()
    for i, st in enumerate(states[:-1]):
        nxt = states[i + 1]
        for p, b in st.items():
            v, _ = record_change(b, nxt.get(p), p)
            if v in RECORD_LOST:
                lost.add((p, v))
    return sorted(lost)


def partial_records(w: World) -> list:
    out = []
    art = w.repo / "artifacts" / "counterfactual"
    if not art.exists():
        return out
    for d in [p for p in art.rglob("*") if p.is_dir()] + [art]:
        rows, summ = d / "rows.jsonl", d / "summary.json"
        if rows.exists() and not summ.exists():
            out.append(f"{d.name}: rows without a summary")
        elif rows.exists() and summ.exists():
            try:
                s = json.loads(summ.read_text(encoding="utf-8"))
            except ValueError:
                out.append(f"{d.name}: a torn summary")
                continue
            n = sum(1 for l in rows.read_text(encoding="utf-8").splitlines() if l.strip())
            if (s.get("tally") or {}).get("judged") != n:
                out.append(f"{d.name}: summary counts {(s.get('tally') or {}).get('judged')}, rows {n}")
    return out


def foreign(w: World) -> list:
    return [s.get("isolation", {}).get("workers") for s in w.returned
            if (s.get("isolation") or {}).get("workers") != WORKERS]


# ------------------------------------------------------------- the driver

STATE = types.SimpleNamespace(pid=0, scratch={}, hook=None, world=None)


class SerialPool:
    def __init__(self, n, initializer=None, initargs=()):
        self.pids = [STATE.world.pidbase + k for k in range(n)]
        STATE.world.pidbase += 10
        self.init, self.args = initializer, initargs

    def __enter__(self):
        for p in self.pids:
            STATE.pid = p
            self.init(*self.args)
        return self

    def __exit__(self, *a):
        return False

    def imap(self, fn, cells, chunksize=1):
        for i, c in enumerate(cells):
            STATE.pid = self.pids[i % len(self.pids)]
            yield fn(c)


def stub_init(scratch_dir, cost, tag, run_on):
    STATE.scratch[STATE.pid] = scratch_dir
    pw.write_proof(scratch_dir, {"pid": STATE.pid, "proven": True})
    d = Path(scratch_dir) / "loop_state"
    d.mkdir(parents=True, exist_ok=True)
    (d / "bg_regime_dials.json").write_text(json.dumps({"pid": STATE.pid}), encoding="utf-8")


def stub_one(cell):
    pid, d = STATE.pid, Path(STATE.scratch[STATE.pid])
    with open(d / f"scratch_pool_{pid}.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"event": "REGISTERED", "trial_id": f"CF-{cell[0]}", "date": RUN_ON}) + "\n")
    pw.write_proof(d, {"pid": pid, "proven": True})
    if STATE.hook:
        STATE.hook(cell)
    v = STATE.world.version
    return "judged_fail", {"cell": list(cell), "v": v, "verdict": f"fail@v{v}"}


#: The commit this fold was built on: its re-judge is the defect the HEAD
#: plant must carry. Pinned, never `HEAD`, which became the fix at 56a62ae.
PRE_FOLD = "6868339"


def head_source() -> str:
    r = subprocess.run(["git", "show", f"{PRE_FOLD}:scripts/counterfactual_cost_rejudge.py"], cwd=REPO,
                       capture_output=True, check=True, env=git_env.scrubbed())
    return r.stdout.decode("utf-8")


def load_driver(source: str, w: World, name: str):
    path = w.root / f"{name}.py"
    path.write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(f"drv_{name}_{id(w)}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.REPO = w.repo
    mod.Pool, mod._init_worker, mod._one_cell = SerialPool, stub_init, stub_one
    mod.candidate_cells = lambda cost, effects: list(CELLS)
    return mod


def _plain_set(files, directory):
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    for n, t in files.items():
        (d / n).write_text(t, encoding="utf-8")
    return {"status": "published", "scratch": None}


def _start_unlocked(self):
    if self.path.exists():
        shutil.rmtree(self.path)
    self.path.mkdir(parents=True)
    return self.path


@contextlib.contextmanager
def patched(w: World, design: str):
    saved = (gate_report.REPO, gate_report.ARTIFACTS, tempfile.tempdir, gate_report.write_record_set,
             gate_report.ScratchRun.start, sys.modules.get("loop_background"))
    gate_report.REPO, gate_report.ARTIFACTS = w.repo, w.repo / "artifacts"
    tempfile.tempdir = str(w.systemp)
    sys.modules["loop_background"] = types.SimpleNamespace(EFFECTS={})
    if design == "A1":
        gate_report.write_record_set = _plain_set
    if design == "A2":
        gate_report.ScratchRun.start = _start_unlocked
    STATE.world, STATE.hook = w, None
    try:
        yield
    finally:
        (gate_report.REPO, gate_report.ARTIFACTS, tempfile.tempdir, gate_report.write_record_set,
         gate_report.ScratchRun.start, lb) = saved
        if lb is None:
            sys.modules.pop("loop_background", None)
        else:
            sys.modules["loop_background"] = lb


def _run(mod, w: World):
    w.runs += 1
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        s = mod.rejudge(20.0, TAG, None, RUN_ON, WORKERS)
    w.returned.append(s)
    return s


def play(mod, w: World, ops, rng: random.Random) -> dict:
    events = []
    for op in ops:
        STATE.hook = None
        if op == "run":
            _run(mod, w)
        elif op == "bump":
            w.version += 1
        elif op == "sweep":
            w.sweep()
        elif op == "kill":
            k = rng.randrange(len(CELLS))

            def die(cell, k=k):
                if cell == CELLS[k]:
                    raise Killed()
            STATE.hook = die
            try:
                _run(mod, w)
            except Killed:
                events.append("killed")
        elif op == "nested":
            k, fired = rng.randrange(len(CELLS)), []

            def second(cell, k=k):
                if cell == CELLS[k] and not fired:
                    fired.append(1)
                    STATE.hook = None
                    saved_pid = STATE.pid
                    try:
                        _run(mod, w)
                        events.append("second run ran")
                    except gate_report.ScratchBusy:
                        events.append("second run refused")
                    except Exception as e:           # noqa: BLE001 - HEAD's collisions
                        events.append(f"second run raised {type(e).__name__}")
                    finally:
                        STATE.pid, STATE.hook = saved_pid, second
            STATE.hook = second
            _run(mod, w)
    return {"events": events}


def random_ops(rng: random.Random) -> list:
    ops = ["run"]
    for _ in range(rng.randint(4, 8)):
        r = rng.random()
        ops += (["sweep"] if r < 0.30 else ["bump", "run"] if r < 0.50 else ["run"] if r < 0.62
                else ["kill"] if r < 0.80 else ["nested"] if r < 0.92 else ["bump"])
    return ops + ["sweep"]


def arm_writer(seed: int, worlds: int, base: Path) -> dict:
    head, shipped = head_source(), (REPO / "scripts" / "counterfactual_cost_rejudge.py").read_text(encoding="utf-8")
    out = {}
    for design, src in (("HEAD", head), ("BUILD", shipped), ("A1", shipped), ("A2", shipped)):
        rng_ops = random.Random(seed)
        bad, lost_n, partial_n, foreign_n, examples = 0, 0, 0, 0, []
        for i in range(worlds):
            ops = random_ops(rng_ops)
            w = World(base, f"s{seed}_{i}_{design}")
            with patched(w, design):
                mod = load_driver(src, w, design)
                ev = play(mod, w, ops, random.Random(seed * 1000 + i))
            lost, part, fo = committed_losses(w), partial_records(w), foreign(w)
            if lost or part or fo:
                bad += 1
                if len(examples) < 3:
                    examples.append({"world": i, "ops": ops, "lost": lost[:4], "partial": part[:3],
                                     "foreign_workers": fo[:3], "events": ev["events"][:4]})
            lost_n, partial_n, foreign_n = lost_n + len(lost), partial_n + len(part), foreign_n + len(fo)
        out[design] = {"worlds": worlds, "defective": bad, "lost": lost_n, "partial": partial_n,
                       "foreign": foreign_n, "examples": examples}
    return out


# ---------------------------------------------------------- real kill

CHILD = r'''
import importlib.util, json, os, sys, tempfile, threading, time
from pathlib import Path
gr_path, repo, systemp, kind, marker = sys.argv[1:6]
sys.path.insert(0, sys.argv[6])
spec = importlib.util.spec_from_file_location("gr_child", gr_path)
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
g.REPO, g.ARTIFACTS = Path(repo), Path(repo) / "artifacts"
tempfile.tempdir = systemp
print(json.dumps({"pid": os.getpid(), "tid": threading.get_ident()}), flush=True)
def hang(*a, **k):
    Path(marker).write_text("x"); time.sleep(300)
os.rename = hang; os.link = hang
d = Path(repo) / "artifacts" / "counterfactual" / "2026-10-08" / "rt20"
if kind == "folder":
    g.write_record_set({"rows.jsonl": "r1\n", "summary.json": "{\"v\": 1}"}, d)
else:
    g.write_record("{\"v\": 1}", d / "summary.json")
'''


def _load_gr(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@contextlib.contextmanager
def _as_pid(pid: int, tid: int):
    real_pid, real_tid = os.getpid, threading.get_ident
    os.getpid, threading.get_ident = (lambda: pid), (lambda: tid)
    try:
        yield
    finally:
        os.getpid, threading.get_ident = real_pid, real_tid


def real_kill(gr_path: Path, kind: str, base: Path, name: str) -> dict:
    w = World(base, name)
    marker = w.root / "marker"
    child = w.root / "child.py"
    child.write_text(CHILD, encoding="utf-8")
    p = subprocess.Popen([sys.executable, str(child), str(gr_path), str(w.repo), str(w.systemp),
                          kind, str(marker), str(REPO)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    ident = json.loads(p.stdout.readline().decode("utf-8"))
    for _ in range(600):
        if marker.exists():
            break
        time.sleep(0.05)
    held = marker.exists()
    p.kill()                                    # TerminateProcess: no finally runs
    p.wait()
    rec = w.repo / REC_REL
    parent = rec.parent
    debris = sorted(x.relative_to(parent).as_posix() for x in parent.rglob("*.partial")
                    ) if parent.exists() else []
    w.sweep()                                   # the debris is committed, as 346b10c would have
    g = _load_gr(gr_path, f"gr_{name}")
    g.REPO, g.ARTIFACTS = w.repo, w.repo / "artifacts"
    saved_tmp, tempfile.tempdir = tempfile.tempdir, str(w.systemp)
    outcome, err = None, None
    try:
        with _as_pid(ident["pid"], ident["tid"]), contextlib.redirect_stderr(io.StringIO()):
            if kind == "folder":
                outcome = g.write_record_set({"rows.jsonl": "r2\n", "summary.json": "{\"v\": 2}"}, rec)["status"]
            else:
                outcome = str(g.write_record("{\"v\": 2}", rec / "summary.json"))
    except Exception as e:                      # noqa: BLE001 - the plant may crash
        err = f"{type(e).__name__}: {e}"[:200]
    finally:
        tempfile.tempdir = saved_tmp
    w.sweep()
    lost = committed_losses(w)
    whole = (kind == "folder" and (rec / "rows.jsonl").exists() and (rec / "summary.json").exists()) or \
            (kind == "file" and (rec / "summary.json").exists()
             and (rec / "summary.json").read_text(encoding="utf-8").strip().startswith("{"))
    return {"held_temporary_when_killed": held, "debris": debris, "outcome": outcome, "error": err,
            "lost": lost, "published_whole": whole,
            "defect": bool(lost or err or not whole)}


def find_residue(arg) -> Path:
    if arg:
        p = Path(arg) / "adaptive_apex" / "governance" / "gate_report.py"
        return p if p.exists() else None
    for p in DEFAULT_RESIDUE.rglob("crash_residue_F66/adaptive_apex/governance/gate_report.py"):
        return p
    return None


def arm_real_kill(base: Path, residue) -> dict:
    shipped = REPO / "adaptive_apex" / "governance" / "gate_report.py"
    out = {}
    for kind in ("folder", "file"):
        out[f"twin_{kind}"] = real_kill(shipped, kind, base, f"rk_twin_{kind}")
        out[f"plant_{kind}"] = (real_kill(residue, kind, base, f"rk_plant_{kind}") if residue
                                else {"skipped": "the crash residue copy is absent", "defect": None})
    return out


# ------------------------------------------------------------- sharing

def sharing_trial(g, design: str, d: Path, hold: float) -> str:
    files = {"rows.jsonl": "x" * 200000 + "\n", "summary.json": "{\"v\": 1}"}
    real_rename, ready, release = os.rename, threading.Event(), threading.Event()
    state = {"first": True, "thread": None}

    def holder(path):
        with open(path, "rb"):
            ready.set()
            release.wait(hold)

    def renamer(src, dst, *a, **k):
        if state["first"]:
            state["first"] = False
            t = threading.Thread(target=holder, args=(Path(src) / "rows.jsonl",))
            t.start()
            ready.wait(5)
            state["thread"] = t
        return real_rename(src, dst, *a, **k)
    os.rename = renamer
    saved = getattr(g, "FOLDER_RENAME_DELAYS_S", None)
    if design == "A4":
        g.FOLDER_RENAME_DELAYS_S = (0.0,)
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            r = g.write_record_set(files, d)
        st = r["status"]
        if st == "published" and (d / "rows.jsonl").exists():
            res = "published"
        elif r.get("scratch") and (Path(r["scratch"]) / "rows.jsonl").exists():
            res = "unpublished_in_scratch"
        else:
            res = "lost"
    except Exception:                            # noqa: BLE001 - the plant raises
        res = "lost"
    finally:
        os.rename = real_rename
        if saved is not None:
            g.FOLDER_RENAME_DELAYS_S = saved
        if state["thread"] is not None:
            state["thread"].join()
    return res


def arm_sharing(seed: int, n: int, base: Path, residue) -> dict:
    rng = random.Random(seed)
    holds = []
    for _ in range(n):
        r = rng.random()
        holds.append(rng.uniform(0.0, 0.05) if r < 0.5 else rng.uniform(0.1, 2.0) if r < 0.85
                     else rng.uniform(6.0, 7.0))
    # Two holds past the whole retry budget, always: the first run of this arm
    # drew none in ten, so the build's unpublished-to-scratch path went untested
    # and its GREEN said nothing about it (research note section 5).
    holds += [sum(gate_report.FOLDER_RENAME_DELAYS_S) + 1.0, sum(gate_report.FOLDER_RENAME_DELAYS_S) + 1.5]
    designs = [("BUILD", gate_report), ("A4", gate_report)]
    if residue:
        designs.append(("plant", _load_gr(residue, "gr_residue_sharing")))
    out = {"holds_s": [round(h, 3) for h in holds]}
    for name, g in designs:
        w = World(base, f"sh_{name}")
        g.REPO, g.ARTIFACTS = w.repo, w.repo / "artifacts"
        saved_tmp, tempfile.tempdir = tempfile.tempdir, str(w.systemp)
        counts = {"published": 0, "unpublished_in_scratch": 0, "lost": 0}
        try:
            for i, h in enumerate(holds):
                counts[sharing_trial(g, name, w.repo / "artifacts" / "counterfactual" / f"rt{i}", h)] += 1
        finally:
            tempfile.tempdir = saved_tmp
            g.REPO, g.ARTIFACTS = REPO, REPO / "artifacts"
        out[name] = counts
    return out


# -------------------------------------------------------------- census

def w0(source: str) -> bool:
    """The pre-fold rule: the whole file, exempt the moment it names gate_report."""
    return "artifacts" in source and bool(gate_report._WRITES.search(source)) and "gate_report" not in source


CENSUS_GATES = {
    "mc_c1.py": 'from adaptive_apex.governance import gate_report\n'
                'gate_report.write_record(t, "artifacts/c1/result.json")\n'
                'open("artifacts/c1/extra.json", "w").write(t)\n',
    "mc_c2.py": 'from adaptive_apex.governance import gate_report\n'
                '# artifacts/c2 is the record\n'
                'Path(tmp, "w.json").write_text(t, encoding="utf-8")  # now points elsewhere\n',
    "mc_c3.py": 'from adaptive_apex.governance import gate_report\n'
                'gate_report.write_record(t, "artifacts/c3/result.json")\n',
    "mc_t1.py": 'from adaptive_apex.governance import gate_report\n'
                '# was: open("artifacts/t1.json", "w") - struck, history\n'
                'gate_report.write_record(t, "artifacts/t1.json")\n',
    "mc_t2.py": 'import json, sys\n'
                '"""Output: artifacts/t2.json (redirected by hand)."""\n'
                'json.dump(res, sys.stdout, indent=1)\n',
    "mc_t3.py": 'from adaptive_apex.governance import gate_report\n'
                '# artifacts/t3 is the record\n'
                'Path(tmp, "w.json").write_text(t, encoding="utf-8")\n',
}
CENSUS_DECL = {
    "mc_c2.py": {'Path(tmp, "w.json").write_text(t, encoding="utf-8")': "a temp world"},
    "mc_c3.py": {'open("artifacts/c3/old.json", "w").write(t)': "a site since removed"},
    "mc_t3.py": {'Path(tmp, "w.json").write_text(t, encoding="utf-8")': "a temp world"},
}


def arm_census(base: Path) -> dict:
    r = base / "census"
    (r / "scripts").mkdir(parents=True)
    for n, s in CENSUS_GATES.items():
        (r / "scripts" / n).write_text(s, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=r, env=git_env.scrubbed())
    subprocess.run(["git", "add", "-A"], cwd=r, env=git_env.scrubbed())
    saved = gate_report.NON_RECORD_SITES
    gate_report.NON_RECORD_SITES = CENSUS_DECL
    try:
        counted = set(gate_report.in_place_writers(r))
        stale = gate_report.stale_site_declarations(r)
    finally:
        gate_report.NON_RECORD_SITES = saved
    old = {n for n, s in CENSUS_GATES.items() if w0(s)}
    plants = {"C1_raw_write_beside_gate_report": "mc_c1.py" in counted,
              "C2_edited_declared_site": "mc_c2.py" in counted,
              "C3_stale_declaration": any(x.startswith("mc_c3.py") for x in stale)}
    twins = {"commented_write_counts_nothing": "mc_t1.py" not in counted,
             "stdout_dump_counts_nothing": "mc_t2.py" not in counted,
             "unchanged_declared_site_counts_nothing": "mc_t3.py" not in counted
                                                        and not any(x.startswith("mc_t3.py") for x in stale)}
    return {"counted": sorted(counted), "stale": stale, "w0_counted": sorted(old),
            "w0_misses_C1": "mc_c1.py" not in old, "w0_counts_stdout_twin": "mc_t2.py" in old,
            "plants_red": plants, "twins_green": twins}


def arm_replay() -> dict:
    """The live tree, read for THIS FOLD'S claims only: no declaration is
    stale, and no gate it migrated or declared is in the census. A gate
    another session commits or edits while this runs is NAMED - with the
    commit that brought it, or as an uncommitted working copy - and left to
    `tests/test_artifact_records.py`'s backlog test, which is that gate's
    owner's to answer. The first form of this arm gave its verdict on the
    whole census, so two gates F73 committed mid-run turned a record of this
    fold RED (research note section 5): the CL-156 hermeticity defect, inside
    the gate meant to check this."""
    now = set(gate_report.in_place_writers(REPO))
    extra = sorted(now - gate_report.LEGACY_IN_PLACE)
    named = {}
    for n in extra:
        blob = subprocess.run(["git", "show", f"HEAD:scripts/{n}"], cwd=REPO, capture_output=True, env=git_env.scrubbed()
                              ).stdout.decode("utf-8", "replace")
        at_head = bool(blob) and "artifacts" in blob and any(
            t not in gate_report.NON_RECORD_SITES.get(n, {}) for _, t in gate_report.write_sites(blob))
        if at_head:
            sha = subprocess.run(["git", "log", "-1", "--format=%h", "--", f"scripts/{n}"], cwd=REPO,
                                 capture_output=True, text=True, env=git_env.scrubbed()).stdout.strip()
            named[n] = f"its COMMITTED blob counts: a joiner, last committed at {sha}"
        else:
            named[n] = "counted only in its working copy: another session's uncommitted edit"
    mine = set(gate_report.MIGRATED_F66B) | set(gate_report.NON_RECORD_SITES)
    stale = gate_report.stale_site_declarations(REPO)
    return {"census": len(now), "legacy": len(gate_report.LEGACY_IN_PLACE),
            "left_backlog": sorted(gate_report.LEGACY_IN_PLACE - now), "extra": named,
            "this_folds_gates_counted": sorted(now & mine), "stale_declarations": stale,
            "held": not stale and not (now & mine)}


# ---------------------------------------------------------------- main

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=30)
    ap.add_argument("--sharing", type=int, default=24)
    ap.add_argument("--residue", default=None)
    ap.add_argument("--record")
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    residue = find_residue(a.residue)
    base = Path(tempfile.mkdtemp(prefix="mc_f66b_"))
    res = {"seeds": seeds, "worlds": a.worlds, "residue_plant": str(residue) if residue else None}
    try:
        res["writer"] = {str(s): arm_writer(s, a.worlds, base) for s in seeds}
        res["real_kill"] = arm_real_kill(base, residue)
        res["sharing"] = arm_sharing(seeds[0], a.sharing, base, residue)
        res["census"] = arm_census(base)
        res["replay"] = arm_replay()
    finally:
        shutil.rmtree(base, ignore_errors=True)
    wr = res["writer"].values()
    rk, sh, ce = res["real_kill"], res["sharing"], res["census"]
    ok = {
        "W_build_clean": all(x["BUILD"]["defective"] == 0 for x in wr),
        "W_head_red": all(x["HEAD"]["defective"] > 0 for x in wr),
        "W_a1_red": all(x["A1"]["defective"] > 0 for x in wr),
        "W_a2_red": all(x["A2"]["defective"] > 0 for x in wr),
        "K_twins_green": not rk["twin_folder"]["defect"] and not rk["twin_file"]["defect"]
                         and rk["twin_folder"]["held_temporary_when_killed"],
        "K_plants_red": (residue is None) or (bool(rk["plant_folder"]["defect"])
                                              and bool(rk["plant_file"]["defect"])),
        "S_build_loses_nothing": sh["BUILD"]["lost"] == 0 and sh["BUILD"]["unpublished_in_scratch"] >= 2,
        "K_twins_left_debris": bool(rk["twin_folder"]["debris"]) and bool(rk["twin_file"]["debris"]),
        "S_a4_publishes_less": sh["A4"]["published"] < sh["BUILD"]["published"],
        "S_plant_red": (residue is None) or sh["plant"]["lost"] > 0,
        "C_plants_red": all(ce["plants_red"].values()) and ce["w0_misses_C1"],
        "C_twins_green": all(ce["twins_green"].values()),
        "R_replay_held": res["replay"]["held"],
    }
    res["ok"] = ok
    res["verdict"] = "GREEN" if all(ok.values()) else "RED"
    line = (f"{res['verdict']} - " + "; ".join(
        f"seed {s}: BUILD {x['BUILD']['defective']}/{a.worlds}, HEAD {x['HEAD']['defective']}, "
        f"A1 {x['A1']['defective']}, A2 {x['A2']['defective']}" for s, x in res["writer"].items())
        + f"; real-kill twins {'ok' if ok['K_twins_green'] else 'FAIL'}, plants "
        + ("skipped" if residue is None else 'red' if ok['K_plants_red'] else 'NOT red')
        + f"; sharing BUILD {sh['BUILD']}, A4 {sh['A4']}" + (f", plant {sh['plant']}" if residue else "")
        + f"; census plants {'red' if ok['C_plants_red'] else 'NOT red'}, twins "
        + f"{'green' if ok['C_twins_green'] else 'NOT green'}; replay {res['replay']['census']} vs "
        + f"{res['replay']['legacy']} {'held' if ok['R_replay_held'] else 'NOT held'}"
        + (f" (named, not this fold's: {', '.join(res['replay']['extra'])})" if res['replay']['extra'] else "")
        + f"; plants run: writer 3 designs x {len(seeds)} seeds, real-kill "
        + ("0" if residue is None else "2") + f", sharing {2 if residue else 1}, census 3")
    print(line)
    print("failed:", [k for k, v in ok.items() if not v])
    out = gate_report.write_report(res, "mc_f66b_scratch_and_sites", record=a.record)
    print("report:", out)
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
