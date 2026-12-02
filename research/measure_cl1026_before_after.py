"""F03 / CL-1026 (session A1, 2026-12-02): the money-path before/after.
For every stem in the live cache with an `_ohlcv` or `_daily` file, the rows
`series/adjusted_source.resolve` returns (CL-279's reader of g4's held book,
T2's metrics and cache_provenance.data_file_for), digested, so a build that
moves any row on any stem is seen. Run once on the code before the build and
once after; `--compare A B` prints every stem whose rows differ.
Read-only. Usage: py -3.14 research/measure_cl1026_before_after.py <root> OUT.json
                  py -3.14 research/measure_cl1026_before_after.py --compare A.json B.json"""
import glob, hashlib, json, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
if sys.argv[1] == "--compare":
    a, b = (json.load(open(p, encoding="utf-8")) for p in sys.argv[2:4])
    moved = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    print("stems", len(a), len(b), "moved", len(moved))
    for k in moved:
        print(" ", k, a.get(k), "->", b.get(k))
    sys.exit(0)
from adaptive_apex.series import adjusted_source as asrc
cache = pathlib.Path(sys.argv[1]) / "data" / "cache"
stems = sorted({os.path.basename(p)[:-len(s)] for s in ("_ohlcv.csv", "_daily.csv")
                for p in glob.glob(str(cache / f"*{s}"))})
out = {}
for st in stems:
    r = asrc.resolve(st, cache)
    h = hashlib.sha256(json.dumps(r.rows).encode()).hexdigest()[:16]
    out[st] = [r.state, pathlib.Path(r.chosen.path).name if r.chosen else None, len(r.rows), h]
write_record(json.dumps(out, indent=0, sort_keys=True), sys.argv[2])
print("stems", len(out))
