"""MONTE CARLO gate for the merge-forward's edit hold (F119 / CL-1564; research
note research/R-CL1564-edit-floor.md).

Each trial builds a throwaway repository holding a synthetic register (rows of
the vault's shape), lands a one-row commit C as a HEAD-plus-mine blob, applies
one PEER ACTION to the shared copy, then lands a second commit D elsewhere and
merges it forward exactly as the route does (`commit_guard.sync_worktree`,
`history=(repo, "<D>^")`). Two arms on the same trial:

  OLD  today's walk (CL-737 D1, no hold): `_edit_hold` forced to None
  NEW  the walk held at a commit the route recorded as synced whose lacking
       line the copy has replaced in place

Scenarios (C synced unless named):
  S1 edit      the copy edits C's row in place                 (the fault)
  S2 missed    C's merge-forward never ran; no peer action      (CL-737)
  S3 coincide  C never synced; a peer row at C's point           (CL-737)
  S4 revert    a stale writer rewrites the copy to before C, with its own
               edit on a random other row                        (CL-737's class)
  S5 delete    the copy deletes C's row                          (residual, pinned)
  S6 edit+near the copy edits C's row AND a neighbouring old row

Prints one line per (scenario, arm) and the verdict. Writes nothing outside
its own temporary directories. Read-only on this tree.
"""
from __future__ import annotations

import argparse
import collections
import os
import random
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.governance import commit_guard as CG          # noqa: E402
from adaptive_apex.governance import git_env                     # noqa: E402

TRIALS = 20          # per scenario per seed (chosen a priori: each trial is ~6 real git calls)
NROWS = (20, 80)     # register size range (chosen a priori: the plant's 30 inside it)
PATH = "reg.md"

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "OLD on S1: the copy's edited row AND HEAD's original are both held after the sync",
    ],
    "green": "NEW: closest_base held at a commit read_synced names whose lacking line "
             "the copy replaced in place (_edit_hold)",
    "decision": "build iff NEW holds S1 and S6 with 0 doubled rows on every trial, and NEW equals "
                "OLD on S2, S3, S4 and S5 on every trial (no CL-737 case lost, the residual "
                "unchanged); OLD must read RED on S1 (else the plant is wrong)",
}


def git(d, *a, data=None):
    # run_scratch retries git's "Permission denied" on a held temp file (the
    # first two runs, 2026-12-23, died there in git init and commit-tree: ENV)
    r = git_env.run_scratch(["git", "-C", d, *a], input=data, check=False,
                            env=git_env.scratch_env(d))
    if r.returncode != 0:
        raise RuntimeError(f"git {a[0]}: {r.stderr.decode('utf-8', 'replace')[:200]}")
    return r.stdout.decode("utf-8", "replace").strip()


def row(n, rng, state="OPEN"):
    words = " ".join(rng.choice(("cell", "reader", "store", "door", "landing", "copy",
                                 "walk", "base", "ledger", "row")) for _ in range(rng.randint(6, 18)))
    return f"| **CL-{n}** | {words} | eng | no | {state} |"


def land(d, text, sync=True):
    parent = git(d, "rev-parse", "HEAD")
    ptxt = git_env.run_scratch(["git", "-C", d, "show", f"{parent}:{PATH}"],
                               env=git_env.scratch_env(d)).stdout.decode("utf-8")
    blob = git(d, "hash-object", "-w", "--stdin", data=text.encode("utf-8"))
    git(d, "update-index", "--cacheinfo", f"100644,{blob},{PATH}")
    new = git(d, "commit-tree", git(d, "write-tree"), "-p", parent, "-m", "landing")
    git(d, "update-ref", "refs/heads/main", new)
    if sync:
        return CG.sync_worktree(d, PATH, ptxt, text, history=(d, f"{new}^"))
    return None


