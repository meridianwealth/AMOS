"""Monte Carlo / break-test gate for F41-STRUCK-HEADING-PARSE, CL-138
(research/R-F41-struck-heading-parse.md).

`citation_check.ADDENDUM_HEAD` could not read a heading whose NUMBER was
corrected in place (`## Addendum ~~315~~ 316`), so the block read as the
previous addendum's body and its collision was invisible to both duplicate
checks. F41 reads that one specified form as the replacing number; every
other `## Addendum` line it cannot read is reported by `malformed_headings`.

Planted leg: generated ledgers of plain headings, valid struck renumberings
(a share of them colliding with a live number) and malformed heading lines
(a letter suffix, no space after the strike, no number, a strike with no
replacement), truth known by construction — each block's number, the
malformed lines, the duplicated numbers, and whether `prove_stageable` must
see a NEW duplicate. Real leg: every ledger commit in history, read by the
old, the F41 and a liberal grammar.

Exit 0 iff the F41 grammar matches truth on every world AND every plant reads
RED. The honest limit: the malformed shapes are the ones this estate could
plausibly write; a shape nobody imagined is caught by `malformed_headings`
only if it starts with the heading's own words.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import citation_check as cc          # noqa: E402
from adaptive_apex.governance.ledger_stage import prove_stageable  # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-old-grammar: the pre-F41 `^## Addendum (\\d+)\\b` -> RED (struck blocks read as their neighbour's, collisions unseen)",
            "--plant-liberal: the first number after the word -> RED (reads the STRUCK number)"],
    "green": ["the unplanted run: the F41 grammar reads every block's number, every malformed line and every collision exactly; exit 0"],
    "same_path": "each grammar reads the identical generated ledger through citation_check.split_addenda",
    "seeds": {"fixed": [20261008], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_f41_struck_heading_parse.json")
OLD = r"^## Addendum (\d+)\b"
LIBERAL = r"^## Addendum\D*?(\d+)"
GRAMMARS = {"f41": None, "old_grammar": OLD, "liberal": LIBERAL}
MALFORMED = ("## Addendum {n}a — a suffix", "## Addendum ~~{n}~~{m} — no space",
             "## Addendum — no number", "## Addendum ~~{n}~~ — no replacement")


def world(rng):
    """(head, wt, truth) — wt corrects headings in place and may add malformed
    lines; truth: block numbers, malformed line numbers, new duplicates."""
    n = rng.randint(6, 30)
    nums = list(range(100, 100 + n))
    blocks = [[f"## Addendum {k} — title {k}", "", f"body {k}", ""] for k in nums]
    head = "# L\n\n" + "\n".join("\n".join(b) for b in blocks) + "\n"
    numbers = list(nums)
    for i in rng.sample(range(n), rng.randint(0, 3)):        # struck renumberings
        if rng.random() < 0.4:
            m = rng.choice([x for x in nums if x != nums[i]])  # collides
        else:
            m = 1000 + i                                       # fresh number
        blocks[i][0] = f"## Addendum ~~{nums[i]}~~ {m} — title {nums[i]}"
        numbers[i] = m
    bad_lines = []
    for i in rng.sample(range(n), rng.randint(0, 2)):         # malformed lines
        shape = rng.choice(MALFORMED).format(n=nums[i], m=nums[i] + 1)
        blocks[i].insert(3, shape)
        bad_lines.append(shape)
    wt = "# L\n\n" + "\n".join("\n".join(b) for b in blocks) + "\n"
    head_d = {k for k, c in Counter(nums).items() if c > 1}
    wt_d = {k for k, c in Counter(numbers).items() if c > 1}
    return head, wt, {"numbers": numbers, "malformed": sorted(bad_lines),
                      "new_duplicates": tuple(sorted(wt_d - head_d))}


def read(wt, head, grammar):
    saved = cc.ADDENDUM_HEAD
    if GRAMMARS[grammar]:
        cc.ADDENDUM_HEAD = re.compile(GRAMMARS[grammar])
    try:
        return {"numbers": [a.number for a in cc.split_addenda(wt)],
                "malformed": sorted(l for _, l in cc.malformed_headings(wt)),
                "new_duplicates": prove_stageable(head, wt).new_duplicates}
    finally:
        cc.ADDENDUM_HEAD = saved


def planted_leg(seed, worlds, grammar):
    rng = random.Random(seed)
    err = Counter()
    for _ in range(worlds):
        head, wt, truth = world(rng)
        got = read(wt, head, grammar)
        for k in truth:
            err[k] += got[k] != truth[k]
    return {"worlds": worlds, "errors": dict(err), "total": sum(err.values())}


def real_leg():
    g = lambda *a: subprocess.run(["git", *a], cwd=REPO, capture_output=True).stdout
    shas = g("log", "--format=%H", "--", "MILESTONE_LEDGER.md").decode().split()
    like = re.compile(r"^## Addendum\b")
    pats = {k: re.compile(v or cc.ADDENDUM_HEAD.pattern) for k, v in GRAMMARS.items()}
    differ = Counter()
    malformed_ever = Counter()
    for s in shas:
        t = g("show", f"{s}:MILESTONE_LEDGER.md").decode("utf-8", "replace").replace("\r\n", "\n")
        heads = [l for l in t.split("\n") if like.match(l)]
        read_ = {k: [(p.match(l).group(1) if p.match(l) else None) for l in heads]
                 for k, p in pats.items()}
        for k in ("old_grammar", "liberal"):
            differ[k] += read_[k] != read_["f41"]
        for l, x in zip(heads, read_["f41"]):
            if x is None:
                malformed_ever[l[:70]] += 1
    return {"commits": len(shas), "commits_where_old_differs": differ["old_grammar"],
            "commits_where_liberal_differs": differ["liberal"],
            "malformed_lines_ever_under_f41": dict(malformed_ever)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261008)
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--no-real", action="store_true")
    ap.add_argument("--plant-old-grammar", action="store_true")
    ap.add_argument("--plant-liberal", action="store_true")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    grammar = ("old_grammar" if args.plant_old_grammar else
               "liberal" if args.plant_liberal else "f41")
    leg = planted_leg(args.seed, args.worlds, grammar)
    verdict = "GREEN" if leg["total"] == 0 else "RED"
    record = {"seed": args.seed, "grammar": grammar, "verdict": verdict, "planted_leg": leg}
    if grammar == "f41" and not args.no_real:
        record["real_leg"] = real_leg()
    print(json.dumps(record, indent=1))
    if grammar == "f41" and not args.no_real:
        os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
        with open(os.path.join(REPO, OUT), "w", encoding="utf-8") as fh:
            json.dump(record, fh, indent=1, sort_keys=True)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
