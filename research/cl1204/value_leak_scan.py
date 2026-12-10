"""CL-1204 step 1: has any credential VALUE reached a session transcript?

Reads the live tree's .env through adaptive_apex.secret_env (the estate's one reader; it never prints a value),
then counts, per key NAME, the transcript files and lines whose text contains that value. Prints names and
counts only (S11). Keys that are not secrets (an id or a URL) are skipped by name. Values shorter than 12
characters are skipped: a short value matches ordinary text and proves nothing.
Run: py -3.14 research/cl1204/value_leak_scan.py <live tree>"""
import collections, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from pathlib import Path
from adaptive_apex import secret_env
from replay_credential_reads import FOLDERS
NOT_SECRET = {"IBKR_GATEWAY_URL", "TELEGRAM_CHAT_ID"}
vals = {k: v for k, v in secret_env.from_env_file(Path(sys.argv[1]) / ".env").items()
        if k not in NOT_SECRET and len(v) >= 12}
print("keys scanned:", sorted(vals), "| skipped short or not-secret:",
      sorted(set(secret_env.from_env_file(Path(sys.argv[1]) / ".env")) - set(vals)))
files, lines = collections.Counter(), collections.Counter()
first = {}
n = 0
for folder in FOLDERS:
    for path in glob.glob(os.path.join(folder, "**", "*.jsonl"), recursive=True):
        n += 1
        hit = set()
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                for k, v in vals.items():
                    if v in line:
                        lines[k] += 1
                        hit.add(k)
                        if k not in first:
                            try:
                                first[k] = (str(json.loads(line).get("timestamp"))[:19], os.path.basename(folder)[19:])
                            except ValueError:
                                first[k] = ("?", os.path.basename(folder)[19:])
        for k in hit:
            files[k] += 1
print("transcript files:", n)
for k in sorted(vals):
    print(f"{k}: files {files[k]}, lines {lines[k]}, first {first.get(k)}")
