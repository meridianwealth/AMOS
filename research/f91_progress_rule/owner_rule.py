"""R-F91-2 redesign, leg 2 (session prod-49, 2026-10-20): progress is the OWNER's.

The first leg (measure.py) found the defect that matters is not the short
F-number but WHOSE commit it is: vault 93c1d0c names CL-48 because another
session recorded Hussain's ruling with tools/record_ruling.py, and reading it
as progress would have hidden F07's real stall.

PROPOSED RULE (R4), simulated here on history:
  a commit is PROGRESS for a cluster when its SESSION is the cluster's owner
  and it names the cluster in ANY form - the full key, an own CL id, or the
  short F-number anywhere; a commit by ANOTHER known session is neither
  progress nor a second look; a commit whose session cannot be read and which
  names the cluster only by its short F-number is WEAK - a STALL with one in
  its window is raised as SECOND_LOOK, the commits attached.
  The build would stamp `Commit-Session: <id>` from safe_commit's required
  --session, so the session is read, not parsed; here, for history, it is
  PARSED from the message, the only record there is.

Run from the repo root: py -3.14 research/f91_progress_rule/owner_rule.py
Writes nothing.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from adaptive_apex.governance import assignments as AS            # noqa: E402
from adaptive_apex.governance.handoff_check import cluster_table   # noqa: E402
from adaptive_apex.health.assignment_health import STALL_DAYS      # noqa: E402

VAULT = os.path.expanduser("~/Documents/AMOS-vault")
TODAY = sys.argv[1] if len(sys.argv) > 1 else "2026-10-20"
SESS = re.compile(r"(?<![\w-])(?:adaptive-apex-oneclick-)?(prod-[0-9a-z]{2,3}|amos-assistant)(?![\w-])")


def short(s: str) -> str:
    return s.replace("adaptive-apex-oneclick-", "")


def commits(repo: str, since: str):
    out = subprocess.run(["git", "-C", repo, "log", f"--since={since} 00:00",
                          "--format=%h%x1f%ad%x1f%B%x1e", "--date=short"], capture_output=True,
                         text=True, encoding="utf-8", errors="replace").stdout
    rows = []
    for rec in out.split("\x1e"):
        if "\x1f" not in rec:
            continue
        h, d, body = rec.strip().split("\x1f", 2)
        subj = body.split("\n", 1)[0]
        found = {short(m.group(1)) for m in SESS.finditer(subj)}
        # "session X" / "(X" / "by X" in the subject decides; else unknown
        sess = found.pop() if len(found) == 1 else None
        rows.append((h, d, subj, body, sess))
    return rows


def main() -> int:
    state = AS.load()
    ct = cluster_table()
    since = min(h[-1].handed_on for h in state.values())
    allc = [("repo",) + c for c in commits(str(REPO), since)] + \
           [("vault",) + c for c in commits(VAULT, since)]
    claims = AS._rows(REPO / "data" / "governance" / "fold_claims" / "claims.jsonl")
    known = sum(1 for c in allc if c[5])
    tally = {"shipped": {"STALL": 0}, "R4": {"STALL": 0, "SECOND_LOOK": 0}}
    flags, owner_counts, other_named = [], [], []
    for cluster, hist in sorted(state.items()):
        a = hist[-1]
        if a.state == "WITHDRAWN":
            continue
        owner = short(a.session)
        rows = [str(r).replace("CL-", "") for r in list(getattr(ct.get(cluster), "rows", ()) or ())
                + a.all_rows]
        full = re.compile("|".join([re.escape(cluster)] + [rf"\bCL-{r}\b" for r in rows]))
        num = re.match(r"(F\d+)-", cluster).group(1)
        shortrx = re.compile(rf"(?<![A-Za-z0-9-]){num}(?![0-9A-Za-z])")
        base = {str(e.get("on")) for e in a.events if e.get("on")}
        base |= {str(r.get("on")) for r in claims if r.get("cluster") == cluster
                 and short(str(r.get("session"))) == owner}
        shipped, r4, weak = set(base), set(base), {}
        for where, h, d, s, body, sess in allc:
            if d < a.handed_on:
                continue
            names_full, names_short = bool(full.search(body)), bool(shortrx.search(body))
            if where == "repo" and names_full:
                shipped.add(d)                       # the nightly as built
            if not (names_full or names_short):
                continue
            if sess == owner:
                r4.add(d)
                owner_counts.append((cluster, h, d, s[:90]))
            elif sess is None and names_full:
                r4.add(d)                            # legacy: the text rule, as today
            elif sess is None:
                weak.setdefault(d, []).append(f"{where}:{h}")
            else:
                other_named.append((cluster, sess, h, d, s[:90]))
        end = a.closed_on or TODAY
        d0 = dt.date.fromisoformat(a.handed_on)
        for k in range((dt.date.fromisoformat(end) - d0).days + 1):
            run_on = (d0 + dt.timedelta(k)).isoformat()
            def gap(sig):
                last = max([a.handed_on] + [x for x in sig if x <= run_on])
                return (dt.date.fromisoformat(run_on) - dt.date.fromisoformat(last)).days
            if gap(shipped) >= STALL_DAYS:
                tally["shipped"]["STALL"] += 1
                flags.append(("shipped", cluster, run_on, "STALL"))
            g = gap(r4)
            if g >= STALL_DAYS:
                win = [w for dd, ws in weak.items() if dd <= run_on and
                       (dt.date.fromisoformat(run_on) - dt.date.fromisoformat(dd)).days < g for w in ws]
                kind = "SECOND_LOOK" if win else "STALL"
                tally["R4"][kind] += 1
                flags.append(("R4", cluster, run_on, kind, win))
    print(json.dumps({"commits": len(allc), "session_parsed": known, "tally": tally, "flags": flags},
                     indent=1))
    print("\nOWNER commits R4 counts that the shipped rule does not need to (sample):")
    for r in owner_counts[:12]:
        print("  ", r)
    print("\nNAMED by ANOTHER session - not progress under R4:")
    for r in other_named:
        print("  ", r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
