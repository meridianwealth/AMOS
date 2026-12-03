"""R-CL973-1 step 1 again (session A3, 2026-12-03): option (e)'s error MEASURED where both rosters exist.
The panel's two breadth inputs (participation, rho_proxy) are computed by the panel's own `compute_rows` over the
held price cache twice: once on the point-in-time roster (`SP500Membership.members_on`, as the live panel does) and
once on today's roster carried back (option e). Read-only; reads held pages and the frozen price cache."""
import json, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors import index_membership as IM
from adaptive_apex.runtime import cross_asset_panel as CP
from adaptive_apex.runtime import cross_asset_regime as CR

LIVE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
CACHE = LIVE / "artifacts/breadth_pit_cache"
held = {IM.CHANGES_PAGE: CACHE / "_wikitext/Historical_components_of_the_SandP_500.wikitext",
        IM.CURRENT_PAGE: CACHE / "_wikitext/List_of_SandP_500_companies.wikitext"}
opener = lambda name: held[name].read_text(encoding="utf-8")
m = IM.SP500Membership(IM.fetch_current(opener), IM.fetch_changes(opener))
current = frozenset(IM.fetch_current(opener))

prices = {}
for p in CACHE.glob("*.json"):            # scripts/rebuild_breadth_pit.py load_prices, same rule
    d = json.loads(p.read_text(encoding="utf-8"))
    if d and "__error__" not in d:
        prices[p.stem.replace("_", ".")] = d
dates = sorted({d for s in prices.values() for d in s if d >= m.horizon})
ma = {t: CP.moving_averages(s) for t, s in prices.items()}
pit = CP.compute_rows(prices, m.members_on, dates, vix={}, vxv={}, curve={}, ma=ma)
surv = CP.compute_rows(prices, lambda d: current, dates, vix={}, vxv={}, curve={}, ma=ma)
common = sorted(set(pit) & set(surv))

def q(xs, f):
    return CR._quantile(sorted(xs), f)
fit = [d for d in common if d <= CP.FIT_SPAN_END]
thr = {"participation": q([pit[d]["participation"] for d in fit], 0.70),
       "rho_proxy": q([pit[d]["rho_proxy"] for d in fit], 0.80)}
WINDOWS = {"2011-08 debt ceiling": ("2011-07-25", "2011-10-31"), "2015-08 China": ("2015-08-17", "2015-09-30"),
           "2018-02 Volmageddon": ("2018-02-01", "2018-02-28"), "2018-12 selloff": ("2018-12-01", "2019-01-04"),
           "2020-03 COVID": ("2020-02-20", "2020-04-30"), "2022 bear": ("2022-01-03", "2022-10-31")}

def block(days):
    o = {"bars": len(days)}
    for c in ("participation", "rho_proxy"):
        diff = [surv[d][c] - pit[d][c] for d in days]
        flips = sum((surv[d][c] >= thr[c]) != (pit[d][c] >= thr[c]) for d in days)
        o[c] = {"mean_diff_surv_minus_pit": round(st.mean(diff), 5) if diff else None,
                "max_abs_diff": round(max(map(abs, diff)), 5) if diff else None,
                "threshold_side_flips": flips}
    o["names_mean"] = {"pit": round(st.mean(pit[d]["names"] for d in days), 1) if days else None,
                       "survivor": round(st.mean(surv[d]["names"] for d in days), 1) if days else None}
    return o

out = {"horizon": m.horizon, "price_series": len(prices), "current_roster": len(current),
       "comparable_bars": len(common), "first": common[0], "last": common[-1],
       "thresholds_fitted_on_pit_to": CP.FIT_SPAN_END, "thresholds": thr,
       "all": block(common),
       "by_distance_back": {f"{y0}-{y1}": block([d for d in common if str(y0) <= d[:4] <= str(y1)])
                            for y0, y1 in ((2011, 2014), (2015, 2018), (2019, 2022), (2023, 2026))},
       "stress_windows": {k: block([d for d in common if a <= d <= b]) for k, (a, b) in WINDOWS.items()}}
Path(__file__).with_suffix(".out.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
print(json.dumps(out, indent=1))
