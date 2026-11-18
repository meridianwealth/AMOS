"""Regenerate CLAUDE_CODE_HEALTH_CHECKER_BUILD.md from the health checker spec's build_order.

The MD is DERIVED, never hand-edited: steps render verbatim from the YAML list and the
header carries sha256 over the canonical JSON of that list, so any divergence between the
two orderings (the v21->v23 skew class) is detectable by re-running this script and
comparing the hash. Landed 2026-09-08 with the v8 fold-in (its 4.10 act); re-pointed at the
v9 master 2026-09-09 with the v9 fold-in landing act (the SPEC constant is the version pin —
a bump is a deliberate governance act, same rule as CLAUDE.md's ARCH-06 pin).

Usage: python tools/gen_health_build_md.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
SPEC = REPO / "amos_health_checker_v10.yaml"
OUT = REPO / "CLAUDE_CODE_HEALTH_CHECKER_BUILD.md"


def main() -> None:
    for _s in (__import__("sys").stdout, __import__("sys").stderr):  # CL-853: UTF-8 before anything prints (stdlib-only tool)
        getattr(_s, "reconfigure", lambda **_k: None)(encoding="utf-8", errors="backslashreplace")
    spec = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
    steps = spec["build_order"]
    digest = hashlib.sha256(
        json.dumps(steps, ensure_ascii=False).encode("utf-8")).hexdigest()

    lines = [
        "# INSTRUCTION — Build the Health Checker v10 (2026-09-11) — regenerated from the spec's build_order",
        "",
        "REGENERATED, NOT HAND-WRITTEN: this file is derived from `amos_health_checker_v10.yaml` -> `build_order`",
        "by `tools/gen_health_build_md.py` (the fold-in's 4.10 act; the standing two-orderings lesson). To verify",
        "or regenerate, re-run that script; the hash below must match sha256 of the canonical JSON of the YAML's",
        "build_order list.",
        "",
        f"build_order sha256: `{digest}`",
        "",
        "Supersedes the v9 build MD (2026-09-09; git-tracked, text in history — no verbatim archive needed).",
        "Steps 1-30 are byte-untouched from v9's order (the v9 fold-in's authority: dated ledger ratifications,",
        "addenda 237-251, with the reconstructed ACS/SAS standards ratified addendum 251); steps 31-35 land the",
        "v10 fold-in (ratified 2026-09-09, sim reproduced before landing: observability states and debt,",
        "detector-change gate, decision quality apart from outcome, migration re-search with bounded residual,",
        "base-rate-capped prediction pipeline, class maturity + traversal + compounding).",
        "",
        "Authoritative input (read before any act): `amos_health_checker_v10.yaml` — ONE consolidated file:",
        "structure, eight checkers, rulings H1-H21 + H27-H45 (with H35a) + H46-H75 + S-R5 (H22-H26 reserved), the",
        "50-component question bank plus the 2026-09-08 additions, the 21 runbooks, simulation provenance, and",
        "build order 1-35.",
        "",
        "Work the way the design was reached: read the source before reasoning; grep for existing machinery and",
        "wire it — no fourth copy; grade every number you introduce or write `unmeasured`; try to break each",
        "checker before trusting it; one act per change; full suite after every file; raw `git status --short`",
        "and `git diff --numstat` per act; never lower a floor to make a result pass.",
        "",
        "Standing: freeze authority is earned and scoped; the checker writes only its own ledger; evidence",
        "parameters are never sweepable; every finding is a work order the agent can act on inside its envelope;",
        "CAPABILITY findings are never freezes; C and I fix classes are diagnostic-only for the Remediation",
        "Controller in perpetuity (H38a).",
        "",
        "## Build order (verbatim from the YAML)",
        "",
    ]
    lines.extend(f"- {step}" for step in steps)
    lines.append("")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"written {OUT.name}; {len(steps)} steps; sha256 {digest}")


if __name__ == "__main__":
    main()
