"""W-C ambient: an untouched armed scratch switch, read by KillSwitch.check every
10 ms for N seconds. Counts non-GO readings and contiguous bad episodes."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.runtime.kill_switch import KillSwitch

HERE = Path(__file__).resolve().parent
p = HERE / "race" / "ks_ambient.json"
p.parent.mkdir(exist_ok=True)
p.write_text('{\n  "enabled": true\n}', encoding="utf-8")
ks = KillSwitch(path=str(p))
secs = float(sys.argv[1])
end = time.perf_counter() + secs
n = bad = episodes = 0
prev_bad = False
examples = []
while time.perf_counter() < end:
    r = ks.check()
    b = not (r["enabled"] and not r["fail_closed"])
    n += 1
    if b:
        bad += 1
        if not prev_bad:
            episodes += 1
            if len(examples) < 5:
                examples.append(r.get("reason", r["status"])[:80])
    prev_bad = b
    time.sleep(0.01)
res = {"seconds": secs, "samples": n, "bad": bad, "episodes": episodes, "examples": examples}
print(json.dumps(res))
(HERE / "ambient_result.json").write_text(json.dumps(res), encoding="utf-8")
