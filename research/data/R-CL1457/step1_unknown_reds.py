"""CL-1457 step 1: the UNKNOWN close reds on the live record, recency, and whether
an owner key is recoverable. Read-only. Run from the repo root:
py -3.14 research/data/R-CL1457/step1_unknown_reds.py <live tree>"""
import collections, json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from adaptive_apex.governance import close_queue as CQ

live = Path(sys.argv[1])
reg = Path("C:/Users/info/Documents/AMOS-vault/05-build/open-items.md").read_text(encoding="utf-8")
open_text = "\n".join(l for l in reg.splitlines()
                      if l.startswith("| **CL-") and l.rstrip().rstrip("|").rstrip().split(" | ")[-1].upper().startswith("OPEN"))
jobs = list(CQ.fold(CQ.read(live / CQ.RECORD_REL)).values())

def when(j):
    for k in ("finished", "finished_at", "t", "submitted"):
        v = getattr(j, k, None)
        if v: return str(v)
    return ""

reads = collections.defaultdict(list)
for j in jobs:
    for c in (j.causes or []):
        if c.get("label") == "UNKNOWN":
            reads[str(c.get("red"))].append((when(j), j.cluster))
def path_of(red): return red.split("::")[0].replace("gate:", "")
def last_session(path):
    out = subprocess.run(["git", "log", "-1", "--format=%H%n%B", "--", path], capture_output=True, text=True).stdout
    m = re.search(r"^Commit-Session:\s*(\S+)", out, re.M)
    return (m.group(1) if m else None), out[:10]

rows = []
for red, rs in reads.items():
    p = path_of(red)
    sess, sha = last_session(p) if Path(p).exists() else (None, "")
    rows.append({"red": red, "readings": len(rs), "closes": len({c for _, c in rs}),
                 "last_read": max(w for w, _ in rs), "exists": Path(p).exists(),
                 "exact_in_open_row": red.split("gate:")[-1] in open_text,
                 "file_in_open_row": p in open_text, "last_commit_session": sess})
rows.sort(key=lambda r: -r["readings"])
n = len(rows)
cnt = collections.Counter
print(f"distinct UNKNOWN reds {n}, readings {sum(r['readings'] for r in rows)}")
print(f"  tests {sum(1 for r in rows if '::' in r['red'])}, gates {sum(1 for r in rows if '::' not in r['red'])}")
print(f"  file still exists {sum(r['exists'] for r in rows)}")
print(f"  named EXACTLY in an OPEN row now {sum(r['exact_in_open_row'] for r in rows)}; file named in an OPEN row {sum(r['file_in_open_row'] for r in rows)}")
print(f"  read in >=2 closes {sum(1 for r in rows if r['closes'] >= 2)}; >=5 closes {sum(1 for r in rows if r['closes'] >= 5)}")
print(f"  last commit on the file carries Commit-Session {sum(1 for r in rows if r['last_commit_session'])} "
      f"({dict(cnt(r['last_commit_session'] for r in rows).most_common(6))})")
print("latest read dates:", sorted({r['last_read'][:10] for r in rows})[-5:])
json.dump(rows, open("research/data/R-CL1457/step1_unknown_reds.json", "w"), indent=1)
