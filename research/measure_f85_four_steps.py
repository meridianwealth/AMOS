r"""Step 1 measurement for R-CL286-3 and R-CL797-1 (F85, session A14, 2026-12-02).

    py -3.14 research/measure_f85_four_steps.py --live <live tree root> --json <artifact>

Reads, never writes, the live stores:
  * `<live>/data/health/ibkr_quote_spreads.jsonl`: every sample's raw field 6509 string, by asset
    class (US equity, other equity, FX), and every two-sided US equity sample's spread with its
    stamp, placed in a US session phase twice: at the stamp, and at the stamp less the vendor's
    stated delay (15 min, the estate's `QUOTE_GRADE_DELAY_MINUTES`; IBKR states 15-20).
  * `<live>/data/forward/ibkr_session.jsonl`: AUTHENTICATED spans that overlap a US regular session.
And runs `apex_harness.run_scenario("E2-3")` on this tree for the verdict as it stands.

Phases (chosen a priori, the scenario's own words "open and close" against "mid-session"): OPEN is
the first 30 minutes of the 09:30-16:00 New York session, CLOSE the last 30, MID the rest. US/Eastern
is UTC-4 before 2026-11-01 and UTC-5 from it (the US DST rule), carried as a literal so no tz database
is read.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

DELAY_MIN = 15
DST_END = dt.date(2026, 11, 1)


def et_offset(d: dt.date) -> int:
    return -5 if d >= DST_END else -4


def phase(ts_utc: dt.datetime) -> str:
    et = ts_utc + dt.timedelta(hours=et_offset(ts_utc.date()))
    m = et.hour * 60 + et.minute
    if m < 9 * 60 + 30 or m >= 16 * 60:
        return "OUTSIDE"
    if m < 10 * 60:
        return "OPEN"
    if m >= 15 * 60 + 30:
        return "CLOSE"
    return "MID"


def klass(sym: str) -> str:
    if sym.endswith(".US"):
        return "US_EQUITY"
    if "FOREX" in sym or sym in ("CHFZAR",):
        return "FX"
    return "OTHER_EQUITY"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    live = Path(a.live)
    out: dict = {}

    letters = defaultdict(Counter)
    us_samples = []
    for line in (live / "data/health/ibkr_quote_spreads.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        k = klass(r["symbol"])
        for s in r.get("series") or []:
            raw = (s.get("raw") or {}).get("6509")
            letters[k][raw if raw is not None else "<absent>"] += 1
            if k == "US_EQUITY" and s.get("two_sided") and s.get("spread_bps") is not None:
                ts = dt.datetime.strptime(s["stamp"], "%Y-%m-%d %H:%M:%S")
                us_samples.append({"symbol": r["symbol"], "stamp": s["stamp"],
                                   "spread_bps": round(s["spread_bps"], 3),
                                   "phase_at_stamp": phase(ts),
                                   "phase_less_delay": phase(ts - dt.timedelta(minutes=DELAY_MIN))})
    out["letters_6509"] = {k: dict(v) for k, v in letters.items()}
    out["us_two_sided"] = len(us_samples)
    by = defaultdict(list)
    for s in us_samples:
        by[(s["symbol"], s["stamp"][:10], s["phase_less_delay"])].append(s["spread_bps"])
    out["us_by_symbol_day_phase"] = {
        "|".join(k): {"n": len(v), "median_bps": round(statistics.median(v), 3),
                      "min_bps": min(v), "max_bps": max(v)} for k, v in sorted(by.items())}
    out["us_phase_shift_by_delay"] = sum(1 for s in us_samples
                                         if s["phase_at_stamp"] != s["phase_less_delay"])
    out["us_stamps_first_last"] = (min((s["stamp"] for s in us_samples), default=None),
                                   max((s["stamp"] for s in us_samples), default=None))

    spans, cur = [], None
    for line in (live / "data/forward/ibkr_session.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        st = r.get("state")
        t = r.get("observed_at")
        if st == "AUTHENTICATED":
            cur = cur or [t, t]
            cur[1] = t
        elif cur:
            spans.append(cur)
            cur = None
    if cur:
        spans.append(cur)
    out["authenticated_spans"] = spans

    try:
        from adaptive_apex.scenarios import apex_harness as H
        o = H.run_scenario("E2-3")
        out["e2_3"] = {"passed": o.passed, "failure_class": o.failure_class,
                       "oracle": str(o.oracle)[:400], "mechanism": o.mechanism[:200],
                       "instruments": list(o.record.affected_instruments)}
    except Exception as e:  # recorded, never hidden
        out["e2_3"] = {"error": f"{type(e).__name__}: {e}"[:400]}

    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(out, indent=1, sort_keys=True, default=str), a.json)
    print(json.dumps(out, indent=1, default=str)[:6000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
