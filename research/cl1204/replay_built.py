"""CL-1204 results leg (reported, not gating): the BUILT rule (credential_law.judge_call) over every estate
transcript tool call, scored against step 1's hand labels (replay_v3.json ids). Prints counts and masked new
matches only (S11)."""
import collections, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from adaptive_apex.governance import credential_law as CL
from replay_credential_reads import FOLDERS, masked
v3 = json.load(open(os.path.join(HERE, "replay_v3.json"), encoding="utf-8"))
FALSE = {("py_store", "2026-11-12"), ("py_store", "2026-12-10"), ("py_store", "2026-12-04"), ("env_dump", "2026-12-09")}
label = {}
for form, items in v3["items"].items():
    for it in items:
        label[it["id"]] = "false" if (form, it["at"][:10]) in FALSE else "true"
seen, hit, new = set(), {}, []
calls = 0
for folder in FOLDERS:
    for path in glob.glob(os.path.join(folder, "**", "*.jsonl"), recursive=True):
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"tool_use"' not in line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                content = (row.get("message") or {}).get("content")
                if not isinstance(content, list):
                    continue
                for b in content:
                    if not isinstance(b, dict) or b.get("type") != "tool_use" or b.get("id") in seen:
                        continue
                    seen.add(b.get("id"))
                    tool, inp = b.get("name"), b.get("input") or {}
                    if tool not in ("Bash", "PowerShell", "Read", "Grep"):
                        continue
                    calls += 1
                    m = CL.judge_call(tool, inp if isinstance(inp, dict) else {})
                    if m:
                        hit[b.get("id")] = m[0].segment
                        if b.get("id") not in label:
                            new.append({"at": str(row.get("timestamp") or "")[:16], "project": os.path.basename(folder)[19:],
                                        "tool": tool, "match": m[0].segment,
                                        "masked": masked(inp.get("command") or inp.get("file_path") or inp.get("path") or "")})
t = [i for i, l in label.items() if l == "true"]
f = [i for i, l in label.items() if l == "false"]
print(json.dumps({"calls": calls, "matched": len(hit),
                  "labelled_true_caught": f"{sum(i in hit for i in t)} of {len(t)}",
                  "labelled_false_matched": f"{sum(i in hit for i in f)} of {len(f)}",
                  "true_missed_forms": [hit.get(i) for i in t if i not in hit],
                  "false_matched": [hit[i] for i in f if i in hit],
                  "new_matches": new}, indent=1))
