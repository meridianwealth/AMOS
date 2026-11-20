import json, sys, os
ev = json.loads(sys.stdin.read() or "{}")
log = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events.jsonl")
n = sum(1 for _ in open(log, encoding="utf-8")) if os.path.exists(log) else 0
with open(log, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(ev) + "\n")
if n < 3:
    sys.stdout.write(json.dumps({"decision": "block", "reason": f"Re-prompt {n+1}: reply with exactly the word STEP{n+1} and nothing else."}))
sys.exit(0)
