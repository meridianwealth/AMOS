"""CL-1204 step 1: replay detector.py over every estate transcript tool call. Prints counts and writes masked
samples (S11: no command is kept whole; any run of 20+ key-like characters is masked)."""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import detector as D
from replay_credential_reads import FOLDERS, masked

def main(out_path):
    calls, hits, per_form = collections.Counter(), collections.Counter(), collections.defaultdict(list)
    shell_calls = 0
    seen = set()
    errors = 0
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
                        if not isinstance(b, dict) or b.get("type") != "tool_use":
                            continue
                        tool, inp = b.get("name"), b.get("input") or {}
                        if tool not in ("Bash", "PowerShell", "Read", "Grep"):
                            continue
                        if b.get("id") in seen:
                            continue
                        seen.add(b.get("id"))
                        calls[tool] += 1
                        try:
                            m = D.judge_call(tool, inp)
                        except Exception as e:
                            errors += 1
                            continue
                        for form, seg in m[:1]:
                            hits[(tool, form)] += 1
                            per_form[form].append({"id": b.get("id"), "at": str(row.get("timestamp") or "")[:19],
                                                   "project": os.path.basename(folder)[19:], "tool": tool,
                                                   "segment": masked(seg)})
    out = {"calls": dict(calls), "errors": errors,
           "hits": {f"{t}|{f}": n for (t, f), n in hits.most_common()}, "items": per_form}
    json.dump(out, open(out_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps({k: out[k] for k in ("calls", "errors", "hits")}, indent=1))

main(sys.argv[1])
