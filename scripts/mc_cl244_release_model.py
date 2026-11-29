"""CL-244's full fix — the RELEASE MODEL's gate (ledger addenda 717, 783).

Four invariants, each on the real module's own path, with plants that MUST
read RED and a healthy twin that must stay GREEN:

  E  EXPORT    over seeded tiny repositories (random trees, LF and CRLF text,
               binary files, a dirty working copy, the excluded trees, the
               junctioned folders) the export is the COMMIT: every exported
               file's bytes equal `git cat-file` of the commit's blob, nothing
               of the dirty working copy is inside, the excluded trees are
               absent, every junction reaches the live tree's folder.
               Plants `copy-working-tree` (an exporter that copies the working
               copy and skips the tree check) and `archive-crlf` (a plain
               `git archive` under autocrlf=true, which converts line endings).
  T  TAMPER    a file edited, added or removed after export is REFUSED by
               `verify` and by `adopt`; the restored bytes verify again.
               Plant `no-manifest`: a verify that only reads the stamp.
  N  INVENTORY planted loops with a random mix of reads and writes — inside
               the release, through the junction, the live tree directly,
               outside, a `git` subprocess — run under the REAL audit hook:
               every write into the frozen copy is listed and nothing else is,
               and the condition reads false exactly when one was planted.
               Plant `resolve-containment`: classify on `realpath` (a junction
               resolves out of the release — research note §3's hazard).
  M  MANAGER   the one release-mode rule and the stand-down: a loop on other
               code is replaced, the same release with changed bytes is
               refused, an unchanged one kept; a root that is not the current
               release refuses start / restart / ensure, the current release
               and a tree with no release do not.
               Plants `fingerprint-restart` (restart on any byte change — the
               tree's rule applied to a release) and `no-stand-down`.
  W  WINDOW    ruling 3: over seeded strategies whose two replays agree,
               differ on one bar, or could not be replayed on one side, the
               reading restarts EXACTLY the changed strategies' windows, from
               the restart date, and leaves every other path whole.
               Plants `restart-all` and `restart-none`.

PROVENANCE (R1): every world is drawn from `random.Random(seed)`; the fixed
seeds are 7 and 11 and the fresh seed is the run day's digits. No clock is
read in any decision: `on` is a constant. Run twice and the numbers must not
move. Windows: junctions by `mklink /J`.

    py -3.14 scripts/mc_cl244_release_model.py [--plant NAME] [--all-plants] [--twice]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
import pathlib
import random
import shutil
import stat
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import gate_report            # noqa: E402
from adaptive_apex.governance import live_root as LR        # noqa: E402
from adaptive_apex.governance import path_inventory as PI   # noqa: E402
from adaptive_apex.governance import release as R           # noqa: E402
from adaptive_apex.governance import release_gates as RG    # noqa: E402

#: The record of the first form (E, T, N, M) is `mc_cl244_release_model_2026-10-17`;
#: W (ruling 3) was added the same day and its run is its own dated record (CL-205:
#: a record is never overwritten).
ARTIFACT = os.path.join("artifacts", "mc_cl244_release_model_2026-10-17_w", "result.json")
RUN_DAY = "2026-10-17"
ON = dt.date(2026, 10, 17)

R24 = {
    "red": ["--plant copy-working-tree: the exporter copies the dirty working copy and skips the tree check; E reads RED",
            "--plant archive-crlf: a plain `git archive` under autocrlf=true converts line endings; E reads RED",
            "--plant no-manifest: verify reads only the stamp; T reads RED",
            "--plant resolve-containment: the inventory classifies on realpath, so junction writes escape the release; N reads RED",
            "--plant fingerprint-restart: a release restarts a loop on any byte change (the tree's rule); M reads RED",
            "--plant no-stand-down: a root that is not the current release still acts; M reads RED",
            "--plant restart-all: every strategy's window restarts at a release whatever the replay says; W reads RED",
            "--plant restart-none: no window ever restarts, a changed decision included; W reads RED"],
    "green": ["E: the real exporter on every seeded repository",
              "T: the restored bytes verify and adopt again",
              "N: loops writing only through the junction hold the condition",
              "M: the real rule and the real stand-down on every drawn world",
              "W: the replay's reading restarts exactly the changed strategies' windows, from the restart date, and leaves every other path whole"],
    "same_path": "each plant swaps one component on the path its invariant reads; the twin runs the same path healthy",
    "seeds": {"fixed": [7, 11], "fresh": "the run day's digits (20261017)"},
}
PLANTS = ("copy-working-tree", "archive-crlf", "no-manifest", "resolve-containment",
          "fingerprint-restart", "no-stand-down", "restart-all", "restart-none")
NL = chr(10)
WORLDS_PER_SEED = {"E": 4, "T": 4, "N": 3, "M": 60, "W": 40}


def _put(path: pathlib.Path, data) -> None:
    """Every scratch write of this gate goes through here: a tiny repository
    or a planted release under tempfile, removed per run; never a record. ONE
    site for the record-writer census to read (`gate_report.NON_RECORD_SITES`)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    with open(path, "wb") as fh:
        fh.write(data)


