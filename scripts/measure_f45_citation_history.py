"""F45 / CL-145 measurement: replay the newest-addendum path test over EVERY
ledger commit, under the pre-F45 rule (code roots only) and the F45 rule (any
file in the tree), with existence judged against THAT commit's own tree
(`git ls-tree`), never today's.

Prints: how many commits each rule turns RED, every flagged span with the
commits it was flagged in, and how many commit-time-missing spans landed in a
later commit versus never (the CL-148 population). Read-only; writes nothing.
Recorded in research/R-F45-citation-artifacts-path.md section 4 and 5.

    py -3.14 scripts/measure_f45_citation_history.py
"""
import subprocess, sys, collections, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import citation_check as cc
def git(*a): return subprocess.run(["git","-C",str(ROOT),*a],capture_output=True,text=True,encoding="utf-8",errors="replace").stdout
commits = git("log","--format=%H","--","MILESTONE_LEDGER.md").split()
CODE = cc.CODE_ROOTS
def resolve(tok, tree, base_map, rule):
    if "/" not in tok:
        hits = base_map.get(tok, [])
        if len(hits)==1: return "OK"
        return "AMBIGUOUS" if hits else "MISSING"
    for b in ("", "adaptive_apex/"):
        rel = b+tok
        if rel in tree:
            if rel.split("/")[0] in CODE or rule=="new": return "OK"
            return "OUTSIDE"
    return "MISSING"
tally = collections.Counter(); outside_commits=[]; by_add=collections.defaultdict(set)
for c in commits:
    text = git("show", f"{c}:MILESTONE_LEDGER.md")
    head = cc.newest(text)
    if head is None: continue
    toks = list(dict.fromkeys(cc.CODE_PATH.findall(head.text)))
    if not toks: tally["no_paths"]+=1; continue
    tree = set(git("ls-tree","-r","--name-only",c).splitlines())
    bm = collections.defaultdict(list)
    for t in tree:
        if t.endswith(".py") and t.split("/")[0] in CODE and "__pycache__" not in t: bm[t.rsplit("/",1)[-1]].append(t)
    old = {t: resolve(t,tree,bm,"old") for t in toks}
    new = {t: resolve(t,tree,bm,"new") for t in toks}
    o_red = any(v!="OK" for v in old.values()); n_red = any(v!="OK" for v in new.values())
    tally[("old_red" if o_red else "old_green", "new_red" if n_red else "new_green")]+=1
    for t,v in old.items():
        if v!="OK": by_add[(head.number, t, v, new[t])].add(c[:7])
print("ledger commits:", len(commits)); 
for k,v in tally.items(): print(v, k)
print("\nflagged (addendum, token, old, new) -> commits")
for k,v in sorted(by_add.items()): print(k, len(v))
head_tree=set(git("ls-tree","-r","--name-only","HEAD").splitlines())
later=never=0; nev=[]
seen=set()
for (num,tok,o,n),cs in by_add.items():
    if o!="MISSING" or (num,tok) in seen: continue
    seen.add((num,tok))
    if tok in head_tree or ("adaptive_apex/"+tok) in head_tree or any(t.endswith("/"+tok) for t in head_tree if "/" not in tok): later+=1
    else: never+=1; nev.append((num,tok))
print("missing-at-commit tokens: landed later", later, "never in HEAD", never); print(nev)
