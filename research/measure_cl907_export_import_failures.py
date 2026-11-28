"""CL-907 measurement: every LIBRARY module (landed_imports.is_library) of a
commit, imported in the landed-imports export exactly as the route imports it,
once with the route's EXPORT_ROOTS and once with tests/ added. Prints each
module that fails in either, and why. Read-only: exports go to a temp dir.

    py -3.14 research/measure_cl907_export_import_failures.py [COMMIT]
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import landed_imports as LI  # noqa: E402


def run(commit: str, roots) -> dict:
    saved = LI.EXPORT_ROOTS
    LI.EXPORT_ROOTS = tuple(roots)
    work = Path(tempfile.mkdtemp(prefix="cl907_measure_"))
    try:
        t0 = time.monotonic()
        root = LI.export(REPO, commit, work / "x")
        t_exp = time.monotonic() - t0
        texts = LI._library_texts(root)
        libs = sorted(r for r, s in texts.items() if LI.is_library(r, s))
        t1 = time.monotonic()
        got, why = {}, ""
        for i in range(0, len(libs), 120):    # the Windows command line is ~32k chars
            part, w = LI.run_importer(root, libs[i:i + 120], 900.0)
            got.update(part or {})
            why = why or w
        t_imp = time.monotonic() - t1
        size = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
        return {"roots": list(roots), "libs": len(libs), "export_s": round(t_exp, 1),
                "import_s": round(t_imp, 1), "export_bytes": size, "why": why,
                "failing": {r: v for r, v in (got or {}).items() if v != "OK"}}
    finally:
        LI.EXPORT_ROOTS = saved
        shutil.rmtree(work, ignore_errors=True)


def main() -> int:
    commit = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
    a = run(commit, LI.EXPORT_ROOTS)
    b = run(commit, LI.EXPORT_ROOTS + ("tests",))
    print(json.dumps({"commit": commit, "route": {k: v for k, v in a.items() if k != "failing"},
                      "with_tests": {k: v for k, v in b.items() if k != "failing"}}, indent=1))
    for r in sorted(set(a["failing"]) | set(b["failing"])):
        print(f"{r}\n   route:      {a['failing'].get(r, 'OK')[:200]}\n   with tests: {b['failing'].get(r, 'OK')[:200]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
