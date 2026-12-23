"""R-CL1264-1 step 1 measurement (session A6, F203 / CL-1264). READ-ONLY.

For each OS boot on this machine (System log, Kernel-General event 12, passed in
as a file of ISO UTC lines so this script reads no clock and no event log
itself), count what the estate did in the hour after it:
  * loops the alert outbox records as self_healed (the manager restarted them),
    with the release they came back on;
  * weekly-probe cycles (data/tester/probe_runs.jsonl) dated that day, and their
    outcome (UNARMED / REFUSED / LIVE_*), i.e. whether an armed probe would have
    sent at restored authority;
  * the arm file's presence now.

    py -3.14 research/data/R-CL1264/measure_boot_restore.py BOOTS.txt LIVE_ROOT
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

WINDOW_S = 3600  # a priori: the manager's 5-minute trigger plus start time fit well inside an hour
CLUSTER_S = 900  # a priori: Windows update restarts land 2-3 boots within minutes; one episode


def iso(s: str) -> float:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def main(boots_path: str, root: str) -> dict:
    root_p = pathlib.Path(root)
    boots = sorted(iso(l.strip()) for l in open(boots_path, encoding="utf-8") if l.strip())
    episodes: list[list[float]] = []
    for b in boots:
        if episodes and b - episodes[-1][-1] <= CLUSTER_S:
            episodes[-1].append(b)
        else:
            episodes.append([b])
    healed = []
    for line in open(root_p / "data/alerts/outbox.jsonl", encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("kind") == "self_healed":
            healed.append(r)
    probe = []
    for line in open(root_p / "data/tester/probe_runs.jsonl", encoding="utf-8", errors="replace"):
        try:
            probe.append(json.loads(line))
        except ValueError:
            continue
    out = []
    for ep in episodes:
        last = ep[-1]
        day = dt.datetime.fromtimestamp(last, dt.timezone.utc).strftime("%Y-%m-%d")
        h = [r for r in healed if 0 <= float(r.get("at", 0)) - last <= WINDOW_S]
        p = [r for r in probe if r.get("on") == day]
        out.append({
            "episode_last_boot": dt.datetime.fromtimestamp(last, dt.timezone.utc).isoformat(),
            "boots_in_episode": len(ep),
            "loops_self_healed_within_1h": sorted({r.get("loop") for r in h}),
            "first_heal_after_s": (round(min(float(r["at"]) - last for r in h)) if h else None),
            "releases": sorted({r.get("release") for r in h}),
            "probe_cycles_that_day": [r.get("outcome") for r in p],
        })
    arm = root_p / "data/governance/probe_authorisation.json"
    return {"episodes": out, "n_boots": len(boots), "n_episodes": len(episodes),
            "first_boot": dt.datetime.fromtimestamp(boots[0], dt.timezone.utc).isoformat(),
            "last_boot": dt.datetime.fromtimestamp(boots[-1], dt.timezone.utc).isoformat(),
            "arm_file_present_now": arm.exists(),
            "probe_rows": len(probe),
            "probe_outcomes": sorted({str(r.get("outcome")) for r in probe})}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2]), indent=1))
