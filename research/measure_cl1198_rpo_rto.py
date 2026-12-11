"""CL-1198 (F104), RPO/RTO half, step 1: measure the recovery point and recovery time the
estate ACHIEVES today, read-only over a live tree.

    py -3.14 research/measure_cl1198_rpo_rto.py C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod [NOW_EPOCH]

Three measurements, each printed with its source:
  A. copy cadence: gaps between consecutive copy_ok runs in data/governance/backup/runs.jsonl
     (the achieved recovery point against the loss of C:, the one loss a D: copy covers);
  B. what the stores write: per top-level data/ directory (cache excluded, as copy_estate does),
     files and bytes, and how many were written in the 24 h and 72 h before NOW
     (what a loss window of that length takes);
  C. restore timings already on record (drill_s, store_drill_s, remote_drill[].s).
NOW_EPOCH defaults to the newest record row's epoch, so the run reads no wall clock (S8).
"""
from __future__ import annotations

import json
import os
import sys


def main(root: str, now: float | None = None) -> None:
    rec = os.path.join(root, "data", "governance", "backup", "runs.jsonl")
    rows = [json.loads(l) for l in open(rec, encoding="utf-8") if l.strip()]
    now = float(now) if now is not None else max(r["epoch"] for r in rows)
    print(f"source: {rec}  rows {len(rows)}  now_epoch {now:.0f}")

    ok = sorted(r["epoch"] for r in rows if r.get("copy_ok"))
    gaps = [(b - a) / 3600 for a, b in zip(ok, ok[1:])]
    gaps_sorted = sorted(gaps)
    print("\nA. copy cadence (hours between consecutive copy_ok runs)")
    print(f"  copy_ok runs {len(ok)} of {len(rows)}; first {rows[0]['stamp']} last {rows[-1]['stamp']}")
    if gaps:
        med = gaps_sorted[len(gaps_sorted) // 2]
        print(f"  gaps n={len(gaps)} median {med:.1f} max {max(gaps):.1f} "
              f"over 26h {sum(g > 26 for g in gaps)} over 48h {sum(g > 48 for g in gaps)}")
        big = [(rows_stamp(rows, b), round(g, 1)) for (a, b), g in zip(zip(ok, ok[1:]), gaps) if g > 26]
        print(f"  gaps over 26h (ending stamp, hours): {big}")
    print(f"  failed copies: {[(r['stamp'], r.get('copy_error')) for r in rows if not r.get('copy_ok')]}")

    print("\nB. what the stores write (data/, cache excluded)")
    data = os.path.join(root, "data")
    tot = [0, 0, 0, 0, 0]
    for name in sorted(os.listdir(data)):
        if name == "cache":
            continue
        p = os.path.join(data, name)
        files = [p] if os.path.isfile(p) else [os.path.join(d, f) for d, _, fs in os.walk(p) for f in fs]
        n = b = w24 = w72 = b24 = 0
        for f in files:
            try:
                st = os.stat(f)
            except OSError:
                continue
            n += 1
            b += st.st_size
            age = now - st.st_mtime
            if age <= 24 * 3600:
                w24 += 1
                b24 += st.st_size
            if age <= 72 * 3600:
                w72 += 1
        for i, v in enumerate((n, b, w24, w72, b24)):
            tot[i] += v
        if w72:
            print(f"  {name:22s} files {n:6d} MB {b / 1e6:9.1f}  written<=24h {w24:5d} ({b24 / 1e6:8.1f} MB)  <=72h {w72:5d}")
    print(f"  TOTAL files {tot[0]} MB {tot[1] / 1e6:.1f}; written<=24h {tot[2]} files ({tot[4] / 1e6:.1f} MB); <=72h {tot[3]}")

    print("\nB2. the same 24 h loss by RULED store class (live_stores.classify, CL-167)")
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from adaptive_apex.governance.live_stores import classify
    by: dict = {}
    for d, _, fs in os.walk(data):
        if os.path.relpath(d, root).replace("\\", "/").startswith("data/cache"):
            continue
        for f in fs:
            fp = os.path.join(d, f)
            try:
                st = os.stat(fp)
            except OSError:
                continue
            c = classify(os.path.relpath(fp, root).replace("\\", "/"))
            s = by.setdefault(c, [0, 0, 0, 0])
            s[0] += 1
            s[1] += st.st_size
            if now - st.st_mtime <= 24 * 3600:
                s[2] += 1
                s[3] += st.st_size
    for c, (n, b, w, wb) in sorted(by.items()):
        print(f"  {c:20s} files {n:6d} MB {b / 1e6:9.1f}  written<=24h {w:5d} ({wb / 1e6:8.1f} MB)")

    print("\nB3. bytes the E and D classes actually GREW between the two newest D: copies")
    okrows = [r for r in rows if r.get("copy_ok")]
    if len(okrows) >= 2:
        new, old = okrows[-1]["copy_path"], okrows[-2]["copy_path"]
        nd, od = os.path.join(new, "stores", "data"), os.path.join(old, "stores", "data")
        if os.path.isdir(nd) and os.path.isdir(od):
            grow = {}
            for d, _, fs in os.walk(nd):
                for f in fs:
                    fp = os.path.join(d, f)
                    rel = "data/" + os.path.relpath(fp, nd).replace("\\", "/")
                    c = classify(rel)
                    if c not in ("E-EVIDENCE-LEDGER", "D-DEDUP+EVIDENCE"):
                        continue
                    op = os.path.join(od, os.path.relpath(fp, nd))
                    ns = os.path.getsize(fp)
                    osz = os.path.getsize(op) if os.path.exists(op) else 0
                    g = grow.setdefault(c, [0, 0, 0])
                    g[0] += max(ns - osz, 0)
                    g[1] += 1 if ns != osz else 0
                    g[2] += 1 if ns < osz else 0
            print(f"  {old} -> {new}")
            for c, (b, n, shrunk) in sorted(grow.items()):
                print(f"  {c:20s} grew {b / 1e6:8.1f} MB across {n} changed files ({shrunk} shrank: rewritten, not appended)")
        else:
            print(f"  copy dirs not readable: {nd} {od}")

    print("\nC. restore timings on record (seconds)")
    for r in rows:
        for k in ("drill_s", "store_drill_s"):
            if r.get(k) is not None:
                print(f"  {r['stamp']} {k} {r[k]}  ({'checked ' + str(r.get('drill_checked')) if k == 'drill_s' else 'stores ' + str((r.get('store_drill') or {}).get('stores'))})")
        for d in r.get("remote_drill") or []:
            print(f"  {r['stamp']} remote_drill {d.get('target')} {d.get('s')}")


def rows_stamp(rows, epoch):
    return next(r["stamp"] for r in rows if r["epoch"] == epoch)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else None)
