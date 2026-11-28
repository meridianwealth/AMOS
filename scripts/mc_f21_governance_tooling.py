"""Monte Carlo / break-test gate for F21-GOVERNANCE-TOOLING
(research/R-F21-governance-tooling.md).

Three legs, each running the PRE-F21 reader and the F21 reader over the same
planted worlds whose truth is known by construction, then over real history:

  CL-111  STATUS    generated Status cells (the live census's shapes: a
                    leading word from the declared vocabulary, decoration,
                    struck spans, BUILT in trailing prose). Truth: the cell
                    DECLARES BUILT iff its first unstruck word is BUILT.
                    Readers: `BUILT in status` (pre-F21) vs `declared_state`.
                    Real leg: every row of the live registers.
  CL-101  SURVIVAL  throwaway git repos: a build commit on day D, then one
                    event — a revert (same day or next), a hand revert that
                    leaves only blank lines and an import, a whitespace-only
                    reformat, an in-file move, an unrelated later edit, a
                    full rewrite. Truth: the build's substantive content is
                    at HEAD. Readers: the earliest commit on/after D touching
                    the file (pre-F21) vs `done_index._touched_since_detail`.
                    Real leg: CL-101's logged instance at `e0eef19`.
  CL-103  STAGING   generated ledgers: HEAD plus peers' uncommitted addenda
                    and the caller's own, with one event — none, a silent
                    rewrite of a HEAD line, a struck correction, a new
                    duplicate heading, a peer addendum still mid-write.
                    Readers: stage_slice's HEAD+mine (pre-F21) vs
                    `ledger_stage.prove_stageable`. Real leg: every
                    consecutive pair of ledger commits in the last N.

Exit 0 iff the F21 reader makes no error on any planted world AND every
plant below reads RED.

The honest limit: the worlds are the shapes this repo has PRODUCED; a reader
can still fail on a shape nobody has written yet, which is why each leg also
replays real history.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import done_index as di            # noqa: E402
from adaptive_apex.governance.ledger_stage import prove_stageable  # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-substring: the CL-111 leg graded with the pre-F21 `BUILT in status` reader -> RED (open rows graded done)",
            "--plant-no-survival: the CL-101 leg graded with the pre-F21 touch-only rule -> RED (reverted builds verify)",
            "--plant-slice: the CL-103 leg staged with stage_slice's HEAD+mine -> RED (peers' addenda dropped)"],
    "green": ["the unplanted run: zero F21-reader errors on every planted world of all three legs; exit 0"],
    "same_path": "each leg's two readers see the identical generated world",
    "seeds": {"fixed": [20261006], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_f21_governance_tooling.json")

# ----------------------------------------------------------------- CL-111

VOCAB = ("OPEN", "OPEN-NOT-BLOCKING", "BLOCKED", "BUILT", "DEFERRED", "CLOSED",
         "STRUCK", "RESOLVED", "WITHDRAWN", "FIXED", "SUBSUMED", "record")
DECOR = ("", "**", "☑ **", "☐ ", "✅ **", "▶ **")


def _status(rng):
    lead = rng.choice(VOCAB)
    cell = rng.choice(DECOR) + lead + (" 2026-10-0%d" % rng.randint(1, 6))
    struck = None
    if rng.random() < 0.15:                      # a retracted leading word
        struck = rng.choice(VOCAB)
        cell = f"~~{struck}~~ " + cell
    if rng.random() < 0.4:                       # BUILT in trailing prose
        cell += rng.choice((" — mechanism BUILT 2026-10-05 (addendum 580); "
                            "wiring NOT done", "; the record half is BUILT",
                            " (module X is BUILT and tested)"))
    truth = lead == "BUILT"
    return cell, truth


def leg_status(seed, worlds, plant):
    rng = random.Random(seed)
    old_err = new_err = 0
    for _ in range(worlds):
        cell, truth = _status(rng)
        old = "BUILT" in cell
        new = (old if plant else di.declared_state(cell) == "BUILT")
        old_err += old != truth
        new_err += new != truth
    # real leg: the live registers
    from adaptive_apex.governance.id_registry import build_index
    rows = [i for i in build_index().issuances
            if i.cells and getattr(i, "shape_ok", True)]
    disagree = []
    for i in rows:
        st = i.cell("Status") or i.cell("State") or ""
        if ("BUILT" in st) != (di.declared_state(st) == "BUILT"):
            disagree.append((i.qualified, di.declared_state(st)))
    return {"worlds": worlds, "old_errors": old_err, "new_errors": new_err,
            "live_rows": len(rows), "live_disagreements": disagree}


# ----------------------------------------------------------------- CL-101

BODY = ["import json", "", "def build_{k}(x):", "    total = x * {k} + 7",
        "    return {{'k': {k}, 'total': total}}", "", "LIMIT_{k} = {k}00"]


def _g(repo, *args, date=None):
    env = git_env.scrubbed()
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
    return subprocess.run(["git", *args], cwd=repo, env=env, text=True,
                          capture_output=True, check=True).stdout.strip()


EVENTS = ("REVERT_SAME_DAY", "REVERT_NEXT_DAY", "DELETE_SAME_DAY",
          "HAND_REVERT_TRIVIAL_LEFT", "WHITESPACE", "MOVE_IN_FILE",
          "UNRELATED_LATER", "REWRITE_ALL")
#: truth: does the build's substantive content exist at HEAD?
TRUTH = {"REVERT_SAME_DAY": False, "REVERT_NEXT_DAY": False,
         "DELETE_SAME_DAY": False, "HAND_REVERT_TRIVIAL_LEFT": False,
         "WHITESPACE": True, "MOVE_IN_FILE": True, "UNRELATED_LATER": True,
         "REWRITE_ALL": False}


def _world(root, k, event):
    repo = os.path.join(root, f"w{k}")
    os.makedirs(repo)
    _g(repo, "init", "-q")
    _g(repo, "config", "user.email", "mc@f21")
    _g(repo, "config", "user.name", "mc")
    f = os.path.join(repo, "f.py")
    open(f, "w").write("# base\nBASE = 1\n")
    _g(repo, "add", "f.py")
    _g(repo, "commit", "-qm", "base", date="2026-01-09T12:00:00")
    built = [ln.format(k=k) for ln in BODY]
    open(f, "w").write("# base\nBASE = 1\n" + "\n".join(built) + "\n")
    _g(repo, "commit", "-qam", "build", date="2026-01-10T12:00:00")
    same, nxt = "2026-01-10T12:00:30", "2026-01-11T12:00:00"
    if event == "REVERT_SAME_DAY":
        _g(repo, "revert", "--no-edit", "HEAD", date=same)
    elif event == "REVERT_NEXT_DAY":
        _g(repo, "revert", "--no-edit", "HEAD", date=nxt)
    elif event == "DELETE_SAME_DAY":
        _g(repo, "rm", "-q", "f.py")
        _g(repo, "commit", "-qm", "delete", date=same)
    elif event == "HAND_REVERT_TRIVIAL_LEFT":
        open(f, "w").write("# base\nBASE = 1\nimport json\n\n")
        _g(repo, "commit", "-qam", "hand revert", date=nxt)
    elif event == "WHITESPACE":
        open(f, "w").write("# base\nBASE = 1\n" + "\n".join(
            ln.replace(" = ", "  =  ") for ln in built) + "\n")
        _g(repo, "commit", "-qam", "reformat", date=nxt)
    elif event == "MOVE_IN_FILE":
        open(f, "w").write("\n".join(built) + "\n# base\nBASE = 1\n")
        _g(repo, "commit", "-qam", "move", date=nxt)
    elif event == "UNRELATED_LATER":
        open(f, "a").write("EXTRA = 2\n")
        _g(repo, "commit", "-qam", "later", date=nxt)
    elif event == "REWRITE_ALL":
        open(f, "w").write("# base\nBASE = 1\n" + "\n".join(
            ln.replace(f"build_{k}", f"make_{k}").replace("total", "acc")
              .replace(f"LIMIT_{k}", f"CAP_{k}") for ln in built) + "\n")
        _g(repo, "commit", "-qam", "rewrite", date=nxt)
    return repo


def leg_survival(seed, per_event, plant):
    rng = random.Random(seed)
    root = tempfile.mkdtemp(prefix="mc_f21_")
    saved = di.REPO_ROOT
    tally = {e: {"truth": TRUTH[e], "n": 0, "old_verified": 0,
                 "new_verified": 0} for e in EVENTS}
    try:
        k = 0
        order = [e for e in EVENTS for _ in range(per_event)]
        rng.shuffle(order)
        for event in order:
            k += 1
            repo = _world(root, k, event)
            di.REPO_ROOT = type(saved)(repo)
            # F74 / CL-832: EVERY done_index cache, not only the blame cache. CL-698 added a path-log
            # cache keyed on the rev string "HEAD", so each world read the FIRST repository's log and
            # nothing was ever credited (18 errors, all 8 events). Production clears them all per index.
            di._clear_caches()
            log = di._git("log", "HEAD", "--since=2026-01-10T00:00:00",
                          "--reverse", "--format=%h", "--", "f.py")
            old = bool(log)
            if plant:
                new = old
            else:
                new = di._touched_since_detail("f.py", "2026-01-10")[0] is not None
            t = tally[event]
            t["n"] += 1
            t["old_verified"] += old
            t["new_verified"] += new
    finally:
        di.REPO_ROOT = saved
        di._clear_caches()
        shutil.rmtree(root, ignore_errors=True)
    old_err = sum(t["old_verified"] if not t["truth"] else t["n"] - t["old_verified"]
                  for t in tally.values())
    new_err = sum(t["new_verified"] if not t["truth"] else t["n"] - t["new_verified"]
                  for t in tally.values())
    # real leg: CL-101's logged instance
    di._clear_caches()
    real_old = di._git("log", "e0eef19", "--since=2026-10-03T00:00:00",
                       "--reverse", "--format=%h", "--",
                       "scripts/mc_cost_block_symbol_ns.py").splitlines()[:1]
    real_new = di._touched_since_detail("scripts/mc_cost_block_symbol_ns.py",
                                        "2026-10-03", "e0eef19")
    return {"per_event": tally, "old_errors": old_err, "new_errors": new_err,
            "real_e0eef19": {"pre_f21_credits": real_old,
                             "f21_credits": real_new[0],
                             "f21_not_surviving": list(real_new[1])}}


# ----------------------------------------------------------------- CL-103

def _addendum(n, body="text", seams=True):
    s = f"## Addendum {n} — title {n}\n\n{body} {n}\n"
    if seams:
        s += f"\nRULINGS: none\nFILES: `x{n}.py`\n"
    return s + "\n"


LEDGER_EVENTS = ("NONE", "SILENT_REWRITE", "STRUCK_CORRECTION",
                 "NEW_DUPLICATE", "PEER_MID_WRITE")
#: truth: may the working tree be committed whole?
STAGEABLE = {"NONE": True, "SILENT_REWRITE": False, "STRUCK_CORRECTION": True,
             "NEW_DUPLICATE": False, "PEER_MID_WRITE": False}


def _slice(head, wt, mine):
    """stage_slice.py's algorithm, transcribed from its pre-F21 body."""
    mark = f"## Addendum {mine} —"
    i = wt.index("\n" + mark)
    rest = wt[i + 1:]
    import re
    nxt = re.search(r"^## Addendum \d+ —", rest[len(mark):], re.M)
    mine_text = rest if not nxt else rest[: len(mark) + nxt.start()]
    return (head if head.endswith("\n") else head + "\n") + mine_text.rstrip("\n") + "\n"


