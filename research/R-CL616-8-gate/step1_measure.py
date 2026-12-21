"""Step 1 for R-CL616-8 (F149 / CL-616, session A13, 2026-12-21): what of RP-COORD-1's block survives.

Usage: py -3.14 research/R-CL616-8-gate/step1_measure.py <live repo root>
READ-ONLY. Counts the kept coordinator events (data/governance/coord_events.jsonl) per day of the block window
and of the baseline window; computes no S1-S4 figure and no verdict (the block is scored once, by its ruled rule).
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.governance import coord_speed as cs  # noqa: E402


def main(root):
    p = Path(root) / cs.RECORD_REL
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    print(f"kept events {len(rows)}; keys {sorted(rows[0]) if rows else None}")
    ts = sorted(str(r.get("t") or r.get("ts") or r.get("timestamp")) for r in rows)
    print(f"oldest {ts[0][:19] if ts else None}; newest {ts[-1][:19] if ts else None}")
    day = collections.Counter(t[:10] for t in ts)
    import datetime as dt
    d0 = dt.date(2026, 11, 13)
    print("block days (2026-11-13T20:09 .. 11-27T20:09), kept events per day:")
    for i in range(15):
        d = (d0 + dt.timedelta(days=i)).isoformat()
        print(f"   {d} {day.get(d, 0)}")
    base = sum(v for k, v in day.items() if "2026-10-15" <= k <= "2026-11-13")
    print(f"baseline window 2026-10-15..11-13 kept events: {base}")
    print(f"BASELINE figures kept in code (section 10.5, derived from data): {cs.BASELINE}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1])
