"""F14 / CL-984 (c), step 1: how often does each daily price field RESTATE
history between two publishes of the same field?

Read only. For every daily cache file's vintage ledger (`vintages/<stem>_daily.jsonl`
beside the cache), take consecutive EODHD rows whose `field` is the same and
count the change kinds `series.fingerprint.locate` recorded (SAME, EXTENDED,
BACK_ADJUSTED, CORRECTED, RESPANNED). A pair whose field differs is CL-984's own
alternation and is counted apart. Splits by field and by US / non-US.

    py -3.14 research/measure_cl984_field_restatement.py <live cache dir> [--since YYYY-MM-DD]

Prints a table to stdout; writes nothing.
"""

import argparse
import collections
import json
import pathlib


def rows(p):
    out = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip().strip("\x00")
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cache")
    ap.add_argument("--since", default="2026-11-01")
    a = ap.parse_args()
    vdir = pathlib.Path(a.cache) / "vintages"
    count = collections.Counter()
    files = collections.defaultdict(set)
    restated = collections.defaultdict(set)
    for p in sorted(vdir.glob("*_daily.jsonl")):
        sym = p.stem[: -len("_daily")]
        group = "US" if sym.endswith("_US") else ("FX" if sym.endswith("_FOREX")
                                                  else ("CC" if sym.endswith("_CC")
                                                        else "nonUS"))
        rs = [r for r in rows(p) if (r.get("vendor") or "").upper() == "EODHD"
              and (r.get("observed_at") or r.get("fetched_on") or "") >= a.since]
        for prev, cur in zip(rs, rs[1:]):
            ch = cur.get("change") or {}
            kind = ch.get("kind") or "NONE"
            if prev.get("field") != cur.get("field"):
                count[(group, "ALTERNATED", kind)] += 1
                continue
            fld = cur.get("field") or "?"
            count[(group, fld, kind)] += 1
            files[(group, fld)].add(sym)
            if kind in ("BACK_ADJUSTED", "CORRECTED", "RESPANNED"):
                restated[(group, fld)].add(sym)
    keys = sorted({(g, f) for g, f, _ in count})
    print(f"since {a.since}; consecutive EODHD publishes of one daily file")
    print("group  field            pairs  SAME  EXTENDED  BACK_ADJ  CORRECTED  RESPANNED  NONE  files  files_restated")
    for g, f in keys:
        c = {k: count[(g, f, k)] for k in ("SAME", "EXTENDED", "BACK_ADJUSTED",
                                           "CORRECTED", "RESPANNED", "NONE")}
        n = sum(c.values())
        print(f"{g:<6} {f:<16} {n:>5}  {c['SAME']:>4}  {c['EXTENDED']:>8}  {c['BACK_ADJUSTED']:>8}"
              f"  {c['CORRECTED']:>9}  {c['RESPANNED']:>9}  {c['NONE']:>4}"
              f"  {len(files[(g, f)]):>5}  {len(restated[(g, f)]):>5}")


if __name__ == "__main__":
    main()
