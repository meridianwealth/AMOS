import json, subprocess, sys, threading, time
S = sys.argv[1]
p = subprocess.Popen(["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                      "--model", "haiku"], cwd=S, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     text=True, encoding="utf-8", shell=True)
out = []
def rd():
    for line in p.stdout:
        out.append((time.time(), line))
threading.Thread(target=rd, daemon=True).start()
p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": "Reply with exactly the word HELLO and nothing else."}}) + "\n")
p.stdin.flush()
time.sleep(60)
p.stdin.close()
time.sleep(10)
p.kill()
t0 = out[0][0] if out else 0
for t, line in out:
    try:
        d = json.loads(line)
    except ValueError:
        print(round(t - t0, 1), "RAW", line[:200].strip()); continue
    if d.get("type") in ("assistant", "result", "user") or "hook" in str(d.get("subtype", "")):
        txt = json.dumps(d)[:260]
        print(round(t - t0, 1), d.get("type"), d.get("subtype"), txt)
