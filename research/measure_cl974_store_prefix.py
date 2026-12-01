"""CL-974 measurement (F104, session A15): does the newest nightly copy's store
set restore to what the live tree holds? READ-ONLY on both sides.

For every store the copy's manifest holds under `stores/`, and every file the
live tree's own copy selector (`backup._store_files`) would copy, it reports:

  .jsonl  HELD      the copied bytes are a byte prefix of the live file
                    (rows appended since the copy are the only difference)
          DIVERGED  same or more live rows, but the copied bytes are not a prefix
          SHORTER   the live file holds fewer complete rows than the copy
  other   UNCHANGED same sha256 as the copy
          REWRITTEN a different sha256 (a whole-file store rewritten since)
  either  ONLY_LIVE a live store the copy does not hold
          ONLY_COPY a copied store no longer in the live tree

Usage: py -3.14 research/measure_cl974_store_prefix.py <copy_dir> <live_tree> <out.json>
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from adaptive_apex.governance import backup as B  # noqa: E402


def main(copy_dir: str, live: str, out: str) -> int:
    stamp = os.path.basename(os.path.normpath(copy_dir))
    since = next((float(r["epoch"]) for r in B.read_records(B.record_path(live))
                  if r.get("kind") == "run" and r.get("stamp") == stamp and r.get("epoch")), None)
    man = json.load(open(os.path.join(copy_dir, B.MANIFEST), encoding="utf-8"))
    copied = {k[len("stores/"):]: v for k, v in man["files"].items() if k.startswith("stores/")}
    live_set = set(B._store_files(live))
    rows = []
    for rel in sorted(set(copied) | live_set):
        if rel not in copied:
            rows.append({"store": rel, "verdict": "ONLY_LIVE"})
            continue
        if rel not in live_set:
            rows.append({"store": rel, "verdict": "ONLY_COPY"})
            continue
        with open(os.path.join(copy_dir, "stores", rel), "rb") as fh:
            c = fh.read()
        lv, _ = B._read_store(os.path.join(live, rel))
        if lv is None:
            rows.append({"store": rel, "verdict": "ONLY_COPY"})
            continue
        if rel.endswith(".jsonl"):
            nc, nl = c.count(b"\n"), lv.count(b"\n")
            if nl < nc:
                v = "SHORTER"
            elif lv[:len(c)] == c:
                v = "HELD"
            else:
                v = "DIVERGED"
            rows.append({"store": rel, "verdict": v, "rows_copy": nc, "rows_live": nl})
        else:
            same = hashlib.sha256(c).hexdigest() == hashlib.sha256(lv).hexdigest()
            rows.append({"store": rel, "verdict": "UNCHANGED" if same else "REWRITTEN"})
    # A difference is explained only if the live file was written after the
    # copy began; one last written BEFORE it means the copy did not hold it.
    for r in rows:
        if r["verdict"] in ("REWRITTEN", "ONLY_LIVE", "DIVERGED", "SHORTER"):
            try:
                mt = os.path.getmtime(os.path.join(live, r["store"]))
            except OSError:
                mt = None
            r["live_mtime"] = mt
            r["after_copy_start"] = None if (mt is None or since is None) else mt > since
    tally = Counter(r["verdict"] for r in rows)
    jl = Counter(r["verdict"] for r in rows if r["store"].endswith(".jsonl"))
    unexplained = [r for r in rows if r.get("after_copy_start") is False]
    rec = {"copy": copy_dir, "live": live, "copy_start_epoch": since, "stores": len(rows),
           "tally": dict(tally), "unexplained": unexplained,
           "jsonl_tally": dict(jl),
           "not_held_jsonl": [r for r in rows if r["store"].endswith(".jsonl") and r["verdict"] != "HELD"],
           "only_live": [r["store"] for r in rows if r["verdict"] == "ONLY_LIVE"],
           "only_copy": [r["store"] for r in rows if r["verdict"] == "ONLY_COPY"]}
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1, sort_keys=True)
    print(json.dumps({k: rec[k] for k in ("stores", "tally", "jsonl_tally")}, indent=1))
    print("not held jsonl:", len(rec["not_held_jsonl"]), "only_live:", len(rec["only_live"]),
          "only_copy:", len(rec["only_copy"]), "copy start:", since,
          "UNEXPLAINED (differs, live written before the copy began):", len(unexplained))
    for r in unexplained[:20]:
        print("  ", r)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
