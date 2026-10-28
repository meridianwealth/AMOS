r"""F119 / CL-428 gate — does the commit and claim route refuse exactly the acts
ARCH-06 §28.F(ii) (v1.7, addendum 932) refuses, across random estates? The
reference model is `research/R-GIT-4-WORKTREE-SESSION-BINDING.md` §3–§4; this
gate re-states its rules as an ORACLE written from the clause, not from the
code, and runs the REAL `session_binding.check` on real git worktrees.

    py -3.14 scripts/mc_s28f_tree_binding.py              # fixed seeds
    py -3.14 scripts/mc_s28f_tree_binding.py --seed 99    # plus a fresh one
    py -3.14 scripts/mc_s28f_tree_binding.py --record     # the dated record

READ-ONLY on the estate: each seed builds ONE scratch repository with a main
tree and four linked worktrees in the system temp folder, removed after with
rmtree and `git worktree prune` (never the plain removal command, CL-167).

A WORLD is a random board — four to seven sessions, each handed before or
after the amendment, with a tree or without, some closed, some rebound, one
optional assistant role — and one ACT: a session acting from one of the trees,
or from a separate clone, with a random path set.

ARMS
  D2   the built check (`session_binding.check`).
  D0   the pre-fold route: every act allowed (nothing read the tree).
ORACLE (from 28.F, written first):
  allow  iff the tree is this repository's, AND the actor's newest binding
         (a hand with a tree, a bound row, or — for an OPEN hand dated on or
         before 2026-10-28 with no tree — the shared tree) is THIS tree, AND,
         for the assistant role, every path is in the governance record.

INVARIANTS (fixed before the first run):
  B1 D2 equals the oracle on every world.
  B2 every refusal names the clause.
  B3 D0 lets through every act the oracle refuses (the cost of no binding),
     and there are such acts on every seed.
  B4 every refusal class the matrix names occurs on every seed (foreign
     tree, no hand, bound elsewhere, tree held by another, unbound tree,
     assistant outside its paths), so no class is untested by chance.
  B5 the same seed twice gives the same counts.
  (Amended before the record, 2026-10-28: worlds now bind a session to the
  CLONE as well. The first version passed with the common-dir rule removed,
  because another rule always refused first; B1 with that row is the test.)
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report, git_env   # noqa: E402
from adaptive_apex.governance import session_binding as SB  # noqa: E402

FIXED_SEEDS = (20261028, 428)
RECORD = REPO / "artifacts" / "mc_s28f_tree_binding" / "run_2026-10-28.json"
PRE, POST = "2026-10-20", "2026-10-29"
GOV = ["MILESTONE_LEDGER.md", "research/R-X.md", "CLAUDE.md", "FIX_DRILL.md"]
CODE = ["adaptive_apex/x.py", "tools/y.py"]
CLASSES = ("foreign", "no_hand", "bound_elsewhere", "held_by_other", "unbound", "assistant_paths")

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["an act from a foreign clone, by an unhanded session, from a tree bound to another, by a "
            "session bound elsewhere, from an unbound tree, and the assistant landing code each REFUSED (B1, B4)"],
    "green": ["a session in its own tree, a grandfathered session in the shared tree, and the assistant "
              "landing the governance record each ALLOWED (B1)"],
    "same_path": "every world reads through session_binding.check, the function safe_commit and fold_claim "
                 "call via route_refusal; D0 is the alternative, modelled",
    "seeds": {"fixed": [20261028, 428], "fresh": "--seed N, any integer"},   # == FIXED_SEEDS
}
assert list(FIXED_SEEDS) == R24["seeds"]["fixed"], "the R24 literal must name the fixed seeds"


def _g(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True,
                          env=git_env.scratch_env(repo)).stdout.strip()


def estate(base: Path):
    main = base / "main"
    main.mkdir(parents=True)
    _g(main, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false")):
        _g(main, "config", k, v)
    (main / "a.txt").write_text("1\n", encoding="utf-8")
    _g(main, "add", "a.txt")
    _g(main, "commit", "-q", "-m", "c1")
    wts = []
    for i in range(4):
        w = base / f"wt{i}"
        _g(main, "worktree", "add", "-q", "-b", f"s/{i}", str(w))
        wts.append(w)
    clone = base / "clone"
    subprocess.run(["git", "clone", "-q", str(main), str(clone)], check=True, env=git_env.scratch_env(clone))
    return main, wts, clone


def oracle(actor, tree, paths, board, main, clone):
    """(allow, class) from 28.F's text."""
    if SB.canon(tree) == SB.canon(clone):
        return False, "foreign"
    newest = {}
    open_pre = set()
    state = {}
    for e in board:
        if e["event"] == "handed":
            state[e["cluster"]] = (e["session"], e["on"], "OPEN")
            if e.get("tree"):
                newest[e["session"]] = (e["tree"], "engineering")
        elif e["event"] == "closed":
            s, on, _ = state[e["cluster"]]
            state[e["cluster"]] = (s, on, "CLOSED")
        elif e["event"] == "bound":
            newest[e["session"]] = (e["tree"], e["role"])
    for s, on, st in state.values():
        if st == "OPEN" and on <= SB.AMENDMENT_ON:
            open_pre.add(s)
    bind = {s: v for s, v in newest.items()}
    for s in open_pre:
        bind.setdefault(s, (str(main), "engineering"))
    if actor not in bind:
        return False, "no_hand"
    btree, role = bind[actor]
    if SB.canon(btree) != SB.canon(tree):
        holders = [s for s, (t, _r) in bind.items() if s != actor and SB.canon(t) == SB.canon(tree)]
        if holders:
            return False, "held_by_other"
        if SB.canon(tree) == SB.canon(main):
            return False, "bound_elsewhere"
        return False, "unbound"
    if role == "assistant" and any(p not in GOV and not p.startswith("research/") for p in paths):
        return False, "assistant_paths"
    return True, "allowed"


