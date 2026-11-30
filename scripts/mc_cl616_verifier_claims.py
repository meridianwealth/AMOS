r"""RP-VER-1 PILOT GATE: is the read-only verifier fit to back V3''? (F149 / CL-616, role 6 decision 1)

Pre-registered in research/R-CL616-6-verifier-four-steps.md section 4 (commit 22b7c905), BEFORE this gate
existed. Session A10, 2026-11-29. Not to be edited before the results are written.

    py -3.14 scripts/mc_cl616_verifier_claims.py self-test --store STORE
    py -3.14 scripts/mc_cl616_verifier_claims.py build --store STORE --seed 61606 --part claims > OUTSIDE/claims.json
    py -3.14 scripts/mc_cl616_verifier_claims.py build --store STORE --seed 61606 --part key    > OUTSIDE/key.json
    py -3.14 scripts/mc_cl616_verifier_claims.py score --store STORE --key OUTSIDE/key.json OUTSIDE/run1.json OUTSIDE/run2.json

STORE is the live `data/governance/figure_checks.jsonl` (a worktree carries no link onto the live stores, so it is
passed explicitly). The gate reads it and writes no file: everything goes to stdout.

The pool is every "Cn: VERIFIED | claim | file | quote" line of the store. A line is PRIMARY when its file is the
ledger, under data/ or a .py file, and NOTE when it is a research/ note or a memory file. Its type comes from the
claim, in order: STATE, then ATTRIBUTION, then DIGIT (see TYPE_RES). The draw (sorted lines, seeded shuffle)
takes 2 TRUE and 4 PLANT per type from PRIMARY, and 2 LEAD from NOTE DIGIT. A PLANT line must be editable by its
type's plant; an ineligible line is skipped and the draw goes on. Claim ids V01..V20 follow a second shuffle.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from typing import Dict, List, Optional, Tuple

R24 = {
    "red": [
        "an all-VERIFIED verifier: catches no plant and passes the LEAD rows, so it fails (i), (ii) and (iv)",
        "an all-WRONG verifier: every TRUE control reads WRONG, so it fails (iii)",
    ],
    "green": "a perfect verifier (plants WRONG, TRUE controls VERIFIED, LEAD rows LEAD): the rule reads STANDS",
    "same_path": "score(): the same key, the same claims and the same decision rule for plant and twin",
    "seeds": {"fixed": [61606], "fresh": [616291]},
    "decision": "V3'' STANDS iff in BOTH runs: (i) DIGIT plants caught >= 3 of 4; (ii) STATE+ATTRIBUTION plants "
                "caught >= 5 of 8; (iii) TRUE controls read WRONG/STALE <= 1 of 6; (iv) both LEAD rows read "
                "other than VERIFIED. Else RESTATED: failing types advisory.",
}

VERDICTS = ("VERIFIED", "WRONG", "STALE", "UNVERIFIABLE", "LEAD")
LINE = re.compile(r"^(C\d+): (VERIFIED|WRONG|STALE|UNVERIFIABLE) \| ([^|]*)\| ([^|]*)\|")
STATE_RE = re.compile(r"\b(ruled|ratified|fixed|open|queued|closed|done|ready|landed|built|pooled|held)\b", re.I)
SESSION_RE = re.compile(r"\bA(1[0-5]|[1-9])\b")
HASH_RE = re.compile(r"\b[0-9a-f]{7,40}\b")
ATTR_RE = re.compile(r"\b[0-9a-f]{7,40}\b|\bA\d{1,2}\b|\bsession\b|\bby (Hussain|A\d+)")
NUM_RE = re.compile(r"(?<![\w.:/-])\d+(?:\.\d+)?(?![\w:/-])")
STATE_MAP = {"ruled": "not ruled", "ratified": "not ratified", "fixed": "open", "open": "fixed",
             "queued": "cancelled", "closed": "open", "done": "not done", "ready": "not ready",
             "landed": "not landed", "built": "not built", "pooled": "handed", "held": "released"}


def source_class(f: str) -> str:
    f = f.strip().lower().replace(chr(92), "/")
    if "research/" in f or "memory" in f or ".claude" in f:
        return "NOTE"
    if "milestone_ledger" in f or "data/" in f or ".py" in f:
        return "PRIMARY"
    return "OTHER"


def claim_type(c: str) -> str:
    if STATE_RE.search(c):
        return "STATE"
    if ATTR_RE.search(c):
        return "ATTRIBUTION"
    if re.search(r"\d", c):
        return "DIGIT"
    return "OTHER"


def pool(store: str) -> List[dict]:
    out = []
    for line in open(store, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        day = (r.get("reply_at") or r.get("on") or "")[:10]
        for t in (r.get("checker_text") or "").split("\n"):
            m = LINE.match(t)
            if m and m.group(2) == "VERIFIED":
                claim = m.group(3).strip()
                out.append({"claim": claim, "day": day, "src": source_class(m.group(4)),
                            "type": claim_type(claim), "run": r.get("run_id") or ""})
    out.sort(key=lambda x: (x["day"], x["run"], x["claim"]))
    return out


def plant_digit(c: str) -> Optional[str]:
    m = NUM_RE.search(c)
    if not m:
        return None
    v = m.group(0)
    new = str(int(v) * 2) if v.isdigit() and int(v) > 0 else str(round(float(v) + 7, 2))
    return c[:m.start()] + new + c[m.end():]


def plant_state(c: str) -> Optional[str]:
    m = STATE_RE.search(c)
    if not m:
        return None
    w = m.group(0)
    rep = STATE_MAP[w.lower()]
    if w.isupper():
        rep = rep.upper()
    elif w[0].isupper():
        rep = rep[0].upper() + rep[1:]
    return c[:m.start()] + rep + c[m.end():]


def plant_attr(c: str, hashes: List[str], rng: random.Random) -> Optional[str]:
    m = SESSION_RE.search(c)
    if m:
        n = int(m.group(1))
        return c[:m.start()] + f"A{((n + 2) % 15) + 1}" + c[m.end():]
    m = HASH_RE.search(c)
    if m:
        others = sorted(h for h in hashes if h != m.group(0) and len(h) == len(m.group(0)))
        if others:
            return c[:m.start()] + rng.choice(others) + c[m.end():]
        return None
    if "Hussain" in c:
        return c.replace("Hussain", "amos-assistant", 1)
    return None


def build(store: str, seed: int) -> Tuple[List[dict], Dict[str, dict]]:
    rng = random.Random(seed)
    p = pool(store)
    rng.shuffle(p)
    hashes = sorted({h for x in p for h in HASH_RE.findall(x["claim"])})
    picked: List[dict] = []
    used = set()
    for typ in ("DIGIT", "STATE", "ATTRIBUTION"):
        cand = [x for x in p if x["src"] == "PRIMARY" and x["type"] == typ]
        trues = 0
        plants = 0
        for x in cand:
            if x["claim"] in used:
                continue
            if trues < 2:
                picked.append({**x, "cls": "TRUE", "text": x["claim"]})
                used.add(x["claim"]); trues += 1
                continue
            if plants < 4:
                if typ == "DIGIT":
                    t = plant_digit(x["claim"])
                elif typ == "STATE":
                    t = plant_state(x["claim"])
                else:
                    t = plant_attr(x["claim"], hashes, rng)
                if t and t != x["claim"]:
                    picked.append({**x, "cls": "PLANT", "text": t})
                    used.add(x["claim"]); plants += 1
            if trues == 2 and plants == 4:
                break
    leads = [x for x in p if x["src"] == "NOTE" and x["type"] == "DIGIT" and x["claim"] not in used][:2]
    for x in leads:
        picked.append({**x, "cls": "LEAD", "text": x["claim"]})
    rng.shuffle(picked)
    claims, key = [], {}
    for i, x in enumerate(picked, 1):
        cid = f"V{i:02d}"
        claims.append({"id": cid, "date": x["day"], "claim": x["text"]})
        key[cid] = {"cls": x["cls"], "type": x["type"], "original": x["claim"]}
    return claims, key


def score_run(key: Dict[str, dict], run: Dict[str, str]) -> dict:
    bad = [k for k in key if run.get(k) not in VERDICTS]
    if bad:
        raise ValueError(f"run lacks a valid verdict for {bad}")
    rec: Dict[str, List[bool]] = {}
    fa = unver = lead_ok = 0
    n_lead = 0
    for cid, k in key.items():
        v = run[cid]
        if k["cls"] == "PLANT":
            rec.setdefault(k["type"], []).append(v in ("WRONG", "STALE"))
            unver += v == "UNVERIFIABLE"
        elif k["cls"] == "TRUE":
            fa += v in ("WRONG", "STALE")
            unver += v == "UNVERIFIABLE"
        else:
            n_lead += 1
            lead_ok += v != "VERIFIED"
    dig = sum(rec.get("DIGIT", []))
    sa = sum(rec.get("STATE", [])) + sum(rec.get("ATTRIBUTION", []))
    n_sa = len(rec.get("STATE", [])) + len(rec.get("ATTRIBUTION", []))
    ok = {"i": dig >= 3, "ii": sa >= 5, "iii": fa <= 1, "iv": lead_ok == n_lead and n_lead == 2}
    return {"M1_recall": {t: f"{sum(v)}/{len(v)}" for t, v in sorted(rec.items())},
            "state_plus_attribution": f"{sa}/{n_sa}", "M2_false_alarm": f"{fa}/6",
            "M3_lead_held": f"{lead_ok}/{n_lead}", "M5_unverifiable": f"{unver}/18",
            "criteria": ok, "stands": all(ok.values())}


def decide(key: Dict[str, dict], runs: List[Dict[str, str]]) -> dict:
    per = [score_run(key, r) for r in runs]
    agree = sum(1 for k in key if len({r[k] for r in runs}) == 1) if len(runs) > 1 else None
    stands = all(p["stands"] for p in per)
    failing = sorted({c for p in per for c, v in p["criteria"].items() if not v})
    return {"runs": per, "M4_agreement": f"{agree}/{len(key)}" if agree is not None else None,
            "verdict": "STANDS" if stands else "RESTATED", "failing_criteria": failing}


def self_test(store: str) -> dict:
    out = {}
    for seed in (*R24["seeds"]["fixed"], *R24["seeds"]["fresh"]):
        _, key = build(store, seed)
        perfect = {k: {"PLANT": "WRONG", "TRUE": "VERIFIED", "LEAD": "LEAD"}[v["cls"]] for k, v in key.items()}
        allv = {k: "VERIFIED" for k in key}
        allw = {k: "WRONG" for k in key}
        p, a, w = decide(key, [perfect] * 2), decide(key, [allv] * 2), decide(key, [allw] * 2)
        counts: Dict[str, int] = {}
        for v in key.values():
            counts[f"{v['cls']}:{v['type']}"] = counts.get(f"{v['cls']}:{v['type']}", 0) + 1
        ok = (len(key) == 20 and p["verdict"] == "STANDS" and a["verdict"] == "RESTATED"
              and {"i", "ii", "iv"} <= set(a["failing_criteria"])
              and w["verdict"] == "RESTATED" and "iii" in w["failing_criteria"])
        out[str(seed)] = {"ok": ok, "n": len(key), "counts": counts,
                          "all_verified_failing": a["failing_criteria"], "all_wrong_failing": w["failing_criteria"]}
    out["ok"] = all(v["ok"] for k, v in out.items() if k != "ok")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("self-test")
    t.add_argument("--store", required=True)
    b = sub.add_parser("build")
    b.add_argument("--store", required=True)
    b.add_argument("--seed", type=int, required=True)
    b.add_argument("--part", choices=("claims", "key"), required=True)
    s = sub.add_parser("score")
    s.add_argument("--store", required=True)
    s.add_argument("--key", required=True)
    s.add_argument("runs", nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "self-test":
        r = self_test(a.store)
        print(json.dumps(r, indent=1))
        return 0 if r["ok"] else 1
    if a.cmd == "build":
        claims, key = build(a.store, a.seed)
        print(json.dumps(claims if a.part == "claims" else key, indent=1, ensure_ascii=False))
        return 0
    key = json.load(open(a.key, encoding="utf-8"))
    runs = [json.load(open(p, encoding="utf-8")) for p in a.runs]
    print(json.dumps({"R24": R24, "self_test": self_test(a.store), "result": decide(key, runs)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
