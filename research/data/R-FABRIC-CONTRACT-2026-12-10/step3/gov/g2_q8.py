"""C-G2/Q8: every instrument that reached testing/paper/live: earliest dated Sharia PASS vs the move date. Read-only."""
import json, re, sys, collections
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A6")
D = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data"
from adaptive_apex.compliance.equity_screen import TABLE
def norm(s): return re.sub(r"\.(US|CC|FOREX)$", "", s.upper())
reg = [json.loads(l) for l in open(D + r"\tester\registry.jsonl", encoding="utf-8") if l.strip()]
# paper start: first t1_state row with a last_date per strategy
t1 = {}
for l in open(D + r"\tester\t1_state.jsonl", encoding="utf-8", errors="replace"):
    l = l.strip().strip("\x00")
    if not l: continue
    try: r = json.loads(l)
    except ValueError: continue
    if r.get("last_date") and r["strategy_id"] not in t1: t1[r["strategy_id"]] = r["last_date"]
passes = collections.defaultdict(list); fails = collections.defaultdict(list)
for l in open(D + r"\compliance\screening_register.jsonl", encoding="utf-8"):
    if not l.strip(): continue
    r = json.loads(l)
    (passes if r["verdict"] == "PASS" else fails)[norm(r["instrument"])].append((r["screened_on"], "screening_register " + r["verdict"] + (" ratification" if r.get("kind") else "")))
for v in json.load(open(D + r"\prospecting\screen_buckets.json", encoding="utf-8"))["verdicts"]:
    if v["bucket"] == "approved": passes[norm(v["instrument"])].append((v["screened_on"], "screen_buckets approved (current verdict only)"))
    elif v["bucket"].startswith("rejected"): fails[norm(v["instrument"])].append((v["screened_on"], "screen_buckets " + v["bucket"]))
for row in TABLE:
    if row[3] == "PASS":
        m = re.search(r"(20\d\d-\d\d-\d\d)", row[4])
        passes[norm(row[0])].append((m.group(1) if m else "UNDATED", "equity_screen.TABLE: " + row[4][:70]))
for l in open(D + r"\compliance\review_queue.jsonl", encoding="utf-8"):
    if l.strip():
        r = json.loads(l); passes[norm(r.get("instrument") or r["asset"])].append((r["admitted_on"], "review_queue admitted"))
viol, ok, undated = [], [], []
for r in reg:
    inst = norm(r["instrument"]); move = r["verified_on"]; paper = t1.get(r["strategy_id"])
    dated = sorted(d for d, _ in passes[inst] if d != "UNDATED")
    first = dated[0] if dated else None
    line = (r["strategy_id"], r["instrument"], "testing", move, "paper", paper, "first PASS", first,
            [s for d, s in sorted(passes[inst])][:3], "FAILs", fails[inst][:2])
    if first is None:
        (undated if passes[inst] else viol).append(line)
    elif first > move:
        viol.append(line)
    else: ok.append(line)
print("strategies", len(reg), "instruments", len({r["instrument"] for r in reg}), "with paper start", len(t1))
print("PASS dated on/before testing move:", len(ok)); print("PASS only undated:", len(undated))
print("VIOLATIONS (no PASS, or first PASS after move):", len(viol))
for v in viol: print("  V", v)
for v in undated: print("  U", v)
print("instruments with a FAIL on record among ok:", [(o[1], o[-1]) for o in ok if o[-1]])
