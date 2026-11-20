import json, sys, os, time
ev = json.loads(sys.stdin.read() or "{}")
d = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(d, "events.jsonl"), "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"t": time.time(), "ev": ev.get("hook_event_name"), "last": ev.get("last_assistant_message")}) + "\n")
mark = os.path.join(d, "fired")
if os.path.exists(mark):
    sys.exit(0)
open(mark, "w").close()
time.sleep(8)
sys.stderr.write("NOTICE from the waiter: reply with exactly the word REWOKEN and nothing else.\n")
sys.exit(2)
