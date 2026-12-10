"""Read-only measurement for CL-1143 and CL-1144 (session A10, F13).

Usage: py -3.14 research/R-CL1143-CL1144-gate/step1_measure.py <live repo root>

Reads data/tester/t1_state.jsonl and data/tester/registry.jsonl from the root
given; writes nothing. Paper returns via g3_resolution.paper_daily_returns
(the estate's one reader of a paper equity path).
"""
import itertools
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from adaptive_apex.compliance import shortlist as sl  # noqa: E402
from adaptive_apex.governance import jsonl_rows  # noqa: E402
from adaptive_apex.runtime import universe_state as us  # noqa: E402
from adaptive_apex.testing.g3_resolution import paper_daily_returns  # noqa: E402


def pearson(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    saa = sum((x - ma) ** 2 for x in a)
    sbb = sum((y - mb) ** 2 for y in b)
    if saa == 0 or sbb == 0:
        return None
    return sab / math.sqrt(saa * sbb)


def main(root):
    root = Path(root)
    state = list(jsonl_rows.rows(root / "data/tester/t1_state.jsonl"))
    reg = list(jsonl_rows.rows(root / "data/tester/registry.jsonl"))
    ids = sorted({r["strategy_id"] for r in reg})
    meta = {r["strategy_id"]: r for r in reg}
    series = {}
    for sid in ids:
        rets = paper_daily_returns(state, sid)
        if len(rets) >= 2:
            series[sid] = dict(rets)
    print(f"registry rows {len(reg)}, ids {len(ids)}, with >=2 returns {len(series)}")
    lens = sorted((len(v) for v in series.values()), reverse=True)
    print(f"longest {lens[:5]}, shortest {lens[-5:]}")

    # --- CL-1144: pair coverage of mean_pairwise_correlation
    total = len(series) * (len(series) - 1) // 2
    pairs = list(sl._aligned_pairs(series))
    print(f"CL-1144 pairs total {total}, measured (>= MIN_OVERLAP {sl.MIN_OVERLAP}) {len(pairs)}")
    for a, b, r in pairs:
        print(f"   {a} / {b} {r:.4f}")
    rho = sl.mean_pairwise_correlation(series)
    a = us.assess(members=list(series), returns=series)
    print(f"   rho_bar {rho:.4f}; assess: rho {a.rho_bar}, eff {a.effective_breadth}, "
          f"nominal {a.nominal_size}, reason {a.unmeasurable_reason}")
    covered = sorted({x for p in pairs for x in p[:2]})
    print(f"   members appearing in a measured pair: {len(covered)} {covered}")

    # --- CL-1143: cross-family / same-instrument pairs and their paper correlation
    by_inst = {}
    for sid in ids:
        by_inst.setdefault(meta[sid].get("instrument"), []).append(sid)
    print("CL-1143 instruments carrying >1 admitted strategy:")
    for inst, sids in sorted(by_inst.items()):
        if len(sids) < 2:
            continue
        for x, y in itertools.combinations(sids, 2):
            common = sorted(set(series.get(x, {})) & set(series.get(y, {})))
            r = (pearson([series[x][d] for d in common], [series[y][d] for d in common])
                 if len(common) >= 3 else None)
            print(f"   {inst}: {x} ({meta[x]['family']}) / {y} ({meta[y]['family']}) "
                  f"shared {len(common)} r {None if r is None else round(r, 4)}"
                  f"{'' if not common else f' {common[0]}..{common[-1]}'}")
    # every pair of admitted strategies, any instrument, with >= 20 shared returns and r >= 0.70
    print("CL-1143 all pairs with >=20 shared returns and |r| >= 0.70:")
    hits = 0
    for x, y in itertools.combinations(sorted(series), 2):
        common = sorted(set(series[x]) & set(series[y]))
        if len(common) < 20:
            continue
        r = pearson([series[x][d] for d in common], [series[y][d] for d in common])
        if r is not None and abs(r) >= 0.70:
            hits += 1
            z = math.atanh(min(r, 0.999999))
            lo = math.tanh(z - 1.959963984540054 / math.sqrt(len(common) - 3))
            print(f"   {x} ({meta[x]['family']}, {meta[x]['instrument']}) / "
                  f"{y} ({meta[y]['family']}, {meta[y]['instrument']}) n {len(common)} "
                  f"r {r:.4f} fisher-lo95 {lo:.4f}")
    print(f"   hits {hits}")

    # --- duplicates_surfaced census
    prog = root / "data/tester/loop_progress.jsonl"
    rows = n_dup = 0
    for row in jsonl_rows.rows(prog):
        d = (row.get("intake") or {}).get("duplicates_surfaced")
        if d is not None:
            rows += 1
            n_dup += len(d)
    print(f"loop_progress rows with duplicates_surfaced {rows}, entries {n_dup}")


if __name__ == "__main__":
    main(sys.argv[1])
