"""F62 / CL-1269, addendum 1717 question 1: is the current split reliable?

Read-only replay, session A3, 2026-12-11. For EVERY row of
`data/trials/holdout_reservations.jsonl` it rebuilds TODAY's `dated` date
list exactly as `scripts/loop_background.py` `prepare_instrument` +
`run_cell_pipeline` would (cache CSV -> 4h/8h clock cut from 1h ->
`trusted_series.trusted_reading` -> TRUNCATE -> WARMUP 252 -> `d in
filtered_labels(...)`), then asks:

  BAR   does today's dated[boundary_index] carry the reservation's boundary_date?
  END   does today's dated[total_bars - 1] carry the reservation's series_end?
        (BAR and END together are A7's O3' confirmation.)
  LEN   daily only: do today's bars dated <= series_end number total_bars?
        (intraday: the excess over total_bars, bounded by one day's bars)
  SHIFT daily: index today of boundary_date minus boundary_index.
  SPAN  intraday: how many bars share boundary_date today (a date-only
        confirmation cannot tell them apart).
  DUP   repeated stamps (CL-1393) before / at-or-after the boundary.
  VINT  from the source file's vintage ledger (F29), every publish observed
        AFTER reserved_on: kinds, and whether a restating publish changed a
        year wholly before the boundary year (development), a holdout year,
        or the head (first bar moved: RESPANNED or old_first != new_first).
        Year-level: a ledger names changed YEARS, not bars.
  SETTLE holdout bars dated within 2 calendar days of series_end at the
        reservation (the provisional tail, CL-1200's lags: crypto p90 24 h,
        US 23 h, fx 4 h), as a share of the holdout.

Writes nothing but its own output (argv[2]). No clock is read.

Usage: py -3.14 research/R-CL1269-gate/measure_split_reliability.py <live repo root> <out.jsonl>
"""
from __future__ import annotations

import ast
import collections
import csv
import datetime as dt
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))

WARMUP = 252  # scripts/run_specifications.py WARMUP


