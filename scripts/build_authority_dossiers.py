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
    # spot_forex — added 2026-09-17 (ledger addendum 290). The 2026-09-01
    # sign-off record refused forex BECAUSE this dossier did not exist:
    # "CURRENCY-PAIR FOREX has no dossier and therefore cannot be signed".
    # Members = the hand file's ruled pairs (addendum 137, ratified PASS
    # with binding conditions) + the crosses admitted by catalogue
    # discovery under delegated admission 229 (both currencies inside the
    # ruled set). The per-pair register row is stated where it exists and
    # stated ABSENT where it does not — never implied.
    "spot_forex": {
        "what": "currency pairs, cash spot (bay al-sarf), long-only per "
                "leg, fully funded — spot PRICE strategies only; any "
                "strategy monetising the interest differential (carry / "
                "rollover) fails by construction (addendum 137, USDZAR "
                "clause generalised to every pair)",
        "form": ("bay al-sarf conditions, BINDING in every pair's basis "
                 "(addendum 137): spot form with immediate settlement "
                 "(T+2 customary is the venue's spot convention — IBKR's "
                 "own spot-currencies page, read 2026-09-17: 'Settlement "
                 "typically occurs within two business days'), no "
                 "leverage, no rollover interest, swap-free. VENUE "
                 "CONTRACT REVIEW at IBKR, for the authority to confirm "
                 "before the class is signed: (a) the spot venue is "
                 "IDEALPRO; orders below its minimum size route through "
                 "IBKR's automatic currency conversion at +/-0.03% on the "
                 "rate with no separate commission (IBKR commissions "
                 "page, read 2026-09-17) — a GBP100 probe is a conversion "
                 "trade, not an IDEALPRO print, and its cost measurement "
                 "must say so; (b) a fully funded leg never leaves a "
                 "NEGATIVE currency balance, so no debit interest can "
                 "arise — enforced by the T-R9 net-book gate, which is "
                 "coded (testing/t2_live_gate.net_book_check) and, as of "
                 "2026-09-17, NOT yet called on the live order path — a "
                 "named gap this dossier does not paper over; (c) IBKR "
                 "PAYS credit interest on currency cash balances above "
                 "its threshold — the compliant form requires that "
                 "credit interest be declined in the account settings or "
                 "purified, an OPERATOR act to confirm at sign-off; (d) "
                 "IBKR FX CFDs are a leveraged, cash-settled product and "
                 "are EXCLUDED from this class entirely"),
        "members": lambda u: [e["symbol"] for e in u.get("forex", [])],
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
    ap.add_argument("--only", default=None,
                    help="build one class only (others left untouched)")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    universe = yaml.safe_load(
        (REPO / "config" / "instrument_universe.yaml").read_text(
            encoding="utf-8"))
    # Delegated admissions (addendum 229/231) live in the discovered file
    # and merge UNDER the hand file; the forex dossier must name them too,
    # each carrying the discovery note, so the authority sees the whole
    # class it is asked to sign.
    from adaptive_apex.prospecting import universe_files as _UF
    disc_path = _UF.machine_path(_UF.DISCOVERED, REPO)      # R-CL244-5: under data/
    discovered_notes = {}
    if disc_path.exists():
        disc = yaml.safe_load(disc_path.read_text(encoding="utf-8")) or {}
        hand_fx = {e["symbol"] for e in universe.get("forex", [])}
        for e in disc.get("forex", []) or []:
            if e.get("symbol") and e["symbol"] not in hand_fx:
                universe.setdefault("forex", []).append(e)
                discovered_notes[e["symbol"]] = str(e.get("note", ""))
    register = {}
    for line in REG.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            # The fold prefers an operator RATIFICATION over the screen's
            # own verdict (instrument_screening.ratify, addendum 137);
            # otherwise the first row stands — screens never re-ask.
            if r.get("kind") == "ratification":
                register[r["instrument"]] = r
            else:
                register.setdefault(r["instrument"], r)

    for cls, spec in CLASSES.items():
        if args.only and cls != args.only:
            continue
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
            if reg_row:
                basis = reg_row.get("basis", "screening basis on the "
                                              "register under its class rule")
                basis = f"{reg_row.get('verdict', '?')} — {str(basis)[:160]}"
            elif sym in discovered_notes:
                basis = ("NO per-pair register row — admitted by "
                         f"{discovered_notes[sym][:120]}")
            else:
                basis = ("NO per-pair register row — class rule only "
                         "(hand file); a per-pair row is owed before "
                         "this pair's first order")
            lines.append(f"- `{sym}` — {basis}")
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
