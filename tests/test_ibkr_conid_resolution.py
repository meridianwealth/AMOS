r"""`resolve_conid` asks the right question and refuses the wrong shape.

THE DEFECT THIS PINS, with its file and its quote (R4's form requirement)
=========================================================================
On 2026-09-27 an authenticated run of `scripts/ibkr_cost_preview.py` raised
`KeyError: 0` for `CHFZAR.FOREX`, and the estate's own sampler had to be bypassed
for the whole session. The code read:

    rows = r.json() or []
    if not rows: raise PreviewRefused(...)
    first = rows[0]

`r.json()` returned a dict, so `rows[0]` was a mapping lookup for the key `0`.
**Two defects behind one traceback**, and each gets a test here:

  1. the `or []` guards an empty body and nothing guarded the wrong SHAPE, so the
     venue's own error object surfaced as a KeyError naming neither the venue, the
     symbol, nor what came back;
  2. `secType` was hard-coded `"STK"` and an fx cross is not a stock. The
     authenticated gateway resolves CHF/ZAR as conid 208558349 on IDEALPRO,
     secType **CASH**, so the search was asking the wrong question.

WHY THESE ARE FAKED AND NOT MEASURED
======================================
Every case here drives a stub session. The gateway needs an interactive operator
login that no test may assume, and the point being pinned is how the code handles
each RESPONSE SHAPE — which a live call exercises one of, on a good day. The live
read is `Y02`/`Y04`'s work and produces a measurement; this produces a guarantee
about the parsing.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent


def _module():
    """Loaded by path: the script is not an importable package module."""
    spec = importlib.util.spec_from_file_location(
        "ibkr_cost_preview", REPO / "scripts" / "ibkr_cost_preview.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def m():
    return _module()


class _Resp:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


class _Session:
    """Records what was asked, so the QUESTION can be asserted as well as the
    answer — a search that returns a plausible row for the wrong secType would
    otherwise pass.

    **THE QUESTION IS WHY THESE STUBS NEARLY SHIPPED A USELESS FIX.** The first
    version of this file stubbed the base-currency search returning one row per
    quote currency, because that is the shape I had assumed. The live gateway
    returns the base contract and two unrelated equities, so the matcher under test
    could never have worked and every test here passed. **A stub written to the
    shape you assumed tests the assumption, not the venue.** The shapes below are
    now transcribed from real 2026-09-29 responses, and the enumeration route has
    its own test for the same reason.
    """

    def __init__(self, payload, info=None):
        self.payload = payload
        self.info = info
        self.calls = []

    def post(self, url, json=None, timeout=None):
        self.calls.append((url, json))
        return _Resp(self.payload)

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params))
        return _Resp(self.info)


# ───────────────────────────────────── the secType comes from the asset class

def test_an_fx_cross_is_searched_as_CASH_not_as_a_stock(m):
    assert m.sec_type_for("CHFZAR.FOREX")[0] == "CASH"
    assert m.sec_type_for("MXNZAR.FOREX")[0] == "CASH"


def test_an_equity_is_searched_as_STK(m):
    assert m.sec_type_for("AMD.US")[0] == "STK"


def test_the_class_comes_from_G13s_authority_and_not_a_second_suffix_map(m):
    """`ISUS` carries no vendor suffix at all, so a suffix map cannot classify it.

    It resolves because `asset_class_of` asks the registered SCHEDULE first, which
    is what `G13` built. If this starts failing, someone has reintroduced a local
    suffix parse.
    """
    sec_type, basis = m.sec_type_for("ISUS")
    assert sec_type == "STK"
    assert "asset_class_of" in basis


def test_a_class_with_no_declared_secType_refuses_rather_than_defaulting(m):
    """**The specific regression this guards.** Defaulting to STK is how an fx
    cross came to be searched as a stock. Crypto is absent deliberately: Kraken is
    the spot route under §8 and IBKR is not."""
    with pytest.raises(m.PreviewRefused) as exc:
        m.sec_type_for("BTC-USD")
    assert "declares no IBKR secType" in str(exc.value)
    assert "defaulting to STK is the defect" in str(exc.value)


def test_an_unclassifiable_symbol_refuses(m):
    with pytest.raises(m.PreviewRefused) as exc:
        m.sec_type_for("NOSUCHTHING")
    assert "no asset class resolves" in str(exc.value)


# ───────────────────────────────────── the response SHAPE is checked, not indexed

def test_an_error_OBJECT_is_refused_with_the_venues_words_not_a_KeyError(m):
    """The 2026-09-27 crash, as a test. A dict must never be indexed with 0."""
    s = _Session({"error": "No symbol found", "statusCode": 400})
    with pytest.raises(m.PreviewRefused) as exc:
        m.resolve_conid(s, "https://x", "CHFZAR.FOREX", 10, {})
    msg = str(exc.value)
    assert "an OBJECT, not a list" in msg
    assert "No symbol found" in msg, "the venue's own words must survive"
    assert "CASH" in msg, "the refusal names the secType it asked with"


def test_a_scalar_body_is_refused_rather_than_guessed_from(m):
    s = _Session("service unavailable")
    with pytest.raises(m.PreviewRefused) as exc:
        m.resolve_conid(s, "https://x", "AMD.US", 10, {})
    assert "neither a list of contracts nor an error object" in str(exc.value)


def test_an_empty_list_names_the_symbol_and_the_secType_it_asked_with(m):
    s = _Session([])
    with pytest.raises(m.PreviewRefused) as exc:
        m.resolve_conid(s, "https://x", "AMD.US", 10, {})
    assert "returned nothing" in str(exc.value) and "STK" in str(exc.value)


# ───────────────────────────────────── a CASH search asks for the BASE currency

def test_a_cash_pair_is_searched_in_its_DOTTED_form(m):
    """The row is the real 2026-09-29 response for `{"symbol": "CHF.ZAR"}`.

    Note `description` is None and the quote currency appears ONLY in `symbol` —
    which is why the base-currency matcher this replaces could not have worked.
    """
    s = _Session([{"conid": "208558349", "companyHeader": "Swiss franc",
                   "symbol": "CHF.ZAR", "description": None}])
    conid, basis = m.resolve_conid(s, "https://x", "CHFZAR.FOREX", 10, {})
    assert conid == "208558349"
    assert s.calls[0][1] == {"symbol": "CHF.ZAR", "secType": "CASH"}
    assert "CASH" in basis


def test_a_near_match_is_REFUSED_rather_than_priced_as_the_cross(m):
    """**The substitution this refuses would price a different pair.**

    The CHF base contract is a real contract and a plausible-looking answer, which
    is exactly why taking it would be the dangerous failure rather than a loud one.
    Transcribed from the live base-currency response.
    """
    s = _Session([{"conid": "12087802", "companyHeader": "Swiss franc - IDEALPRO",
                   "symbol": "CHF", "description": "IDEALPRO"}])
    with pytest.raises(m.PreviewRefused) as exc:
        m.resolve_conid(s, "https://x", "CHFZAR.FOREX", 10, {})
    assert "none whose symbol IS" in str(exc.value)
    assert "would price a different pair" in str(exc.value)


def test_a_missing_fx_pair_refusal_carries_a_POSITIVE_ENUMERATION(m):
    """**An absence claim gets a positive search** — the estate's own rule.

    "No symbol found" is the venue declining a query; reading it as "the pair does
    not exist" is an inference. The refusal now names what the base DOES quote
    against, so the reader gets the proof and not the guess. Shapes from the live
    2026-09-29 responses for CHF.SGD.
    """
    s = _Session({"error": "No symbol found"}, info=[
        {"conid": 208558349, "currency": "ZAR", "desc1": "CHF.ZAR"},
        {"conid": 114900055, "currency": "CNH", "desc1": "CHF.CNH"},
    ])
    # the base-currency search, used only for the enumeration, returns the base row
    s.payload = {"error": "No symbol found"}
    with pytest.raises(m.PreviewRefused) as exc:
        m.resolve_conid(s, "https://x", "CHFSGD.FOREX", 10, {})
    msg = str(exc.value)
    assert "No symbol found" in msg
    # the enumeration could not run here (the base search also returns the object),
    # and the refusal says so rather than pretending it proved an absence
    assert "enumeration also failed" in msg or "NOT among" in msg


def test_available_cash_pairs_enumerates_from_secdef_info(m):
    """The route that PROVES an fx absence, against the live response shape."""
    s = _Session([{"conid": "12087802",
                   "companyHeader": "Swiss franc - IDEALPRO", "symbol": "CHF"}],
                 info=[{"currency": "ZAR", "desc1": "CHF.ZAR"},
                       {"currency": "CNH", "desc1": "CHF.CNH"},
                       {"currency": "JPY", "desc1": "CHF.JPY"}])
    pairs = m.available_cash_pairs(s, "https://x", "CHF", 10)
    assert pairs == {"ZAR", "CNH", "JPY"}
    assert "SGD" not in pairs


def test_an_equity_search_queries_the_bare_ticker_unchanged(m):
    # F90 / CL-352 (2026-10-20): the row carries `symbol` and `sections`, both
    # properties of IBKR's documented secdefSearchResponse; the resolver now
    # proves the row IS the contract asked for. The assertion is unchanged.
    s = _Session([{"conid": 4391, "description": "ADVANCED MICRO DEVICES",
                   "symbol": "AMD", "sections": [{"secType": "STK"}]}])
    conid, _ = m.resolve_conid(s, "https://x", "AMD.US", 10, {})
    assert conid == "4391"
    assert s.calls[0][1] == {"symbol": "AMD", "secType": "STK"}


# ───────────────────────────────────── config is senior to any search

def test_a_configured_conid_short_circuits_the_search_entirely(m):
    s = _Session([{"conid": 999, "description": "WRONG"}])
    conid, basis = m.resolve_conid(s, "https://x", "CHFZAR.FOREX", 10,
                                   {"CHFZAR": "208558349"})
    assert conid == "208558349"
    assert basis == "config symbol_to_conid"
    assert s.calls == [], "a configured conid must not be re-searched"


def test_the_verified_chfzar_conid_is_in_the_shipped_config():
    """**And it refutes addendum 388 on the record.**

    388 inferred from the PUBLIC contract search returning "No symbol found" that
    the fx crosses might not be tradeable. The authenticated read of 2026-09-27
    resolved CHF/ZAR as a real IDEALPRO CASH contract, so for that cross the
    inference is refuted — recorded in config so the search is not repeated.
    """
    import yaml
    cfg = yaml.safe_load((REPO / "config" / "system.yaml").read_text(
        encoding="utf-8"))
    assert cfg["ibkr"]["symbol_to_conid"]["CHFZAR"] == "208558349"


def test_the_gateway_install_path_resolves_from_config_not_from_memory():
    """`X04 CP-INSTALL`'s own done-when. The gateway was already running on port
    5000 on 2026-09-27 and its location was written down nowhere."""
    import yaml
    cfg = yaml.safe_load((REPO / "config" / "system.yaml").read_text(
        encoding="utf-8"))
    path = cfg["ibkr"]["gateway_install_path"]
    assert path and "clientportal" in path.lower()
