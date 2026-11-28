"""Does ARCH.live_store_drift (or anything the nightly runs over on_disk) see an exposed E store DELETED by git clean -fd?"""
import sys, os, subprocess, json
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.governance import live_stores as LS
S = os.path.dirname(os.path.abspath(__file__)); repo = os.path.join(S, "lossrepo")
if not os.path.exists(repo):
    subprocess.run(["git", "init", "-q", repo], check=True)
    open(os.path.join(repo, ".gitignore"), "w").write(LS.gitignore_block(["data/loop_state/bg_progress.jsonl"]))
    subprocess.run(["git", "-C", repo, "add", ".gitignore"], check=True)
    subprocess.run(["git", "-C", repo, "-c", "user.name=s", "-c", "user.email=s@s", "commit", "-qm", "i"], check=True)
for rel in ("data/loop_state/bg_parked.jsonl", "data/alerts/ask_plants.jsonl", "data/loop_state/bg_progress.jsonl"):
    p = os.path.join(repo, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write('{"a":1}\n{"a":2}\n')
def view(tag):
    d = LS.drift(repo)
    mon = [p for p in LS.on_disk(repo, LS.SNAPSHOT) if p.endswith(".jsonl")]
    print(tag, "drift:", {k: v for k, v in d.items() if v} or "GREEN", "| append-only monitor list:", mon)
view("before clean:")
subprocess.run(["git", "-C", repo, "clean", "-fdq"], check=True)
view("after clean -fd:")
print("still on disk:", [r for r in ("data/loop_state/bg_parked.jsonl","data/alerts/ask_plants.jsonl","data/loop_state/bg_progress.jsonl") if os.path.exists(os.path.join(repo, r))])
