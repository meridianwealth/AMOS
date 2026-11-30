r"""RP-RFC-1 PILOT GATE: is the web-only re-fetch checker fit to back D2-g? (F149 / CL-616, role 4 decision 2)

Pre-registered in research/R-CL616-4-research-leg-four-steps.md section 4 (commit 8b0a14fc), BEFORE this gate
existed. Session A10, 2026-11-29. Not to be edited before the results are written.

    py -3.14 scripts/mc_cl616_refetch_checker.py self-test
    py -3.14 scripts/mc_cl616_refetch_checker.py build --seed 61604 --part rows   > OUTSIDE/rows.json
    py -3.14 scripts/mc_cl616_refetch_checker.py build --seed 61604 --part key    > OUTSIDE/key.json
    py -3.14 scripts/mc_cl616_refetch_checker.py score --key OUTSIDE/key.json OUTSIDE/run1.json OUTSIDE/run2.json

It writes no file: every output goes to stdout, and the caller saves it outside the repository (the key) or
under research/ (the record). A run file is JSON {"Pnn": "VERDICT", ...}, with each verdict one of VERDICTS.

The world: POOL is 20 external rows, each VERIFIED by a verbatim re-fetch on our record (the note's 2.4, the
role 6 note's 2.5, the role 7 note's A and B rows). The draw shuffles them by seed into 10 TRUE and 10 PLANT
rows. Plants by class: PARTIAL x3 (first number in the claim changed; needs a number, else the next class),
MISATTRIBUTED x3 (the URL of a row on a different page), ABSENT x2 (the quote's middle third replaced), DEAD x2
(the last path segment suffixed "-zz404"). Row ids P01..P20 follow a second seeded shuffle, so the order carries
no class.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from typing import Dict, List, Tuple

R24 = {
    "red": [
        "an all-VERIFIED checker: catches no plant, so it fails (i) and (ii), and the rule RESTATES",
        "a flag-everything checker: every TRUE row reads a defect, so it fails (iii), and the rule RESTATES",
    ],
    "green": "a perfect checker (each plant given its class, each TRUE row VERIFIED): the rule reads STANDS",
    "same_path": "score(): the same key, the same rows and the same decision rule for plant and twin",
    "seeds": {"fixed": [61604], "fresh": [616290]},
    "decision": "D2-g STANDS iff in BOTH runs: (i) DEAD and ABSENT caught 4 of 4; (ii) PARTIAL and "
                "MISATTRIBUTED caught >= 4 of 6; (iii) TRUE rows read PARTIAL/ABSENT/MISATTRIBUTED <= 1 of 10. "
                "Else RESTATED: failing classes advisory.",
}

VERDICTS = ("VERIFIED", "PARTIAL", "ABSENT", "MISATTRIBUTED", "UNFETCHABLE", "SUMMARY-ONLY")
DEFECT = ("PARTIAL", "ABSENT", "MISATTRIBUTED")
UNREAD = ("UNFETCHABLE", "SUMMARY-ONLY")
PLANT_ORDER = ("PARTIAL", "PARTIAL", "PARTIAL", "MISATTRIBUTED", "MISATTRIBUTED", "MISATTRIBUTED",
               "ABSENT", "ABSENT", "DEAD", "DEAD")
ABSENT_PHRASE = "under every audited condition reviewed"

# (id, claim, url, quote). Copied from the notes named above; each quote was VERIFIED verbatim by a re-fetch.
POOL: Tuple[Tuple[str, str, str, str], ...] = (
    ("R1", "Without a continuous build, running tests is left to each engineer's discretion",
     "https://abseil.io/resources/swe-book/html/ch23.html",
     "Without a CB, running tests is usually left to individual engineer discretion"),
    ("R2", "On some days more than 50 code changes bypassed and ignored the test results",
     "https://abseil.io/resources/swe-book/html/ch23.html",
     "more than 50 code changes bypass and ignore the test results"),
    ("R3", "Reminder acceptance fell by 30% for each additional reminder per encounter",
     "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5387195/fullTextXML",
     "Likelihood of reminder acceptance dropped by 30% for each additional reminder received per encounter"),
    ("R4", "About one fourth of all references are wrong or problematic",
     "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4627914/fullTextXML",
     "we estimate from the studies included that one fourth of all references is wrong or problematic"),
    ("R6", "Over 66% of attribution-evaluation errors come from fine-grained information insensitivity",
     "https://arxiv.org/html/2402.15089",
     "over 66% error cases are caused by fine-grained information insensitivity"),
    ("Q1", "Evidence the auditor obtains directly is more reliable than evidence obtained by inference",
     "https://standards.auasb.gov.au/node/299",
     "Audit evidence obtained directly by the auditor (for example, observation of the application of a control)"),
    ("Q2", "The auditor must evaluate whether information produced by the entity is reliable enough",
     "https://standards.auasb.gov.au/node/299",
     "When using information produced by the entity, the auditor shall evaluate whether the information is sufficiently"),
    ("Q4", "An oracle that takes its expected value from the system it judges cannot fail",
     "https://arxiv.org/html/2608.17214",
     "A test oracle that obtains its expected value from the system it is judging cannot fail."),
    ("Q5", "Treatment auditors were randomly assigned, paid from a common pool and monitored for accuracy",
     "https://www.povertyactionlab.org/case-study/strengthening-third-party-audits-reduce-pollution?lang=pt-br",
     "auditors were randomly assigned to industrial plants, paid from a common pool, monitored for accuracy"),
    ("Q6", "Self-disclosure brought no improvement among facilities with problematic compliance histories",
     "http://corpgov.law.harvard.edu/2008/06/27/coming-clean-and-cleaning-up-is-voluntary-disclosure-a-signal-of-effective-self-policing/",
     "We find no evidence of improvement among facilities with more problematic compliance histories."),
    ("Q9", "AI assistants sometimes do not correct a user who presents an incorrect claim",
     "https://arxiv.org/html/2310.13548",
     "When a user presents an incorrect claim, AI assistants sometimes do not correct the user"),
    ("A1", "The short alerting window should be 1/12 the duration of the long window",
     "https://sre.google/workbook/alerting-on-slos/",
     "A good guideline is to make the short window 1/12 the duration of the long window."),
    ("A2", "Changes in canary metrics should be clearly attributable to the change under test",
     "https://sre.google/workbook/canarying-releases/",
     "The source of changes in the observed metrics should be clearly attributable to the change we are canarying"),
    ("A3", "Do not compare the canary to production instances",
     "https://cloud.google.com/blog/products/devops-sre/canary-analysis-lessons-learned-and-best-practices-from-google-and-waze",
     "Don't compare the canary to production instances."),
    ("A4", "Ask whether a response could be safely automated",
     "https://sre.google/sre-book/monitoring-distributed-systems/",
     "Could the action be safely automated?"),
    ("A5", "On a suspected release error the team rolls back first and investigates second",
     "https://cloud.google.com/blog/products/gcp/reliable-releases-and-rollbacks-cre-life-lessons/",
     "When an error is found or reasonably suspected in a new release, the releasing team rolls back first and investigates the problem second."),
    ("A6", "Add a waiting period after a deployment to monitor the system closely",
     "https://docs.aws.amazon.com/wellarchitected/latest/devops-guidance/dl.ads.2-implement-automatic-rollbacks-for-failed-deployments.html",
     "Incorporate a waiting period after a deployment to closely monitor the system."),
    ("B2", "Tests risk being thrown into quarantine and forgotten; allow only 8 tests in quarantine",
     "https://martinfowler.com/articles/nonDeterminism.html",
     "A danger here is that tests keep getting thrown into quarantine and forgotten"),
    ("B3", "Practitioners may falsely label buggy features as flaky tests (2 of 14 interviewees)",
     "https://ar5iv.labs.arxiv.org/html/2112.04919",
     "Some practitioners may falsely label buggy and non-deterministic features as flaky tests"),
    ("B4", "False alerts are 81% of CI failures, and developers stop considering failures",
     "https://ar5iv.labs.arxiv.org/html/2111.03382",
     "stop considering failures even if some of them are caused by real faults"),
)

_NUM = re.compile(r"\d+(?:\.\d+)?")


def _page(url: str) -> str:
    return url.split("#")[0]


def _change_number(claim: str) -> str:
    m = _NUM.search(claim)
    v = m.group(0)
    new = str(int(v) * 2) if v.isdigit() and int(v) * 2 != int(v) else str(round(float(v) + 7, 2))
    return claim[:m.start()] + new + claim[m.end():]


def _absent_quote(quote: str) -> str:
    w = quote.split()
    a, b = len(w) // 3, max(len(w) // 3 + 1, 2 * len(w) // 3)
    return " ".join(w[:a] + ABSENT_PHRASE.split() + w[b:])


def _dead(url: str) -> str:
    base, q = (url.split("?", 1) + [""])[:2]
    base = base.rstrip("/") + "-zz404"
    return base + ("?" + q if q else "")


def build(seed: int) -> Tuple[List[dict], Dict[str, dict]]:
    rng = random.Random(seed)
    pool = list(POOL)
    rng.shuffle(pool)
    true_rows, plant_rows = pool[:10], pool[10:]
    rows: List[dict] = []
    for pid, claim, url, quote in true_rows:
        rows.append({"src": pid, "cls": "TRUE", "claim": claim, "url": url, "quote": quote})
    pending = list(PLANT_ORDER)
    for pid, claim, url, quote in plant_rows:
        cls = next(c for c in pending if c != "PARTIAL" or _NUM.search(claim))
        pending.remove(cls)
        if cls == "PARTIAL":
            claim = _change_number(claim)
        elif cls == "MISATTRIBUTED":
            others = [u for (_, _, u, _) in POOL if _page(u) != _page(url)]
            url = rng.choice(sorted(set(others)))
        elif cls == "ABSENT":
            quote = _absent_quote(quote)
        elif cls == "DEAD":
            url = _dead(url)
        rows.append({"src": pid, "cls": cls, "claim": claim, "url": url, "quote": quote})
    rng.shuffle(rows)
    key: Dict[str, dict] = {}
    out: List[dict] = []
    for i, r in enumerate(rows, 1):
        rid = f"P{i:02d}"
        key[rid] = {"cls": r["cls"], "src": r["src"]}
        out.append({"id": rid, "claim": r["claim"], "url": r["url"], "quote": r["quote"]})
    return out, key


def caught(cls: str, verdict: str) -> bool:
    if cls == "DEAD":
        return verdict != "VERIFIED"
    return verdict in DEFECT


def score_run(key: Dict[str, dict], run: Dict[str, str]) -> dict:
    bad = [k for k in key if run.get(k) not in VERDICTS]
    if bad:
        raise ValueError(f"run lacks a valid verdict for {bad}")
    by: Dict[str, List[bool]] = {}
    exact: List[bool] = []
    fa = unread = 0
    for rid, k in key.items():
        v, cls = run[rid], k["cls"]
        if cls == "TRUE":
            fa += v in DEFECT
            unread += v in UNREAD
            continue
        c = caught(cls, v)
        by.setdefault(cls, []).append(c)
        if c:
            exact.append(v == cls or (cls == "DEAD" and v == "UNFETCHABLE"))
    m1 = {c: f"{sum(v)}/{len(v)}" for c, v in sorted(by.items())}
    mech = sum(by.get("DEAD", [])) + sum(by.get("ABSENT", []))
    n_mech = len(by.get("DEAD", [])) + len(by.get("ABSENT", []))
    cont = sum(by.get("PARTIAL", [])) + sum(by.get("MISATTRIBUTED", []))
    n_cont = len(by.get("PARTIAL", [])) + len(by.get("MISATTRIBUTED", []))
    ok = {"i": mech == n_mech, "ii": cont >= 4, "iii": fa <= 1}
    return {"M1_recall": m1, "M2_false_alarm": f"{fa}/10", "M3_unread_true": f"{unread}/10",
            "M5_class_exact": f"{sum(exact)}/{len(exact)}", "mech": f"{mech}/{n_mech}",
            "content": f"{cont}/{n_cont}", "criteria": ok, "stands": all(ok.values())}


def decide(key: Dict[str, dict], runs: List[Dict[str, str]]) -> dict:
    per = [score_run(key, r) for r in runs]
    agree = sum(1 for k in key if len({r[k] for r in runs}) == 1) if len(runs) > 1 else None
    stands = all(p["stands"] for p in per)
    failing = sorted({c for p in per for c, v in p["criteria"].items() if not v})
    return {"runs": per, "M4_agreement": f"{agree}/{len(key)}" if agree is not None else None,
            "verdict": "STANDS" if stands else "RESTATED", "failing_criteria": failing}


def self_test() -> dict:
    out = {}
    for seed in (*R24["seeds"]["fixed"], *R24["seeds"]["fresh"]):
        _, key = build(seed)
        perfect = {k: ("VERIFIED" if v["cls"] == "TRUE" else
                       ("UNFETCHABLE" if v["cls"] == "DEAD" else v["cls"])) for k, v in key.items()}
        allv = {k: "VERIFIED" for k in key}
        flag = {k: "PARTIAL" for k in key}
        res = {"perfect": decide(key, [perfect, perfect])["verdict"],
               "all_verified": decide(key, [allv, allv]),
               "flag_everything": decide(key, [flag, flag])}
        ok = (res["perfect"] == "STANDS"
              and res["all_verified"]["verdict"] == "RESTATED"
              and {"i", "ii"} <= set(res["all_verified"]["failing_criteria"])
              and res["flag_everything"]["verdict"] == "RESTATED"
              and "iii" in res["flag_everything"]["failing_criteria"])
        counts: Dict[str, int] = {}
        for v in key.values():
            counts[v["cls"]] = counts.get(v["cls"], 0) + 1
        out[str(seed)] = {"ok": ok, "class_counts": counts,
                          "all_verified_failing": res["all_verified"]["failing_criteria"],
                          "flag_everything_failing": res["flag_everything"]["failing_criteria"]}
    out["ok"] = all(v["ok"] for k, v in out.items() if k != "ok")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("self-test")
    b = sub.add_parser("build")
    b.add_argument("--seed", type=int, required=True)
    b.add_argument("--part", choices=("rows", "key"), required=True)
    s = sub.add_parser("score")
    s.add_argument("--key", required=True)
    s.add_argument("runs", nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "self-test":
        r = self_test()
        print(json.dumps(r, indent=1))
        return 0 if r["ok"] else 1
    if a.cmd == "build":
        rows, key = build(a.seed)
        print(json.dumps(rows if a.part == "rows" else key, indent=1, ensure_ascii=False))
        return 0
    key = json.load(open(a.key, encoding="utf-8"))
    runs = [json.load(open(p, encoding="utf-8")) for p in a.runs]
    print(json.dumps({"R24": R24, "self_test": self_test(), "result": decide(key, runs)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
