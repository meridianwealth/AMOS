r"""F45 / CL-397 and CL-581 gate: does the citation path test refuse exactly
the citations that name no file a clone can carry — counting a bare name at
the repository ROOT as a name, and a STRUCK span as no citation at all?

Each world is a fresh git repository in a temporary directory, with one
addendum citing a random mix of eleven kinds of span. TRUTH comes from
construction, never from `citation_check`:

    refused  <=>  the span is cited live (outside every strike) AND it names
                  no single file inside the repo that is on disk and not
                  git-ignored

The kinds: a code-root file (by path and by bare name), tracked evidence, a
tracked ROOT file cited bare, an untracked root file, an ignored root file, a
root file sharing a code basename (two files, one name), a bare name naming
nothing, an ambiguous code basename, and two STRUCK kinds — a struck missing
name and a struck ambiguous name, each written `~~`tok`~~` as the ledger's
correction rule (S6) writes a retraction. One world in three also carries a
lone `~~` inside a code span (the shape addendum 919 carries), which must not
pair with a strike and swallow the citations between them.

Rules read the IDENTICAL world through `citation_check`:

    fixed              `path_states(...)` `.refused`                 -> GREEN
    --plant-pre-397    a bare name resolves only among code roots
                       (root files refused, CL-397 itself)          -> RED
    --plant-pre-581    struck text read as citation (CL-581 itself) -> RED
    --plant-naive-strike  strikes found by `~~.*?~~` with no code-span
                       precedence (a lone `~~` in a code span pairs) -> RED

Separate from `scripts/mc_f45_citation_paths.py` on purpose: that gate
writes `artifacts/mc_f45_citation_paths.json`, which is append-only, and its
seed must keep reproducing the record it wrote; this one's record is
`artifacts/mc_f45_root_and_struck.json`, through `gate_report.write_record`.
Run twice and diff: the record carries no path, pid or clock.
"""

from __future__ import annotations

import argparse
import json
import random
import re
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
    "red": ["--plant-pre-397: bare names resolve only among the code roots -> RED (tracked root files refused)",
            "--plant-pre-581: struck text read as citation -> RED (struck refusals)",
            "--plant-naive-strike: strikes paired with no code-span precedence -> RED (live citations swallowed)"],
    "green": ["the unplanted run: path_states refuses exactly the live spans naming no carried file, 0 errors; real ledger leg: no refusal added, the conftest.py instance resolves; exit 0"],
    "same_path": "every rule reads the identical generated git tree and addendum through citation_check",
    "seeds": {"fixed": [20261116], "fresh": "--seed <run day> on demand"},
}

KINDS = ("code", "bare_code", "evidence", "root", "root_untracked",
         "root_ignored", "root_collision", "bare_missing", "ambiguous",
         "struck_missing", "struck_ambiguous")


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True,
                   capture_output=True, env=git_env.scrubbed())


def _put(root: Path, rel: str) -> None:
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"x = 1\n")


def world(rng: random.Random, base: Path, i: int):
    """(root, addendum text, [(token, kind, refused_truth)])."""
    root = base / f"w{i}"
    root.mkdir()
    _git(root, "init", "-q")
    (root / ".gitignore").write_bytes(b"*.local.py\n")
    add, cites, parts = [".gitignore"], [], []
    for k in range(rng.randint(4, 12)):
        kind = rng.choice(KINDS)
        n = f"f{i}_{k}"
        live, tok, refused = True, None, False
        if kind == "code":
            rel = f"{rng.choice(['scripts', 'tools', 'tests', 'adaptive_apex/x'])}/{n}.py"
            _put(root, rel); add.append(rel); tok = rel
        elif kind == "bare_code":
            _put(root, f"scripts/{n}.py"); add.append(f"scripts/{n}.py"); tok = f"{n}.py"
        elif kind == "evidence":
            rel = f"artifacts/sitting_{k}/{n}.py"
            _put(root, rel); add.append(rel); tok = rel
        elif kind == "root":
            _put(root, f"{n}.py"); add.append(f"{n}.py"); tok = f"{n}.py"
        elif kind == "root_untracked":
            _put(root, f"{n}.py"); tok = f"{n}.py"
        elif kind == "root_ignored":
            _put(root, f"{n}.local.py"); tok = f"{n}.local.py"; refused = True
        elif kind == "root_collision":
            _put(root, f"{n}.py"); _put(root, f"tools/{n}.py")
            add += [f"{n}.py", f"tools/{n}.py"]; tok = f"{n}.py"; refused = True
        elif kind == "bare_missing":
            tok = f"{n}.py"; refused = True
        elif kind == "ambiguous":
            for d in ("adaptive_apex/a", "adaptive_apex/b"):
                _put(root, f"{d}/{n}.py"); add.append(f"{d}/{n}.py")
            tok = f"{n}.py"; refused = True
        elif kind == "struck_missing":
            tok, live = f"{n}.py", False
        elif kind == "struck_ambiguous":
            for d in ("adaptive_apex/a", "adaptive_apex/b"):
                _put(root, f"{d}/{n}.py"); add.append(f"{d}/{n}.py")
            tok, live = f"{n}.py", False
        cites.append((tok, kind, refused))
        parts.append(f"`{tok}`" if live else f"~~`{tok}`~~ re-spelled")
        if rng.random() < 1 / 3:
            parts.append("it accepted `~~a lone strike pair` once;")
    _git(root, "add", "--", *add)
    text = "## Addendum 999 - planted\n" + " ".join(parts)
    return root, text, cites


