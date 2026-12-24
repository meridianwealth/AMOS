"""CL-1365 replay: the A02 dossier's mutations over the LIVE pass ledger and pool, read-only.

Run: py -3.14 research/data/R-CL1365/a02_replay.py <repo with the code> <live tree>
Modes: production (the mutated store row is fed to itself, as loop_tester does) and
separate-feed (the store row unchanged, a mutated copy fed). Writes JSON to stdout."""
import collections, json, pathlib, sys, tempfile, time, hashlib
code, live = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
sys.path.insert(0, str(code))
from adaptive_apex.testing import intake
from adaptive_apex.research import trial_registry as _tr
_read, _cache = _tr.read, {}
def _cached(path):  # the pool is read-only here; one parse serves every call
    k = str(path)
    if k not in _cache:
        _cache[k] = _read(path)
    return _cache[k]
_tr.read = _cached
POOL = live / "data/trials/kc4_pool.jsonl"
PASSES = live / "data/loop_state/bg_passes.jsonl"
REG = live / "data/tester/registry.jsonl"
passes = [json.loads(l) for l in PASSES.read_text(encoding="utf-8").splitlines() if l.strip()]
reg = [json.loads(l) for l in REG.read_text(encoding="utf-8").splitlines() if l.strip()]
byid = {}
for p in passes:
    byid.setdefault(p["strategy_id"], p)
ids = [r["strategy_id"] for r in reg if r["strategy_id"] in byid]
SWAP_FAM = {"breakout": "ma_cross"}
def muts(row):
    fam = row.get("family"); other = "ma_cross" if fam != "ma_cross" else "breakout"
    return {
        "control": dict(row),
        "drop_family": {k: v for k, v in row.items() if k != "family"},
        "drop_instrument": {k: v for k, v in row.items() if k != "instrument"},
        "family_swapped": {**row, "family": other},
        "instrument_swapped": {**row, "instrument": "ZZZ.US" if row.get("instrument") != "ZZZ.US" else "YYY.US"},
        "interval_4h": {**row, "interval": "4h"},
        "interval_15m": {**row, "interval": "15m"},
        "instruments_injected": {**row, "instruments": [row.get("instrument"), "ZZZ.US"]},
    }
out = collections.defaultdict(collections.Counter); ctrl_diff = []
t0 = time.time()
with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    for sid in ids:
        base = byid[sid]
        for name, m in muts(base).items():
            for mode in ("production", "separate_feed"):
                if mode == "separate_feed" and name == "control":
                    continue
                rows = [m if (p is base and mode == "production") else p for p in passes]
                lp = td / "passes.jsonl"
                lp.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
                try:
                    got = intake.verify(m, pool_path=POOL, passes_path=lp, verified_on="2026-12-24")
                    out[f"{mode}:{name}"]["ADMITTED"] += 1
                    if name == "control":
                        r = next(x for x in reg if x["strategy_id"] == sid)
                        for f in ("family", "instrument", "spec_hash", "source_batch"):
                            if getattr(got, f) != r.get(f):
                                ctrl_diff.append((sid, f, getattr(got, f), r.get(f)))
                except intake.IntakeHalted as exc:
                    out[f"{mode}:{name}"]["HALTED"] += 1
print(json.dumps({"code": str(code), "ids": len(ids), "registry": len(reg), "pass_rows": len(passes),
                  "pool_sha256_16": hashlib.sha256(POOL.read_bytes()).hexdigest()[:16],
                  "passes_sha256_16": hashlib.sha256(PASSES.read_bytes()).hexdigest()[:16],
                  "registry_sha256_16": hashlib.sha256(REG.read_bytes()).hexdigest()[:16],
                  "results": {k: dict(v) for k, v in sorted(out.items())},
                  "control_differs_from_registry": ctrl_diff, "seconds": round(time.time() - t0, 1)}, indent=1))
