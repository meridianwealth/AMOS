"""F32 / CL-733: the regime-proposal sweep must be able to SCORE a proposal.

Two faults, one plant each, each with a GREEN twin on the same path:

* the series: the sweep priced crypto from a frozen artifacts file, so every
  proposal had zero bars after it (`load_series` reads the ruled data layer,
  trusted prefix only);
* the burn: a due proposal whose window the series did not yet cover was
  resolved INCONCLUSIVE for good (`resolve_due` now defers it, R-CL733-1
  provisional).

Every series here is synthetic and offline: no vendor, no live store.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import pathlib
import random

from adaptive_apex.research import regime_proposals as RP

REPO = pathlib.Path(__file__).resolve().parents[1]
PROPOSED_ON = "2026-10-09"
LAST_LABELLED = "2026-08-25"
HORIZON = 21


def _series(end: str, n: int = 900, seed: int = 733) -> list:
    """A deterministic random walk with a volatility switch, daily bars to `end`."""
    rnd = random.Random(seed)
    day = dt.date.fromisoformat(end) - dt.timedelta(days=n - 1)
    px, out = 100.0, []
    for i in range(n):
        vol = 0.05 if (i // 60) % 3 == 0 else 0.01
        px *= math.exp(rnd.gauss(0.0, vol))
        out.append({"ts": day.isoformat(), "close": px})
        day += dt.timedelta(days=1)
    return out


def _raised(instrument: str = "XLM-USD") -> dict:
    tick = RP.tick_of(PROPOSED_ON)
    probs = RP.uniform()
    return {"kind": "raised", "seq": 1, "run_on": PROPOSED_ON,
            "proposal_id": RP.proposal_id(PROPOSED_ON, instrument, RP.LIVE_PARAMETER),
            "tick": tick, "horizon_tick": tick + HORIZON, "horizon_bars": HORIZON,
            "instrument": instrument, "parameter": RP.LIVE_PARAMETER,
            "current_value": 0.7, "proposed_value": 0.55, "declared_share": 0.3,
            "last_labelled": LAST_LABELLED, "basis": "test fixture",
            "forecasts": {h: {"point": RP.AT, "probs": probs}
                          for h in ("no_change", "if_applied")}}


def _record(tmp_path) -> pathlib.Path:
    p = tmp_path / "bg_regime_proposals.jsonl"
    p.write_text(json.dumps(_raised()) + "\n", encoding="utf-8")
    return p


def _kinds(path) -> list:
    return [json.loads(l)["kind"] for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _due_run_on() -> str:
    return dt.date.fromordinal(RP.tick_of(PROPOSED_ON) + HORIZON).isoformat()


# ---------------------------------------------------------------- the burn

def test_plant_a_due_proposal_whose_window_is_short_is_not_burned(tmp_path):
    """RED on HEAD: 10 bars after the proposal against a 21-bar horizon was
    resolved INCONCLUSIVE and the proposal was gone for good."""
    rec = _record(tmp_path)
    seam = RP.RegimeProposalSeam(rec, run_on=_due_run_on())
    end = (dt.date.fromisoformat(LAST_LABELLED) + dt.timedelta(days=10)).isoformat()
    out = seam.resolve_due({"XLM-USD": _series(end)})
    assert out == []
    assert "resolved" not in _kinds(rec)
    assert _kinds(rec).count("offered") == 1, "offered to the A4 gate at the horizon, once"
    assert seam.open_ids() == [_raised()["proposal_id"]]
    wait = [json.loads(l) for l in rec.read_text(encoding="utf-8").splitlines()
            if json.loads(l)["kind"] == "awaiting_bars"]
    assert len(wait) == 1 and wait[0]["bars_after_proposal"] == 10


def test_plant_an_absent_series_is_a_data_gap_not_an_outcome(tmp_path):
    rec = _record(tmp_path)
    seam = RP.RegimeProposalSeam(rec, run_on=_due_run_on())
    assert seam.resolve_due({}) == []
    assert "resolved" not in _kinds(rec) and "awaiting_bars" in _kinds(rec)


def test_twin_a_covered_window_resolves_and_is_offered(tmp_path):
    """GREEN on HEAD and after: the same path with the window covered."""
    rec = _record(tmp_path)
    seam = RP.RegimeProposalSeam(rec, run_on=_due_run_on())
    out = seam.resolve_due({"XLM-USD": _series("2026-11-15")})
    assert len(out) == 1
    for head in ("no_change", "if_applied"):
        s = out[0]["scores"][head]
        assert s["class"] != RP.INCONCLUSIVE and s["bars_after_proposal"] >= HORIZON
    assert "offered" in _kinds(rec) and seam.open_ids() == []


def test_a_deferred_proposal_resolves_on_the_first_sweep_that_covers_it(tmp_path):
    rec = _record(tmp_path)
    short = (dt.date.fromisoformat(LAST_LABELLED) + dt.timedelta(days=5)).isoformat()
    RP.RegimeProposalSeam(rec, run_on=_due_run_on()).resolve_due({"XLM-USD": _series(short)})
    later = (dt.date.fromisoformat(_due_run_on()) + dt.timedelta(days=1)).isoformat()
    out = RP.RegimeProposalSeam(rec, run_on=later).resolve_due({"XLM-USD": _series("2026-11-15")})
    assert len(out) == 1 and _kinds(rec).count("resolved") == 1
    assert _kinds(rec).count("offered") == 1, "a deferred proposal is never offered twice"


def test_window_short_ignores_an_outcome_inconclusive():
    """Only a data gap defers; an INCONCLUSIVE that carries a full window is an outcome."""
    full = {"class": RP.INCONCLUSIVE, "horizon_bars": 21, "bars_after_proposal": 21}
    assert RP.window_short({"no_change": full, "if_applied": full}) is None
    short = dict(full, bars_after_proposal=3)
    assert RP.window_short({"no_change": full, "if_applied": short})["bars_after_proposal"] == 3


# -------------------------------------------------------------- the series

class _Reading:
    def __init__(self, kept, excluded=0):
        self.kept, self._x = kept, excluded

    def as_dict(self):
        return {"state": "OK", "bars_in": len(self.kept) + self._x,
                "bars_excluded": self._x}


def _bars(series):
    return [(r["ts"], r["close"]) for r in series]


def test_plant_a_frozen_series_cannot_score_and_the_ruled_layer_can(tmp_path):
    """The fault itself, on the shipped path: the frozen file ends before the
    proposal's last labelled bar plus its horizon, the data layer does not."""
    frozen = _series(LAST_LABELLED)
    fresh = _series("2026-11-15")
    for series, want in ((frozen, "awaiting_bars"), (fresh, "resolved")):
        (tmp_path / want).mkdir()
        rec = _record(tmp_path / want)
        got = RP.load_series(["XLM-USD"], fetched_on=_due_run_on(),
                             get_bars=lambda spec, **k: _bars(series),
                             trusted_reading=lambda raw, sym, iv: _Reading(raw))
        RP.RegimeProposalSeam(rec, run_on=_due_run_on()).resolve_due(got["series"])
        assert want in _kinds(rec)


