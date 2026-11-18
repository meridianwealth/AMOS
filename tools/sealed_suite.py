"""Run the suite SEALED from one commit, in its two lanes — CL-378 (F106).

    py -3.14 tools/sealed_suite.py [--commit HEAD] [--lanes hermetic,live]
                                   [--workers 16] [--out record.json] [--keep]

The hermetic lane runs every test NOT declared live-state, in an export of the
commit whose `data/` is the commit's own fixtures, with every write outside the
work folder refused. The live lane runs ONLY the declared live-state tests
(`tests/live_state_tests.json`), in an export of the same commit whose `data/`
and `artifacts/` are junctions onto the live tree, every store write refused.
The hermetic export carries the repository's history UP TO the commit (a
private clone, CL-411's residue): history is a function of the commit. Exit 3
means the run completed and the hermetic lane holds failures, each printed:
a code red or a dependency outside the commit that no declaration names.

The record (`--out`, default inside the work folder) names the commit, the
vault commit, each lane's counts with `collected`, every test that did not
pass with its message, what each lane deselected, the partition check and every
fence refusal. It writes nothing under the live tree.

Library: `adaptive_apex/governance/sealed_suite.py`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import live_root as LR      # noqa: E402
from adaptive_apex.governance import sealed_suite as SS    # noqa: E402
from adaptive_apex.governance import suite_lanes as LN     # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--commit", default="HEAD")
    ap.add_argument("--lanes", default=f"{LN.HERMETIC},{LN.LIVE}")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--work", default=None, help="the work folder (default: a new temp folder)")
    ap.add_argument("--out", default=None, help="where the JSON record goes (default: <work>/sealed_suite.json)")
    ap.add_argument("--keep", action="store_true", help="keep the exports after the run")
    ap.add_argument("--no-vault", action="store_true", help="run with no vault copy")
    ap.add_argument("--timeout", type=float, default=3600)
    ap.add_argument("extra", nargs="*", help="further pytest arguments, after --")
    a = ap.parse_args(argv)
    lanes = [x.strip() for x in a.lanes.split(",") if x.strip()]
    bad = [x for x in lanes if x not in (LN.HERMETIC, LN.LIVE)]
    if bad:
        ap.error(f"unknown lane(s): {bad}")
    live = LR.live_root(REPO)
    rec = SS.run(live, a.commit, work=a.work, lanes=lanes, workers=a.workers, extra=a.extra,
                 timeout=a.timeout, use_vault=not a.no_vault, keep=a.keep)
    out = Path(a.out) if a.out else Path(rec["work"]) / "sealed_suite.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, sort_keys=True), encoding="utf-8")
    print(f"commit {rec['commit'][:12]}  vault {str(rec.get('vault_commit') or '-')[:12]}")
    for lane, r in rec["lanes"].items():
        c = r["counts"] or {}
        rep = r["report"] or {}
        print(f"  {lane:9s} {r['status']:10s} collected {c.get('collected', '-')}  passed {c.get('passed', '-')}"
              f"  failed {c.get('failed', '-')}  errors {c.get('error', '-')}  skipped {c.get('skipped', '-')}"
              f"  deselected by declaration {len(rep.get('deselected_names') or [])}")
    if rec.get("partition") is not None:
        p = rec["partition"]
        print(f"  partition {'OK' if p['ok'] else 'BROKEN'}: {p}")
    print(f"  fence refusals: {sum(len(f.get('refused', [])) for f in rec['fence'])}")
    for lane, h in (rec.get("history") or {}).items():
        print(f"  {lane} history: carried at {h['commit'][:12]}, status {'clean' if h['clean'] else 'DIRTY'}")
    # CL-411 (F106, 2026-10-27): a hermetic failure is a finding to READ — a
    # code red, or a dependency on something outside the commit that no
    # declaration names. Before this, the lane carried 115 such failures as an
    # unratcheted "blind spot" and exited 0, so a new one joined them unseen.
    herm = hermetic_failures(rec)
    if herm:
        print(f"  HERMETIC FAILURES: {len(herm)} — each a code red or an undeclared dependency; read each:")
        for n in herm[:40]:
            print(f"    {n}")
    print(f"record: {out}")
    incomplete = any(r["status"] != "RAN" for r in rec["lanes"].values())
    if incomplete or (rec.get("partition") and not rec["partition"]["ok"]):
        return 2
    return 3 if herm else 0


def hermetic_failures(rec: dict) -> list:
    """Every test that FAILED or ERRORED in the hermetic lane, by name."""
    lane = (rec.get("lanes") or {}).get(LN.HERMETIC) or {}
    return sorted(k for k, v in (lane.get("not_passed") or {}).items()
                  if v.get("outcome") in ("failed", "error"))


if __name__ == "__main__":
    raise SystemExit(main())
