r"""Gate for F149 / CL-616: does the agent role registry refuse what it says it refuses, and does every
recorded qualification stand on a replay the shipped grader reproduces?

    py -3.14 scripts/mc_cl616_role_registry.py

PRE-REGISTERED (fixed before the first run; research/R-CL616-agent-role-registry.md, Simulation):
  P1  an unqualified exact model assigned to a role REFUSES; the same model with a passing replay of
      that role's own replay is assigned (twin).
  P2  a generated Claude adapter for a read-only role allows exactly Read, Grep, Glob and denies every
      write tool, PowerShell included; a role planted with a write tool is INVALID and the runner refuses it.
  P3  an alias ("haiku", "opus", "inherit") REFUSES even with a pass recorded under it.
  P4  a hand edit to a generated adapter reads DIFFERS in `check`; a fresh rendering reads clean (twin).
  P5  a blind read with no LOCUS line grades FAIL; one naming the fix's file grades PASS (twin).
  P6  a one-case qualification is described as "passed once" with "not a rate", never with a percentage.
  R1  every qualification in the registry cites a replay artefact that exists, names the same exact model
      id, and whose stored per-case grades the SHIPPED grader reproduces from the stored replies (a record
      that cannot replay is K06).
  R2  every replay artefact on disk is re-graded the same way, whether or not it qualified anything.

Every plant runs through the shipped functions, never a copy. The gate reads no clock and starts no
model. Exit 0 when every clause holds, 1 when one fails (named).
"""
from __future__ import annotations

import dataclasses
import glob
import json
import os
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import agent_roles as AR  # noqa: E402
from adaptive_apex.governance import blind_read_runner as BR  # noqa: E402
from adaptive_apex.governance import role_adapters as RA  # noqa: E402

R24 = {
    "red": [
        "P1: an exact model with no replay, or with another role's replay, is assigned",
        "P2: a read-only role planted with the shell tool validates or reaches the runner",
        "P3: an alias (haiku, opus, inherit) is assigned on a pass recorded under it",
        "P4: a hand edit to a generated Claude adapter is not named by check",
        "P5: a blind read with no LOCUS line grades PASS",
        "P6: a one-case qualification is described as a rate",
        "P7: a Wilson replay qualifies with no bar set, or below the bar",
    ],
    "green": [
        "P1: the same exact model with its own role's passing replay is assigned",
        "P2: the shipped read-only role allows exactly Read, Grep, Glob and denies every write tool",
        "P4: a fresh rendering checks clean",
        "P5: a blind read naming the fix's file grades PASS",
        "P7: 24 of 30 qualifies at a bar of 0.6",
        "R1/R2: every recorded replay re-grades, through the shipped grader, to its stored grade",
    ],
    "same_path": "every plant and twin calls the shipped functions (agent_roles.assign, validate, "
                 "describe, grade_blind_read; role_adapters.write, check, claude_tools; "
                 "blind_read_runner.build_argv); none is a copy",
    "seeds": {"fixed": [616], "fresh": "none needed: the gate draws no random number, every plant is "
                                       "a fixed construction and a re-run is identical"},
}
REPLAY_DIR = os.path.join(REPO, "artifacts", "cl616_role_replays")
EXACT = "claude-haiku-5-5"


def _q(role, model, passed, replay=None, on="2026-11-10"):
    return AR.Qualification(role, model, on, replay or AR.ROLES[role].replay,
                            tuple(f"c{i}" for i in range(len(passed))), tuple(passed), None, "plant")


def _refuses(fn) -> bool:
    try:
        fn()
    except AR.RoleRefused:
        return True
    return False


#: CL-690: the (role, replay) pairs this gate can re-grade, each by its own grader below. A record whose replay
#: this commit's registry does not know is NEWER than this commit's code (a close runs a pinned commit's gate
#: over the live records) and reads UNGRADED; a replay the registry knows and this table lacks is a FAIL.
GRADED = frozenset({
    ("figure_checker", "RP-FIGURE-1"),
    ("reviewer_at_submit", "RP-REVIEW-1"), ("reviewer_at_submit", "RP-REVIEW-2"),
    ("reviewer_at_submit", "RP-REVIEW-3"),
    ("blind_reader", "RP-BLIND-1"), ("blind_reader", "RP-BLIND-2"),
})


