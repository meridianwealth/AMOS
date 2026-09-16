"""Pin for the continuous-mode data-date advance (addendum 263).

The defect this pins against: loop_background launched with
``--run-on 2026-09-01 --continuous`` re-entered main() every hour and
re-pinned run_on to the launch flag, so get_daily's refetch window
ENDED at the launch date forever — every daily cache in the estate
froze at 2026-09-01 for ten days while the refresh detected staleness
and refetched the same dead window each sweep. T0/T1/T2 step to the
end of the series they are given, so both held T1 positions froze
with the data. The sentinel's staleness gate measures bar age against
run_on, so it read the frozen bars as zero days old — blind for the
same reason the data was stale.

The fix is ``effective_run_on``: one-shot mode keeps the flag verbatim
(reproducible reruns); continuous mode takes the wall-clock day. The
clock read is ORCHESTRATION (when to ask the vendor), the same
carve-out the refresh block already documents — never a decision
input: cells stay dated by the data's own last bar (``data_date``,
``cell_run_on``), which this test does not touch.
"""

import datetime
import importlib.util
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]


def _load_loop_background():
    spec = importlib.util.spec_from_file_location(
        "loop_background_under_test",
        REPO / "scripts" / "loop_background.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("loop_background_under_test", mod)
    spec.loader.exec_module(mod)
    return mod


def test_one_shot_mode_keeps_the_flag_verbatim():
    mod = _load_loop_background()
    assert mod.effective_run_on("2026-09-01", continuous=False) == \
        "2026-09-01"


def test_continuous_mode_advances_to_the_calendar_day():
    """A stale launch flag must NOT survive into a continuous sweep.

    Computed-today is sampled before and after the call so a midnight
    rollover mid-test cannot produce a flake."""
    mod = _load_loop_background()
    before = datetime.date.today().isoformat()
    got = mod.effective_run_on("2026-09-01", continuous=True)
    after = datetime.date.today().isoformat()
    assert got in (before, after)
    assert got != "2026-09-01" or before == "2026-09-01"