def world(rng, main, wts, clone):
    sessions = [f"S{i}" for i in range(rng.randint(4, 7))]
    board, n = [], 0
    trees = list(wts)
    rng.shuffle(trees)
    for s in sessions:
        n += 1
        kind = rng.choice(["pre_none", "post_tree", "post_tree", "post_none", "closed_pre", "rebound", "unhanded"])
        if kind == "unhanded":
            continue
        on = PRE if kind in ("pre_none", "closed_pre") else POST
        e = {"event": "handed", "cluster": f"F{n}", "session": s, "by": "t", "rows": ["CL-1"], "on": on}
        if kind in ("post_tree", "rebound") and trees:
            e["tree"] = str(trees[n % len(trees)])
        board.append(e)
        if kind == "closed_pre":
            board.append({"event": "closed", "cluster": f"F{n}", "by": "t", "on": POST, "verdict": {}})
        if kind == "rebound":
            board.append({"event": "bound", "cluster": "", "session": s, "tree": str(rng.choice(wts)),
                          "role": "engineering", "by": "t", "why": "moved", "on": POST})
    # R-GIT-4 section 4's "a separate CLONE bound on the board": without it the
    # common-dir rule is never the ONLY rule standing (found by mutating it:
    # the first version of this gate read no misses with the rule removed)
    if rng.random() < 0.2:
        board.append({"event": "bound", "cluster": "", "session": rng.choice(sessions), "tree": str(clone),
                      "role": "engineering", "by": "t", "why": "a clone bound by hand", "on": POST})
    if rng.random() < 0.4:
        board.append({"event": "bound", "cluster": "", "session": "amos-assistant", "tree": str(main),
                      "role": "assistant", "by": "t", "why": "R-F119-1", "on": POST})
        sessions.append("amos-assistant")
    actor = rng.choice(sessions + ["S-unknown"])
    tree = rng.choice([main] + list(wts) + [clone])
    # half the acts from the tree the actor's own rows name (small-N cells,
    # the break test: the ALLOWED and assistant cells were 3 to 34 a seed)
    own = [e.get("tree") for e in board if e.get("session") == actor and e.get("tree")]
    if rng.random() < 0.5:
        tree = Path(own[-1]) if own else main
    paths = rng.choice([GOV[:2], CODE, GOV + CODE[:1]])
    return actor, tree, paths, board


def run_seed(seed: int, worlds: int) -> dict:
    rng = random.Random(seed)
    base = Path(tempfile.mkdtemp(prefix="mc-s28f-"))
    try:
        main, wts, clone = estate(base)
        miss, per, d0_through, refused_named = Counter(), Counter(), 0, True
        for _ in range(worlds):
            actor, tree, paths, board = world(rng, main, wts, clone)
            allow, klass = oracle(actor, tree, paths, board, main, clone)
            v = SB.check(actor, tree, events=board, main_tree=main, paths=paths)
            per[klass] += 1
            if v.ok != allow:
                miss[f"d2_{'allowed' if v.ok else 'refused'}:{klass}"] += 1
            if not v.ok and not v.message.startswith("REFUSED under ARCH-06 §28.F"):
                refused_named = False
            if not allow:
                d0_through += 1               # D0 allowed every act
        return {"worlds": worlds, "per_class": dict(sorted(per.items())), "misses": dict(miss),
                "d0_let_through": d0_through, "refusals_name_the_clause": refused_named}
    finally:
        for p in sorted(base.glob("wt*")) + [base / "clone"]:
            shutil.rmtree(p, ignore_errors=True)
        subprocess.run(["git", "-C", str(base / "main"), "worktree", "prune"], capture_output=True,
                       env=git_env.scratch_env(base / "main"))
        shutil.rmtree(base, ignore_errors=True)


def run(seeds, worlds: int) -> dict:
    out = {s: run_seed(s, worlds) for s in seeds}
    again = run_seed(seeds[0], worlds)
    inv = {
        "B1 D2 equals the oracle on every world": all(not t["misses"] for t in out.values()),
        "B2 every refusal names the clause": all(t["refusals_name_the_clause"] for t in out.values()),
        "B3 D0 lets through every act the oracle refuses, and there are such acts": all(
            t["d0_let_through"] == sum(v for k, v in t["per_class"].items() if k != "allowed") > 0
            for t in out.values()),
        "B4 every refusal class occurs on every seed": all(
            all(t["per_class"].get(c, 0) > 0 for c in CLASSES) for t in out.values()),
        "B5 the same seed twice gives the same counts": again == out[seeds[0]],
    }
    return {"gate": "mc_s28f_tree_binding", "seeds": list(seeds), "worlds_per_seed": worlds, "R24": R24,
            "invariants": inv, "worlds": out,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=1000)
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
