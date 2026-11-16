#!/usr/bin/env python3
"""Validate answer records against schema/answer_record.schema.json.

Usage: python governance/question_register/tools/validate_answers.py answers/<release>.jsonl
Uses jsonschema if installed; otherwise runs the core checks below.
Exit code 0 = all valid, 1 = invalid lines found.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema/answer_record.schema.json").read_text(encoding="utf8"))
INDEX = json.loads((ROOT / "index.json").read_text(encoding="utf8"))
BAD_SOURCE = re.compile(r"(?i)^(tbd|todo|n/?a|none|unknown)$")


def known_ids():
    ids = set()
    for f in INDEX["families"]:
        for q in json.loads((ROOT / f["file"]).read_text(encoding="utf8"))["questions"]:
            ids.add(q["id"])
    for g in INDEX["existing_groups"]:
        for q in json.loads((ROOT / g["file"]).read_text(encoding="utf8"))["questions"]:
            ids.add(q["id"])
    for t in json.loads((ROOT / INDEX["tests_file"]).read_text(encoding="utf8"))["tests"]:
        ids.add(t["id"])
    return ids


def core_checks(r):
    errs = []
    for k in SCHEMA["required"]:
        if k not in r:
            errs.append(f"missing {k}")
    ev = r.get("evidence", [])
    if r.get("result") == "PASS" and not ev:
        errs.append("PASS without evidence")
    for e in ev:
        if not e.get("source") or BAD_SOURCE.match(str(e.get("source"))):
            errs.append(f"placeholder evidence source: {e.get('source')!r}")
        if e.get("grade") not in list("ABCDE"):
            errs.append("evidence grade must be A-E")
    for c in r.get("criteria_moved", []):
        if not re.fullmatch(r"S1-[1-7]", c):
            errs.append(f"unknown criterion {c}")
    if len(r.get("follow_ups", [])) > 3:
        errs.append("more than 3 follow-ups")
    if r.get("next_action", {}).get("blocking") and "hard floor" not in json.dumps(r).lower():
        errs.append("blocking=true requires a stated hard floor (Sharia, capital or safety)")
    linked = {"ALREADY_LOGGED", "LOGGED_BUT_MISDIAGNOSED", "FIXED_IN_WORKING_COPY_NOT_RELEASED", "REGRESSED"}
    if r.get("scope") not in {"ADOPTED_RELEASE", "WORKING_COPY", "BOTH"}:
        errs.append("scope must be ADOPTED_RELEASE, WORKING_COPY or BOTH")
    if r.get("register_status") in linked and not r.get("open_item_ref"):
        errs.append(f"register_status {r.get('register_status')} requires open_item_ref")
    if r.get("register_status") == "FIXED_IN_WORKING_COPY_NOT_RELEASED" and r.get("scope") != "BOTH":
        errs.append("FIXED_IN_WORKING_COPY_NOT_RELEASED requires scope BOTH")
    if str(r.get("question_id", "")).startswith("NEW-"):
        for k in ("question_text", "parent_question_id", "lens", "gap_not_covered_because", "depth"):
            if not r.get(k):
                errs.append(f"NEW question missing {k}")
        if isinstance(r.get("depth"), int) and r["depth"] > 3:
            errs.append("NEW question depth > 3 (rabbit-hole guard)")
    return errs


def main(path):
    try:
        import jsonschema
        v = jsonschema.Draft202012Validator(SCHEMA)
    except ImportError:
        v = None
    ids = known_ids()
    bad = 0
    for n, line in enumerate(Path(path).read_text(encoding="utf8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError as e:
            print(f"line {n}: not JSON ({e})"); bad += 1; continue
        errs = core_checks(r)
        if v:
            errs += [e.message for e in v.iter_errors(r)]
        if r.get("question_id") not in ids and not str(r.get("question_id", "")).startswith("NEW-"):
            errs.append(f"unknown question_id {r.get('question_id')} (use NEW-<n> for proposed questions)")
        if errs:
            bad += 1
            print(f"line {n} ({r.get('question_id')}): " + "; ".join(dict.fromkeys(errs)))
    print("OK" if not bad else f"{bad} invalid line(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
