"""R-CL1548-1 gate: does a TEAM of reviewers (two models) find more than one, and do DOMAIN briefs find more
than the general brief? Pre-registered in research/R-CL1548-reviewer-team-four-steps.md section 4 (commit
70099e96), written after it and committed alone.

Cases, answer key and scorer are RP-REVIEW-3's, unedited (`scripts/run_role_replay.py` `cases_for`,
`agent_roles.grade_review_lines`). The only thing this gate adds is the brief per arm:
  G  today's `agent_roles.REVIEWER_BRIEF`;
  D  that brief plus a DOMAIN paragraph read from the rows the INTRODUCING commit names in its own message
     (register tags -> step 3's grouping), never from the keyed defect's row (a hindsight label), plus the
     cross-cutting security / performance lines. A commit naming no row gets the cross-cutting lines alone.

Modes:
  py -3.14 scripts/mc_cl1548_reviewer_team.py                  # the plants, no model (free)
  py -3.14 scripts/mc_cl1548_reviewer_team.py --briefs         # print each case's D domain, no model
  py -3.14 scripts/mc_cl1548_reviewer_team.py --live --arm G --model claude-opus-5-5 --on DATE --max-usd X
  py -3.14 scripts/mc_cl1548_reviewer_team.py --score --on DATE  # bars B1-B3 over the four arm runs

No clock (the run date is `--on`), no randomness (the decoy seed is RP-REVIEW-3's 6163).
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import shutil

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from adaptive_apex.governance import agent_roles as AR          # noqa: E402
from adaptive_apex.governance.git_env import scrubbed            # noqa: E402

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "--plant-decoy: a reply naming only each case's decoy lines scores 0 of 27 and trips B3",
        "--plant-empty: an empty reply scores 0 of 27",
        "--plant-low-only: a reply naming every keyed line at LOW severity scores 0 of 27 "
        "(the scorer counts HIGH and MEDIUM only)",
    ],
    "green": [
        "a reply naming every case's keyed lines at MEDIUM scores 27 of 27, decoy 0",
    ],
    "same_path": (
        "every reply, planted or real, is graded by agent_roles.grade_review_lines against the same "
        "RP-REVIEW-3 key; the live arms differ only in the brief passed to blind_read_runner.run_role"),
    # Added 2026-12-24, AFTER the run (disclosed in the note, section 7): the fixed seed is RP-REVIEW-3's decoy
    # seed; the fresh seed redraws every case's decoy from the run day and re-grades the SAME replies against it.
    # Report only: no bar reads the fresh decoy.
    "seeds": {"fixed": [6163], "fresh": "the run day"},
}

OUT = REPO / "artifacts" / "cl1548_reviewer_team"
CASES = REPO / "artifacts" / "cl616_role_replays" / "RP-REVIEW-3_cases.json"
PILOT = ("01da31213f", "03faa2959c", "0f2d6e1d61", "110bc40064", "31e98fc11d")
MODELS = ("claude-opus-5-5", "claude-sonnet-5-5")

#: Pre-registered bars (section 4; chosen a priori).
B1_MARGIN, B2_MARGIN, B2_NOISE, B3_DECOY = 2, 3, 1.25, 2

#: Step 3's grouping of the register's tags (research note section 3.1).
GROUPS = {
    "trading": {"CREATION", "DATA", "LIVE", "LIVE PATH", "COST", "FORWARD", "REGIME", "TESTER"},
    "governance": {"GOVERNANCE", "RELEASE", "FABRIC", "HARNESS", "RULINGS", "EVIDENCE"},
    "assurance": {"HEALTH", "TESTING", "TESTS", "GATES", "GATE", "SCENARIO"},
    "compliance": {"COMPLIANCE"},
}
DOMAIN_TEXT = {
    "trading": ("This change is on the TRADING PATH (strategy creation, data series, live orders, cost, the "
                "forward). Look hardest for: a value read before it was known (look-ahead, timing), a cost or "
                "fill priced at the wrong moment, a rule whose stated meaning the code does not implement, and "
                "two series joined on the wrong date."),
    "governance": ("This change is in GOVERNANCE AND TOOLING (commit route, claims, release, ledgers). Look "
                   "hardest for: a record that can be lost or written twice, a check that fails open, a path or "
                   "store resolved to the wrong file, and a read-modify-write not held under one lock."),
    "assurance": ("This change is in ASSURANCE (health checks, tests, gates). Look hardest for: a check that "
                  "cannot fail, a budget or timeout that decides a verdict, a reading that moves with the wall "
                  "clock or live state, and a plant that never reaches the code path it claims."),
    "compliance": ("This change touches COMPLIANCE (Sharia screening). Look hardest for: an instrument admitted "
                   "without its screen, and a screened status asserted as compliant."),
}
CROSS = ("Whatever the domain, also report SECURITY (a credential logged or sent, an external send, an unsafe "
         "path) and PERFORMANCE (work that grows with a store, or that can exceed a time budget).")
_CL = re.compile(r"\bCL-(\d+)\b")
_ROW = re.compile(r"^\| \*\*(CL-\d+)\*\* \| \*\*\[([^\]]+)\]\*\*")


def _register_tags() -> dict:
    from adaptive_apex.governance.vault_path import vault_root
    txt = subprocess.run(["git", "-C", str(vault_root()), "show", "HEAD:05-build/open-items.md"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace",
                         env=scrubbed()).stdout
    out = {}
    for line in txt.splitlines():
        m = _ROW.match(line)
        if m:
            out[m.group(1)] = {t.strip().upper() for t in re.split(r"\s*/\s*", m.group(2))}
    return out


def domains_of(commit: str, tags: dict) -> list:
    """The domains of the rows the INTRODUCING commit names in its own message (never the keyed defect)."""
    msg = subprocess.run(["git", "show", "-s", "--format=%B", commit], cwd=REPO, capture_output=True,
                         text=True, encoding="utf-8", errors="replace", env=scrubbed()).stdout
    found = set()
    for n in _CL.findall(msg):
        for t in tags.get(f"CL-{n}", ()):
            for g, members in GROUPS.items():
                if t in members:
                    found.add(g)
    return sorted(found)


def brief_for(arm: str, domains: list) -> str:
    if arm == "G":
        return AR.REVIEWER_BRIEF
    parts = [AR.REVIEWER_BRIEF] + [DOMAIN_TEXT[d] for d in domains] + [CROSS]
    return "\n\n".join(parts)


def _key_cases() -> list:
    return json.loads(CASES.read_text(encoding="utf-8"))["cases"]


def _reply(key_lines: dict, severity: str) -> str:
    out = []
    for path, lines in key_lines.items():
        if lines:
            a, b = min(lines), max(lines)
            if b - a > 5:
                b = a
            out.append(f"{severity} | {path}:{a}-{b} | planted | planted")
    return "\n".join(out)


def plants() -> dict:
    cases = _key_cases()
    res = {}
    for name, make in (("green_keyed_medium", lambda k: _reply(k["faulty"], "MEDIUM")),
                       ("red_decoy", lambda k: _reply(k.get("decoy") or {}, "MEDIUM")),
                       ("red_empty", lambda k: ""),
                       ("red_low_only", lambda k: _reply(k["faulty"], "LOW"))):
        hit = decoy = 0
        for c in cases:
            ok, det = AR.grade_review_lines(make(c["key"]), c["key"])
            hit += bool(ok)
            decoy += bool(det["decoy_pass"])
        res[name] = {"found": hit, "decoy": decoy, "of": len(cases)}
    res["ok"] = (res["green_keyed_medium"]["found"] == len(cases)
                 and res["green_keyed_medium"]["decoy"] == 0
                 and res["red_decoy"]["found"] == 0 and res["red_decoy"]["decoy"] > B3_DECOY
                 and res["red_empty"]["found"] == 0 and res["red_low_only"]["found"] == 0)
    return res


def live(arm: str, model: str, on: str, max_usd: float) -> str:
    import run_role_replay as RR
    from adaptive_apex.governance import blind_read_runner as BR
    tags = _register_tags()
    role = AR.ROLES["reviewer_at_submit"]
    rows, spent, stopped = [], 0.0, None
    base = tempfile.mkdtemp(prefix="cl1548_")
    try:
        for cid, commit, prompt, grade in RR.cases_for("reviewer_at_submit"):
            if spent >= max_usd:
                stopped = f"stopped after {len(rows)} cases: USD {spent:.2f} reached --max-usd {max_usd}"
                break
            doms = domains_of(commit, tags)
            r_role = dataclasses.replace(role, brief=brief_for(arm, doms))
            work = RR.export(commit, os.path.join(base, cid))
            r = BR.run_role(r_role, prompt, model=model, cwd=work)
            passed, detail = grade(r.text)
            spent += r.cost_usd or 0.0
            rows.append({"case": cid, "commit": commit, "domains": doms, "passed": bool(passed),
                         "detail": detail, "cost_usd": r.cost_usd, "model_ids": r.model_ids, "reply": r.text})
            print(f"{arm} {model} {cid} {doms}: {'PASS' if passed else 'FAIL'} cost={r.cost_usd}")
    finally:
        shutil.rmtree(base, ignore_errors=True)
    from adaptive_apex.governance.gate_report import write_record
    path = OUT / f"{on}_{arm}_{model}.json"
    rec = {"gate": "R-CL1548-1", "arm": arm, "model": model, "on": on, "stopped": stopped,
           "cost_usd": round(spent, 6), "cases": rows}
    os.makedirs(OUT, exist_ok=True)
    write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", str(path))
    return str(path)


def _findings(row) -> int:
    return len(re.findall(r"^\s*(HIGH|MEDIUM|LOW)\s*\|", row.get("reply") or "", re.M))


def score(on: str) -> dict:
    runs = {}
    for arm in ("G", "D"):
        for m in MODELS:
            p = OUT / f"{on}_{arm}_{m}.json"
            runs[(arm, m)] = json.loads(p.read_text(encoding="utf-8"))
    out = {"on": on, "arms": {}}
    for arm in ("G", "D"):
        rs = [runs[(arm, m)] for m in MODELS]
        ids = [c["case"] for c in rs[0]["cases"]]
        hit = {m: {c["case"] for c in runs[(arm, m)]["cases"] if c["passed"]} for m in MODELS}
        team = set().union(*hit.values())
        decoy = sum(1 for c in ids if any(x["case"] == c and x["detail"].get("decoy_pass")
                                          for r in rs for x in r["cases"]))
        nf = sum(_findings(x) for r in rs for x in r["cases"]) / max(1, len(ids) * len(rs))
        out["arms"][arm] = {"cases": len(ids), "team": len(team), "single": {m: len(hit[m]) for m in MODELS},
                            "team_excluding_pilot": len({c for c in team if c not in PILOT}),
                            "findings_per_case": round(nf, 2), "decoy_cases": decoy,
                            "cost_usd": round(sum(r["cost_usd"] for r in rs), 2),
                            "stopped": [r["stopped"] for r in rs if r["stopped"]]}
    g, d = out["arms"]["G"], out["arms"]["D"]
    out["B1"] = g["team"] >= max(g["single"].values()) + B1_MARGIN
    out["B2"] = (d["team"] >= g["team"] + B2_MARGIN
                 and d["findings_per_case"] <= B2_NOISE * g["findings_per_case"])
    out["B3"] = g["decoy_cases"] <= B3_DECOY and d["decoy_cases"] <= B3_DECOY
    out["fresh_decoy"] = fresh_decoy(on, runs)
    return out


def fresh_decoy(on: str, runs: dict) -> dict:
    """REPORT ONLY (no bar): the same replies graded against decoys redrawn with the run day as seed, so B3's
    chance baseline is not one seed's draw."""
    import run_role_replay as RR
    fresh = int(on.replace("-", ""))
    keep = RR.REVIEW3_SEED
    RR.REVIEW3_SEED = fresh
    try:
        keys = {c["commit"][:10]: c["key"] for c in RR.draw_review3_cases()["cases"]}
    finally:
        RR.REVIEW3_SEED = keep
    out = {"seed": fresh}
    for arm in ("G", "D"):
        hit = set()
        for m in MODELS:
            for x in runs[(arm, m)]["cases"]:
                ok, det = AR.grade_review_lines(x.get("reply") or "", {"faulty": {}, "decoy": keys[x["case"]]["decoy"]})
                if det["decoy_pass"]:
                    hit.add(x["case"])
        out[arm] = len(hit)
    return out


