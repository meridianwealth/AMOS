"""CL-978 build (session A6, 2026-12-01): on the live judged stores, does the
built forward expectation move any figure against the module at a base commit?

    py -3.14 research/measure_cl978_build_unmoved.py --base 4e461d65 --live <live tree>

Read only. Loads the base module from `git show BASE:...` into a temp file,
fits both priors on the same rows, and compares eb_hc, parts and version per
strategy (first judged row each). Also reports the cells carrying the
walk-forward-only figure and whether a forced-on switch would read it.
"""
from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--live", required=True)
    a = ap.parse_args()
    from adaptive_apex.research import forward_expectation as new
    src = subprocess.run(["git", "-C", str(REPO), "show",
                          f"{a.base}:adaptive_apex/research/forward_expectation.py"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "fe_base.py"
        p.write_text(src, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("fe_base", p)
        old = importlib.util.module_from_spec(spec)
        sys.modules["fe_base"] = old
        spec.loader.exec_module(old)
    rows = new.judged_rows(a.live)
    cn, co = new.cells(rows), old.cells(rows)
    pn, po = new.fit_prior(list(cn.values())), old.fit_prior(list(co.values()))
    print("rows", len(rows), "cells", len(cn), len(co), "wf_cells", pn.wf_cells, "read", pn.wf_read)
    print("prior equal", (pn.m, pn.tau2, pn.mean_v) == (po.m, po.tau2, po.mean_v))
    first = {}
    for r in rows:
        first.setdefault(r.get("strategy_id"), r)
    diff = 0
    for r in first.values():
        x, y = new.expectation(r, pn), old.expectation(r, po)
        if (x.get("eb_hc"), x.get("parts"), x["version"]) != (y.get("eb_hc"), y.get("parts"), y["version"]):
            diff += 1
    print("strategies", len(first), "eb_hc/parts/version differ", diff)
    pf = new.fit_prior(list(cn.values()), readmit=True)
    print("forced on: wf_cells", pf.wf_cells, "read", pf.wf_read, "(floor", new.PRIOR_MIN_CELLS, ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