def leg_staging(seed, worlds, plant, real_commits):
    rng = random.Random(seed)
    old_dropped = new_err = slice_err = 0
    by_event = {e: {"n": 0, "f21_ok": 0} for e in LEDGER_EVENTS}
    for _ in range(worlds):
        # numbered inside the seam era (>= 402): the first run numbered from
        # 1, where the RULINGS/FILES seams are not mandatory, and so measured
        # 216 "errors" that were the WORLD being off-domain, not the stager
        n0 = 500 + rng.randint(5, 30)
        head = "# LEDGER\n\n" + "".join(_addendum(n) for n in range(500, n0 + 1))
        peers = list(range(n0 + 1, n0 + 1 + rng.randint(0, 4)))
        mine = n0 + len(peers) + 1
        event = rng.choice(LEDGER_EVENTS)
        wt = head
        target = rng.randint(500, n0)
        if event == "SILENT_REWRITE":
            wt = wt.replace(f"text {target}\n", "rewritten silently\n", 1)
        elif event == "STRUCK_CORRECTION":
            wt = wt.replace(f"text {target}\n",
                            f"~~text {target}~~ *(struck 2026-10-06: "
                            f"wrong)* corrected\n", 1)
        for p in peers:
            wt += _addendum(p, seams=not (event == "PEER_MID_WRITE" and p == peers[-1]))
        if event == "PEER_MID_WRITE" and not peers:
            wt += _addendum(mine + 1, seams=False)       # a peer starting now
        if event == "NEW_DUPLICATE":
            wt += _addendum(n0)                           # a peer reused a number
        wt += _addendum(mine)
        truth = STAGEABLE[event]
        staged = _slice(head, wt, mine)
        dropped = sum(1 for p in peers if f"## Addendum {p} —" not in staged)
        old_dropped += dropped
        if plant:
            ok = True                     # the slice never refuses anything
            slice_err += (dropped > 0) + (ok != truth)
        else:
            v = prove_stageable(head, wt, (mine,))
            ok = v.ok
            travelled = {n for n, _ in v.travelling}
            if ok and not set(peers) <= travelled:
                new_err += 1               # a peer's addendum not named
        new_err += (ok != truth) if not plant else 0
        by_event[event]["n"] += 1
        by_event[event]["f21_ok"] += ok
    # real leg: consecutive ledger commits
    shas = subprocess.run(["git", "log", f"-{real_commits}", "--format=%H",
                           "--", "MILESTONE_LEDGER.md"], cwd=REPO, text=True,
                          capture_output=True, env=git_env.scrubbed()).stdout.split()
    refused, travelled_any = [], 0
    for child, parent in zip(shas, shas[1:]):
        a = subprocess.run(["git", "show", f"{parent}:MILESTONE_LEDGER.md"],
                           cwd=REPO, capture_output=True, env=git_env.scrubbed()).stdout.decode("utf-8", "replace")
        b = subprocess.run(["git", "show", f"{child}:MILESTONE_LEDGER.md"],
                           cwd=REPO, capture_output=True, env=git_env.scrubbed()).stdout.decode("utf-8", "replace")
        v = prove_stageable(a, b)
        if v.lost or v.new_duplicates:
            refused.append({"commit": child[:7], "lost": len(v.lost),
                            "new_duplicates": list(v.new_duplicates)})
    return {"worlds": worlds, "by_event": by_event,
            "pre_f21_peer_addenda_dropped": old_dropped,
            "f21_errors": new_err if not plant else slice_err,
            "real_pairs": max(0, len(shas) - 1),
            "real_pairs_refused_on_loss_or_duplicate": refused}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261006)
    ap.add_argument("--worlds", type=int, default=4000)
    ap.add_argument("--per-event", type=int, default=6)
    ap.add_argument("--real-commits", type=int, default=60)
    ap.add_argument("--plant-substring", action="store_true")
    ap.add_argument("--plant-no-survival", action="store_true")
    ap.add_argument("--plant-slice", action="store_true")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

    s = leg_status(args.seed, args.worlds, args.plant_substring)
    v = leg_survival(args.seed, args.per_event, args.plant_no_survival)
    g = leg_staging(args.seed, args.worlds // 4, args.plant_slice,
                    args.real_commits)
    errors = {"CL-111": s["new_errors"], "CL-101": v["new_errors"],
              "CL-103": g["f21_errors"]}
    planted = args.plant_substring or args.plant_no_survival or args.plant_slice
    verdict = "GREEN" if not any(errors.values()) else "RED"
    record = {"seed": args.seed, "planted": planted, "verdict": verdict,
              "errors": errors, "CL-111": s, "CL-101": v, "CL-103": g}
    print(json.dumps({"verdict": verdict, "errors": errors,
                      "CL-111 pre-F21 errors": s["old_errors"],
                      "CL-111 live disagreements": s["live_disagreements"],
                      "CL-101 pre-F21 errors": v["old_errors"],
                      "CL-101 real e0eef19": v["real_e0eef19"],
                      "CL-103 pre-F21 peer addenda dropped": g["pre_f21_peer_addenda_dropped"],
                      "CL-103 real pairs refused": g["real_pairs_refused_on_loss_or_duplicate"]},
                     indent=1))
    if not planted:
        os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
        with open(os.path.join(REPO, OUT), "w", encoding="utf-8") as fh:
            json.dump(record, fh, indent=1, sort_keys=True)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
