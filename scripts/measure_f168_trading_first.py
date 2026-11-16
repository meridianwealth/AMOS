"""F168-TRADING-FIRST station-1 measurement (CL-683, CL-684, CL-685), read-only.

Session A5, 2026-11-16. Re-verifies the three rows' Evidence cells from the
estate's own stores (fault-build-order station 1) and measures the candidate
headline figures for CL-685, so the rulings Hussain owns are put with numbers
beside them. It writes nothing and decides nothing; no decision path reads it.

    py -3.14 scripts/measure_f168_trading_first.py [--root LIVE] [--vault VAULT]
                                                   [--since 2026-11-12] [--json]

What each section reads (R1: every figure's source is named in its own line):
  A  the paper book            data/tester/t1_state.jsonl (last row per (strategy, last_date))
  B  forward evidence          the same rows' bar_equity, through testing/evidence_sizing.evidence_sizing
  C  creation output           data/loop_state/bg_passes.jsonl, bg_failures.jsonl (run_on)
  D  build capacity by class   data/governance/assignments/assignments.jsonl (handed events)
                               joined to the vault register's row tag (05-build/open-items.md)
  E  rulings asked of Hussain  the register rows with YES in Needs-a-ruling, by tag and status
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

LIVE_DEFAULT = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"


def _jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except OSError:
        return None
    return out


def iso_week(day: str) -> str:
    y, w, _ = dt.date.fromisoformat(day[:10]).isocalendar()
    return f"{y}-W{w:02d}"


# ------------------------------------------------------------------ A, B paper
def _is_hold(sid: str) -> bool:
    """A buy-and-hold paper leg, by its id's own prefix (judgement_record's
    HOLD- prefix; BH- for the hand-registered ISUS hold)."""
    return sid.startswith("HOLD-") or sid.startswith("BH-")


def paper(root):
    rows = _jsonl(os.path.join(root, "data/tester/t1_state.jsonl"))
    if rows is None:
        return {"error": "t1_state.jsonl ABSENT"}
    # A step (sid, last_date) is written once per run and RE-WRITTEN by later
    # runs that replay it: measured 2026-11-16, 806 of 954 steps carry more
    # than one row, and a replay of a step whose entry already happened writes
    # trades_this_step 0 with held unchanged. So "last row per step" UNDER-counts
    # (it read 5 trades in all, against 40 positions held). Two readers are kept
    # and reported side by side: MAX trades_this_step per step, and the count of
    # changes in `held` between consecutive steps (an entry from flat counts 1).
    step = {}                       # (sid, last_date) -> last row written for that step
    step_max = collections.Counter()  # (sid, last_date) -> max trades_this_step seen
    equity = collections.defaultdict(dict)   # sid -> {date: equity}, last write wins
    latest = {}
    for r in rows:
        sid = r.get("strategy_id")
        latest[sid] = r
        d = r.get("last_date")
        if d:
            step[(sid, d)] = r
            step_max[(sid, d)] = max(step_max[(sid, d)], int(r.get("trades_this_step") or 0))
        for pair in r.get("bar_equity") or []:
            try:
                equity[sid][pair[0]] = float(pair[1])
            except (TypeError, ValueError, IndexError):
                pass
    flips = collections.Counter()   # (sid, last_date) -> held changed into this step
    per_sid = collections.defaultdict(list)
    for (sid, d), r in step.items():
        per_sid[sid].append((d, bool(r.get("held"))))
    for sid, seq in per_sid.items():
        prev = False
        for d, h in sorted(seq):
            if h != prev:
                flips[(sid, d)] += 1
            prev = h
    by_week = collections.defaultdict(lambda: {"trades": 0, "traded": set(), "stepped": set(),
                                               "flips": 0, "flipped": set(),
                                               "timing_flips": 0, "timing_flipped": set()})
    for (sid, d), r in step.items():
        w = by_week[iso_week(d)]
        w["stepped"].add(sid)
        n = step_max[(sid, d)]
        if n:
            w["trades"] += n
            w["traded"].add(sid)
        if flips[(sid, d)]:
            w["flips"] += flips[(sid, d)]
            w["flipped"].add(sid)
            if not _is_hold(sid):
                w["timing_flips"] += flips[(sid, d)]
                w["timing_flipped"].add(sid)
    book = sorted(k for k in latest if k)
    bh = [s for s in book if _is_hold(s)]
    ever = {sid for (sid, _d), n in step_max.items() if n}
    weeks = {k: {"trades_max": v["trades"], "traded_max": len(v["traded"]),
                 "held_flips": v["flips"], "flipped": len(v["flipped"]),
                 "timing_flips": v["timing_flips"], "timing_flipped": len(v["timing_flipped"]),
                 "stepped": len(v["stepped"])}
             for k, v in sorted(by_week.items())}
    return {"book": len(book), "book_named_hold": len(bh), "ever_traded": len(ever),
            "never_traded": len(book) - len(ever), "weeks": weeks,
            "held_now": sum(1 for s in book if latest[s].get("held")),
            "newest_step": max((d for (_s, d) in step), default=None),
            "_equity": equity}


def forward_evidence(equity):
    from adaptive_apex.testing import evidence_sizing as es
    status = collections.Counter()
    lower_pos, n_bars = [], []
    for sid, series in equity.items():
        days = sorted(series)
        eq = [series[d] for d in days]
        rets = [eq[i] / eq[i - 1] - 1.0 for i in range(1, len(eq)) if eq[i - 1] > 0]
        rec = es.evidence_sizing(rets)
        status[rec.status] += 1
        n_bars.append(len(rets))
        lo = getattr(rec, "edge_lower_95", None)
        if lo is not None and lo > 0:
            lower_pos.append(sid)
    n_bars.sort()
    return {"strategies": len(equity), "status": dict(status),
            "rolling_lower95_positive": len(lower_pos),
            "rolling_lower95_positive_ids": sorted(lower_pos),
            "forward_bars_median": n_bars[len(n_bars) // 2] if n_bars else None,
            "forward_bars_max": n_bars[-1] if n_bars else None,
            "g62_window_bars": es.G62_WINDOW_BARS,
            "g62_met": 0 if not n_bars or n_bars[-1] < es.G62_WINDOW_BARS else None}


# -------------------------------------------------------------------- C creation
def creation(root):
    out = {}
    for name in ("bg_passes", "bg_failures"):
        rows = _jsonl(os.path.join(root, f"data/loop_state/{name}.jsonl"))
        if rows is None:
            out[name] = "ABSENT"
            continue
        wk = collections.Counter()
        fam = collections.Counter()
        for r in rows:
            d = str(r.get("run_on") or "")[:10]
            if re.match(r"\d{4}-\d\d-\d\d$", d):
                wk[iso_week(d)] += 1
            if name == "bg_passes":
                fam[r.get("family")] += 1
        out[name] = {"rows": len(rows), "newest": max((str(r.get("run_on") or "") for r in rows), default=None),
                     "by_week_last8": dict(sorted(wk.items())[-8:])}
        if name == "bg_passes":
            out[name]["by_family"] = dict(fam)
    return out


# ---------------------------------------------------------- register (vault)
ROW = re.compile(r"^\| \*\*CL-(\d+)\*\* \|")
TAG = re.compile(r"\*\*\[([A-Z ,/-]+?)(?:,[^\]]*)?\]\*\*")


def register(vault):
    path = os.path.join(vault, "05-build", "open-items.md")
    rows = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            m = ROW.match(line)
            if not m:
                continue
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
            t = TAG.search(cells[1]) if len(cells) > 1 else None
            status = cells[-1] if cells else ""
            open_ = bool(re.match(r"^(\*\*)?OPEN", status)) or (
                "OPEN" in status and "~~OPEN~~" not in status and "FIXED" not in status
                and "CLOSED" not in status and "STRUCK" not in status)
            ruling = len(cells) >= 3 and cells[-3].startswith("**YES**")
            rows[f"CL-{m.group(1)}"] = {"tag": (t.group(1).strip() if t else "?"),
                                       "open": open_, "ruling_yes": ruling,
                                       "width": len(cells)}
    return rows


def capacity(root, reg, since):
    ev = _jsonl(os.path.join(root, "data/governance/assignments/assignments.jsonl")) or []
    hands = [e for e in ev if e.get("event") == "handed" and str(e.get("on", "")) >= since]
    by_tag = collections.Counter()
    clusters = collections.Counter()
    for e in hands:
        tags = collections.Counter(reg.get(r, {}).get("tag", "?") for r in e.get("rows", []))
        top = tags.most_common(1)[0][0] if tags else "?"
        clusters[top] += 1
        by_tag.update(tags)
    return {"hands_since": since, "hands": len(hands),
            "hands_by_majority_tag": dict(clusters.most_common()),
            "rows_by_tag": dict(by_tag.most_common())}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=LIVE_DEFAULT)
    ap.add_argument("--vault", default=None)
    ap.add_argument("--since", default="2026-11-12")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.vault is None:
        from adaptive_apex.governance.vault_path import vault_root
        a.vault = str(vault_root())
    p = paper(a.root)
    eq = p.pop("_equity", {})
    reg = register(a.vault)
    open_rows = {k: v for k, v in reg.items() if v["open"]}
    out = {
        "A_paper": p,
        "B_forward_evidence": forward_evidence(eq) if eq else "no equity",
        "C_creation": creation(a.root),
        "D_capacity": capacity(a.root, reg, a.since),
        "E_register": {"rows": len(reg), "open": len(open_rows),
                       "open_by_tag": dict(collections.Counter(v["tag"] for v in open_rows.values()).most_common()),
                       "open_ruling_yes_by_tag": dict(collections.Counter(
                           v["tag"] for v in open_rows.values() if v["ruling_yes"]).most_common()),
                       "misshaped_width": sum(1 for v in reg.values() if v["width"] != 10)},
    }
    print(json.dumps(out, indent=1, default=sorted))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
