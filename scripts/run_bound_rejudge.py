"""List the re-runs CL-520 owes now: every judged row priced on a delay that a
measured or derived figure has superseded, by kind.

    py -3.14 scripts/run_bound_rejudge.py --list [--root PATH]

F153 / CL-520 (RULED, note under addendum 1148). The selection is
`adaptive_apex/research/rejudge_bound.py`'s; this reads the live stores
(`data/loop_state/bg_passes.jsonl`, `bg_failures.jsonl`, the execution-delay
record and the bar loop's tick store) and judges NOTHING.

NOT YET BUILT, named so nobody mistakes the listing for the act:
* `--run`: each target re-judged ONCE by the creation loop's own judge on the
  SAME consumed window, counted in the live KC4 pool as the row's second look,
  under a holdout-discipline decision of its own (as F70 has
  `PRESAMPLE_RETRY`). A re-run is a later read of the same held-out data, so
  addendum 642's clamp holds: it can never grant a failed cell a PASS.
* hence RE-ENTRY TO T1 is not a pass row: a re-entrant reaches T1 forward
  paper through its own admission record, which T1's intake must read; the
  verdict of record stays FAILED.
Today nothing is owed: no venue has a measured execution delay or a derived
bound, so `--list` reads empty and says why.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.research import rejudge_bound as rb  # noqa: E402


def _jsonl(p: Path) -> list:
    if not p.exists():
        return []
    from adaptive_apex.runtime.durable_replace import read_shared_text
    out = []
    for line in read_shared_text(p).splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def listing(root: Path) -> dict:
    ls = root / "data" / "loop_state"
    rec_p = root / "data" / "live" / "execution_delay.json"
    rec = json.loads(rec_p.read_text(encoding="utf-8")) if rec_p.exists() else None
    figures = {}

    def fig(v):
        if v not in figures:
            figures[v] = rb.figure_now(v, rec, root)
        return figures[v]
    done = {r.get("key") for r in _jsonl(root.joinpath(*rb.STORE))}
    passes, failures = _jsonl(ls / "bg_passes.jsonl"), _jsonl(ls / "bg_failures.jsonl")
    from adaptive_apex.research import fill_convention as fc
    bound_priced = {
        "passes": sum(1 for r in passes if fc.priced_under_bound(r)),
        "failures_a_priori": sum(1 for r in failures if fc.priced_under_bound(r)
                                 and rb.basis_kind(rb._plan(r).get("latency_basis")) == rb.A_PRIORI)}
    t = rb.targets(passes, failures, fig, done=done)
    return {"targets": t, "bound_priced": bound_priced,
            "figures": {v: {"seconds": f.seconds, "kind": f.kind, "n": f.n,
                            "basis": f.basis[:200]} for v, f in figures.items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", required=True)
    ap.add_argument("--root", default=None)
    a = ap.parse_args(argv)
    root = Path(a.root) if a.root else ROOT
    out = listing(root)
    print(json.dumps({"owed": len(out["targets"]), **out}, indent=1, default=str)[:20000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
