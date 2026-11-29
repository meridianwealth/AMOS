r"""Station 1 for the L08 cluster (fault log CL-107): does a register row with an
extra delimiter get read with its columns SHIFTED, silently?

HOW THIS WAS FOUND, recorded because it matters. At L08's station 2 the fold's
own clustering listing printed two rows' Register-row cell as `δ̂` and
`window mean − p0` — mathematics, where a register id belongs. Those two rows
(CL-76, CL-77) each actually read **YES** in Needs-a-ruling, and the listing
showed them as needing none. **The fault log's own shape misled the fold's
station 4, in the direction of treating a required ruling as not required.**

WHAT THIS MEASURES, through the estate's OWN parser (`id_registry.build_index`)
rather than a splitter written here — the lesson of L05, where measuring my own
reading would have proved nothing about the estate's:

  1  SHAPE. Every row of every declared issuance site against the number of
     columns that site's own header declares.
  2  THE CAUSE, separated. A markdown table escapes a literal pipe as `\|`.
     `id_registry._cells` does `line.strip().strip("|").split("|")`, which
     splits on `\|` too. So a row can be mis-parsed because it carries a BARE
     pipe (a row defect) or because it carries a correctly ESCAPED one the
     reader does not honour (a parser defect). Each is counted separately
     because the fix differs.
  3  THE CONSEQUENCE, and only where it is WELL-DEFINED. For an escaped row the
     correct parse is knowable, so every shifted column is named. For a bare
     pipe it is NOT mechanically knowable, and that is the finding: such a row
     cannot be read correctly by anything and must be refused rather than
     silently shifted.
  4  BLAST RADIUS: how many call sites read a cell by name and inherit the
     shift.

It asserts nothing and fixes nothing. No clock, no randomness.

Usage:  py -3.14 scripts/measure_register_row_shape.py [--json PATH]
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.governance.id_registry import (                   # noqa: E402
    SITE_BY_KEY, build_index)

#: the four columns a fold's station 4 depends on, where a site has them
TAIL = ("Owner", "Needs a ruling", "Register row", "Status")
BARE_PIPE = re.compile(r"(?<!\\)\|")
ESCAPED_PIPE = re.compile(r"\\\|")


def cells_escape_aware(line: str) -> list:
    """Split a markdown row on UNESCAPED pipes only — the same operation as
    `id_registry._cells` with the escape honoured. The difference between the
    two is the parser half of the defect."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    out, cur, k = [], [], 0
    while k < len(s):
        if s[k] == "\\" and k + 1 < len(s) and s[k + 1] == "|":
            cur.append("|")
            k += 2
        elif s[k] == "|":
            out.append("".join(cur).strip())
            cur = []
            k += 1
        else:
            cur.append(s[k])
            k += 1
    out.append("".join(cur).strip())
    return out


def _register_path(root: str, register: str):
    from adaptive_apex.governance.vault_path import vault_file
    for base in (str(vault_file("05-build")), root):
        p = os.path.join(base, register)
        if os.path.isfile(p):
            return p
    return None


def measure(root: str = ".") -> dict:
    out = {"sites": {}, "misshaped": [], "rows": 0}
    cache: dict = {}
    for i in build_index().issuances:
        site = SITE_BY_KEY.get(i.site_key)
        if site is None or not site.header:
            continue
        want, have = len(site.header), len(i.cells or ())
        key = f"{site.register}::{site.what[:40]}"
        s = out["sites"].setdefault(
            key, {"declared_columns": want, "rows": 0, "misshaped": 0})
        s["rows"] += 1
        out["rows"] += 1
        if have == want:
            continue
        s["misshaped"] += 1
        path = _register_path(root, site.register)
        if path not in cache:
            cache[path] = (open(path, encoding="utf-8").read().split("\n")
                           if path else [])
        src = cache[path]
        line = src[i.line - 1] if 0 < i.line <= len(src) else ""
        honoured = cells_escape_aware(line) if line else []
        bare_extra = max(0, len(BARE_PIPE.findall(line)) - (want + 1)) if line else 0
        row = {"id": i.qualified, "line": i.line, "register": site.register,
               "site": site.what[:60], "declared_columns": want,
               "actual_cells": have, "extra": have - want,
               "escape_aware_cells": len(honoured),
               "correct_parse_knowable": len(honoured) == want,
               "bare_extra_pipes": bare_extra,
               "escaped_pipes": len(ESCAPED_PIPE.findall(line)) if line else 0,
               "header": [str(c) for c in site.header],
               "reads": {}, "correct": {}, "shifted": []}
        row["cause"] = ("the ROW: a bare `|` inside a cell"
                        if bare_extra > 0 else
                        "the PARSER: the pipe IS escaped and is not honoured")
        # what a POSITIONAL read returns — the shifted read this script exists
        # to measure. ~~`i.cell(col)`~~: since L08 `cell()` refuses a
        # mis-shaped row (`RowShapeUnknown`), so this script raised on the
        # first row it was written to measure (found by F46, 2026-10-09).
        for n, col in enumerate(site.header):
            row["reads"][str(col)] = (i.cells[n] if n < len(i.cells) else "")[:90]
        if row["correct_parse_knowable"]:
            for n, col in enumerate(site.header):
                row["correct"][str(col)] = honoured[n][:90]
            row["shifted"] = [str(c) for c in site.header
                              if row["reads"][str(c)].strip()
                              != row["correct"][str(c)].strip()]
        out["misshaped"].append(row)
    return out


