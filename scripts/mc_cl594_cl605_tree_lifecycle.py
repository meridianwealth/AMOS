r"""F119 / CL-594 and CL-605 gate — can EVERY state a session branch reaches be
left through the one worktree tool, without a hand git act and without losing
a commit? And does a gate run at a snapshot of a session tree see the tree's
work, in a copy, and leave the live repository alone?
Research note: `research/R-CL594-CL605-tree-lifecycle-and-gate-copy.md`.

    py -3.14 scripts/mc_cl594_cl605_tree_lifecycle.py              # fixed seeds
    py -3.14 scripts/mc_cl594_cl605_tree_lifecycle.py --seed 99    # plus a fresh one
    py -3.14 scripts/mc_cl594_cl605_tree_lifecycle.py --record     # the dated record

READ-ONLY on the estate: every world is a scratch repository in the system
temp folder, removed after with rmtree and `git worktree prune`.

A WORLD (CL-594): a random walk of WALK acts on one session's tree and
branch, drawn from the tool's own acts (add, remove, clear, each with and
without `park`; a landing through the REAL route, `tools/safe_commit.py`
main, run in the tree) and the acts that made CL-594 happen without the tool
(a commit past the route, the tree's folder deleted, `git worktree prune`, a
peer landing, a branch commit re-made on the working line as an equivalent
patch, an untracked file). Then the EXIT: the session, using ONLY the tool and
its own files (it may discard its own uncommitted work), tries to reach a
fresh tree bound at the working line's tip: remove any tree holding its branch
(with park), then add (with park).

ARMS
  P0  the tool at HEAD before this build (`worktrees.py` read from the base
      commit), the same walk and the same exit policy; it has no `park`.
  P1  the built tool.

INVARIANTS (fixed before the first run, 2026-11-10):
  T1 P1 reaches the goal from EVERY world: no stuck state.
  T2 P1 loses no commit's change: every commit ever made on the session's
     branch is, at the end, reachable from some ref (a branch, the working
     line, a parked ref) or patch-equivalent to a commit on the working line.
  T3 a refusal by P1 changes nothing: the refs, the trees git lists, and the
     board's row count are the same before and after every refused act.
  T4 P0 is stuck on at least one world (the gap is real, not modelled), and
     on no world does P1 do worse than P0 (P0 reaching the goal implies P1).
  T5 the nightly's grade does not move: on every final state, P0's and P1's
     `audit` give the same findings.
  T6 the same seed twice gives the same counts.
  T7 (CL-605) a snapshot of a tree holding an edit, an untracked file and an
     ignored file carries the first two and not the third, moves no ref and
     leaves the tree's status unchanged; a clean tree snapshots to its HEAD.
  T8 (CL-605) the copy remover deletes nothing while any junction under the
     copy points outside it, and the folder behind that junction survives.

AMENDED 2026-11-10, after the first counted run (GREEN 8 of 8) and BEFORE the
record, found by mutating the tool: `add` made to refuse an existing branch
(the pre-CL-594 behaviour) still read GREEN, because a random walk of seven
acts almost never ENDS in CL-594's own state (a branch, no tree): the exit's
`remove` cleared the branch before `add` ever met one. Two worlds in three now
end with the measured history of 2026-11-09 — a tree (re)made, then for one of
the two a commit of its own, then the tree's folder deleted and `git worktree
prune` — and (a first form that forced only the deletion reached the state on
2 of 12 worlds, none unlanded, and was replaced before any record):
  T9 per seed, at least a quarter of the worlds reach the exit in CL-594's
     state (the branch present, no tree git lists), and at least two of those
     with commits the working line lacks.

The END-TO-END measurement of CL-605 (a real estate copy, minutes per run) is
`--e2e`: a planted gate, untracked in this tree, that counts the cache files
it sees and writes one file under `data/` and one under `artifacts/`, run
through `tools/worktree.py gate`; it must see the cache through the copy, see
none run directly in the worktree, and leave neither file in the live tree.
Recorded separately, never run by default.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import contextlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS     # noqa: E402
from adaptive_apex.governance import gate_copy as GC       # noqa: E402
from adaptive_apex.governance import gate_report, git_env  # noqa: E402
from adaptive_apex.governance import worktrees as WT       # noqa: E402
from tools import safe_commit as TSC                       # noqa: E402

FIXED_SEEDS = (20261110, 594)
BASE_COMMIT = "dbb92a0d"           # the tree's base for this build: P0 reads worktrees.py from it
WALK = 7
ON = "2026-11-10"
S = "S-A"
RECORD = REPO / "artifacts" / "mc_cl594_cl605_tree_lifecycle" / "run_2026-11-10.json"
ACTS = ("add", "add_park", "remove", "remove_park", "clear", "clear_park", "land",
        "own_commit", "own_commit", "hand_rmtree", "hand_prune", "peer", "relanded", "untracked")

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["P0 stuck on a world whose branch outlived its tree (T4)",
            "a snapshot never carries an ignored file; the copy remover refuses an outside junction (T7, T8)"],
    "green": ["P1 reaches a fresh tree from every world, loses no commit, and a refusal changes nothing "
              "(T1, T2, T3)"],
    "same_path": "worlds drive governance/worktrees.py and tools/safe_commit.py main in a scratch repository; "
                 "P0 is the same module read from the base commit",
    "seeds": {"fixed": [20261110, 594], "fresh": "--seed N, any integer"},   # == FIXED_SEEDS
}
assert list(FIXED_SEEDS) == R24["seeds"]["fixed"], "the R24 literal must name the fixed seeds"


def _g(repo, *a, check=True):
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True,
                       env=git_env.scratch_env(repo))
    if check and r.returncode:
        raise RuntimeError(r.stderr)
    return r.stdout.strip()


def _write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def prior_module():
    """P0: `worktrees.py` as it stood at the build's base commit."""
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{BASE_COMMIT}:adaptive_apex/governance/worktrees.py"],
                         capture_output=True, env=git_env.scrubbed()).stdout
    td = Path(tempfile.mkdtemp(prefix="mc-cl594-p0-"))
    path = td / "worktrees_p0.py"
    path.write_bytes(src)
    spec = importlib.util.spec_from_file_location("_worktrees_p0", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _call(mod, fn, *a, park=False, **kw):
    """P0 has no `park`: its acts are called without it (so a park act is its plain act)."""
    if mod is WT:
        kw["park"] = park
    return getattr(mod, fn)(*a, **kw)


def fingerprint(main: Path, board: Path) -> tuple:
    return (_g(main, "for-each-ref", "--format=%(refname) %(objectname)"),
            _g(main, "worktree", "list", "--porcelain"),
            len(AS._rows(AS.ledger_path(board))))


def new_world(base: Path):
    main = base / "main"
    main.mkdir(parents=True)
    _g(main, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("core.autocrlf", "false")):
        _g(main, "config", k, v)
    for i in range(4):
        _write(main / f"f{i}.txt", "1\n")
    _write(main / ".gitignore", "out/\n")
    _g(main, "add", ".")
    _g(main, "commit", "-q", "-m", "base")
    return main, base / "board", base / f"wt-{S}"


def _tree_of(mod, main):
    for t in mod.list_trees(main):
        if t.branch == f"refs/heads/s/{S}":
            return t
    return None


def act(mod, name: str, rng: random.Random, main: Path, board: Path, P: Path, made: list, refusals: Counter,
        t3: list) -> None:
    kw = dict(by="t", on=ON, why="walk", root=board)
    t = _tree_of(mod, main)
    here = t is not None and os.path.isdir(t.path)
    f = f"f{rng.randrange(4)}.txt"
    tool = name.split("_")[0] in ("add", "remove", "clear")
    before = fingerprint(main, board) if tool else None
    try:
        if name.startswith("add"):
            _call(mod, "add", main, S, path=P, park=name.endswith("park"), **kw)
        elif name.startswith("remove"):
            if t is None:
                return
            _call(mod, "remove", main, t.path, park=name.endswith("park"), **kw)
        elif name.startswith("clear"):
            if not hasattr(mod, "clear"):
                return                                   # P0 has no such verb
            _call(mod, "clear", main, S, on=ON, park=name.endswith("park"))
        elif name == "land" and here:
            _write(Path(t.path) / f, f"landed {rng.random()}\n")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                TSC.main(["-m", "land", "--claims", str(board.parent / "claims.jsonl"), f], repo=str(t.path))
        elif name == "own_commit" and here:
            _write(Path(t.path) / f, f"own {rng.random()}\n")
            _g(t.path, "add", "--", f)
            r = subprocess.run(["git", "-C", str(t.path), "commit", "-q", "-m", "past the route"],
                               capture_output=True, env=git_env.scratch_env(t.path))
            if r.returncode == 0:
                made.append(_g(t.path, "rev-parse", "HEAD"))
        elif name == "hand_rmtree" and here:
            shutil.rmtree(t.path)
        elif name == "hand_prune":
            _g(main, "worktree", "prune")
        elif name == "peer":
            _write(main / f, f"peer {rng.random()}\n")
            _g(main, "add", "--", f)
            _g(main, "commit", "-q", "-m", "peer\n\nCommit-Session: S-PEER", check=False)
        elif name == "relanded" and made:
            c = rng.choice(made)
            r = subprocess.run(["git", "-C", str(main), "cherry-pick", "--no-commit", c], capture_output=True,
                               env=git_env.scratch_env(main))
            if r.returncode == 0 and _g(main, "diff", "--cached", "--name-only"):
                _g(main, "commit", "-q", "-m", "re-made on the line")
            else:
                _g(main, "reset", "-q", "--hard", "HEAD")
        elif name == "untracked" and here:
            _write(Path(t.path) / f"scratch{rng.randrange(9)}.txt", "work\n")
    except mod.WorktreeRefused:
        refusals[name] += 1
        if before is not None and fingerprint(main, board) != before:
            t3.append(name)


def exit_policy(mod, main: Path, board: Path, P: Path) -> str:
    kw = dict(by="t", on=ON, why="exit", root=board)
    try:
        t = _tree_of(mod, main)
        if t is not None:
            if os.path.isdir(t.path):
                # the session's OWN uncommitted work, discarded by the session itself
                _g(t.path, "checkout", "--", ".", check=False)
                for ln in _g(t.path, "status", "--porcelain", "--untracked-files=all").splitlines():
                    if ln.startswith("??"):
                        os.remove(Path(t.path) / ln[3:].strip())
            _call(mod, "remove", main, t.path, park=True, **kw)
        if P.exists():
            return "stuck: the tree path is still occupied"
        _call(mod, "add", main, S, path=P, park=True, **kw)
    except mod.WorktreeRefused as exc:
        return f"stuck: {str(exc)[:160]}"
    ok = (P.exists() and _g(P, "rev-parse", "HEAD") == _g(main, "rev-parse", "work")
          and WT.canon(AS._rows(AS.ledger_path(board))[-1]["tree"]) == WT.canon(P))
    return "goal" if ok else "stuck: no fresh bound tree at the tip"


def lost(main: Path, made: list) -> list:
    line_ids = set()
    out = subprocess.run(["git", "-C", str(main), "log", "-p", "--no-merges", "work"], capture_output=True,
                         env=git_env.scratch_env(main)).stdout
    pid = subprocess.run(["git", "-C", str(main), "patch-id", "--stable"], input=out, capture_output=True,
                         env=git_env.scratch_env(main)).stdout.decode()
    line_ids = {ln.split()[0] for ln in pid.splitlines() if ln.strip()}
    gone = []
    for c in made:
        if _g(main, "for-each-ref", "--contains", c, check=False):
            continue
        one = subprocess.run(["git", "-C", str(main), "show", c], capture_output=True,
                             env=git_env.scratch_env(main)).stdout
        p = subprocess.run(["git", "-C", str(main), "patch-id", "--stable"], input=one, capture_output=True,
                           env=git_env.scratch_env(main)).stdout.decode().split()
        if p and p[0] in line_ids:
            continue
        if not p:                                        # an empty commit carries no change to lose
            continue
        gone.append(c[:9])
    return gone


def world(mod, seed: int, i: int) -> dict:
    rng = random.Random(seed * 1000 + i)
    walk = [rng.choice(ACTS) for _ in range(WALK)]
    if i % 3 == 0:                                   # T9: the measured CL-594 history ends the walk
        walk += ["add_park", "hand_rmtree", "hand_prune"]
    elif i % 3 == 1:                                 # T9: the same, the branch holding work of its own
        walk += ["add_park", "own_commit", "hand_rmtree", "hand_prune"]
    base = Path(tempfile.mkdtemp(prefix="mc-cl594-"))
    made, refusals, t3 = [], Counter(), []
    try:
        main, board, P = new_world(base)
        WT.add(main, S, by="t", on=ON, why="start", root=board, path=P)
        for name in walk:
            act(mod, name, rng, main, board, P, made, refusals, t3)
        f0 = WT.audit(main, AS._rows(AS.ledger_path(board))).findings
        fp = sys.modules["_worktrees_p0"].audit(main, AS._rows(AS.ledger_path(board))).findings
        bs = WT.branch_state(main, S)
        state = {"tree": _tree_of(WT, main) is not None, "branch": bs.exists, "unlanded": bool(bs.unlanded)}
        end = exit_policy(mod, main, board, P)
        return {"walk": walk, "end": end, "lost": lost(main, made), "made": len(made),
                "refusals": dict(refusals), "t3": t3, "audit_same": f0 == fp, "pre_exit": state}
    finally:
        for p in sorted(base.glob("wt-*")):
            shutil.rmtree(p, ignore_errors=True)
        subprocess.run(["git", "-C", str(base / "main"), "worktree", "prune"], capture_output=True,
                       env=git_env.scratch_env(base / "main"))
        shutil.rmtree(base, ignore_errors=True)


def run_seed(mod, seed: int, worlds: int) -> dict:
    rows = [world(mod, seed, i) for i in range(worlds)]
    return {"worlds": worlds,
            "goal": sum(r["end"] == "goal" for r in rows),
            "stuck": [r["end"] for r in rows if r["end"] != "goal"],
            "stuck_walks": [r["walk"] for r in rows if r["end"] != "goal"][:5],
            "lost": [r["lost"] for r in rows if r["lost"]],
            "refusal_moved": [r["t3"] for r in rows if r["t3"]],
            "audit_differs": sum(not r["audit_same"] for r in rows),
            "commits_made": sum(r["made"] for r in rows),
            "refusals": dict(sum((Counter(r["refusals"]) for r in rows), Counter())),
            "cl594_state": sum(r["pre_exit"]["branch"] and not r["pre_exit"]["tree"] for r in rows),
            "cl594_state_unlanded": sum(r["pre_exit"]["branch"] and not r["pre_exit"]["tree"]
                                        and r["pre_exit"]["unlanded"] for r in rows),
            "per_world_goal": [r["end"] == "goal" for r in rows]}


def snapshot_checks() -> dict:
    """T7 on a scratch repository."""
    base = Path(tempfile.mkdtemp(prefix="mc-cl605-snap-"))
    try:
        main, board, P = new_world(base)
        WT.add(main, S, by="t", on=ON, why="t7", root=board, path=P)
        clean_ok = GC.snapshot(P) == _g(P, "rev-parse", "HEAD")
        _write(P / "f0.txt", "edited\n")
        _write(P / "new.txt", "new\n")
        _write(P / "out" / "ignored.json", "{}\n")
        refs, st = _g(main, "for-each-ref"), _g(P, "status", "--porcelain", "--untracked-files=all")
        snap = GC.snapshot(P)
        return {"clean_reads_head": clean_ok,
                "edit_carried": _g(P, "show", f"{snap}:f0.txt", check=False) == "edited",
                "untracked_carried": _g(P, "show", f"{snap}:new.txt", check=False) == "new",
                "ignored_left_out": subprocess.run(["git", "-C", str(P), "cat-file", "-e", f"{snap}:out/ignored.json"],
                                                   capture_output=True, env=git_env.scratch_env(P)).returncode != 0,
                "no_ref_moved": _g(main, "for-each-ref") == refs,
                "status_unchanged": _g(P, "status", "--porcelain", "--untracked-files=all") == st}
    finally:
        for p in sorted(base.glob("wt-*")):
            shutil.rmtree(p, ignore_errors=True)
        subprocess.run(["git", "-C", str(base / "main"), "worktree", "prune"], capture_output=True,
                       env=git_env.scratch_env(base / "main"))
        shutil.rmtree(base, ignore_errors=True)


def _junction(link: Path, target: Path) -> None:
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    else:
        os.symlink(target, link)


def copy_remover_checks() -> dict:
    """T8: the plant is a junction pointing OUT of the copy; the twin points inside."""
    td = Path(tempfile.mkdtemp(prefix="mc-cl605-rm-"))
    try:
        outside = td / "live"
        outside.mkdir()
        _write(outside / "row.jsonl", "row\n")
        base = td / f"{GC.BASE_PREFIX}m"
        (base / "estate_copy" / "data").mkdir(parents=True)
        (base / "releases" / "r").mkdir(parents=True)
        _junction(base / "releases" / "r" / "data", base / "estate_copy" / "data")
        _junction(base / "releases" / "r" / "out", outside)
        plant_refused = bool(GC.remove_copy(base)) and base.exists()
        survived = (outside / "row.jsonl").exists()
        (os.rmdir if os.name == "nt" else os.unlink)(base / "releases" / "r" / "out")
        twin_removed = GC.remove_copy(base) is None and not base.exists()
        return {"plant_refused": plant_refused, "outside_survived": survived and (outside / "row.jsonl").exists(),
                "twin_removed": twin_removed}
    finally:
        shutil.rmtree(td, ignore_errors=True)


def run(seeds, worlds: int) -> dict:
    p0 = prior_module()
    out1 = {s: run_seed(WT, s, worlds) for s in seeds}
    out0 = {s: run_seed(p0, s, worlds) for s in seeds}
    again = run_seed(WT, seeds[0], worlds)
    snap, rm = snapshot_checks(), copy_remover_checks()
    inv = {
        "T1 P1 reaches the goal from every world": all(not t["stuck"] for t in out1.values()),
        "T2 P1 loses no commit's change": all(not t["lost"] for t in out1.values()),
        "T3 a refusal by P1 changes nothing": all(not t["refusal_moved"] for t in out1.values()),
        "T4 P0 stuck somewhere, and P1 never worse than P0": (
            any(t["stuck"] for t in out0.values())
            and all(not (g0 and not g1) for s in seeds
                    for g0, g1 in zip(out0[s]["per_world_goal"], out1[s]["per_world_goal"]))),
        "T5 the audit's findings are the same under P0 and P1": all(t["audit_differs"] == 0 for t in out1.values()),
        "T6 the same seed twice gives the same counts": again == out1[seeds[0]],
        "T7 a snapshot carries edits and untracked files, not ignored ones, and moves nothing": all(snap.values()),
        "T8 the copy remover refuses an outside junction and removes a clean copy": all(rm.values()),
        "T9 a quarter of the worlds reach CL-594's state, two of them unlanded": all(
            t["cl594_state"] >= max(1, worlds // 4) and t["cl594_state_unlanded"] >= 2 for t in out1.values()),
    }
    strip = lambda t: {k: v for k, v in t.items() if k != "per_world_goal"}   # noqa: E731
    return {"gate": "mc_cl594_cl605_tree_lifecycle", "seeds": list(seeds), "worlds_per_seed": worlds,
            "walk": WALK, "R24": R24, "invariants": inv,
            "P1": {s: strip(t) for s, t in out1.items()}, "P0": {s: strip(t) for s, t in out0.items()},
            "snapshot": snap, "copy_remover": rm,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


#: The e2e plant needs as many cache files as `scripts/mc_f04_shape_map.py` samples (60), the gate CL-605 named.
#: AMENDED after e2e trial 1 (RED, recorded as e2e_2026-11-10.json): the first plant had no `sys.exit(main())`,
#: so the close's runner read it NO_SIGNAL and never ran it — a property of every real gate, now in the plant —
#: and its twin claim "a worktree sees no cache" was false: a worktree sees the TRACKED cache files (1 on this
#: date), which is fewer than any sampling gate needs. The twin now reads RED below 60.
CACHE_NEED = 60
PLANT = r'''"""CL-605 e2e plant: count the cache files this tree can see; write one file under data/ and one under artifacts/."""
import sys
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    cache = root / "data" / "cache"
    n = sum(1 for _ in cache.iterdir()) if cache.is_dir() else 0
    (root / "data" / "governance").mkdir(parents=True, exist_ok=True)
    (root / "data" / "governance" / "plant_cl605_e2e.txt").write_text("written by the CL-605 plant\n")
    (root / "artifacts").mkdir(exist_ok=True)
    (root / "artifacts" / "plant_cl605_e2e.txt").write_text("written by the CL-605 plant\n")
    print(f"CACHE_FILES {n}")
    return 0 if n >= NEED else 1


if __name__ == "__main__":
    sys.exit(main())
'''.replace("NEED", str(CACHE_NEED))


def e2e(tree: Path) -> dict:
    """CL-605 end to end in a REAL estate copy: the plant goes in this tree UNTRACKED, so only a snapshot
    can carry it; it is deleted after, whatever happens."""
    from adaptive_apex.governance import live_root as LR
    live = LR.live_root(REPO)
    plant = tree / "scripts" / "mc_zz_cl605_e2e_plant.py"
    marks = [live / "data" / "governance" / "plant_cl605_e2e.txt", live / "artifacts" / "plant_cl605_e2e.txt"]
    pre = {str(m): m.exists() for m in marks}
    refs = subprocess.run(["git", "-C", str(live), "for-each-ref", "--format=%(refname) %(objectname)"],
                          capture_output=True, text=True, env=git_env.scrubbed()).stdout
    _write(plant, PLANT)
    try:
        direct = subprocess.run([sys.executable, str(plant)], capture_output=True, text=True, cwd=str(tree),
                                env=git_env.scrubbed())
        for m in (tree / "data" / "governance" / "plant_cl605_e2e.txt", tree / "artifacts" / "plant_cl605_e2e.txt"):
            if m.exists():
                m.unlink()
        snap = GC.snapshot(tree)
        import time
        t0 = time.monotonic()
        res = GC.run(snap, ["scripts/mc_zz_cl605_e2e_plant.py"], on=ON)
        secs = round(time.monotonic() - t0, 1)
    finally:
        plant.unlink(missing_ok=True)
    r = res["results"].get("scripts/mc_zz_cl605_e2e_plant.py", {})
    refs_after = subprocess.run(["git", "-C", str(live), "for-each-ref", "--format=%(refname) %(objectname)"],
                                capture_output=True, text=True, env=git_env.scrubbed()).stdout
    return {"direct_in_worktree": direct.stdout.strip() or direct.stderr.strip()[-200:],
            "direct_rc": direct.returncode,
            "copy_verdict": r.get("verdict"), "copy_tail": str(r.get("tail") or "")[-300:],
            "live_marks_written": {str(m): m.exists() and not pre[str(m)] for m in marks},
            "live_refs_unchanged": refs == refs_after, "copy_removed": res["removed"], "seconds": secs,
            "snapshot": snap,
            "verdict": "GREEN" if (direct.returncode != 0 and r.get("verdict") == "GREEN"
                                   and not any(m.exists() and not pre[str(m)] for m in marks)
                                   and refs == refs_after and res["removed"]) else "RED"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=24)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--e2e", metavar="TREE", help="the end-to-end CL-605 measurement from this worktree")
    a = ap.parse_args(argv)
    if a.e2e:
        res = e2e(Path(a.e2e))
        text = json.dumps(res, indent=1, default=str)
        print(text)
        if a.record:
            print(gate_report.write_record(text, RECORD.with_name("e2e_2026-11-10_trial2.json")))
        return 0 if res["verdict"] == "GREEN" else 1
    res = run(list(FIXED_SEEDS) + (a.seed or []), a.worlds)
    text = json.dumps(res, indent=1, default=str, ensure_ascii=False)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
