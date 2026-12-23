import json,glob,collections,os,sys
rows=[json.loads(l) for l in open(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/governance/gate_verdicts.jsonl",encoding="utf-8") if l.strip()]
disk={p.replace("\\","/") for p in glob.glob("scripts/mc_*.py")}
head=[r for r in rows if r.get("side")=="head"]
by=collections.defaultdict(collections.Counter); sec=collections.Counter(); last={}
for r in head:
    g=r["gate"]; by[g][r["verdict"]]+=1; sec[g]+=r.get("seconds") or 0; last[g]=max(last.get(g,""),r.get("on") or "")
days=sorted({r.get("on") for r in head if r.get("on")})
print("rows",len(rows),"head",len(head),"days",days[0],days[-1],len(days),"disk",len(disk),"seen",len(by))
cls=collections.Counter(); never=[]
for g,c in by.items():
    if g not in disk: cls["gone"]+=1; continue
    v=set(c)
    if "GREEN" not in v:
        k="NEVER_VERDICT" if v<= {"NO_SIGNAL","NEEDS_ARGS"} else "NEVER_GREEN"
        never.append((g,k,sum(c.values()),round(sec[g]/3600,1),c.most_common(1)[0][0]))
    elif v=={"GREEN"}: k="ALWAYS_GREEN"
    else: k="MIXED"
    cls[k]+=1
print(dict(cls)); print("unseen on disk",len(disk-set(by)))
print("never-green hours",round(sum(x[3] for x in never),1),"total head hours",round(sum(sec.values())/3600,1))
for t in ("rcl616_7_tracker","cl780","rcl978_1","rf193","r_cl1021_1","cl993","cl994"):
    for g in sorted(by):
        if t in g: print(" ",g,dict(by[g]),last[g])
