"""R-CL911-1, R-CL911-2, R-CL897-1 four-step redo, step 1: break EACH option alone, read-only, on the LIVE stores.

  py -3.14 research/measure_cl911_897_options.py

Prints, writes nothing. Each section is named by the option it breaks (research/R-CL911-CL897-four-step-redo.md).
  M1 (A2, free text): every release whose words match the pooling regex, its writer and its words, to read
       whether each is his word or a figure of speech.
  M2 (A1/A5, the writer): releases and poolings by who wrote them.
  M3 (A3, the batch): approved batches that list each pooled-word cluster, by date.
  M4 (A4, the rulings seam): each pooled-word cluster's rows and the `ruled` events on them.
  M5 (B1/B2, who hands): hands of each pooled-word cluster after its pooling words, by writer (dispatcher tag or not),
       and every hand on the board by writer.
  M6 (B3, the only work left): per session reading now, what the dispatcher would hand, and how many READY batch
       clusters stand beside the pooled ones.
  M7 (C1/C6, joined rows): YOUR NEXT CLUSTER lines printed for a hand whose close is submitted because rows
       joined it, and how many of those joined rows are already folded DONE in `id_registry.CL_DISPOSITION`.
  M8 (C4, drop the hold words): the hold that still STANDS, its hand and its rows.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

POOL_WORDS = re.compile(r"POOLED by|back to the pool")


def main() -> int:
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import dispatcher as DSP
    from adaptive_apex.governance import id_registry as IR
    from adaptive_apex.governance import live_root as LR
    live = Path(LR.live_root(REPO))
    events = AS._rows(AS.ledger_path())
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    state = AS.fold(events)
    ruled = AS.fold_ruled(events)
    brows = DSP.read_rows(DSP.batch_path(live))
    print(f"board rows {len(events)}, clusters {len(state)}, close jobs {len(jobs)}, batch rows {len(brows)}")

    print("\nM1. releases whose words match the pooling regex (option A2)")
    pooled_word = {}
    for e in events:
        if AS.is_release(e) and POOL_WORDS.search(e.get("why") or ""):
            pooled_word.setdefault(e.get("cluster"), e.get("on"))
            print(f"  {e.get('on')} {e.get('cluster')} by={e.get('by')!r}: {(e.get('why') or '')[:260]!r}")

    print("\nM2. who writes releases and poolings (options A1, A5)")
    rel_by = Counter((e.get("by") or "?").split(" ")[0] for e in events if AS.is_release(e))
    print(f"  releases by writer: {dict(rel_by.most_common())}")
    print(f"  pooled/unpooled events: {[(e.get('event'), e.get('cluster'), e.get('by'), e.get('ruling')) for e in events if e.get('event') in ('pooled', 'unpooled')]}")

    print("\nM3. approved batches listing each pooled-word cluster (option A3)")
    for c in sorted(pooled_word):
        hits = [(r.get("batch_id") or r.get("id"), r.get("on")) for r in brows
                if c in (r.get("clusters") or [])]
        print(f"  {c}: in {len(hits)} batch row(s): {hits}")

    print("\nM4. rows of each pooled-word cluster and rulings on them (option A4)")
    for c in sorted(pooled_word):
        hist = state.get(c) or []
        rows = sorted(set(hist[-1].all_rows)) if hist else []
        rr = {r: ruled[AS._norm(r)].get("on") for r in rows if AS._norm(r) in ruled}
        print(f"  {c}: rows {rows}; ruled on the board: {rr or 'none'}")

    print("\nM5. hands by writer (options B1, B2)")
    for c in sorted(pooled_word):
        after = [e for e in events if e.get("event") == "handed" and e.get("cluster") == c
                 and (e.get("on") or "") >= pooled_word[c]]
        kinds = Counter("dispatcher" if DSP.DISPATCH_TAG in (e.get("why") or "") else f"typed by {e.get('by')}"
                        for e in after)
        print(f"  {c} (pooling words {pooled_word[c]}): hands on or after: {dict(kinds)}")
    allk = Counter("dispatcher" if DSP.DISPATCH_TAG in (e.get("why") or "") else "not dispatcher"
                   for e in events if e.get("event") == "handed")
    print(f"  every hand on the board: {dict(allk)}")
    typed = Counter((e.get("by") or "?").split(" ")[0] for e in events if e.get("event") == "handed"
                    and DSP.DISPATCH_TAG not in (e.get("why") or ""))
    print(f"  non-dispatcher hands by writer: {dict(typed.most_common(8))}")

    print("\nM6. what the dispatcher would hand now, per session (option B3)")
    sessions = sorted({h[-1].session for h in state.values() if h and h[-1].session})
    seen = set()
    for s in sessions:
        if not re.fullmatch(r"A\d+", s or ""):
            continue
        try:
            r = DSP.read_world(s, live=live)
        except Exception as exc:  # noqa: BLE001 - a measurement, printed
            print(f"  {s}: COULD NOT READ {type(exc).__name__}: {exc}")
            continue
        p = r.pick
        key = (p.cluster, p.research_only)
        print(f"  {s}: free={r.free} pick={p.cluster} research_only={p.research_only}"
              + ("" if key in seen else f" why={(p.why or '')[:300]!r}"))
        seen.add(key)

    print("\nM7. lines for a submitted hand that rows joined (options C1, C6)")
    disp = IR.CL_DISPOSITION
    lines = joined = done = 0
    for s in sessions:
        for row in DSP.dispatched_hands(events, s):
            hist = state.get(row["cluster"]) or []
            j, later, same = DSP.close_standing(hist[-1], hist, jobs) if hist else (None, [], [])
            if j is None or not (later or same):
                continue
            lines += 1
            jr = later + same
            joined += len(jr)
            d = [r for r in jr if disp.get(AS._norm(r).replace("CL-", "")) is not None]
            done += len(d)
            print(f"  {s} {row['cluster']}: close {j.id} {j.outcome or j.state}; joined {jr}; "
                  f"in CL_DISPOSITION: {[(r, disp.get(AS._norm(r).replace('CL-', ''))) for r in d]}")
    print(f"  TOTAL: {lines} line(s), {joined} joined row(s), {done} of them folded in CL_DISPOSITION")

    print("\nM8. holds that still STAND (option C4)")
    for s in sessions:
        for row in DSP.dispatched_hands(events, s):
            words, note = DSP.hold_reading(row, state, jobs, ruled)
            if words:
                hist = state.get(row["cluster"]) or []
                j, later, same = DSP.close_standing(hist[-1], hist, jobs) if hist else (None, [], [])
                print(f"  {s} {row['cluster']} ({row.get('on')}): {words!r}; {note}; close {j.id if j else None}")

    print("\nM9. option C7: joined rows read against the register's open rows (fold_clusters.open_rows)")
    import time
    fc = DSP._tools_module("fold_clusters")
    t0 = time.perf_counter()
    with fc.one_read():
        open_now = set(fc.open_rows())
    t1 = time.perf_counter()
    print(f"  open_rows read in {t1 - t0:.2f}s; {len(open_now)} open row(s)")
    n_lines = n_kept = 0
    for s in sessions:
        for row in DSP.dispatched_hands(events, s):
            hist = state.get(row["cluster"]) or []
            j, later, same = DSP.close_standing(hist[-1], hist, jobs) if hist else (None, [], [])
            if j is None or not (later or same):
                continue
            n_lines += 1
            still = [r for r in later + same if AS._norm(r) in open_now or r in open_now]
            n_kept += bool(still)
            print(f"  {s} {row['cluster']}: joined {later + same} -> open in the register: {still or 'none'}")
    print(f"  TOTAL: {n_lines} line(s) now; under C7 {n_kept} stay as work, {n_lines - n_kept} go to the closing line")

    print("\nM10. option B5: hands typed from Hussain's terminal, by date")
    hh = sorted(e.get("on") or "" for e in events if e.get("event") == "handed"
                and (e.get("by") or "").split(" ")[0] == "Hussain")
    print(f"  {len(hh)} hand(s) by 'Hussain'; first {hh[:1]}, last {hh[-1:]}; "
          f"since 2026-11-01: {sum(1 for d in hh if d >= '2026-11-01')}")
    other = Counter((e.get("by") or "?").split(" ")[0] for e in events
                    if e.get("event") in ("handed", "closed", "row_added")
                    and not re.fullmatch(r"A\d+|amos-assistant,?|Hussain|live-review", (e.get("by") or "?").split(" ")[0]))
    print(f"  board writers that are neither a named session, the assistant nor Hussain: {dict(other.most_common(8))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
