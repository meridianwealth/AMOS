"""CL-243 — the split window, measured on the REAL cache.

Every cached 1h and 15m `.US` series that has vendor split records: each
record that falls inside the series is read as of each of its first
`DAYS` trading days at or after it, the series truncated to that day and the
vendor's adjusted daily witness truncated `--lag` trading days EARLIER (the
daily cache lags the intraday one: TELWY.US on 2026-10-14 held 1h bars to
10-13 and daily closes to 10-09). For each reading it records the verdict,
which reading decided, and the bar; the summary counts, over the records the
FULL series applies:

  applied   record-days the split is applied (at the full series' bar)
  held      record-days the record is PENDING and the series served cut
  RAW_JUMP  record-days the series is served with the raw split jump in it

and, over every record, the CORRUPTIONS: an application at a bar other than
the full series', an application of a record the full series does not
apply, or a raw split read ALREADY_ADJUSTED. `held_days_on_records_never_
applied` is the price of the hold on records that never apply.

`--module PATH` measures another copy of `series/split_adjust.py` on the
same inputs (HEAD's, read with `git show` into a scratch file), which is how
the before-and-after in `research/R-CL243-split-witness-window.md` was made.

Reads the cache only, through the one locked reader; writes nothing but the
`--out` record, through the record guard. Deterministic: no clock, no
randomness; the order is the sorted cache listing.

Usage: py -3.14 scripts/measure_cl243_split_window.py [--lag N] [--module PATH] [--out FILE]
"""

from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import math
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.data_vendors import market_data as md      # noqa: E402
from adaptive_apex.data_vendors import split_records as sr     # noqa: E402

#: Trading days read per record. R1 - chosen a priori: the primary witness
#: reads from the fifth witnessed session (`WITNESS_GAP` + 3), so twelve
#: covers its window and the longest lag measured, twice over.
DAYS = 12


def _module(path):
    if path is None:
        from adaptive_apex.series import split_adjust
        return split_adjust
    spec = importlib.util.spec_from_file_location("split_adjust_measured", path)
    m = importlib.util.module_from_spec(spec)
    sys.modules["split_adjust_measured"] = m
    spec.loader.exec_module(m)
    return m


def _raw(path):
    return md._read_cached(path, lambda rows: [
        (r["date"], float(r["value"])) for r in rows if r.get("value")])


def measure(sa, lag: int = 0, days: int = DAYS) -> list:
    rows = []
    for p in sorted(md.CACHE.glob("*_US_*.csv")):
        iv = p.stem.rsplit("_", 1)[-1]
        if iv not in ("1h", "15m"):
            continue
        sym = p.stem[: -len(iv) - 1].rsplit("_", 1)[0] + ".US"
        _state, recs = sr.records_for(sym)
        if not recs:
            continue
        s = _raw(p)
        if not s:
            continue
        wit = sr.adjusted_daily_witness(sym, s) or {}
        sdays = sorted({d[:10] for d, _ in s})
        recs = sorted(recs, key=lambda r: r.effective_date)
        full = sa.adjust(sym, s, recs, witness=wit)
        for k, rec in enumerate(recs):
            fr = full.readings[k]
            if fr.verdict == sa.OUTSIDE:
                continue
            after = [d for d in sdays if d >= rec.effective_date]
            prior = [d for d in sdays if d < rec.effective_date]
            if not after or not prior:
                continue
            seq = []
            for n in range(1, min(days, len(after)) + 1):
                asof = after[n - 1]
                wend = after[n - 1 - lag] if n - 1 - lag >= 0 else prior[-1]
                a = sa.adjust(sym, [(d, v) for d, v in s if d[:10] <= asof], recs,
                              witness={d: v for d, v in wit.items() if d <= wend})
                r = a.readings[k]
                seq.append([n, r.verdict, r.by, r.bar])
            rows.append({"symbol": sym, "interval": iv, "date": rec.effective_date,
                         "ratio": round(1 / rec.factor, 6),
                         "log_factor": round(math.log(rec.factor), 4),
                         "final": fr.verdict, "final_by": fr.by,
                         "final_bar": fr.bar, "seq": seq})
    return rows


def summarise(rows: list) -> dict:
    final = collections.Counter(r["final"] for r in rows)
    served = collections.Counter()
    window = collections.Counter()
    held_cost = 0
    bad = []
    for r in rows:
        key = (r["symbol"], r["interval"], r["date"])
        if r["final"] == "APPLIED":
            first = next((x[0] for x in r["seq"] if x[1] == "APPLIED"), None)
            window[str(first - 1) if first else "never"] += 1
            for n, v, _by, bar in r["seq"]:
                served["applied" if v == "APPLIED" else
                       "held" if v == "PENDING" else "RAW_JUMP"] += 1
                if v == "APPLIED" and bar != r["final_bar"]:
                    bad.append([*key, n, "applied at another bar"])
                if v == "ALREADY_ADJUSTED":
                    bad.append([*key, n, "raw split read ALREADY_ADJUSTED"])
        else:
            for n, v, _by, _bar in r["seq"]:
                if v == "APPLIED":
                    bad.append([*key, n, f"applied, full series reads {r['final']}"])
                elif v == "PENDING":
                    held_cost += 1
    return {"readings": len(rows), "final": dict(sorted(final.items())),
            "final_applied_record_days": dict(sorted(served.items())),
            "days_before_applied": dict(sorted(window.items(), key=lambda kv: (len(kv[0]), kv[0]))),
            "held_days_on_records_never_applied": held_cost,
            "corruptions": bad}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lag", type=int, default=0)
    ap.add_argument("--module", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = measure(_module(a.module), lag=a.lag)
    summary = summarise(rows)
    print(json.dumps(summary, indent=1))
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"lag": a.lag, "module": a.module or "shipped",
                                 "summary": summary, "rows": rows}, indent=0),
                     a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
