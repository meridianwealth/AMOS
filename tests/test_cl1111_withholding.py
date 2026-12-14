"""F14 / CL-1111, R-CL1111-1 W15 PROVISIONAL: T1 steps a `.US` adjusted leg with each dividend net of 15%.

Plants (RED on HEAD, where `adaptive_apex/testing/withholding.py` does not exist and T1 steps the gross
series): a dividend is credited net; rounding noise in the vendor's 4-decimal prints is not taxed; the T1
runner hands the step the net series and records the reading. Twins (same path, healthy): an ADR of a
non-US issuer, a split date, a leg on raw close, an FX leg, and a leg with no ohlcv file all pass through
unchanged, each with its state named. Research: research/R-F14-16-rulings-1111-1217.md.
"""
from __future__ import annotations

import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _write_ohlcv(cache: pathlib.Path, stem: str, rows):
    cache.mkdir(parents=True, exist_ok=True)
    lines = ["date,open,high,low,close,adjusted_close,volume"]
    for d, c, a in rows:
        lines.append(f"{d},{c},{c},{c},{c},{a},1000")
    (cache / f"{stem}_ohlcv.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _dividend_world():
    """Five days; a 1% gross dividend goes ex on day 3 (f steps from 0.99 to 1.0). Prints at 4 decimals."""
    days = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07"]
    close = [100.0, 101.0, 100.0, 100.5, 101.0]
    adj = [99.0, 99.99, 100.0, 100.5, 101.0]
    return days, close, adj


def test_plant_a_dividend_is_credited_net_of_15_percent(tmp_path):
    from adaptive_apex.testing import withholding as w
    days, close, adj = _dividend_world()
    _write_ohlcv(tmp_path, "SYN_US", zip(days, close, adj))
    series = list(zip(days, adj))
    net, reading = w.for_step(series, "SYN.US", "1d", "adjusted_close", cache_dir=tmp_path)
    assert reading["state"] == "NET" and reading["ex_dates_taxed"] == 1
    y = 1.0 - (adj[1] / close[1]) / (adj[2] / close[2])
    want = (adj[2] / adj[1]) * (1.0 - y) / (1.0 - 0.85 * y)     # gross return, dividend credited at 85%
    got = net[2][1] / net[1][1]
    assert abs(got / want - 1.0) < 1e-12
    assert abs(net[-1][1] / net[0][1] - adj[-1] / adj[0]) > 1e-4      # the gross credit is gone
    # returns away from the ex-date are untouched
    assert abs(net[4][1] / net[3][1] - adj[4] / adj[3]) < 1e-12


def test_plant_rounding_noise_in_printed_values_is_not_taxed(tmp_path):
    """No dividend at all, but adjusted_close printed to 4 decimals from a factor of 0.98765: f moves by
    rounding alone. Without the floor these steps were taxed and counted as ex-dates (AAPL 2026: 108)."""
    from adaptive_apex.testing import withholding as w
    days = [f"2026-11-{d:02d}" for d in range(2, 28) if d % 7 not in (0, 6)]
    close = [round(5.0 + 0.0137 * i, 4) for i in range(len(days))]
    adj = [round(c * 0.98765, 4) for c in close]
    _write_ohlcv(tmp_path, "PENNY_US", zip(days, close, adj))
    series = list(zip(days, adj))
    net, reading = w.for_step(series, "PENNY.US", "1d", "adjusted_close", cache_dir=tmp_path)
    assert reading["state"] == "NET"
    assert reading["printed_decimals"] == 4
    assert reading["ex_dates_taxed"] == 0
    assert reading["rounding_steps_untaxed"] > 0
    assert net == series


def test_plant_the_t1_runner_steps_on_the_net_series_and_records_it():
    src = (ROOT / "scripts" / "t1_paper_run.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    step_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                  and getattr(n.func, "id", None) == "_step"]
    assert step_calls, "the runner's _step call was not found"
    for call in step_calls:
        kw = {k.arg: k.value for k in call.keywords}
        assert getattr(kw.get("series"), "id", None) == "step_series"
    assert "_wht.for_step(" in src
    assert 'tail_exclusion[key]["withholding"]' in src


def test_twin_an_adr_of_a_non_us_issuer_stays_gross_and_is_named(tmp_path):
    from adaptive_apex.testing import withholding as w
    days, close, adj = _dividend_world()
    _write_ohlcv(tmp_path, "PSO_US", zip(days, close, adj))
    series = list(zip(days, adj))
    net, reading = w.for_step(series, "PSO.US", "1d", "adjusted_close", cache_dir=tmp_path)
    assert net == series and reading["state"] == "EXCEPTION" and "UNMODELLED" in reading["why"]


def test_twin_a_step_on_a_split_date_is_not_taxed():
    from adaptive_apex.testing import withholding as w
    days, close, adj = _dividend_world()
    series = list(zip(days, adj))
    net, reading = w.net_of_withholding(series, list(zip(days, close, adj)), "SYN.US",
                                        not_dividend_dates=frozenset({days[2]}), printed_decimals=4)
    assert net == series and reading["ex_dates_taxed"] == 0


def test_twin_close_field_fx_and_missing_ohlcv_pass_through(tmp_path):
    from adaptive_apex.testing import withholding as w
    days, close, adj = _dividend_world()
    _write_ohlcv(tmp_path, "SYN_US", zip(days, close, adj))
    series = list(zip(days, adj))
    for sym, field, state in (("SYN.US", "close", "NOT_APPLICABLE"),
                              ("EURUSD.FOREX", "close", "NOT_APPLICABLE"),
                              ("SYN.US", "adjusted_close", None),
                              ("NONE.US", "adjusted_close", "NO_OHLCV")):
        if state is None:
            continue
        net, reading = w.for_step(series, sym, "1d", field, cache_dir=tmp_path)
        assert net == series and reading["state"] == state, (sym, reading)
    net, reading = w.for_step(series, "SYN.US", "1h", "adjusted_close", cache_dir=tmp_path)
    assert net == series and reading["state"] == "NOT_APPLICABLE"


def test_twin_the_gate_arm_is_unchanged_when_no_decimals_are_given():
    """The module's arm with printed_decimals None is the gate's arm (19ec5738), on the gate's own world."""
    import random
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import mc_cl1111_withholding as g
    from adaptive_apex.testing import withholding as w
    rng = random.Random(1111)
    for _ in range(25):
        days, close, adj, ev = g.world(rng)
        series = list(zip(days, adj))
        rows = list(zip(days, close, adj))
        nd = frozenset(days[i] for i, (kind, _) in ev.items() if kind != "div")
        a, _ = g.net_of_withholding(series, rows, "SYN.US", not_dividend_dates=nd)
        b, _ = w.net_of_withholding(series, rows, "SYN.US", not_dividend_dates=nd)
        assert a == b
