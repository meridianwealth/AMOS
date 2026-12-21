r"""The `G09 CP-FABRIC-COST` finding: 0 of 120 targeted rows are priceable.

Built INSTEAD of `G09`, on R3's clause *"Where a build does not move the verdict,
that is the finding — the gap was misidentified or is larger than the build.
Record it rather than building again on the same reading."*

Addendum 363 step 8's pin is *"a row without a cost block is not passed to
creation"*. Measured against the live estate that drops **120 of 120**, which is
an outage and not a gate. These tests hold the measurement, so the day coverage
becomes non-zero the estate sees it rather than discovering it.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

import pytest

from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.execution.cost_registry import (build_default_registry,
                                                   registering_ruling)
from adaptive_apex.prospecting import cost_coverage as cc

AS_OF = dt.date(2026, 9, 26)
TABLE = (pathlib.Path(__file__).resolve().parents[1]
         / "data" / "prospecting" / "targeting_table.json")


def _targeting_rows():
    if not TABLE.is_file():
        pytest.skip("no targeting table on this machine")
    return json.loads(TABLE.read_text(encoding="utf-8"))["rows"]


# ───────────────────────────────── the finding

def test_the_targeted_and_registered_universes_are_DISJOINT():
    """**THE FINDING THAT STOPPED THE ROW.**

    Not a namespace mismatch — the identities are the same shape
    (`PAXG-USD`/`kraken` against `BTC-USD`/`kraken`). The two sets simply do not
    meet: the registry holds BTC-USD, XRP-USD, ISUS, three fx crosses and four US
    equities; the fabric targets 109 other Kraken pairs and 11 European
    equities.
    """
    rows = _targeting_rows()
    targeted = {(r["instrument"], r["venue"]) for r in rows}
    registered = {(s.instrument_id, s.venue)
                  for s in build_default_registry().schedules}
    # *Dated 2026-10-16 (F12, addendum 772): THE FINDING HAS MOVED, and this is
    # where it shows.* Hussain's option (D) (addendum 767) registered three
    # instruments the fabric also targets — SPY.US, EURUSD.FOREX and
    # XAUUSD.FOREX at ibkr — so the two universes now MEET on exactly those
    # three pairs, by ruling and not by drift. Ten -> thirteen registered. The
    # next test's instruction applies ("update the numbers with the reason; do
    # not delete the test"): the intersection is pinned by name, so a fourth
    # meeting point cannot appear unnoticed.
    # *Dated 2026-11-04 (F128 / CL-504, R-CL504-1):* thirteen -> eighteen. Five
    # creation passes T2 refused for want of a schedule. The meeting set below
    # still reads by name, so this count moving tells nothing about it.
    # *Dated 2026-11-17 (F128 / CL-823, session A4):* eighteen -> fifty. CL-694
    # (d6118f40, R-CL694-1 as ruled) registered the 32 hold-route instruments
    # T2 refused. Measured on the live targeting table the same day: none of
    # the 32 is a targeted row (the meeting set is read by name below and is
    # unchanged), and 0 of 120 targeted rows is priceable. This pin is in the
    # live-state lane, so a worktree's focused set deselects it; that is how
    # d6118f40 landed it red.
    assert len(registered) == 50
    # ~~meet = {SPY.US, EURUSD.FOREX, XAUUSD.FOREX} at ibkr, and
    # `targeted & registered == meet & targeted`~~ *(struck 2026-12-02, F128 /
    # CL-1020, session A4:)* the targeting table is the top 120 in the
    # allocator's focus order ACROSS PATCHES, and the fabric's
    # `forex/global/majors` patch looks at 76 fx pairs every day. On a day the
    # cut admits that patch, registered crosses (CHFSGD, CHFZAR, MXNZAR) are
    # targeted BY DESIGN, and the by-name pin went red on 2026-12-01 and green
    # again on 2026-12-02 with no code change (replayed at 925b4dde:
    # `research/R-CL1020-fx-in-focus-pins.md`). The finding this test holds is
    # the FABRIC'S OWN prospects meeting the registry, so the non-fx side stays
    # pinned by name and the fx side is held as a relation.
    _check_the_meeting_set(_targeting_rows(), build_default_registry())


#: ~~The non-fx pairs registered BY RULING that the fabric also targets
#: (option (D), addendum 767). Named, so a fourth cannot appear unnoticed.~~
#: *(struck 2026-12-21, F128 / CL-1461, session A8:)* a hand copy of the ruled
#: set that named SPY.US alone. R-CL504-1 and R-CL694-1 registered 37 more
#: names the creation hunt wanted, and on 2026-12-18 the fabric targeted seven
#: of them, so the pin went red with no code change and could not say whether
#: a meeting was ruled. The ruled set is now READ from the registry's own one
#: copy, `cost_registry.registering_ruling`. Kept as the option (D) name only,
#: for the GREEN twin below.
NON_FX_MEET_BY_RULING = {("SPY.US", "ibkr")}


def _is_fx(pair) -> bool:
    return str(pair[0]).endswith(".FOREX")


def _check_the_meeting_set(rows, registry):
    """The DISJOINT finding as an invariant of ANY focus cut (CL-1020, CL-1461).

    The fabric's own prospects (crypto and equity) meet the registry only where
    a RULING registered the schedule they meet (`registering_ruling`, CL-1461),
    and every such meeting names its ruling; an fx pair the fx patch brings into
    focus may meet it, and when it does it is an ibkr cross the registry holds,
    never a guess. Returns the meeting set; `_meeting_rulings` says which
    ruling made each non-fx meeting."""
    targeted = {(r["instrument"], r["venue"]) for r in rows}
    registered = {(s.instrument_id, s.venue) for s in registry.schedules}
    meet = targeted & registered
    non_fx = {p for p in meet if not _is_fx(p)}
    rulings = _meeting_rulings(non_fx, registry)
    unruled = sorted(p for p, r in rulings.items() if r is None)
    assert unruled == [], f"fabric prospects meet the registry with no ruling: {unruled}"
    for p in meet - non_fx:
        assert p[1] == "ibkr", p
    return meet


def _meeting_rulings(pairs, registry):
    """(instrument, venue) -> the ruling that registered EVERY schedule the
    registry holds at that pair, or None if any one of them was not ruled."""
    out = {}
    for inst, venue in pairs:
        held = [s for s in registry.schedules
                if s.instrument_id == inst and s.venue == venue]
        named = {registering_ruling(s) for s in held}
        out[(inst, venue)] = (None if (None in named or not held)
                              else " | ".join(sorted(named)))
    return out


def test_zero_of_the_targeted_rows_is_priceable_and_the_line_says_so():
    """When this stops being zero, `G09` becomes buildable. Update the numbers
    with the reason; do not delete the test.

    *Dated 2026-12-02 (F128 / CL-1020):* ~~`t[PRICED] == 0` and `"ZERO" in
    line`~~ held only while the focus cut admitted no fx. The finding is that
    ZERO of the fabric's OWN crypto and equity prospects is priceable; an fx
    cross the registry prices is priced on purpose. Held now as that relation,
    and the line must say ZERO exactly when nothing is costed."""
    _check_zero_of_the_fabric_prospects_is_priceable(
        cc.coverage_for(_targeting_rows(), as_of=AS_OF))


def _check_zero_of_the_fabric_prospects_is_priceable(cov):
    t = cc.tally(cov)
    assert t["targeted"] == len(cov), "every row must come back"
    priced = [c for c in cov if c.status == cc.PRICED]
    assert [c.instrument for c in priced if not c.instrument.endswith(".FOREX")] == []
    assert t[cc.PRICED] == len(priced)
    assert t[cc.ABSENT] + t[cc.PRICED] + t[cc.MEASURED] + t[cc.NEEDS_SHARE_PRICE] \
        == t["targeted"]
    line = cc.report_line(cov)
    if t[cc.PRICED] == 0 and not t[cc.MEASURED]:
        assert "ZERO" in line and "flat constant" in line, line
    else:
        assert "ZERO" not in line, line
        assert f"{t[cc.PRICED]} of {t['targeted']} priceable" in line, line


def test_the_gap_is_reported_by_asset_class_so_it_can_be_ordered():
    """*Dated 2026-12-02 (F128 / CL-1020):* ~~`set(by_class) == {"crypto",
    "equity"}`~~ named the classes of one day's focus cut; a `forex` class
    appears whenever the fx patch is in it. The report must carry EVERY
    unpriced class with its count, and the ordering finding stands."""
    _check_the_gap_by_class(cc.coverage_for(_targeting_rows(), as_of=AS_OF),
                            cc.unpriceable_by_class)


def _check_the_gap_by_class(cov, by_class_fn):
    by_class = by_class_fn(cov)
    gap = [c for c in cov if not c.costed]
    assert set(by_class) == {c.asset_class or "?" for c in gap}, sorted(by_class)
    assert sum(by_class.values()) == len(gap)
    assert by_class.get("crypto", 0) > by_class.get("equity", 0)


def test_the_crypto_flat_constant_is_the_registrys_own_figure_not_an_invention():
    """**Why the flat constant is a SYMPTOM and not an independent defect.**

    `CLASS_COST["crypto"]` is `2 x 80.0 / 1e4` — exactly twice the registry's
    Kraken commission, re-confirmed against the venue on 2026-09-26. The forex
    constant is the wrong one, and that is `G20 CP-FX-JUDGE`.
    """
    import re
    src = (pathlib.Path(__file__).resolve().parents[1]
           / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    m = re.search(r'CLASS_COST = \{"crypto": 2 \* ([\d.]+) / 1e4, '
                  r'"forex": 2 \* ([\d.]+) / 1e4\}', src)
    assert m, "CLASS_COST's shape changed; re-read this claim"
    crypto_per_side, forex_per_side = float(m.group(1)), float(m.group(2))
    btc = next(s for s in build_default_registry().schedules
               if s.instrument_id == "BTC-USD" and s.version == "2")
    assert crypto_per_side == btc.commission_bps == 80.0
    fx = next(s for s in build_default_registry().schedules
              if s.instrument_id.endswith(".FOREX"))
    assert forex_per_side < fx.commission_bps + fx.spread_bps, (
        "the forex constant understates the registry — G20's row")


# ───────────────────────────────── nothing is dropped, nothing is zeroed

def test_every_row_returns_a_verdict_in_order_including_the_unpriceable():
    rows = [{"instrument": "BTC-USD", "venue": "kraken", "asset_class": "crypto"},
            {"instrument": "NOPE-USD", "venue": "kraken", "asset_class": "crypto"},
            {"instrument": "XRP-USD", "venue": "kraken", "asset_class": "crypto"}]
    cov = cc.coverage_for(rows, as_of=AS_OF)
    assert [c.instrument for c in cov] == ["BTC-USD", "NOPE-USD", "XRP-USD"]
    assert [c.status for c in cov] == [cc.PRICED, cc.ABSENT, cc.PRICED]


def test_an_absent_row_carries_the_registrys_own_reason_and_no_numbers():
    cov = cc.coverage_for(
        [{"instrument": "NOPE-USD", "venue": "kraken", "asset_class": "crypto"}],
        as_of=AS_OF)
    c = cov[0]
    assert c.status == cc.ABSENT
    assert "NOPE-USD" in c.reason and "no nearest match" in c.reason
    assert not c.points_bps and not c.floors_bps, "an absence carries no figure"


def test_a_missing_share_price_is_an_INPUT_gap_and_not_a_missing_schedule():
    """Conflating them would send someone to register what is already
    registered."""
    rows = [{"instrument": "AMD.US", "venue": "ibkr", "asset_class": "equity"}]
    cov = cc.coverage_for(rows, as_of=AS_OF)
    assert cov[0].status == cc.NEEDS_SHARE_PRICE
    assert "share price" in cov[0].reason
    with_price = cc.coverage_for(rows, as_of=AS_OF,
                                 share_prices={"AMD.US": 160.0})
    assert with_price[0].status == cc.PRICED


def test_a_priced_row_carries_a_point_and_a_floor_at_every_grid_size():
    cov = cc.coverage_for(
        [{"instrument": "BTC-USD", "venue": "kraken", "asset_class": "crypto"}],
        as_of=AS_OF)
    c = cov[0]
    assert set(c.points_bps) == set(cc.SIZE_GRID_USD)
    assert set(c.floors_bps) == set(cc.SIZE_GRID_USD)
    assert all(v == 80.0 for v in c.points_bps.values()), (
        "a pure percentage schedule is flat in size; a flat fee would not be")
    # **UPDATED 2026-09-26 (addendum 440).** This read "every registered band is
    # unresolved (G08)", true until `G15 CP-BAND` registered the measured crypto
    # band. BTC-USD now RESOLVES; the ten other schedules still do not.
    assert c.band_resolved is True, "G15 registered this one's band"


def test_a_flat_fee_schedule_is_NOT_flat_in_size():
    """The counter-case to the one above, so the grid is shown to do work: ISUS
    v2 carries a USD 1.30 flat add, which dominates at small notional."""
    cov = cc.coverage_for(
        [{"instrument": "ISUS", "venue": "ibkr", "asset_class": "equity"}],
        as_of=AS_OF)
    pts = cov[0].points_bps
    assert pts[100.0] > pts[100_000.0], pts
    assert pts[100.0] > 100.0, "the flat fee dominates at USD 100 of notional"


def test_an_empty_table_is_not_coverage():
    assert "nothing to price" in cc.report_line([])


# ───────────────────────────────── the size grid states its own basis

def test_the_size_grid_is_declared_a_priori_with_its_reasoning():
    """R1. The grid is a CHOICE, and the module says so rather than implying it
    was derived."""
    import inspect
    src = inspect.getsource(cc)
    assert "chosen a priori" in src
    assert "Not derived from data, and said so" in src
    assert cc.SIZE_GRID_USD == (100.0, 1_000.0, 10_000.0, 100_000.0)


# ───────────────────────────────── the gate's plants

@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-drop-unpriceable"], True),
    (["--plant-absent-as-zero"], True),
    (["--plant-conflate-share-price"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    """`--plant-drop-unpriceable` is what step 8's pin literally asks for, and
    it must go RED. That is the standing record of why the row is not built."""
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_cost_coverage.py",
         "--worlds", "200", "--seed", "20260926", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]


# ───────────────── CL-1020: the three pins on every focus cut, hermetic

def _row(inst, venue, cls):
    return {"instrument": inst, "venue": venue, "asset_class": cls}


#: Two focus cuts of the SAME fabric: the one 2026-12-02 published (no fx) and
#: the one 2026-12-01 published (the fx patch in focus, registered crosses in it).
_CUT_NO_FX = [_row("PAXG-USD", "kraken", "crypto"), _row("AUCTION-USD", "kraken", "crypto"),
              _row("ACA-USD", "kraken", "crypto"), _row("SONY.US", "ibkr", "equity")]
_CUT_FX = _CUT_NO_FX + [_row("CHFZAR.FOREX", "ibkr", "forex"),
                        _row("CHFSGD.FOREX", "ibkr", "forex"),
                        _row("AUDCAD.FOREX", "ibkr", "forex")]


@pytest.mark.parametrize("cut", [_CUT_NO_FX, _CUT_FX], ids=["no_fx", "fx_in_focus"])
def test_cl1020_green_the_pins_hold_on_either_focus_cut(cut):
    reg = build_default_registry()
    meet = _check_the_meeting_set(cut, reg)
    cov = cc.coverage_for(cut, as_of=AS_OF)
    _check_zero_of_the_fabric_prospects_is_priceable(cov)
    _check_the_gap_by_class(cov, cc.unpriceable_by_class)
    # not vacuous: the fx cut DOES meet the registry and DOES price two rows
    if cut is _CUT_FX:
        assert {("CHFZAR.FOREX", "ibkr"), ("CHFSGD.FOREX", "ibkr")} <= meet
        assert cc.tally(cov)[cc.PRICED] == 2
        assert "forex" in cc.unpriceable_by_class(cov)


def test_cl1020_red_a_fabric_prospect_meeting_the_registry_is_caught():
    """The finding the DISJOINT test exists for: a crypto prospect the registry
    holds (here BTC-USD at kraken) must fail by name, fx in focus or not."""
    with pytest.raises(AssertionError):
        _check_the_meeting_set(_CUT_FX + [_row("BTC-USD", "kraken", "crypto")],
                               build_default_registry())


def test_cl1020_red_a_priced_crypto_prospect_is_caught():
    cov = cc.coverage_for(_CUT_FX + [_row("BTC-USD", "kraken", "crypto")], as_of=AS_OF)
    with pytest.raises(AssertionError):
        _check_zero_of_the_fabric_prospects_is_priceable(cov)


def test_cl1020_red_a_class_dropped_from_the_gap_report_is_caught():
    cov = cc.coverage_for(_CUT_FX, as_of=AS_OF)

    def drops_forex(c):
        out = cc.unpriceable_by_class(c)
        out.pop("forex", None)
        return out
    with pytest.raises(AssertionError):
        _check_the_gap_by_class(cov, drops_forex)


# ───────────── CL-1461: a meeting is ruled when the REGISTRY says a ruling made it

#: The seven names the fabric targeted on 2026-12-18 and 2026-12-21 (live
#: targeting table, 120 rows), each with the ruling the registry now names.
_CL1461_RULED = {
    ("005930.KO", "ibkr"): "R-CL694-1", ("009150.KO", "ibkr"): "R-CL504-1",
    ("1308.HK", "ibkr"): "R-CL694-1", ("AMD.US", "ibkr"): "addendum 325",
    ("ASML.AS", "ibkr"): "R-CL694-1", ("AVGO.US", "ibkr"): "R-CL694-1",
    ("LRCX.US", "ibkr"): "R-CL694-1",
}
_CUT_RULED = (_CUT_FX + [_row(i, v, "equity") for i, v in _CL1461_RULED]
              + [_row("SPY.US", "ibkr", "equity")])


def test_cl1461_plant_the_seven_ruled_meetings_pass_and_name_their_ruling():
    """The fault of 2026-12-18: seven ruled registrations in focus read RED.
    Red on HEAD (the hand list held SPY.US alone); green once the pin reads
    the registry's own ruled tables."""
    reg = build_default_registry()
    meet = _check_the_meeting_set(_CUT_RULED, reg)
    rulings = _meeting_rulings({p for p in meet if not _is_fx(p)}, reg)
    for pair, tag in _CL1461_RULED.items():
        assert tag in rulings[pair], (pair, rulings[pair])
    assert "addendum 767" in rulings[("SPY.US", "ibkr")]
    # AMD.US holds two versions; v2 is ruled only through its classified step
    assert "v1->v2 CORRECTION" in rulings[("AMD.US", "ibkr")]


