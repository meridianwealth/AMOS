"""F199 / CL-972 build, drill step 10: the BUILT first-print leg (`research.first_print.reading`)
run read-only over every row of the live replay ledger, as if each window were judged today on
the file now on disk. Records each row's state and class counts, and the leg's own time per row
(owed by R-CL972-1 section 3: "That run's time is owed in the build's own measurement").

Reads only: `<live-root>/data/trials/pit_replays.jsonl`, `<live-root>/data/cache/*.csv` and the
vintage ledgers beside them. Writes one record through `gate_report.write_record`.

    py -3.14 research/measure_cl972_built_leg.py --live-root C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod \
        --json artifacts/cl972_built_leg/run1.json
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "research"))

from measure_cl972_first_print_coverage import _cache_file, _rows  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", required=True)
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    from adaptive_apex.research import first_print as fpr
    from adaptive_apex.series import fingerprint as fp
    root = Path(a.live_root)
    cache = root / "data" / "cache"
    rows = _rows(root / "data" / "trials" / "pit_replays.jsonl")
    states, reasons, per, secs = collections.Counter(), collections.Counter(), [], []
    total = collections.Counter()
    for r in rows:
        ws, we = str(r["window_start"]), str(r["window_end"])
        p = _cache_file(cache, r["instrument"], ws)
        t0 = time.perf_counter()
        if p is None:
            rec = {"state": "NO_FILE", "counts": {}}
        else:
            text = p.read_text(encoding="utf-8")
            dates = [ln.split(",", 1)[0] for ln in fp.csv_body_lines(text)]
            upto = [d for d in dates if d[:len(we)] <= we]
            win = [d for d in upto if d[:len(ws)] >= ws]
            rec = fpr.reading(p, served_digest=fp.fingerprint_text(text).digest,
                              window_dates=win, consumed_dates=upto).record
        secs.append(time.perf_counter() - t0)
        states[rec["state"]] += 1
        reasons[(rec.get("reason") or "")[:70]] += 1
        total.update(rec.get("counts") or {})
        per.append({"strategy_id": r.get("strategy_id"), "instrument": r.get("instrument"),
                    "window_start": ws, "window_end": we, "state": rec["state"],
                    "counts": rec.get("counts"), "bars_differing": rec.get("bars_differing"),
                    "seconds": round(secs[-1], 4)})
    s = sorted(secs) or [0.0]
    out = {"rows": len(per), "lag_days": fpr.LAG_DAYS, "states": dict(states),
           "bars": dict(total), "reasons": dict(reasons.most_common(8)),
           "seconds": {"median": round(statistics.median(s), 4),
                       "p95": round(s[int(0.95 * (len(s) - 1))], 4), "max": round(s[-1], 4),
                       "total": round(sum(s), 2)},
           "per_row": per}
    print(json.dumps({k: v for k, v in out.items() if k != "per_row"}, indent=1))
    if a.json:
        from adaptive_apex.governance.gate_report import write_record
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        write_record(json.dumps(out, indent=1) + "\n", a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
