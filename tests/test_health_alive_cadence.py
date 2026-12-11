"""C4 (charter build order, 2026-09-19): the watcher's cadence history —
one append-only row per cycle from the heartbeat the cycle built, and the
alive tile's median / worst gap read from it; the absence and the
single-row start stated, never guessed; the script calls the append after
the heartbeat write (pinned by source).
"""
from __future__ import annotations

import json
import os

from adaptive_apex.health import watcher
from adaptive_apex.reporting import l_emitter as e


def test_append_cadence_is_one_row_per_cycle_from_the_heartbeat(tmp_path):
    hr = str(tmp_path / "health")
    watcher.append_cadence(hr, {"last_cycle_epoch": 1000.0, "day": "2026-09-19", "alarms_this_cycle": 1})
    watcher.append_cadence(hr, {"last_cycle_epoch": 1300.0, "day": "2026-09-19", "alarms_this_cycle": 0})
    rows = [json.loads(l) for l in open(os.path.join(hr, watcher.CADENCE_BASENAME), encoding="utf-8")]
    assert rows == [{"epoch": 1000.0, "day": "2026-09-19", "alarms": 1},
                    {"epoch": 1300.0, "day": "2026-09-19", "alarms": 0}]


def test_alive_reads_median_and_worst_from_the_history(tmp_path):
    hr = tmp_path / "data" / "health"
    hr.mkdir(parents=True)
    (hr / "watcher_heartbeat.json").write_text(json.dumps({"last_cycle_epoch": 2000.0}), encoding="utf-8")
    epochs = [0, 300, 600, 1500, 1800]          # gaps 5, 5, 15, 5 minutes
    with open(hr / "watcher_cadence.jsonl", "w", encoding="utf-8") as fh:
        for ep in epochs:
            fh.write(json.dumps({"epoch": ep, "day": "2026-09-19", "alarms": 0}) + "\n")
    a = e._alive(str(tmp_path))
    assert a["median"].startswith("5.0 min between cycles (median of 4 gaps, last 5 cycles)")
    assert a["worst"].startswith("15.0 min worst gap")
    assert a["deadline"].startswith("5 min")


def test_alive_states_the_absence_and_the_single_row_start(tmp_path):
    hr = tmp_path / "data" / "health"
    hr.mkdir(parents=True)
    a = e._alive(str(tmp_path))
    assert "cadence history not yet stored" in a["median"] and "watcher heartbeat absent" in a["deadline"]
    (hr / "watcher_cadence.jsonl").write_text(json.dumps({"epoch": 5.0, "day": "2026-09-19", "alarms": 0}) + "\n", encoding="utf-8")
    a = e._alive(str(tmp_path))
    assert "cadence history started 2026-09-19: 1 cycle(s) recorded, no gap yet" in a["median"]


def test_the_watcher_script_appends_after_the_heartbeat_by_source():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "scripts", "run_health_watcher.py"), encoding="utf-8").read()
    assert "append_cadence(\"data/health\", heartbeat)" in src
    # F20 / CL-1378 (2026-12-10): the heartbeat is written kill-safe by write_heartbeat; the order
    # this test pins (heartbeat first, then the cadence row) is unchanged
    assert src.index("write_heartbeat(\"data/health\", heartbeat)") < src.index("append_cadence(")
    assert e.SECTION_SOURCES["alive"] == ["data/health/watcher_heartbeat.json",
                                          "data/health/watcher_cadence.jsonl"]
