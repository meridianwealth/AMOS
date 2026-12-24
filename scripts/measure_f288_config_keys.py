"""F288 / CL-1233, CL-1325 measurement (session A7, 2026-12-24): which leaves of a config file does
any code read?

For every leaf of the file it lists the code files (adaptive_apex/, scripts/, tools/; *.py; the two
configuration modules excluded, they declare keys rather than act on them) that carry the leaf's
NAME as a quoted string. A leaf with no such file is read by nothing. A name match is a NECESSARY
condition for a reader, not a sufficient one (`"enabled"` matches the kill switch and `cfg["live"]`),
so a hit is read by hand before it is called a consumer; a zero is conclusive for this tree.

  py -3.14 scripts/measure_f288_config_keys.py [config/system.yaml] > research/data/R-F288/measured.txt
"""
from __future__ import annotations

import pathlib
import re
import sys

import yaml

REPO = pathlib.Path(__file__).resolve().parents[1]
EXCLUDED = {"adaptive_apex/config.py", "adaptive_apex/runtime/config_resolution.py",
            "adaptive_apex/runtime/config_schema.py", "scripts/measure_f288_config_keys.py"}


def leaves(node, prefix=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from leaves(v, f"{prefix}.{k}" if prefix else str(k))
    else:
        yield prefix, type(node).__name__


def code_files():
    for top in ("adaptive_apex", "scripts", "tools"):
        for p in sorted((REPO / top).rglob("*.py")):
            rel = p.relative_to(REPO).as_posix()
            if rel not in EXCLUDED and "__pycache__" not in rel:
                yield rel, p.read_text(encoding="utf-8", errors="replace")


def main(argv):
    path = REPO / (argv[0] if argv else "config/system.yaml")
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    files = list(code_files())
    rows = list(leaves(cfg))
    zero = 0
    print(f"file: {path.relative_to(REPO).as_posix()}  leaves: {len(rows)}  code files scanned: {len(files)}")
    for dotted, typ in rows:
        leaf = dotted.rsplit(".", 1)[-1]
        pat = re.compile(r"[\"']" + re.escape(leaf) + r"[\"']")
        hits = [rel for rel, text in files if pat.search(text)]
        zero += not hits
        print(f"{dotted}\t{typ}\t{len(hits)}\t{' '.join(hits[:4])}")
    print(f"leaves whose name no code file carries: {zero}")


if __name__ == "__main__":
    main(sys.argv[1:])
