from types import SimpleNamespace

import pytest

from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.replay.replay_runner import (
    ReplayRunner,
    SourceResolutionUnstated,
)
from tests.series_fixtures import write_provenance


class FakePipeline:
    def __init__(self):
        self.events = []

    def process_market_event(self, instrument, market_event):
        self.events.append(market_event)

        return SimpleNamespace(
            symbol=market_event["symbol"],
            venue=market_event["venue"],
            status="PASS",
            stage="kernel",
            decision={
                "action": "NO_TRADE",
                "reasons": ["TEST"],
            },
            intent=None,
            economics=None,
        )


def test_replay_runner_processes_csv_events(tmp_path):
    csv_path = tmp_path / "bars.csv"

    csv_path.write_text(
        "ts,open,high,low,close,volume\n"
        "1000,100,110,90,105,10\n"
        "15400,105,115,100,112,12\n"
        "29800,112,120,111,118,15\n",
        encoding="utf-8",
    )
    write_provenance(csv_path)

    adapter = CSVReplayAdapter(str(csv_path))
    pipeline = FakePipeline()

    runner = ReplayRunner(
        replay_adapter=adapter,
        pipeline=pipeline,
    )

    results = runner.run()

    assert len(results) == 3
    assert len(pipeline.events) == 3

    assert pipeline.events[0]["price"] == 105.0
    assert results[0]["decision"]["action"] == "NO_TRADE"

    # THE FABRICATION IS GONE. One series, one resolution named, and the name
    # is the one the sidecar declared and the file's own spacing confirmed.
    # `_d` does not appear at all: no daily series was registered, so no
    # daily field is written rather than one being copied from this one.
    event = pipeline.events[0]
    assert event["resolutions"] == ("4h",)
    assert event["close_4h"] == 105.0
    assert not [k for k in event if k.endswith("_d")]


def test_replay_runner_respects_max_events(tmp_path):
    csv_path = tmp_path / "bars.csv"

    csv_path.write_text(
        "ts,open,high,low,close,volume\n"
        "1000,100,110,90,105,10\n"
        "15400,105,115,100,112,12\n"
        "29800,112,120,111,118,15\n",
        encoding="utf-8",
    )
    write_provenance(csv_path)

    adapter = CSVReplayAdapter(str(csv_path))
    pipeline = FakePipeline()

    runner = ReplayRunner(
        replay_adapter=adapter,
        pipeline=pipeline,
    )

    results = runner.run(max_events=2)

    assert len(results) == 2
    assert len(pipeline.events) == 2


def test_a_runner_refuses_an_adapter_that_cannot_state_a_resolution():
    """ARCH-06 §35: a path that cannot state a resolution honestly gets no
    observation, not a default one.

    Enforced where the path is ASSEMBLED. Left to the feature layer it would
    surface as a KeyError on a missing suffix, several frames from the cause.
    """
    class UnprovenancedAdapter:
        def iter_market_events(self):
            return iter(())

    with pytest.raises(SourceResolutionUnstated, match="does not state a resolution"):
        ReplayRunner(replay_adapter=UnprovenancedAdapter(), pipeline=FakePipeline())
