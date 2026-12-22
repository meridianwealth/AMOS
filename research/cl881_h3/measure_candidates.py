"""F231 hand #3: how often would the door ASK about a break-tested cluster?

For door rows CL-1034 onward: the row's first backticked path (the owner
module, the door's own rule) against the `files` of every cluster that
registered a break test in the live lens record. Read-only.
"""
import ast, json, os, re, sys, collections
LIVE = sys.argv[1]; VAULT = sys.argv[2]
rows = [json.loads(l) for l in open(os.path.join(LIVE, "data/research/break_tests.jsonl"), encoding="utf-8") if l.strip()]
tested = {r["test_id"].split("#")[0] for r in rows if r["kind"] == "prescribed"}
src = open("tools/fold_clusters.py", encoding="utf-8").read()
tree = ast.parse(src)
files = {}
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and any(k.arg == "key" for k in node.keywords):
        kw = {k.arg: k.value for k in node.keywords}
        try:
            key = ast.literal_eval(kw["key"]); fs = ast.literal_eval(kw.get("files", ast.Constant(())))
        except Exception:
            continue
        files[key] = set(fs)
text = open(os.path.join(VAULT, "05-build/open-items.md"), encoding="utf-8", errors="replace").read()
fr = [(int(n), b) for n, b in re.findall(r"^\|\s*\*\*CL-(\d+)\*\*\s*\|(.*)$", text, re.M) if int(n) >= 1034]
asked = 0; per = collections.Counter(); ncand = []
for n, b in fr:
    cells = b.split(" | ")
    where = cells[1] if len(cells) > 1 else ""
    m = re.search(r"`([^`]+)`", where)
    if not m:
        continue
    owner = m.group(1).split()[0]
    c = [k for k in tested if owner in files.get(k, ())]
    if c:
        asked += 1; ncand.append(len(c)); per.update(c)
print(f"tested clusters: {len(tested)} (with a files list: {sum(1 for k in tested if files.get(k))})")
print(f"door rows CL-1034+: {len(fr)}; the door would ASK on {asked}; candidates per ask: {dict(collections.Counter(ncand))}")
print("most asked:", per.most_common(8))
