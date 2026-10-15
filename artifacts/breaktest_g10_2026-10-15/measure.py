"""G10 sequencing break-test, M1-M3, on the scratchpad snapshot. Read-only:
imports the repo's own gate code; writes only beside this file."""
import json, sys, math, random, collections, datetime as dt
from pathlib import Path

REPO = Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(REPO))
from adaptive_apex.testing.containment import contain_cost, FLOOR_N
from adaptive_apex.testing.evidence_sizing import evidence_sizing, MIN_FORWARD_OBS
from adaptive_apex.testing.forward_exposure import bar_path

HERE = Path(__file__).parent
ST = HERE / "stores"
AS_OF = dt.date(2026, 10, 15)
SEEDS = [7151, 7152, 7153]

t2 = json.loads((ST / "t2_status.json").read_text(encoding="utf-8"))["status"]
reg = {}
for ln in (REPO / "data/tester/registry.jsonl").read_text(encoding="utf-8").splitlines():
    if ln.strip():
        r = json.loads(ln); reg[r["strategy_id"]] = r
state_rows = [json.loads(l) for l in (ST / "t1_state.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

fills = collections.defaultdict(list); first = {}
for ln in (ST / "telemetry.jsonl").read_text(encoding="utf-8").splitlines():
    if not ln.strip():
        continue
    r = json.loads(ln); sid = r.get("strategy_id")
    if not sid:
        continue
    d = str(r.get("decided_on") or "")[:10]
    if d and (sid not in first or d < first[sid]):
        first[sid] = d
    if r.get("shape") == "trade" and r.get("fills"):
        fills[sid].append((r["fills"][0]["date"][:10], float(r["shortfall"]["explicit"])))

out = {"as_of": str(AS_OF), "rows": {}}
for sid, row in sorted(t2.items()):
    dep = ((row.get("cost") or {}).get("deployed") or {})
    dad = dep.get("dial_at_deployed") or {}
    allin = dad.get("all_in_round_trip_bps")
    restate = dad.get("per_fill_restatement_bps")
    flat = dad.get("flat_round_trip_bps")
    f = fills.get(sid, [])
    from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS as _S
    _ins = (reg.get(sid) or {}).get("instrument") or ""
    _cls = "fx" if _ins.endswith(".FOREX") else ("crypto" if "-USD" in _ins else "equity")
    cls_now = _S[_cls] * 1e4
    rec = {"instrument": (reg.get(sid) or {}).get("instrument"), "state": row.get("state"),
           "n_fills": len(f), "class_side_bps_now": cls_now, "allin_rt_bps": allin,
           "restate_bps": restate, "flat_rt_bps": flat}
    # ---- M2: fill rate since admission (first telemetry day), Poisson
    if sid in first:
        days = (AS_OF - dt.date.fromisoformat(first[sid])).days
        rate = len(f) / days if days > 0 else 0.0
        rec["days_observed"] = days
        rec["fills_per_30d"] = round(rate * 30, 3)
        need = FLOOR_N - len(f)
        if len(f) > 0:
            # posterior Gamma(n+0.5, days) on the rate (Jeffreys); days to `need` more fills
            qs = []
            rng = random.Random(SEEDS[0])
            for _ in range(4000):
                lam = rng.gammavariate(len(f) + 0.5, 1.0 / days)
                qs.append(rng.gammavariate(need, 1.0 / lam))
            qs.sort()
            rec["days_to_30_fills"] = {"p05": round(qs[200]), "median": round(qs[2000]), "p95": round(qs[3800])}
        else:
            rec["days_to_30_fills"] = None
    # ---- M1: (c) at 30 fills, venue truth = registry
    if allin and restate is not None and cls_now is not None:
        d_fill = allin / 2.0
        class_fill = cls_now + restate          # what T2 sees under K
        reg_fill = d_fill                       # under P/F the twin charges the registry; restatement
                                                # is then the registry's own, so the per-fill IS allin/2
        res = {}
        for name, mu in (("class", class_fill), ("registry", reg_fill)):
            verd = []
            for seed in SEEDS:
                rng = random.Random(seed)
                for w in range(300):
                    sd = 2.0  # bps of per-fill noise (CL-225's leg R level)
                    xs = [mu + rng.gauss(0, sd) for _ in range(FLOOR_N)]
                    c = contain_cost(xs, round_trip_dial_bps=allin)
                    verd.append(bool(c.contained))
            res[name] = round(sum(verd) / len(verd), 4)
        rec["c_contain_rate_at_30"] = res
        rec["class_fill_bps"] = round(class_fill, 4)
        rec["limit_bps"] = round(1.5 * d_fill, 4)
        rec["M1_class_refused"] = res["class"] < 0.05 and res["registry"] > 0.95
    # ---- M3: Z01's evidence reading, as charged vs recharged at registry per side
    path = bar_path(state_rows, sid)
    if len(path) > 1:
        eq = [e for _, e in path]
        rets = [b / a - 1 for a, b in zip(eq, eq[1:]) if a > 0]
        es0 = evidence_sizing(rets)
        rec["Z01_as_charged"] = {"status": es0.status, "n_inf": es0.n_informative, "mean": es0.mean, "t2": round(es0.t_squared, 4), "would_fraction": (0.25 * es0.shrink * es0.full_kelly if es0.mean > 0 else 0.0)}
        if allin:
            reg_side = allin / 2.0 / 1e4
            dates = [d for d, _ in path]
            adj = [1.0] * len(path)
            for fd, c_bps in f:
                k = next((i for i, d in enumerate(dates) if d >= fd), None)
                if k is None:
                    continue
                ratio = (1 - reg_side) / (1 - c_bps / 1e4)
                for i in range(k, len(adj)):
                    adj[i] *= ratio
            eq2 = [e * a for e, a in zip(eq, adj)]
            rets2 = [b / a - 1 for a, b in zip(eq2, eq2[1:]) if a > 0]
            es1 = evidence_sizing(rets2)
            rec["Z01_registry"] = {"status": es1.status, "n_inf": es1.n_informative, "mean": es1.mean, "t2": round(es1.t_squared, 4), "would_fraction": (0.25 * es1.shrink * es1.full_kelly if es1.mean > 0 else 0.0)}
            a0, a1 = rec["Z01_as_charged"]["would_fraction"], rec["Z01_registry"]["would_fraction"]
            rec["Z01_frac_rel_change"] = (round(a1 / a0 - 1, 5) if a0 else None)
            rec["Z01_state_same"] = rec["Z01_as_charged"]["status"] == rec["Z01_registry"]["status"] and ((rec["Z01_as_charged"]["mean"] > 0) == (rec["Z01_registry"]["mean"] > 0))
    out["rows"][sid] = rec

(HERE / "measure_out.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
for sid, r in out["rows"].items():
    print(sid, r["instrument"], "fills", r["n_fills"], "d30", (r.get("days_to_30_fills") or {}).get("median"),
          "p05", (r.get("days_to_30_fills") or {}).get("p05"),
          "| c@30 class/reg", r.get("c_contain_rate_at_30"), "fill", r.get("class_fill_bps"), "lim", r.get("limit_bps"),
          "| Z01 n_inf", (r.get("Z01_as_charged") or {}).get("n_inf"), "frac chg", r.get("Z01_frac_rel_change"), "same", r.get("Z01_state_same"))
