"""The screening station — Sharia screening inside the creation loop,
with a register so no instrument is ever asked twice.

**THE RULING THIS IMPLEMENTS (operator, 2026-08-28, ledger addendum
130):** screening is part of the creation-loop pipeline, modular, run
without per-instrument authorization. An instrument the loop wants is
screened here; a PASS proceeds, a FAIL lands in the REJECTED BUCKET with
its equivalent named, and the register is consulted before any screen so
the same instrument is never searched twice.

WHAT THIS IS, AND WHAT IT IS NOT
=================================
This is a SCREEN — AMOS is Sharia-*screened*, never claimed compliant
(G1-CERT gates that word externally). Verdicts here feed the loop's
research-to-trade route under addendum 127; the eligibility registry
remains the deployment-time authority and nothing here writes to it —
a screening PASS is the loop's basis for nomination, not a certificate.

THE V1 METHOD — CLASS RULES AND A CERTIFIED WHITELIST, EACH WITH ITS
BASIS (R1)
====================================================================
* **Issuer-certified funds PASS**: funds whose issuer maintains a Sharia
  supervisory board and publishes the certification — the screen defers
  to a named certification rather than re-deriving it.
* **Physically-backed single-metal ETCs PASS**: allocated physical gold/
  silver held 1:1 satisfies the AAOIFI spot-metal standard (Sharia
  Standard No. 57 for gold); no leverage, no futures.
* **Interest-bearing instruments FAIL** (riba): conventional bond and
  treasury funds, money-market funds. Structural — no ratio screen can
  save a portfolio of interest contracts.
* **Futures-structured funds and ETNs FAIL**: the deferred-exchange
  contract form, and an ETN adds unsecured issuer debt besides.
* **Conventional unscreened index funds FAIL AS FUNDS**: their baskets
  hold banks and other excluded businesses; the EXPOSURE may be fine and
  the screened equivalent carries it, so every such fail names one.
* **Individual equities → NEEDS_LOOKTHROUGH** in v1: the AAOIFI-style
  business-activity and financial-ratio screens need fundamentals the
  estate has not fetched; recorded as the open question it is, never
  guessed either way.

THE REGISTER
=============
`data/compliance/screening_register.jsonl`, append-only. One row per
verdict; `screen()` consults it FIRST and returns the standing verdict
without re-asking — the rejected bucket is exactly the FAIL rows.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import asdict, dataclass
from typing import Optional
from adaptive_apex.governance.locked_append import open_append

VERDICTS = ("PASS", "FAIL", "NEEDS_LOOKTHROUGH")

#: Issuer-certified funds: (basis, certification source). R1 — primary
#: sources are the issuers' own published Sharia-board certifications.
CERTIFIED = {
    "SPUS": ("SP Funds S&P 500 Sharia Industry Exclusions ETF",
             "issuer Sharia board (Raqaba); S&P Shariah methodology"),
    "SPSK": ("SP Funds Dow Jones Global Sukuk ETF — sukuk, not bonds",
             "issuer Sharia board (Raqaba); DJ Sukuk index methodology"),
    "SPRE": ("SP Funds S&P Global REIT Sharia ETF",
             "issuer Sharia board (Raqaba); S&P Global REIT Shariah"),
    "ISDW": ("iShares MSCI World Islamic UCITS ETF",
             "MSCI Islamic Index Series methodology; fund's own "
             "Sharia certification"),
    "ISDU": ("iShares MSCI USA Islamic UCITS ETF",
             "MSCI Islamic Index Series methodology"),
    # R-CL850-1, RULED A by Hussain 2026-11-19 ("A for 850"; amos-assistant
    # ledger note under addendum 1329): ISUS is the SAME fund as ISDU -
    # iShares MSCI USA Islamic UCITS ETF, ISIN IE00B296QM64 (IBKR conid
    # 59731455, GBX line) - and was listed below as a structural FAIL on the
    # premise of a different fund. A SCREEN verdict, never a certificate: the
    # eligibility registry (CONDITIONAL, DR02) is unchanged and governs.
    "ISUS": ("iShares MSCI USA Islamic UCITS ETF (GBX line of ISDU's fund, "
             "ISIN IE00B296QM64)",
             "MSCI Islamic Index Series methodology; the fund's KIID names "
             "an appointed Shari'ah Panel"),
    "ISDE": ("iShares MSCI EM Islamic UCITS ETF",
             "MSCI Islamic Index Series methodology"),
    "HLAL": ("Wahed FTSE USA Shariah ETF",
             "FTSE Shariah methodology; Wahed's Sharia board"),
    "UMMA": ("Wahed Dow Jones Islamic World ETF",
             "DJ Islamic Market methodology; Wahed's Sharia board"),
    "SGLN": ("iShares Physical Gold ETC — allocated physical",
             "AAOIFI Sharia Standard No. 57 (gold): 1:1 allocated "
             "physical backing, no leverage"),
    "PHAU": ("WisdomTree Physical Gold — allocated physical",
             "AAOIFI Sharia Standard No. 57: allocated physical backing"),
}

#: Structural fails: instrument -> (reason, screened equivalent or None).
STRUCTURAL_FAILS = {
    "IEF": ("conventional US Treasury fund — a portfolio of interest "
            "contracts (riba); structural, no ratio screen applies",
            "SPSK"),
    "TLT": ("conventional US Treasury fund (riba)", "SPSK"),
    "AGG": ("conventional aggregate bond fund (riba)", "SPSK"),
    "BND": ("conventional aggregate bond fund (riba)", "SPSK"),
    "GSG": ("commodity FUTURES index fund — the deferred-exchange "
            "contract form fails; the commodity exposure itself is "
            "screenable in allocated-physical form", "SGLN"),
    "USO": ("oil futures fund — contract form", None),
    "DBC": ("commodity futures fund — contract form", "SGLN"),
    "SPY": ("conventional unscreened S&P 500 fund — the basket holds "
            "banks and other excluded businesses; the EXPOSURE passes "
            "via a screened equivalent", "SPUS"),
    "IVV": ("conventional unscreened S&P 500 fund", "SPUS"),
    "VOO": ("conventional unscreened S&P 500 fund", "SPUS"),
    "EFA": ("conventional unscreened developed-market fund", "ISDW"),
    "VNQ": ("conventional REIT fund — unscreened basket (REIT exposure "
            "itself is screenable; debt screens decide per fund)",
            "SPRE"),
    "QQQ": ("conventional unscreened Nasdaq-100 fund", "HLAL"),
    # (R-CL850-1, 2026-11-19: the ISUS entry that stood here - "conventional
    # unscreened S&P 500 UCITS fund", equivalent SPUS - described a different
    # fund. It is removed; ISUS is in CERTIFIED beside ISDU. The register row
    # it wrote on 2026-08-28 stays, superseded by a ratification.)
}


class ScreeningMisuse(Exception):
    """The screen was asked to write something it must not."""


@dataclass(frozen=True)
class ScreeningVerdict:
    instrument: str
    verdict: str
    basis: str
    screened_on: str
    equivalent: Optional[str] = None

    def __post_init__(self):
        if self.verdict not in VERDICTS:
            raise ScreeningMisuse(
                f"verdict {self.verdict!r} is not in {VERDICTS}")
        if not (self.basis or "").strip():
            raise ScreeningMisuse(
                "a verdict without a basis is a ruling nobody can audit "
                "(R1)")


def fold(rows) -> dict:
    """THE one rule for an instrument's standing verdict (F03 / CL-846).

    First SCREEN verdict stands; a RATIFICATION row supersedes it, and the
    LATEST ratification supersedes an earlier one.

    Two kinds, two rules, both append-only: an ordinary screen is never
    re-asked (the first answer stands), while a `kind: "ratification"`
    row is an OPERATOR RULING — a different event, recorded by `ratify`,
    which overrides the screen's verdict without erasing it (the screen
    row stays in the file; the fold prefers the ratification). A later
    ruling on the same instrument is the operator correcting his own
    earlier one (a quarantine, then its lifting), so the later one stands,
    as a dated note corrects the text above it (CLAUDE.md S6).

    *Dated note, 2026-11-19 (F03 / CL-846, session A2):* until today this
    module kept the FIRST ratification (`ratified.setdefault`) while
    `research/screening_stage.read_register` and
    `scripts/build_authority_dossiers.py` kept the LATEST, each with its own
    copy of the loop. No instrument carried two ratifications, so they
    agreed; the first second ratification would have split the intake from
    `passed()`/`rejected()`. Every reader now calls this function. Keys are
    upper-cased, as `screen()` and `ratify()` write them."""
    out, ratified = {}, {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        key = str(row.get("instrument") or "").strip().upper()
        if not key:
            continue
        if row.get("kind") == "ratification":
            ratified[key] = row                     # latest ruling stands
        else:
            out.setdefault(key, row)                # first screen stands
    out.update(ratified)
    return out


def standing(path) -> dict:
    """Every instrument's standing verdict, READ-ONLY (never appends).

    Read through `governance/jsonl_rows.rows`, the estate's one row reader:
    a hard stop's NUL tail is named and skipped, and a genuinely unparsable
    line RAISES rather than being skipped — a dropped FAIL row would let the
    instrument fall through to its universe string, which is failing open on
    a Sharia record."""
    p = pathlib.Path(path)
    if not p.exists():
        return {}
    from adaptive_apex.governance import jsonl_rows
    return fold(jsonl_rows.rows(str(p)))


def _read(path) -> dict:
    """The register's standing verdicts — `standing()`, kept under its old
    name for this module's own callers."""
    return standing(path)


