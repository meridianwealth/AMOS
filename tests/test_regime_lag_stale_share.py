

def test_i50_the_stale_share_counts_a_miss_as_the_regime_it_missed_and_the_door_does_not_read_it():
    """CL-03 / I50 (2026-10-05): the median lag is 0.0 on every live class
    while a fifth of transitions are never caught. The stale share — bars on
    a stale label over regime bars, a miss costing its whole regime — is the
    quantity that carries the harm (research/R-I50-door-rulings.md §4). It is
    measured here and NOT gated: its bound is a ruling. Two-way: a perfect
    filter reads 0.0; a filter that misses one of two regimes reads the
    missed regime's length over the span; the median stays 0.0 in both."""
    from adaptive_apex.research.regime_lag import measure_lag
    ts = [f"{i:03d}" for i in range(40)]
    truth_states = ["a"] * 10 + ["b"] * 10 + ["a"] * 10 + ["b"] * 10
    smoothed = {t: (s, "SMOOTHED") for t, s in zip(ts, truth_states)}
    perfect = {t: (s, "FILTERED") for t, s in zip(ts, truth_states)}
    m = measure_lag(perfect, smoothed)
    assert m.transitions == 3 and m.unresolved == 0 and m.median_lag == 0.0
    assert m.stale_bars == 0 and m.regime_bars == 30 and m.stale_share == 0.0
    # misses the second regime (bars 10-19, "b") entirely; catches the others at once
    missed = {t: (("a" if 10 <= i < 20 else s), "FILTERED") for i, (t, s) in enumerate(zip(ts, truth_states))}
    m2 = measure_lag(missed, smoothed)
    assert m2.unresolved == 1 and m2.median_lag == 0.0          # the door's number did not move
    assert m2.stale_bars == 10 and m2.regime_bars == 30
    assert abs(m2.stale_share - 1 / 3) < 1e-12
    assert m2.door_passes(median_holding_period_bars=5) is True  # today's door still passes it
