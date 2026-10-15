"""A scratch git repo with the guarded stores at their real sizes (synthetic rows, seeded)."""
import os, sys, random, subprocess, json
S = os.path.dirname(os.path.abspath(__file__))
repo = os.path.join(S, "scratchrepo")
sizes = {"data/forward/processed.jsonl": 13515, "data/loop_state/bg_failures.jsonl": 12365794,
 "data/loop_state/bg_passes.jsonl": 46843, "data/loop_state/bg_progress.jsonl": 48280305,
 "data/prospecting/loop_progress.jsonl": 131802, "data/tester/loop_progress.jsonl": 3242239,
 "data/tester/t1_state.jsonl": 2118624, "data/trials/kc4_pool.jsonl": 102283864}
rng = random.Random(240237)
os.makedirs(repo, exist_ok=True)
subprocess.run(["git", "init", "-q", repo], check=True)
for rel, n in sizes.items():
    p = os.path.join(repo, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as fh:
        w = 0
        while w < n:
            row = (json.dumps({"i": w, "v": rng.random(), "pad": "x" * rng.randint(50, 900)}) + "\n").encode()
            fh.write(row); w += len(row)
with open(os.path.join(repo, "README"), "w") as fh: fh.write("scratch\n")
subprocess.run(["git", "-C", repo, "add", "README"], check=True)
subprocess.run(["git", "-C", repo, "-c", "user.name=s", "-c", "user.email=s@s", "commit", "-qm", "init"], check=True)
print(repo)
