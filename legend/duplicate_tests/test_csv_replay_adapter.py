from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter


def test_csv_replay_adapter_emits_market_events(tmp_path):
    csv_path = tmp_path / "bars.csv"

    csv_path.write_text(
        "ts,open,high,low,close,volume\n"
        "1000,100,110,90,105,10\n"
        "1060,105,115,100,112,12\n",
        encoding="utf-8",
    )

    adapter = CSVReplayAdapter(
        csv_path=str(csv_path),
        symbol="BTC-USD",
        venue="replay",
    )

    events = list(adapter.iter_market_events())

    assert len(events) == 2

    assert events[0].symbol == "BTC-USD"
    assert events[0].venue == "replay"
    assert events[0].ts == 1000.0
    assert events[0].open == 100.0
    assert events[0].high == 110.0
    assert events[0].low == 90.0
    assert events[0].close == 105.0
    assert events[0].price == 105.0
    assert events[0].volume == 10.0


def test_csv_replay_adapter_blocks_missing_columns(tmp_path):
    csv_path = tmp_path / "bad_bars.csv"

    csv_path.write_text(
        "ts,open,high,low,close\n"
        "1000,100,110,90,105\n",
        encoding="utf-8",
    )

    adapter = CSVReplayAdapter(str(csv_path))

    try:
        list(adapter.iter_market_events())
        assert False, "Expected missing column failure"
    except RuntimeError as exc:
        assert "volume" in str(exc)