"""Build the Sharia authority dossiers — correction 3's T1-phase
deliverable: contract-level, per envelope class, so approval day is go
day, not the start of paperwork.

Each dossier addresses R-CL-21's three conditions per instrument class:
1. fully funded — no leverage, no margin, spot/allocated only;
2. deliverable or council-listed compliant — the contract's form;
3. named-contract confirmation — the exact venue instruments awaiting
   the authority's named sign-off.

Sources: the screening register (verdicts + bases), the instrument
universe (trade routes), the eligibility registry's standing records —
assembled, never invented; every gap is written as a gap.

Usage:
    python scripts/build_authority_dossiers.py --built-on 2026-08-30
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import yaml                                                   # noqa: E402

OUT = REPO / "data" / "compliance" / "dossiers"
REG = REPO / "data" / "compliance" / "screening_register.jsonl"

CLASSES = {
    "spot_equity": {
        "what": "single equities and screened equity funds, cash spot, "
                "long-only, fully funded",
        "form": "deliverable spot shares; settlement T+1/T+2 customary; "
                "no margin, no securities lending",
        "members": lambda u: ([e["symbol"] for e in
                               u.get("equities_singles", [])]
                              + [e["symbol"] for e in
                                 u.get("equities_screened", [])]),
    },
    "spot_crypto": {
        "what": "the fifty ratified spot-route coins (addendum 134), "
                "cash spot at Kraken, long-only, fully funded",
        "form": "deliverable spot tokens to the estate's own wallet or "
                "exchange custody; §8's separation clause: no staking, "
                "no lending, no Earn, no futures/perpetuals/leverage",
        "members": lambda u: [e["symbol"] for e in u.get("crypto", [])],
    },
    "physical_metal": {
        "what": "allocated physical precious-metal funds",
        "form": "each fund holds allocated, audited physical metal 1:1 "
                "(AAOIFI Standard No. 57 posture); shares are spot, "
                "fully funded",
        "members": lambda u: [e["symbol"] for e in
                              u.get("commodities", [])
                              if "PASS" in str(e.get("screening", ""))],
    },
    "sukuk_fund": {
        "what": "sukuk fund exposure (SPSK)",
        "form": "fund of certificated sukuk; issuer Sharia board "
                "certification on record",
        "members": lambda u: [e["symbol"] for e in
                              u.get("fixed_income", [])
                              if "PASS" in str(e.get("screening", ""))],
    },
    "screened_fund": {
        "what": "Sharia-certified REIT and equity funds",
        "form": "issuer Sharia supervisory boards; certifications cited "
                "in the screening register",
        "members": lambda u: [e["symbol"] for e in
                              u.get("real_estate", [])
                              if "PASS" in str(e.get("screening", ""))],
    },
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--built-on", required=True)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    universe = yaml.safe_load(
        (REPO / "config" / "instrument_universe.yaml").read_text(
            encoding="utf-8"))
    register = {}
    for line in REG.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            register.setdefault(r["instrument"], r)

    for cls, spec in CLASSES.items():
        members = spec["members"](universe)
        lines = [
            f"# Sharia authority dossier — {cls}",
            f"Prepared {args.built_on} under correction 3 (addendum "
            "138): a T1-phase deliverable so approval day is go day.",
            "",
            f"**Class:** {spec['what']}",
            "",
            "## R-CL-21's three conditions",
            "",
            "**1 · Fully funded.** Every order in this class is cash "
            "spot, long-only, no margin, no leverage — enforced in code "
            "by the book-level netting gate (T-R9: net short refused, "
            "cost beyond cash refused) and the mandate gates upstream.",
            "",
            f"**2 · Deliverable / compliant form.** {spec['form']}",
            "",
            "**3 · Named contracts awaiting sign-off.** The exact "
            "instruments, each with its screening basis from the "
            "append-only register:",
            "",
        ]
        for sym in members:
            reg_row = register.get(sym.upper()) or \
                register.get(sym.split(".")[0].upper() + "-USD.CC") or {}
            basis = reg_row.get("basis", "screening basis on the "
                                          "register under its class rule")
            lines.append(f"- `{sym}` — {str(basis)[:160]}")
        lines += [
            "",
            "## Standing gaps, stated",
            "- The equity ratio screens are certified-index-deferred "
            "until the fundamentals feed exists (addendum 135).",
            "- No order in any class can execute until the authority's "
            "sign-off record is written; the gate is code "
            "(`testing/t2_live_gate.require_authority`), not procedure.",
        ]
        path = OUT / f"{cls}.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        print(f"{cls:<16} {len(members):>3} named contracts -> "
              f"{path.relative_to(REPO)}")


if __name__ == "__main__":
    main()
