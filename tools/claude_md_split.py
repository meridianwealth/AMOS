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
import sys
from typing import Tuple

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


def digest(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("split", "check"):
        p = sub.add_parser(name)
        p.add_argument("--src", required=True)
        p.add_argument("--detail", required=True)
        p.add_argument("--pointers", required=True)
    a = ap.parse_args(argv)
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