def test_cl1461_twin_the_option_d_name_still_meets_by_ruling():
    """The healthy path the old pin held: SPY.US alone, ruled by option (D)."""
    reg = build_default_registry()
    cut = _CUT_NO_FX + [_row(*p, "equity") for p in NON_FX_MEET_BY_RULING]
    assert _check_the_meeting_set(cut, reg) == NON_FX_MEET_BY_RULING
    assert "addendum 767" in _meeting_rulings(NON_FX_MEET_BY_RULING, reg)[("SPY.US", "ibkr")]


def test_cl1461_red_an_unruled_registration_the_fabric_targets_is_caught():
    """What the hand list could not tell apart: a name priced with NO ruling
    (here a US equity registered by the same builder outside any ruled table)
    meeting a fabric prospect must fail, and must name the pair."""
    reg = build_default_registry()
    reg.register(cr.us_equity_ibkr_tiered("NVDA.US", 1.0, 1.0))
    with pytest.raises(AssertionError, match="NVDA.US"):
        _check_the_meeting_set(_CUT_RULED + [_row("NVDA.US", "ibkr", "equity")], reg)


def test_cl1461_red_a_ruled_name_at_another_venue_or_unstepped_version_is_not_ruled():
    """The lookup matches the schedule, not the name: the same instrument at
    another venue, or a version no VERSION_STEPS row classifies, is unruled."""
    import dataclasses
    reg = build_default_registry()
    amd = [s for s in reg.schedules if s.instrument_id == "AMD.US"]
    assert all(registering_ruling(s) for s in amd)
    v2 = max(amd, key=lambda s: s.version)
    assert registering_ruling(dataclasses.replace(v2, version="3")) is None
    assert registering_ruling(dataclasses.replace(v2, venue="kraken")) is None
    assert registering_ruling(dataclasses.replace(v2, schedule_id="OTHER")) is None


def test_cl1461_twin_every_unruled_schedule_predates_the_ruled_tables():
    """The registry's unruled pairs are exactly the ones registered before any
    ruled table (R-002 crypto, ISUS, the three fx crosses). A new registration
    that names no ruling lands here and must be added to RULED_REGISTRATIONS
    or to this set, by name, with its reason."""
    reg = build_default_registry()
    unruled = {(s.instrument_id, s.venue) for s in reg.schedules
               if registering_ruling(s) is None}
    assert unruled == {("BTC-USD", "kraken"), ("XRP-USD", "kraken"),
                       ("ISUS", "ibkr"), ("CHFSGD.FOREX", "ibkr"),
                       ("CHFZAR.FOREX", "ibkr"), ("MXNZAR.FOREX", "ibkr")}
