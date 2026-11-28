"""F183 / CL-718 measurement 3: does a presence HIT convert downstream at the
same rate in every patch? Raw yield (comparator a) counts hits; if a hit in
one class converts to a judged pass far less often than in another, raw yield
ranks screen permissiveness, not opportunity.

Ladder, from bg_progress outcomes: screen ('screen: absent' = miss) ->
pilot ('pilot: killed' / 'pilot: refused' stop there) -> judge
('judged: FAILED' / 'judged: PASSED...'). Read-only.
argv[1] = data/loop_state/bg_progress.jsonl, argv[2] = universe snapshot.
"""
import json, sys
from collections import defaultdict

nodes = json.load(open(sys.argv[2], encoding="utf-8"))["nodes"]
r2p = {str((n.get("catalogue") or {}).get("research_symbol") or n["instrument"]):
       f'{n["asset_class"]}/{n["market"]}/{n["segment"]}' for n in nodes}
S = defaultdict(lambda: defaultdict(int))
with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
    for line in f:
        if '"outcome"' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        o, cell = r.get("outcome") or "", r.get("cell") or ""
        p = r2p.get(cell.split("|")[0])
        if p is None:
            continue
        for key in (p, "class:" + p.split("/")[0]):
            s = S[key]
            if o.startswith("screen: absent"):
                s["miss"] += 1
            elif o.startswith("pilot:"):
                s["hit"] += 1; s["pilot_stop"] += 1
            elif o.startswith("judged:"):
                s["hit"] += 1; s["judged"] += 1
                if o.startswith("judged: PASSED"):
                    s["passed"] += 1
out = {}
for k, s in sorted(S.items()):
    a = s["hit"] + s["miss"]
    if a < 40:
        continue
    out[k] = dict(attempts=a, yield_=round(s["hit"] / a, 3),
                  judged_per_hit=round(s["judged"] / s["hit"], 3) if s["hit"] else None,
                  passed=s["passed"],
                  passed_per_attempt=round(s["passed"] / a, 4))
print(json.dumps(out, indent=0))
