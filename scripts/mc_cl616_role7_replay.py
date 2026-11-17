r"""Simulation leg for F149 / CL-616 role 7, the RELEASE OPERATOR: each option of the note's decisions, applied as
a RULE to the estate's own record, and to a bootstrap of it (research/R-CL616-role-7-release-operator.md
section 10).

    py -3.14 scripts/mc_cl616_role7_replay.py [--seed N]

WHAT IS REPLAYED (the live stores, read through `live_root`, never the worktree's empty `data/`):
  the P0 pages in `data/alerts/outbox.jsonl`; the adoptions in `data/governance/releases.json`; every release stamp
  under the releases folder; the carried-failure set `config/promotion_carried.json` as committed on each build day.

NOT PRE-REGISTERED. *(Corrected 2026-11-17, session A1, on amos-assistant's audit; this paragraph first read
"PRE-REGISTERED (fixed before the first run of this script ...)".)* A scratch probe of the same stores ran FIRST
and printed the record figures (RB(b) 59 pages, the 22-of-95 split) before these rules, parameters and plants were
written, and the script and its results landed in one commit (4d7f10e8). No hash dates the plants before a run.
So the record figures are a DESCRIPTION of the record, not a test of a fixed rule. Only the fresh-seed bootstrap
runs after the rules were fixed, and it reuses the record they were written against. The options are the note's,
the refined ones are section 10's, and every parameter is stated with its basis:
  RB  rollback trigger. (a) the owner's word only: fires on no page. (b) any P0 page naming the current release.
      (c) REFINED: a rollback ASK (never the act) when a P0 page on one daemon stays unresolved PERSIST_MIN minutes
      AND began within WINDOW_H hours after an adoption. Reported: pages each option fires on, over the record and
      per 30 days of a bootstrap of the record's own page delays and adoption gaps.
  TR  the adoption-ask trigger: the owner's request (as today) against the weekly rule; reported: the day each
      rule raises the ask in each adoption span.
  SP  the red split. (p) PROSE: the operator judges known or new (not mechanisable: the count left to judgement is
      reported). (x) REFINED: KNOWN only where the carried set names the exact node with a fault id; every other
      red reads NEW. Reported per release: known, new, and the carried set's state that day.
PLANTS (each must hold, or the gate is RED):
  P1  a page unresolved for 120 min, 2 h after an adoption: RB(c) fires.      twin: a 3-minute page there: silent.
  P2  a page unresolved for 120 min, 10 days after an adoption: RB(c) silent (not attributable to the release).
  P3  a red named only in a fault row's PROSE, not in the carried set: SP(x) reads NEW.   twin: carried: KNOWN.
  P4  RB(b) fires on a 3-minute page naming the current release (the break this simulation exists to show).
Exit 0 when every plant holds, 1 when one fails (named), 2 when a live store cannot be read (UNMEASURED).
The gate reads no clock: "today" for the last adoption span is passed as --as-of (default the newest page's day).
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import random
import subprocess
import sys
from typing import Dict, List, Optional, Sequence, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import live_root as LR  # noqa: E402

#: RB(c)'s two parameters. CHOSEN A PRIORI, pending section 10's research at the break: 30 minutes is about
#: eight times the record's median page resolution (3.6 min, measured 2026-11-17) and past the 10-minute mark by
#: which 134 of 139 pages had resolved; 48 hours is two nightly runs after an adoption.
PERSIST_MIN = 30.0
WINDOW_H = 48.0
#: The weekly rule's day (addendum 717, 28.E: "weekly").
WEEK_DAYS = 7
BOOT_DAYS = 30
BOOT_RUNS = 2000

R24 = {
    "red": [
        "P1: RB(c) is silent on a page unresolved 120 min, 2 h after an adoption",
        "P2: RB(c) fires on a page 10 days after an adoption",
        "P3: SP(x) reads a red KNOWN that only a fault row's prose names",
        "P4: RB(b) is silent on a 3-minute page naming the current release",
    ],
    "green": [
        "P1 twin: RB(c) silent on a 3-minute page 2 h after an adoption",
        "P3 twin: SP(x) reads a carried, fault-named node KNOWN",
    ],
    "same_path": "the record is the live stores and committed files as they are; the RULES are the note's options, "
                 "which are proposals and have no shipped function yet, so they live here and nowhere else",
    "seeds": {"fixed": [616], "fresh": "--seed N; the bootstrap is the only random draw"},
}

DAY = 86400.0


def _rows(p: str) -> List[dict]:
    with open(p, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def _ts(day: str) -> float:
    return dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp()


# ------------------------------------------------------------------ the options, as rules
def rb_a(page: dict, adopts: Sequence[float]) -> bool:
    return False


def rb_b(page: dict, adopts: Sequence[float]) -> bool:
    return bool(page.get("release"))


def rb_c(page: dict, adopts: Sequence[float], persist_min: float = PERSIST_MIN, window_h: float = WINDOW_H) -> bool:
    d = page.get("delay_min")
    unresolved_long = d is None or d >= persist_min
    after_adopt = any(0 <= page["at"] - a <= window_h * 3600 for a in adopts)
    return unresolved_long and after_adopt


RULES = {"a": rb_a, "b": rb_b, "c": rb_c}


def sp_x(node: str, carried: Optional[Dict[str, str]]) -> str:
    return "KNOWN" if carried and carried.get(node) else "NEW"


# ------------------------------------------------------------------ the record
def pages(live: str) -> List[dict]:
    ob = _rows(os.path.join(live, "data", "alerts", "outbox.jsonl"))
    res: Dict[str, List[float]] = {}
    for r in ob:
        if r.get("kind") == "resolved":
            res.setdefault(r["key"], []).append(r["at"])
    out = []
    for r in ob:
        if r.get("tier") == "P0" and r.get("kind") == "sent":
            after = [t for t in res.get(r["key"], []) if t >= r["at"]]
            out.append({"at": r["at"], "key": r["key"], "release": r.get("release"), "day": r.get("day"),
                        "delay_min": (min(after) - r["at"]) / 60.0 if after else None})
    return out


def adoptions(live: str) -> List[Tuple[str, str]]:
    st = LR.release_state(live)
    return [(h["on"], h["release_id"]) for h in st.get("history", []) if h.get("act") == "adopt"]


def carried_at(day: str) -> Optional[Dict[str, str]]:
    sha = subprocess.run(["git", "-C", REPO, "rev-list", "-1", f"--before={day}T23:59:59", "HEAD", "--",
                          "config/promotion_carried.json"], capture_output=True, text=True).stdout.strip()
    if not sha:
        return None
    txt = subprocess.run(["git", "-C", REPO, "show", f"{sha}:config/promotion_carried.json"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    d = json.loads(txt)
    return {e["node"]: e.get("fault") for e in d.get("carried", d.get("entries", []))}


def releases(live: str) -> List[dict]:
    out = []
    for p in sorted(glob.glob(os.path.join(str(LR.releases_dir(live)), "r2026*", "RELEASE.json"))):
        with open(p, encoding="utf-8") as fh:
            s = json.load(fh)
        g = s.get("gate") or {}
        fails = set((g.get("suite") or {}).get("failed_names") or [])
        fails |= {"gate:" + x for x in ((g.get("mc_gates") or {}).get("failing") or [])}
        out.append({"id": os.path.basename(os.path.dirname(p)), "on": s.get("exported_on"),
                    "status": g.get("status"), "fails": sorted(fails), "new": sorted(g.get("new_failures") or [])})
    return out


# ------------------------------------------------------------------ the bootstrap
def bootstrap(pg: List[dict], adopt_gaps: List[float], seed: int) -> Dict[str, Tuple[float, float, float]]:
    """Pages per BOOT_DAYS each rule fires on: pages drawn at the record's own rate with delays resampled from the
    record; adoptions placed at gaps resampled from the record. Returns {rule: (p10, median, p90)}."""
    rng = random.Random(seed)
    span = (max(p["at"] for p in pg) - min(p["at"] for p in pg)) / DAY
    rate = len(pg) / max(span, 1.0)
    delays = [p["delay_min"] for p in pg]
    named = [bool(p["release"]) for p in pg]
    out: Dict[str, List[int]] = {k: [] for k in RULES}
    for _ in range(BOOT_RUNS):
        t, adopts = 0.0, []
        while t < BOOT_DAYS * DAY:
            adopts.append(t)
            t += rng.choice(adopt_gaps) * DAY
        n = sum(1 for _ in range(int(rate * BOOT_DAYS)))
        fired = {k: 0 for k in RULES}
        for _ in range(n):
            i = rng.randrange(len(pg))
            page = {"at": rng.uniform(0, BOOT_DAYS * DAY), "delay_min": delays[i],
                    "release": "r" if named[i] else None}
            for k, f in RULES.items():
                fired[k] += f(page, adopts)
        for k in RULES:
            out[k].append(fired[k])
    q = {}
    for k, v in out.items():
        v.sort()
        q[k] = (v[len(v) // 10], v[len(v) // 2], v[(9 * len(v)) // 10])
    return q


# ------------------------------------------------------------------ plants
def plants() -> List[Tuple[str, bool]]:
    a = [1_000_000.0]
    two_h = a[0] + 2 * 3600
    res = [
        ("P1", rb_c({"at": two_h, "delay_min": 120.0, "release": "r"}, a)),
        ("P1 twin", not rb_c({"at": two_h, "delay_min": 3.0, "release": "r"}, a)),
        ("P2", not rb_c({"at": a[0] + 10 * DAY, "delay_min": 120.0, "release": "r"}, a)),
        ("P3", sp_x("tests/t.py::test_x", {"tests/t.py::test_y": "CL-1"}) == "NEW"),
        ("P3 twin", sp_x("tests/t.py::test_y", {"tests/t.py::test_y": "CL-1"}) == "KNOWN"),
        ("P4", rb_b({"at": two_h, "delay_min": 3.0, "release": "r"}, a)),
    ]
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=616)
    ap.add_argument("--as-of", default=None)
    args = ap.parse_args(argv)
    bad = [name for name, ok in plants() if not ok]
    for name, ok in plants():
        print(f"{name}: {'HOLDS' if ok else 'FAILS'}")
    live = str(LR.live_root(REPO))
    try:
        pg, ad, rel = pages(live), adoptions(live), releases(live)
    except (OSError, ValueError, KeyError) as exc:
        print(f"UNMEASURED: a live store could not be read ({type(exc).__name__}: {exc})")
        return 2
    if not pg or not ad:
        print("UNMEASURED: no pages or no adoptions on record")
        return 2
    adopt_ts = [_ts(d) for d, _ in ad]
    print(f"\nRB over the record: {len(pg)} P0 pages, {len(ad)} adoptions")
    for k, f in RULES.items():
        print(f"  RB({k}) fires on {sum(f(p, adopt_ts) for p in pg)} pages")
    gaps = [(adopt_ts[i + 1] - adopt_ts[i]) / DAY for i in range(len(adopt_ts) - 1)] or [7.0]
    q = bootstrap(pg, gaps, args.seed)
    print(f"RB bootstrap, seed {args.seed}, {BOOT_RUNS} runs of {BOOT_DAYS} days (p10, median, p90 pages fired):")
    for k, v in q.items():
        print(f"  RB({k}) {v}")
    # the newest dated event on the record, page or adoption (an adoption can postdate the newest page)
    as_of = args.as_of or max([p["day"] for p in pg if p.get("day")] + [d for d, _ in ad])
    print("\nTR, each adoption span:")
    ends = [d for d, _ in ad[1:]] + [as_of]
    for (d, rid), e in zip(ad, ends):
        age = (dt.date.fromisoformat(e) - dt.date.fromisoformat(d)).days
        wk = (dt.date.fromisoformat(d) + dt.timedelta(days=WEEK_DAYS + 1)).isoformat() if age > WEEK_DAYS else "none"
        print(f"  {rid}: current {d} to {e} ({age} d; the next adoption, on the owner's request, ended it); "
              f"weekly rule asks: {wk}")
    print("\nSP(x), each release:")
    for r in rel:
        c = carried_at(r["on"]) if r["on"] else None
        known = [n for n in r["fails"] if sp_x(n, c) == "KNOWN"]
        newk = [n for n in r["new"] if sp_x(n, c) == "KNOWN"]
        print(f"  {r['id']} {r['status']}: failing {len(r['fails'])}, KNOWN {len(known)}, NEW {len(r['fails']) - len(known)}"
              f" (gate's new-since-base {len(r['new'])}, of which KNOWN {len(newk)}); carried set "
              f"{'ABSENT' if c is None else len(c)}; SP(p) would leave {len(r['fails']) - len(known)} to judgement")
    if bad:
        print("\nRED: " + ", ".join(bad))
        return 1
    print("\nGREEN: every plant holds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
