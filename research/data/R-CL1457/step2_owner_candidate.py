"""CL-1457 step 2: how often the last-commit session on a red's file (and the most
frequent recent one) names the session that ACTUALLY turned it red, measured on the
PEER causes, whose culprit commit and session are located. Read-only.
py -3.14 research/data/R-CL1457/step2_owner_candidate.py <live tree>"""
import collections, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from adaptive_apex.governance import close_queue as CQ

live = Path(sys.argv[1])
jobs = CQ.fold(CQ.read(live / CQ.RECORD_REL)).values()
def sessions_before(path, commit, n=10):
    out = subprocess.run(["git", "log", f"-{n}", "--format=%H%x00%B%x01", f"{commit}", "--", path],
                         capture_output=True, text=True).stdout
    s = []
    for blk in out.split("\x01"):
        m = re.search(r"^Commit-Session:\s*(\S+)", blk, re.M)
        if blk.strip(): s.append(m.group(1) if m else None)
    return s
seen = set(); last_hit = freq_hit = n = 0
for j in jobs:
    for c in (j.causes or []):
        if c.get("label") != "PEER" or not c.get("commit") or not c.get("session"):
            continue
        key = (c.get("red"), c.get("commit"))
        if key in seen: continue
        seen.add(key)
        path = str(c.get("red")).split("::")[0].replace("gate:", "")
        if not Path(path).exists(): continue
        ss = sessions_before(path, c["commit"])
        if not ss: continue
        n += 1
        last_hit += ss[0] == c["session"]
        named = [x for x in ss if x]
        if named and collections.Counter(named).most_common(1)[0][0] == c["session"]: freq_hit += 1
print(f"distinct located PEER reds (file exists): {n}")
print(f"  last commit on the red's file, up to the culprit commit, is the culprit's session: {last_hit} of {n}")
print(f"  most frequent session over the file's last 10 commits is the culprit's: {freq_hit} of {n}")
