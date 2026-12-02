"""CL-951 measurement (session A11, 2026-12-02): how many ask notes' results commits carry a
gate record in which a DECIDING input held no decisions. Read only: git history of this tree.

For every research note that ask_readiness reads to a results commit, every JSON file under
artifacts/ that the results commit changed is read AT that commit and scanned for:
  marker   a value "NO DECISIONS" (any case, _ or space) or a key NO_DECISIONS true, at a key path
           that passes through a key containing "decid";
  zero     a key named n, n_decisions, decisions or n_dec with value 0 on such a path.
Prints one line per hit and a summary; --json PATH writes the rows to a NEW file.

Usage: py -3.14 research/measure_cl951_empty_deciding.py [--json artifacts/cl951/...json]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import ask_readiness as AR  # noqa: E402

_MARK = re.compile(r"^no[ _]decisions$", re.I)
_ZERO_KEYS = {"n", "n_decisions", "decisions", "n_dec"}


def scan(obj, path=(), hits=None):
    hits = [] if hits is None else hits
    deciding = any("decid" in str(p).lower() for p in path)
    if isinstance(obj, dict):
        for k, v in obj.items():
            if deciding and str(k).upper() == "NO_DECISIONS" and v is True:
                hits.append(("marker", "/".join(map(str, path + (k,)))))
            elif deciding and str(k).lower() in _ZERO_KEYS and v == 0 and not isinstance(v, bool):
                hits.append(("zero", "/".join(map(str, path + (k,)))))
            else:
                scan(v, path + (k,), hits)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            scan(v, path + (i,), hits)
    elif isinstance(obj, str) and deciding and _MARK.match(obj.strip()):
        hits.append(("marker", "/".join(map(str, path))))
    return hits


def git(*a):
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, encoding="utf-8",
                          errors="replace").stdout


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    notes = sorted(p.relative_to(REPO).as_posix() for p in (REPO / "research").glob("R-*.md"))
    rows, n_results = [], 0
    for note in notes:
        try:
            v = AR.check(REPO, note)
        except Exception as e:                       # noqa: BLE001 -- a measurement, print and go on
            print(f"SKIP {note}: {e}")
            continue
        r = v.facts.get("results")
        if not r:
            continue
        n_results += 1
        full = git("rev-parse", r).strip()
        files = [f for f in git("show", "--no-renames", "--format=", "--name-only", full).splitlines()
                 if f.startswith("artifacts/") and f.endswith(".json")]
        for f in files:
            try:
                rec = json.loads(git("show", f"{full}:{f}"))
            except ValueError:
                continue
            hits = scan(rec)
            if hits:
                rows.append({"note": note, "results": r, "ready": v.ready, "record": f,
                             "hits": len(hits), "first": hits[0]})
                print(f"{'READY' if v.ready else 'NOT READY'}  {note}  {r}  {f}  {len(hits)} hit(s), "
                      f"first {hits[0]}")
    print(f"notes with results: {n_results}; notes with an empty deciding input in a results record: "
          f"{len({r['note'] for r in rows})}")
    if a.json:
        p = REPO / a.json
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "x", encoding="utf-8") as fh:
            json.dump({"n_results": n_results, "rows": rows}, fh, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