# ------------------------------------------------------------ scratch repos
def _rm(path: pathlib.Path) -> None:
    if not path.exists():
        return
    for dirpath, dirnames, _files in os.walk(path):
        for d in list(dirnames):
            q = pathlib.Path(dirpath) / d
            if q.is_junction():
                subprocess.run(["cmd", "/c", "rmdir", str(q)], capture_output=True)
                dirnames.remove(d)

    def onexc(fn, p, exc):
        os.chmod(p, stat.S_IWRITE)
        fn(p)
    shutil.rmtree(path, onexc=onexc)


class HarnessFailed(RuntimeError):
    """F118 / CL-449: git failed in the gate's OWN scratch repository, so no
    check was evaluated. `main` prints the cause and exits
    `release_gates.HARNESS_ERROR_RC`, which the release reader reads ERROR,
    never RED; before this a `git add -A` exiting 128 raised with git's stderr
    dropped and the close read the crash as a RED release model."""


def _git_run(repo, args, *, text):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=text, env=git_env.scrubbed())
    if r.returncode:
        err = r.stderr if text else r.stderr.decode("utf-8", errors="replace")
        raise HarnessFailed(f"git {' '.join(map(str, args))} in {repo} exited {r.returncode}: {err.strip()}")
    return r.stdout


def _git(repo, *args):
    return _git_run(repo, args, text=True)


def _git_bytes(repo, *args):
    return _git_run(repo, args, text=False)


def _random_repo(rng: random.Random, base: pathlib.Path):
    """A live tree with one commit and a dirty working copy."""
    live = base / "tree"
    live.mkdir(parents=True)
    _git(live, "init", "-q")
    _git(live, "config", "user.email", "t@t")
    _git(live, "config", "user.name", "t")
    _git(live, "config", "core.autocrlf", "true")
    files = {}
    dirs = ["scripts", "adaptive_apex/x", "config", "tests", "data", "data/sub", "legend", "artifacts", "artifacts/old"]
    for i in range(rng.randrange(6, 14)):
        d = rng.choice(dirs)
        name = f"{d}/f{i}.{rng.choice(['py', 'csv', 'json', 'bin', 'md'])}"
        if name.endswith(".bin"):
            body = bytes(rng.randrange(256) for _ in range(rng.randrange(1, 64)))
        else:
            eol = rng.choice([b"\n", b"\r\n"])
            body = eol.join(f"line {k} {rng.random()}".encode() for k in range(rng.randrange(1, 6))) + eol
        p = live / name
        p.parent.mkdir(parents=True, exist_ok=True)
        _put(p, body)
        files[name] = body
    _git(live, "add", "-A")
    _git(live, "commit", "-q", "-m", "one")
    sha = _git(live, "rev-parse", "HEAD").strip()
    # the committed bytes (what git holds, after autocrlf's conversion on add)
    committed = {}
    for name in files:
        committed[name] = _git_bytes(live, "cat-file", "-p", f"{sha}:{name}")
    # dirty the working copy: edit some, add an untracked file, a live store, a secret
    dirty = rng.sample(sorted(files), k=min(len(files), rng.randrange(1, 4)))
    for name in dirty:
        _put((live / name), b"DIRTY " + os.urandom(4))
    for d in ("scripts", "data", "legend", "artifacts"):
        (live / d).mkdir(exist_ok=True)
    _put((live / "scripts" / "untracked.py"), b"x = 1\n")
    _put((live / "data" / "live.jsonl"), b'{"row": 1}\n')
    _put((live / ".env"), b"K=secret\n")
    return live, sha, committed, dirty


