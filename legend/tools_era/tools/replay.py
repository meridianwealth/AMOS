import json, hashlib, os

def decision_hash(d:dict)->str:
    dd={k:v for k,v in d.items() if k!="decision_hash"}
    blob=json.dumps(dd, sort_keys=True, separators=(",",":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()

def replay_check(path:str, n:int=500)->dict:
    if not os.path.exists(path):
        return {"ok":True,"checked":0,"mismatches":0}
    with open(path,"rb") as f:
        lines=f.read().splitlines()
    tail=lines[-n:] if len(lines)>n else lines
    mm=0
    for line in tail:
        d=json.loads(line.decode("utf-8"))
        if d.get("decision_hash")!=decision_hash(d):
            mm+=1
    return {"ok":mm==0,"checked":len(tail),"mismatches":mm}
