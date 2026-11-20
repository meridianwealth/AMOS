"""CL-911 / CL-897 (F160): measure, read-only, on the LIVE board and close queue.

  py -3.14 research/measure_cl911_897_board.py

Prints, writes nothing.
  A (CL-911): dispatcher hands written AFTER a release of the same cluster, split by what the release's free
    text says: "POOLED by" (his word that it must not be handed) against every other release (returned to the
    pool to be offered again, the designed route of CL-756). The split is by a regex over free text, which is
    the fault itself: nothing else on the board tells the two apart.
  B (CL-897): per session, the YOUR NEXT CLUSTER lines printed with no close queue (HEAD's reading) against
    the lines `start_lines` prints when given the queue; and, for every hold a hand row carries, what
    `hold_reading` reads now.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def main() -> int:
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import dispatcher as DSP
    from adaptive_apex.governance import live_root as LR
    live = Path(LR.live_root(REPO))
    events = AS._rows(AS.ledger_path())
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    state = AS.fold(events)
    print(f"board rows {len(events)}, clusters {len(state)}, close jobs {len(jobs)}, "
          f"pooled events {sum(1 for e in events if e.get('event') == 'pooled')}")

    print("\nA. dispatcher hands after a release of the same cluster")
    kind_of, rehands = {}, {}
    for e in events:
        c = e.get("cluster")
        if AS.is_release(e):
            kind_of[c] = "POOLED BY HIS WORD" if re.search(r"POOLED by|back to the pool", e.get("why") or "") \
                else "ordinary release"
        elif e.get("event") == "handed" and c in kind_of and DSP.DISPATCH_TAG in (e.get("why") or ""):
            rehands.setdefault((kind_of[c], c), []).append((e.get("on"), e.get("session")))
    tally = Counter()
    for (kind, c), hs in sorted(rehands.items()):
        tally[kind] += len(hs)
        if kind != "ordinary release":
            print(f"  {kind}: {c} handed again {len(hs)} time(s): " + ", ".join(f"{on} {s}" for on, s in hs))
    print(f"  totals: {dict(tally)}; clusters: "
          f"{dict(Counter(k for k, _c in rehands))}")

    print("\nB. the start lines, HEAD's reading against the reading with the close queue")
    ruled = AS.fold_ruled(events)
    sessions = sorted({h[-1].session for h in state.values() if h and h[-1].state == "OPEN"})
    tot = Counter()
    holds = Counter()
    for s in sessions:
        old = DSP.start_lines(events, s)
        new = DSP.start_lines(events, s, jobs=jobs)
        nxt = [ln for ln in new if ln.startswith("YOUR NEXT CLUSTER")]
        if not old:
            continue
        tot["sessions"] += 1
        tot["lines_head"] += len(old)
        tot["next_lines_now"] += len(nxt)
        tot["closing_lines_now"] += len(new) - len(nxt)
        tot["head_lines_with_hold_words"] += sum(1 for ln in old if "RESEARCH ONLY" in ln)
        tot["next_lines_with_hold_words_now"] += sum(1 for ln in nxt if "RESEARCH ONLY to station 3" in ln
                                                     and "NO LONGER STANDS" not in ln)
        for row in DSP.dispatched_hands(events, s):
            why = row.get("why") or ""
            if DSP.ORDER_HOLD in why or DSP.RESEARCH_ONLY in why:
                words, note = DSP.hold_reading(row, state, jobs, ruled)
                kind = "order" if DSP.ORDER_HOLD in why else ("tier gate" if DSP.TIER_GATE_WORDS in why
                                                              else "ruling")
                holds[(kind, "STANDS" if words else "RELEASED")] += 1
        print(f"  {s}: {len(old)} line(s) at HEAD -> {len(nxt)} next + {len(new) - len(nxt)} closing")
    print(f"  TOTAL: {dict(tot)}")
    print(f"  holds on OPEN dispatched hands, as read now: {dict(holds)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