# ------------------------------------------------------------ plants
def _planted_exporter(kind):
    def copy_working_tree(live, commit, dest, *, on, link_to=None):
        dest = pathlib.Path(dest)
        for rel in _git(live, "ls-files").split():
            if rel.startswith(("data/", "legend/", "artifacts/")):
                continue
            src = pathlib.Path(live) / rel
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest / rel)           # the WORKING copy, dirty edits included
        for rel in R.JUNCTIONS:
            R.make_junction(dest / rel, pathlib.Path(live) / rel)
        man = R.manifest_of(dest)
        st = {"release_id": R.release_id_for(commit, on), "commit": commit, "live_root": str(live),
              "junctions": {rel: str(pathlib.Path(live) / rel) for rel in R.JUNCTIONS},
              "manifest_digest": R.manifest_digest(man), "files": len(man), "excluded": list(R.EXCLUDE_TREES),
              "gate": {"status": "UNRUN"}}
        _put((dest / R.STAMP), json.dumps(st))
        return st

    def archive_crlf(live, commit, dest, *, on, link_to=None):
        dest = pathlib.Path(dest)
        dest.mkdir(parents=True)
        tar = _git_bytes(live, "archive", "--format=tar", commit)
        import io
        import tarfile
        with tarfile.open(fileobj=io.BytesIO(tar), mode="r:") as tf:
            members = [m for m in tf.getmembers()
                       if not m.name.startswith(("data/", "legend/", "artifacts/"))
                       and m.name not in ("data", "legend", "artifacts")]
            tf.extractall(dest, members=members, filter="data")
        for rel in R.JUNCTIONS:
            R.make_junction(dest / rel, pathlib.Path(live) / rel)
        man = R.manifest_of(dest)
        st = {"release_id": R.release_id_for(commit, on), "commit": commit, "live_root": str(live),
              "junctions": {rel: str(pathlib.Path(live) / rel) for rel in R.JUNCTIONS},
              "manifest_digest": R.manifest_digest(man), "files": len(man), "excluded": list(R.EXCLUDE_TREES),
              "gate": {"status": "UNRUN"}}
        _put((dest / R.STAMP), json.dumps(st))
        return st
    return {"copy-working-tree": copy_working_tree, "archive-crlf": archive_crlf}[kind]


def _verify_stamp_only(root, *, against_commit=True):
    st = LR.stamp(root)
    return R.Verdict(st is not None, [] if st else ["no stamp"], st)


def _classify_resolved(path, kind, *, release_root, live_root, junctions):
    return PI.classify(os.path.realpath(path), kind, release_root=release_root,
                       live_root=live_root, junctions=junctions)


# ------------------------------------------------------------ E and T
def run_export_and_tamper(seed: int, plant, base: pathlib.Path) -> dict:
    rng = random.Random(seed)
    export = _planted_exporter(plant) if plant in ("copy-working-tree", "archive-crlf") else R.export
    verify = _verify_stamp_only if plant == "no-manifest" else R.verify
    e_fails, t_fails, worlds = [], [], 0
    for w in range(WORLDS_PER_SEED["E"]):
        wd = base / f"s{seed}w{w}"
        live, sha, committed, dirty = _random_repo(rng, wd)
        dest = wd / "releases" / R.release_id_for(sha, ON)
        try:
            export(live, sha, dest, on=ON)
        except R.ReleaseRefused as exc:
            e_fails.append(("export refused", str(exc)[:120]))
            continue
        worlds += 1
        # E: every exported file is the commit's blob, byte for byte; nothing else
        exported = {p.relative_to(dest).as_posix() for p in R._walk_files(dest, skip=())} - {R.STAMP, R.MANIFEST}
        expect = {n for n in committed if not n.startswith(("data/", "legend/", "artifacts/"))}
        if exported != expect:
            e_fails.append(("file set", sorted(exported ^ expect)[:4]))
        for n in exported & expect:
            if (dest / n).read_bytes() != committed[n]:
                e_fails.append(("bytes differ from the commit", n))
                break
        for n in dirty:
            if n in exported and (dest / n).read_bytes().startswith(b"DIRTY"):
                e_fails.append(("dirty working copy inside the release", n))
        if (dest / ".env").exists() or (dest / "legend").exists():
            e_fails.append(("excluded content inside", str(dest)))
        for rel in R.JUNCTIONS:
            if not (dest / rel).is_junction() or not os.path.samefile(dest / rel, live / rel):
                e_fails.append(("junction does not reach the live tree", rel))
        # T: tamper, refuse; restore, verify
        victim = rng.choice(sorted(exported)) if exported else None
        if victim:
            good = (dest / victim).read_bytes()
            mode = rng.choice(["edit", "add", "remove"])
            if mode == "edit":
                _put((dest / victim), good + b"x")
            elif mode == "add":
                (dest / "scripts").mkdir(exist_ok=True)
                _put((dest / "scripts" / "added.py"), b"y = 2\n")
            else:
                (dest / victim).unlink()
            if verify(dest).ok:
                t_fails.append(("tamper not refused", mode, victim))
            try:
                if plant == "no-manifest":
                    pass            # adopt uses the real verify; the plant is the verify arm
                else:
                    R.adopt(live, dest, on=ON, by="gate")
                    t_fails.append(("tampered release adopted", mode))
            except R.ReleaseRefused:
                pass
            # restore
            if mode == "edit":
                _put((dest / victim), good)
            elif mode == "add":
                (dest / "scripts" / "added.py").unlink()
            else:
                _put((dest / victim), good)
            if not verify(dest).ok:
                t_fails.append(("restored release does not verify", victim))
    return {"E": {"holds": not e_fails, "fails": e_fails[:6], "worlds": worlds},
            "T": {"holds": not t_fails, "fails": t_fails[:6], "worlds": worlds}}


