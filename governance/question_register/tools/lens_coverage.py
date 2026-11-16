#!/usr/bin/env python3
"""Re-score lens coverage across all register questions (existing + LF families).
Usage: py -3.14 governance/question_register/tools/lens_coverage.py [--write]
Flags any lens below policy: >=10 questions and a dedicated family.
Keyword-based, so it undercounts paraphrases: use it as a ranking, not proof."""
import collections, json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
idx = json.loads((R / "index.json").read_text(encoding="utf8"))
qs = []
for f in idx["families"]:
    qs += [(f["id"], q["text"]) for q in json.loads((R / f["file"]).read_text(encoding="utf8"))["questions"]]
for g in idx["existing_groups"]:
    qs += [(g["group"], q["text"]) for q in json.loads((R / g["file"]).read_text(encoding="utf8"))["questions"]]
rows, flags = [], []
for l in idx["lens_coverage"]:
    rx = re.compile(l["pattern"], re.I)
    hits = collections.Counter(fam for fam, t in qs if rx.search(t))
    n = sum(hits.values())
    l["total_questions"], l["families"] = n, dict(hits.most_common(6))
    ok = n >= 10 and bool(l.get("dedicated_family"))
    rows.append((n, len(hits), l["lens"], l.get("dedicated_family"), "OK" if ok else "BELOW POLICY"))
    if not ok:
        flags.append(l["lens"])
for r in sorted(rows):
    print(f"{r[0]:4d} q {r[1]:3d} fam  {r[4]:12s} {r[2]}  [{r[3]}]")
print(f"{len(qs)} questions scored across {len(idx['families'])} LF families + {len(idx['existing_groups'])} existing groups.")
print("Below policy: " + (", ".join(flags) if flags else "none"))
if "--write" in sys.argv:
    (R / "index.json").write_text(json.dumps(idx, indent=1, ensure_ascii=False), encoding="utf8")
sys.exit(1 if flags else 0)
