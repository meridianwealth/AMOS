"""R-CL1162 own measurement: every registered schedule's version history in the
shipped registry -- how many keys changed schedule, when, and with what notice
(recorded_at vs effective_from). Read-only, no store written."""
import json, sys
from collections import defaultdict
sys.path.insert(0, ".")
from adaptive_apex.execution.cost_registry import build_default_registry
r = build_default_registry()
scheds = None
for name in ("_schedules", "schedules", "_by_key", "_entries"):
    if hasattr(r, name):
        scheds = getattr(r, name); break
items = []
def walk(x):
    if hasattr(x, "effective_from") and hasattr(x, "version"):
        items.append(x)
    elif isinstance(x, dict):
        for v in x.values(): walk(v)
    elif isinstance(x, (list, tuple, set)):
        for v in x: walk(v)
walk(scheds)
by = defaultdict(list)
for s in items:
    by[(s.instrument_id, s.venue, s.account_class)].append(s)
changed = {}
for k, v in by.items():
    if len(v) > 1:
        v = sorted(v, key=lambda s: s.effective_from)
        changed["|".join(map(str, k))] = [dict(version=s.version, effective_from=str(s.effective_from),
            effective_to=str(s.effective_to), recorded_at=str(getattr(s, "recorded_at", None)),
            notice_days=(None if getattr(s, "recorded_at", None) is None else (s.effective_from - s.recorded_at).days))
            for s in v]
pos_notice = sum(1 for v in changed.values() for s in v[1:] if (s["notice_days"] or 0) > 0)
later = sum(len(v) - 1 for v in changed.values())
print(json.dumps(dict(attr=name, schedules=len(items), keys=len(by), keys_with_changes=len(changed),
    later_versions=later, later_versions_with_positive_notice=pos_notice, changed=changed), indent=1, default=str))
