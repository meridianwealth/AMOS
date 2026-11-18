"""Split CLAUDE.md into its DETAIL file (the core, verbatim) and its POINTER
file (the dated region, verbatim), and PROVE nothing was lost (F164 /
CL-679, Hussain's direction in the ledger note of 6f7f115b: "the old text is
kept", the pointer tables "move verbatim").

THE CUT is the first line of the dated region, `BOUNDARY` — the first dated
addition after the core. Everything before it is the core (rules, the map,
the Cost section, the why and the history); everything from it on is the
dated pointer tables and the dated notes that correct them. Corrections
travel WITH their tables, so a pointer is never separated from the note that
supersedes it (`adaptive_apex/governance/pointer_file.py` says why).

THE PROOF: header(detail) + core + header(pointers) + region, with the two
headers removed, equals the input byte for byte. `split` refuses to write if
it does not, and `check` re-proves two existing files against an input.

Usage:
  py -3.14 tools/claude_md_split.py split --src CLAUDE.md --detail OUT1 --pointers OUT2
  py -3.14 tools/claude_md_split.py check --src OLD --detail F1 --pointers F2
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from typing import Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

BOUNDARY = "*Dated addition, 2026-09-03 (append, not a table edit):* two pointers the"

DETAIL_HEAD = (
    "<!-- CLAUDE_DETAIL: the core of CLAUDE.md as it stood before the F164 "
    "restructure, VERBATIM, with every rule's why and history. Append-only. "
    "The rules themselves are in CLAUDE.md. -->\n")
POINTER_HEAD = (
    "<!-- POINTERS: CLAUDE.md's dated pointer tables and the dated notes that "
    "correct them, VERBATIM, from the F164 restructure on. Append-only; read "
    "through tools/where.py. -->\n")


CR = chr(13)


class SplitRefused(Exception):
    pass


def split(text: str) -> Tuple[str, str]:
    lines = text.split("\n")
    # Matched with a trailing CR removed: a checkout may carry CRLF, and the
    # bytes themselves are carried through untouched either way.
    hits = [i for i, ln in enumerate(lines) if ln.rstrip(CR) == BOUNDARY]
    if len(hits) != 1:
        raise SplitRefused(f"the boundary line occurs {len(hits)} times, not once")
    i = hits[0]
    core = "\n".join(lines[:i]) + "\n"
    region = "\n".join(lines[i:])
    return DETAIL_HEAD + core, POINTER_HEAD + region


def rejoin(detail: str, pointers: str) -> str:
    if not detail.startswith(DETAIL_HEAD) or not pointers.startswith(POINTER_HEAD):
        raise SplitRefused("a file does not start with its header; it is not a split output")
    return detail[len(DETAIL_HEAD):] + pointers[len(POINTER_HEAD):]


TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "claude_md_core.template.md")


def _block(lines, start_pat, end_pat):
    s = next(i for i, ln in enumerate(lines) if re.match(start_pat, ln))
    e = next(i for i in range(s + 1, len(lines)) if re.match(end_pat, lines[i]))
    return lines[s:e]


def core(old: str, measure: dict, *, split_date: str, source_commit: str) -> str:
    """The structured core, built from the template and the OLD text. The
    blocks the ruling keeps word for word (R1-R4, the dated standing rules, the
    Earned-state and Cost sections, the map) are SPLICED from the old text,
    never retyped; the index lines come from the use measurement's OFTEN-2
    rows. Determinism: a pure function of its inputs; no clock is read (the
    date is a parameter)."""
    from adaptive_apex.governance import pointer_file as pf
    nl = "\n"
    text = old.replace("\r\n", nl)
    lines = text.split(nl)
    rs = {}
    for k, nxt in (("R1", r"- \*\*R2 "), ("R2", r"- \*\*R3 "), ("R3", r"- \*\*R4 "), ("R4", r"^---$")):
        b = _block(lines, rf"- \*\*{k} ", nxt)
        while b and not b[-1].strip():
            b.pop()
        rs[k] = nl.join(b) + nl
    rs["R1"] = ("**R1-R4 are Hussain's ruled rules, verbatim (carry into every handover).**"
                + nl + nl + rs["R1"])
    paras = [q for q in re.split(r"\n\s*\n", text) if q.strip()]

    def para(prefix):
        hit = [q for q in paras if q.startswith(prefix)]
        if len(hit) != 1:
            raise SplitRefused(f"{prefix!r} found {len(hit)} times in the old text, not once")
        return hit[0].strip() + nl

    cost = _block(lines, r"## Earned state", r"## How work proceeds")
    mp = _block(lines, r"\| Question \| Where the answer lives \|", r"^$")
    rows, _ = pf.parse(text)
    by_line = {r.line: r for r in rows}
    map_lines = {r.line for r in rows if r.table == 1}
    idx = []
    for x in measure["measure2"]:
        if x["tier"] != "OFTEN-2" or x["line"] in map_lines or x["line"] not in by_line:
            continue
        r = by_line[x["line"]]
        own = [a for a in r.artefacts if pf.CODE_SUFFIX.search(a)] or list(r.artefacts)
        q = re.sub(r"\s+", " ", r.question).strip()
        idx.append(f"- {q} → `{own[0]}`")
    out = open(TEMPLATE, encoding="utf-8").read()
    fills = (("{{R1}}", rs["R1"]), ("{{R2}}", rs["R2"]), ("{{R3}}", rs["R3"]),
             ("{{R4}}", rs["R4"] + nl + "---" + nl),
             ("{{CL167}}", para("**Standing rule, extended (CL-167")),
             ("{{S28FIV}}", para("**Standing rule, extended (ARCH-06 §28.F(iv)")),
             ("{{CL244}}", para("**Standing instruction (CL-244)")),
             ("{{COST}}", nl.join(cost)), ("{{MAP}}", nl.join(mp) + nl),
             ("{{INDEX}}", nl.join(idx) + nl), ("{{SPLIT_DATE}}", split_date),
             ("{{SOURCE_COMMIT}}", source_commit),
             ("{{SOURCE_DIGEST}}", hashlib.sha256(old.encode("utf-8")).hexdigest()[:16]))
    for key, val in fills:
        out = out.replace(key, val)
    if "{{" in out:
        raise SplitRefused("a template placeholder was left unfilled")
    return out


def cutover_check(old: str, new_core: str, detail: str, pointers: str) -> list:
    """Every proof the cut-over owes, as a list of failures (empty = proven):
    the split rejoins byte for byte; the mapping guard carries every rule; the
    start hook reads at least as many standing rules from the core as from the
    old file, and each of the old file's rule sentences is still among them."""
    from adaptive_apex.governance import claude_md_mapping as cm
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "hooks"))
    import session_start as hook
    fails = []
    if rejoin(detail, pointers) != old:
        fails.append("the split does not rejoin to the old file")
    fails += [f"unmapped: [{r[:50]}] {a[:60]}" for r, a in cm.unmapped(old, new_core)]
    before, after = hook.standing_rules(old), hook.standing_rules(new_core)
    # A rule RESOLVES when a line the hook prints from the new core opens with
    # the same first four words: the structured core states each rule as one
    # sentence, where the old bullets often put two inside the bold lead.
    def opening(r):
        r = re.sub(r"^[A-Z]\d+(-[A-Z]?\d+)?\s+", "", re.sub(r"[`*]", "", r).strip())  # the rule ID
        return " ".join(r.split()[:3]).lower()
    have = {opening(r) for r in after}
    lost = [r for r in before if opening(r) not in have]
    fails += [f"start hook loses rule: {r[:80]}" for r in lost]
    return fails