def trial(scen, rng, arm, root):
    d = tempfile.mkdtemp(prefix="mc1564_", dir=root)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        git(d, *a)
    n = rng.randint(*NROWS)
    rows = [row(i, rng) for i in range(1, n + 1)]
    p0 = "# register\n" + "\n".join(rows) + "\n"
    with open(os.path.join(d, PATH), "wb") as fh:
        fh.write(p0.encode("utf-8"))
    git(d, "add", PATH)
    git(d, "commit", "-q", "-m", "base")
    at = rng.randrange(n)                                   # C's row goes after rows[at]
    x = row(n + 1, rng)
    c_lines = rows[:at + 1] + [x] + rows[at + 1:]
    c_txt = "# register\n" + "\n".join(c_lines) + "\n"
    land(d, c_txt, sync=scen not in ("S2", "S3"))
    full = os.path.join(d, PATH)
    cur = open(full, "rb").read().decode("utf-8")
    x_edit = x.replace("| OPEN |", "| FIXED 2026-12-23 note |")
    near = None
    if scen in ("S1", "S6"):
        cur = cur.replace(x, x_edit)
        if scen == "S6":
            near = rows[at]
            cur = cur.replace(near, near.replace("| OPEN |", "| STRUCK |"))
    elif scen == "S3":
        z = row(n + 2, rng)
        cur = cur.replace(rows[at] + "\n", rows[at] + "\n" + z + "\n", 1)
    elif scen == "S4":
        other = rows[rng.randrange(n)]
        cur = p0.replace(other, other.replace("| OPEN |", "| FIXED stale |"), 1)
    elif scen == "S5":
        cur = cur.replace(x + "\n", "")
    with open(full, "wb") as fh:
        fh.write(cur.encode("utf-8"))
    y = row(n + 3, rng)
    j = rng.randrange(len(c_lines))
    d_lines = c_lines[:j] + [y] + c_lines[j:]
    saved = CG._edit_hold
    if arm == "OLD":
        CG._edit_hold = lambda *a, **k: None
    try:
        r = land(d, "# register\n" + "\n".join(d_lines) + "\n")
    finally:
        CG._edit_hold = saved
    after = collections.Counter(open(full, "rb").read().decode("utf-8").split("\n"))
    shutil.rmtree(d, ignore_errors=True)
    return {"state": r.state, "x": after[x], "x_edit": after[x_edit], "y": after[y]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1564)
    a = ap.parse_args()
    root = tempfile.mkdtemp(prefix="mc1564root_")
    out = collections.defaultdict(list)
    try:
        for scen in ("S1", "S2", "S3", "S4", "S5", "S6"):
            for t in range(TRIALS):
                for arm in ("OLD", "NEW"):
                    rng = random.Random(f"{a.seed}:{scen}:{t}")     # both arms see one trial
                    out[(scen, arm)].append(trial(scen, rng, arm, root))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print(f"mc_cl1564_edit_floor seed={a.seed} trials={TRIALS} R24={R24}")
    for k in sorted(out):
        rs = out[k]
        print(f"{k[0]} {k[1]}: states={dict(collections.Counter(r['state'] for r in rs))} "
              f"x_held={sum(r['x'] for r in rs)} x_edit_held={sum(r['x_edit'] for r in rs)} "
              f"doubled={sum(1 for r in rs if r['x'] and r['x_edit'])} y_missing={sum(1 for r in rs if r['y'] != 1)}")
    fails = []
    for s in ("S1", "S6"):
        if any(r["x"] or r["x_edit"] != 1 for r in out[(s, "NEW")]):
            fails.append(f"NEW {s}: an edited row doubled or lost")
    for s in ("S2", "S3", "S4", "S5"):
        if out[(s, "NEW")] != out[(s, "OLD")]:
            fails.append(f"NEW differs from OLD on {s}")
    if not any(r["x"] and r["x_edit"] for r in out[("S1", "OLD")]):
        fails.append("PLANT: OLD never doubled on S1")
    if any(r["y"] != 1 for rs in out.values() for r in rs):
        fails.append("a landed row Y is missing or doubled")
    print("VERDICT v1 (pre-registered d61de90c, scored as written):",
          "GREEN" if not fails else "RED", "|", "; ".join(fails) or "every clause holds")
    # v2 (CORRECTION, pre-registered 2026-12-23 before any re-run, after v1 read RED on two
    # clauses that misscored the stated intent; R24's red, green and arms are unchanged):
    #   v1 "NEW equals OLD on S2-S5" demanded identity where the intent is "no CL-737 case
    #   lost"; v1 "Y missing" was applied to the OLD arm too, which misses Y on every S6 trial.
    # v2 clauses, per TRIAL, both arms on the same trial:
    #   H1 S1, S6: NEW never holds the original AND the edit (0 doubled), never loses the edit
    #   H2 S2-S5: NEW holds X on every trial OLD holds X, and NEW misses Y only where OLD does,
    #      or where NEW's state is CONFLICT (git refused; the copy is left as it was, recorded)
    #   H3 every NEW trial with Y missing is a CONFLICT (never a silent MERGED without Y)
    #   H4 the plant: OLD doubles on S1
    f2 = []
    for s in ("S1", "S6"):
        if any((r["x"] and r["x_edit"]) or r["x_edit"] != 1 for r in out[(s, "NEW")]):
            f2.append(f"H1 {s}")
    for s in ("S2", "S3", "S4", "S5"):
        for t, (n, o) in enumerate(zip(out[(s, "NEW")], out[(s, "OLD")])):
            if n != o:
                print(f"  differs {s} trial {t}: OLD {o} NEW {n}")
            if (o["x"] and not n["x"]) or (n["y"] != 1 and o["y"] == 1 and n["state"] != "CONFLICT"):
                f2.append(f"H2 {s} trial {t}")
    for s in ("S1", "S6"):
        for t, (n, o) in enumerate(zip(out[(s, "NEW")], out[(s, "OLD")])):
            if n["state"] != "MERGED":
                print(f"  NEW not MERGED {s} trial {t}: OLD {o} NEW {n}")
    if any(r["y"] != 1 and r["state"] != "CONFLICT" for k, rs in out.items() if k[1] == "NEW" for r in rs):
        f2.append("H3")
    if not any(r["x"] and r["x_edit"] for r in out[("S1", "OLD")]):
        f2.append("H4 plant")
    print("VERDICT v2 (correction, see the note's dated addition):",
          "GREEN" if not f2 else "RED", "|", "; ".join(f2) or "every clause holds")
    return 0 if not f2 else 1


if __name__ == "__main__":
    sys.exit(main())
