"""Which cached symbols' daily and 1h files are NOT the same instrument (CL-415).

    py -3.14 tools/sibling_identity.py                    # every symbol with a contradiction
    py -3.14 tools/sibling_identity.py --symbol UNI-USD.CC   # one symbol, quarter by quarter
    py -3.14 tools/sibling_identity.py --json             # the census as JSON

Read-only, over `adaptive_apex/series/sibling_identity.py`. A CONTRADICTED
quarter means the two files carry different instruments under one name in
that quarter; the WITNESS says which one the venue reference supports, or
that it is UNDETERMINED. Nothing here refetches or edits a file: the remedy
is a refetch or a cut (the gap class DEFECT_REFETCH), a separate act.
"""
from __future__ import annotations

import argparse
import gc
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.series import sibling_identity as si        # noqa: E402


def census(cache=None) -> list:
    cache = si._cache_dir(cache)
    out = []
    for p in sorted(cache.glob("*_1h.csv")):
        stem = p.name[: -len("_1h.csv")]
        sym = stem[::-1].replace("_", ".", 1)[::-1]
        si._MEMO.clear()
        gc.collect()
        try:
            rd = si.reading_for(sym, cache_dir=cache)
        except MemoryError:
            out.append({"symbol": sym, "error": "MemoryError"})
            continue
        if rd is None:
            continue
        bad = rd.contradicted_quarters()
        if bad:
            out.append({"symbol": sym, "tally": rd.tally(), "witness": rd.witness,
                        "witness_detail": rd.witness_detail,
                        "first": bad[0].period, "last": bad[-1].period,
                        "reason": bad[0].reason, "source": rd.source})
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--cache")
    a = ap.parse_args(argv)
    if a.symbol:
        rd = si.reading_for(a.symbol, cache_dir=a.cache)
        if rd is None:
            print(f"{a.symbol}: no daily/1h pair cached")
            return 1
        if a.json:
            print(json.dumps(rd.record(), indent=1, default=str))
            return 0
        print(f"{a.symbol}: {rd.tally()}  witness {rd.witness or 'UNDETERMINED'}")
        if rd.witness_detail:
            print(f"  {rd.witness_detail}")
        for q in rd.quarters:
            if q.verdict != si.UNMEASURED:
                print(f"  {q.period} {q.verdict:12s} {q.reason}")
        return 0
    rows = census(a.cache)
    if a.json:
        print(json.dumps(rows, indent=1, default=str))
        return 0
    print(f"{len(rows)} symbol(s) whose daily and 1h files read as different instruments "
          "in at least one quarter:")
    for r in rows:
        if "error" in r:
            print(f"  {r['symbol']:22s} not read: {r['error']}")
            continue
        t = r["tally"]
        print(f"  {r['symbol']:22s} {t[si.CONTRADICTED]:3d} of "
              f"{t[si.CONTRADICTED] + t[si.CONSISTENT]:3d} measured quarters "
              f"{r['first']}..{r['last']}  witness {r['witness'] or 'UNDETERMINED'}")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
