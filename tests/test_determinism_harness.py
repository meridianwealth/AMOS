"""
R1-R7 determinism acceptance harness, ported from the reference
stage0/replay_harness.py's REPLAY_ACCEPTANCE table against Apex's real
replay path: AlignedSeriesReplay -> ReplayRunner -> RuntimePipeline (no
FakePipeline/stub anywhere in this file). Two registered series, aligned under
R-TB-3, feeding the pipeline's default alpha model.

Adaptation note (R5): the reference harness's R5 is "different seed ->
different digest". Apex's replay/decision path has no RNG anywhere (see
test_alpha_models_have_no_unseeded_randomness below), so there is no seed
to vary. The substitute proof that this harness isn't vacuously
always-matching is that two genuinely different input series produce
different digests.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from adaptive_apex.replay.aligned_series_replay import AlignedSeriesReplay
from adaptive_apex.replay.replay_runner import ReplayRunner
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.series.series_set import SeriesSet
from tests.series_fixtures import BARS_PER_DAY, build_h4_bars, write_two_series

REPO_ROOT = Path(__file__).resolve().parents[1]

# THE FIXTURE IS TWO GENUINELY DISTINCT SERIES (R-TB-3, 2026-08-14)
#
# It was one daily series run through `trend_breakout_v1`, which reads
# `features.h4` -- possible only because the replay path wrote the `_4h`
# family from those same daily bars. R1-R7 WERE DIGESTING THE R-BV-1
# FABRICATION.
#
# Removing it cost R6 its sensitivity: the daily-only substitute could not
# localise an alteration below ~2500 on a ~29,000 price (8.6%), against ~250
# (0.9%) before. That loss was recorded rather than tuned around, and this
# fixture is the route back it named.
#
# The 4-hour series is PRIMARY and the daily is its TRUE OHLCV AGGREGATE -- a
# real aggregation, not a relabelling. See tests/series_fixtures.py.

_DAYS = 60
_H4_BARS = _DAYS * BARS_PER_DAY                      # 360
#: No aligned event exists until every registered resolution has a closed bar.
#: The first daily bar closes at the close of the sixth 4-hour bar, so the
#: first five 4-hour closes yield no event: results index i is 4-hour bar
#: i + _WARMUP.
_WARMUP = BARS_PER_DAY - 1                           # 5
_EXPECTED_RESULTS = _H4_BARS - _WARMUP               # 355

# --------------------------------------------------------------------- setup


# Bars are dated from the day the Kraken BTC-USD schedule became effective.
# They used to start at epoch 0 (1970), which the Milestone 4 cost registry
# correctly refuses to price — Apex has no point-in-time cost data for 1970,
# and substituting today's fees for a 1970 decision is the look-ahead error
# the registry exists to prevent (Fix 2 §5.2). Nothing about R1-R7 depends on
# the bars' absolute dates; dating them inside the schedule's window is what
# lets the harness exercise the real cost path instead of a stubbed one.
_SCHEDULE_EFFECTIVE_EPOCH = 1_780_185_600.0  # 2026-05-31T00:00:00Z


def _write_fixture(directory: Path, *, seed_offset: float = 0.0,
                   h4_bars: list[dict] | None = None) -> Path:
    """Write both series with their sidecars; return the directory."""
    if h4_bars is None:
        h4_bars = build_h4_bars(_H4_BARS, seed_offset=seed_offset)
    write_two_series(directory, days=_DAYS, h4_bars=h4_bars)
    return directory


def _series_set(directory: Path) -> SeriesSet:
    return SeriesSet.from_paths([directory / "synthetic_1d.csv",
                                 directory / "synthetic_4h.csv"])


def _run_replay(directory: Path, max_events=None) -> list[dict]:
    """The real path, now across two resolutions and under R-TB-3.

    The pipeline's DEFAULT alpha model is back -- `trend_breakout_v1`, which
    reads both `features.daily` and `features.h4`. It can, because both
    resolutions now have a series behind them, each with its own sidecar and
    its own passed spacing check.
    """
    replay = AlignedSeriesReplay(_series_set(directory))
    return ReplayRunner(replay_adapter=replay,
                        pipeline=RuntimePipeline()).run(max_events=max_events)


def _digest(results: list[dict]) -> str:
    blob = json.dumps(results, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _first_divergence(a: list[dict], b: list[dict]) -> int | None:
    for i in range(min(len(a), len(b))):
        if json.dumps(a[i], sort_keys=True, default=str) != json.dumps(
            b[i], sort_keys=True, default=str
        ):
            return i
    if len(a) != len(b):
        return min(len(a), len(b))
    return None


_RUNNER_SCRIPT = """
import sys, json, hashlib
from pathlib import Path
from adaptive_apex.replay.aligned_series_replay import AlignedSeriesReplay
from adaptive_apex.replay.replay_runner import ReplayRunner
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.series.series_set import SeriesSet

