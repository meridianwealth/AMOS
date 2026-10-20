"""R-F91-2 redesign (session prod-49, 2026-10-20): what counts as PROGRESS on a
handed cluster, measured, for Hussain's held ruling ("we take the short name
as a cue to give it a second look ... we're missing 15% of progress ... see if
there is a better way").

Run from the repo root: py -3.14 research/f91_progress_rule/measure.py
Writes nothing. Reads the ownership ledger, the claims ledger, and every repo
and vault commit since the first hand-out.

SIGNALS, per (cluster, day):
  strong   an assignments event; a claims row by the owner; a commit (repo or
           vault) carrying the FULL key or one of the cluster's own CL ids
  subject  a commit whose SUBJECT LEADS with the cluster's F-number, after an
           optional record prefix - the CL-339 subject rule, applied to commits
           (measured: "first F-number anywhere" counted mentions)
  weak     the short F-number anywhere else in a commit (body, or later in the
           subject) - a MENTION until shown otherwise

RULES:
  R0  shipped: strong only (R-F91-2 as built, but the vault read too)
  R2  strong or subject
  R3  R2, plus the weak tier: a STALL whose window holds a weak mention is
      raised as SECOND_LOOK, with the mentioning commits attached - never
      silently reset, never silently a stall

For each rule and each assignment, every run day from its hand to today:
STALL (no counting signal for >= N run days), SECOND_LOOK (R3 only), and the
progress-days each rule counts. Every commit that is subject-or-weak but not
strong is printed with its subject, for reading.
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
F_NUM = re.compile(r"(?<![A-Za-z0-9-])(F\d+)(?![0-9A-Za-z])")
TODAY = sys.argv[1] if len(sys.argv) > 1 else "2026-10-20"
#: the subject LEADS with the F-number, after an optional record prefix
#: ("Dated note under addendum N (who): ", "Addendum N (who): ", "Register: ",
#: "Presentation list (who): "). A first-anywhere rule was measured first and
#: counted mentions ("Addendum 816 ...: R-F97-3 RULED ... F10 ...").
LEADS = re.compile(r"^(?:(?:Dated note under addendum \d+|Addendum \d+|Presentation list|Register)"
                   r"(?: \([^)]*\))?: )?(F\d+)(?![0-9A-Za-z])")


def commits(repo: str, since: str):
    out = subprocess.run(["git", "-C", repo, "log", f"--since={since} 00:00", "--format=%h%x1f%ad%x1f%B%x1e",
                          "--date=short"], capture_output=True, text=True, encoding="utf-8",
                         errors="replace").stdout
    rows = []
    for rec in out.split("\x1e"):
        if "\x1f" not in rec:
            continue
        h, d, body = rec.strip().split("\x1f", 2)
        rows.append((h, d, body.split("\n", 1)[0], body))
    return rows


def classify(cluster: str, rows, subject: str, body: str) -> str:
    full = re.compile("|".join([re.escape(cluster)] + [rf"\bCL-{r}\b" for r in rows]))
    num = re.match(r"(F\d+)-", cluster).group(1)
    if full.search(body):
        return "strong"
    if LEADS.match(subject) and LEADS.match(subject).group(1) == num:
        return "subject"
    if re.search(rf"(?<![A-Za-z0-9-]){num}(?![0-9A-Za-z])", body):
        return "weak"
    return ""


def days(a: str, b: str):
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    return [(d0 + dt.timedelta(k)).isoformat() for k in range((d1 - d0).days + 1)]


def main() -> int:
    state = AS.load()
    ct = cluster_table()
    since = min(h[-1].handed_on for h in state.values())
    allc = [("repo",) + c for c in commits(str(REPO), since)] + \
           [("vault",) + c for c in commits(VAULT, since)]
    claims = [r for r in AS._rows(REPO / "data" / "governance" / "fold_claims" / "claims.jsonl")]
    res = {"R0": {"STALL": 0, "progress_days": 0}, "R2": {"STALL": 0, "progress_days": 0},
           "R3": {"STALL": 0, "SECOND_LOOK": 0, "progress_days": 0}}
    detail, readings = [], []
    for cluster, hist in sorted(state.items()):
        a = hist[-1]
        if a.state == "WITHDRAWN":
            continue
        rows = [str(r).replace("CL-", "") for r in list(getattr(ct.get(cluster), "rows", ()) or ())
                + a.all_rows]
        strong = {str(e.get("on")) for e in a.events if e.get("on")}
        strong |= {str(r.get("on")) for r in claims if r.get("cluster") == cluster
                   and r.get("session") == a.session}
        subj, weak = set(), {}
        for where, h, d, s, body in allc:
            if d < a.handed_on:
                continue
            k = classify(cluster, rows, s, body)
            if k == "strong":
                strong.add(d)
            elif k == "subject":
                subj.add(d)
                readings.append((cluster, "subject", where, h, d, s[:110]))
            elif k == "weak":
                weak.setdefault(d, []).append(f"{where}:{h}")
                readings.append((cluster, "weak", where, h, d, s[:110]))
        end = a.closed_on or TODAY
        for run_on in days(a.handed_on, end):
            def gap(sigs):
                last = max([a.handed_on] + [x for x in sigs if x <= run_on])
                return (dt.date.fromisoformat(run_on) - dt.date.fromisoformat(last)).days
            g0, g2 = gap(strong), gap(strong | subj)
            if g0 >= STALL_DAYS:
                res["R0"]["STALL"] += 1
            if g2 >= STALL_DAYS:
                res["R2"]["STALL"] += 1
                win = [w for dd, ws in weak.items() if dd <= run_on and
                       (dt.date.fromisoformat(run_on) - dt.date.fromisoformat(dd)).days < g2 for w in ws]
                if win:
                    res["R3"]["SECOND_LOOK"] += 1
                    detail.append((cluster, run_on, "SECOND_LOOK", win))
                else:
                    res["R3"]["STALL"] += 1
                    detail.append((cluster, run_on, "STALL", []))
        res["R0"]["progress_days"] += len({d for d in strong if a.handed_on <= d <= end})
        pd2 = len({d for d in strong | subj if a.handed_on <= d <= end})
        res["R2"]["progress_days"] += pd2
        res["R3"]["progress_days"] += pd2
    print(json.dumps({"today": TODAY, "N": STALL_DAYS, "assignments": len(state), "rules": res,
                      "flags": detail}, indent=1))
    print("\nCOMMITS THE RULES DISAGREE ON (subject = counts under R2; weak = R3's second look):")
    for r in sorted(set(readings)):
        print("  ", r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
