import re,json,collections,sys,subprocess
led=subprocess.run(["git","show","HEAD:MILESTONE_LEDGER.md"],capture_output=True,check=True).stdout.decode("utf-8").splitlines()
cand=collections.OrderedDict();pat=re.compile(r"\bR-[A-Z]+[0-9]*(?:-[A-Z0-9]+)?-[A-Z]?\d+[a-z]?\b")
for n,l in enumerate(led,1):
    low=l.lower()
    if l.startswith("## Addendum 1095 "):break
    if "provisional" in low and ("self-resolved" in low or "awaiting" in low or "in force" in low):
        for r in pat.findall(l[:1500]): cand.setdefault(r,n)
out=[]
for r,n0 in cand.items():
    later=[n for n,l in enumerate(led,1) if r in l and re.search(r"(RATIFIED|RULED by Hussain|ACCEPTED)",l) and "self-resolved" not in l.lower()]
    if not later: out.append({"id":r,"first_line":n0,"text":led[n0-1][:240]})
json.dump({"as_of":"2026-11-06","method":"text search of the ledger at HEAD: an id on a line marking a reading self-resolved or provisional, with no later line ratifying it. ROUGH: false matches included, for instance an older ruled id named on the same line. The ruling is by description, not by this list.","candidates":out},open(sys.argv[1],"w",encoding="utf-8"),indent=1,ensure_ascii=False);print(len(out))