def rule_fixed(text, root):
    return {ps.token: ps.refused for ps in cc.path_states(text, root)}


def rule_pre_397(text, root):
    out = {}
    for ps in cc.path_states(text, root):
        root_file = "/" not in ps.token and ps.rel == ps.token
        out[ps.token] = ps.refused or (root_file and not ps.struck)
    return out


def rule_pre_581(text, root):
    return {ps.token: not ps.resolves for ps in cc.path_states(text, root)}


_NAIVE = re.compile(r"~~.*?~~", re.S)


def rule_naive_strike(text, root):
    live = set(cc.CODE_PATH.findall(_NAIVE.sub(" ", text)))
    return {ps.token: (not ps.resolves) and ps.token in live
            for ps in cc.path_states(text, root)}


RULES = {"fixed": rule_fixed, "pre_397": rule_pre_397, "pre_581": rule_pre_581,
         "naive_strike": rule_naive_strike}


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
                    key = "false_refusal" if got[tok] else "false_pass"
                    errs[key][kind] = errs[key].get(kind, 0) + 1
    total = sum(sum(v.values()) for v in errs.values())
    return {"worlds": worlds, "cited_by_kind": dict(sorted(cited.items())),
            "errors": {k: dict(sorted(v.items())) for k, v in errs.items()},
            "total": total}


def real_leg() -> dict:
    """The live ledger: the fix adds no refusal anywhere, and the CL-397
    instance (`conftest.py`) resolves."""
    added, removed, instance = [], [], []
    for a in cc.split_addenda(cc.ledger_text()):
        for ps in cc.path_states(a.text):
            # the pre-fix reader: struck spans judged, and a bare root file MISSING
            before = (not ps.resolves) or (
                "/" not in ps.token and ps.rel == ps.token)
            if ps.refused and not before:
                added.append([a.number, ps.token, ps.state])
            if before and not ps.refused:
                removed.append([a.number, ps.token, ps.state, ps.struck])
            if ps.token == "conftest.py":
                instance.append([a.number, ps.state])
    return {"refusals_added": added, "refusals_removed": removed,
            "conftest_instance": instance}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261116)
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--no-real", action="store_true")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-pre-397", action="store_true")
    g.add_argument("--plant-pre-581", action="store_true")
    g.add_argument("--plant-naive-strike", action="store_true")
    args = ap.parse_args(argv)
    rule = ("pre_397" if args.plant_pre_397 else "pre_581" if args.plant_pre_581
            else "naive_strike" if args.plant_naive_strike else "fixed")
    leg = planted_leg(args.seed, args.worlds, rule)
    record = {"seed": args.seed, "rule": rule, "planted_leg": leg}
    bad = leg["total"] > 0
    if not args.no_real and rule == "fixed":
        record["real_leg"] = real = real_leg()
        bad = (bad or bool(real["refusals_added"])
               or not real["conftest_instance"]
               or any(s != cc.EVIDENCE for _n, s in real["conftest_instance"]))
    record["verdict"] = "RED" if bad else "GREEN"
    record["verdict_line"] = (
        f"{record['verdict']}: rule {rule}, {leg['worlds']} worlds, "
        f"{sum(leg['cited_by_kind'].values())} citations, {leg['total']} errors")
    text = json.dumps(record, indent=1, sort_keys=True) + "\n"
    print(text, end="")
    if rule == "fixed" and args.seed == 20261116 and not args.no_real:
        from adaptive_apex.governance.gate_report import write_record
        out = write_record(text, "artifacts/mc_f45_root_and_struck.json")
        print(f"record: {out.as_posix()}")   # the record, or the scratch run write_record kept it in
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