def score_arm(on: str, arm: str) -> dict:
    """Run 2 (section 9, f33c8d9c): one arm's two records, scored with run 1's grading; B1 and B3 only."""
    runs = {(arm, m): json.loads((OUT / f"{on}_{arm}_{m}.json").read_text(encoding="utf-8")) for m in MODELS}
    rs = list(runs.values())
    ids = [c["case"] for c in rs[0]["cases"]]
    hit = {m: {c["case"] for c in runs[(arm, m)]["cases"] if c["passed"]} for m in MODELS}
    team = set().union(*hit.values())
    decoy = {c["case"] for r in rs for c in r["cases"] if c["detail"].get("decoy_pass")}
    nf = sum(_findings(x) for r in rs for x in r["cases"]) / max(1, sum(len(r["cases"]) for r in rs))
    fresh = fresh_decoy(on, {**runs, **{("D", m): runs[(arm, m)] for m in MODELS}})
    out = {"on": on, "arm": arm, "cases": len(ids), "reviewed": {m: len(runs[(arm, m)]["cases"]) for m in MODELS},
           "team": len(team), "single": {m: len(hit[m]) for m in MODELS},
           "team_excluding_pilot": len({c for c in team if c not in PILOT}),
           "findings_per_case": round(nf, 2), "decoy_cases": len(decoy),
           "fresh_decoy": {"seed": fresh["seed"], arm: fresh[arm]},
           "cost_usd": round(sum(r["cost_usd"] for r in rs), 2),
           "stopped": [r["stopped"] for r in rs if r["stopped"]]}
    out["B1"] = out["team"] >= max(out["single"].values()) + B1_MARGIN
    out["B3"] = out["decoy_cases"] <= B3_DECOY
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--arm", choices=("G", "D"))
    ap.add_argument("--model", choices=MODELS)
    ap.add_argument("--on")
    ap.add_argument("--max-usd", type=float)
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--briefs", action="store_true")
    ap.add_argument("--score-arm", choices=("G", "D"))
    a = ap.parse_args(argv)
    if a.live:
        if not (a.arm and a.model and a.on and a.max_usd):
            raise SystemExit("--live needs --arm, --model, --on and --max-usd")
        print(live(a.arm, a.model, a.on, a.max_usd))
        return 0
    if a.score:
        print(json.dumps(score(a.on), indent=1))
        return 0
    if a.score_arm:
        print(json.dumps(score_arm(a.on, a.score_arm), indent=1))
        return 0
    if a.briefs:
        tags = _register_tags()
        rows = [{"case": c["commit"][:10], "domains": domains_of(c["commit"], tags)} for c in _key_cases()]
        print(json.dumps({"cases": rows, "no_domain": sum(1 for r in rows if not r["domains"])}, indent=1))
        return 0
    res = plants()
    print(json.dumps(res, indent=1))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
