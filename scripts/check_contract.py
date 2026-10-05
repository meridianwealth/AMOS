#!/usr/bin/env python3
"""check_contract.py — validate an emitted L against the extracted contract.

Usage:
    python scripts/check_contract.py               # validates state/L.json
    python scripts/check_contract.py path/to.json  # validates that file
    python scripts/check_contract.py --fixture     # validates the golden fixture

FAILs (non-zero exit) on: schema violation; meta.contract_version differing
from the schema's contract_version; any absent required key — reported with
the owning chapter named (chapter map parsed from the apex-contract skill,
which stays the one source).
"""

from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LSCHEMA = os.path.join(ROOT, "contract", "l.schema.json")
FIXTURE = os.path.join(ROOT, "contract", "fixtures", "L.golden.json")
STATE = os.path.join(ROOT, "state", "L.json")
SKILL = os.path.join(ROOT, ".claude", "skills", "apex-contract", "SKILL.md")


def chapter_map() -> dict:
    """key -> owning chapter, from the skill's 'L, authoritatively' section."""
    text = open(SKILL, encoding="utf-8").read()
    out = {}
    section = re.search(r"## L, authoritatively.*?\n(.*?)\n\n", text, re.S)
    if not section:
        return out
    for line in section.group(1).splitlines():
        m = re.match(r"([\w/& ]+):\s*(.+)", line)
        if not m:
            continue
        chapter = m.group(1).strip()
        for key in re.split(r"·", m.group(2)):
            key = key.strip().split("(")[0].strip()
            if key:
                out[key] = chapter
    return out


def _validate(obj, schema, path="L"):
    """Minimal draft-07 subset validator (type/properties/required/items/enum
    /additionalProperties) — stdlib only, so the bridge can reuse it."""
    problems = []
    t = schema.get("type")
    types = t if isinstance(t, list) else ([t] if t else [])

    def _is(obj, name):
        if name == "number":
            return not isinstance(obj, bool) and isinstance(obj, (int, float))
        return isinstance(obj, {"object": dict, "array": list,
                                "string": str, "boolean": bool,
                                "null": type(None)}[name])

    if types and not any(_is(obj, name) for name in types):
        problems.append(f"{path}: expected {'|'.join(types)}, "
                        f"got {type(obj).__name__}")
        return problems
    if "enum" in schema and obj not in schema["enum"]:
        problems.append(f"{path}: {obj!r} not in enum")
    if isinstance(obj, dict) and "object" in types:
        props = schema.get("properties", {})
        for req in schema.get("required", []):
            if req not in obj:
                problems.append(f"{path}.{req}: REQUIRED KEY ABSENT")
        if schema.get("additionalProperties") is False:
            for k in obj:
                if k not in props:
                    problems.append(f"{path}.{k}: additional property refused")
        for k, sub in props.items():
            if k in obj:
                problems += _validate(obj[k], sub, f"{path}.{k}")
    elif isinstance(obj, list) and "array" in types and "items" in schema:
        for i, item in enumerate(obj[:200]):
            problems += _validate(item, schema["items"], f"{path}[{i}]")
    return problems


def obligation_checks(obj) -> list:
    """Session 2b — the emitter obligations that are rules, not shapes.
    Applied to whichever keys are present in the emit (a partial live L
    carries only its wired sections). Conventions read off the oracle's own
    fixture: drift states {no-emitter, version-skew, orphan-code} carry
    why + a filed work order; {no-field, ui-only} are absence-by-design."""
    fails = []
    drift = obj.get("drift")
    if isinstance(drift, dict):
        if not str(drift.get("surveyed") or "").strip():
            fails.append("drift.surveyed empty — a survey that never ran "
                         "cannot claim a walk (CR-008)")
        for i, row in enumerate(drift.get("chain") or []):
            st = row.get("st")
            if st in ("no-emitter", "version-skew", "orphan-code"):
                if not str(row.get("why") or "").strip():
                    fails.append(f"drift.chain[{i}] st={st} without why (CR-008)")
                if not str(row.get("wo") or "").strip():
                    fails.append(f"drift.chain[{i}] st={st} without a filed "
                                 "work order (CR-008: drift tracked as a "
                                 "warning decays)")
    for i, entry in enumerate(obj.get("learned") or []):
        for field in ("what", "ev", "eff", "rcp"):
            if not str(entry.get(field) or "").strip():
                fails.append(f"learned[{i}] missing {field} — a learner that "
                             "cannot show what changed has only moved (CR-007)")
    for i, joint in enumerate(obj.get("joints") or []):
        if (isinstance(joint, list) and len(joint) == 2
                and " 0 hand-offs" in str(joint[1])
                and "median" in str(joint[1])):
            fails.append(f"joints[{i}] claims a median with 0 hand-offs — "
                         "a joint that has not fired must not pulse")
    for i, plan in enumerate(obj.get("schedules") or []):
        left, of = plan.get("left"), plan.get("of")
        if not (isinstance(left, (int, float)) and isinstance(of, (int, float))
                and 0 <= left <= of):
            fails.append(f"schedules[{i}] is not bounded (left/of) — "
                         "unbounded standing authority is refused (CR-006)")
    for i, env in enumerate(obj.get("envelopes") or []):
        if isinstance(env, dict):
            if env.get("st") not in ("open", "gated", "not-viable"):
                fails.append(f"envelopes[{i}].st {env.get('st')!r} not one of "
                             "open|gated|not-viable (CR-019)")
            if not str(env.get("basis") or "").strip():
                fails.append(f"envelopes[{i}] without basis — an envelope "
                             "that cannot say why invites displayed "
                             "permission (CR-019)")
    return fails


