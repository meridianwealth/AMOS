"""R-CL1548 step 1: the pilot's noise. Per model on RP-REVIEW-3: findings per case by severity, how
many cases had a HIGH, and whether a HIGH fell on the keyed defect. A blocking review on HIGH would
stop every case with a HIGH; this counts how many of those were on the real defect. Read-only."""
import json, pathlib, re, ast
ROOT = pathlib.Path(__file__).resolve().parents[3]
D = ROOT / "artifacts" / "cl616_role_replays"
LINE = re.compile(r"^\s*(HIGH|MEDIUM|LOW)\s*\|", re.M)
out = {}
for p in sorted(D.glob("2026-11-12_reviewer_at_submit_*_2.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    per = []
    for c in d["cases"]:
        sev = LINE.findall(c.get("reply") or "")
        per.append({"case": c["case"], "passed": bool(c["passed"]),
                    "HIGH": sev.count("HIGH"), "MEDIUM": sev.count("MEDIUM"), "LOW": sev.count("LOW")})
    out[d["model_requested"]] = {"cases": per,
        "cases_with_high": sum(1 for x in per if x["HIGH"]),
        "cases_with_high_that_hit": sum(1 for x in per if x["HIGH"] and x["passed"]),
        "findings_total": sum(x["HIGH"] + x["MEDIUM"] + x["LOW"] for x in per)}
cases = json.loads((D / "RP-REVIEW-3_cases.json").read_text(encoding="utf-8"))
out["keyed_cls"] = {c["commit"][:10]: c["cls"] for c in cases["cases"]}
print(json.dumps(out, indent=1))
