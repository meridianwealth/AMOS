"""CL-1269 (F62, session A7, 2026-12-10): re-measure the creation pilots'
holdout-boundary verdicts since the 2026-12-08 adoption, and route the
UNVERIFIED ones against the reservation store.

Read-only. Usage (paths as argv, never inline):

    py -3.14 research/measure_cl1269_boundary.py POOL RESERVATIONS [--since 2026-12-08]

Prints one JSON line per pilot, then a summary JSON line.
"""
import argparse
import json
import re
import sys
from collections import Counter

MIS = re.compile(r"caller says the holdout starts at bar (\d+); the reservation of "
                 r"([0-9: -]+) says bar (\d+) of (\d+)")


def reservations(path):
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            out.setdefault((r.get("instrument"), r.get("bar_size")), []).append(r)
    return out


JUDGED = re.compile(r"background sweep: (S-BG-\d+) \(")
DATA_END = re.compile(r"\((\d+) bars (\d{4}-\d{2}-\d{2})\.\.(\d{4}-\d{2}-\d{2})")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pool")
    ap.add_argument("reservations")
    ap.add_argument("--since", default="2026-12-08")
    a = ap.parse_args(argv)
    res = reservations(a.reservations)
    seen = {}
    # the judge's holdout reads, per (instrument, bar): a held-out batch row
    # names its strategy; the strategy's own rows name the instrument and bar
    key_of = {}
    judged = {}                                   # strategy_id -> [(date, n_bars, data_end)]
    with open(a.pool, encoding="utf-8") as fh:
        for line in fh:
            if '"held-out batch"' in line and '"RESOLVED"' in line:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                m = JUDGED.search(row.get("basis") or "")
                d = DATA_END.search(row.get("basis") or "")
                if m:
                    judged.setdefault(m[1], []).append(
                        (row["date"], int(d[1]) if d else None, d[3] if d else None))
            elif '"strategy_id": "S-BG-' in line and '"instrument_bar_size": "' in line:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if row.get("strategy_id") and row.get("instrument_bar_size"):
                    key_of.setdefault(row["strategy_id"], row["instrument_bar_size"])
    reads = {}                                    # "INST BAR" -> sorted [(date, n, end, sid)]
    for sid, rs in judged.items():
        k = key_of.get(sid)
        if k:
            for date, n, end in rs:
                reads.setdefault(k, []).append((date, n, end, sid))
    for v in reads.values():
        v.sort()
    with open(a.pool, encoding="utf-8") as fh:
        for line in fh:
            if '"pilot adjustment"' not in line or '"RESOLVED"' not in line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("event") != "RESOLVED" or str(row.get("date", "")) < a.since:
                continue
            seen.setdefault(row["trial_id"], row)     # first resolution per pilot
    states = Counter()
    gaps, unv, leak = [], Counter(), Counter()
    for tid, row in sorted(seen.items(), key=lambda kv: kv[1]["date"]):
        s = row.get("result_summary") or ""
        inst, _, bar = (row.get("instrument_bar_size") or "").rpartition(" ")
        rec = {"trial_id": tid, "date": row["date"], "instrument": inst, "bar": bar}
        if "boundary MISMATCH" in s:
            m = MIS.search(s)
            rec["state"] = "MISMATCH"
            if m:
                x, on, y, tot = int(m[1]), m[2], int(m[3]), int(m[4])
                rec.update(caller=x, reserved=y, reserved_total=tot, reserved_on=on,
                           over=x - y, implied_total_now=round(x / 0.75))
                gaps.append(x - y)
                # judge holdout reads on this key after the reservation and
                # before this pilot: those bars [y, x) were READ as holdout
                prior = [r for r in reads.get(row.get("instrument_bar_size"), [])
                         if on <= r[0] < row["date"]]
                rec["judge_reads_between"] = len(prior)
                rec["leak"] = "read-then-trained" if prior else "never-read"
                leak[rec["leak"]] += 1
        elif "boundary VERIFIED" in s or "matches the reservation" in s:
            rec["state"] = "VERIFIED"
        elif "UNVERIFIED" in s:
            rec["state"] = "UNVERIFIED"
            rows = res.get((inst, bar), [])
            before = [r for r in rows if r["reserved_on"] <= row["date"]]
            rec["reservations_now"] = len(rows)
            rec["reserved_before_pilot"] = len(before)
            rec["first_reserved_on"] = min((r["reserved_on"] for r in rows), default=None)
            why = ("none ever" if not rows else
                   "written before the pilot" if before else "written AFTER the pilot")
            rec["why"] = why
            unv[why] += 1
        else:
            rec["state"] = "NO-VERDICT"
        states[rec["state"]] += 1
        print(json.dumps(rec, sort_keys=True))
    gaps.sort()
    print(json.dumps({"summary": True, "since": a.since, "pilots": len(seen),
                      "states": dict(states), "unverified_why": dict(unv),
                      "mismatch_leak": dict(leak),
                      "judge_reads_keys": len(reads),
                      "judge_reads_total": sum(len(v) for v in reads.values()),
                      "mismatch_over_min": gaps[0] if gaps else None,
                      "mismatch_over_median": gaps[len(gaps) // 2] if gaps else None,
                      "mismatch_over_max": gaps[-1] if gaps else None,
                      "mismatch_all_caller_later": all(g > 0 for g in gaps)},
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