def main() -> int:
    target = STATE
    if len(sys.argv) > 1:
        target = FIXTURE if sys.argv[1] == "--fixture" else sys.argv[1]
    for p, name in ((LSCHEMA, "l.schema.json"), (target, target)):
        if not os.path.exists(p):
            print(f"FAIL: {name} does not exist"
                  + (" — run scripts/extract_contract.py first"
                     if p == LSCHEMA else ""))
            return 1
    schema = json.load(open(LSCHEMA, encoding="utf-8"))
    try:
        obj = json.load(open(target, encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"FAIL: {target} is not valid JSON: {exc}")
        return 1

    live_keys = sorted(k for k in obj if k != "meta")
    if os.path.abspath(target) != os.path.abspath(FIXTURE) \
            and os.path.exists(FIXTURE):
        # The UI's own semantics: Object.assign(fixture, live) — a partial
        # emit merges over the embedded fixture and unemitted keys stay
        # fixture-fed (marked [SIM] by the page). Validate the same
        # EFFECTIVE object the page renders, and disclose the split.
        fixture = json.load(open(FIXTURE, encoding="utf-8"))
        merged = dict(fixture)
        merged.update(obj)
        obj = merged
        print(f"live keys ({len(live_keys)}): {' '.join(live_keys)}")
        print(f"fixture-fed ([SIM]) keys: "
              f"{len([k for k in fixture if k not in live_keys and k != 'meta'])}")

    fails = []
    sv = schema.get("contract_version")
    mv = (obj.get("meta") or {}).get("contract_version")
    if mv != sv:
        fails.append(f"meta.contract_version {mv!r} != schema {sv!r}")

    chapters = chapter_map()
    for req in schema.get("required", []):
        if req not in obj:
            owner = chapters.get(req, "meta" if req == "meta" else "unmapped")
            fails.append(f"REQUIRED KEY ABSENT: {req} (owning chapter: {owner})")

    present = {k: v for k, v in schema.get("properties", {}).items()
               if k in obj}
    for k, sub in present.items():
        fails += _validate(obj[k], sub, f"L.{k}")

    fails += obligation_checks(obj)     # Session 2b: rules, not just shapes

    if fails:
        print(f"CHECK RED — {len(fails)} failure(s) against {target}")
        for f in fails[:60]:
            print("  FAIL " + f)
        return 1

    # Phase 1 (GAP CLOSURE): the invariant checker is REGENERATED here from
    # IDENTITIES.md (never hand-edited) and runs after the shape checks.
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    gen = subprocess.run([sys.executable,
                          os.path.join(here, "gen_invariants.py")],
                         capture_output=True, text=True)
    if gen.returncode != 0:
        print("CHECK RED — invariant generation failed:\n" + gen.stderr[:500])
        return 1
    inv = subprocess.run([sys.executable,
                          os.path.join(here, "check_invariants.py"), target],
                         capture_output=True, text=True)
    sys.stdout.write(inv.stdout)
    if inv.returncode != 0:
        return 1

    # Phase 1b (CR-049, 2026-10-04): the INTERESTING WITNESS. Every
    # law-bearing identity must be demonstrably capable of failing, proved by
    # a planted fault. Without it the phase above reports "every APPLICABLE
    # identity holds" over identities that did not evaluate — measured 4 of
    # 11 on the live L, carrying law 8, law 10 and CR-006's bound — and a
    # reader takes that for "the laws hold".
    #
    # THE RULING ON CR-049, and what it is NOT. A law being UNEVALUATED stays
    # a WARNING (option A), because Beer et al. (FMSD 2001) establish that
    # vacuity warns rather than failing, and option C would couple this gate
    # to ruling 2 on `universe`, which is blocked. What goes RED here is a law
    # check that is BROKEN or UNWITNESSED — a predicate that can no longer
    # fail, or one with no fault written. Those are defects in the checker,
    # not properties of today's data, and neither waits on a ruling.
    wit = os.path.join(os.path.dirname(here), "verify", "identity_witness.py")
    if os.path.exists(wit):
        w = subprocess.run([sys.executable, wit], capture_output=True,
                           text=True)
        if w.returncode != 0:
            # Print the harness's own words; it names which identity and why.
            sys.stdout.write(w.stdout)
            sys.stdout.write(w.stderr[:400])
            print("CHECK RED — a law-bearing identity is not demonstrably "
                  "capable of failing (CR-049). An unevaluated law is a "
                  "warning; an unwitnessable one is a defect.")
            return 1
        # On success say only the one line that matters, so the gate's output
        # does not grow a second full report.
        for line in w.stdout.splitlines():
            if line.startswith("WITNESSED ") or "WITNESS GREEN" in line:
                print("  " + line.strip())

    # Phase 2 (GAP CLOSURE): the clean adversarial replay is BLOCKING —
    # recorded inputs must replay deterministically. (Mutation cases run
    # as the chaos-suite extension, non-blocking here.)
    rp = os.path.join(os.path.dirname(here), "verify", "replay.py")
    if os.path.exists(rp):
        rep = subprocess.run([sys.executable, rp, "--clean"],
                             capture_output=True, text=True)
        sys.stdout.write(rep.stdout)
        if rep.returncode != 0:
            return 1
    print(f"CHECK GREEN — {target} matches contract {sv} "
          f"({len(schema.get('required', []))} required keys)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
