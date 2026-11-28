"""READ-ONLY: metamorphic relations on the real door functions, synthetic inputs.
Writes nothing. Imports pure research modules only (no loop_background)."""
import math, os, sys, random
REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
import numpy as np
from adaptive_apex.research.robustness_gate import assemble
from adaptive_apex.research.drawdown_limit import calculate
from adaptive_apex.research.monte_carlo import path_risk
from adaptive_apex.research.deflated_sharpe import minimum_track_record_length

SEED = 20260830


def dd_door(dev, paths=300):
    try:
        p95 = path_risk(list(dev), seed=SEED, paths=paths).maxdd_p95
        lim = calculate(list(dev), bootstrap_p95=p95)
        return ("PASSED" if p95 <= lim.binding_loss else "FAILED", p95, lim.binding_loss, lim.binding_source, lim.closed_form_loss)
    except Exception as exc:
        return ("CANNOT_EVALUATE", None, None, type(exc).__name__, str(exc)[:70])


print("=== A. drawdown_envelope: real path_risk + calculate, as judge_survivor wires them")
rng = np.random.default_rng(1)
tally = {}
src = {}
rows = []
for k in range(60):
    mu = rng.uniform(-0.003, 0.003)
    sd = rng.uniform(0.005, 0.04)
    dev = rng.normal(mu, sd, 800)
    st, p95, lim, s, cf = dd_door(dev)
    tally[st] = tally.get(st, 0) + 1
    if st != "CANNOT_EVALUATE":
        src[s] = src.get(s, 0) + 1
    rows.append((mu, sd, st, p95, lim, s, cf))
print("60 random worlds (mean -30..+30 bps/bar, sd 0.5-4%):", tally, "binding source:", src)
worst = [r for r in rows if r[2] == "PASSED"]
worst.sort(key=lambda r: -r[3])
for r in worst[:3]:
    print("  deepest PASSED: mean %.4f sd %.3f p95 dd %.3f limit %.3f source %s closed_form %.3f" % (r[0], r[1], r[3], r[4], r[5], r[6]))
ce = [r for r in rows if r[2] == "CANNOT_EVALUATE"]
if ce:
    print("  CANNOT_EVALUATE example:", ce[0][5], ce[0][6], "| share with mean<=0:", sum(1 for r in ce if r[0] <= 0), "/", len(ce))
base = rng.normal(0.0015, 0.012, 800)
print("  base sample mean %.5f" % base.mean())
for name, x in (("base", base), ("scale x0.1", base * 0.1), ("scale x3", base * 3), ("scale x10", base * 10),
                ("negated", -base), ("duplicated", np.concatenate([base, base])),
                ("crash appended (-60% in 20 bars)", np.concatenate([base, np.full(20, -0.045)]))):
    st, p95, lim, s, cf = dd_door(x)
    print("  MR %-34s -> %s p95=%s limit=%s source=%s %s" % (name, st, None if p95 is None else round(p95, 4), None if lim is None else round(lim, 4), s, cf if st == "CANNOT_EVALUATE" else ""))
st, p95, lim, s, cf = dd_door(base, paths=10000)
print("  default 10,000 paths on base:", st, p95, lim, s, "equal:", p95 == lim)

print()
print("=== B. regime_lag door as assemble() computes it with the cached class dial 0.0")
common = dict(observations=1100, min_track_record=500.0, plateau_passed=True,
              resampled_p95_drawdown=0.1, drawdown_limit=0.2, cost_sr_per_year=0.1,
              family_cost_ceiling=0.3, kc1_pass=True, kc1_ratio=1.2, kc2_pass=True,
              kc2_ratio=0.8, kc3_pass=True)
for hold in (1.0, 2.0, 37.0, 500.0):
    g = assemble(median_lag_bars=0.0, median_hold_bars=hold, **common)
    d = [x for x in g.doors if x.name == "regime_lag"][0]
    print("  dial 0.0 vs hold %-6s -> %s (gate %s)" % (hold, d.state.value, g.state.value))
for lag in (0.0, 1.0, 5.0, 22.0):
    g = assemble(median_lag_bars=lag, median_hold_bars=10.0, **common)
    d = [x for x in g.doors if x.name == "regime_lag"][0]
    print("  threshold sweep: lag %-5s vs hold 10 -> %s" % (lag, d.state.value))

print()
print("=== C. sample_sufficiency: real MinTRL under scale / negate / duplicate")
held = rng.normal(0.0004, 0.012, 1100)


def mintrl(x):
    x = np.asarray(x)
    m = x.mean(); s = x.std(ddof=1)
    sr = m / s
    if sr <= 0:
        return float("inf"), sr
    z = (x - m) / x.std()
    sk = float((z ** 3).mean()); ku = float((z ** 4).mean())
    return minimum_track_record_length(sharpe=sr, threshold=0.0, skewness=sk, kurtosis=ku), sr


for name, x in (("base", held), ("scale x10", held * 10), ("negated", -held), ("duplicated x2", np.concatenate([held, held])),
                ("duplicated x4", np.concatenate([held] * 4))):
    mt, sr = mintrl(x)
    n = len(x)
    print("  MR %-14s n=%5d bar-Sharpe %+.4f MinTRL %s -> %s" % (name, n, sr, "inf" if math.isinf(mt) else round(mt), "PASSED" if n >= mt else "FAILED"))

print()
print("=== D. KC doors: threshold arithmetic via assemble()")
for ratio, p in ((0.99, False), (1.01, True)):
    c2 = dict(common); c2.update(kc1_pass=p, kc1_ratio=ratio)
    g = assemble(median_lag_bars=0.0, median_hold_bars=10.0, **c2)
    d = [x for x in g.doors if x.name == "kc1_risk_gate"][0]
    print("  kc1 ratio %.2f -> %s reason=%r" % (ratio, d.state.value, d.reason))
c3 = dict(common); c3.update(kc3_pass=False)
g = assemble(median_lag_bars=0.0, median_hold_bars=10.0, kc_reason="", **c3)
d = [x for x in g.doors if x.name == "kc3_fragility"][0]
print("  kc3 evaluated-and-failed -> %s value=%s threshold=%s reason=%r" % (d.state.value, d.value, d.threshold, d.reason))
c3.update(kc3_pass=None)
g = assemble(median_lag_bars=0.0, median_hold_bars=10.0, kc_reason="no closed-trade ledger", **c3)
d = [x for x in g.doors if x.name == "kc3_fragility"][0]
print("  kc3 NOT evaluable        -> %s reason=%r" % (d.state.value, d.reason))
