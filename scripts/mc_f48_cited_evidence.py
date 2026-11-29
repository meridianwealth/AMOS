r"""F48 / CL-148 gate: does the ledger's commit path refuse exactly the
commits that would carry an addendum without a file it cites?

Each world is a fresh git repository in a temporary directory: a HEAD whose
ledger already holds addenda (some citing a file HEAD never committed — an
ORPHAN, the 644/647/648 shape), and a working tree that adds new addenda and
notes, each MINE or a PEER's (named or not), citing files of twelve kinds.
The TRUTH is known from construction:

    refuse  <=>  some carried citation names a file that is on disk, inside
                 the repo, not git-ignored, not owed by HEAD already, and
                 neither in the index nor among the paths being staged —
                 in MY text, or in a PEER's text the caller did not name

Six rules read the IDENTICAL world through `ledger_stage`:

    f48                    `evidence_not_in_commit(...).ok`          -> GREEN
    --plant-pre-f48        the stager before F48: never reads a citation
                           (ca006f4 carried 644/647/648 this way)     -> RED
    --plant-path-states    the fault row's own pointer: refuse what
                           `citation_check.path_states` calls UNTRACKED
                           — blind to code-root files and to non-.py  -> RED
    --plant-head-tree      "in HEAD's tree or refused": refuses a file
                           staged or passed WITH the ledger            -> RED
    --plant-no-orphan-exemption   refuses a re-citation of a file HEAD
                           already owes — holds a correct commit
                           hostage (addendum 653, the day it was built) -> RED
    --plant-mine-only      judges only the caller's own text: lets a
                           peer's addendum travel without its files     -> RED
    --plant-head-skip      F48 / CL-173's OWN proposed repair: skip any
                           cited file HEAD holds. The stager's index IS
                           the next commit, so a cited HEAD file the
                           index has a staged deletion of would be
                           DELETED while the check passed            -> RED

CL-173 (2026-11-13) added the kind `index_deleted`: a file HEAD holds, on
disk, whose index entry is a staged deletion. Its truth is REFUSE whoever
wrote the addendum and whether or not it is named: naming says the basis is
not yet committed, and here it is committed and about to be removed.

Run twice and diff: the record carries no path, pid or clock.

    py -3.14 scripts/mc_f48_cited_evidence.py [--seed N] [--worlds N]
"""

from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import citation_check as cc  # noqa: E402
from adaptive_apex.governance import ledger_stage as ls  # noqa: E402

R24 = {
    "red": ["--plant-pre-f48: the stager never reads citations -> RED (untracked evidence travels)",
            "--plant-path-states: refuse path_states UNTRACKED only -> RED (code-root and non-.py files pass)",
            "--plant-head-tree: in HEAD's tree or refused -> RED (files staged with the ledger refused)",
            "--plant-no-orphan-exemption: re-citing HEAD's debt refused -> RED (a correct commit held hostage)",
            "--plant-mine-only: only the caller's text judged -> RED (a peer's addendum travels without its files)",
            "--plant-head-skip: CL-173's proposed repair, skip what HEAD holds -> RED (a cited file the index deletes passes)"],
    "green": ["the unplanted run: evidence_not_in_commit refuses exactly the constructed truth, 0 errors over every world; exit 0"],
    "same_path": "every rule reads the identical generated git repository, HEAD ledger and working-tree ledger through ledger_stage",
    "seeds": {"fixed": [20261008], "fresh": "--seed <run day> on demand (CL-173: 739933 = 2026-11-13's ordinal, GREEN; 739568, first mislabelled as it, is 2025-11-13's and also GREEN)"},
}

#: kind -> (where the file lives, does the citation's absence REFUSE?)
KINDS = ("committed", "staged", "passed", "untracked_code", "untracked_bare",
         "untracked_evidence", "untracked_note", "untracked_py_evidence",
         "ignored", "missing",
         "outside", "orphan", "index_deleted")
OFFENDING = {"untracked_code", "untracked_bare", "untracked_evidence",
             "untracked_note", "untracked_py_evidence"}
#: chosen a priori so each rule's failure mode has worlds to show itself in
#: (R1): the five offending kinds together ~15% of citations
WEIGHT = {"committed": 10, "staged": 10, "passed": 10, "untracked_code": 2,
          "untracked_bare": 2, "untracked_evidence": 2, "untracked_note": 2,
          "untracked_py_evidence": 2,
          "ignored": 6, "missing": 6, "outside": 4, "orphan": 10,
          # CL-173, chosen a priori (R1): as rare as one offending kind
          "index_deleted": 2}
SEAMS = "\nRULINGS: none.\nFILES: as cited.\n"


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True,
                   capture_output=True, env=git_env.scrubbed())


def _put(root: Path, rel: str) -> None:
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"x = 1\n")


def _add(n: int, body: str) -> str:
    return f"\n## Addendum {n} - world {n} (2026-10-08)\n\n{body}\n{SEAMS}"


