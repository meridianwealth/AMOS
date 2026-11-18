"""CL-843 four steps, STEP 1 measurement, read-only: each option for "who receives a reopen" broken on
our own stores. Reads the assignment board, the activity records `stall_reader.load` reads (commits,
builder progress, close queue), and the session registry folder AS IT IS NOW. Writes nothing.

    py -3.14 research/measure_cl843_reopen_options.py [--since 2026-10-01] [--now EPOCH]

Sections printed:
  A  every `reopened` event: who it landed on, what happened next on that cluster, and whether the
     landed-on session acted anywhere after the reopen's date (option i, the status quo).
  B  every release (CL-756 pooling): days until the cluster was handed again (what option ii hands to).
  C  the registry now: each name, LIVE or not, its process start (option ii's reading, and its
     restart spread after the 2026-11-18 15:46Z machine stop).
  D  leases (option E): for a lease of L hours renewed by any activity of the holder, how many hands of
     sessions that later came back would have expired (false expiries), and how late a dead holder's
     hand expires.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS  # noqa: E402
from adaptive_apex.governance import build_progress as BP  # noqa: E402
from adaptive_apex.governance import live_root as LR  # noqa: E402
from adaptive_apex.governance import shell_law as SL  # noqa: E402
from adaptive_apex.governance import stall_reader as SR  # noqa: E402

DAY = 86400.0


def day0(d: str) -> float:
    return datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()


def iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def retired(s: str) -> bool:
    return "prod-" in (s or "")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-10-01")
    ap.add_argument("--now", type=float, default=None)
    a = ap.parse_args(argv)
    now = a.now if a.now is not None else time.time()
    live = Path(LR.live_root(None))
    events = AS._rows(AS.ledger_path())
    d = SR.load(live, live, since=a.since, registry=None)
    act = defaultdict(list)
    for x in d["activity"]:
        act[SR.norm_session(x.session)].append(x.t)
    for s in act:
        act[s].sort()

    # ---- A: reopen outcomes ------------------------------------------------------------------
    print("A. REOPENS (option i, the status quo)")
    by_cluster = defaultdict(list)
    for i, e in enumerate(events):
        if e.get("cluster"):
            by_cluster[e["cluster"]].append((i, e))
    outcomes = Counter()
    rows = []
    for i, e in enumerate(events):
        if e.get("event") != "reopened":
            continue
        tgt = e.get("session") or ""
        t0 = day0(e["on"])
        later_acts = [t for t in act.get(SR.norm_session(tgt), []) if t >= t0]
        nxt = None
        for j, f in by_cluster[e["cluster"]]:
            if j > i and f.get("event") in ("closed", "handed", "withdrawn", "reopened"):
                nxt = f
                break
        if nxt is None:
            kind = "STILL_OPEN"
        elif nxt["event"] == "closed" and nxt.get("release"):
            kind = "RELEASED_BY_TARGET" if nxt.get("by") == tgt else "RELEASED_BY_OTHER"
        elif nxt["event"] == "closed":
            kind = "CLOSED_BY_TARGET" if nxt.get("by") == tgt else "CLOSED_BY_OTHER"   # `session` is always the holder
        else:
            kind = nxt["event"].upper()
        lag = (day0(nxt["on"]) - t0) / DAY if nxt else (now - t0) / DAY
        cls = "retired" if retired(tgt) else "current"
        alive = "acted-after" if later_acts else "never-acted-after"
        outcomes[(cls, alive, kind)] += 1
        rows.append((e["on"], e["cluster"], tgt, cls, alive, kind, round(lag, 1)))
    for r in rows:
        print("  ", *r)
    print("  totals (target class, acted after the reopen's date, next event):")
    for k, n in sorted(outcomes.items()):
        print("    ", k, n)
    stuck = [r for r in rows if r[5] == "STILL_OPEN"]
    print(f"  still OPEN now: {len(stuck)}; of them on a session that never acted after: "
          f"{sum(1 for r in stuck if r[4] == 'never-acted-after')}")

    # ---- B: release to re-hand latency --------------------------------------------------------
    print("\nB. RELEASES (the pool option ii hands to)")
    lags, never, never_open = [], 0, []
    from adaptive_apex.governance import handoff_check as HC
    table, open_now = HC.cluster_table(), {str(r).replace("CL-", "") for r in HC.live_open_rows()}
    fold = AS.fold(events)
    for i, e in enumerate(events):
        if not (e.get("event") == "closed" and e.get("release")):
            continue
        nxt = next((f for j, f in by_cluster[e["cluster"]] if j > i and f.get("event") == "handed"), None)
        if nxt is None:
            never += 1
            c = table.get(e["cluster"])
            held = {str(r).replace("CL-", "") for r in (getattr(c, "rows", ()) or ())}
            last = (fold.get(e["cluster"]) or [None])[-1]
            if held & open_now and last is not None and last.released:
                never_open.append(e["cluster"])
        else:
            lags.append((day0(nxt["on"]) - day0(e["on"])) / DAY)
    lags.sort()
    if lags:
        q = lambda p: lags[min(len(lags) - 1, int(p * len(lags)))]
        print(f"  releases {len(lags) + never}; re-handed {len(lags)} (days: median {q(0.5):.1f}, "
              f"p90 {q(0.9):.1f}, max {lags[-1]:.1f}); never re-handed {never}")
    never_open = sorted(set(never_open))
    print(f"  clusters released, never re-handed, still released now WITH open rows: {len(never_open)}")
    print("    " + ", ".join(never_open))

    # ---- C: the registry now -------------------------------------------------------------------
    print("\nC. SESSION REGISTRY NOW (option ii's reading)")
    reg = BP.registry_names(SL.SESSIONS_DIR, BP.pid_alive) if os.path.isdir(SL.SESSIONS_DIR) else None
    starts = defaultdict(list)
    for n in sorted(os.listdir(SL.SESSIONS_DIR)) if reg is not None else []:
        if not n.endswith(".json"):
            continue
        try:
            e = json.load(open(os.path.join(SL.SESSIONS_DIR, n), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if e.get("name"):
            starts[e["name"]].append((e.get("startedAt", 0) / 1000.0, BP.pid_alive(e)))
    for name in sorted(starts):
        print("  ", name, reg.get(name, "absent"), "; ".join(f"{iso(s)} alive={al}" for s, al in starts[name]))
    stop = datetime(2026, 11, 18, 15, 46, tzinfo=timezone.utc).timestamp()
    after = sorted(s for v in starts.values() for s, al in v if al and s >= stop)
    if after:
        print(f"  live processes started after the 15:46Z stop: {len(after)}, first {iso(after[0])}, "
              f"last {iso(after[-1])}, spread {(after[-1] - after[0]) / 60:.0f} min")
    holders = {SR.norm_session(h.session) for h in d["hands"] if h.closed_on is None}
    running = {SR.norm_session(k) for k, v in (reg or {}).items() if v == "LIVE"}
    print(f"  OPEN-hand holders {len(holders)}; read running now {len(holders & running)}; "
          f"not running {sorted(holders - running)}")

    # ---- D: leases ------------------------------------------------------------------------------
    print("\nD. LEASES renewed by any activity of the holder (option E)")
    hands = [h for h in d["hands"]]
    for L in (24, 48, 72, 120, 168):
        false_exp, true_exp, late = 0, 0, []
        for h in hands:
            s = SR.norm_session(h.session)
            ts = act.get(s, [])
            start = day0(h.handed_on)
            end = day0(h.closed_on) + DAY if h.closed_on else now
            prev = max([t for t in ts if t <= start] or [start])
            inside = [t for t in ts if start < t <= end]
            expired_at = None
            for t in inside + [end]:
                if t - prev > L * 3600:
                    expired_at = prev + L * 3600
                    break
                prev = t
            if expired_at is None:
                continue
            if any(t > expired_at for t in ts):
                false_exp += 1
            else:
                true_exp += 1
                late.append(L)
        print(f"  L={L:>3} h: hands {len(hands)}; would expire under a holder who acted again later "
              f"{false_exp}; under a holder who never acted again {true_exp} (each {L} h after its last act)")

    # ---- E: the step-3 options, broken on the same reopens (added in step 3) ---------------------
    print("\nE. STEP-3 OPTIONS on the 63 reopens")
    print("  (ii-c) suspect at the reopen's nightly, confirm at the next one; any act of the closer in")
    print("  between refutes. Activity can only PREVENT the release; only two registry readings cause it.")
    print("  The board dates a nightly by day only, so the window between readings is bracketed at 24 h and 48 h.")
    for W in (24, 48):
        unref_live, unref_dead, ref_live = 0, 0, 0
        for r_on, cluster, tgt, cls, alive, kind, lag in rows:
            t0 = day0(r_on)
            ts = act.get(SR.norm_session(tgt), [])
            refuted = any(t0 <= t < t0 + W * 3600 for t in ts)
            if alive == "acted-after":
                if refuted:
                    ref_live += 1
                else:
                    unref_live += 1
            elif not refuted:
                unref_dead += 1
        print(f"   window {W} h: closers who acted again later: refuted {ref_live}, NOT refuted {unref_live} "
              f"(exposed to a false release IF the registry also read them stopped at both nightlies); "
              f"closers who never acted again, not refuted {unref_dead} (released after one day)")
    print("  (L) reopen-only lease: release unless the closer acts within L of the reopen's day start")
    for L in (24, 48, 72, 120, 168):
        fe, te = 0, 0
        for r_on, cluster, tgt, cls, alive, kind, lag in rows:
            t0 = day0(r_on)
            ts = act.get(SR.norm_session(tgt), [])
            if any(t0 <= t < t0 + L * 3600 for t in ts):
                continue
            if alive == "acted-after":
                fe += 1
            else:
                te += 1
        print(f"   L={L:>3} h: released though the closer acted again later {fe}; "
              f"released, closer never acted again {te}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