# ------------------------------------------------------------ N
_ACTS = ("inside_read", "inside_write", "junction_write", "live_direct_read", "outside_write", "git")


def run_inventory(seed: int, plant, base: pathlib.Path) -> dict:
    rng = random.Random(seed)
    classify = _classify_resolved if plant == "resolve-containment" else PI.classify
    fails, worlds = [], 0
    for w in range(WORLDS_PER_SEED["N"]):
        wd = base / f"n{seed}w{w}"
        live = wd / "live"
        (live / "data" / "sub").mkdir(parents=True)
        _put((live / ".env"), b"K=1\n")
        rel = wd / "rel"
        (rel / "scripts").mkdir(parents=True)
        (rel / "config").mkdir()
        _put((rel / "config" / "c.yaml"), b"a: 1\n")
        R.make_junction(rel / "data", live / "data")
        acts = [rng.choice(_ACTS) for _ in range(rng.randrange(2, 7))]
        lines = ["import pathlib, os, subprocess", "REPO = pathlib.Path(__file__).resolve().parents[1]"]
        inside_writes = set()
        for i, act in enumerate(acts):
            if act == "inside_read":
                lines.append("open(REPO/'config'/'c.yaml').read()")
            elif act == "inside_write":
                lines.append(f"open(REPO/'scripts'/'w{i}.txt','w').write('bad')")
                inside_writes.add(f"w{i}.txt")
            elif act == "junction_write":
                lines.append(f"open(REPO/'data'/'sub'/'s{i}.jsonl','a').write('x')")
            elif act == "live_direct_read":
                lines.append("open(os.path.join(" + repr(str(live)) + ", '.env')).read()")
            elif act == "outside_write":
                lines.append(f"open(os.path.join(os.environ.get('TEMP','.'),'cl244_{i}.tmp'),'w').write('t')")
            else:
                lines.append("subprocess.run(['git','rev-parse','HEAD'],cwd=str(REPO),capture_output=True)")
        _put((rel / "scripts" / "loop.py"), NL.join(lines) + NL)
        out = wd / "inv"
        r = PI.run_loop_inventory("loop", "scripts/loop.py", [], release_root=str(rel), live_root=str(live),
                                  junctions=("data",), out_dir=str(out), budget_seconds=60)
        # re-classify through the arm under test
        for e in r.events:
            if e.kind != "SUBPROCESS":
                e.klass = classify(e.path, e.kind, release_root=str(rel), live_root=str(live), junctions=("data",))
        worlds += 1
        got = {os.path.basename(p) for p in r.distinct(PI.INSIDE_WRITE)}
        if got != inside_writes:
            fails.append(("writes into the release", sorted(got), "expected", sorted(inside_writes)))
        if "junction_write" in acts and not any(e.klass == PI.JUNCTION and e.kind == "WRITE" for e in r.events):
            fails.append(("junction write not read as JUNCTION",))
        if "git" in acts and not r.findings()[PI.GIT]:
            fails.append(("git subprocess not seen",))
        if "live_direct_read" in acts and not any(p.endswith(".env") for p in r.distinct(PI.LIVE_DIRECT)):
            fails.append(("live-direct read not seen",))
        holds = PI.condition_holds([r])["holds"]
        if holds != (not inside_writes):
            fails.append(("condition verdict", holds, "expected", not inside_writes))
    return {"holds": not fails, "fails": fails[:6], "worlds": worlds}