def world(rng: random.Random, base: Path, i: int):
    """(root, head ledger, wt ledger, mine, allow, also_staged, truth)."""
    root = base / f"w{i}"
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "w@w")
    _git(root, "config", "user.name", "w")
    _put(root, ".gitignore")
    (root / ".gitignore").write_bytes(b"data/\n")
    _put(root, "scripts/base.py")
    _put(root, "scripts/kept.py")                # CL-173: index_deleted's file
    orphan = f"scripts/orphan_{i}.py"
    head = "# Ledger\n" + _add(100, "`scripts/base.py`")
    has_orphan = rng.random() < 0.5
    if has_orphan:
        head += _add(101, f"`{orphan}`")
    (root / "MILESTONE_LEDGER.md").write_text(head, encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "head")
    if has_orphan:
        _put(root, orphan)                       # on disk, never committed

    wt, mine, allow, staged = head, set(), set(), []
    note_lines, truth, cites = [], False, []
    for k in range(rng.randint(1, 4)):
        n = 200 + k
        own = rng.random() < 0.5
        named = (not own) and rng.random() < 0.4
        (mine if own else set()).add(n)
        if named:
            allow.add(n)
        body = []
        for j in range(rng.randint(1, 4)):
            # offending kinds are RARE, as on the record (55 of 378 citing
            # commits carried one): with uniform kinds 52 of 60 worlds had
            # to refuse, so a plant that errs only on a PASS world had
            # almost no world to err on — the first run's two silent plants
            weights = [WEIGHT[k] for k in KINDS]
            if not has_orphan:
                weights[KINDS.index("orphan")] = 0
            kind = rng.choices(KINDS, weights)[0]
            tag = f"{i}_{k}_{j}"
            if kind == "committed":
                tok = "scripts/base.py"
            elif kind == "staged":
                tok = f"scripts/st_{tag}.py"
                _put(root, tok)
                _git(root, "add", tok)
            elif kind == "passed":
                tok = f"artifacts/p_{tag}.json"
                _put(root, tok)
                staged.append(tok)
            elif kind == "untracked_code":
                tok = f"adaptive_apex/m_{tag}.py"
                _put(root, tok)
            elif kind == "untracked_bare":
                _put(root, f"tests/test_b_{tag}.py")
                tok = f"test_b_{tag}.py"
            elif kind == "untracked_evidence":
                tok = f"research/R-{tag}.md"
                _put(root, tok)
            elif kind == "untracked_note":
                tok = f"artifacts/n_{tag}.json"
                _put(root, tok)
            elif kind == "untracked_py_evidence":
                tok = f"artifacts/sitting/s_{tag}.py"
                _put(root, tok)
            elif kind == "ignored":
                tok = f"data/s_{tag}.jsonl"
                _put(root, tok)
            elif kind == "missing":
                tok = f"zipline/finance/c_{tag}.py"
            elif kind == "index_deleted":
                tok = "scripts/kept.py"
                _git(root, "rm", "--cached", "-q", "--ignore-unmatch", tok)
            elif kind == "outside":
                _put(base, f"o_{tag}.py")
                tok = f"../o_{tag}.py"
            else:
                tok = orphan
            body.append(f"`{tok}`")
            cites.append((n, own, named, kind))
            if kind in OFFENDING and (own or not named):
                truth = True
            if kind == "index_deleted":          # CL-173: never excusable
                truth = True
        wt += _add(n, " ".join(body))
    # a note inside the OLD block 100, sometimes the caller's
    under = set()
    if rng.random() < 0.3:
        tok = f"scripts/note_{i}.py"
        _put(root, tok)
        wt = wt.replace("`scripts/base.py`\n", f"`scripts/base.py`\n\n*Note:* `{tok}`\n", 1)
        own = rng.random() < 0.5
        if own:
            under.add(100)
        elif rng.random() < 0.5:
            allow.add(100)
        else:
            pass
        cites.append((100, own, 100 in allow, "untracked_code"))
        if own or 100 not in allow:
            truth = True
    return root, head, wt, mine, under, allow, staged, truth, cites


# ---- the rules -----------------------------------------------------------

def rule_f48(root, head, wt, mine, under, allow, staged, _cites):
    return not ls.evidence_not_in_commit(head, wt, root, mine, under, allow,
                                         also_staged=staged).ok


def rule_pre_f48(*_a):
    return False


def rule_path_states(root, head, wt, mine, under, allow, staged, _cites):
    """refuse a carried span `path_states` reads as UNTRACKED"""
    for n, text in ls._carried(head, wt):
        if n not in set(mine) | set(under) and n in allow:
            continue
        for ps in cc.path_states(text, root):
            if ps.state == cc.UNTRACKED and ps.rel not in staged:
                return True
    return False