def test_load_series_asks_the_data_layer_for_the_composite_at_1d():
    asked = []

    def gb(spec, *, interval, fetched_on):
        asked.append((spec["symbol"], interval, fetched_on))
        return [("2026-11-14", 1.0), ("2026-11-15", 2.0)]

    got = RP.load_series(["BTC-USD"], fetched_on="2026-11-16", get_bars=gb,
                         trusted_reading=lambda raw, sym, iv: _Reading(raw))
    assert asked == [("BTC-USD.CC", "1d", "2026-11-16")]
    assert got["series"]["BTC-USD"][-1] == {"ts": "2026-11-15", "close": 2.0}


def test_load_series_consumes_only_the_trusted_prefix():
    """R-TB-4: a bar still forming at the fetch is never consumed."""
    raw = [("2026-11-14", 1.0), ("2026-11-15", 2.0), ("2026-11-16", 9.0)]
    got = RP.load_series(["BTC-USD"], fetched_on="2026-11-16",
                         get_bars=lambda spec, **k: raw,
                         trusted_reading=lambda r, s, i: _Reading(r[:-1], excluded=1))
    assert [b["ts"] for b in got["series"]["BTC-USD"]] == ["2026-11-14", "2026-11-15"]
    rd = RP.series_read(got)["BTC-USD"]
    assert rd["last_trusted"] == "2026-11-15" and rd["bars_excluded"] == 1


