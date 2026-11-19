import sys, json, math
sys.path.insert(0, r"C:/dev/AdaptiveApex/wt-A10")
from adaptive_apex.research.held_book import load_held_book
from adaptive_apex.compliance.shortlist import mean_pairwise_correlation, effective_count
from adaptive_apex.research import family_collinearity as fc
from adaptive_apex.research.detectability import years_to_evidence, T_CRIT_ONE_SIDED_95, T_CRIT_TWO_SIDED_95
LIVE = r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
book, rep = load_held_book(LIVE)
print("admitted", rep["admitted"], "members", len(book), "excluded", len(rep["excluded"]))
for sid, r, w in book:
    print(" ", sid, rep["series"][sid]["instrument"], len(r), round(w, 3))
for k, v in rep["excluded"].items():
    print("  EXCL", k, v[:90])
series = {sid: r for sid, r, w in book}
print("dir(fc):", [n for n in dir(fc) if not n.startswith("_")])
if len(series) >= 2:
    rho = mean_pairwise_correlation(series)
    print("rho_bar", rho, "eff", effective_count(len(series), rho))
print("==== pairwise (date-aligned)")
ids = sorted(series)
for i in range(len(ids)):
    for j in range(i+1, len(ids)):
        a, b = ids[i], ids[j]
        print(" ", a, b, round(mean_pairwise_correlation({a: series[a], b: series[b]}), 3),
              "overlap", len(set(series[a]) & set(series[b])))
# PR / ENB on the common-date matrix
common = sorted(set.intersection(*[set(series[s]) for s in ids]))
print("common dates", len(common), common[0], common[-1])
streams = {s: [series[s][d] for d in common] for s in ids}
names, C, T = fc.correlation_matrix(streams)
ev = fc.eigenvalues(C)
pr = fc.participation_ratio(ev)
w = {sid: wt for sid, r, wt in book}
enb_eq = fc.effective_number_of_bets(ev)
print("PR", round(pr, 3), "ENB(eq principal)", round(enb_eq, 3), "eig", [round(x, 3) for x in ev])
nc = fc.noise_ceiling(len(ids), T, seed=799)
print("noise ceiling", nc)
print("==== instrument breadth, config traded_universe BTC-USD + XRP-USD")
from adaptive_apex.research.held_book import load_research_series
import pathlib
cache = pathlib.Path(LIVE) / "data" / "cache"
inst = {}
for s in ("BTC-USD.CC", "XRP-USD.CC"):
    try:
        rs = load_research_series(s, cache)
        rows = rs.rows
        inst[s] = {rows[k][0]: math.log(rows[k][1] / rows[k-1][1]) for k in range(1, len(rows)) if rows[k-1][1] > 0 and rows[k][1] > 0}
        print(" ", s, rs.symbol, len(rows), rows[0][0], rows[-1][0])
    except Exception as e:
        print(" ", s, "ERR", type(e).__name__, str(e)[:150])
if len(inst) == 2:
    r2 = mean_pairwise_correlation(inst); print("  rho", round(r2, 3), "eff", round(effective_count(2, r2), 3))
    last = sorted(set(inst["BTC-USD.CC"]) & set(inst["XRP-USD.CC"]))[-756:]
    r3 = mean_pairwise_correlation({k: {d: inst[k][d] for d in last} for k in inst})
    print("  rho last 756 common", round(r3, 3), "eff", round(effective_count(2, r3), 3))
print("==== years to evidence")
for B in (1.0, 1.364, 3.713, pr, enb_eq):
    print(f"  B={B:.3f}", " one-sided:", [round(years_to_evidence(s, B, T_CRIT_ONE_SIDED_95), 1) for s in (0.2, 0.3, 0.5, 0.8)],
          " two-sided:", [round(years_to_evidence(s, B, T_CRIT_TWO_SIDED_95), 1) for s in (0.2, 0.3, 0.5, 0.8)])