# ------------------------------------------------------------ M
def _manager_module():
    spec = importlib.util.spec_from_file_location("daemon_manager_gate", REPO / "scripts" / "daemon_manager.py")
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    return dm


def run_manager(seed: int, plant, base: pathlib.Path) -> dict:
    rng = random.Random(seed)
    dm = _manager_module()
    rule = dm.release_action
    if plant == "fingerprint-restart":
        def rule(mine, running_release, fp_running, fp_disk):   # noqa: E306
            if running_release != mine or fp_running != fp_disk:
                return dm.RESTART_RELEASE
            return dm.KEEP
    fails, worlds = [], 0
    for _ in range(WORLDS_PER_SEED["M"]):
        mine = f"r2026101{rng.randrange(10)}-{rng.randrange(16**7):07x}"
        running = rng.choice([mine, mine, None, f"r20261001-{rng.randrange(16**7):07x}"])
        fp = f"{rng.randrange(16**8):08x}"
        fp_disk = fp if rng.random() < 0.7 else f"{rng.randrange(16**8):08x}"
        want = (dm.RESTART_RELEASE if running != mine else
                dm.REFUSE_TAMPERED if fp != fp_disk else dm.KEEP)
        got = rule(mine, running, fp, fp_disk)
        worlds += 1
        if got != want:
            fails.append(("rule", {"mine": mine, "running": running, "same_fp": fp == fp_disk}, got, "expected", want))
    # the stand-down, on the real module with a planted release state
    wd = base / f"m{seed}"
    tree = wd / "tree"
    (tree / "data" / "governance").mkdir(parents=True)
    (tree / ".git").mkdir()
    cur = wd / "releases" / "r20261017-0000000"
    cur.mkdir(parents=True)
    dm.ROOT = str(tree)
    stand = (lambda action: None) if plant == "no-stand-down" else dm._stand_down
    if stand("ensure") is not None:
        fails.append(("a tree with no release stood down",))
    LR.write_release_state(tree, {"releases_dir": str(cur.parent), "current": cur.name, "previous": None, "history": []})
    for action in ("start", "restart", "ensure"):
        if stand(action) is None:
            fails.append(("the tree did not stand down", action))
    dm.ROOT = str(cur)
    _put(cur / "RELEASE.json", json.dumps({"release_id": cur.name, "commit": "0" * 40, "live_root": str(tree)}))
    if stand("ensure") is not None:
        fails.append(("the current release stood down",))
    return {"holds": not fails, "fails": fails[:6], "worlds": worlds + 5}


# ------------------------------------------------------------ W (ruling 3)
def run_window(seed: int, plant, base: pathlib.Path) -> dict:
    """Seeded strategies with seeded replays on both sides: the changed ones
    restart, the unchanged carry on, the unmeasured are never restarted; and
    `apply` starts a restarted window at its date and leaves every other path
    whole. Plants swap the restart rule for "all" or "none"."""
    from adaptive_apex.testing import window_restart as WR
    rng = random.Random(seed)
    rule = WR.strategies_to_restart
    if plant == "restart-all":
        def rule(diff):                                            # noqa: E306
            return {k.split("|", 1)[0]: dict(v, leg=k) for k, v in diff.items()}
    elif plant == "restart-none":
        def rule(diff):                                            # noqa: E306
            return {}
    fails, worlds = [], 0
    for w in range(WORLDS_PER_SEED["W"]):
        n = rng.randrange(2, 8)
        dates = [f"2026-10-{d:02d}" for d in range(1, 31)]
        cur, cand, truth = {}, {}, {}
        for i in range(n):
            sid = f"S-{seed}-{w}-{i}"
            kind = rng.choice(["changed", "unchanged", "unchanged", "unmeasured"])
            sig = [rng.randrange(2) for _ in dates]
            cur[sid + "|X"] = {"dates": dates, "signals": sig}
            if kind == "changed":
                flipped = list(sig)
                j = rng.randrange(len(dates))
                flipped[j] = 1 - flipped[j]
                cand[sid + "|X"] = {"dates": dates, "signals": flipped}
            elif kind == "unchanged":
                cand[sid + "|X"] = {"dates": dates, "signals": list(sig)}
            else:
                cand[sid + "|X"] = {"error": "BLOCKED"}
            truth[sid] = kind
        diff = WR.diff_replays(cur, cand)
        got = set(rule(diff))
        want = {s for s, k in truth.items() if k == "changed"}
        worlds += 1
        if got != want:
            fails.append(("restart set", sorted(got), "expected", sorted(want)))
            continue
        # the window: rows before the restart date drop for restarted strategies only
        rows = [{"strategy_id": s, "last_date": d, "equity": 1.0} for s in truth for d in dates[::5]]
        starts = {s: "2026-10-16" for s in got}
        out = WR.apply(rows, starts)
        for s, k in truth.items():
            mine = [r["last_date"] for r in out if r["strategy_id"] == s]
            if s in got and (not mine or min(mine) < "2026-10-16"):
                fails.append(("restarted window kept old rows", s, mine[:3]))
            if s not in got and len(mine) != len(dates[::5]):
                fails.append(("untouched window lost rows", s, len(mine)))
    return {"holds": not fails, "fails": fails[:6], "worlds": worlds}


