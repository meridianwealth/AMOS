"""CL-167 / cluster F58-TRACKED-LIVE-STORES — which live stores under `data/`
does git track, what does a whole-tree git operation do to them, and what
would each remedy cost?

THE GAP, NAMED BEFORE ANY BUILD (R3). Live append-only stores under `data/`
are TRACKED, so a whole-tree `git stash`, `git checkout -- .` or
`git reset --hard` in this shared tree rewinds them to HEAD while the daemons
that own them keep appending. Where a store is a dedup or progress memory the
rewind re-admits work already done (measured once: the 2026-10-03 stash took
`data/runs/runs.jsonl` from 6 rows to 3 and the executor walked a VERIFIED
run again — ledger addendum 660). F52 protected the executor only.

THIS SCRIPT BUILDS NOTHING IN THE ESTATE. It is research evidence, read-only
on every existing file, writing only under `artifacts/cl167_2026-10-09/`:

  census     every tracked file under data/ — size, rows now and at HEAD,
             append-only or rewritten, commits in 30 days, rows a day,
             which standing process's import closure names it, and how often
             the ledger, CLAUDE.md, the tests, the health package and the
             vault register cite it.
  simulate   four remedies break-tested in THROWAWAY repos under the system
             temp folder (never this tree): (a) untrack + snapshot commits,
             (b) keep tracked + a shrank detector, (c) split, (d) stores
             outside the tree. A seeded simulated daemon appends to a dedup
             store and an evidence log while a stash, a `checkout -- .` and a
             `reset --hard` run against the throwaway repo; measured: rows
             lost, work re-done, evidence a clone can no longer see, and
             whether a detector caught it.

Run:  py -3.14 scripts/mc_cl167_live_stores.py census
      py -3.14 scripts/mc_cl167_live_stores.py simulate --seed 167
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
from adaptive_apex.governance import git_env  # noqa: E402
OUT = REPO / "artifacts" / "cl167_2026-10-09"
TODAY = dt.date(2026, 10, 9)          # threaded, never the wall clock in a decision


def git(*args, cwd=REPO, check=True, inp=None) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                       input=inp, text=True, encoding="utf-8", errors="replace", env=git_env.scrubbed())
    if check and r.returncode != 0:
        raise RuntimeError(f"git {args}: {r.stderr.strip()}")
    return r.stdout


# ------------------------------------------------------------------ census

ROW_EXT = (".jsonl", ".log", ".csv", ".txt", ".md")
DEDUP_NAME = re.compile(r"processed|seen|progress|offset|cursor|done|pool|"
                        r"nonce|state|dedup|claims|registry|queue|trusted_prefix", re.I)


def blob_texts(specs):
    """{spec: text|None} for 'rev:path' specs, one git cat-file batch."""
    if not specs:
        return {}
    p = subprocess.Popen(["git", "cat-file", "--batch"], cwd=REPO,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=git_env.scrubbed())
    out = {}
    data_in = ("\n".join(specs) + "\n").encode()
    res, _ = p.communicate(data_in)
    i = 0
    for spec in specs:
        nl = res.index(b"\n", i)
        header = res[i:nl].decode()
        i = nl + 1
        if header.endswith("missing"):
            out[spec] = None
            continue
        size = int(header.split()[-1])
        out[spec] = res[i:i + size]
        i += size + 1
    return out


def nrows(b) -> int:
    if b is None:
        return 0
    return b.count(b"\n") + (1 if b and not b.endswith(b"\n") else 0)


def norm(b: bytes) -> bytes:
    return b.replace(b"\r\n", b"\n")


def closures():
    """entry group -> set of repo-relative files in its import closure."""
    sys.path.insert(0, str(REPO))
    sys.path.insert(0, str(REPO / "scripts"))
    from adaptive_apex.health.loop_stages import closure_files
    import daemon_manager
    groups = {f"daemon:{k}": [v[0][0]] for k, v in daemon_manager.LOOPS.items()}
    groups["sched:health_nightly"] = ["scripts/run_health_checker.py"]
    groups["sched:health_watcher"] = ["scripts/run_health_watcher.py"]
    logs = {v[1]: f"daemon:{k}" for k, v in daemon_manager.LOOPS.items()}
    logs["data/health/runner.log"] = "sched:health_nightly"
    logs["data/health/watcher.log"] = "sched:health_watcher"
    logs["data/health/bridge_run.log"] = "sched:bridge (charter repo)"
    out = {}
    for g, entries in groups.items():
        try:
            out[g] = closure_files(str(REPO), entries)
        except Exception as e:                       # noqa: BLE001
            out[g] = []
            print("closure failed", g, e)
    return out, logs


def census() -> dict:
    tracked = [l for l in git("ls-files", "data").splitlines() if l]
    head = blob_texts([f"HEAD:{p}" for p in tracked])
    # commit history per file, one pass
    hist = collections.defaultdict(list)
    sha = date = None
    for line in git("log", "--format=@@%H %cs", "--name-only", "--", "data").splitlines():
        if line.startswith("@@"):
            sha, date = line[2:].split()
        elif line.strip():
            hist[line.strip()].append((sha, date))
    since = (TODAY - dt.timedelta(days=30)).isoformat()
    old_specs = {}
    for p in tracked:
        recent = [h for h in hist.get(p, []) if h[1] >= since]
        if recent:
            old_specs[p] = (f"{recent[-1][0]}:{p}", recent[-1][1])
    old = blob_texts([s for s, _ in old_specs.values()])

    # citations
    def read(p):
        try:
            return Path(p).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
    ledger = read(REPO / "MILESTONE_LEDGER.md")
    claude = read(REPO / "CLAUDE.md")
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    from adaptive_apex.governance.vault_path import vault_file
    vault = read(vault_file("05-build", "open-items.md"))
    tests = "\n".join(read(f) for f in (REPO / "tests").glob("*.py"))
    health = "\n".join(read(f) for f in (REPO / "adaptive_apex/health").rglob("*.py"))
    code = {str(f.relative_to(REPO)).replace("\\", "/"): read(f)
            for root in ("adaptive_apex", "scripts", "tools")
            for f in (REPO / root).rglob("*.py")}

    clos, logs = closures()
    clos_sets = {g: {os.path.relpath(f, REPO).replace("\\", "/") for f in fs}
                 for g, fs in clos.items()}
    rows = []
    for p in tracked:
        fp = REPO / p
        base = os.path.basename(p)
        exists = fp.exists()
        cur = fp.read_bytes() if exists else None
        hb = head.get(f"HEAD:{p}")
        ext = os.path.splitext(p)[1]
        st = fp.stat() if exists else None
        mtime = dt.datetime.fromtimestamp(st.st_mtime).date().isoformat() if st else None
        r_now, r_head = nrows(cur), nrows(hb)
        differs = (cur is not None and hb is not None and norm(cur) != norm(hb))
        if cur is None or hb is None:
            shape = "missing"
        elif not differs:
            shape = "unchanged"
        elif norm(cur).startswith(norm(hb)):
            shape = "append"
        else:
            shape = "rewrite"
        rate = None
        if p in old_specs and ext in ROW_EXT:
            spec, d0 = old_specs[p]
            days = max((TODAY - dt.date.fromisoformat(d0)).days, 1)
            rate = round((r_now - nrows(old.get(spec))) / days, 1)
        h = hist.get(p, [])
        c30 = sum(1 for x in h if x[1] >= since)
        # who names it: closures whose files carry the basename or path literal
        namers = [f for f, t in code.items() if base in t]
        groups = sorted({g for g, s in clos_sets.items() if any(n in s for n in namers)})
        if p in logs:
            groups = sorted(set(groups) | {logs[p]})
        cit = {"ledger": ledger.count(p) + (ledger.count(base) if len(base) > 12 else 0),
               "claude_md": claude.count(p) + (claude.count(base) if len(base) > 12 else 0),
               "tests": tests.count(base), "health_pkg": health.count(base),
               "vault_register": vault.count(base)}
        top = p.split("/")[1] if p.count("/") >= 2 else "(root)"
        rows.append({
            "path": p, "dir": top, "ext": ext, "bytes": st.st_size if st else 0,
            "mtime": mtime, "rows_now": r_now, "rows_head": r_head,
            "uncommitted_rows": (r_now - r_head) if shape == "append" else None,
            "shape_vs_head": shape, "commits_30d": c30, "commits_all": len(h),
            "rows_per_day_30d": rate, "named_by_groups": groups,
            "named_by_files": sorted(namers)[:6], "named_by_count": len(namers),
            "citations": cit, "dedup_name_hint": bool(DEDUP_NAME.search(base)),
        })
    return {"measured_on": TODAY.isoformat(), "head": git("rev-parse", "HEAD").strip(),
            "tracked_files": len(tracked), "rows": rows}


# ------------------------------------------------------------- simulation

class Daemon(threading.Thread):
    """A seeded stand-in for a loop: each tick it reads its DEDUP store
    (the set of job ids already done), does the next job not in it, appends
    the id to the dedup store and an evidence row to its log. A job done
    twice is RE-RUN WORK — what the executor did on 2026-10-03."""

    def __init__(self, dedup: Path, log: Path, jobs, seed: int, tick: float):
        super().__init__(daemon=True)
        self.dedup, self.log, self.jobs = dedup, log, list(jobs)
        self.rng, self.tick = random.Random(seed), tick
        self.executions = collections.Counter()
        self.stop_flag = threading.Event()
        self.errors = 0

    def _done(self):
        try:
            return {json.loads(l)["job"] for l in self.dedup.read_text().splitlines() if l.strip()}
        except (OSError, ValueError):
            return set()

    def _append(self, path: Path, row: dict):
        for _ in range(20):
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "a", encoding="utf-8", newline="\n") as fh:
                    fh.write(json.dumps(row) + "\n")
                return
            except OSError:
                self.errors += 1
                time.sleep(0.01)

    def run(self):
        while not self.stop_flag.is_set():
            done = self._done()
            todo = [j for j in self.jobs if j not in done]
            if not todo:
                time.sleep(self.tick)
                continue
            j = todo[0]
            self.executions[j] += 1
            self._append(self.dedup, {"job": j})
            self._append(self.log, {"job": j, "noise": self.rng.random()})
            time.sleep(self.tick * (0.5 + self.rng.random()))


def sh(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=git_env.scrubbed())


def make_repo(root: Path, layout: str):
    """A throwaway repo with one dedup store and one evidence log, laid out
    per option. Returns (dedup path, log path, snapshot fn or None)."""
    root.mkdir(parents=True)
    sh(root, "init", "-q")
    sh(root, "config", "user.email", "sim@example.invalid")
    sh(root, "config", "user.name", "sim")
    sh(root, "config", "core.autocrlf", "false")
    (root / "code.py").write_text("print('x')\n")
    sh(root, "add", "code.py")
    sh(root, "commit", "-qm", "code only")
    sh(root, "branch", "old")          # a branch whose tree has no data/, as master here
    data = root / "data"
    if layout == "d":
        live = root.parent / (root.name + "_live")       # outside the tree
    elif layout == "c":
        live = data / "live"                             # ignored live half
    else:
        live = data
    dedup, log = live / "processed.jsonl", live / "evidence.jsonl"
    live.mkdir(parents=True, exist_ok=True)
    for i in range(20):                                 # committed history
        with dedup.open("a") as fh:
            fh.write(json.dumps({"job": f"j{i:04d}"}) + "\n")
        with log.open("a") as fh:
            fh.write(json.dumps({"job": f"j{i:04d}", "noise": 0}) + "\n")
    if layout == "a":
        (root / ".gitignore").write_text("data/processed.jsonl\ndata/evidence.jsonl\n")
    elif layout == "c":
        # dedup memory and the live evidence log out of git; the TRACKED
        # evidence path keeps its name and is written only by the committer
        (root / ".gitignore").write_text("data/live/\n")
        shutil.copyfile(log, data / "evidence.jsonl")
    sh(root, "add", "-A")
    sh(root, "commit", "-qm", "init")

    def snapshot(tag: str):
        """(a)/(d): the committer copies the live store to a dated, hashed
        file under artifacts/ and commits ONLY that path. (c): it copies the
        live half onto the tracked evidence path and commits only that."""
        b = log.read_bytes()
        if layout == "c":
            rel = "data/evidence.jsonl"
        else:
            rel = f"artifacts/store_snapshots/{tag}/evidence.{hashlib.sha256(b).hexdigest()[:12]}.jsonl"
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(b)
        sh(root, "add", "--", rel)
        sh(root, "commit", "-qm", f"snapshot {tag}", "--", rel)
        return rel
    return dedup, log, (snapshot if layout in ("a", "c", "d") else None)


class ShrankDetector:
    """Option (b)'s detector: a baseline (length + prefix hash) per store,
    PERSISTED to `home/baseline.json` and re-read every poll, exactly as the
    estate's own append-only monitor persists `append_only_snapshots.json`.
    Where `home` is inside the tracked tree the rewind rewinds the baseline
    too; outside, it cannot."""

    def __init__(self, paths, home: Path):
        self.paths, self.home = paths, home
        self.file = home / "baseline.json"
        self.fired = []

    def poll(self):
        try:
            base = json.loads(self.file.read_text())
        except (OSError, ValueError):
            base = {}
        for p in self.paths:
            try:
                b = norm(p.read_bytes())
            except OSError:
                b = b""
            prev = base.get(p.name)
            if prev and (len(b) < prev[0] or hashlib.sha256(b[:prev[0]]).hexdigest() != prev[1]):
                self.fired.append(p.name)
            base[p.name] = (len(b), hashlib.sha256(b).hexdigest())
        self.home.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(base))


def run_case(seed: int, layout: str, op: str, detector_home: str, tick: float):
    tmp = Path(tempfile.mkdtemp(prefix="cl167_"))
    try:
        root = tmp / "repo"
        dedup, log, snap = make_repo(root, layout)
        jobs = [f"j{i:04d}" for i in range(400)]
        d = Daemon(dedup, log, jobs, seed, tick)
        det = None
        if layout == "b":
            home = tmp / "det_outside" if detector_home == "outside" else root / "data" / "health"
            det = ShrankDetector([dedup, log], home)
            det.poll()
            if detector_home == "inside":           # the estate's shape: baseline TRACKED
                sh(root, "add", "--", "data/health/baseline.json")
                sh(root, "commit", "-qm", "baseline", "--", "data/health/baseline.json")
        d.start()
        time.sleep(tick * 40)                         # ~40 rows uncommitted
        if snap:
            snap("before")
        if det:
            det.poll()
        rows_before = nrows(log.read_bytes())
        work_branch = sh(root, "symbolic-ref", "--short", "HEAD").stdout.strip()
        # the hazard: a whole-tree git operation by another session
        if op == "stash":
            r = sh(root, "stash")
            stash_ok = r.returncode == 0
        elif op == "checkout":
            r = sh(root, "checkout", "--", ".")
            stash_ok = r.returncode == 0
        elif op == "reset":
            r = sh(root, "reset", "--hard", "-q")
            stash_ok = r.returncode == 0
        elif op == "stash_all":
            r = sh(root, "stash", "--all")
            stash_ok = r.returncode == 0
        elif op == "switch":
            # the 'WIP: epitaxy pre-switch' shape on record (346b10c): commit
            # everything git will take, then switch to a branch without data/
            sh(root, "add", "-A")
            sh(root, "commit", "-qm", "WIP pre-switch")
            r = sh(root, "checkout", "-q", "old")
            stash_ok = r.returncode == 0
        elif op == "clean_x":
            r = sh(root, "clean", "-xfdq")
            stash_ok = r.returncode == 0
        rows_after_op = nrows(log.read_bytes()) if log.exists() else 0
        time.sleep(tick * 30)                         # the daemon keeps going
        if det:
            det.poll()
        d.stop_flag.set()
        d.join()
        rerun = sum(c - 1 for c in d.executions.values() if c > 1)
        lost_rows = max(rows_before - rows_after_op, 0)
        # what a fresh clone sees of the evidence
        clone = tmp / "clone"
        sh(tmp, "clone", "-q", "--branch", work_branch, str(root), str(clone))
        clone_ev = 0
        live_in_clone = clone / "data" / "evidence.jsonl"
        if live_in_clone.exists():
            clone_ev = nrows(live_in_clone.read_bytes())
        snaps = list((clone / "artifacts" / "store_snapshots").rglob("*.jsonl")) \
            if (clone / "artifacts").exists() else []
        clone_snap_rows = max((nrows(s.read_bytes()) for s in snaps), default=0)
        return {"layout": layout, "op": op, "op_ok": stash_ok, "op_stderr": (r.stderr or "")[:160], "seed": seed,
                "evidence_rows_before_op": rows_before,
                "evidence_rows_lost_by_op": lost_rows,
                "rerun_jobs": rerun,
                "detector_fired": (sorted(set(det.fired)) if det else None),
                "clone_sees_live_rows": clone_ev,
                "clone_sees_snapshot_rows": clone_snap_rows,
                "daemon_write_errors": d.errors}
    finally:
        # git object files are read-only on Windows; ignore_errors alone left
        # 479 throwaway repos behind on the first runs (cleaned by hand)
        def _force(fn, path, _exc):
            os.chmod(path, 0o700)
            fn(path)
        shutil.rmtree(tmp, onexc=_force)


def simulate(seed: int, tick: float, reps: int) -> dict:
    rng = random.Random(seed)
    results = []
    for layout in ("baseline", "a", "b", "c", "d"):
        for op in ("stash", "checkout", "reset", "switch", "stash_all", "clean_x"):
            for _ in range(reps):
                s = rng.randrange(1 << 30)
                lay = "b" if layout == "b" else layout
                if layout == "baseline":
                    res = run_case(s, "baseline", op, "outside", tick)
                    res["layout"] = "baseline (tracked, no detector)"
                else:
                    res = run_case(s, lay, op, "outside", tick)
                results.append(res)
    # the detector-home ablation: a baseline kept INSIDE the tracked tree
    for op in ("stash", "checkout", "reset"):
        for _ in range(reps * 2):
            res = run_case(rng.randrange(1 << 30), "b", op, "inside", tick)
            res["layout"] = "b-inside (detector baseline tracked under data/, as the estate's monitor is)"
            results.append(res)
    return {"seed": seed, "tick_seconds": tick, "reps": reps, "results": results}


# ------------------------------------------------------------ disposition
#
# A RECOMMENDATION, not a ruling: which class each tracked file falls in, by
# rules written down here so a reader can disagree with a rule rather than
# with a vibe. Membership by name was checked against the writers' code for
# the stores named (see the proposal note); a file no rule claims is
# UNCLASSIFIED and is listed, never defaulted.

FIXTURE_DIRS = {"plants", "backtests", "specifications", "infra_validation",
                "markets", "batches", "calibration", "receipts", "research"}
CLASS_RULES = [
    # (class, predicate on the repo-relative path)
    ("K-CONTROL", lambda p: p in {"data/kill_switch.json", "data/live_state.json",
                                  "data/loop_state/sim_kill_switch.json"}),
    ("R-RUNTIME", lambda p: p.startswith("data/daemon/") or "heartbeat" in p
        or p.endswith(("updates_offset.json", "watcher_state.json", "ask_pending.json.last",
                       "alerts/sitting.json"))),
    ("L-LOG", lambda p: p.endswith(".log")),
    ("D-DEDUP+EVIDENCE", lambda p: p in {
        "data/loop_state/bg_progress.jsonl", "data/trials/kc4_pool.jsonl",
        "data/trials/holdout_reservations.jsonl", "data/forward/processed.jsonl",
        "data/tester/loop_progress.jsonl", "data/prospecting/loop_progress.jsonl",
        "data/tester/t1_state.jsonl", "data/runs/runs.jsonl", "data/alerts/outbox.jsonl",
        "data/health/work_orders.jsonl", "data/loop_state/bg_passes.jsonl",
        "data/loop_state/bg_failures.jsonl", "data/compliance/screening_register.jsonl",
        "data/compliance/review_queue.jsonl", "data/compliance/kraken_listing_queue.jsonl",
        "data/forward/lesson_resolutions.jsonl", "data/tester/settled_parks.jsonl",
        "data/tester/t0_frozen.jsonl", "data/tester/registry.jsonl",
        "data/health/closure_chain.jsonl", "data/health/findings.jsonl",
        "data/health/backfill_done.json"}),
    ("M-MEMORY", lambda p: any(k in p for k in (
        "alive_baselines", "alive_last_", "_state.json", "store_invariants.json",
        "append_only_snapshots.json", "append_only_prev/", "authority_ladder.json",
        "productive_baselines.json", "predictive_signals.json", "fix_queue.json",
        "targeting_table.json", "table_k.json", "frontier.json", "bucket_odds_v1.json",
        "screen_buckets.json", "presence_records.json", "decay_flags.json",
        "gate_feedback.json", "bg_data_gate.json", "bg_tier_rerule.json",
        "bg_regime_dials.json", "bg_regime_lag_live.json", "stamp_weights.json",
        "router_credits.jsonl", "cross_asset_panel"))),
    ("W-WRITE-ONCE", lambda p: p.endswith("preregistration.md") or "/dossiers/" in p
        or re.search(r"\d{4}-\d{2}-\d{2}", p) is not None or "/mc_" in p
        or "/probe" in p or "sim_envelope" in p or p.endswith((
            "authority_signoff.json", "goal_contract.json", "opportunity_list.json",
            "t2_envelope_v1.json", "envelope_phase1.json", "cs_momentum_first_spawn.json",
            "bucket_cut_v1.json", "crowding_gate.json", "exploration_slice.json",
            "ratio_screen_report.json", "ask_plants.jsonl", "regime_estimator_accuracy.json",
            "hunt_arm_rates_measured.json", "regime_lag_dial.json",
            "conviction_register.json"))
        or "/forward/loop_" in p),
    ("S-DERIVED", lambda p: p.endswith((
        "full_assurance_report.json", "full_assurance_report.txt", "reach.json",
        "layer_map.json", "capability_matrix.json", "spec_requirements.json",
        "structure.json", "crew_page.html", "loop_stages.json", "t2_status.json",
        "strategy_metrics.json", "blocked_snapshot.json", "blocked_snapshot_t1.json",
        "data_need.json", "effective_outcomes.json", "protocol_lens.json",
        "unverified_figures.json", "stage_plants.json", "field_reach.json",
        "blank_fields.json", "cost_sensitivity_latest.json", "freeze_board.json",
        "harmony_joints.json", "command_map.json", "fix_queue_register_rows.md",
        "runbook_vindication.json"))),
    ("E-EVIDENCE-LEDGER", lambda p: p.endswith(".jsonl")),
]
CLASS_ACTION = {
    "F-FIXTURE": "keep tracked (written once by a gate or backtest; nothing live appends)",
    "W-WRITE-ONCE": "keep tracked; commit on creation (git is the right tool for an immutable dated record)",
    "R-RUNTIME": "leave git (.gitignore + git rm --cached); no evidence role; a rewound pid file makes ensure kill and restart the daemon",
    "L-LOG": "leave git; a cited excerpt is copied to artifacts/ with the addendum (precedent: artifacts/_*.log)",
    "K-CONTROL": "leave git; a rewind can un-trip a tripped switch or forget an open live order — FLAGGED for Hussain",
    "M-MEMORY": "leave git; learned or baseline state — a rewind un-learns it or blinds the detector that reads it",
    "D-DEDUP+EVIDENCE": "live file leaves git; the record continues as snapshot commits — RULING",
    "E-EVIDENCE-LEDGER": "live file leaves git; the record continues as snapshot commits — RULING",
    "S-DERIVED": "leave git; regenerable from the ledgers; a cited copy travels with its addendum",
    "U-UNCLASSIFIED": "no rule claims it — read its writer before deciding",
}


def classify(p: str) -> str:
    parts = p.split("/")
    if len(parts) >= 3 and parts[1] in FIXTURE_DIRS:
        return "F-FIXTURE"
    if len(parts) == 2 and p.endswith((".csv", ".provenance.json")):
        return "F-FIXTURE"
    for cls, pred in CLASS_RULES:
        if pred(p):
            return cls
    return "U-UNCLASSIFIED"


def dispose() -> dict:
    c = json.loads((OUT / "census.json").read_text(encoding="utf-8"))
    rows = []
    for r in c["rows"]:
        cls = classify(r["path"])
        rows.append({**{k: r[k] for k in ("path", "bytes", "rows_now", "shape_vs_head",
                                          "uncommitted_rows", "rows_per_day_30d",
                                          "commits_30d", "citations")},
                     "class": cls, "action": CLASS_ACTION[cls]})
    by = collections.defaultdict(lambda: {"files": 0, "bytes": 0, "changing_now": 0,
                                          "uncommitted_rows": 0})
    for r in rows:
        b = by[r["class"]]
        b["files"] += 1
        b["bytes"] += r["bytes"]
        b["changing_now"] += r["shape_vs_head"] in ("append", "rewrite")
        b["uncommitted_rows"] += r["uncommitted_rows"] or 0
    return {"measured_on": c["measured_on"], "head": c["head"], "by_class": by,
            "actions": CLASS_ACTION, "rows": rows}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("census", "simulate", "dispose"))
    ap.add_argument("--seed", type=int, default=167)
    ap.add_argument("--tick", type=float, default=0.01)
    ap.add_argument("--reps", type=int, default=3)
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if a.mode == "census":
        res = census()
        (OUT / "census.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print(f"census: {res['tracked_files']} tracked files -> {OUT / 'census.json'}")
    elif a.mode == "dispose":
        res = dispose()
        (OUT / "dispositions.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        for k, v in sorted(res["by_class"].items()):
            print(k, dict(v))
        for r in res["rows"]:
            if r["class"] == "U-UNCLASSIFIED":
                print("  UNCLASSIFIED:", r["path"])
    else:
        res = simulate(a.seed, a.tick, a.reps)
        (OUT / "simulation.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        agg = collections.defaultdict(lambda: collections.Counter())
        for r in res["results"]:
            k = (r["layout"], r["op"])
            agg[k]["n"] += 1
            agg[k]["lost"] += r["evidence_rows_lost_by_op"]
            agg[k]["rerun"] += r["rerun_jobs"]
            agg[k]["detected"] += 1 if r["detector_fired"] else 0
            agg[k]["op_failed"] += 0 if r["op_ok"] else 1
            agg[k]["clone_rows"] += r["clone_sees_live_rows"] + r["clone_sees_snapshot_rows"]
        for k, c in sorted(agg.items()):
            print(k, dict(c))


if __name__ == "__main__":
    main()
