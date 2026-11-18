"""The DATA ACTS the data-gap open items name — run, recorded, and measured.

F70 `DATA-GAP-OPEN-ITEMS` (CL-212 MORE_HISTORY, CL-213 CLEAN_SERIES; the fold
is `adaptive_apex/research/data_gaps.py`, print it with `tools/data_gaps.py`).

    py -3.14 tools/data_acts.py splits --as-of 2026-10-13            # fetch + report
    py -3.14 tools/data_acts.py splits --as-of 2026-10-13 --report   # report only
    py -3.14 tools/data_acts.py presample --as-of 2026-10-13         # the blocks
    py -3.14 tools/data_acts.py presample --as-of 2026-10-13 --report
    py -3.14 tools/data_acts.py refetch --as-of 2026-10-13           # route 5

`splits` asks the vendor for the split records of every equity the cache holds
a series for, into the disposable cache (`data_vendors/split_records.py`), and
reports what `series/split_adjust.py` then does to each cached series: records
applied, and every refusal by its reason. The cache's own bars are never
rewritten; `market_data` applies the adjustment on read.

`presample` fetches, for each instrument a judged SHORT cell waits on, the
vendor's history BEFORE the series the loop holds, into its own store
(`series/presample.py`) — never into the series the loop reads, so the holdout
boundary of every judged cell stays where it was. Tier-1 cells first.

Both write a dated JSON report under the scratch path given with `--out`
(default: print only). Neither writes the vault, a ledger or a source file.
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.data_vendors import market_data as md        # noqa: E402
from adaptive_apex.data_vendors import split_records as sr      # noqa: E402
from adaptive_apex.series import split_adjust as sa             # noqa: E402

#: The cache's file shapes that carry a price series the loop reads, and the
#: interval each spells.
_SUFFIXES = (("_daily.csv", "1d"), ("_1h.csv", "1h"), ("_15m.csv", "15m"))


def cached_series(cache=None):
    """(symbol, interval, path) for every cached equity price series. The
    symbol is read from the sidecar where one exists (the file name loses the
    dot), else rebuilt from the name's last underscore."""
    cache = cache or md.CACHE
    out = []
    for name in sorted(os.listdir(cache)):
        for suf, iv in _SUFFIXES:
            if not name.endswith(suf) or name.endswith("_ohlcv.csv"):
                continue
            stem = name[: -len(suf)]
            side = os.path.join(cache, stem + suf.replace(".csv", ".provenance.json"))
            sym = None
            if os.path.exists(side):
                try:
                    sym = json.load(open(side, encoding="utf-8-sig")).get("symbol")
                except (OSError, ValueError):
                    sym = None
            if not sym and "_" in stem:
                code, ex = stem.rsplit("_", 1)
                sym = code.replace("_", ".") + "." + ex
            if sym and sr.applies_to(sym):
                out.append((sym, iv, os.path.join(cache, name)))
    return out


def _raw(path):
    import pathlib
    return md._read_cached(pathlib.Path(path), lambda rows: [
        (r["date"], float(r["value"])) for r in rows if r.get("value")])


def split_report(series_list) -> dict:
    """What the adjustment does to each cached series, on its RAW bars."""
    verdicts = collections.Counter()
    by_iv = collections.defaultdict(lambda: {"series": 0, "adjusted": 0})
    adjusted, absent = [], 0
    for sym, iv, path in series_list:
        state, recs = sr.records_for(sym)
        by_iv[iv]["series"] += 1
        if state == sr.ABSENT:
            absent += 1
            continue
        try:
            # The production decision, not a re-statement of it.
            a = md.split_adjustment(sym, _raw(path))
        except Exception as exc:                       # noqa: BLE001
            verdicts[f"ERROR {type(exc).__name__}"] += 1
            continue
        if a is None:
            verdicts["NOT_CONSULTED (.US daily: the vendor's adjusted close)"] += 1
            continue
        for r in a.readings:
            verdicts[r.verdict] += 1
        if a.applied:
            by_iv[iv]["adjusted"] += 1
            adjusted.append({"symbol": sym, "interval": iv,
                             "applied": [r.as_dict() for r in a.readings
                                         if r.verdict == sa.APPLIED]})
    return {"series": len(series_list), "records_absent": absent,
            "record_verdicts": dict(sorted(verdicts.items())),
            "by_interval": {k: dict(v) for k, v in sorted(by_iv.items())},
            "adjusted_series": len(adjusted), "adjusted": adjusted,
            "basis": sa.BASIS}


