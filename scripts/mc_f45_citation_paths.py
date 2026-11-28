r"""F45 / CL-145 gate: does the citation path test resolve exactly the files a
clone of the tree can carry?

Each world is a fresh git repository in a temporary directory holding a
random mix of files in every state `citation_check.path_states` tells
apart — code-root files, tracked evidence outside the code roots, a file
written but not yet added, a git-ignored file, a basename shared by two code
files, a file that does not exist, a `../` escape — and one addendum citing a
random subset of them. The TRUTH is known from construction:

    resolves  <=>  the span names exactly one file, inside the repo, on disk,
                   and not git-ignored

Four rules read the IDENTICAL world through `citation_check`:

    f45          `path_states(...).resolves`                       -> GREEN
    --plant-old  the pre-F45 rule, `resolve_code_path(...) is not None`:
                 refuses tracked evidence (CL-145 itself)           -> RED
    --plant-on-disk   the cluster note's narrowest fix, "the file EXISTS":
                 passes a git-ignored file no clone will ever have   -> RED
    --plant-tracked-only  the reference-rot reading applied as a BLOCK:
                 refuses a file written for the addendum but not yet
                 added — correct work, refused (Sadowski et al. 2018) -> RED

The real leg replays the live ledger: every span the pre-F45 rule resolved
must still resolve, and the instance spans (tracked `artifacts/` scripts) must
resolve as EVIDENCE.

Run twice and diff: the record carries no path, pid or clock.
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

R24 = {
    "red": ["--plant-old: the pre-F45 code-roots-only rule -> RED (tracked artifacts/ evidence refused)",
            "--plant-on-disk: 'the file exists' -> RED (git-ignored files pass)",
            "--plant-tracked-only: tracked-or-refused as a block -> RED (a not-yet-added file refused)"],
    "green": ["the unplanted run: path_states resolves exactly the files a clone can carry, 0 errors; real ledger leg: nothing that resolved before is refused; exit 0"],
    "same_path": "every rule reads the identical generated git tree and addendum through citation_check",
    "seeds": {"fixed": [20261008], "fresh": "--seed <run day> on demand"},
}

KINDS = ("code", "bare_code", "evidence", "untracked", "ignored",
         "ambiguous", "missing", "escape", "bare_evidence")


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True,
                   capture_output=True, env=git_env.scrubbed())


def _put(root: Path, rel: str) -> None:
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"x = 1\n")


def world(rng: random.Random, base: Path, i: int):
    """(root, addendum text, [(token, kind, truth)])."""
    root = base / f"w{i}"
    root.mkdir()
    _git(root, "init", "-q")
    _put(root, ".gitignore")
    (root / ".gitignore").write_bytes(b"artifacts/scratch/\n*.local.py\n")
    add, cites = [".gitignore"], []
    for k in range(rng.randint(4, 12)):
        kind = rng.choice(KINDS)
        n = f"f{i}_{k}"
        if kind == "code":
            rel = f"{rng.choice(['scripts', 'tools', 'tests', 'adaptive_apex/x'])}/{n}.py"
            _put(root, rel); add.append(rel); cites.append((rel, kind, True))
        elif kind == "bare_code":
            rel = f"scripts/{n}.py"
            _put(root, rel); add.append(rel); cites.append((f"{n}.py", kind, True))
        elif kind == "evidence":
            rel = f"artifacts/sitting_{k}/{n}.py"
            _put(root, rel); add.append(rel); cites.append((rel, kind, True))
        elif kind == "untracked":
            rel = f"artifacts/sitting_{k}/{n}.py"
            _put(root, rel); cites.append((rel, kind, True))
        elif kind == "ignored":
            rel = rng.choice([f"artifacts/scratch/{n}.py", f"research/{n}.local.py"])
            _put(root, rel); cites.append((rel, kind, False))
        elif kind == "ambiguous":
            for d in ("adaptive_apex/a", "adaptive_apex/b"):
                _put(root, f"{d}/{n}.py"); add.append(f"{d}/{n}.py")
            cites.append((f"{n}.py", kind, False))
        elif kind == "missing":
            cites.append((f"artifacts/sitting_{k}/{n}.py", kind, False))
        elif kind == "escape":
            (base / f"{n}.py").write_bytes(b"y = 2\n")
            cites.append((f"../{n}.py", kind, False))
        elif kind == "bare_evidence":
            rel = f"artifacts/sitting_{k}/{n}.py"
            _put(root, rel); add.append(rel); cites.append((f"{n}.py", kind, False))
    _git(root, "add", "--", *add)
    text = "## Addendum 999 - planted\n" + " ".join(f"`{t}`" for t, _, _ in cites)
    return root, text, cites


def rule_f45(text, root):
    return {ps.token: ps.resolves for ps in cc.path_states(text, root)}


def rule_old(text, root):
    return {t: cc.resolve_code_path(t, root) is not None
            for t in dict.fromkeys(cc.CODE_PATH.findall(text))}


def rule_on_disk(text, root):
    return {t: (cc.resolve_code_path(t, root) is not None
                or cc._evidence_rel(t, root) is not None)
            for t in dict.fromkeys(cc.CODE_PATH.findall(text))}


def rule_tracked_only(text, root):
    tracked = set(cc._git_lines(root, "ls-files") or [])
    out = {}
    for t in dict.fromkeys(cc.CODE_PATH.findall(text)):
        rel = cc.resolve_code_path(t, root) or cc._evidence_rel(t, root)
        out[t] = rel is not None and rel in tracked
    return out


RULES = {"f45": rule_f45, "old": rule_old, "on_disk": rule_on_disk,
         "tracked_only": rule_tracked_only}


def planted_leg(seed: int, worlds: int, rule: str) -> dict:
    rng = random.Random(seed)
    errs = {"false_refusal": {}, "false_pass": {}}
    cited = {}
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        for i in range(worlds):
            root, text, cites = world(rng, base, i)
            got = RULES[rule](text, root)
            for tok, kind, truth in cites:
                cited[kind] = cited.get(kind, 0) + 1
                if got[tok] != truth:
                    key = "false_pass" if got[tok] else "false_refusal"
                    errs[key][kind] = errs[key].get(kind, 0) + 1
    total = sum(sum(v.values()) for v in errs.values())
    return {"worlds": worlds, "cited_by_kind": dict(sorted(cited.items())),
            "errors": {k: dict(sorted(v.items())) for k, v in errs.items()},
            "total": total}


def real_leg() -> dict:
    """The live ledger: nothing the old rule resolved is refused now."""
    text = cc.ledger_text()
    regressed, evidence, states = [], [], {}
    for a in cc.split_addenda(text):
        for ps in cc.path_states(a.text):
            states[ps.state] = states.get(ps.state, 0) + 1
            if cc.resolve_code_path(ps.token) is not None and not ps.resolves:
                regressed.append([a.number, ps.token, ps.state])
            if ps.state == cc.EVIDENCE:
                evidence.append([a.number, ps.token])
    return {"states": dict(sorted(states.items())), "regressed": regressed,
            "evidence_resolved": evidence}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261008)
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--no-real", action="store_true")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-old", action="store_true")
    g.add_argument("--plant-on-disk", action="store_true")
    g.add_argument("--plant-tracked-only", action="store_true")
    args = ap.parse_args(argv)
    rule = ("old" if args.plant_old else "on_disk" if args.plant_on_disk
            else "tracked_only" if args.plant_tracked_only else "f45")
    leg = planted_leg(args.seed, args.worlds, rule)
    record = {"seed": args.seed, "rule": rule, "planted_leg": leg}
    bad = leg["total"] > 0
    if not args.no_real and rule == "f45":
        record["real_leg"] = real = real_leg()
        bad = bad or bool(real["regressed"]) or not real["evidence_resolved"]
    record["verdict"] = "RED" if bad else "GREEN"
    record["verdict_line"] = (
        f"{record['verdict']}: rule {rule}, {leg['worlds']} worlds, "
        f"{sum(leg['cited_by_kind'].values())} citations, {leg['total']} errors")
    print(json.dumps(record, indent=1, sort_keys=True))
    if rule == "f45" and args.seed == 20261008 and not args.no_real:
        out = REPO / "artifacts" / "mc_f45_citation_paths.json"
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(record, fh, indent=1, sort_keys=True)
            fh.write("\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
