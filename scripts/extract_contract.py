#!/usr/bin/env python3
"""extract_contract.py — regenerate the contract from the oracle (Session 2).

Per scripts/extract_contract.spec.md:
  0. Parse <script id="apex-spec"> first — it owns contract_version; the
     L-derived schema must agree with it.
  1. Locate the base `const L={...}` object and the render_pages()
     Object.assign block; evaluate them in node with a stubbed DOM —
     values are never re-typed by hand.
  2. Emit contract/fixtures/L.golden.json (evaluated L + meta.contract_version).
  3. Derive contract/l.schema.json by example from the fixture.
  4. Emit contract/inputs.schema.json per the apex-contract skill's input record.
  5. Idempotent: two runs yield byte-identical output. Prints the key census
     and FAILS LOUDLY if it is not the spec's key count.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, "ui", "apex_v107.html")
FIXTURE = os.path.join(ROOT, "contract", "fixtures", "L.golden.json")
LSCHEMA = os.path.join(ROOT, "contract", "l.schema.json")
INPUTS = os.path.join(ROOT, "contract", "inputs.schema.json")
SKILL = os.path.join(ROOT, ".claude", "skills", "apex-contract", "SKILL.md")

EXPECTED_KEYS = 61   # 1.11.0: +inputs (CR-030), +vault (CR-029), signed 2026-09-18
                     # 1.10.0: +receipts (CR-027), strategies now in base L (CR-026)
#: CR-028 (signed 2026-09-18): the tester's stage enum. The extractor derives by
#: example, and an enum cannot be derived from one row - it is DECLARED here.
ST_ENUM = ['T1 paper', 'HOLDING_AT_T1', 'HOLDING', 'DEMOTED', 'READY_AWAITING_LIVE_FLAG',
           'LIVE_ORDER_SUBMITTED', 'PROMOTED', 'REFUSED']


def _node() -> str:
    node = shutil.which("node")
    if node:
        return node
    cand = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs",
                        "nodejs", "node.exe")
    if os.path.exists(cand):
        return cand
    sys.exit("FAIL: node not found on PATH (needed to evaluate the oracle's L)")


def evaluate_l(html: str) -> dict:
    """Evaluate the oracle's inline scripts (base L, render_pages, and every
    later `L.<key>=` assignment) in node's vm with a forgiving DOM sandbox
    (scripts/_eval_l.js), then read back JSON.stringify(L). Values are never
    re-typed by hand; the whole file runs, so keys assigned outside
    render_pages (strategies, positions, universe, drift, ...) are captured."""
    spec = json.loads(re.search(
        r'<script type="application/json" id="apex-spec">(.*?)</script>',
        html, re.S).group(1))
    scripts = re.findall(r"<script(?![^>]*application/json)[^>]*>(.*?)</script>",
                         html, re.S)
    joined = "\n;\n".join(scripts)
    tmp = os.path.join(ROOT, "scripts", "_oracle_scripts.tmp.js")
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(joined)
    try:
        out = subprocess.run(
            [_node(), os.path.join(ROOT, "scripts", "_eval_l.js"), tmp],
            capture_output=True, text=True, encoding="utf-8")
    finally:
        os.unlink(tmp)
    if out.returncode != 0:
        sys.exit(f"FAIL: node evaluation of L errored:\n{out.stderr[:3000]}")
    return spec, json.loads(out.stdout)


def _merge(a, b):
    """Merge two derived schemas: union of types; object properties are the
    union (merged recursively) with required = the intersection; array items
    merge across elements. Derivation stays by-example (spec step 3) but over
    EVERY element, so nullable and optional fields in the oracle's own
    fixture do not produce a schema the fixture itself fails."""
    if a is None:
        return b
    if b is None:
        return a
    types = sorted(set((a.get("type") if isinstance(a.get("type"), list)
                        else [a.get("type")]) +
                       (b.get("type") if isinstance(b.get("type"), list)
                        else [b.get("type")])))
    out = {"type": types if len(types) > 1 else types[0]}
    if "object" in types:
        pa, pb = a.get("properties", {}), b.get("properties", {})
        props = {}
        for k in list(pa) + [k for k in pb if k not in pa]:
            props[k] = _merge(pa.get(k), pb.get(k))
        if props:
            out["properties"] = props
        ra = set(a.get("required", pa.keys()))
        rb = set(b.get("required", pb.keys()))
        req = [k for k in props if k in (ra & rb)] if (pa or pb) else []
        if req:
            out["required"] = req
        out["additionalProperties"] = bool(
            a.get("additionalProperties", False)
            or b.get("additionalProperties", False))
    if "array" in types:
        items = _merge(a.get("items"), b.get("items"))
        if items:
            out["items"] = items
    return out


def schema_of(value, at_root=False):
    if isinstance(value, bool):
        return {"type": "boolean"}
    if isinstance(value, (int, float)):
        return {"type": "number"}
    if isinstance(value, str):
        return {"type": "string"}
    if value is None:
        return {"type": "null"}
    if isinstance(value, list):
        if not value:
            return {"type": "array"}
        items = None
        for v in value:
            items = _merge(items, schema_of(v))
        return {"type": "array", "items": items}
    if isinstance(value, dict):
        return {
            "type": "object",
            "properties": {k: schema_of(v) for k, v in value.items()},
            "required": list(value.keys()),
            "additionalProperties": bool(at_root),
        }
    sys.exit(f"FAIL: unmappable value type {type(value)!r}")


def _dump(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False)
        fh.write("\n")


def inputs_schema(version: str) -> dict:
    """Per the skill's input record. The object enum is parsed from
    SKILL.md so the skill stays the one source."""
    text = open(SKILL, encoding="utf-8").read()
    m = re.search(r"`object` enum now includes:(.*?)(?:\n[A-Z`]|\nBridge)",
                  text, re.S)
    if not m:
        sys.exit("FAIL: could not parse the object enum from SKILL.md")
    objects = [t.strip() for t in
               re.split(r"[·\n]", m.group(1).replace("·", "·"))
               if t.strip() and not t.strip().startswith("{")]
    objects = [o.rstrip(".") for o in objects if len(o) < 40]
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "APEX input record",
        "contract_version": version,
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "requester": {"type": "string"},
            "purpose": {"type": "string"},
            "object": {"type": "string", "enum": sorted(set(objects))},
            "payload": {"type": "string"},
            "ts": {"type": "string"},
            "rev": {"type": "boolean"},
            "sim": {"type": "boolean"},
        },
        "required": ["id", "requester", "purpose", "object", "payload",
                     "ts", "rev", "sim"],
        "additionalProperties": False,
    }


def main() -> None:
    html = open(UI, encoding="utf-8").read()
    spec, L = evaluate_l(html)
    version = spec["contract_version"]

    keys = sorted(L.keys())
    print(f"key census ({len(keys)}):")
    for i in range(0, len(keys), 8):
        print("  " + " ".join(keys[i:i + 8]))
    if len(keys) != EXPECTED_KEYS:
        sys.exit(f"FAIL: census is {len(keys)} keys, expected "
                 f"{EXPECTED_KEYS} — the oracle and this extractor disagree")
    if spec.get("l_keys") not in (None, len(keys)):
        sys.exit(f"FAIL: apex-spec says l_keys={spec['l_keys']} but the "
                 f"evaluated L carries {len(keys)}")

    fixture = dict(L)
    fixture["meta"] = {"contract_version": version}
    _dump(FIXTURE, fixture)

    schema = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "APEX L contract",
        "contract_version": version,
        "type": "object",
        "properties": {k: schema_of(v) for k, v in L.items()},
        "required": sorted(L.keys()),
        "additionalProperties": True,
    }
    schema["properties"]["meta"] = {
        "type": "object",
        "properties": {"contract_version": {"type": "string"}},
        "required": ["contract_version"],
        "additionalProperties": True,
    }
    schema["required"] = sorted(schema["required"] + ["meta"])
    try:
        schema["properties"]["strategies"]["items"]["properties"]["st"]["enum"] = ST_ENUM   # CR-028
    except (KeyError, TypeError):
        sys.exit("FAIL: strategies[].st not derivable - CR-028 enum has nowhere to attach")
    _dump(LSCHEMA, schema)

    _dump(INPUTS, inputs_schema(version))
    print(f"contract_version {version} · fixture + l.schema + inputs.schema "
          "written")


if __name__ == "__main__":
    main()
