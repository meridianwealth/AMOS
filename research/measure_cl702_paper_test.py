"""CL-702 step 1 measurement, READ-ONLY: what the live artifacts/paper_test/
store holds. Streams each file; writes nothing but its JSON report to stdout.

    py -3.14 research/measure_cl702_paper_test.py <live root>          # census
    py -3.14 research/measure_cl702_paper_test.py <live root> --runs   # run-length leg

The census counts rows, unparseable lines, distinct lines, key shapes,
symbols, models, statuses, first reasons and clock fields. The run-length leg
reads each file as an order-preserving sequence of (distinct line, run) pairs,
which is the lossless archive candidate, and reports its size raw, gzip -9 and
zstd, with the shapes of the distinct lines that do not parse.
"""
import collections
import gzip
import hashlib
import json
import os
import sys


def census(d):
    out = {}
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        st = os.stat(p)
        h = hashlib.sha256()
        rows = bad = 0
        keys = collections.Counter(); models = collections.Counter(); syms = collections.Counter()
        status = collections.Counter(); reasons = collections.Counter(); ts = []
        distinct = set()
        with open(p, "rb") as f:
            for raw in f:
                h.update(raw)
                line = raw.strip()
                if not line:
                    continue
                rows += 1
                distinct.add(hashlib.blake2b(line, digest_size=12).digest())
                try:
                    r = json.loads(line)
                except Exception:
                    bad += 1
                    continue
                if not isinstance(r, dict):
                    bad += 1
                    continue
                keys[tuple(sorted(r))] += 1
                syms[str(r.get("symbol"))] += 1
                status[str(r.get("status"))] += 1
                dec = r.get("decision") or {}
                a = (dec.get("alpha") or {}) if isinstance(dec, dict) else {}
                models[str(r.get("alpha_model") or a.get("model_name") or r.get("model_name"))] += 1
                if isinstance(dec, dict):
                    for x in (dec.get("reasons") or [])[:1]:
                        reasons[str(x)[:60]] += 1
                for k in ("ts", "timestamp", "entry_ts", "exit_ts", "ts_origin"):
                    if r.get(k) is not None:
                        ts.append(str(r[k]))
                        break
        ts.sort()
        out[name] = {"bytes": st.st_size, "mtime_utc": st.st_mtime, "sha256": h.hexdigest(),
                     "rows": rows, "unparseable": bad, "distinct_lines": len(distinct),
                     "key_shapes": len(keys), "symbols": syms.most_common(10),
                     "models": models.most_common(10), "status": status.most_common(10),
                     "first_reasons": reasons.most_common(15),
                     "ts_first": ts[:1], "ts_last": ts[-1:], "ts_count": len(ts)}
    return out


def runs(path):
    seq, distinct, prev = [], {}, None
    with open(path, "rb") as f:
        for raw in f:
            if raw == prev:
                seq[-1][1] += 1
                continue
            if raw not in distinct:
                distinct[raw] = len(distinct)
            seq.append([distinct[raw], 1])
            prev = raw
    bad = []
    for raw, i in distinct.items():
        try:
            json.loads(raw)
        except Exception:
            bad.append({"id": i, "len": len(raw),
                        "head": raw[:80].decode("utf-8", "replace"),
                        "tail": raw[-60:].decode("utf-8", "replace"),
                        "rows": sum(n for j, n in seq if j == i)})
    body = json.dumps({"lines": [r.decode("utf-8", "replace") for r in distinct],
                       "runs": seq}).encode()
    res = {"path": path, "distinct": len(distinct), "runs": len(seq),
           "rle_json_bytes": len(body), "rle_gzip9_bytes": len(gzip.compress(body, 9)),
           "unparseable_distinct_count": len(bad), "unparseable_distinct": bad[:12]}
    try:
        from compression import zstd
        res["rle_zstd_bytes"] = len(zstd.compress(body))
    except Exception as e:  # informs only
        res["rle_zstd_bytes"] = f"unavailable: {e}"
    return res


if __name__ == "__main__":
    d = os.path.join(sys.argv[1], "artifacts", "paper_test")
    if len(sys.argv) > 2 and sys.argv[2] == "--runs":
        rep = {n: runs(os.path.join(d, n)) for n in sorted(os.listdir(d))}
    else:
        rep = census(d)
    json.dump({"root": sys.argv[1], "files": rep}, sys.stdout, indent=1, default=str)