def r2_reading(rec: dict):
    """("HOLDS" | "FAILS" | "UNGRADED", detail) for one stored replay record (CL-690)."""
    rid, role = rec.get("replay_id"), rec.get("agent_role")
    stored = [c["passed"] for c in rec["cases"]]
    if rid not in AR.REPLAYS:
        return "UNGRADED", (f"replay {rid} is not in this commit's registry: the record is newer than this "
                            f"code, so this commit's gate does not judge it")
    if (role, rid) not in GRADED:
        return "FAILS", f"no grader for {role} on {rid}, a replay this commit registers"
    return ("HOLDS" if regrade(rec) == stored else "FAILS"), f"stored {stored}"


def regrade(rec: dict) -> list:
    """The per-case grades the SHIPPED grader gives the stored replies. Only for a pair in GRADED."""
    if (rec.get("agent_role"), rec.get("replay_id")) not in GRADED:
        raise ValueError(f"no grader for {rec.get('agent_role')} on {rec.get('replay_id')} (CL-690)")
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    import run_role_replay as RR
    out = []
    for c in rec["cases"]:
        reply = c.get("reply") or ""
        role = rec["agent_role"]
        if role == "figure_checker":
            ok = AR.grade_figure_check(reply, RR.FIGURE_EXPECTED)[0]
        elif role == "reviewer_at_submit" and rec.get("replay_id") in ("RP-REVIEW-2", "RP-REVIEW-3"):
            # each record re-grades by ITS OWN replay's key and grader (CL-616, dated notes under 1170 and 1172)
            path = RR.REVIEW_CASES_FILE if rec["replay_id"] == "RP-REVIEW-2" else RR.REVIEW3_CASES_FILE
            with open(path, encoding="utf-8") as fh:
                keys = {x["commit"][:10]: x["key"] for x in json.load(fh)["cases"]}
            grade = AR.grade_review_case if rec["replay_id"] == "RP-REVIEW-2" else AR.grade_review_lines
            ok = grade(reply, keys[c["case"]])[0]
        elif role == "reviewer_at_submit":
            ok = AR.grade_review(reply, ["kappa_estimate"], ["closure", "import"])[0]
        elif rec.get("replay_id") == "RP-BLIND-2":
            with open(RR.CASES_FILE, encoding="utf-8") as fh:
                drawn = {x["cl"]: x for x in json.load(fh)["cases"]}
            d = drawn[c["case"]]
            ok = AR.grade_blind_read(reply, {"klass": d["klass"], "locus": d["loci"][0], "loci": d["loci"]})[0]
        else:
            ok = AR.grade_blind_read(reply, RR.BLIND_CASES[c["case"]]["truth"])[0]
        out.append(bool(ok))
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    fails = []

    def clause(name, ok, detail=""):
        print(f"{name}: {'HOLDS' if ok else 'FAILS'}{' — ' + detail if detail else ''}")
        if not ok:
            fails.append(name)

    br = "blind_reader"
    fc = "figure_checker"                      # an all-pass replay; the blind reader's is Wilson-ruled
    clause("P1 plant", _refuses(lambda: AR.assign(fc, EXACT, quals=())))
    clause("P1 twin", not _refuses(lambda: AR.assign(fc, EXACT, quals=(_q(fc, EXACT, (True,)),))))
    clause("P1 other-replay plant", _refuses(lambda: AR.assign(br, EXACT, quals=(_q(br, EXACT, (True,), "RP-FIGURE-1"),))))
    # P7 (CL-616 amended, 541c3144): a Wilson replay with no bar qualifies no one; with a bar it qualifies
    # at and only at the bar, through the shipped `assign` and `role_cases.wilson_lower`
    rid = AR.ROLES[br].replay                  # R-CL619-2: RP-BLIND-3 since 2026-11-12
    saved = AR.REPLAYS[rid]
    try:
        AR.REPLAYS[rid] = dataclasses.replace(saved, bar=None)
        clause("P7 plant (no bar)", _refuses(lambda: AR.assign(br, EXACT, quals=(_q(br, EXACT, (True,) * 30),))))
        AR.REPLAYS[rid] = dataclasses.replace(saved, bar=0.6)
        clause("P7 twin (24 of 30 at bar 0.6)",
               not _refuses(lambda: AR.assign(br, EXACT, quals=(_q(br, EXACT, (True,) * 24 + (False,) * 6),))))
        clause("P7 plant (21 of 30 at bar 0.6)",
               _refuses(lambda: AR.assign(br, EXACT, quals=(_q(br, EXACT, (True,) * 21 + (False,) * 9),))))
    finally:
        AR.REPLAYS[rid] = saved

    allowed, denied = RA.claude_tools(AR.ROLES["reviewer_at_submit"])
    clause("P2 twin", allowed == ["Read", "Grep", "Glob"]
           and {"Write", "Edit", "Bash", "PowerShell", "NotebookEdit", "WebFetch", "WebSearch", "Agent"} <= set(denied))
    planted = dataclasses.replace(AR.ROLES[br], tools=AR.READ_TOOLS + ("shell",))
    clause("P2 plant", bool(AR.validate(planted)) and _refuses(lambda: BR.build_argv(planted, model=EXACT)))

    clause("P3 plant", all(_refuses(lambda m=m: AR.assign(br, m, quals=(_q(br, m, (True, True)),)))
                           for m in ("haiku", "opus", "inherit")))

    with tempfile.TemporaryDirectory() as d:
        RA.write(d, "claude")
        clean = RA.check(d, "claude") == []
        p = os.path.join(d, "figure-checker.md")
        with open(p, encoding="utf-8") as fh:
            t = fh.read()
        from adaptive_apex.governance.gate_report import write_record
        write_record(t.replace("permissionMode: dontAsk", "permissionMode: acceptEdits"), p)  # a temp dir
        edited = RA.check(d, "claude")
    clause("P4 twin", clean)
    clause("P4 plant", edited == ["DIFFERS figure-checker.md (hand-edited)"], str(edited))

    truth = {"klass": "K05", "locus": "adaptive_apex/execution/kappa_estimate.py"}
    clause("P5 plant", not AR.grade_blind_read("KLASS: K05\nGAP: g", truth)[0])
    clause("P5 twin", AR.grade_blind_read(f"KLASS: K05\nLOCUS: {truth['locus']}\nGAP: g", truth)[0])

    s = AR.describe(_q(fc, EXACT, (True,)))   # all-pass wording; a Wilson record states its bound
    clause("P6", "passed once" in s and "not a rate" in s and "%" not in s, s)

    recs = {}
    for path in sorted(glob.glob(os.path.join(REPLAY_DIR, "*.json"))):
        with open(path, encoding="utf-8") as fh:
            recs[os.path.relpath(path, REPO).replace("\\", "/")] = json.load(fh)
    for q in AR.QUALIFICATIONS:
        rec = recs.get(q.evidence)
        ok = (rec is not None and q.model_id in rec["model_ids"] and rec["agent_role"] == q.agent_role
              and rec["replay_id"] == q.replay_id and list(q.passed) == [c["passed"] for c in rec["cases"]]
              and regrade(rec) == list(q.passed))
        clause(f"R1 {q.agent_role} on {q.model_id}", ok, q.evidence)
    for path, rec in recs.items():
        if "agent_role" not in rec:            # the drawn-cases record, not a replay
            continue
        word, detail = r2_reading(rec)
        if word == "UNGRADED":
            print(f"R2 {path}: UNGRADED — {detail}")
            continue
        clause(f"R2 {path}", word == "HOLDS", detail)

    print(f"{len(fails)} clause(s) fail" + (": " + ", ".join(fails) if fails else ""))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
