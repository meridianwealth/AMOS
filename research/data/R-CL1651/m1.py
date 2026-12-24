"""R-CL1651-1 step 1 measurement (session A2, 2026-12-24): read-only over the LIVE tree's stores.
Per strategy with a paper path in data/tester/t1_state.jsonl: its interval (from the forward
registry / pass rows), bar returns (forward_exposure.bar_returns), span, own-calendar q, per-bar
Sharpe, lag-1 autocorrelation, and whether a fabric hand_off LOOK names it. No clock: ON is fixed."""
import json, math, sys, statistics
from pathlib import Path
LIVE = Path(sys.argv[1])
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.testing.forward_exposure import bar_returns, score_from_path, bar_path
from adaptive_apex.testing.forward_registry import read as read_registry

def jl(p):
    out = []
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try: out.append(json.loads(line))
                except Exception: pass
    return out

state = jl(LIVE / "data/tester/t1_state.jsonl")
by = {}
for r in state:
    by.setdefault(str(r.get("strategy_id")), []).append(r)
reg = read_registry(LIVE)
live_ids = {str(r.get("strategy_id")) for r in reg.live}
interval = {}
for r in reg.live:
    interval[str(r.get("strategy_id"))] = r.get("interval") or (r.get("spec") or {}).get("interval")
handoff = set()
with open(LIVE / "data/prospecting/fabric_ledger.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if '"hand_off"' in line and '"LOOK"' in line:
            try: e = json.loads(line)
            except Exception: continue
            if e.get("stage") == "hand_off" and e.get("strategy_id"):
                handoff.add(str(e["strategy_id"]))
print(f"paper strategies {len(by)}; live registry {len(live_ids)}; hand_off LOOK ids {len(handoff)}; "
      f"paper AND hand_off {len(set(by) & handoff)}")
rows = []
for sid, rs in sorted(by.items()):
    path = bar_path(rs, sid)
    rets = [x for _, x in bar_returns(rs, sid)]
    sc = score_from_path(path, weight=1.0)
    n = len(rets)
    if n >= 3:
        m = statistics.fmean(rets); sd = statistics.stdev(rets)
        rho = sc.get("rho1")
    else:
        m = sd = rho = None
    rows.append((sid, interval.get(sid), sid in live_ids, sid in handoff, n,
                 path[0][0][:10] if path else None, path[-1][0][:10] if path else None,
                 sc.get("returns_per_year"), (m / sd if sd else None), rho))
print("sid | interval | live | handoff | n_bar_returns | first | last | q | SR_per_bar | rho1")
for r in rows:
    print(" | ".join("" if v is None else (f"{v:.4f}" if isinstance(v, float) else str(v)) for v in r))
ns = [r[4] for r in rows]
print(f"bar returns per strategy: min {min(ns)} median {statistics.median(ns)} max {max(ns)}")
ints = {}
for r in rows: ints[r[1]] = ints.get(r[1], 0) + 1
print("intervals:", ints)
rh = [r[9] for r in rows if isinstance(r[9], float) and r[4] >= 20]
if rh: print(f"rho1 over {len(rh)} strategies with >=20 returns: median {statistics.median(rh):.3f}, "
             f"q25 {sorted(rh)[len(rh)//4]:.3f}, q75 {sorted(rh)[3*len(rh)//4]:.3f}")

# ---- the empirical-Bayes prior the cross-section implies (method of moments, James-Stein form)
ms, ses, ns_eb = [], [], []
VOID = set(reg.void_record()) if hasattr(reg, "void_record") else set()
print(f"void ids excluded from the EB estimate (config/void_evidence.yaml via the registry view): {sorted(VOID)}")
for sid, rs in sorted(by.items()):
    if sid in VOID:
        continue
    rets = [x for _, x in bar_returns(rs, sid)]
    if len(rets) >= 20:
        m = statistics.fmean(rets); s = statistics.stdev(rets)
        ms.append(m); ses.append(s * s / len(rets)); ns_eb.append(len(rets))
vm = statistics.variance(ms); noise = statistics.fmean(ses)
tau2 = vm - noise
print(f"EB over {len(ms)} paper strategies (>=20 bar returns): variance of per-strategy means {vm:.3e}, "
      f"mean sampling variance {noise:.3e}, tau^2 = {tau2:.3e} "
      f"({'NON-POSITIVE: the spread of paper means is no wider than noise' if tau2 <= 0 else 'positive'})")
print(f"grand mean of per-strategy daily means {statistics.fmean(ms)*1e4:.2f} bp; "
      f"median per-strategy (mean / its se) {statistics.median([m / math.sqrt(v) for m, v in zip(ms, ses)]):.3f}")
sd_bar = statistics.median([math.sqrt(v * n) for v, n in zip(ses, ns_eb)])
print(f"median per-bar sd (non-void) {sd_bar:.4f}")
for sr_ann in (0.5, 1.0, 2.0):
    tau = sr_ann * sd_bar / math.sqrt(252)      # a prior spread of true means equal to this annual Sharpe
    for n in (21, 42, 63, 252):
        b = tau * tau / (tau * tau + sd_bar * sd_bar / n)
        print(f"  prior spread = annual Sharpe {sr_ann}: shrink factor tau^2/(tau^2+s^2/n) at n={n} -> {b:.3f}")
