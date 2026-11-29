"""CL-972 measurement (F199, session A1, 2026-11-29): for each recorded point-in-time replay, how
much of its window can be read AS FIRST PUBLISHED from what the estate keeps.

Read-only. LF01.10's own text defines strict as-of: *"prices as first published, corporate
actions applied only from their effective date"*. A window bar's first print is recoverable from
our stores only when the vintage ledger (`data/cache/vintages/<stem>.jsonl`, one row per publish
since about 2026-10-14) saw the bar ARRIVE and no later publish restated its year, or a restating
publish KEPT the replaced year (`series.kept_blocks`, R-F14L-1, not yet in the running release).

Per bar, by the ledger rows of the cache file the replay's instrument is served from:

  PRE_LEDGER     the bar was already in the file at the ledger's first row: when it was first
                 published, and as what, was never recorded
  FIRST_PRINT    the bar arrived after the ledger began and no later row restated its year
                 (CORRECTED / BACK_ADJUSTED naming the year, or any RESPANNED): today's value
                 is the value first published
  RESTATED_KEPT  restated, and every restating row kept the replaced year: rebuildable
  RESTATED_LOST  restated with nothing kept
  NO_LEDGER      no ledger or no cache file found for the instrument

The year is the ledger's grain, so a year marked restated may hold bars that did not move: the
classification errs toward RESTATED, never toward FIRST_PRINT.

    py -3.14 research/measure_cl972_first_print_coverage.py --live-root ROOT [--json OUT]
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

RESTATING = ("CORRECTED", "BACK_ADJUSTED", "RESPANNED")


def _rows(p: Path):
    out = []
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def _stem(symbol: str) -> str:
    return symbol.replace("/", "-").replace(".", "_")


def _cache_file(cache: Path, inst: str, start: str):
    """(csv path, ledger path) of the file the window was served from: daily for a dated
    window, else the intraday file whose bars include the window's first stamp."""
    s = _stem(inst)
    if len(start) == 10:
        cands = [f"{s}_daily.csv"]
    else:
        cands = [f"{s}_{iv}.csv" for iv in ("1h", "15m", "5m", "1m")]
    for name in cands:
        p = cache / name
        if not p.exists():
            continue
        if len(start) == 10:
            return p
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                if line.startswith(start):
                    return p
    return None


def _arrival(d: str, ledger):
    """(row index, observed date) of the first ledger row whose span holds date `d`."""
    for i, r in enumerate(ledger):
        if str(r.get("first") or "")[:10] <= d <= str(r.get("last") or "")[:10]:
            return i, str(r.get("observed_at") or r.get("fetched_on") or "")[:10]
    return None, None


def classify(dates, ledger, lag_days=None) -> collections.Counter:
    """`lag_days` (run 2, 2026-11-29, a correction of run 1 found by reading its two "complete"
    rows, VIPS.US windows from 2023): a bar is a candidate first print only if the ledger FIRST
    saw it within `lag_days` calendar days of its own date. Run 1 counted any bar that reached
    the ledger after its first row, so a backfilled file's old bars read FIRST_PRINT although we
    saw them years after they were published. Such a bar is SEEN_LATE. None keeps run 1's rule."""
    import datetime as _d
    c = collections.Counter()
    if not ledger:
        c["NO_LEDGER"] += len(dates)
        return c
    first_last = str(ledger[0].get("last") or "")
    if lag_days is not None:
        for d in dates:
            dd = d[:10]
            i, seen = _arrival(dd, ledger)
            if i is None or not seen:
                c["SEEN_LATE"] += 1
                continue
            lag = (_d.date.fromisoformat(seen) - _d.date.fromisoformat(dd)).days
            if lag > lag_days:
                c["PRE_LEDGER" if i == 0 else "SEEN_LATE"] += 1
                continue
            y = dd[:4]
            hit = lost = False
            for r in ledger[i + 1:]:
                ch = r.get("change") or {}
                if ch.get("kind") not in RESTATING:
                    continue
                if ch.get("kind") == "RESPANNED" or y in (ch.get("changed_years") or []):
                    hit = True
                    if y not in set((r.get("kept") or {}).get("years") or []):
                        lost = True
                        c["LOST_BY_" + ch.get("kind")] += 1
                        break
            c["RESTATED_LOST" if lost else ("RESTATED_KEPT" if hit else "FIRST_PRINT")] += 1
        return c
    # each year's restating rows, in order, with whether they kept the year
    restated = collections.defaultdict(list)
    for r in ledger[1:]:
        ch = r.get("change") or {}
        kind = ch.get("kind")
        if kind not in RESTATING:
            continue
        kept_years = set((r.get("kept") or {}).get("years") or [])
        years = None if kind == "RESPANNED" else set(ch.get("changed_years") or [])
        restated["*" if years is None else "y"].append((str(r.get("observed_at") or ""), years, kept_years))
    for d in dates:
        dd = d[:10]
        if dd <= first_last[:10]:
            c["PRE_LEDGER"] += 1
            continue
        y = dd[:4]
        hits = [(years, kept) for lst in restated.values() for (_, years, kept) in lst
                if years is None or y in years]
        if not hits:
            c["FIRST_PRINT"] += 1
        elif all(y in kept for _, kept in hits):
            c["RESTATED_KEPT"] += 1
        else:
            c["RESTATED_LOST"] += 1
    return c


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", required=True)
    ap.add_argument("--json")
    ap.add_argument("--lag-days", type=int, default=None,
                    help="run 2: a first print must be first seen within this many days of its date")
    a = ap.parse_args(argv)
    root = Path(a.live_root)
    cache = root / "data" / "cache"
    rows = _rows(root / "data" / "trials" / "pit_replays.jsonl")
    per, total = [], collections.Counter()
    for r in rows:
        inst, ws, we = r["instrument"], str(r["window_start"]), str(r["window_end"])
        p = _cache_file(cache, inst, ws)
        if p is None:
            c = collections.Counter({"NO_LEDGER": int(r.get("window_bars") or 0)})
        else:
            with p.open(encoding="utf-8") as fh:
                next(fh, None)
                dates = [ln.split(",", 1)[0] for ln in fh if ln[:len(ws)] >= ws and ln[:len(we)] <= we]
            c = classify(dates, _rows(cache / "vintages" / (p.stem + ".jsonl")), a.lag_days)
        n = sum(v for k, v in c.items() if not k.startswith("LOST_BY_")) or 1
        per.append({"strategy_id": r["strategy_id"], "instrument": inst, "window_start": ws,
                    "window_end": we, "replay_on": r.get("replay_on"), "counts": dict(c),
                    "first_print_share": round(c["FIRST_PRINT"] / n, 4),
                    "complete": c["FIRST_PRINT"] + c["RESTATED_KEPT"] == n})
        total.update(c)
    nb = sum(v for k, v in total.items() if not k.startswith("LOST_BY_")) or 1
    out = {"rows": len(per), "lag_days": a.lag_days, "bars": dict(total),
           "share": {k: round(v / nb, 4) for k, v in total.items() if not k.startswith("LOST_BY_")},
           "rows_complete": sum(1 for p in per if p["complete"]),
           "rows_any_first_print": sum(1 for p in per if p["counts"].get("FIRST_PRINT")),
           "per_row": per}
    print(json.dumps({k: v for k, v in out.items() if k != "per_row"}, indent=1))
    if a.json:
        from adaptive_apex.governance.gate_report import write_record
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        write_record(json.dumps(out, indent=1) + "\n", a.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
