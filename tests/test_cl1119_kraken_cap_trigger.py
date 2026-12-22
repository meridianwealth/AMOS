"""R-CL1119-1 (F268 / CL-1119), four-step note research/R-CL1119-1-kraken-cap.md:
Kraken's defensive cap `MAX_QUANTITY_BTC = 0.001` refuses no order the ruled
envelope sends, and refuses the GBP 25 pilot exactly when BTC falls below 25,000
(the trigger the recommendation names). Read through the REAL adapter's
`submit_order` up to its cap, with no connection and no network: the cap check
precedes every venue call. The pilot is GBP 25 at the senders' 1:1 a priori."""
from __future__ import annotations

import json
import pathlib

import pytest

from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter

REPO = pathlib.Path(__file__).resolve().parents[1]
PILOT_GBP = 25.0        # envelope v1 (addendum 183), the ruled pilot notional
YEAR_LOW = 43020.0      # the lowest cached BTC-USD close of 2025-12-23..2026-12-22 (note §1)


def _cap_refuses(qty: float) -> bool:
    a = object.__new__(LiveKrakenAdapter)
    try:
        a.submit_order({"symbol": "BTC-USD", "side": "BUY", "quantity": qty,
                        "order_type": "MKT", "validate": True})
    except ValueError as exc:
        return "defensive cap" in str(exc)
    except Exception:          # anything past the cap (no connection): the cap let it by
        return False
    return False


def test_twin_the_ruled_pilot_passes_the_cap_at_the_years_low():
    assert not _cap_refuses(PILOT_GBP / YEAR_LOW)


def test_plant_the_pilot_is_refused_below_25000_the_named_trigger():
    assert _cap_refuses(PILOT_GBP / 24000.0)


def test_twin_the_weekly_probe_passes_the_cap():
    assert not _cap_refuses(10.0 / YEAR_LOW)


def test_ruled_the_refusal_names_its_ruling():
    """R-CL1119-1 RULED (addendum 1886): a refused order says why and who decides."""
    a = object.__new__(LiveKrakenAdapter)
    with pytest.raises(ValueError) as exc:
        a.submit_order({"symbol": "BTC-USD", "side": "BUY", "quantity": PILOT_GBP / 24000.0,
                        "order_type": "MKT", "validate": True})
    assert "R-CL1119-1" in str(exc.value) and "addendum 1886" in str(exc.value)