def rule_head_tree(root, head, wt, mine, under, allow, staged, _cites):
    """in HEAD's tree or refused (on-disk, non-ignored, not owed)"""
    tree = set(cc._git_lines(root, "ls-tree", "-r", "--name-only", "HEAD") or ())
    v = ls.evidence_not_in_commit(head, wt, root, mine, under, allow,
                                  index=tree)
    return not v.ok


def rule_no_orphan_exemption(root, head, wt, mine, under, allow, staged, cites):
    if rule_f48(root, head, wt, mine, under, allow, staged, cites):
        return True
    v = ls.evidence_not_in_commit(head, wt, root, mine, under, allow,
                                  also_staged=staged)
    return any(c.mine or c.number not in allow for c in v.recited)


def rule_mine_only(root, head, wt, mine, under, allow, staged, _cites):
    v = ls.evidence_not_in_commit(head, wt, root, mine, under, allow,
                                  also_staged=staged)
    return any(c.mine for c in v.refused)


def rule_head_skip(root, head, wt, mine, under, allow, staged, _cites):
    """CL-173's proposed repair: a cited file HEAD holds is in the commit"""
    tree = cc._git_lines(root, "ls-tree", "-r", "--name-only", "HEAD") or []
    index = cc._git_lines(root, "ls-files", "--cached") or []
    v = ls.evidence_not_in_commit(head, wt, root, mine, under, allow,
                                  also_staged=staged,
                                  index=sorted(set(tree) | set(index)))
    return not v.ok


RULES = {"f48": rule_f48, "pre-f48": rule_pre_f48,
         "path-states": rule_path_states, "head-tree": rule_head_tree,
         "no-orphan-exemption": rule_no_orphan_exemption,
         "mine-only": rule_mine_only, "head-skip": rule_head_skip}


def run(seed: int, n_worlds: int) -> dict:
    rng = random.Random(seed)
    tally = {r: {"false_refusals": 0, "false_passes": 0} for r in RULES}
    kinds = {k: 0 for k in KINDS}
    refuse_truth = 0
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        for i in range(n_worlds):
            root, head, wt, mine, under, allow, staged, truth, cites = world(rng, base, i)
            refuse_truth += truth
            for _n, _o, _nm, k in cites:
                kinds[k] += 1
            for name, rule in RULES.items():
                got = rule(root, head, wt, mine, under, allow, staged, cites)
                if got and not truth:
                    tally[name]["false_refusals"] += 1
                elif truth and not got:
                    tally[name]["false_passes"] += 1
    return {"seed": seed, "worlds": n_worlds, "should_refuse": refuse_truth,
            "citations_by_kind": kinds, "rules": tally}


def real_leg() -> dict:
    """The live tree, judged as the stager judges it: HEAD's own debt (the
    orphans), and what a stage with no names would refuse right now."""
    head = subprocess.run(["git", "-C", str(REPO), "show", "HEAD:MILESTONE_LEDGER.md"],
                          capture_output=True, env=git_env.scrubbed()).stdout.decode("utf-8", "replace")
    wt = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    v = ls.evidence_not_in_commit(head, wt, REPO)
    debt = {}
    for c in v.head_debt:
        debt.setdefault(str(c.number), []).append(c.rel)
    return {"judged": v.judged,
            "head_debt_files": len({c.rel for c in v.head_debt}),
            "head_debt_by_addendum": {k: sorted(set(r)) for k, r in sorted(debt.items())},
            "would_refuse_unnamed_now": sorted({c.number for c in v.refused})}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--out", default=str(REPO / "artifacts" / "mc_f48_cited_evidence.json"))
    ap.add_argument("--no-real", action="store_true")
    for p in ("pre-f48", "path-states", "head-tree", "no-orphan-exemption", "mine-only",
              "head-skip"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    rec = run(args.seed, args.worlds)
    planted = [p for p in RULES if p != "f48" and getattr(args, "plant_" + p.replace("-", "_"))]
    errors = lambda r: rec["rules"][r]["false_refusals"] + rec["rules"][r]["false_passes"]
    reds = {p: errors(p) > 0 for p in RULES if p != "f48"}
    rec["plants_run"] = len(reds)
    rec["plants_red"] = sum(reds.values())
    green = errors("f48") == 0 and all(reds.values())
    if not args.no_real:
        rec["real"] = real_leg()
    rec["verdict"] = (f"{'GREEN' if green else 'RED'}: f48 {errors('f48')} errors in "
                      f"{rec['worlds']} worlds; {rec['plants_red']} of {rec['plants_run']} "
                      f"plants RED")
    Path(args.out).write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n",
                              encoding="utf-8")
    print(rec["verdict"])
    for r, t in rec["rules"].items():
        print(f"  {r:22s} false refusals {t['false_refusals']:4d}   false passes {t['false_passes']:4d}")
    if planted:
        # a plant asked for by name: the planted rule IS the rule; RED is
        # the expected outcome, so report its own errors as the exit
        return 1 if any(errors(p) for p in planted) else 0
    return 0 if green else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