def _truncate(root):
    src = (HERE.parents[2] / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "TRUNCATE":
            return ast.literal_eval(node.value)
    raise SystemExit("TRUNCATE not found")


def _read_csv(p):
    out = []
    with open(p, encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh)
        next(rd, None)
        for r in rd:
            if len(r) < 2 or not r[1]:
                continue
            try:
                out.append((r[0], float(r[1])))
            except ValueError:
                continue
    return out


def _vintages(cache, csv_name):
    p = cache / "vintages" / (pathlib.Path(csv_name).stem + ".jsonl")
    rows = []
    if not p.exists():
        return None
    for line in open(p, encoding="utf-8"):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def main(root, out):
    root = pathlib.Path(root)
    import os
    os.environ.setdefault("AMOS_REPO_ROOT", str(root))
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.series import trusted_series as tsx
    from adaptive_apex.series import clock_bars as cb
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    cache = root / "data" / "cache"
    md.CACHE = cache
    trunc = _truncate(root)
    res = [json.loads(l) for l in open(root / "data/trials/holdout_reservations.jsonl", encoding="utf-8") if l.strip()]
    keys = collections.Counter((r["instrument"], r["bar_size"]) for r in res)
    memo = {}
    with open(out, "w", encoding="utf-8") as fo:
        for r in res:
            sym, iv = r["instrument"], r["bar_size"]
            row = {k: r[k] for k in ("instrument", "bar_size", "series_end", "total_bars",
                                     "boundary_index", "boundary_date", "reserved_on")}
            row["rows_for_key"] = keys[(sym, iv)]
            try:
                if (sym, iv) not in memo:
                    p = md.cache_path(sym, iv)
                    if not p.exists():
                        memo[(sym, iv)] = ("NO_FILE", None, p.name)
                    else:
                        s = _read_csv(p)
                        if iv in ("4h", "8h"):
                            s = cb.cut_for(sym, s, span_minutes=60 * int(iv[0]), step_minutes=60)
                        tr = tsx.trusted_reading(s, sym, iv, cache_dir=cache)
                        s = list(tr.kept)
                        if sym in trunc:
                            s = [(d, v) for d, v in s if d >= trunc[sym]]
                        lab = filtered_labels([{"ts": d, "close": v} for d, v in s])
                        dated = [d for d, _ in s[WARMUP:] if d in lab]
                        memo[(sym, iv)] = ("OK", dated, p.name, tr.state)
                m = memo[(sym, iv)]
                if m[0] != "OK":
                    row["state"] = m[0]
                    fo.write(json.dumps(row) + "\n")
                    continue
                dated, fname = m[1], m[2]
                row["trusted_state"] = m[3]
                dp = [d[:10] for d in dated]
                bi, tot, bd, se = r["boundary_index"], r["total_bars"], r["boundary_date"], r["series_end"]
                row["today_len"] = len(dated)
                row["BAR"] = bi < len(dp) and dp[bi] == bd
                row["END"] = tot - 1 < len(dp) and dp[tot - 1] == se
                idx_bd = [i for i, d in enumerate(dp) if d == bd]
                row["SPAN"] = len(idx_bd)
                row["bd_first_index_today"] = idx_bd[0] if idx_bd else None
                then_len = sum(1 for d in dp if d <= se)
                row["then_len"] = then_len
                row["LEN_excess"] = then_len - tot
                if iv == "1d":
                    row["SHIFT"] = (idx_bd[0] - bi) if idx_bd else None
                    row["EXACT"] = row["BAR"] and then_len == tot
                else:
                    row["in_span"] = bool(idx_bd) and idx_bd[0] <= bi <= idx_bd[-1]
                c = collections.Counter(dated)
                reps = {d for d, n in c.items() if n > 1}
                row["DUP_dev"] = sum(1 for i, d in enumerate(dated[:bi]) if d in reps)
                row["DUP_hold"] = sum(1 for d in dated[bi:tot] if d in reps)
                # settle tail at the reservation
                se_d = dt.date.fromisoformat(se)
                lim = (se_d - dt.timedelta(days=2)).isoformat()
                tail = sum(1 for d in dp[bi:tot] if d > lim)
                row["SETTLE_bars"] = tail
                row["SETTLE_share"] = round(tail / max(1, tot - bi), 6)
                # vintages after the reservation
                src = fname if iv not in ("4h", "8h") else fname
                vs = _vintages(cache, src)
                if vs is None:
                    row["VINT"] = "NO_LEDGER"
                else:
                    ro = r["reserved_on"].replace(" ", "T")
                    after = [v for v in vs if (v.get("observed_at") or "") > ro]
                    by = collections.Counter((v.get("change") or {}).get("kind") for v in after)
                    by_year = int(bd[:4])
                    dev_hit = hold_hit = head_hit = 0
                    for v in after:
                        ch = v.get("change") or {}
                        if ch.get("kind") in ("CORRECTED", "BACK_ADJUSTED", "RESPANNED"):
                            yrs = [int(y) for y in ch.get("changed_years") or [] if str(y).isdigit()]
                            if any(y < by_year for y in yrs):
                                dev_hit += 1
                            if any(by_year <= y <= int(se[:4]) for y in yrs):
                                hold_hit += 1
                        if ch.get("kind") == "RESPANNED" or (ch.get("old_first") and ch.get("new_first")
                                                             and ch["old_first"] != ch["new_first"]):
                            head_hit += 1
                    first_led = vs[0].get("observed_at") if vs else None
                    row["VINT"] = {"ledger_from": first_led, "after": len(after), "kinds": dict(by),
                                   "dev_restated": dev_hit, "hold_restated": hold_hit, "head_moved": head_hit}
                row["state"] = "OK"
            except Exception as exc:  # noqa: BLE001 - a measurement records, never stops
                row["state"] = f"ERROR {type(exc).__name__}: {str(exc)[:160]}"
            fo.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
