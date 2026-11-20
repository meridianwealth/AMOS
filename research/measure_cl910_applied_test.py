r"""F243 / CL-910, fresh step 1 again: which test, at which count, actually DECIDED each recorded
pass (research/R-CL910-fresh-step4.md, section 3.2). It bears on 3c ("the bar the judge really
applies") and on the count options c1 to c6.

    py -3.14 research/measure_cl910_applied_test.py --live <live root> --json <new record path>

Reads `data/loop_state/bg_passes.jsonl` only. Refuses to overwrite a record (S6). No clock.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from measure_cl910_options import _rows                           # noqa: E402

_PSR = re.compile(r"PSR\(0\) ([0-9.]+) vs ([0-9.]+)")
_SCORE = re.compile(r"creation score ([0-9.\-]+) against (\d+) effective trials is a RANKING score "
                    r"and gated nothing")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    out = Path(a.json)
    if out.exists():
        print(f"REFUSED: {out} exists; name a new run", file=sys.stderr)
        return 1
    rows = list(_rows(Path(a.live) / "data" / "loop_state" / "bg_passes.jsonl"))
    by_route = collections.defaultdict(lambda: collections.Counter())
    psr_bars, score_gated_nothing, months = collections.Counter(), 0, collections.Counter()
    for r in rows:
        route = str(r.get("route"))
        by_route[route]["passes"] += 1
        by_route[route]["kc4_spa: " + str(r.get("kc4_spa"))[:60]] += 1
        by_route[route]["nominator: " + str(r.get("nominator"))] += 1
        m = _PSR.search(str(r.get("nomination_basis") or ""))
        if m:
            psr_bars[m.group(2)] += 1
        if _SCORE.search(str(r.get("judgement_reason") or "")):
            score_gated_nothing += 1
        months[(str(r.get("run_on"))[:7], route)] += 1
    doc = {"what": "F243 / CL-910: the test that decided each recorded pass",
           "passes": len(rows), "by_route": {k: dict(v) for k, v in by_route.items()},
           "psr_nomination_bars": dict(psr_bars),
           "judgement_reason_says_creation_score_gated_nothing": score_gated_nothing,
           "by_month_and_route": {f"{k[0]} {k[1]}": v for k, v in sorted(months.items())}}
    payload = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False).encode("utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "xb") as fh:
        fh.write(payload)
    print(payload.decode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