def blast_radius(root: str = ".") -> dict:
    """How many places read an ISSUANCE's cell by name.

    THE FIRST VERSION OF THIS COUNTED 124 and was wrong: it counted every
    `.cell(` in the estate, and most of them are
    `adaptive_apex/reporting/scorecard_writer.py`'s unrelated scorecard-cell
    API. A substring is not a reference -- the mistake L06's reader census made
    twice. Scoped to files that actually import this registry, and this
    cluster's own two scripts are excluded so the measurement does not count
    itself.
    """
    n, files = 0, {}
    mine = {"scripts/measure_register_row_shape.py",
            "scripts/mc_register_row_shape.py"}
    for base in ("adaptive_apex", "scripts", "tools", "tests"):
        d = os.path.join(root, base)
        if not os.path.isdir(d):
            continue
        for dirpath, _dirs, names in os.walk(d):
            if "__pycache__" in dirpath:
                continue
            for name in names:
                if not name.endswith(".py"):
                    continue
                full = os.path.join(dirpath, name)
                rel = os.path.relpath(full, root).replace("\\", "/")
                if rel in mine:
                    continue
                try:
                    src = open(full, encoding="utf-8").read()
                except OSError:
                    continue
                if "id_registry" not in src and "build_index" not in src:
                    continue
                c = src.count(".cell(")
                if c:
                    n += c
                    files[rel] = c
    return {"cell_call_sites": n, "files": files,
            "note": "files importing this registry only; scorecard_writer's "
                    "unrelated .cell( API is excluded"}


def _yes(v: str) -> bool:
    return v.lower().lstrip("* ").startswith("yes")


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    m, br = measure(a.root), blast_radius(a.root)

    print(f"1. SHAPE, through the estate's own parser ({m['rows']} issuances)")
    for key, s in sorted(m["sites"].items()):
        mark = "   <-- MIS-SHAPED" if s["misshaped"] else ""
        print(f"   {s['rows']:>4} rows, {s['declared_columns']:>2} declared "
              f"columns, {s['misshaped']:>2} mis-shaped  {key}{mark}")
    total = sum(s["misshaped"] for s in m["sites"].values())
    print(f"   TOTAL MIS-SHAPED: {total} of {m['rows']}")

    bare = [r for r in m["misshaped"] if r["bare_extra_pipes"] > 0]
    esc = [r for r in m["misshaped"] if r["bare_extra_pipes"] == 0]
    print(f"\n2. THE CAUSE, separated: {len(bare)} row defect(s) (a bare `|`), "
          f"{len(esc)} parser defect(s) (an escaped `|` not honoured)")

    print(f"\n3. THE CONSEQUENCE")
    for r in m["misshaped"]:
        print(f"\n   {r['id']}  {r['register']} line {r['line']}  "
              f"(+{r['extra']} cell(s))  — {r['cause']}")
        if not r["correct_parse_knowable"]:
            print(f"      escape-aware parse yields {r['escape_aware_cells']} "
                  f"cells against {r['declared_columns']} declared: NO reader "
                  f"can know which cell is which, and the right answer is not "
                  f"recoverable mechanically.")
            for col in TAIL:
                if col in r["reads"]:
                    print(f"      {col:<16} reads {r['reads'][col][:52]!r}")
            continue
        print(f"      the escape is correct; {len(r['shifted'])} of "
              f"{r['declared_columns']} columns read wrong")
        for c in r["shifted"]:
            print(f"      {c[:16]:<16} reads   {r['reads'][c][:46]!r}")
            print(f"      {'':<16} correct {r['correct'].get(c, '')[:46]!r}")

    hidden = [r["id"] for r in m["misshaped"]
              if r["correct_parse_knowable"]
              and _yes(r["correct"].get("Needs a ruling", ""))
              and not _yes(r["reads"].get("Needs a ruling", ""))]
    unknowable = [r["id"] for r in m["misshaped"]
                  if not r["correct_parse_knowable"]]
    print(f"\n4. A REQUIRED RULING THAT DOES NOT READ AS ONE: {hidden or 'none'}")
    print(f"   CORRECT PARSE NOT MECHANICALLY KNOWABLE: {unknowable or 'none'}")
    print(f"\n5. BLAST RADIUS: {br['cell_call_sites']} call sites read a cell by "
          f"name, across {len(br['files'])} file(s)")

    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"measure": m, "blast_radius": br,
                       "ruling_hidden": hidden, "unknowable": unknowable},
                      fh, indent=1, default=str)
        print("\nwrote", a.json)
    return 0


if __name__ == "__main__":
    # CL-764: reconfigured here, never rebound at import - a module-level
    # TextIOWrapper over sys.stdout.buffer closed the buffer for whoever imported it
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
