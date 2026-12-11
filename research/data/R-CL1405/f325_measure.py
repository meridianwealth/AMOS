import json, sys, collections
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A5")
from adaptive_apex.testing import forward_holds as fh
from adaptive_apex.research import screening_stage as ss
root = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
b = json.load(open(root + r"\data\prospecting\screen_buckets.json", encoding="utf-8"))
exp = [v for v in b["verdicts"] if v["bucket"]=="approved" and v.get("valid_until") and v["valid_until"] < "2026-12-11"]
reg = ss.read_register(root + r"\data\compliance\screening_register.jsonl")
uni = fh._universe(root)
c = collections.Counter(); ex = {}
for v in exp:
    spec = uni.get(v["instrument"], {})
    s = ss.resolve(v["instrument"], spec, register=reg, research_only=spec.get("_class")=="research_only")
    c[(s.status, s.source, spec.get("_class"))] += 1
    ex.setdefault((s.status, s.source), (v["instrument"], s.detail[:160]))
print(c); print(json.dumps({str(k): v for k, v in ex.items()}, indent=1))
print("sample verdict:", json.dumps(exp[0])[:500])
