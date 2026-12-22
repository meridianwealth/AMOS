"""CL-1490 own-store measurement (read-only): each recorded emit's wall time
against the emit lock's wait (3 s) and stale age (30 s), and whether any two
emits' build windows overlapped.

    py -3.14 research/data/R-CL1490/measure_emits.py <live root>

Reads <root>/data/health/command_headroom/emit_times.jsonl (written by the
health watcher since CL-1476, one row per seq: emitted_at = the build's
start, written_at = L.json's mtime).
"""
import datetime as dt
import json
import os
import sys

WAIT_S, STALE_S = 3.0, 30.0


def main(root: str) -> dict:
    path = os.path.join(root, "data", "health", "command_headroom", "emit_times.jsonl")
    rows = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
    rows.sort(key=lambda r: r["seq"])
    walls = [r["wall_s"] for r in rows]
    seqs = [r["seq"] for r in rows]
    t = lambda s: dt.datetime.fromisoformat(s)
    overlaps = [(a["seq"], b["seq"]) for a, b in zip(rows, rows[1:])
                if t(b["emitted_at"]) < t(a["written_at"])]
    return {
        "store": path, "emits": len(rows),
        "seq_first": seqs[0], "seq_last": seqs[-1],
        "seq_gaps": [s for s, n in zip(seqs, seqs[1:]) if n != s + 1],
        "releases": sorted({r["release_id"] for r in rows}),
        "wall_min": min(walls), "wall_median": sorted(walls)[len(walls) // 2],
        "wall_max": max(walls),
        "over_wait_s": sum(w > WAIT_S for w in walls),
        "over_stale_s": sum(w > STALE_S for w in walls),
        "over_stale_seqs": [r["seq"] for r in rows if r["wall_s"] > STALE_S],
        "adjacent_overlaps": overlaps,
    }


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), indent=1))
