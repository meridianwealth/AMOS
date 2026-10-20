"""R-F91-2 redesign, leg 3 (session prod-49, 2026-10-20): the proposed rule R5
as a pure function, its plants and twins, and the shipped rule beside it.

R5 - a commit's SESSION decides whose progress it is (the build stamps
`Commit-Session: <id>` from safe_commit's required --session; a commit
without it is LEGACY, read as today):
  owner's commit naming the cluster by full key, own CL id, or a subject
  that LEADS with its F-number            -> PROGRESS
  owner's commit naming it only by the short F-number elsewhere
                                          -> WEAK (a second look)
  legacy commit, full key / CL id / leading subject
                                          -> PROGRESS (unchanged from today)
  legacy commit, short F-number only      -> WEAK
  another session's commit, any form      -> nothing
A STALL (no PROGRESS for N run days) with a WEAK commit in its window reads
SECOND_LOOK, the commits attached - nothing hidden, nothing inflated.

Run from the repo root: py -3.14 research/f91_progress_rule/r5_proto.py
Writes nothing. Every plant is a list of synthetic commits.
"""
from __future__ import annotations

import datetime as dt
import re
import sys

N = 3
LEADS = re.compile(r"^(?:(?:Dated note under addendum \d+|Addendum \d+|Presentation list|Register)"
                   r"(?: \([^)]*\))?: )?(F\d+)(?![0-9A-Za-z])")


def kind_r5(c: dict, cluster: str, rows, owner: str) -> str:
    num = re.match(r"(F\d+)-", cluster).group(1)
    full = re.search("|".join([re.escape(cluster)] + [rf"\bCL-{r}\b" for r in rows]), c["body"])
    lead = (LEADS.match(c["subject"]) or [None, None])[1] == num
    short = re.search(rf"(?<![A-Za-z0-9-]){num}(?![0-9A-Za-z])", c["body"])
    sess = c.get("session")
    if sess not in (None, owner):
        return ""
    if full or lead:
        return "PROGRESS"
    return "WEAK" if short else ""


def kind_shipped(c: dict, cluster: str, rows, owner: str) -> str:
    full = re.search("|".join([re.escape(cluster)] + [rf"\bCL-{r}\b" for r in rows]), c["body"])
    return "PROGRESS" if full else ""


def read(run_on: str, handed: str, commits, kind_f, cluster, rows, owner) -> str:
    prog = [handed] + [c["day"] for c in commits if c["day"] <= run_on
                       and kind_f(c, cluster, rows, owner) == "PROGRESS"]
    last = max(prog)
    gap = (dt.date.fromisoformat(run_on) - dt.date.fromisoformat(last)).days
    if gap < N:
        return "OK"
    weak = [c["sha"] for c in commits if last < c["day"] <= run_on
            and kind_f(c, cluster, rows, owner) == "WEAK"]
    return f"SECOND_LOOK {weak}" if weak else "STALL"


K, ROWS, OWNER, HANDED, RUN = "F99-PLANTED", ["901"], "prod-aa", "2026-11-01", "2026-11-05"


def c(sha, subject, body="", session=None, day="2026-11-03"):
    return {"sha": sha, "subject": subject, "body": subject + "\n" + body,
            "session": session, "day": day}


PLANTS = [
    ("P1 silence, only ANOTHER session's commit names the full key",
     [c("p1", "F91 fix (session prod-bb)", "touches F99-PLANTED's verifier", "prod-bb")],
     "STALL"),
    ("P2 the owner's genuine short-form commit",
     [c("p2", "F99 fold: the bookkeeping", "", "prod-aa")], "OK"),
    ("P3 silence, a LEGACY commit mentions F99 in its body only",
     [c("p3", "F74 notes", "see F99 for the verifier", None)], "SECOND_LOOK ['p3']"),
    ("P4 the owner works another cluster and mentions F99 in passing",
     [c("p4", "F12 build (session prod-aa)", "as F99 also does", "prod-aa")], "SECOND_LOOK ['p4']"),
    ("P5 gaming: the owner's EMPTY commit naming the key",
     [c("p5", "F99-PLANTED keepalive", "", "prod-aa")], "OK"),
    ("twin P5: the same empty commit by another session",
     [c("p5b", "F99-PLANTED keepalive", "", "prod-bb")], "STALL"),
    ("twin: no commits at all", [], "STALL"),
    ("twin: the owner's commit naming its own CL id",
     [c("t3", "fix CL-901 (session prod-aa)", "", "prod-aa")], "OK"),
    ("twin: a LEGACY commit with the full key, as today",
     [c("t4", "F99-PLANTED fold", "", None)], "OK"),
]


def main() -> int:
    bad = 0
    print(f"{'plant':<66} {'R5':<22} {'shipped':<10} expected")
    for name, commits, want in PLANTS:
        r5 = read(RUN, HANDED, commits, kind_r5, K, ROWS, OWNER)
        sh = read(RUN, HANDED, commits, kind_shipped, K, ROWS, OWNER)
        ok = r5 == want
        bad += not ok
        print(f"{name:<66} {r5:<22} {sh:<10} {want}{'' if ok else '   <-- FAIL'}")
    print("all R5 readings as pre-registered" if not bad else f"{bad} R5 reading(s) wrong")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
