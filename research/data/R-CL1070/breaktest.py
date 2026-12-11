"""Break test F199-PIT-REPLAY-PROOFS#1 (CL-1070, build 22cef8eb). Run from the repo root:
    py -3.14 research/data/R-CL1070/breaktest.py <live tree root>
Reads COPIES of live-tree files (never writes the live tree): the replay ledger, and one cached
daily series. Every ledger it writes is a temp file."""
import ast, json, math, random, shutil, sys, tempfile
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from adaptive_apex.research import pit_replay as pr
import scripts.run_specifications as rs
from adaptive_apex.runtime.regime_estimator import filtered_labels

LIVE = Path(sys.argv[1])
FAM = "ma_cross"


def kw(td, series, sid="S1"):
    return dict(sid=sid, family=FAM, instrument="X.US", bar_size="1d", series=series,
                dev_end_i=int(0.75 * (len(series) - rs.WARMUP)) + rs.WARMUP,
                params=dict(rs.GRIDS[FAM][1]), candidate_basis="pre-registered", cost_side=0.0005,
                labels=filtered_labels([{"ts": d, "close": p} for d, p in series]),
                pool_path=td / "pool.jsonl", reservation_path=td / "res.jsonl",
                ledger_path=td / "pit_replays.jsonl", run_on="2026-12-11")


def synth(n, seed=7):
    rng, px, out, d = random.Random(seed), 100.0, [], date(2015, 1, 1)
    for i in range(n):
        px *= math.exp(rng.gauss(0.0003, 0.01))
        out.append(((d + timedelta(days=i)).isoformat(), px))
    return out


# 1. attack the claim: the row must equal the block's report AFTER a JSON round trip, p in [0,1]
with tempfile.TemporaryDirectory() as t:
    td = Path(t); b = pr.replay_judged(**kw(td, synth(900)))
    row = json.loads((td / "pit_replays.jsonl").read_text().splitlines()[0])
    ok = row["timing"] == json.loads(json.dumps(b["timing"])) and 0 <= row["timing"]["p_value"] <= 1
    print("1 claim: row timing == block timing, p in [0,1]:", ok, row["timing"]["p_value"])

# 2. files I did not write: a copy of the LIVE ledger's real pre-fix rows as the first look, and a
#    real cached daily series
with tempfile.TemporaryDirectory() as t:
    td = Path(t)
    shutil.copy(LIVE / "data/trials/pit_replays.jsonl", td / "live_copy.jsonl")
    rows = [json.loads(l) for l in (td / "live_copy.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    blocks = [pr._relook_block({}, r, 1) for r in rows]
    print("2a live rows", len(rows), "relook blocks reading UNRECORDED:",
          sum(1 for x in blocks if x["timing"].get("state") == pr.TIMING_UNRECORDED))
    import csv
    cands = sorted((LIVE / "data/cache").glob("*_daily.csv")) or sorted((LIVE / "data/cache").glob("*.csv"))
    src = next(p for p in cands if p.stat().st_size > 60_000)
    shutil.copy(src, td / "s.csv")
    rdr = list(csv.reader(open(td / "s.csv", encoding="utf-8")))
    hdr = [h.lower() for h in rdr[0]]; ci = hdr.index("close") if "close" in hdr else hdr.index("value"); di = 0
    ser = [(r[di][:10], float(r[ci])) for r in rdr[1:] if r[ci] not in ("", "nan") and float(r[ci]) > 0]
    b = pr.replay_judged(**kw(td, ser, sid="REAL"))
    row = json.loads((td / "pit_replays.jsonl").read_text().splitlines()[0])
    print("2b real series", src.name, len(ser), "bars; state", b["state"],
          "row timing has p:", isinstance(row.get("timing"), dict) and "p_value" in row["timing"])

# 3. vary the world size
for n in (300, 900, 2500):
    with tempfile.TemporaryDirectory() as t:
        td = Path(t); b = pr.replay_judged(**kw(td, synth(n, seed=n)))
        lines = (td / "pit_replays.jsonl").read_text().splitlines() if (td / "pit_replays.jsonl").exists() else []
        r = json.loads(lines[0]) if lines else {}
        print(f"3 n={n} state={b['state']} rows={len(lines)} row timing == block timing:",
              r.get("timing") == json.loads(json.dumps(b.get("timing"))) if lines else "no row (state says why)")

# 7. AST: every record_replay call inside replay_judged passes timing=
tree = ast.parse((REPO / "adaptive_apex/research/pit_replay.py").read_text(encoding="utf-8"))
fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "replay_judged")
calls = [c for c in ast.walk(fn) if isinstance(c, ast.Call) and getattr(c.func, "id", None) == "record_replay"]
print("7 AST: record_replay calls in replay_judged", len(calls), "each with timing=:",
      all(any(k.arg == "timing" for k in c.keywords) for c in calls))
