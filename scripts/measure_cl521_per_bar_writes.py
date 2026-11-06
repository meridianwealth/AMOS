"""What R-CL521-1's per-bar writes would cost, measured BEFORE building them, on
the tester's own stores. Read-only; it writes only `--out`.

    py -3.14 scripts/measure_cl521_per_bar_writes.py --out <file>

prod-8a's warning (F132): F16's period word reads T1's per-cycle rows (CL-545), so
dropping zero-step rows can hide a STALE. So this does not argue from the readers'
source. It REPLAYS: the recorded rows go through a change-only filter, and the
shipped readers run on both the whole record and the filtered one.

THE FILTER is the shipped one, `adaptive_apex/testing/per_bar_writes.py`: per
strategy and shape, the row is written unless `repeats_last` says it adds nothing
to the last row kept. The first row per strategy is always kept.

WHAT MUST HOLD, fixed before the first run: every reader below returns the same
answer on both, except `cycle_words` (it counts cycles, and is the thing dropped).
A difference is listed, by strategy and reader, and is the finding: it is what the
build has to carry, not something to explain away.
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime.durable_replace import read_shared_text  # noqa: E402
from adaptive_apex.testing import forward_exposure as fe  # noqa: E402
from adaptive_apex.testing import pending_carry as pc  # noqa: E402
from adaptive_apex.testing import per_bar_writes as pbw  # noqa: E402
from adaptive_apex.testing.g3_resolution import paper_daily_returns  # noqa: E402



def _rows(rel):
    out = []
    for line in read_shared_text(REPO / rel).splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def change_only(rows, shape):
    """(kept, per-field count of what the kept rows differed on)."""
    last, kept = {}, []
    moved = collections.Counter()
    for r in rows:
        key = r.get("strategy_id")
        prev = last.get(key)
        if not pbw.repeats_last(prev, r, shape):
            if prev is not None:
                for f in set(r) | set(prev):
                    if f not in pbw.IGNORED[shape] and r.get(f) != prev.get(f):
                        moved[f] += 1
            kept.append(r)
            last[key] = r
    return kept, moved


def _opp(rows):
    """`one_per_period` with the one field the filter drops by design removed."""
    out = []
    for r in fe.one_per_period(rows):
        e = r.get("exposure")
        if isinstance(e, dict):
            r = {**r, "exposure": {k: v for k, v in e.items() if k != "cycle_words"}}
        out.append(r)
    return out


def monitors(state, state2, periods, periods2, buckets2):
    """prod-8a's list (F132): the health monitors that read a row count, a write's
    spacing or a row-weighted share. What each would read once rows stop repeating,
    from the live baselines, read-only. A false alarm is reported, not designed away:
    R3 forbids changing a check in the act of a build."""
    from adaptive_apex.health.checkers.productive import judge
    health = REPO / "data" / "health"
    charts = json.loads((health / "productive_baselines.json").read_text(encoding="utf-8"))
    alive = json.loads((health / "alive_baselines.json").read_text(encoding="utf-8"))
    out = {}
    # by the row's own data day, `exposure.as_of`: a row's `period_end` is its last
    # BAR, so counting by that puts a no-bar day's row on an older date
    on = lambda r: str((r.get("exposure") or {}).get("as_of"))[:10]
    days = sorted({on(r) for r in periods2 if (r.get("exposure") or {}).get("as_of")})[-15:-1]
    per_day = [sum(1 for r in periods2 if on(r) == d) for d in days]
    per_day_b = sum(1 for r in buckets2 if str(r.get("as_of"))[:10] in days) / max(len(days), 1)
    rate = statistics.median(per_day) + per_day_b if per_day else None
    # the increment's own chart: `<station>_per_day` (`monitors.py`), never the level
    key = "c37.telemetry_rows_per_day"
    base = charts.get(key) or []
    out["telemetry_rows"] = {
        "station": key, "same_chart_on": ["c38", "c40", "c42"], "baseline_last_10": base[-10:],
        "filtered_rows_a_day_median_14d": rate, "days_read": days[:1] + days[-1:],
        "today_as_written": str(judge(base[:-1], base[-1]))[:300] if base else None,
        "judged_filtered": str(judge(base, rate))[:300] if base and rate is not None else None}
    for stage in ("c35.t1_state.jsonl", "c37.telemetry.jsonl", "c38.telemetry.jsonl"):
        xs = alive.get(stage) or []
        mrs = [abs(y - x) for x, y in zip(xs, xs[1:])]
        out[stage] = {"spacings": len(xs), "last_10": [round(x, 3) for x in xs[-10:]],
                      "deadline_days": round(statistics.fmean(xs) + 2.66 * statistics.fmean(mrs), 3) if mrs else None}
    share = lambda rows: sum(1 for x in rows if x.get("held")) / len(rows) if rows else None
    tail = len(state) * 7 // 10
    kept = pbw.repeats_last
    last, after = {}, []
    for r in state[tail:]:
        k = r.get("strategy_id")
        if not kept(last.get(k), r, "state"):
            after.append(r)
            last[k] = r
    out["t1_held_share"] = {"whole_record": share(state),
                            "as_if_switched_at_70pct_of_the_rows": share(state[:tail] + after),
                            "rows_after_the_switch": [len(state) - tail, len(after)]}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    state = _rows("data/tester/t1_state.jsonl")
    tel = _rows("data/tester/telemetry.jsonl")
    periods = [r for r in tel if r.get("shape") == "period"]
    buckets = [r for r in tel if r.get("shape") == "bucket_fields"]
    other = [r for r in tel if r.get("shape") not in ("period", "bucket_fields")]
    state2, m_s = change_only(state, "state")
    periods2, m_p = change_only(periods, "period")
    buckets2, m_b = change_only(buckets, "bucket_fields")
    tel2 = periods2 + buckets2 + other

    sids = sorted({r.get("strategy_id") for r in periods})
    legs = sorted({r.get("strategy_id") for r in state})
    diffs = collections.defaultdict(list)
    a, b = _opp(periods), _opp(periods2)
    ka = {(r["strategy_id"], str(r.get("period_end"))): r for r in a}
    kb = {(r["strategy_id"], str(r.get("period_end"))): r for r in b}
    for k in sorted(set(ka) | set(kb)):
        if ka.get(k) != kb.get(k):
            ra, rb = ka.get(k) or {}, kb.get(k) or {}
            fields = sorted(f for f in set(ra) | set(rb)
                            if f != "release" and ra.get(f) != rb.get(f))
            if fields:
                diffs["one_per_period"].append([*k, fields])
    for sid in sids:
        if fe.latest_exposure(tel, sid) != fe.latest_exposure(tel2, sid):
            diffs["latest_exposure"].append(sid)
    for sid in legs:
        if fe.bar_path(state, sid) != fe.bar_path(state2, sid):
            diffs["bar_path"].append(sid)
        if fe.leg_bar_points(state, sid) != fe.leg_bar_points(state2, sid):
            diffs["leg_bar_points"].append(sid)
        if paper_daily_returns(state, sid) != paper_daily_returns(state2, sid):
            diffs["paper_daily_returns"].append(sid)
    ca, cb = pc.carry_events(state), pc.carry_events(state2)
    if ca != cb:
        diffs["carry_events"].append([len(ca), len(cb)])
    book = lambda rows: {r.get("strategy_id"): pbw._core(r, "state") for r in rows}
    if book(state) != book(state2):
        diffs["last_row_per_strategy"].append("differs")

    size = lambda rows: sum(len(json.dumps(r)) for r in rows)
    res = {"rows": {"state": [len(state), len(state2)],
                    "period": [len(periods), len(periods2)],
                    "bucket_fields": [len(buckets), len(buckets2)]},
           "bytes": {"state": [size(state), size(state2)],
                     "telemetry": [size(tel), size(tel2)]},
           "what_kept_rows_moved": {"state": m_s.most_common(), "period": m_p.most_common(),
                                    "bucket_fields": m_b.most_common()},
           "strategies": len(sids), "legs": len(legs),
           "monitors": monitors(state, state2, periods, periods2, buckets2),
           "reader_differences": {k: {"count": len(v), "first": v[:12]} for k, v in diffs.items()}}
    text = json.dumps(res, indent=1, default=str)
    from adaptive_apex.governance.gate_report import write_record
    write_record(text.rstrip(chr(10)) + chr(10), Path(args.out))
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
