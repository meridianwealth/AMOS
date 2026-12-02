"""CL-801 station-1 measurement (session A3, 2026-12-02). Read-only on the live
tester stores; writes only its own JSON beside this file.

For every strategy in t2_status.json: the paper twin's class figure a side, the
registry RATE a side (cost_dial, size-invariant by contract), the schedule's
earliest effective_from / recorded_at, the strategy's first and last paper bar,
the paper fills, and the equity factor the fills would move by if the rate
replaced the class figure (the exact multiplicative identity of step_paper:
entry x 1/(1+c), exit x (1-c))."""
import json, sys, collections, pathlib, datetime as dt
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS, asset_class_of

LIVE = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(
    r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
T2 = json.loads((LIVE / "data/tester/t2_status.json").read_text(encoding="utf-8"))
reg_rows = {}
for ln in (LIVE / "data/tester/registry.jsonl").read_text(encoding="utf-8").splitlines():
    if ln.strip():
        r = json.loads(ln); reg_rows[r["strategy_id"]] = r
creg = build_default_registry()
fills = collections.defaultdict(list)
first_bar, last_bar = {}, {}
with open(LIVE / "data/tester/telemetry.jsonl", encoding="utf-8") as fh:
    for ln in fh:
        if '"strategy_id"' not in ln:
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        sid = r.get("strategy_id")
        if not sid:
            continue
        d = str(r.get("decided_on") or "")[:10]
        if d:
            first_bar[sid] = min(first_bar.get(sid, d), d)
            last_bar[sid] = max(last_bar.get(sid, d), d)
        if r.get("shape") == "trade" and r.get("fills"):
            f = r["fills"][0]
            fills[sid].append({"date": str(f.get("date"))[:10], "side": f.get("side"),
                               "explicit": (r.get("shortfall") or {}).get("explicit")})
out = {"as_of": T2.get("as_of"), "rows": {}}
for sid, row in sorted(T2["status"].items()):
    c = row.get("cost") or {}
    dial = c.get("dial") or {}
    dep = c.get("deployed") or {}
    ins = (reg_rows.get(sid) or {}).get("instrument") or dial.get("instrument")
    try:
        cls = asset_class_of(ins)
    except Exception as exc:  # report, never guess
        cls = f"?{exc}"
    cls_side = SIDE_COST_BY_CLASS.get(cls)
    cls_side_bps = None if cls_side is None else cls_side * 1e4
    rate_side = None if dial.get("dial_bps") is None else dial["dial_bps"] / 2.0
    scheds = [s for s in creg.schedules if s.instrument_id == dial.get("matched_as", ins)]
    eff = min((str(s.effective_from)[:10] for s in scheds), default=None)
    rec = min((str(s.recorded_at)[:10] for s in scheds), default=None)
    f = fills.get(sid, [])
    rec_row = {
        "instrument": ins, "class": cls, "state": row.get("state"),
        "class_side_bps": cls_side_bps, "registry_rate_side_bps": rate_side,
        "dial_resolved": dial.get("resolved"), "schedule": dial.get("schedule"),
        "schedule_effective_from_min": eff, "schedule_recorded_at_min": rec,
        "deployed_state": dep.get("state"), "deployed_notional_usd":
            (dep.get("dial_at_deployed") or {}).get("notional_usd"),
        "first_paper_day": first_bar.get(sid), "last_paper_day": last_bar.get(sid),
        "n_fills": len(f),
        "fills_before_schedule_effective": sum(1 for x in f if eff and x["date"] < eff),
        "fills_before_schedule_recorded": sum(1 for x in f if rec and x["date"] < rec),
    }
    if cls_side_bps is not None and rate_side is not None and f:
        # each fill moves equity by (1+c_cls)/(1+c_reg) on a buy, (1-c_reg)/(1-c_cls) on a sell;
        # first-order: exp(n * (c_cls - c_reg)). Exact product over the fills by side.
        fac = 1.0
        cc, cr = cls_side_bps / 1e4, rate_side / 1e4
        for x in f:
            s = str(x.get("side") or "").lower()
            fac *= (1 + cc) / (1 + cr) if s.startswith("b") else (1 - cr) / (1 - cc)
        rec_row["equity_factor_rate_vs_class"] = round(fac, 6)
    out["rows"][sid] = rec_row
(HERE / "measure_cl801.out.json").write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
for sid, r in out["rows"].items():
    print(f"{sid:20s} {str(r['instrument']):14s} {str(r['state'])[:10]:10s} cls={r['class_side_bps']!s:6.6s} "
          f"reg={r['registry_rate_side_bps']!s:8.8s} eff={r['schedule_effective_from_min']} rec={r['schedule_recorded_at_min']} "
          f"paper={r['first_paper_day']}..{r['last_paper_day']} fills={r['n_fills']} pre_eff={r['fills_before_schedule_effective']} "
          f"pre_rec={r['fills_before_schedule_recorded']} fac={r.get('equity_factor_rate_vs_class')}")
