"""F265 / CL-1001, R-CL1001-1 option A (PROVISIONAL): what the three pieces change on the LIVE stores. Reads only.

  py -3.14 research/measure_cl1001_1_option_a.py

R1: OPEN hands whose own close is QUEUED and staled, and the sessions R1 now reads busy (were free), and the
    sessions `extra_hands` now names (the owner-busy case where option A cancels and releases).
R3: cancelled stale closes on record, and which would pass a place on to a submit now (`kept_place`).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.governance import assignments as AS        # noqa: E402
from adaptive_apex.governance import close_queue as CQ        # noqa: E402
from adaptive_apex.governance import dispatcher as D          # noqa: E402
from adaptive_apex.governance import live_root as LR          # noqa: E402


def main() -> int:
    live = Path(LR.live_root(None))
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    state = AS.load()
    stale = [j for j in jobs.values() if j.state in CQ.ACTIVE and j.stale]
    print(f"close queue: {len(jobs)} closes, {sum(j.state in CQ.ACTIVE for j in jobs.values())} active, "
          f"{len(stale)} active and staled")
    for j in stale:
        print(f"  {j.id} {j.cluster} ({j.session}) stale {', '.join('CL-' + r for r in j.stale)}")
    sessions = sorted({h[-1].session for h in state.values() if h and h[-1].state == "OPEN"})
    flipped, extra_old, extra_new = [], {}, D.extra_hands(state, jobs)
    for s in sessions:
        old = [(h[-1].key) for h in state.values() if h and h[-1].state == "OPEN" and h[-1].session == s
               and D._hand_busy_by_closes(h[-1], h, jobs) is not None]
        new = [k for k, _ in D.busy_hands(s, state, jobs)]
        if not old and new:
            flipped.append((s, new))
        if len(old) > 1:
            extra_old[s] = old
    print(f"R1: {len(sessions)} sessions hold an OPEN hand; {len(flipped)} read FREE before and BUSY now:")
    for s, keys in flipped:
        print(f"  {s}: {', '.join(keys)}")
    print(f"R1: extra_hands before {sorted(extra_old)}; now {sorted(extra_new)}")
    for s in sorted(set(extra_new) - set(extra_old)):
        print(f"  NEW {s}: {', '.join(extra_new[s])} (owner busy elsewhere: option A's cancel-and-release case)")
    canc = [j for j in jobs.values() if j.state == CQ.CANCELED and j.stale]
    print(f"R3: {len(canc)} closes on record were cancelled with stale rows recorded on the cancel")
    clusters = sorted({j.cluster for j in jobs.values()})
    keep = {c: CQ.kept_place(jobs, c) for c in clusters}
    print(f"R3: clusters whose next submit would keep a place now: {[c for c, k in keep.items() if k]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
