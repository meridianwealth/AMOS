"""WHERE DOES X LIVE? — the lookup over the pointer rows (F164 / CL-679).

Prints the best-matching pointer rows VERBATIM, each with its line and date,
and every later dated note that names the row's files or ids — a row is never
served without the notes that correct it (`adaptive_apex/governance/
pointer_file.py` says why).

Usage:
  py -3.14 tools/where.py <words or a path> [--source FILE] [--limit N]

`--source` defaults to the pointer file once it exists, else CLAUDE.md.
"""
from __future__ import annotations

import argparse
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import pointer_file   # noqa: E402

#: The append-only pointer file the tables move to (not yet created; its
#: creation is the restructure Hussain directed, landed on his word).
POINTER_FILE = os.path.join(REPO, "POINTERS.md")
FALLBACK = os.path.join(REPO, "CLAUDE.md")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description="Where does X live?")
    ap.add_argument("query", nargs="+")
    ap.add_argument("--source", default=None)
    ap.add_argument("--limit", type=int, default=5)
    a = ap.parse_args(argv)
    # The rows carry non-ASCII text (dashes, section signs); on a Windows pipe
    # stdout is cp1252 and printing them crashed the skill's injected command
    # (F164 experiment, research/R-F164B-routing.md section 7).
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    src = a.source or (POINTER_FILE if os.path.exists(POINTER_FILE) else FALLBACK)
    if not os.path.exists(src):
        print(f"POINTER SOURCE UNREADABLE: {src} does not exist. Stop and say so.")
        return 2
    text = open(src, encoding="utf-8").read()
    query = " ".join(a.query)
    hits = pointer_file.search(text, query, limit=a.limit)
    notes = pointer_file.search_notes(text, query, carried=hits)
    print(pointer_file.render(hits, source=os.path.relpath(src, REPO), notes=notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
