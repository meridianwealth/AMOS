"""R-CL1548 step 1: on the recorded RP-REVIEW-3 pilot (the same 5 real defect-introducing commits,
scored against the line-keyed answer key with a seeded decoy, by run_role_replay), does a TEAM of
reviewers find more than the best one, and how correlated are their misses? Read-only over
artifacts/cl616_role_replays/. No clock, no randomness."""
import json, pathlib, itertools
ROOT = pathlib.Path(__file__).resolve().parents[3]
D = ROOT / "artifacts" / "cl616_role_replays"
runs = {}
for p in sorted(D.glob("2026-11-12_reviewer_at_submit_*_2.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["replay_id"] == "RP-REVIEW-3"
    runs[d["model_requested"]] = {"cost": d["cost_usd"],
                                  "hit": {c["case"]: bool(c["passed"]) for c in d["cases"]}}
cases = sorted(next(iter(runs.values()))["hit"])
out = {"source": [str(p.relative_to(ROOT)).replace("\\", "/") for p in sorted(D.glob("2026-11-12_reviewer_at_submit_*_2.json"))],
       "cases": cases, "per_model": {}, "teams": {}}
for m, r in runs.items():
    out["per_model"][m] = {"found": sum(r["hit"].values()), "of": len(cases), "cost_usd": round(r["cost"], 3),
                           "hits": [c for c in cases if r["hit"][c]]}
for k in (2, 3):
    for team in itertools.combinations(sorted(runs), k):
        found = [c for c in cases if any(runs[m]["hit"][c] for m in team)]
        out["teams"]["+".join(team)] = {"found": len(found), "of": len(cases),
                                         "cost_usd": round(sum(runs[m]["cost"] for m in team), 3)}
out["missed_by_all"] = [c for c in cases if not any(runs[m]["hit"][c] for m in runs)]
print(json.dumps(out, indent=1))
