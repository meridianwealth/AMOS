"""R-CL1162 own measurement: for each of the registry's 11 schedule changes, the
verdicts on that instrument recorded BEFORE the change took effect, in the tester
registry and the creation passes (live tree, read-only), and whether each row
carries a cost or edge figure to reprice it. Run from wt-A6; reads the live tree."""
import json, sys
LIVE = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/"
hist = json.load(open("research/data/R-CL1162/schedule_history.json"))["changed"]
def rows(p):
    out = []
    for l in open(LIVE + p, encoding="utf-8", errors="replace"):
        l = l.strip().strip("\x00")
        if l:
            try: out.append(json.loads(l))
            except ValueError: pass
    return out
tester = rows("data/tester/registry.jsonl"); passes = rows("data/loop_state/bg_passes.jsonl")
def base(sym): return sym.split(".")[0].replace("-", "").upper()
res = []
for key, vers in hist.items():
    inst = key.split("|")[0]
    for v in vers[1:]:
        eff = v["effective_from"]
        t = [r for r in tester if base(str(r.get("instrument", ""))) == base(inst) and str(r.get("verified_on", "")) < eff]
        p = [r for r in passes if base(str(r.get("instrument", ""))) == base(inst) and str(r.get("run_on", "")) < eff]
        res.append(dict(key=key, version=v["version"], effective_from=eff, notice_days=v["notice_days"],
                        tester_admitted_before=len(t), creation_passes_before=len(p),
                        tester_ids=[r.get("strategy_id") for r in t][:6]))
cost_fields = sorted({k for r in passes + tester for k in r if any(w in k.lower() for w in ("cost", "edge", "bps", "fee"))})
print(json.dumps(dict(changes=res, cost_or_edge_fields_in_rows=cost_fields,
    tester_rows=len(tester), pass_rows=len(passes)), indent=1))
