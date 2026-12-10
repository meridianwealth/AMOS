"""R-CL1262-1 / CL-1228 step 1, read-only: (1) which external audit items does
the register cite, and since when; (2) which OPEN row pairs cite the same
(path, line) locus. Usage: py -3.14 step1_measure.py <vault open-items.md>"""
import re, sys
from collections import defaultdict
sys.path.insert(0, ".")
from adaptive_apex.governance.id_registry import _cells
from adaptive_apex.governance.fault_intake import where_paths

text = open(sys.argv[1], encoding="utf-8").read()
rows = {}
for line in text.splitlines():
    if line.startswith("| **CL-"):
        c = _cells(line)
        m = re.match(r"\*\*CL-(\d+)\*\*", c[0])
        if m:
            rows[int(m.group(1))] = c
print("rows parsed", len(rows), "max", max(rows))
ITEMS = ["K10","L02","B02","I09","H02","L01","I04",
         "FP09","FP11","FP25","FP42","FP43","FP47","E08","E16","E18","FP40","E04","E05","E06","FP05",
         "T15","D03","D13","D15"]
print("\n(1) external items: rows citing each (word match, any cell)")
hit = 0
for it in ITEMS:
    ids = [n for n, c in rows.items() if re.search(rf"(?<![\w-]){it}(?!\w)", " ".join(c[1:6]))]
    hit += bool(ids)
    print(f"  {it:5s} {len(ids):3d} {ids[:8]}")
print(f"  items with >=1 citing row: {hit} of {len(ITEMS)}")
caseish = re.compile(r"(?<![\w-])(FP\d\d|E\d\d|T\d\d|D\d\d|W\d\d\.\d\d)(?!\w)")
cit = [n for n, c in rows.items() if caseish.search(" ".join(c[1:6]))]
print(f"  rows citing any FP/E/T/D/Wnn.nn case id: {len(cit)}; first {min(cit) if cit else None}")
print("  'amos-review-evidence' cited by:", [n for n,c in rows.items() if "amos-review-evidence" in " ".join(c)][:10])

print("\n(2) OPEN rows sharing a cited (path, line) locus")
loc = re.compile(r"`([^`]+\.(?:py|jsonl|json|yaml|csv|md))(?::(\d+))?[^`]*`(?:[^`|]{0,40}?\blines? (\d+))?")
by = defaultdict(set)
openrows = {n: c for n, c in rows.items() if re.match(r"\s*OPEN", c[9] if len(c) > 9 else "")}
print("  open rows", len(openrows))
for n, c in openrows.items():
    blob = " ".join(c[1:5])
    for m in re.finditer(r"`?([\w./-]+\.py)`?(?::| line | lines? )(\d+)", blob):
        by[(m.group(1).split("/")[-1], int(m.group(2)))].add(n)
pairs = {k: sorted(v) for k, v in by.items() if len(v) > 1}
print("  loci cited by >1 open row:", len(pairs))
for k, v in sorted(pairs.items(), key=lambda kv: -len(kv[1]))[:25]:
    print("   ", k, v)
q = defaultdict(set)
for n, c in openrows.items():
    for m in re.finditer(r"`([^`]{25,})`", " ".join(c[1:5])):
        s = m.group(1)
        if not re.search(r"\.(py|md|json|jsonl|yaml|csv)\b", s):
            q[s].add(n)
qp = {k: sorted(v) for k, v in q.items() if len(v) > 1}
print("  backticked code quotes (>=25 chars) in >1 open row:", len(qp))
for k, v in list(qp.items())[:15]:
    print("   ", v, k[:90])

print("\n(3) namespace: bare external-style ids that are ALSO register row ids")
reg_ids = set(re.findall(r"^\|\s*\**([A-Z]{1,2}\d\d)\**\s*\|", text, re.M))
print("  register-style row ids (A00 form) in the vault table(s):", len(reg_ids))
coll = [it for it in ITEMS if it in reg_ids]
print(f"  of the 25 items, ids that are also register row ids: {len(coll)} {coll}")
print("\n(4) rows naming an external source by word")
for w in ["dossier", "Book C", "Trading Edge", "master", "R01 external", "audit V-", "CASE "]:
    ids = [n for n, c in rows.items() if w.lower() in " ".join(c[1:6]).lower()]
    print(f"  {w!r:16s} {len(ids):4d} rows, first CL-{min(ids) if ids else '-'}")
