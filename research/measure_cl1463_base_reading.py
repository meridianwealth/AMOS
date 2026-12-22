"""CL-1463 (F347): what a base reading in the close's T check could clear, read from the live records.

Read-only. Over `finished` NOT_CLOSED closes in data/governance/close_queue.jsonl dated on or after --since
whose ONLY failing check is T, each test red's cause (red_cause, CL-599) is read and the red is put in one class:

  BASE_LOCATED  red_cause located it "already red at the window's start (the hand-out day)";
  BASE_NIGHTLY  the node is a test new_failure of a nightly promotion (data/governance/promotion_acts.jsonl)
                dated strictly BEFORE the cluster's hand date (the newest `handed` event for the cluster in
                data/governance/assignments/assignments.jsonl at or before the submit): a PROXY for "red at the
                fold's base", stated as one. The nightly reads the whole working line, so a node red there before
                the hand was red before this fold could have turned it.
  ENV           red_cause's ENV (green on a clean probe at the same commits);
  OWN / PEER    as labelled;
  OTHER_*       anything else (mostly unlocated over the probe budget), split by the nightly record: red in a
                nightly between the hand and the submit (the fold's window), red only in nightlies on or after
                the submit (arrived after the fold: the run starts at the tip, CL-861), or in no nightly.

A close is counted CLEARABLE-BY-BASE when every one of its test reds is BASE_LOCATED or BASE_NIGHTLY, and
CLEARABLE-BY-BASE-OR-ENV when every red is BASE_* or ENV. Both are upper bounds on what a T change could clear:
G, A, R did not run on a T-failed close and could still fail. The nightly record begins 2026-12-07, so a hand
before then has fewer nights to be seen red in: BASE_NIGHTLY is a lower bound on the true base-red count.

Usage: py -3.14 research/measure_cl1463_base_reading.py [--since 2026-11-25] [--live ROOT]
"""
from __future__ import annotations

import argparse
import ast
import collections
import json
from pathlib import Path

LIVE = Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")


def _rows(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def bad_checks(lines):
    out = set()
    for ln in lines or []:
        s = ln.strip()
        if s.startswith("BAD ") and "NOT RUN" not in s:
            out.add(s[4:].split()[0])
    return out


def nightly_reds(root: Path):
    """[(date, set of test node ids)] from each promotion act's new_failures (gates dropped)."""
    out = []
    for r in _rows(root / "data/governance/promotion_acts.jsonl"):
        e = r.get("event")
        if isinstance(e, str):
            try:
                e = ast.literal_eval(e)
            except (ValueError, SyntaxError):
                continue
        nf = {x for x in (e or {}).get("new_failures", []) if not str(x).startswith("gate:")}
        out.append((str(r.get("t", ""))[:10], nf))
    return out


def hand_dates(root: Path):
    """cluster -> sorted list of handed dates (YYYY-MM-DD)."""
    out = collections.defaultdict(list)
    for r in _rows(root / "data/governance/assignments/assignments.jsonl"):
        if r.get("event") == "handed":
            k = r.get("cluster") or r.get("key")
            if k:
                out[k].append(str(r.get("on") or r.get("t") or "")[:10])
    return {k: sorted(v) for k, v in out.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-11-25")
    ap.add_argument("--live", default=str(LIVE))
    a = ap.parse_args(argv)
    root = Path(a.live)
    rows = _rows(root / "data/governance/close_queue.jsonl")
    submitted = {r["id"]: r for r in rows if r.get("event") == "submitted"}
    nights = nightly_reds(root)
    hands = hand_dates(root)
    fin = [r for r in rows if r.get("event") == "finished" and str(r.get("t", "")) >= a.since
           and r.get("outcome") == "NOT_CLOSED" and bad_checks(r.get("lines")) == {"T"}]
    per_red = collections.Counter()
    per_close = collections.Counter()
    no_hand = 0
    after_only = []
    examples = []
    for r in fin:
        sub = submitted.get(r["id"], {})
        cl = sub.get("cluster") or r["id"].split("-")[0]
        st = str(sub.get("t", ""))[:10]
        hd = [d for d in hands.get(cl, []) if d and d <= st]
        hand = hd[-1] if hd else None
        if hand is None:
            no_hand += 1
        before = set().union(*[nf for d, nf in nights if hand and d < hand]) if hand else set()
        during = set().union(*[nf for d, nf in nights if hand and hand <= d < st]) if hand else set()
        after = set().union(*[nf for d, nf in nights if d >= st])
        classes = []
        for c in r.get("causes") or []:
            if c.get("kind") != "test":
                continue
            ev = c.get("evidence") or ""
            if c.get("label") == "UNKNOWN" and "already red at the window" in ev:
                k = "BASE_LOCATED"
            elif c.get("red") in before:
                k = "BASE_NIGHTLY"
            elif c.get("label") in ("ENV", "OWN", "PEER"):
                k = c["label"]
            elif c.get("red") in during:
                k = "OTHER_RED_IN_FOLD_WINDOW"
            elif c.get("red") in after:
                k = "OTHER_RED_ONLY_AFTER_SUBMIT"
            else:
                k = "OTHER_NEVER_NIGHTLY"
            classes.append(k)
            per_red[k] += 1
        s = set(classes)
        after_only.append(bool(s) and s <= {"BASE_LOCATED", "BASE_NIGHTLY", "ENV", "OTHER_RED_ONLY_AFTER_SUBMIT"})
        if not s:
            per_close["(no test causes)"] += 1
        elif s <= {"BASE_LOCATED", "BASE_NIGHTLY"}:
            per_close["CLEARABLE-BY-BASE"] += 1
            examples.append(r["id"])
        elif s <= {"BASE_LOCATED", "BASE_NIGHTLY", "ENV"}:
            per_close["CLEARABLE-BY-BASE-OR-ENV"] += 1
        elif s <= {"ENV"}:
            per_close["ENV-ONLY"] += 1
        else:
            per_close["NOT CLEARABLE (" + "+".join(sorted(s - {"BASE_LOCATED", "BASE_NIGHTLY", "ENV"})) + ")"] += 1
    print(f"T-only NOT_CLOSED since {a.since}: {len(fin)} (no hand date found: {no_hand})")
    print("test reds by class:", dict(per_red.most_common()))
    print("closes:")
    for k, v in sorted(per_close.items(), key=lambda kv: -kv[1]):
        print(f"  {v:3d}  {k}")
    print("clearable-by-base ids:", examples[:12])
    print("closes with NO red located or seen before the submit (every red OWN-free and seen only after"
          " the submit, ENV, or base):", sum(1 for v in after_only if v))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
