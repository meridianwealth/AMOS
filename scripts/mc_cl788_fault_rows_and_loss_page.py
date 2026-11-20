r"""MC gate for F46 / CL-788: the fault log's row reader, and the register-shape alarm on a LOSS.

    py -3.14 scripts/mc_cl788_fault_rows_and_loss_page.py [--worlds 300] [--seed N]

PRE-REGISTERED (fixed before this script was written; research/R-CL788-register-shape-confirm.md,
section 8, which amends section 7: the clauses are scored on two REFERENCE policies written from
section 6, with HEAD's own functions imported as the plants).

  REF-reader (c1)  as AMENDED in section 10 (run 1 FAILED G2 and G3, section 9): a line matching
                   `_ID` is a fault row; cells by `id_registry._cells` (imported), each re-escaped
                   to its written bytes; at FAULT_LOG_HEADER's width it is yielded, any other is
                   NAMED as mis-shaped.
  REF-alarm (1c)   HEAD's `rules.register_shape(root, vault=...)` unchanged, then its candidate for a
                   register DROPPED iff daemon_alive.get("shared_watch") is True and (the register's
                   text is empty, or `shared_watch.open_events(root)` holds an event whose file is
                   "register-<stem>"). Nothing else is dropped.
  G1  every row REF-reader yields routes as its truth (id, ruling_cell class, Status): 0 mis-routes
  G2  every damaged row is yielded and routed right, or named: 0 lost
  G3  undamaged rows route identically under REF-reader and HEAD's `_fault_rows`: 0 differences;
      and on a copy of the LIVE fault log: 0 differences
  G4  shared_watch alive and the register EMPTY or carrying an open loss event: REF-alarm yields no
      register_shape candidate; every other world: exactly HEAD's candidates. World sanity: SOUND
      worlds yield no HEAD candidate, RE-RENDERED and EMPTY worlds yield one (else malformed = fail)
  G5  shared_watch alive and an open loss event: REF-alarm + HEAD's shared_file_loss = 1 P1 page;
      under P-B, 2 in every such world whose register is not SOUND
  P-A HEAD's `rulings._fault_rows` in REF-reader's place: G1 or G2 must read RED
  P-B HEAD's `rules.register_shape` unwrapped: G4 and G5 must read RED

No clock is read; a world is determined by (seed, index). Exit 0 when every gated clause holds and
both plants bite, 1 when one fails (named), 2 on misuse.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rules as RU                     # noqa: E402
from adaptive_apex.alerts import rulings as RL                   # noqa: E402
from adaptive_apex.governance import register_shape as RS        # noqa: E402
from adaptive_apex.governance import shared_watch as SW          # noqa: E402
from adaptive_apex.governance.id_registry import FAULT_LOG_HEADER, _cells  # noqa: E402
from scripts.mc_f46_register_shape import obsidian               # noqa: E402

R24 = {
    "red": ["P-A: HEAD rulings._fault_rows as the reader (G1 or G2 RED)",
            "P-B: HEAD rules.register_shape unwrapped (G4 and G5 RED)"],
    "green": ["REF-reader (c1) and REF-alarm (1c), research/R-CL788-register-shape-confirm.md s8"],
    "same_path": "rulings._fault_rows / rules.register_shape + shared_file_loss on a temp vault and store",
    "seeds": {"fixed": [788, 789], "fresh": "--seed"},
}
WIDTH = len(FAULT_LOG_HEADER)
NEEDS = ("**YES** — Hussain's call on the threshold", "no", "no — engineering",
         # 2026-11-20 (A4, after run 2): the placeholder ruling id here (an X in place of F46) read as an
         # unregistered ruling citation to tests/test_cl115_cited_rulings.py; now the row's own words, R-F46-1.
         # Worlds, choices and verdicts are unchanged: only this cell's text moves.
         "**YES** — (d) only: Hussain's confirm of R-F46-1", "—",
         "RULED by Hussain, addendum 1000, verbatim \"yes\"")
STATUS = ("OPEN", "~~OPEN~~ FOLDED 2026-11-01", "DONE (abc1234)")
DAMAGE = ("d1 unpadded", "d2 bare ' | '", "d3 bare |x|")
REG = "open-items.md"
REL = os.path.join("05-build", REG)
_ID = re.compile(r"^\|\s*\*\*(CL-\d+)\*\*")


# ------------------------------------------------------------------ the two reference policies --
def ref_reader(text: str) -> Tuple[List[List[str]], List[str]]:
    # Second amendment (section 10 of the note, 8925c925): select by the _ID pattern, not
    # startswith("| **CL-") (run 1 lost every unpadded row there), and re-escape each cell to its
    # written bytes (run 1: _cells unescapes \| and moved CL-306's live Status text).
    rows, named = [], []
    for line in text.split("\n"):
        m = _ID.match(line)
        if not m:
            continue
        c = [x.replace("|", "\\|") for x in _cells(line)]
        if len(c) == WIDTH:
            rows.append(c)
        else:
            named.append(m.group(1))
    return rows, named


def head_reader(vault: str) -> Tuple[List[List[str]], List[str]]:
    return [list(c) for c in RL._fault_rows(vault)], []


def ref_alarm(root: str, vault: Path, daemon_alive: Optional[Dict[str, bool]], head_cands) -> list:
    if not (daemon_alive or {}).get("shared_watch") is True:
        return list(head_cands)
    open_files = {str(e.get("file")) for e in SW.open_events(root)}
    out = []
    for c in head_cands:
        reg = c.key.split(":")[1] if c.key.startswith("register_shape:") else None
        if reg is not None:
            p = vault / "05-build" / reg
            text = p.read_text(encoding="utf-8") if p.is_file() else ""
            if text == "" or f"register-{Path(reg).stem}" in open_files:
                continue
        out.append(c)
    return out


# ------------------------------------------------------------------------------- reader worlds --
def route(c: List[str]) -> Tuple[str, str, str]:
    return (c[0].strip("| *"), RL.ruling_cell(c[7])[0], c[9].strip(" |*"))


def _row(n: int, needs: str, status: str, cells: Optional[List[str]] = None) -> List[str]:
    return cells or [f"**CL-{n}**", f"fault {n} text", "`mod.py`", "today", f"evidence {n}",
                     "why it matters", "eng", needs, "—", status]


def _line(c: List[str]) -> str:
    return "| " + " | ".join(c) + " |"


def reader_world(rng: random.Random):
    n = rng.randint(20, 60)
    truth, lines, damaged = {}, [], {}
    for i in range(n):
        cid = 5000 + i
        c = _row(cid, rng.choice(NEEDS), rng.choice(STATUS))
        if rng.random() < 0.3:
            k = rng.randint(1, 6)
            c[k] = c[k] + rng.choice([" a \\| b", " `\\|x\\|`"])
        truth[f"CL-{cid}"] = route(_cells(_line(c)))
        lines.append(_line(c))
    for i in rng.sample(range(n), rng.randint(0, 5)):
        kind = rng.choice(DAMAGE)
        c = _cells(lines[i])
        c = [x.replace("|", "\\|") for x in c]                  # back to the written form
        k = rng.randint(1, 6)
        if kind == DAMAGE[0]:
            lines[i] = "|" + "|".join(c) + "|"
        elif kind == DAMAGE[1]:
            c[k] = c[k] + " | stray"
            lines[i] = _line(c)
        else:
            c[k] = c[k] + " |x|>2"
            lines[i] = _line(c)
        damaged[c[0].strip("*")] = kind
    head = "| " + " | ".join(FAULT_LOG_HEADER) + " |\n|" + "---|" * WIDTH + "\n"
    return head + "\n".join(lines) + "\n", truth, damaged


def score_reader(rows, named, truth, damaged, head_routes=None):
    mis = lost = diff = 0
    got = {}
    for c in rows:
        r = route(c)
        got[r[0]] = r
        if truth.get(r[0]) != r:
            mis += 1
    for cid in damaged:
        if not (got.get(cid) == truth[cid] or cid in named):
            lost += 1
    if head_routes is not None:
        for cid, r in truth.items():
            if cid not in damaged and got.get(cid) != head_routes.get(cid):
                diff += 1
    return mis, lost, diff


# -------------------------------------------------------------------------------- alarm worlds --
def alarm_world(rng: random.Random, live: str, tmp: Path, w: int):
    state = rng.choice(("SOUND", "RE-RENDERED", "EMPTY"))
    loss = rng.random() < 0.5
    alive = rng.choice((True, False, None))
    root, vault = tmp / f"root{w}", tmp / f"vault{w}"
    (vault / "05-build").mkdir(parents=True)
    text = {"SOUND": live, "EMPTY": ""}.get(state)
    if text is None:
        text = obsidian(live, rng.randrange(len(RS.tables(live))))
    (vault / REL).write_text(text, encoding="utf-8", newline="\n")
    store = root / SW.STORE_REL
    (store / "register-open-items").mkdir(parents=True)
    (store / "register-open-items" / "index.jsonl").write_text("", encoding="utf-8")
    ev = ""
    if loss:
        ev = json.dumps({"at": "2026-11-20T00:00:00+00:00", "file": "register-open-items",
                         "kind": SW.EMPTIED if state == "EMPTY" else SW.LOST_LINES,
                         "lines_before": 1500, "lines_after": 0 if state == "EMPTY" else 1400,
                         "copy_before": f"w{w}.gz", "path": str(vault / REL)}) + "\n"
    (store / SW.EVENTS).write_text(ev, encoding="utf-8")
    daemon_alive = None if alive is None else {"shared_watch": alive}
    return state, loss, alive, str(root), vault, daemon_alive


def run(worlds: int, seeds: List[int], live: str, vault_live: str) -> Dict:
    tot = {k: 0 for k in ("mis", "lost", "diff", "pA_mis", "pA_lost", "g4", "malformed", "g5",
                          "pB_g4", "pB_g5_two", "pB_g5_worlds", "g5_worlds", "damaged")}
    kinds = {k: {"yielded right": 0, "named": 0, "lost": 0} for k in DAMAGE}
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        w = 0
        for seed in seeds:
            for i in range(worlds):
                rng = random.Random(f"{seed}:{i}")
                text, truth, damaged = reader_world(rng)
                vd = tmp / f"rv{w}" / "05-build"
                vd.mkdir(parents=True)
                (vd / REG).write_text(text, encoding="utf-8", newline="\n")
                h_rows, _ = head_reader(str(vd.parent))
                head_routes = {route(c)[0]: route(c) for c in h_rows}
                rows, named = ref_reader(text)
                m, l, d = score_reader(rows, named, truth, damaged, head_routes)
                tot["mis"] += m; tot["lost"] += l; tot["diff"] += d
                pm, pl, _ = score_reader(h_rows, [], truth, damaged)
                tot["pA_mis"] += pm; tot["pA_lost"] += pl
                tot["damaged"] += len(damaged)
                got = {route(c)[0]: route(c) for c in rows}
                for cid, kind in damaged.items():
                    k = ("yielded right" if got.get(cid) == truth[cid] else
                         "named" if cid in named else "lost")
                    kinds[kind][k] += 1

                state, loss, alive, root, vault, da = alarm_world(rng, live, tmp, w)
                head_c = [c for c in RU.register_shape(root, vault=vault)[0]
                          if c.key.startswith(f"register_shape:{REG}:")]
                if (state == "SOUND") == bool(head_c):
                    tot["malformed"] += 1
                ref_c = ref_alarm(root, vault, da, head_c)
                inhibit = alive is True and (state == "EMPTY" or loss)
                want = [] if inhibit else head_c
                if [c.key for c in ref_c] != [c.key for c in want]:
                    tot["g4"] += 1
                if [c.key for c in head_c] != [c.key for c in want]:
                    tot["pB_g4"] += 1
                if alive is True and loss:
                    sfl = len(RU.shared_file_loss(root)[0])
                    tot["g5_worlds"] += 1
                    if len(ref_c) + sfl != 1:
                        tot["g5"] += 1
                    if state != "SOUND":
                        tot["pB_g5_worlds"] += 1
                        if len(head_c) + sfl == 2:
                            tot["pB_g5_two"] += 1
                w += 1
    # G3, live leg: every live row, REF-reader vs HEAD's reader
    live_rows, live_named = ref_reader(Path(vault_live, REL).read_text(encoding="utf-8"))
    head_live = {route(c)[0]: route(c) for c in RL._fault_rows(vault_live)}
    ref_live = {route(c)[0]: route(c) for c in live_rows}
    tot["live_rows"] = len(ref_live)
    tot["live_named"] = len(live_named)
    tot["live_diff"] = sum(1 for k in set(head_live) | set(ref_live) if head_live.get(k) != ref_live.get(k))
    tot["kinds"] = kinds
    return tot


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int)
    a = ap.parse_args(argv)
    if a.worlds < 1:
        print("--worlds must be at least 1")
        return 2
    from adaptive_apex.governance.vault_path import vault_root
    vault_live = str(vault_root())
    live = Path(vault_live, REL).read_text(encoding="utf-8")
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    t = run(a.worlds, seeds, live, vault_live)
    print(f"seeds {seeds}, {a.worlds} worlds each; damaged rows {t['damaged']}")
    for k, v in t["kinds"].items():
        print(f"  REPORTED {k}: {v}")
    print(f"REF  G1 mis-routes {t['mis']}, G2 lost {t['lost']}, G3 undamaged diffs {t['diff']}, "
          f"live: {t['live_rows']} rows, {t['live_named']} named, {t['live_diff']} diffs")
    print(f"REF  G4 violations {t['g4']}, malformed worlds {t['malformed']}, "
          f"G5 worlds {t['g5_worlds']}, not one page {t['g5']}")
    print(f"P-A  mis-routes {t['pA_mis']}, lost {t['pA_lost']}")
    print(f"P-B  G4 violations {t['pB_g4']}, two pages {t['pB_g5_two']} of {t['pB_g5_worlds']} not-SOUND loss worlds")
    fails = []
    if t["mis"]:
        fails.append(f"G1 {t['mis']} mis-route(s)")
    if t["lost"]:
        fails.append(f"G2 {t['lost']} lost")
    if t["diff"] or t["live_diff"]:
        fails.append(f"G3 {t['diff']} + {t['live_diff']} live difference(s)")
    if t["g4"] or t["malformed"]:
        fails.append(f"G4 {t['g4']} violation(s), {t['malformed']} malformed world(s)")
    if t["g5"] or not t["g5_worlds"]:
        fails.append(f"G5 {t['g5']} of {t['g5_worlds']} not one page")
    if not (t["pA_mis"] or t["pA_lost"]):
        fails.append("P-A did not read RED")
    if not (t["pB_g4"] and t["pB_g5_worlds"] and t["pB_g5_two"] == t["pB_g5_worlds"]):
        fails.append("P-B did not read RED on both G4 and G5")
    print("PLANTS " + ("RED (as they must)" if not any(f.startswith("P-") for f in fails) else "do not bite"))
    print("PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":                                       # pragma: no cover
    sys.exit(main())
