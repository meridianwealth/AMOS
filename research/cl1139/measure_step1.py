"""R-CL1139-1 step 1 (F193 / CL-1139, session A9): which judged rows R-F08-2's 0.22 re-open
trigger reads. Read-only over the live judged-row stores; prints to stdout only.

    py -3.14 research/cl1139/measure_step1.py [LOOP_STATE_DIR] > research/cl1139/measure_step1.out.txt
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from adaptive_apex.research import cross_rule_door as CRD  # noqa: E402

D = sys.argv[1] if len(sys.argv) > 1 else r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\loop_state"
T = CRD.REOPEN_OWN_GRID_PASS_RATE


def load():
    rows = []
    for fn in ("bg_failures.jsonl", "bg_passes.jsonl"):
        with open(os.path.join(D, fn), encoding="utf-8") as fh:
            for i, line in enumerate(fh):
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if isinstance(r, dict):
                    r["_src"] = fn
                    r["_i"] = i
                    rows.append(r)
    return rows


def wilson(k, n, z=1.96):
    if not n:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 4), round(c + h, 4))


def cluster_se(rows, key):
    """Cluster-robust (CR0) standard error of a mean of 0/1 over clusters named by key."""
    n = len(rows)
    if not n:
        return None, 0
    p = sum(r["kc4_pass"] for r in rows) / n
    g = collections.defaultdict(float)
    for r in rows:
        g[key(r)] += r["kc4_pass"] - p
    G = len(g)
    var = sum(v * v for v in g.values()) / (n * n)
    if G > 1:
        var *= G / (G - 1)
    return math.sqrt(var), G


def line(name, rs):
    r = CRD.own_grid_pass_rate(rs)
    k = [x for x in rs if isinstance(x.get("kc4_pass"), bool)]
    lo, hi = wilson(r["passed"], r["rows"])
    se_c, gc = cluster_se(k, lambda x: (x.get("instrument"), x.get("interval", "1d")))
    se_b, gb = cluster_se(k, lambda x: x.get("batch_id") or x.get("run_on"))
    rate = r["rate"]
    lcb = (rate - 1.645 * se_c) if (rate is not None and se_c is not None) else None
    print(f"{name}: rows {r['rows']} passed {r['passed']} skipped {r['skipped']} rate "
          f"{None if rate is None else round(rate, 5)} reopens {r['reopens']} | wilson95 {lo}-{hi} | "
          f"cell-cluster se {None if se_c is None else round(se_c, 4)} over {gc} cells, one-sided 95% lower "
          f"bound {None if lcb is None else round(lcb, 4)} (> {T}? {lcb is not None and lcb > T}) | "
          f"batch-cluster se {None if se_b is None else round(se_b, 4)} over {gb} batches")


rows = load()
print(f"store {D}; threshold {T} (cross_rule_door.REOPEN_OWN_GRID_PASS_RATE)")
print(f"rows read {len(rows)}; with kc4_pass bool {sum(isinstance(r.get('kc4_pass'), bool) for r in rows)}; "
      f"with kc4_spa_p {sum(r.get('kc4_spa_p') is not None for r in rows)}; "
      f"with kc4_cross_rule {sum(bool(r.get('kc4_cross_rule')) for r in rows)}")

xr = [r for r in rows if r.get("kc4_cross_rule")]
gate_start = min((r.get("run_on") or "9999") for r in xr) if xr else None
print(f"first run_on carrying kc4_cross_rule: {gate_start}")
pol = collections.Counter()
st = collections.Counter()
for r in xr:
    c = r["kc4_cross_rule"]
    if isinstance(c, dict):
        pol[c.get("policy")] += 1
        st[c.get("state")] += 1
print(f"kc4_cross_rule policy {dict(pol)}; state {dict(st)}")

print("\n== the readings ==")
line("O1 all judged rows (today's own_grid_pass_rate input)", rows)
line("O2 rows carrying kc4_cross_rule (the GATE era's rows)", xr)
line("O2b rows the GATE DECIDED (state not NOT CONSULTED/stands aside)",
     [r for r in xr if isinstance(r["kc4_cross_rule"], dict)
      and r["kc4_cross_rule"].get("state") not in (None, "NOT CONSULTED", "STANDS ASIDE", "STOOD ASIDE")])
pre = [r for r in rows if gate_start and (r.get("run_on") or "") < gate_start]
post = [r for r in rows if gate_start and (r.get("run_on") or "") >= gate_start]
line("O3a rows judged before the GATE's first row", pre)
line("O3b rows judged on or after the GATE's first row (carrying or not)", post)
line("O4 rows carrying kc4_spa_p (the 2026-10-14 measurement's set, 18.2% then)",
     [r for r in rows if r.get("kc4_spa_p") is not None])
cut = "2026-10-15"
line(f"O4b rows judged before the ruling ({cut}), kc4_spa_p carried", [r for r in rows if (r.get("run_on") or "") < cut and r.get("kc4_spa_p") is not None])

print("\n== by month (all rows with kc4_pass) ==")
bym = collections.defaultdict(list)
for r in rows:
    if isinstance(r.get("kc4_pass"), bool):
        bym[(r.get("run_on") or "?")[:7]].append(r)
for m in sorted(bym):
    line(f"  {m}", bym[m])

print("\n== trailing windows (by run_on) ==")
days = sorted({(r.get("run_on") or "")[:10] for r in rows if isinstance(r.get("kc4_pass"), bool)})
last = days[-1]
print(f"last run_on {last}")
import datetime as _dt
for w in (7, 30, 60, 90):
    lo = (_dt.date.fromisoformat(last) - _dt.timedelta(days=w)).isoformat()
    line(f"  last {w} days (run_on > {lo})", [r for r in rows if (r.get("run_on") or "")[:10] > lo])

print("\n== composition: rate by family, before vs after the GATE's first row ==")
fam = collections.defaultdict(lambda: [[0, 0], [0, 0]])
for r in rows:
    k = r.get("kc4_pass")
    if not isinstance(k, bool) or not gate_start:
        continue
    j = 1 if (r.get("run_on") or "") >= gate_start else 0
    fam[r.get("family")][j][0] += 1
    fam[r.get("family")][j][1] += k
for f, ((n0, p0), (n1, p1)) in sorted(fam.items(), key=lambda kv: -(kv[1][0][0] + kv[1][1][0])):
    print(f"  {f}: before n {n0} rate {round(p0 / n0, 3) if n0 else None} | after n {n1} rate {round(p1 / n1, 3) if n1 else None}")
# reweight: after-rows' family rates at before-rows' family mix
num = den = 0
for f, ((n0, p0), (n1, p1)) in fam.items():
    if n0 and n1:
        num += n0 * (p1 / n1)
        den += n0
print(f"after-era rate at the before-era family mix (families present in both): {round(num / den, 4) if den else None}")

print("\n== repeats ==")
sid = collections.Counter(r.get("strategy_id") for r in rows if isinstance(r.get("kc4_pass"), bool))
print(f"distinct strategy_id {len(sid)}; judged more than once {sum(1 for v in sid.values() if v > 1)}")
