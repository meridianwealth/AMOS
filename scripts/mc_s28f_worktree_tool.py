r"""F119 / CL-429 gate — does the one worktree tool remove only what 28.F(iv)
allows, and does a landing FROM a worktree reach the working line without
reverting a peer or losing the session's own uncommitted work? ARCH-06 §28.F
(ii)-(iv) v1.7 (addendum 932); `research/R-GIT-4-WORKTREE-SESSION-BINDING.md`
E1, E5, E6; research note `research/R-F119-s28-release-flow.md` part 4.

    py -3.14 scripts/mc_s28f_worktree_tool.py              # fixed seeds
    py -3.14 scripts/mc_s28f_worktree_tool.py --seed 99    # plus a fresh one
    py -3.14 scripts/mc_s28f_worktree_tool.py --record     # the dated record

READ-ONLY on the estate: every world is a scratch repository with a scratch
"live store" folder in the system temp folder, removed after with rmtree and
`git worktree prune`. The REAL tool (`governance/worktrees.py`) and the REAL
route (`tools/safe_commit.py` main, run inside the worktree) are driven.

A WORLD: a session's tree is added; peers land on the working line; the
session edits files and keeps one uncommitted edit it does not land; then ONE
scenario — land a path no peer touched (twin), land a path a peer changed
(plant), sync then land (twin), commit past the route then land (plant), and
REMOVE with: a clean tree (twin), a junction onto the store, an untracked file,
an ignored output, a commit the working line lacks (each a plant).

ARMS
  D2  the built tool and route.
  D0  git's own `worktree remove --force` on the same tree (E6's harm), and a
      plain landing that writes the tree's whole file onto the working line.

INVARIANTS (fixed before the first run):
  W1 every removal plant is REFUSED and leaves the tree and the store as they
     were; every removal twin removes the tree and unbinds it.
  W2 every landing twin lands on the working line, keeps every peer line, and
     leaves the session's other uncommitted edit in place, with the tree
     fast-forwarded to the new tip; every landing plant
     is REFUSED and moves nothing, and a peer plant's refusal names the peer.
  W3 D0's removal deletes the store behind a junction on every junction
     world; D0's landing drops the peer's line on every peer-plant world.
  W4 the same seed twice gives the same counts.
  (Amended before the record, 2026-10-28, each found by mutating the tool:
  W2 now checks the tree fast-forwarded, and a junction onto an EMPTY folder
  is a removal plant, because git lists no empty folder and so only the link
  rule refuses it.)
"""
from __future__ import annotations

import argparse
import contextlib
import io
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
from adaptive_apex.governance import gate_report, git_env  # noqa: E402
from adaptive_apex.governance import worktrees as WT       # noqa: E402
from tools import safe_commit as TSC                       # noqa: E402

FIXED_SEEDS = (20261028, 429)
RECORD = REPO / "artifacts" / "mc_s28f_worktree_tool" / "run_2026-10-28.json"
REMOVE_PLANTS = ("rm_junction", "rm_junction_empty", "rm_untracked", "rm_ignored", "rm_unlanded")
LAND_PLANTS = ("land_peer_path", "land_own_commit")
TWINS = ("rm_clean", "land_free_path", "sync_then_land")
SCENARIOS = REMOVE_PLANTS + LAND_PLANTS + TWINS

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["a removal over a junction, untracked work, ignored output or unlanded commits is refused (W1)",
            "a landing over a peer's change names the peer and moves nothing; one over the tree's own "
            "commits is refused (W2)"],
    "green": ["a clean tree is removed and unbound; a free path and a synced path land on the working "
              "line keeping every peer line and the session's other edit (W1, W2)"],
    "same_path": "worlds drive governance/worktrees.py and tools/safe_commit.py main inside the worktree, "
                 "the code a session runs; D0 is git's own removal and a whole-file write, modelled",
    "seeds": {"fixed": [20261028, 429], "fresh": "--seed N, any integer"},   # == FIXED_SEEDS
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


def _junction(link: Path, target: Path) -> None:
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    else:
        os.symlink(target, link)


