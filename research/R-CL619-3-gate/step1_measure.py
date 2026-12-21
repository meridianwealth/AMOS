"""Step 1 for R-CL619-3 (F149 / CL-616, session A13, 2026-12-21): the 10 runner failures inside R-CL619-2's block.

Usage: py -3.14 research/R-CL619-3-gate/step1_measure.py <live repo root>

READ-ONLY, and BLIND TO THE BLOCK'S GRADES: R-CL619-2's block is looked at once, at 100 reads (Armitage, McPherson
and Rowe 1969). This script never reads, counts or prints a `pass` field of a block member. It counts rows, dates,
return codes and positions only.
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.governance import jsonl_rows  # noqa: E402
from adaptive_apex.governance.agent_roles import FORWARD_BLOCK_N  # noqa: E402


def main(root):
    rows = list(jsonl_rows.rows(Path(root) / "data/governance/blind_reads.jsonl"))
    ev = collections.Counter(r.get("event") for r in rows)
    print(f"rows {len(rows)}; events {dict(ev)}")
    models = collections.Counter(str(r.get("model")) for r in rows if r.get("event") == "read")
    print(f"read rows by model: {dict(models)}")
    model = models.most_common(1)[0][0]
    seen, members = set(), []
    for r in rows:
        if r.get("event") != "read" or str(r.get("model")).lower() != model.lower() or r.get("cl") in seen:
            continue
        seen.add(r.get("cl"))
        members.append(r)
        if len(members) == FORWARD_BLOCK_N:
            break
    fails = [(i + 1, m.get("cl"), str(m.get("t"))[:10])
             for i, m in enumerate(members) if m.get("returncode") not in (None, 0)]
    print(f"block ({model}): {len(members)} of {FORWARD_BLOCK_N} members; runner failures {len(fails)}")
    for pos, cl, d in fails:
        print(f"   position {pos}: {cl} on {d}")
    days = collections.Counter(str(m.get("t"))[:10] for m in members)
    span = sorted(days)
    print(f"member dates {span[0] if span else None} .. {span[-1] if span else None}; "
          f"{len(span)} distinct days; mean {len(members) / max(1, len(span)):.2f} members per active day")
    nr = [r for r in rows if r.get("event") == "not_run"]
    print(f"not_run rows {len(nr)}; with a returncode field {sum(1 for r in nr if 'returncode' in r)}; "
          f"newest {max((str(r.get("t"))[:10] for r in nr), default=None)}")
    rd = sorted(str(r.get("t"))[:10] for r in rows if r.get("event") == "read" and str(r.get("model")).lower() == model.lower())
    last14 = [d for d in rd if d >= "2026-12-07"]
    print(f"read rows by this model dated 2026-12-07..: {len(last14)} (the recent rate that fills the last 12)")
    rc_nr = collections.Counter(str(r.get("why"))[:60] for r in nr)
    print(f"not_run reasons (top 4): {rc_nr.most_common(4)}")
    later = [r for r in rows if r.get("event") == "read" and r.get("cl") in {c for _, c, _ in fails}]
    print(f"read rows naming a failed member's row (any model): {len(later)} (the block's one-per-row rule keeps the first)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1])
