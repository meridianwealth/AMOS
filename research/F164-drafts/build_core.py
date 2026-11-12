"""Build the F164 core draft from the template and the OLD CLAUDE.md.

The blocks Hussain's direction keeps word for word are SPLICED from the old
file, never retyped: R1-R4 (each "Carry verbatim"), the Earned-state bar with
the Cost section (the one section of earned state, its tests named), and the
map table. The index lines are generated from measure 2's OFTEN rows.

Usage: py -3.14 research/F164-drafts/build_core.py OLD_CLAUDE_MD MEASURE_JSON OUT
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from adaptive_apex.governance import pointer_file as pf   # noqa: E402


def block(lines, start_pat, end_pat):
    s = next(i for i, ln in enumerate(lines) if re.match(start_pat, ln))
    e = next(i for i in range(s + 1, len(lines)) if re.match(end_pat, lines[i]))
    return lines[s:e]


def main(old_path, measure_path, out_path):
    old = open(old_path, encoding="utf-8").read().replace("\r\n", "\n")
    lines = old.split("\n")
    rs = {}
    for k, nxt in (("R1", r"- \*\*R2 "), ("R2", r"- \*\*R3 "), ("R3", r"- \*\*R4 "),
                   ("R4", r"^---$")):
        b = block(lines, rf"- \*\*{k} ", nxt)
        while b and not b[-1].strip():
            b.pop()
        rs[k] = "\n".join(b) + "\n"
    rs["R1"] = "## R — Hussain's ruled rules, verbatim (carry into every handover)\n\n" + rs["R1"]
    paras = [p for p in re.split(r"\n\s*\n", old) if p.strip()]

    def para(prefix):
        hit = [p for p in paras if p.startswith(prefix)]
        assert len(hit) == 1, (prefix, len(hit))
        return hit[0].strip() + "\n"
    rs["CL167"] = para("**Standing rule, extended (CL-167")
    rs["S28FIV"] = para("**Standing rule, extended (ARCH-06 §28.F(iv)")
    rs["CL244"] = para("**Standing instruction (CL-244)")
    cost = block(lines, r"## Earned state", r"## How work proceeds")
    mp = block(lines, r"\| Question \| Where the answer lives \|", r"^$")
    rows, _ = pf.parse(old)
    by_line = {r.line: r for r in rows}
    map_lines = {r.line for r in rows if r.table == 1}
    m2 = json.load(open(measure_path, encoding="utf-8"))["measure2"]
    idx = []
    for x in m2:
        if x["tier"] != "OFTEN-2" or x["line"] in map_lines:
            continue
        r = by_line[x["line"]]
        q = re.sub(r"\s+", " ", r.question).strip()
        own = [a for a in r.artefacts if pf.CODE_SUFFIX.search(a)]
        idx.append(f"- {q} → `{own[0] if own else r.artefacts[0]}`")
    tpl = open(os.path.join(HERE, "core.template.md"), encoding="utf-8").read()
    out = (tpl.replace("{{R1}}", rs["R1"]).replace("{{R2}}", rs["R2"])
              .replace("{{R3}}", rs["R3"]).replace("{{R4}}", rs["R4"] + "\n---\n")
              .replace("{{CL167}}", rs["CL167"]).replace("{{S28FIV}}", rs["S28FIV"])
              .replace("{{CL244}}", rs["CL244"])
              .replace("{{COST}}", "\n".join(cost))
              .replace("{{MAP}}", "\n".join(mp) + "\n")
              .replace("{{INDEX}}", "\n".join(idx) + "\n"))
    assert "{{" not in out, "a placeholder was left unfilled"
    open(out_path, "w", encoding="utf-8", newline="\n").write(out)
    print(f"core draft {len(out)} chars ({len(idx)} index lines) -> {out_path}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
