"""R-CL763 replay: three role-lane options over live-review's own shell calls (research/R-CL763-role-write-record.md
section 6, pre-registered in 1baca1e4 before this ran). Input: the JSON written by the extraction (one entry per
live-review transcript, its Bash and PowerShell calls). Output: per option, the flagged calls; the labels are the
note's, applied by hand to the union and listed in section 9.

    py -3.14 research/R-CL763-replay.py CORPUS.json LIVE VAULT
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.governance import agent_roles as AR          # noqa: E402
from adaptive_apex.governance import shell_law as SL            # noqa: E402

#: O3's allow-list: the programs a read-only shell plainly needs, chosen a priori from POSIX read utilities.
O3_READS = {"grep", "head", "tail", "cat", "less", "cut", "sort", "uniq", "wc", "ls", "echo", "printf", "awk",
            "date", "find", "tr", "cd", "git", "select-object", "where-object", "format-list", "format-table",
            "get-content", "get-childitem", "for", "done", "do", "[", "test", "true", "export", "jq", "diff"}


def o1(cmd):
    return AR.shell_command_writes(cmd)


def o3(cmd, cwd):
    for _s, seg in SL._segments(SL._without_bodies(cmd)):
        prog, args = SL._past_timeout(*SL._program(SL._tokens(seg) or seg.split()))
        if prog and prog not in O3_READS and not prog.startswith("$"):
            return True
        if prog == "git":
            _w, sub, rest = SL._git_parts(args, cwd)
            if sub and SL._git_writes(sub, rest):
                return True
    return False


def main(corpus, live, vault):
    data = json.load(open(corpus, encoding="utf-8"))
    calls = [(s["file"][:8], c) for s in data for c in s["cmds"]]
    out = {"calls": len(calls), "O1": [], "O2": [], "O3": 0}
    for f, c in calls:
        cmd, cwd = c["command"], c.get("cwd") or live
        tag = {"session": f, "at": c.get("at"), "cmd": cmd[:220]}
        if o1(cmd):
            out["O1"].append(tag)
        forms = SL.role_breaches(SL.write_forms(cmd, cwd, live=live, vault=vault), AR.ROLES["live_review"])
        if forms:
            out["O2"].append(dict(tag, forms=[(w.form, w.what) for w in forms]))
        if o3(cmd, cwd):
            out["O3"] += 1
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
