"""CL-751 / CL-822 measurement (F160, session A5, 2026-11-18): read-only, over the LIVE stores.

For every batch ever approved, and for the current one: which batch clusters are ruling-blocked
now, and which of those already have a committed research note on record (fix_loop.hand_research),
and what the progress log's newest step is. Also: what pick_next hands today, and the ALONE state.

Writes nothing. Run: py -3.14 research/measure_cl751_researched_blocked.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS  # noqa: E402
from adaptive_apex.governance import close_queue as CQ  # noqa: E402
from adaptive_apex.governance import dispatcher as D  # noqa: E402
from adaptive_apex.governance import live_root as LR  # noqa: E402
from adaptive_apex.health import fix_loop as FL  # noqa: E402


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    live = Path(LR.live_root(REPO))
    events = AS._rows(AS.ledger_path(None))
    state = AS.fold(events)
    agent = FL._rows(FL.loop_paths(os.path.join(str(live), "data", "health"))[1])
    rows = D.read_rows(D.batch_path(live))
    all_b = D.batches(rows)
    cur = D.current_batch(rows)
    fc = D._tools_module("fold_clusters")
    with fc.one_read():
        live_rows = fc.open_rows()
        finished = fc.done_keys()
        B, blocked, err = D.waves_view(fc, live_rows)
    print(f"live={live}  batches={len(all_b)}  current={cur.batch_id if cur else None}  sitting err={err}")
    print(f"ruling-blocked clusters now: {len(blocked)}")
    keys = set()
    for b in all_b.values():
        keys |= set(b.clusters)
    n_bl = n_res = 0
    for k in sorted(keys & set(blocked)):
        if k in finished:
            continue
        n_bl += 1
        notes = FL.hand_research(agent, events, k)
        prog = FL.hand_progress(agent, events, k)
        last = prog.get("latest") or prog.get("previous")
        h = state.get(k)
        n_res += bool(notes)
        print(f"  {k}: blocked by {blocked[k]}; notes={[n['note'] for n in notes]}; "
              f"last step={last.get('step') if last else None}; board={h[-1].state + ' ' + h[-1].session if h else '-'}")
    print(f"batch clusters ruling-blocked and unfinished: {n_bl}; with a research note on record: {n_res}")
    r = D.read_world("A5", live=live)
    p = r.pick
    print(f"pick_next today: {p.cluster} research_only={p.research_only} hold={p.hold} why={p.why}")
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    tbl = {c.key: c for c in fc.CLUSTERS}
    print("ALONE building now:", sorted(D.building(state, jobs) & {k for k, c in tbl.items() if c.alone}))


if __name__ == "__main__":
    main()
