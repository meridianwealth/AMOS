"""CL-772 / CL-773 own-measurement leg: read every LEFTOVERS block on the
ledger at HEAD and class each RULING and FIXED tag under the candidate
predicates. Prints only; writes nothing (safe_commit refuses a research
script that writes files).

  RULING CL-n  ok when the row's "Needs a ruling" cell reads anything but
               NOT_OWED (alerts/rulings.ruling_cell), or the row is no longer
               open (a settled row's ask is moot). MIS-TAG: an OPEN row whose
               cell reads NOT_OWED - the ask lives only in a ledger sentence,
               which the rulings sitting cannot read (FIX_DRILL 2026-10-13 s2).
  FIXED CL-n   ok when a path in the row's Where cell is among the files the
               addendum's cited commits, and the commit that landed
               its heading, change (FIX_DRILL 2026-10-13 s1(a)).
               Also reports whether the row reads open.
  any CL-n     DEAD when the id is not issued, or issued and not active.

Run: py -3.14 research/measure_cl772_leftover_tags.py
"""
from __future__ import annotations

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts.rulings import NOT_OWED, ruling_cell  # noqa: E402
from adaptive_apex.governance import handoff_check as HC  # noqa: E402
from adaptive_apex.governance.fault_intake import where_paths  # noqa: E402
from adaptive_apex.governance.id_registry import build_index  # noqa: E402

TAG = re.compile(r"\b(FIXED|RULING) CL-(\d+)\b")


def git(*a):
    return subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def main():
    idx = build_index()
    rows = {i.local: i for i in idx.issuances if i.prefix == "CL"}
    live = HC.live_open_rows()
    ledger = HC.ledger_at_head(REPO)
    commits = set(git("rev-list", "HEAD").split())
    short = {}
    files_of = {}

    def resolve(tok):
        if tok in short:
            return short[tok]
        hit = next((c for c in commits if c.startswith(tok)), None) if len(tok) >= 7 else None
        short[tok] = hit
        return hit

    def diff_files(sha):
        if sha not in files_of:
            files_of[sha] = set(git("show", "--name-only", "--format=", sha).split())
        return files_of[sha]

    def landing(n):
        r = git("log", "--reverse", "--format=%H", "-S", f"## Addendum {n} ", "--",
                "MILESTONE_LEDGER.md").split()
        return {r[0]} if r else set()

    out = Counter()
    examples = {}
    for n, _d, text in HC.addendum_blocks(ledger):
        items = HC.leftovers_lines(text)
        if not items:
            continue
        cited = None
        for item in items:
            for kind, num in TAG.findall(item):
                row = rows.get(num)
                if row is None or not row.is_active:
                    k = (kind, "DEAD")
                elif kind == "RULING":
                    cls, _ = ruling_cell(row.cell("Needs a ruling"))
                    is_open = num in live or f"CL-{num}" in live
                    k = (kind, "ok_cell" if cls != NOT_OWED else
                         ("MISTAG_open_not_owed" if is_open else "ok_settled_not_owed"))
                else:
                    if cited is None:
                        toks = set(HC._HEX.findall(text)) - set(HC._EVIDENCE.findall(text))
                        shas = {s for s in (resolve(t) for t in toks) if s}
                        shas |= landing(n)
                        cited = set().union(*(diff_files(s) for s in shas)) if shas else set()
                    paths = set(where_paths(row.cell("Where")))
                    if not paths:
                        k = (kind, "where_names_no_path")
                    elif paths & cited:
                        is_open = num in live or f"CL-{num}" in live
                        k = (kind, "ok_in_diff_but_row_OPEN" if is_open else "ok_in_diff")
                    elif not cited:
                        k = (kind, "addendum_cites_no_commit")
                    else:
                        k = (kind, "NOT_IN_DIFF")
                out[k] += 1
                examples.setdefault(k, []).append(f"add.{n} CL-{num}")
    for k in sorted(out):
        print(f"{k[0]:7s} {k[1]:28s} {out[k]:4d}  e.g. {', '.join(examples[k][-6:])}")


if __name__ == "__main__":
    main()
