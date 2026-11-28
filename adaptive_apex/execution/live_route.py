r"""Which instruments have NO live execution route, and why.

`G26 CP-FX-VENUE`, disposition signed by Hussain 2026-10-01: CHFSGD.FOREX and
MXNZAR.FOREX are **RESEARCH-ONLY** — strategies keep running on them and keep
producing paper evidence, and nothing may ever be promoted to live money on them.

WHY A NEW DECLARATION RATHER THAN `GROUP_B_RESEARCH_ONLY`
--------------------------------------------------------
`compliance.crypto_screening.GROUP_B_RESEARCH_ONLY` exists and holds ICP, SUI,
RENDER and DOGE on exactly the shape this needs — but its REASON is ARCH-06 §8's
Sharia determination, pending asset-specific review, and it is keyed on crypto
ASSETS. These two are fx pairs held back by a VENUE FACT. Putting them in that
tuple would make a Sharia construct answer a listing question, and a later reader
could not tell which reason applied to which row. **Same shape, different ground,
separate declaration.**

WHAT WAS MEASURED, AND WHAT IS INFERRED
---------------------------------------
**MEASURED** on the authenticated IBKR gateway, 2026-10-01, by positive
enumeration in BOTH orderings (addendum 471): `MXN.ZAR`, `MXNZAR` and `ZAR.MXN`
all return *"No contracts found"*, as do `CHF.SGD`, `CHFSGD` and `SGD.CHF`. All
four USD legs DO exist — USD.CHF 12087820, USD.ZAR 44984973, USD.MXN 35045199,
USD.SGD 37928772 — and so does CHF.ZAR, conid 208558349.

**INFERRED, and marked as such:** these are minor-to-minor crosses with no direct
interbank market, so every participant synthesises them through USD and no venue
quotes them directly. CHF.ZAR existing supports it — IBKR does not refuse exotic
crosses wholesale. *Why* IBKR does not list them is their decision and is not
observable from here.

WHY SYNTHETIC IS NOT A ROUTE AT THIS ACCOUNT'S SIZE
---------------------------------------------------
Both ARE reachable through two legs, and the legs are cheap: measured 2026-10-01,
MXN.ZAR's synthetic spread is 2.436 bps (USD.MXN 0.959 + USD.ZAR 1.477) and
CHF.SGD's is 0.552 — both TIGHTER than the 6.00 and 11.51 registered against
them. **The spread is not the obstacle; the fee floor is.** A synthetic round trip
is FOUR orders and IBKR's fx commission carries a USD 2.00 per-order minimum, so
USD 8.00 of fixed fee per round trip:

      notional USD     32  ->  2,500 bps
      notional USD  1,000  ->     80 bps
      notional USD 16,000  ->      5 bps

The envelope ceiling is GBP 1,000 across ibkr AND kraken together, so a sane
synthetic trade would need about sixteen times the entire pilot budget in a single
order. That is why retention-as-tradeable was refused and research-only chosen.

DETERMINISM: a frozen declaration and pure lookups. No clock, no network.
"""
from __future__ import annotations

from typing import Optional

#: Instrument -> the reason it has no live execution route. The reason is the
#: point: a bare set would say an instrument is barred without saying on what
#: ground, and a later reader could not tell a venue fact from a ruling.
NO_LIVE_ROUTE = {
    "MXNZAR.FOREX": (
        "no IBKR contract in any ordering (MXN.ZAR / MXNZAR / ZAR.MXN all return "
        "'No contracts found', measured on the authenticated gateway 2026-10-01, "
        "addendum 471). Reachable only as a USD.MXN + USD.ZAR synthetic, which "
        "costs four orders at a USD 2.00 per-order minimum — about USD 16,000 a "
        "trade to be sane, against a GBP 1,000 total pilot ceiling. "
        "RESEARCH-ONLY by Hussain's disposition of 2026-10-01"),
    "CHFSGD.FOREX": (
        "no IBKR contract in any ordering (CHF.SGD / CHFSGD / SGD.CHF all return "
        "'No contracts found', measured on the authenticated gateway 2026-10-01, "
        "addendum 471). Reachable only as a USD.CHF + USD.SGD synthetic, whose "
        "legs measured 0.240 + 0.313 = 0.552 bps — TIGHTER than the 11.51 "
        "registered against it, so the spread is not the obstacle. The fee floor "
        "is: four orders at a USD 2.00 per-order minimum, about USD 16,000 a "
        "trade to be sane against a GBP 1,000 total pilot ceiling. "
        "RESEARCH-ONLY by Hussain's disposition of 2026-10-01"),
}

#: Spelled without the venue suffix too, because callers hold both forms.
_ALIASES = {"MXNZAR": "MXNZAR.FOREX", "CHFSGD": "CHFSGD.FOREX",
            "MXN.ZAR": "MXNZAR.FOREX", "CHF.SGD": "CHFSGD.FOREX"}


def live_route_absent_reason(instrument: str) -> Optional[str]:
    """The reason this instrument cannot be traded live, or `None`.

    **`None` means no RECORDED absence, not a verified presence.** This
    declaration lists what has been measured to be missing; it cannot vouch for
    an instrument nobody enumerated. A caller that needs a positive route must
    establish it, not read a `None` here as one.
    """
    if not instrument:
        return None
    key = str(instrument).strip().upper()
    key = _ALIASES.get(key, key)
    return NO_LIVE_ROUTE.get(key)


def is_research_only(instrument: str) -> bool:
    """True where a live route is recorded ABSENT. Paper is unaffected."""
    return live_route_absent_reason(instrument) is not None