def test_load_series_names_a_failed_read_and_carries_on():
    def gb(spec, **k):
        if spec["symbol"].startswith("ETH"):
            raise RuntimeError("vendor said no")
        return [("2026-11-15", 1.0)]

    got = RP.load_series(["ETH-USD", "BTC-USD"], fetched_on="2026-11-16", get_bars=gb,
                         trusted_reading=lambda r, s, i: _Reading(r))
    assert got["missing"] == ["ETH-USD"] and "BTC-USD" in got["series"]
    assert got["readings"]["ETH-USD"]["state"] == "READ_FAILED"
    assert "vendor said no" in got["readings"]["ETH-USD"]["why"]


def test_vendor_symbol():
    assert RP.vendor_symbol("BTC-USD") == "BTC-USD.CC"
    assert RP.vendor_symbol("SPY.US") == "SPY.US"


def test_the_sweep_no_longer_opens_a_price_file():
    """Addendum 132: no loop code opens a price file directly."""
    src = (REPO / "scripts" / "run_regime_proposals.py").read_text(encoding="utf-8")
    code = "\n".join(l for l in src.splitlines()
                     if not l.lstrip().startswith(("#", "`", "~~")) and "load_prices()" in l
                     and "Struck" not in l)
    assert "R.load_prices()" not in code


# ------------------------------------------------------------ the schedule

def test_sweep_once_sweeps_a_run_day_once(tmp_path):
    rec = tmp_path / "rec.jsonl"
    calls = []

    def loader(instruments, *, fetched_on):
        calls.append(fetched_on)
        return {"series": {}, "missing": list(instruments), "readings": {}}

    first = RP.sweep_once(rec, run_on="2026-11-16", instruments=["BTC-USD"], loader=loader)
    second = RP.sweep_once(rec, run_on="2026-11-16", instruments=["BTC-USD"], loader=loader)
    third = RP.sweep_once(rec, run_on="2026-11-17", instruments=["BTC-USD"], loader=loader)
    assert not first["skipped"] and second["skipped"] and not third["skipped"]
    assert calls == ["2026-11-16", "2026-11-17"]
    assert _kinds(rec).count("campaign") == 2


def test_the_campaign_row_carries_what_was_read(tmp_path):
    rec = tmp_path / "rec.jsonl"
    got = {"series": {}, "missing": ["BTC-USD"],
           "readings": {"BTC-USD": {"symbol": "BTC-USD.CC", "state": "READ_FAILED", "why": "x"}}}
    out = RP.sweep_once(rec, run_on="2026-11-16", instruments=["BTC-USD"],
                        loader=lambda i, fetched_on: got)
    assert out["campaign"]["series_read"]["BTC-USD"]["state"] == "READ_FAILED"
    assert out["campaign"]["awaiting_bars_now"] == []


def test_the_creation_loop_sweeps_regime_proposals_at_sweep_end():
    """CL-195: the sweep is scheduled. `loop_background.main` calls
    `sweep_once` after the shadow-proposal seam, inside a guard, on the
    regime loop's own universe."""
    import ast
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    main = next(n for n in ast.parse(src).body
                if isinstance(n, ast.FunctionDef) and n.name == "main")
    body = ast.get_source_segment(src, main)
    i_shadow = body.index("ShadowProposalSeam(")
    i_regime = body.index("_rpx.sweep_once(")
    assert i_shadow < i_regime
    guard = [n for n in ast.walk(main) if isinstance(n, ast.Try)
             and "sweep_once" in ast.get_source_segment(src, n)
             and "ShadowProposalSeam" not in ast.get_source_segment(src, n)]
    assert guard and guard[0].handlers, "the sweep is guarded: a failure never stops the loop"
    assert "scripts.regime_loop import PAIRS" in ast.get_source_segment(src, guard[0])
