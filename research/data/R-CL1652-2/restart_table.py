"""Tables for R-CL1652-2 section 7 from artifacts/R-CL1652-2/restart_gate.json (session A2). Read-only.
Run: py -3.14 research/data/R-CL1652-2/restart_table.py"""
import json, pathlib
d = json.loads(pathlib.Path("artifacts/R-CL1652-2/restart_gate.json").read_text(encoding="utf-8"))
P = d["per_seed"]; S = list(P)
def rng(f):
    v = [f(P[s]) for s in S]
    v = [x for x in v if x is not None]
    if not v: return "-"
    lo, hi = min(v), max(v)
    return f"{lo:.3f}" if lo == hi else f"{lo:.3f}-{hi:.3f}"
def rngi(f):
    v = [f(P[s]) for s in S]
    v = [x for x in v if x is not None]
    return "-" if not v else (str(min(v)) if min(v) == max(v) else f"{min(v)}-{max(v)}")
print("validity (a):")
for lam in ("0.222", "1.15"):
    for rho in ("1.0", "1.25"):
        k = f"lam{lam}|rho{rho}"
        print(f" lam {lam} rho {rho} fixed-start meets:", {c: rng(lambda p, c=c: p[k]["fixed_start_P_meets_ever"][c]) for c in ("0.35","0.2","0.1","0.05")})
    k = f"lam{lam}|rho1.0"
    print(f" lam {lam} W0 RB works {rng(lambda p: p[k]['RB']['P_works_ever'])} harms {rng(lambda p: p[k]['RB']['P_harms_ever'])} any step {rng(lambda p: p[k]['RB']['P_step_ever'])}; adv works {rng(lambda p: p[k]['RB_adv']['P_works_ever'])} harms {rng(lambda p: p[k]['RB_adv']['P_harms_ever'])}")
print("RED (b): RA floor within 4wk of first step, lam 1.15 rho 5:", rng(lambda p: p["lam1.15|rho5.0"]["RA"]["floor_within_4wk_of_first_step_of_stepped"]),
      "| RB same:", rng(lambda p: p["lam1.15|rho5.0"]["RB"]["floor_within_4wk_of_first_step_of_stepped"]))
for lam in ("0.222", "1.15"):
    print(f"\nlam {lam}: rho | RB first step by 52/104/156 | RB median 1st/2nd step wk | RB final c=0.35/0.20/0.10/0.05 | RB ctrl share | RA step by 156 | RA final at floor")
    for rho in ("1.0","1.25","1.5","2.0","3.0","5.0","10.0"):
        k = f"lam{lam}|rho{rho}"; g = lambda p: p[k]["RB"]; a = lambda p: p[k]["RA"]
        by = "/".join(rng(lambda p, w=w: g(p)["P_first_step_by"][w]) for w in ("52","104","156"))
        md = rngi(lambda p: g(p)["median_first_step_week_of_stepped"]) + " / " + rngi(lambda p: g(p)["median_second_step_week_of_stepped"])
        fc = "/".join(rng(lambda p, t=t: g(p)["final_c"][t]) for t in ("0.35","0.2","0.1","0.05"))
        print(f" {rho} | {by} | {md} | {fc} | {rng(lambda p: g(p)['mean_control_share'])} | {rng(lambda p: a(p)['P_first_step_by']['156'])} | {rng(lambda p: a(p)['final_c']['0.05'])}")
    k = f"lam{lam}|rhoWr"
    print(f" Wr: RB harms by 104 {rng(lambda p: P[p]['RB']['P_harms_by_104'] if False else p[k]['RB']['P_harms_by_104'])}, RB step in first year {rng(lambda p: p[k]['RB']['P_step_in_first_year'])}, RA step in first year {rng(lambda p: p[k]['RA']['P_step_in_first_year'])}, RB below ever {rng(lambda p: p[k]['RB']['P_below_ever'])}")