print("==== break-tests on the held book")
def sub(lo, hi, active=False):
    out = {}
    for s in ids:
        d = {k: v for k, v in series[s].items() if lo <= k <= hi and (not active or v != 0.0)}
        out[s] = d
    try:
        r = mean_pairwise_correlation(out)
        return round(r, 3), round(effective_count(len(ids), r), 3)
    except Exception as e:
        return "NM", str(e)[:60]
print("  active-days only (both nonzero, full):", sub("0000", "9999", True))
for lo, hi, lab in [("2008-09-01","2009-03-31","GFC"),("2020-02-15","2020-04-30","COVID"),("2022-01-01","2022-12-31","2022"),("2023-11-19","2026-11-18","last 3y")]:
    print(f"  {lab}:", sub(lo, hi))
zero = {s: sum(1 for v in series[s].values() if v == 0.0) / len(series[s]) for s in ids}
print("  zero-return share:", {k: round(v, 2) for k, v in zero.items()})
# paper window
print("  paper window 2026-08-30..:", sub("2026-08-30", "9999"))
print("==== ruled statistic (addendum 533 R5, breadth_admission) on the held book")
from adaptive_apex.research import breadth_admission as ba
for lab, lo in (("full common", "0000"), ("last 3300 common", common[-3300]), ("last 756 common", common[-756])):
    st = {s: [series[s][d] for d in common if d >= lo] for s in ids}
    try:
        print(f"  {lab}: n={len(next(iter(st.values())))} erank", round(ba.effective_rank(st), 3),
              "rep", round(ba.representative_rank(st), 3), "clusters", ba.clusters(st))
    except Exception as e:
        print("  ", lab, "ERR", type(e).__name__, str(e)[:150])
print("==== years at ruled-statistic breadths")
for B in (2.7212, 2.8419, 3.0, 3.5, 4.0):
    print(f"  B={B:.3f}", " one-sided:", [round(years_to_evidence(s, B, T_CRIT_ONE_SIDED_95), 1) for s in (0.2, 0.3, 0.5, 0.8)],
          " two-sided:", [round(years_to_evidence(s, B, T_CRIT_TWO_SIDED_95), 1) for s in (0.2, 0.3, 0.5, 0.8)])
print("==== does s*sqrt(B) hold on our streams? (replay Sharpes, IN-SAMPLE, selection-biased: a CHECK of the scaling, not of edge)")
import statistics as stt
win = common[-3300:]
X = {s: [series[s][d] for d in win] for s in ids}
ann = math.sqrt(252)
sh = {s: stt.mean(X[s]) / stt.pstdev(X[s]) * ann for s in ids}
print("  per-member Sharpe:", {k: round(v, 3) for k, v in sh.items()})
eq = [sum(X[s][t] / stt.pstdev(X[s]) for s in ids) / len(ids) for t in range(len(win))]
s_eq = stt.mean(eq) / stt.pstdev(eq) * ann
mean_s = stt.mean(sh.values())
print("  equal-risk book Sharpe", round(s_eq, 3), "| mean single", round(mean_s, 3), "| implied B=(S_book/s_mean)^2", round((s_eq / mean_s) ** 2, 3))
# optimal: s' C^-1 s
names, C, _ = fc.correlation_matrix(X)
import copy
n = len(names); A = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(copy.deepcopy(C))]
for i in range(n):
    p = A[i][i]; A[i] = [x / p for x in A[i]]
    for k in range(n):
        if k != i:
            f = A[k][i]; A[k] = [a - f * b for a, b in zip(A[k], A[i])]
Ci = [row[n:] for row in A]
v = [sh[nm] for nm in names]
s_opt2 = sum(v[i] * Ci[i][j] * v[j] for i in range(n) for j in range(n))
print("  optimal book Sharpe sqrt(s'C^-1 s)", round(math.sqrt(s_opt2), 3), "| implied B", round(s_opt2 / mean_s ** 2, 3))