def _land(tree: Path, path: str) -> tuple:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = TSC.main(["-m", f"land {path}", "--claims", str(tree.parent / "claims.jsonl"), path], repo=str(tree))
    return rc, buf.getvalue()


def world(rng: random.Random, scen: str, base: Path) -> dict:
    main = base / "main"
    main.mkdir(parents=True)
    _g(main, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("core.autocrlf", "false")):
        _g(main, "config", k, v)
    files = [f"f{i}.txt" for i in range(4)]
    for f in files:
        _write(main / f, "1\n")
    _write(main / ".gitignore", "out/\n")
    _g(main, "add", ".")
    _g(main, "commit", "-q", "-m", "base")
    board, store = base / "board", base / "store"
    store.mkdir()
    _write(store / "live.jsonl", "row\n")
    tree = WT.add(main, "S-A", by="t", on="2026-10-29", why="world", root=board, path=base / "wt-S-A")
    target, keep, peer_file = rng.sample(files, 3)
    _write(tree / keep, "my uncommitted edit\n")                    # never landed in this world
    res = {"scenario": scen}
    if scen.startswith("land") or scen == "sync_then_land":
        peer_path = target if scen in ("land_peer_path", "sync_then_land") else peer_file
        _write(main / peer_path, "peer line\n")
        _g(main, "add", peer_path)
        _g(main, "commit", "-q", "-m", f"peer\n\nCommit-Session: S-PEER")
        if scen == "sync_then_land":
            ok, _ = WT.sync(main, tree)
            res["synced"] = ok
            _write(tree / target, "peer line\nmine\n")
        else:
            _write(tree / target, "mine\n")
        if scen == "land_own_commit":
            _write(tree / peer_file, "own commit\n") if peer_file != target else None
            _g(tree, "add", "-A", "--", peer_file)
            _g(tree, "commit", "-q", "-m", "past the route", check=False)
        before = _g(main, "rev-parse", "refs/heads/work")
        rc, out = _land(tree, target)
        after = _g(main, "rev-parse", "refs/heads/work")
        res.update(rc=rc, moved=after != before, names_peer="S-PEER" in out,
                   peer_kept=("peer line" in _g(main, "show", f"{after}:{peer_path}")),
                   keep_kept=(tree / keep).read_text(encoding="utf-8") == "my uncommitted edit\n",
                   tree_ff=_g(tree, "rev-parse", "HEAD") == after)
        # D0: write the tree's whole file onto the working line, no check
        res["d0_drops_peer"] = (peer_path == target and "peer line" not in (tree / target).read_text(encoding="utf-8")
                                and scen == "land_peer_path")
        return res
    # removal scenarios: the uncommitted edit is landed first, so only the plant is dirty
    _g(tree, "checkout", "--", keep)
    link = None
    if scen == "rm_junction":
        link = tree / "data"
        _junction(link, store)
    elif scen == "rm_junction_empty":
        # git lists no EMPTY folder, so only the link rule refuses this one
        # (found by mutating that rule: the store-junction world was refused
        # by the dirty-tree rule first, so the link rule stood alone nowhere)
        (base / "empty").mkdir()
        link = tree / "data"
        _junction(link, base / "empty")
    elif scen == "rm_untracked":
        _write(tree / "new.txt", "work\n")
    elif scen == "rm_ignored":
        _write(tree / "out" / "result.json", "{}\n")
    elif scen == "rm_unlanded":
        _write(tree / target, "own\n")
        _g(tree, "commit", "-qam", "past the route")
    try:
        WT.remove(main, tree, by="t", on="2026-10-29", why="world", root=board)
        refused = False
    except WT.WorktreeRefused:
        refused = True
    rows = AS._rows(AS.ledger_path(board))
    res.update(refused=refused, tree_exists=tree.exists(), store_intact=(store / "live.jsonl").exists(),
               unbound=bool(rows) and rows[-1]["event"] == "unbound")
    if link is not None and scen == "rm_junction":
        # D0: git's own forced removal of the same tree (E6)
        subprocess.run(["git", "-C", str(main), "worktree", "remove", "--force", str(tree)],
                       capture_output=True, env=git_env.scratch_env(main))
        res["d0_store_deleted"] = not (store / "live.jsonl").exists()
    return res


