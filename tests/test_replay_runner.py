from types import SimpleNamespace

from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.replay.replay_runner import ReplayRunner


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
        "1060,105,115,100,112,12\n",
        encoding="utf-8",
    )

    adapter = CSVReplayAdapter(str(csv_path))
    pipeline = FakePipeline()

    runner = ReplayRunner(
        replay_adapter=adapter,
        pipeline=pipeline,
    )

    results = runner.run()

    assert len(results) == 2
    assert len(pipeline.events) == 2

    assert pipeline.events[0]["price"] == 105.0
    assert results[0]["decision"]["action"] == "NO_TRADE"


def test_replay_runner_respects_max_events(tmp_path):
    csv_path = tmp_path / "bars.csv"

    csv_path.write_text(
        "ts,open,high,low,close,volume\n"
        "1000,100,110,90,105,10\n"
        "1060,105,115,100,112,12\n"
        "1120,112,120,111,118,15\n",
        encoding="utf-8",
    )

    adapter = CSVReplayAdapter(str(csv_path))
    pipeline = FakePipeline()

    runner = ReplayRunner(
        replay_adapter=adapter,
        pipeline=pipeline,
    )

    results = runner.run(max_events=2)

    assert len(results) == 2
    assert len(pipeline.events) == 2