"""Gate for R-CL1082-1 (F35 / CL-1082, session A2): does a finder REPORT a sitting raise whose every question id a
LATER addendum rules, and only such a raise? Pre-registered in `research/R-CL1082-1-answered-later.md` section 5
(commit b08f6df0) BEFORE this file existed. Prints to stdout; writes only into temporary directories.

Plant ids are assembled at run time so no ruling-id-shaped literal sits in this file (the citation census,
`tests/test_cl115_cited_rulings.py`, reads `scripts/`).

    py -3.14 scripts/mc_r_cl1082_1_answered_later.py
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL            # noqa: E402
from adaptive_apex.governance import ruling_record as RR  # noqa: E402

R24 = {
    "red": ["P2-P5: a multi-id, partial, negated or held later sentence is never reported"],
    "green": ["P1: a raise whose one id is ruled cleanly later is reported",
              "live: 1529 and 1634 reported, 760 reported as the known false match, 789/790/1541/1624 not"],
    "same_path": "find()",
    "seeds": {"fixed": [1082], "fresh": "none: nothing is sampled (declared, unused)"},
}
RID = re.compile(r"\bR-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+\b")


def ruled_in(ledger: str) -> dict:
    out = {}
    for m in RR._ADDENDUM.finditer(ledger):
        n, b = int(m.group(1)), m.group(0)
        for seg in RR.ruled_segments(b):
            for s in RR.sentences(seg):
                if not RR.is_ruled_segment(s) or RR._PARTIAL.search(s) or RR._DEFERRED.search(s):
                    continue
                for rid in set(RID.findall(s)):
                    out.setdefault(rid, []).append(n)
    return out


def find(ledger: str, items) -> dict:
    """item id -> (its question ids, the later addenda), only when EVERY question id is ruled later."""
    idx, out = ruled_in(ledger), {}
    for it in items:
        mm = re.match(r"ADD-(\d+)", it.id)
        if not mm:
            continue
        n = int(mm.group(1))
        rids = sorted(set(RID.findall(it.waits_on + " " + it.title)))
        if rids and all(any(a > n for a in idx.get(r, [])) for r in rids):
            out[it.id] = (rids, sorted({a for r in rids for a in idx[r] if a > n}))
    return out


def fixture(later: str, two_ids: bool = False) -> tuple:
    x1, x2 = "R-" + "PLT" + "-1", "R-" + "PLT" + "-2"
    ask = f"One raised for Hussain: {x1}" + (f" and {x2}" if two_ids else "") + "."
    led = (f"## Addendum 9001 — fixture\n\nRULINGS: {ask}\nFILES: none.\n\n"
           f"## Addendum 9006 — fixture\n\nRULINGS: {later.replace('X1', x1)}\nFILES: none.\n")
    d = Path(tempfile.mkdtemp(prefix="r1082_"))
    (d / "MILESTONE_LEDGER.md").write_text(led, encoding="utf-8")
    items = [i for i in RL._ledger_items(str(d)) if i.id.startswith("ADD-9001")]
    return led, items


def main() -> int:
    plants = {
        "P1": (fixture('X1 RULED by Hussain, *"yes"* (option A).'), True),
        "P2": (fixture('X1 RULED by Hussain, *"yes"* (option A).', two_ids=True), False),
        "P3": (fixture('X1 RULED by Hussain, *"yes"*; part 2 still open.'), False),
        "P4": (fixture("X1 NOT ruled by Hussain."), False),
        "P5": (fixture("X1 HELD by Hussain, not ruled."), False),
    }
    ok = True
    for name, ((led, items), want) in plants.items():
        got = bool(find(led, items))
        print(f"{name}: items {[i.id for i in items]} reported {got} (want {want})")
        ok &= bool(items) and got == want
    live_led = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    live_items = RL._ledger_items(str(REPO))
    rep = find(live_led, live_items)
    print("live reported", len(rep), sorted(rep))
    must, mustnot = {"ADD-1529", "ADD-1634", "ADD-760"}, {"ADD-789", "ADD-790", "ADD-1541", "ADD-1624"}
    live_ok = must <= set(rep) and not (mustnot & set(rep))
    ids_before = [i.id for i in live_items]
    ids_after = [i.id for i in RL._ledger_items(str(REPO))]
    same = ids_before == ids_after
    print(f"live: must {sorted(must - set(rep)) or 'all'} present, mustnot {sorted(mustnot & set(rep)) or 'none'} "
          f"reported; membership unchanged by the finder {same}")
    ok = ok and live_ok and same
    print("GREEN: the finder reports, and only reports" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