def act_splits(as_of: str, *, fetch: bool, sleep: float = 0.1) -> dict:
    lst = cached_series()
    symbols = sorted({s for s, _, _ in lst})
    fetched, errors = 0, {}
    if fetch:
        for s in symbols:
            try:
                sr.fetch_and_store(s, fetched_on=as_of)
                fetched += 1
            except Exception as exc:                   # noqa: BLE001
                errors[s] = f"{type(exc).__name__}: {str(exc)[:80]}"
            time.sleep(sleep)
    rep = split_report(lst)
    rep.update({"as_of": as_of, "act": "splits", "symbols": len(symbols),
                "fetched": fetched, "fetch_errors": errors})
    return rep


def act_refetch(as_of: str, *, fetch: bool) -> dict:
    """CL-213's route 5 (CL-39 sub-ruling 3): every series the creation gate
    parked as CLEAN_SERIES is refetched through the one channel
    (`market_data.get_bars(refresh=True)`: pair-locked, a NEW sidecar, which
    is the park's knock-again trigger), and the defect it was parked for is
    re-measured on what came back. CURED: the refetch removed it. VENDOR:
    the vendor serves the same defect — a refetch cannot cure it and the
    series waits on a dated record or a different vendor. The identity
    check needs the venue snapshot and is re-read by the next sweep's gate.
    """
    from adaptive_apex.data_vendors import market_data as _md
    from adaptive_apex.research import data_defects as dd
    from adaptive_apex.research import data_gaps as gaps
    from adaptive_apex.prospecting.sentinel import STALE_MAX_AGE_DAYS, _age_days
    parks = gaps.current(os.path.join(REPO, gaps.PARK_STORE))
    todo = sorted({(r["instrument"], r["interval"], r["check"])
                   for r in parks.values()
                   if r.get("state") == gaps.PARKED and r.get("kind") == gaps.CLEAN_SERIES})
    out = []
    for sym, iv, check in todo:
        row = {"instrument": sym, "interval": iv, "check": check}
        try:
            before = _md.get_bars({"symbol": sym, "source": "eodhd"},
                                  interval=iv, fetched_on=as_of, refresh=False)
            row["before_last"] = before[-1][0] if before else None
            row["before_seams"] = len(dd.seam_indices([p for _, p in before]))
            after = before
            if fetch:
                after = _md.get_bars({"symbol": sym, "source": "eodhd"},
                                     interval=iv, fetched_on=as_of, refresh=True)
            row["after_last"] = after[-1][0] if after else None
            row["after_seams"] = len(dd.seam_indices([p for _, p in after]))
            age = _age_days(after[-1][0], as_of) if after else None
            row["after_age_days"] = age
            if check == "stale_age_days":
                row["result"] = ("CURED" if age is not None and age <= STALE_MAX_AGE_DAYS
                                 else "VENDOR")
            elif check == "splice_seam":
                row["result"] = "CURED" if row["after_seams"] == 0 else "VENDOR"
            else:
                row["result"] = "REREAD_AT_NEXT_SWEEP"
        except Exception as exc:                       # noqa: BLE001
            row["result"] = f"ERROR {type(exc).__name__}: {str(exc)[:80]}"
        out.append(row)
    res = collections.Counter(r["result"].split(":")[0] for r in out)
    return {"as_of": as_of, "act": "refetch", "series": len(out),
            "results": dict(sorted(res.items())), "rows": out}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("act", choices=("splits", "presample", "refetch"))
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--report", action="store_true",
                    help="report on what is cached; ask the vendor nothing")
    ap.add_argument("--out", default=None, help="write the JSON report here")
    a = ap.parse_args(argv)
    if a.act == "splits":
        rep = act_splits(a.as_of, fetch=not a.report)
        print(f"splits {a.as_of}: {rep['series']} cached equity series on "
              f"{rep['symbols']} symbols; fetched {rep['fetched']}, errors "
              f"{len(rep['fetch_errors'])}; records absent for "
              f"{rep['records_absent']} series")
        print(f"  record verdicts: {rep['record_verdicts']}")
        print(f"  adjusted series: {rep['adjusted_series']}  by interval: "
              f"{rep['by_interval']}")
    elif a.act == "refetch":
        rep = act_refetch(a.as_of, fetch=not a.report)
        print(f"refetch {a.as_of}: {rep['series']} CLEAN_SERIES series; results "
              f"{rep['results']}")
    else:
        from adaptive_apex.series import presample as ps
        rep = ps.act(a.as_of, fetch=not a.report, root=REPO)
        print(ps.line(rep))
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=1, default=str)
        print(f"report written: {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
