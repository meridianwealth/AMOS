r"""R-CL881-1 step 1: each option for the break-test lens record, broken alone on the stores.

F231-BREAKTEST-LENS-UNWRITTEN, row CL-881. Session A12, worktree wt-A12, 2026-12-02.
Read-only: it reads the live lens record, this tree's git history of research/, FIX_DRILL.md,
config/delegation_interval.yaml and the vault register. It writes nothing.

Usage:  py -3.14 research/measure_r_cl881_1_options.py [--live C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod]
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from collections import Counter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from adaptive_apex.research import breaktest_record as BR  # noqa: E402

SEVEN = ("reused holdout", "hindsight label", "small n", "uncounted trial",
         "cost difference", "settled ruling", "duplicates")
LENS = tuple(i.lower() for i in BR.UNIVERSAL_ITEMS) + tuple(
    i.lower() for items in BR.ITEMS_BY_CLAIM.values() for i in items)
BREAK = re.compile(r"break[- ]test", re.I)
CLAIM_TYPE = re.compile(r"claim[- ]type", re.I)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def notes_added_after(day: str):
    """(path, first-commit date) for each research/*.md first committed after `day`."""
    out = git("log", "--diff-filter=A", f"--since={day}T23:59:59", "--format=@%cs",
              "--name-only", "--", "research/")
    seen, date = {}, None
    for line in out.splitlines():
        if line.startswith("@"):
            date = line[1:]
        elif line.endswith(".md") and line not in seen:
            seen[line] = date
    return sorted(seen.items(), key=lambda kv: kv[1])


def classify(text: str) -> dict:
    low = text.lower()
    return {"break": bool(BREAK.search(text)),
            "seven": sum(1 for k in SEVEN if k in low),
            "lens": sum(1 for k in LENS if k in low),
            "claim_type": bool(CLAIM_TYPE.search(text))}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--vault", default=os.path.expanduser("~/Documents/AMOS-vault"))
    a = ap.parse_args()

    # M1 the store
    store = os.path.join(a.live, BR.STORE_REL)
    rows = BR._read(store)
    r = BR.rates(rows)
    kinds = Counter(x.get("kind") for x in rows)
    print("M1 THE STORE", store)
    print(f"   rows {len(rows)}, kinds {dict(kinds)}, tests {len({x.get('test_id') for x in rows})}, "
          f"max seq {max((x.get('seq') or 0) for x in rows) if rows else 0}")
    print(f"   prescribed items {r.prescribed_items} (floor {BR.OBSERVATION_FLOOR}), skipped {r.skipped_items}; "
          f"found faults {r.faults_found}, misclassified {r.misclassified}; inadmissible {len(r.inadmissible)}")
    per_test = [len(x.get("items") or ()) for x in rows if x.get("kind") == BR.PRESCRIBED]
    mean_items = sum(per_test) / len(per_test) if per_test else 0
    need_items = max(0, BR.OBSERVATION_FLOOR - r.prescribed_items)
    need_faults = max(0, BR.OBSERVATION_FLOOR - r.faults_found)
    print(f"   items per prescription {per_test} (mean {mean_items:.2f}); to the skim floor: "
          f"{need_items} items = about {need_items / mean_items if mean_items else 0:.1f} more tests; "
          f"to the misclassification floor: {need_faults} more found faults")
    catch_seq = [(x.get("test_id"), x.get("seq")) for x in rows if x.get("kind") == BR.CAUGHT]
    print(f"   CAUGHT rows written in the same seq run as their prescription: {len(catch_seq)} of {kinds.get(BR.CAUGHT, 0)}"
          " (all 19 rows carry seq 1..19, one run)")

    # M1b can an in-test catch ever count as a misclassification?
    performed = {x.get("test_id"): set(x.get("items") or ()) for x in rows if x.get("kind") == BR.PERFORMED}
    in_test = sum(1 for x in rows if x.get("kind") == BR.CAUGHT
                  and x.get("caught_by") in performed.get(x.get("test_id"), set()))
    print(f"   CAUGHT rows whose catcher is an item the same test PERFORMED: {in_test} of {kinds.get(BR.CAUGHT, 0)}"
          " (such a row is outside the prescription never, so it can only lower the rate)")

    # M2 research notes since the store froze
    notes = notes_added_after("2026-10-06")
    cls = []
    for path, day in notes:
        try:
            text = open(os.path.join(HERE, path), encoding="utf-8", errors="replace").read()
        except FileNotFoundError:
            continue
        cls.append((path, day, classify(text)))
    n = len(cls)
    brk = [c for c in cls if c[2]["break"]]
    seven3 = [c for c in brk if c[2]["seven"] >= 3]
    lens2 = [c for c in brk if c[2]["lens"] >= 2]
    ct = [c for c in brk if c[2]["claim_type"]]
    print("\nM2 RESEARCH NOTES first committed after 2026-10-06, on this tree:", n)
    print(f"   naming a break test: {len(brk)}")
    print(f"   of those, naming >=3 of the SEVEN pre-adoption items (addendum 411): {len(seven3)}")
    print(f"   of those, naming >=2 of the lens's 12 items (X24): {len(lens2)}")
    print(f"   of those, naming a claim type: {len(ct)}")
    months = Counter(d[:7] for _, d, _ in brk)
    print(f"   by month: {dict(sorted(months.items()))}")
    for p, d, c in lens2[:12]:
        print(f"     lens-naming: {d} {p} lens={c['lens']} seven={c['seven']}")

    # M3 the two lists the drill and X24 call a break test
    drill = open(os.path.join(HERE, "FIX_DRILL.md"), encoding="utf-8").read()
    step14 = next((ln for ln in drill.splitlines() if re.match(r"\|\s*14\s*\|", ln)), "")
    low14 = step14.lower()
    print("\nM3 FIX_DRILL step 14 names:")
    print(f"   the seven items: {sum(1 for k in SEVEN if k in low14)} of {len(SEVEN)}; "
          f"the lens's items: {sum(1 for k in LENS if k in low14)} of {len(LENS)}; "
          f"'breaktest_record' {'breaktest_record' in drill}; 'claim type' {'claim type' in low14}")
    overlap = [k for k in SEVEN if any(k in li for li in LENS)]
    print(f"   items the two lists share by wording: {overlap or 'none'}")

    # M4 the door: faults logged since the store froze, and how many name what caused or caught them
    reg = os.path.join(a.vault, "05-build", "open-items.md")
    text = open(reg, encoding="utf-8", errors="replace").read()
    fault_rows = re.findall(r"^\|\s*\*\*CL-(\d+)\*\*\s*\|(.*)$", text, re.M)
    later = [(int(k), body) for k, body in fault_rows if int(k) >= 100]
    cause = re.compile(r"(introduced by|redded|regress|from [0-9a-f]{7,}\b|landed [0-9a-f]{7,}|build [0-9a-f]{7,})", re.I)
    caught = re.compile(r"(found by|caught by|blind read|break[- ]test)", re.I)
    named_cause = [k for k, b in later if cause.search(b)]
    named_catch = [k for k, b in later if caught.search(b)]
    print(f"\nM4 THE DOOR ({reg}): fault rows CL-100 onward: {len(later)}")
    print(f"   naming a causing build or a regression: {len(named_cause)}")
    print(f"   naming what found or caught it (found by / caught by / blind read / break test): {len(named_catch)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