directory = Path(sys.argv[1])
series = SeriesSet.from_paths([directory / "synthetic_1d.csv",
                               directory / "synthetic_4h.csv"])
runner = ReplayRunner(replay_adapter=AlignedSeriesReplay(series),
                      pipeline=RuntimePipeline())
results = runner.run()
blob = json.dumps(results, sort_keys=True, default=str).encode("utf-8")
print(hashlib.sha256(blob).hexdigest())
"""


def _subprocess_digest(script_path: Path, fixture_dir: Path) -> str:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT)

    proc = subprocess.run(
        [sys.executable, str(script_path), str(fixture_dir)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )
    return proc.stdout.strip()


# ------------------------------------------------------------------ R1 / R2


def test_r1_same_process_twice_identical_digest(tmp_path):
    _write_fixture(tmp_path)

    results_a = _run_replay(tmp_path)
    results_b = _run_replay(tmp_path)

    assert len(results_a) == len(results_b) == _EXPECTED_RESULTS
    assert _digest(results_a) == _digest(results_b)


def test_r2_separate_process_identical_digest(tmp_path):
    fixture = tmp_path / "series"
    fixture.mkdir()
    _write_fixture(fixture)

    script_path = tmp_path / "run_replay.py"
    script_path.write_text(_RUNNER_SCRIPT, encoding="utf-8")

    digest_process_1 = _subprocess_digest(script_path, fixture)
    digest_process_2 = _subprocess_digest(script_path, fixture)
    digest_in_process = _digest(_run_replay(fixture))

    # Separate interpreter invocations get their own randomized hash seed
    # (PYTHONHASHSEED is unset in this repo) — matching digests across
    # processes is what catches hash-randomization-driven divergence.
    assert digest_process_1 == digest_process_2 == digest_in_process


# --------------------------------------------------------------------- R3


_REPLAY_PATH_MODULES = [
    "adaptive_apex/replay/csv_replay_adapter.py",
    "adaptive_apex/replay/replay_runner.py",
    "adaptive_apex/replay/replay_feature_enricher.py",
    # Added 2026-08-14: alignment decides WHICH bars a decision sees, so a
    # wall-clock read here would change the visible set between two runs of
    # one input -- the sharpest way this harness could be defeated.
    "adaptive_apex/replay/aligned_series_replay.py",
    "adaptive_apex/series/alignment.py",
    "adaptive_apex/series/provenance.py",
    "adaptive_apex/runtime/pipeline.py",
    "adaptive_apex/features/engine.py",
    "adaptive_apex/features/daily.py",
    "adaptive_apex/features/h4.py",
    "adaptive_apex/features/execution.py",
    "adaptive_apex/execution/cost_model.py",
    # Milestone 4: the cost registry resolves point-in-time against a
    # threaded `as_of`, so a wall-clock read here would silently price every
    # historical decision at today's schedule.
    "adaptive_apex/execution/cost_registry.py",
    "adaptive_apex/runtime/economics.py",
    "adaptive_apex/runtime/kernel.py",
    # Milestone 6: the kernel resolves authority against this on every
    # decision. A clock read here would make a replayed decision resolve
    # against today's governance position rather than the one that applied.
    "adaptive_apex/governance/authority.py",
    "adaptive_apex/compliance/sharia.py",
    "adaptive_apex/alpha/trend_breakout_v1.py",
    "adaptive_apex/alpha/mean_reversion_v2.py",
    "adaptive_apex/alpha/ema_regime_v3.py",
]

_WALL_CLOCK_TOKENS = ("datetime.now(", "time.time()", "date.today(")


def test_r3_replay_decision_path_reads_no_wall_clock():
    offenders = []
    for rel_path in _REPLAY_PATH_MODULES:
        source = (REPO_ROOT / rel_path).read_text(encoding="utf-8")
        if any(token in source for token in _WALL_CLOCK_TOKENS):
            offenders.append(rel_path)

    assert not offenders, f"wall-clock read found in replay decision path: {offenders}"


def test_r3_replay_digest_unaffected_by_shifted_wall_clock(tmp_path, monkeypatch):
    _write_fixture(tmp_path)

    baseline = _digest(_run_replay(tmp_path))

    real_now = time.time()
    monkeypatch.setattr(time, "time", lambda: real_now + 7 * 86_400)  # a week later

    shifted = _digest(_run_replay(tmp_path))

    assert shifted == baseline


# --------------------------------------------------------------------- R4


def test_r4_replay_completes_with_network_disabled(tmp_path, monkeypatch):
    def _blocked(*args, **kwargs):
        raise AssertionError("replay path attempted a network connection")

    monkeypatch.setattr(socket.socket, "connect", _blocked)
    monkeypatch.setattr(socket, "create_connection", _blocked)

    _write_fixture(tmp_path)

    results = _run_replay(tmp_path)

    assert len(results) == _EXPECTED_RESULTS


# --------------------------------------------------------------------- R5


def test_r5_different_input_produces_different_digest(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    _write_fixture(a, seed_offset=0.0)
    _write_fixture(b, seed_offset=3.7)

    digest_a = _digest(_run_replay(a))
    digest_b = _digest(_run_replay(b))

    assert digest_a != digest_b


# --------------------------------------------------------------------- R6


#: The perturbation R6 applies, in price units.
#:
#: R1 — BASIS: **the fixture's own quantum, not a searched magnitude.** Prices
#: are written to two decimals, so one cent is the smallest alteration the
#: fixture can express at all; there is no smaller number to try. Using the
#: quantum rather than a tuned figure means R6 asserts the strongest claim the
#: fixture supports — "any expressible change is localised" — instead of a
#: threshold someone chose.
#:
#: MEASURED against this fixture, 2026-08-14, altering 4-hour bar 155
#: (close 32741.30) and reading the first divergence in the serialized results:
#:
#:     0.01 (0.00003%) -> 150     0.50 (0.0015%) -> 150     100 (0.31%) -> 150
#:     0.05 (0.00015%) -> 150     1.00 (0.0031%) -> 150     250 (0.76%) -> 150
#:     0.10 (0.00031%) -> 150     25.0 (0.076%)  -> 150     500 (1.53%) -> 150
#:
#: Every magnitude localises at the correct index, down to the quantum. The
#: daily-only harness could not do this below 2500 (8.6%).
_R6_PERTURBATION = 0.01


def test_r6_one_input_value_altered_detected_at_correct_index(tmp_path):
    """R6 RESTORED, AND BEYOND ITS ORIGINAL SENSITIVITY.

    **0.9% before the fabrication was removed → 8.6% after → 0.00003% now.**

    The mechanism is not subtle, and naming it matters more than the number:
    `trend_breakout_v1.diagnose` puts `breakout_distance_bps` — a CONTINUOUS
    4-hour quantity — into `alpha_diagnostics`, which is serialized into every
    result. The daily-only substitute (`EmaRegimeV3`) has no `diagnose` at
    all, so `alpha_diagnostics` was `None` on every event and the only
    price-dependent observable left was a threshold decision. THAT is why the
    threshold moved, and why a second real series moves it back.

    The restoration is not the fabrication returning. The 4-hour series is a
    genuinely separate file with its own sidecar and its own passed spacing
    check; the daily series is its true OHLCV aggregate, so a daily high is
    the max of six 4-hour highs rather than a copy of one close.

    THE ALTERATION IS ONE VALUE IN THE GENERATING SERIES, and the daily file
    is re-aggregated from it — which is how a real intraday correction
    propagates. Leaving the daily file untouched would have made the two
    series mutually inconsistent, which is a fixture defect, not a sharper
    test.
    """
    bars_a = build_h4_bars(_H4_BARS)
    result_index = 150
    alter_bar = result_index + _WARMUP          # 4-hour bar 155
    bars_b = [dict(b) for b in bars_a]
    bars_b[alter_bar] = dict(
        bars_b[alter_bar],
        close=round(bars_b[alter_bar]["close"] + _R6_PERTURBATION, 2),
    )
    assert bars_b[alter_bar]["close"] != bars_a[alter_bar]["close"], (
        "the perturbation vanished in rounding — R6 would then be comparing "
        "two identical inputs and passing vacuously")

    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    _write_fixture(a, h4_bars=bars_a)
    _write_fixture(b, h4_bars=bars_b)

    results_a = _run_replay(a)
    results_b = _run_replay(b)

    divergence = _first_divergence(results_a, results_b)

    assert divergence == result_index


# --------------------------------------------------------------------- R7


def test_r7_different_input_count_detected(tmp_path):
    _write_fixture(tmp_path)

    results_full = _run_replay(tmp_path)
    results_truncated = _run_replay(tmp_path, max_events=200)

    assert len(results_full) == _EXPECTED_RESULTS
    assert len(results_truncated) == 200

    divergence = _first_divergence(results_full, results_truncated)

    assert divergence == 200


# ------------------------------------------------------------- alpha audit


_ALPHA_MODULE_PATHS = [
    "adaptive_apex/alpha/trend_breakout_v1.py",
    "adaptive_apex/alpha/mean_reversion_v2.py",
    "adaptive_apex/alpha/ema_regime_v3.py",
]

_RANDOMNESS_TOKENS = (
    "import random",
    "numpy.random",
    "np.random",
    "secrets.",
    "uuid.uuid4",
)


def test_alpha_models_have_no_unseeded_randomness():
    offenders = []
    for rel_path in _ALPHA_MODULE_PATHS:
        source = (REPO_ROOT / rel_path).read_text(encoding="utf-8")
        if any(token in source for token in _RANDOMNESS_TOKENS):
            offenders.append(rel_path)

    assert not offenders, f"unseeded randomness found in alpha models: {offenders}"
