r"""MC gate for F172 / CL-692 — one cluster per context window, replayed on the transcript store.

PRE-REGISTERED (research/R-CLEAR-PER-CLUSTER.md section 12, C7; the counts are sections 3 and 9's, measured before
the rule existed): `clear_rule.decide` is run over every `tools/fold_claim.py claim` command in the estate's
Claude Code transcripts between WINDOW[0] and WINDOW[1] (a fixed window, so a later build cannot move the count),
in order, one context per transcript file (a file is one session id, and the session id is the context window).

  I1  exactly 5 ENGINEERING contexts read at least one refusal (prod-8a's F145 then F146, prod-6c, A1, A6, A10)
  I2  0 record-only claims are refused (the fault door, a fold, a note)
  I3  0 claims by amos-assistant are refused (its board role); the window holds no real case, so a labelled
      SYNTHETIC assistant context with two builds is replayed beside the record (amended on the first run)
  I4  the fold-first context (prod-8a, F10 fold then the F144 build) reads NO refusal

Plants, each run through the same judge, must break it:
  --plant-count-record-claims  every unit reads as a build unit; must break I2 and I4
  --plant-no-role              the assistant's role is not read; must break I3

Not reconstructible from a transcript, stated: whether a cluster's close had come back red at the moment of a claim
(the C3 exemption); every replayed claim reads red_returned False, the conservative direction for I1.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import glob
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import clear_rule as CR           # noqa: E402

R24 = {
    "red": ["--plant-count-record-claims: every unit reads as a build unit; must break I2 and I4",
            "--plant-no-role: the assistant's role is not read; must break I3"],
    "green": ["I1 exactly 5 engineering contexts refused at least once",
              "I2 0 record-only claims refused", "I3 0 assistant claims refused",
              "I4 the fold-first context is not refused"],
    "same_path": "clear_rule.decide over the same replayed claims, in transcript order",
    "seeds": {"fixed": "none: a replay of a fixed window of recorded claims, deterministic",
              "fresh": "not applicable"},
}

WINDOW = ("2026-11-09T00:00:00Z", "2026-11-13T10:00:00Z")
PROJECTS = os.path.join(os.path.expanduser("~"), ".claude", "projects")
CLAIM = re.compile(r"fold_claim\.py\s+claim\s+([A-Z][0-9]+[A-Za-z0-9-]*)([^\n|;&]*)")
UNIT = re.compile(r"--(?:file|fn)\s+(\S+)")
SESSION = re.compile(r"--session\s+(\S+)")
FOLD_FIRST = "1d4cd2c1"
SYNTHETIC = "synthetic-assistant-two-builds"
EXPECTED_ENGINEERING_REFUSED = 5


def claims(projects=PROJECTS, window=WINDOW):
    """{context (transcript id): [(t, session, cluster, units)]}, oldest first."""
    out = {}
    for f in glob.glob(os.path.join(projects, "*AdaptiveApex*", "*.jsonl")):
        rows = []
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if "fold_claim.py" not in line:
                    continue
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                t = o.get("timestamp") or ""
                if not (window[0] <= t < window[1]):
                    continue
                c = (o.get("message") or {}).get("content")
                for part in c if isinstance(c, list) else []:
                    if part.get("type") != "tool_use":
                        continue
                    cmd = (part.get("input") or {}).get("command", "")
                    for m in CLAIM.finditer(cmd):
                        s = SESSION.search(m.group(2))
                        units = [u.strip("'\"") for u in UNIT.findall(m.group(2))] or ["(forecast: build units)"]
                        rows.append((t, s.group(1).strip("'\"") if s else "", m.group(1), units))
        if rows:
            out[os.path.basename(f)[:-6]] = sorted(rows)
    return out


def replay(ctxs, *, count_record=False, read_role=True):
    """{context: {"session", "refused": [cluster...], "record_refused": n, "assistant_refused": n}}."""
    real = CR.is_record_unit
    if count_record:
        CR.is_record_unit = lambda u: False             # the plant, restored below
    try:
        res = {}
        for ctx, rows in ctxs.items():
            granted, r = [], {"session": "", "refused": [], "record_refused": 0, "assistant_refused": 0}
            for t, session, cluster, units in rows:
                r["session"] = r["session"] or session
                role = "assistant" if (read_role and session == CR.ASSISTANT_NAME) else "engineering"
                v = CR.decide(session=session, context=ctx, cluster=cluster, units=units, claim_rows=granted,
                              role=role, red_returned=False, state=CR.ON)
                if v.kind == CR.REFUSE:
                    r["refused"].append(cluster)
                    if all(real(u) for u in units):
                        r["record_refused"] += 1
                    if session == CR.ASSISTANT_NAME:
                        r["assistant_refused"] += 1
                else:
                    granted.append({"verb": "claim", "session": session, "cluster": cluster, "units": units,
                                    "context": ctx})
            res[ctx] = r
        return res
    finally:
        CR.is_record_unit = real


def judge(res):
    eng = [c for c, r in res.items() if r["refused"] and r["session"] != CR.ASSISTANT_NAME]
    fails = []
    if len(eng) != EXPECTED_ENGINEERING_REFUSED:
        fails.append(f"I1: {len(eng)} engineering contexts refused, expected {EXPECTED_ENGINEERING_REFUSED}: "
                     + ", ".join(f"{c[:8]} {res[c]['session']} {res[c]['refused']}" for c in eng))
    if sum(r["record_refused"] for r in res.values()):
        fails.append("I2: a record-only claim was refused")
    if sum(r["assistant_refused"] for r in res.values()):
        fails.append("I3: an assistant claim was refused")
    ff = [c for c in res if c.startswith(FOLD_FIRST)]
    if ff and res[ff[0]]["refused"]:
        fails.append(f"I4: the fold-first context was refused {res[ff[0]]['refused']}")
    return fails


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plant-count-record-claims", action="store_true")
    ap.add_argument("--plant-no-role", action="store_true")
    ap.add_argument("--out", help="write the JSON result here")
    a = ap.parse_args(argv)
    ctxs = claims()
    # Measured on the first run: amos-assistant's claims in the window were ONE build then fold and door claims,
    # which the record-only rule already passes, so the role exemption had no real case and I3 could not fail.
    # One SYNTHETIC assistant context with two builds is replayed beside the record so I3 and its plant mean
    # something; it is labelled, and I1 counts engineering contexts only.
    ctxs[SYNTHETIC] = [("2026-11-09T00:00:01Z", CR.ASSISTANT_NAME, "F-SYN-A", ["adaptive_apex/x.py"]),
                       ("2026-11-09T00:00:02Z", CR.ASSISTANT_NAME, "F-SYN-B", ["adaptive_apex/y.py"])]
    res = replay(ctxs, count_record=a.plant_count_record_claims, read_role=not a.plant_no_role)
    fails = judge(res)
    for c, r in sorted(res.items(), key=lambda kv: kv[1]["session"]):
        if r["refused"]:
            print(f"{c[:8]} {r['session']:32s} refused {r['refused']}")
    plant = a.plant_count_record_claims or a.plant_no_role
    out = {"window": WINDOW, "contexts": len(ctxs), "plant": plant, "fails": fails,
           "verdict": "GREEN" if not fails else "RED", "read_on": _dt.date.today().isoformat()}
    print(f"contexts with a claim in the window: {len(ctxs)}")
    print("VERDICT", out["verdict"], *fails, sep="\n  ")
    if a.out:
        from adaptive_apex.governance import gate_report
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(json.dumps(out, indent=1), a.out)
    return 0 if not fails else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