def ratify(path, instrument: str, *, verdict: str, basis: str,
           ratified_on: str) -> ScreeningVerdict:
    """Record an operator ratification over an instrument's standing
    verdict. Appends — the original screen row stays diagnosable."""
    inst = (instrument or "").strip().upper()
    if verdict not in VERDICTS:
        raise ScreeningMisuse(f"verdict {verdict!r} is not in {VERDICTS}")
    if not (basis or "").strip():
        raise ScreeningMisuse(
            "a ratification without a basis is a ruling nobody can cite; "
            "name the operator's ruling and its date (R1)")
    v = ScreeningVerdict(instrument=inst, verdict=verdict, basis=basis,
                         screened_on=ratified_on)
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        row = asdict(v)
        row["kind"] = "ratification"
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return v


def screen(path, instrument: str, *, screened_on: str) -> ScreeningVerdict:
    """One instrument's verdict — from the register if it already exists
    (the same instrument is never searched twice), else classified,
    appended, returned."""
    inst = (instrument or "").strip().upper()
    if not inst:
        raise ScreeningMisuse("an unnamed instrument cannot be screened")
    standing = _read(path).get(inst)
    if standing:
        return ScreeningVerdict(
            instrument=inst, verdict=standing["verdict"],
            basis=standing["basis"], screened_on=standing["screened_on"],
            equivalent=standing.get("equivalent"))

    if inst in CERTIFIED:
        name, cert = CERTIFIED[inst]
        v = ScreeningVerdict(instrument=inst, verdict="PASS",
                             basis=f"{name}; certification: {cert}",
                             screened_on=screened_on)
    elif inst in STRUCTURAL_FAILS:
        reason, equiv = STRUCTURAL_FAILS[inst]
        v = ScreeningVerdict(instrument=inst, verdict="FAIL",
                             basis=reason, screened_on=screened_on,
                             equivalent=equiv)
    else:
        v = ScreeningVerdict(
            instrument=inst, verdict="NEEDS_LOOKTHROUGH",
            basis=("no class rule and no certification on record; the "
                   "AAOIFI-style business and financial-ratio screens "
                   "need fundamentals the estate has not fetched — "
                   "recorded as open, decided by neither default"),
            screened_on=screened_on)
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(asdict(v), ensure_ascii=False) + "\n")
    return v


def rejected(path) -> tuple:
    """The rejected bucket: every FAIL on the register, first verdicts."""
    return tuple(sorted(
        (row["instrument"], row["basis"], row.get("equivalent"))
        for row in _read(path).values() if row["verdict"] == "FAIL"))


def passed(path) -> tuple:
    return tuple(sorted(
        row["instrument"] for row in _read(path).values()
        if row["verdict"] == "PASS"))
