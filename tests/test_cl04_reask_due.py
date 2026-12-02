"""F11 / CL-04: R-CL04-1's re-ask trigger reaches someone.

R-CL04-1 (Hussain, 2026-11-16, ledger note under addendum 1222) ruled option A
and set the re-ask: *"re-asked after 2 dislocation episodes or when E1-E4
report"*. `regime_sizing_shadow.measure` computed `reask_due`, and nothing read
it. On the live tester row of 2026-12-02 it read True: two episodes,
2026-11-20 to 11-23 and 2026-11-25. Nobody had been told.

The plants were written before the build:
- the alert rules raise nothing on a due re-ask;
- the trigger counts episodes from before the ruling, so once a re-ask is
  answered it would stay due for ever.
Twins: nothing is raised when fewer than 2 episodes follow the ruling, or
when there is no tester row.
"""

from __future__ import annotations

import json
from pathlib import Path

from adaptive_apex.alerts import rules
from adaptive_apex.testing import regime_sizing_shadow as rss


def _root(tmp_path: Path, shadow: dict) -> str:
    p = tmp_path / "data" / "tester"
    p.mkdir(parents=True)
    rows = [{"cycle_on": "2026-12-01"}, {"cycle_on": "2026-12-02",
                                         "regime_sizing_shadow": shadow}]
    (p / "loop_progress.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return str(tmp_path)


def test_a_due_reask_is_raised_naming_its_ruling_and_episodes(tmp_path):
    """PLANT: on HEAD no rule reads `reask_due`."""
    eps = [["2026-11-20", "2026-11-23"], ["2026-11-25", "2026-11-25"]]
    root = _root(tmp_path, {"episodes": eps, "episode_count": 2,
                            "reask_due": True, "reask_ruling": "R-CL04-1",
                            "reask_since": "2026-11-16", "reask_episodes": eps})
    cands, _ = rules.reask_due(root)
    assert len(cands) == 1
    c = cands[0]
    assert "R-CL04-1" in c.key and "2026-11-25" in c.key
    assert any("2026-11-20" in l for l in c.lines)
    assert c.source == "data/tester/loop_progress.jsonl"
    keys = {k.key for k in rules.evaluate(root, now=0.0, day="2026-12-02")[0]}
    assert c.key in keys, "evaluate carries the rule"


def test_episodes_before_the_ruling_do_not_make_a_reask_due():
    """PLANT: on HEAD `reask_due` counted every episode ever, the ruled ones too."""
    eps = [("2026-03-10", "2026-03-12"), ("2026-11-10", "2026-11-11"),
           ("2026-11-20", "2026-11-23")]
    due, since = rss.reask_state(eps)
    assert since == rss.REASK_SINCE == "2026-11-16"
    assert due == [("2026-11-20", "2026-11-23")]
    assert len(due) < rss.REASK_EPISODES


def test_two_episodes_after_the_ruling_are_due():
    eps = [("2026-11-20", "2026-11-23"), ("2026-11-25", "2026-11-25")]
    due, _ = rss.reask_state(eps)
    assert len(due) == rss.REASK_EPISODES == 2


def test_no_alert_below_the_trigger_or_without_a_row(tmp_path):
    """TWIN."""
    root = _root(tmp_path, {"episodes": [["2026-11-20", "2026-11-23"]],
                            "episode_count": 1, "reask_due": False,
                            "reask_ruling": "R-CL04-1"})
    assert rules.reask_due(root)[0] == []
    assert rules.reask_due(str(tmp_path / "nowhere"))[0] == []
