"""CL-1413 break test. Read-only. Usage:
py -3.14 research/data/R-CL1413/break_test.py <live tree root>

(1) The obvious fix: strip creation-refused instruments from bucket_of before
    quota_rows. Shown wrong: the rows vanish with no record of why, and the
    stripped instrument folds under "unbucketed", changing that bucket.
(2) AST walk of scripts/loop_background.py: every quota member list is built
    by ha.quota_members, and the quota hunt_plan writes is the split one.
"""
import ast, json, os, sys
root = sys.argv[1]
sys.path.insert(0, os.getcwd())
from adaptive_apex.research import hunt_allocation as ha
from adaptive_apex.research import screening_stage as ss
from adaptive_apex.prospecting import family_coverage as fc
cut = json.load(open(os.path.join(root, "data/prospecting/bucket_cut_v1.json"), encoding="utf-8"))
bo = dict(cut["bucket_of"])
reg = ss.read_register(os.path.join(root, ss.REGISTER))
prog = os.path.join(root, "data/loop_state/bg_progress.jsonl")
fams = sorted({f for f, _ in fc.coverage_matrix(prog, bucket_of=bo)})
ok = {s: ss.resolve(s, {}, register=reg).creation_allowed for s in bo}
before = ha.quota_rows(prog, bucket_of=bo, effects=fams, odds={}, spent=set())
stripped = {s: b for s, b in bo.items() if ok[s]}
obvious = ha.quota_rows(prog, bucket_of=stripped, effects=fams, odds={}, spent=set())
built = ha.split_quota(before, bucket_of=bo, queued=sorted(ok.items()))
print("(1) families", len(fams), "| as found: rows", len(before[0]),
      "| obvious fix: rows", len(obvious[0]), "report keys", sorted(obvious[1]),
      "-> no 'unreachable' key: the dropped pairs leave no trace")
print("    obvious fix rows:", [(r['family'], r['bucket']) for r in obvious[0]], "(produced by the refold: the coverage matrix itself moved)")
print("    built: owed", built[1]["owed"], "unreachable", built[1]["unreachable_count"],
      "reason e.g.", built[1]["unreachable"][0]["why"] if built[1]["unreachable"] else None)
print("    obvious fix refolds", sum(1 for s in bo if not ok[s]),
      "refused instrument(s) under 'unbucketed'")
src = open("scripts/loop_background.py", encoding="utf-8").read()
tree = ast.parse(src)
fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "hunt_plan")
calls = [n.func.attr for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
comps = [ast.unparse(n)[:90] for n in ast.walk(tree) if isinstance(n, ast.ListComp) and "bucket_of.get" in ast.unparse(n)]
order = [c for c in calls if c in ("quota_rows", "split_quota", "build_plan", "quota_members")]
print("(2) hunt_plan call order:", order)
print("    list comprehensions over bucket_of.get anywhere in the file:", comps or "none")