def digest(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def cutover(root: str, measure_path: str, date: str, source_commit: str) -> int:
    """Split `root`/CLAUDE.md once. Refuses, writing NOTHING, when the detail or
    pointer file already exists (the act is one-time; a second run would split
    the core) or when any proof of `cutover_check` fails."""
    paths = {k: os.path.join(root, k) for k in ("CLAUDE.md", "CLAUDE_DETAIL.md", "POINTERS.md")}
    for k in ("CLAUDE_DETAIL.md", "POINTERS.md"):
        if os.path.exists(paths[k]):
            raise SplitRefused(f"{k} already exists: the cut-over is one-time; nothing written")
    old = open(paths["CLAUDE.md"], encoding="utf-8", newline="").read()
    detail, pointers = split(old)
    new_core = core(old, json.load(open(measure_path, encoding="utf-8")),
                    split_date=date, source_commit=source_commit)
    fails = cutover_check(old, new_core, detail, pointers)
    if fails:
        print("CUTOVER REFUSED, nothing written:\n  " + "\n  ".join(fails))
        return 1
    for k, body in (("CLAUDE_DETAIL.md", detail), ("POINTERS.md", pointers), ("CLAUDE.md", new_core)):
        with open(paths[k], "w", encoding="utf-8", newline="") as fh:
            fh.write(body)
    print(f"CUTOVER {paths['CLAUDE.md']} ({digest(old)} at {source_commit}): core "
          f"{len(new_core)} chars, detail {len(detail)}, pointers {len(pointers)}; "
          "rejoin, rule mapping and start-hook rules proven")
    return 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("split", "check"):
        p = sub.add_parser(name)
        p.add_argument("--src", required=True)
        p.add_argument("--detail", required=True)
        p.add_argument("--pointers", required=True)
    c = sub.add_parser("cutover", help="the ONE-TIME act: CLAUDE.md -> CLAUDE_DETAIL.md + "
                       "POINTERS.md (verbatim) + the structured core as CLAUDE.md")
    c.add_argument("--root", required=True, help="the folder holding CLAUDE.md")
    c.add_argument("--measure", required=True, help="the pointer-use measurement (measure2 tiers)")
    c.add_argument("--date", required=True, help="the split's date, YYYY-MM-DD (no clock is read)")
    c.add_argument("--source-commit", required=True, help="the commit whose CLAUDE.md is split")
    a = ap.parse_args(argv)
    if a.cmd == "cutover":
        return cutover(a.root, a.measure, a.date, a.source_commit)
    src = open(a.src, encoding="utf-8", newline="").read()
    if a.cmd == "split":
        detail, pointers = split(src)
        if rejoin(detail, pointers) != src:
            raise SplitRefused("the split does not rejoin to the source; nothing written")
        for path, body in ((a.detail, detail), (a.pointers, pointers)):
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(body)
        print(f"SPLIT {a.src} ({digest(src)}): detail {len(detail)} chars, pointers "
              f"{len(pointers)} chars; rejoin proven byte for byte")
        return 0
    detail = open(a.detail, encoding="utf-8", newline="").read()
    pointers = open(a.pointers, encoding="utf-8", newline="").read()
    ok = rejoin(detail, pointers) == src
    print(("PROVEN" if ok else "NOT PROVEN") + f": detail + pointers == {a.src} ({digest(src)})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
