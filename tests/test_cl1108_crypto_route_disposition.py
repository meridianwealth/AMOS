"""F212 / CL-1108 and CL-1110 — the crypto route disposition (R0, PROVISIONAL) and the
public Kraken schedule's dated status.

CL-1108 (R-CL1108-1, PROVISIONAL, ledger 0766b79b; note research/R-CL1108-ibkr-crypto-route.md,
READY: prereg b6d18d08, gate 4d77e9cf PASS, results 0d530919): the IBKR UK crypto route WAS
costed and compared, and R0 keeps Kraken the only crypto spot route. IBKR UK charges
max(USD 1.75, 0.12-0.18% x N) an order (grade B), which is dearer than Kraken below USD 218.75
an order at 80 bps and below USD 460.53 at the 38 bps AoP rung, while the estate's real crypto
orders are USD 0.94-19.69 (the fills store). The Sharia question on the IBKR custody route
(Paxos / Zero Hash) is NOT put; it is Hussain's (S13) and comes only on a re-raise.

What this pins, which the register row's check did not require (R3): an IBKR schedule for a
screened crypto asset can no longer appear in the default registry silently. If one does, this
test fails, and its message names the re-raise route R0 recorded (an order >= USD 461 a side,
or >= USD 219 before the AoP deposit; the FCA regime on 2027-10-25; a primary IBUK fee read
with a lower minimum), then R1 (his portal read of the custody facts), then the Sharia ask.
Retire this test deliberately, by dated note, when such a re-raise is ruled.

CL-1110 (no ruling, engineering): the ladder's basis said Kraken's PUBLIC schedule is "refuted
for this account". Addendum 360 (2026-09-23) refuted a guessed 26 bps public rung. The public
page read 2026-12-09 (audit V-110) and again 2026-12-18 lists Tier 1 0.40/0.80 and Tier 2
(USD 2.5K+) 0.30/0.60, which are the account's measured rungs. The refutation is now scoped to
its date, and the account response stays the source.
"""
from __future__ import annotations

import dataclasses

from adaptive_apex.compliance import crypto_screening as cs
from adaptive_apex.execution import cost_registry as cr

#: Every crypto base the §8 screen names, both groups (A spot route, its ratified extension, and
#: B research-only): an IBKR schedule for any of them is the route R0 did not take.
_CRYPTO_BASES = frozenset(cs.GROUP_A_SPOT_ROUTE) | frozenset(cs.RATIFIED_EXTENSION_2026_08_30) \
    | frozenset(cs.GROUP_B_RESEARCH_ONLY)

_REASON = ("R-CL1108-1 (R0, PROVISIONAL): Kraken is the only crypto spot route. An IBKR crypto "
           "schedule re-opens CL-1108 and needs its re-raise first: an order >= USD 461 a side "
           "(USD 219 before the AoP deposit), the FCA regime on 2027-10-25, or a primary IBUK fee "
           "read with a lower minimum; then R1 (the IBUK custody facts), then the Sharia question "
           "to Hussain (S13). See research/R-CL1108-ibkr-crypto-route.md section 4.")


def ibkr_crypto_schedules(registry) -> list:
    """(instrument, venue, version) of each registered row that routes a screened crypto asset
    through IBKR; [] under R0."""
    out = []
    for s in registry._rows():
        base = str(s.instrument_id).split("-")[0].split(".")[0].upper()
        if str(s.venue).lower() == "ibkr" and base in _CRYPTO_BASES:
            out.append((s.instrument_id, s.venue, s.version))
    return out


def test_r0_no_ibkr_crypto_schedule_in_the_default_registry():
    """GREEN twin: the registry the estate prices from routes no screened crypto asset to IBKR,
    and crypto is registered on Kraken."""
    reg = cr.build_default_registry()
    assert ibkr_crypto_schedules(reg) == [], _REASON
    kraken = {s.instrument_id for s in reg._rows() if s.venue == "kraken"}
    assert "BTC-USD" in kraken


def test_r0_plant_an_ibkr_btc_schedule_is_caught():
    """RED plant: an IBKR BTC-USD schedule, cloned from a real IBKR row, is found by the reader
    the green twin uses, so the twin cannot pass vacuously."""
    reg = cr.build_default_registry()
    ib = next(s for s in reg.schedules if s.venue == "ibkr")
    reg.register(dataclasses.replace(ib, instrument_id="BTC-USD"))
    assert ibkr_crypto_schedules(reg) == [("BTC-USD", "ibkr", ib.version)]


def test_cl1110_public_schedule_status_is_dated_not_refuted_for_all_time():
    """The ladder's basis no longer tells a reader the public schedule disagrees with the account:
    the refutation carries its date (addendum 360, 2026-09-23), and the agreement read since is
    stated. The account's own TradeVolume response stays the source."""
    basis = cr.KRAKEN_SPOT_RETAIL_LADDER.basis
    assert "refuted for this account by addendum 360." not in basis
    assert "2026-09-23" in basis and "2026-12-18" in basis
    assert "TradeVolume" in basis