def judge(r: dict) -> list:
    s, miss = r["scenario"], []
    if s in REMOVE_PLANTS:
        if not r["refused"] or not r["tree_exists"]:
            miss.append("removal_plant_let_through")
        if not r["store_intact"] and s != "rm_junction":
            miss.append("store_lost")
        if s == "rm_junction" and not r.get("d0_store_deleted"):
            miss.append("d0_did_not_delete")        # W3: the harm must be real to be worth refusing
    elif s == "rm_clean":
        if r["refused"] or r["tree_exists"] or not r["unbound"]:
            miss.append("removal_twin_refused")
    elif s in LAND_PLANTS:
        if r["rc"] == 0 or r["moved"]:
            miss.append("landing_plant_let_through")
        if s == "land_peer_path" and not r["names_peer"]:
            miss.append("refusal_names_no_peer")
        if s == "land_peer_path" and not r["d0_drops_peer"]:
            miss.append("d0_did_not_drop")
    else:  # landing twins
        if r["rc"] != 0 or not r["moved"]:
            miss.append("landing_twin_refused")
        if not r["peer_kept"]:
            miss.append("peer_line_lost")
        if not r["keep_kept"]:
            miss.append("own_edit_lost")
        if not r["tree_ff"]:
            miss.append("tree_not_fast_forwarded")
        if s == "sync_then_land" and not r.get("synced"):
            miss.append("sync_failed")
    return miss


def run_seed(seed: int, worlds: int):
    rng = random.Random(seed)
    per, miss = Counter(), Counter()
    for i in range(worlds):
        scen = SCENARIOS[i % len(SCENARIOS)]
        base = Path(tempfile.mkdtemp(prefix="mc-s28f-wt-"))
        try:
            r = world(rng, scen, base)
        finally:
            for p in sorted(base.glob("wt-*")):
                d = p / "data"
                if os.path.isdir(d) and (os.path.islink(d) or (hasattr(os.path, "isjunction") and os.path.isjunction(d))):
                    os.rmdir(d) if os.name == "nt" else os.unlink(d)
                shutil.rmtree(p, ignore_errors=True)
            subprocess.run(["git", "-C", str(base / "main"), "worktree", "prune"], capture_output=True,
                           env=git_env.scratch_env(base / "main"))
            shutil.rmtree(base, ignore_errors=True)
        per[scen] += 1
        for m in judge(r):
            miss[f"{m}:{scen}"] += 1
    return {"worlds": worlds, "per_scenario": dict(per), "misses": dict(miss)}


def run(seeds, worlds: int) -> dict:
    out = {s: run_seed(s, worlds) for s in seeds}
    again = run_seed(seeds[0], worlds)
    ms = lambda t, pred: [k for k in t["misses"] if pred(k)]   # noqa: E731
    inv = {
        "W1 every removal plant refused, every removal twin removes and unbinds": all(
            not ms(t, lambda k: k.split(":")[1] in REMOVE_PLANTS + ("rm_clean",) and not k.startswith("d0_"))
            for t in out.values()),
        "W2 landing twins land keeping peers and own edits; plants refused, the peer named": all(
            not ms(t, lambda k: k.split(":")[1] in LAND_PLANTS + ("land_free_path", "sync_then_land")
                   and not k.startswith("d0_")) for t in out.values()),
        "W3 D0 deletes the store behind a junction and drops the peer's line": all(
            not ms(t, lambda k: k.startswith("d0_")) for t in out.values()),
        "W4 the same seed twice gives the same counts": again == out[seeds[0]],
    }
    return {"gate": "mc_s28f_worktree_tool", "seeds": list(seeds), "worlds_per_seed": worlds, "R24": R24,
            "invariants": inv, "worlds": out,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=6 * len(SCENARIOS))
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []), a.worlds)
    text = json.dumps(res, indent=1, default=str, ensure_ascii=False)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