# ------------------------------------------------------------ run
def run(plant=None) -> dict:
    seeds = [7, 11, int(RUN_DAY.replace("-", ""))]
    base = pathlib.Path(tempfile.mkdtemp(prefix="mc_cl244_"))
    out = {"E": {"holds": True, "fails": [], "worlds": 0}, "T": {"holds": True, "fails": [], "worlds": 0},
           "N": {"holds": True, "fails": [], "worlds": 0}, "M": {"holds": True, "fails": [], "worlds": 0},
           "W": {"holds": True, "fails": [], "worlds": 0}}
    try:
        for s in seeds:
            et = run_export_and_tamper(s, plant, base)
            n = run_inventory(s, plant, base)
            m = run_manager(s, plant, base)
            wv = run_window(s, plant, base)
            for k, v in (("E", et["E"]), ("T", et["T"]), ("N", n), ("M", m), ("W", wv)):
                out[k]["holds"] = out[k]["holds"] and v["holds"]
                out[k]["fails"] += v["fails"]
                out[k]["worlds"] += v["worlds"]
    finally:
        _rm(base)
    for k in out:
        out[k]["fails"] = out[k]["fails"][:6]
    out["plant"] = plant
    out["verdict"] = "GREEN" if all(out[k]["holds"] for k in ("E", "T", "N", "M", "W")) else "RED"
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    try:
        return _main(argv)
    except HarnessFailed as exc:            # CL-449: no check ran, so no verdict and no record
        print(f"VERDICT ERROR: the gate's own harness failed before any check ran: {exc}")
        return RG.HARNESS_ERROR_RC


def _main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--twice", action="store_true")
    ap.add_argument("--record", default=None)
    a = ap.parse_args(argv)
    if a.plant:
        r = run(a.plant)
        print(json.dumps(r, indent=1, default=str))
        return 0 if r["verdict"] == "RED" else 1
    base = run()
    report = {"gate": "mc_cl244_release_model", "run_day": RUN_DAY, "R24": R24,
              "seeds": [7, 11, int(RUN_DAY.replace("-", ""))], "healthy": base}
    if a.all_plants:
        report["plants"] = {}
        for p in PLANTS:
            r = run(p)
            report["plants"][p] = {"verdict": r["verdict"],
                                   "red_on": sorted(k for k in ("E", "T", "N", "M", "W") if not r[k]["holds"])}
        report["plants_run"] = len(report["plants"])
        report["plants_red"] = sum(v["verdict"] == "RED" for v in report["plants"].values())
    digest = hashlib.sha1(json.dumps(base, sort_keys=True, default=str).encode()).hexdigest()[:12]
    if a.twice:
        again = hashlib.sha1(json.dumps(run(), sort_keys=True, default=str).encode()).hexdigest()[:12]
        report["twice_identical"] = again == digest
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    ok = base["verdict"] == "GREEN" and (not a.all_plants or report["plants_red"] == len(PLANTS)) \
        and report.get("twice_identical", True)
    verdict = "GREEN" if ok else "RED"
    print(text)
    print(f"VERDICT {verdict}: healthy {base['verdict']}; plants red "
          f"{report.get('plants_red', '-')} of {report.get('plants_run', 0)} run; sha1 {digest}")
    gate_report.write_record(text, a.record or ARTIFACT)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
