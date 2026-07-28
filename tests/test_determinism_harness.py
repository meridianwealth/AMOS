"""
R1-R7 determinism acceptance harness, ported from the reference
stage0/replay_harness.py's REPLAY_ACCEPTANCE table against Apex's real
replay path: CSVReplayAdapter -> ReplayRunner -> RuntimePipeline (no
FakePipeline/stub anywhere in this file).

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

from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.replay.replay_runner import ReplayRunner
from adaptive_apex.runtime.pipeline import RuntimePipeline

REPO_ROOT = Path(__file__).resolve().parents[1]


# --------------------------------------------------------------------- setup


# Bars are dated from the day the Kraken BTC-USD schedule became effective.
# They used to start at epoch 0 (1970), which the Milestone 4 cost registry
# correctly refuses to price — Apex has no point-in-time cost data for 1970,
# and substituting today's fees for a 1970 decision is the look-ahead error
# the registry exists to prevent (Fix 2 §5.2). Nothing about R1-R7 depends on
# the bars' absolute dates; dating them inside the schedule's window is what
# lets the harness exercise the real cost path instead of a stubbed one.
_SCHEDULE_EFFECTIVE_EPOCH = 1_780_185_600.0  # 2026-05-31T00:00:00Z


def _build_bars(n: int, seed_offset: float = 0.0) -> list[dict]:
    """Procedurally generated OHLCV series. Deterministic (pure function of
    index), not randomly sampled — a fixed csv fixture would be equally
    valid, this just avoids checking a large file into the repo."""
    bars = []
    for i in range(n):
        price = 30_000.0 + 4_000.0 * math.sin((i + seed_offset) / 15.0) + i * 8.0
        bars.append(
            {
                "ts": _SCHEDULE_EFFECTIVE_EPOCH + float(i * 86_400),
                "open": round(price * 0.995, 2),
                "high": round(price * 1.01, 2),
                "low": round(price * 0.99, 2),
                "close": round(price, 2),
                "volume": round(1_000.0 + 50.0 * (i % 7), 2),
            }
        )
    return bars


def _write_csv(path: Path, bars: list[dict]) -> None:
    lines = ["ts,open,high,low,close,volume"]
    for b in bars:
        lines.append(
            f"{b['ts']},{b['open']},{b['high']},{b['low']},{b['close']},{b['volume']}"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _run_replay(csv_path: Path, max_events: int | None = None) -> list[dict]:
    adapter = CSVReplayAdapter(str(csv_path))
    runner = ReplayRunner(replay_adapter=adapter, pipeline=RuntimePipeline())
    return runner.run(max_events=max_events)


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
from adaptive_apex.replay.csv_replay_adapter import CSVReplayAdapter
from adaptive_apex.replay.replay_runner import ReplayRunner
from adaptive_apex.runtime.pipeline import RuntimePipeline

adapter = CSVReplayAdapter(sys.argv[1])
runner = ReplayRunner(replay_adapter=adapter, pipeline=RuntimePipeline())
results = runner.run()
blob = json.dumps(results, sort_keys=True, default=str).encode("utf-8")
print(hashlib.sha256(blob).hexdigest())
"""


def _subprocess_digest(script_path: Path, csv_path: Path) -> str:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT)

    proc = subprocess.run(
        [sys.executable, str(script_path), str(csv_path)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )
    return proc.stdout.strip()


# ------------------------------------------------------------------ R1 / R2


def test_r1_same_process_twice_identical_digest(tmp_path):
    csv_path = tmp_path / "bars.csv"
    _write_csv(csv_path, _build_bars(220))

    results_a = _run_replay(csv_path)
    results_b = _run_replay(csv_path)

    assert len(results_a) == len(results_b) == 220
    assert _digest(results_a) == _digest(results_b)


def test_r2_separate_process_identical_digest(tmp_path):
    csv_path = tmp_path / "bars.csv"
    _write_csv(csv_path, _build_bars(220))

    script_path = tmp_path / "run_replay.py"
    script_path.write_text(_RUNNER_SCRIPT, encoding="utf-8")

    digest_process_1 = _subprocess_digest(script_path, csv_path)
    digest_process_2 = _subprocess_digest(script_path, csv_path)
    digest_in_process = _digest(_run_replay(csv_path))

    # Separate interpreter invocations get their own randomized hash seed
    # (PYTHONHASHSEED is unset in this repo) — matching digests across
    # processes is what catches hash-randomization-driven divergence.
    assert digest_process_1 == digest_process_2 == digest_in_process


# --------------------------------------------------------------------- R3


_REPLAY_PATH_MODULES = [
    "adaptive_apex/replay/csv_replay_adapter.py",
    "adaptive_apex/replay/replay_runner.py",
    "adaptive_apex/replay/replay_feature_enricher.py",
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
    csv_path = tmp_path / "bars.csv"
    _write_csv(csv_path, _build_bars(220))

    baseline = _digest(_run_replay(csv_path))

    real_now = time.time()
    monkeypatch.setattr(time, "time", lambda: real_now + 7 * 86_400)  # a week later

    shifted = _digest(_run_replay(csv_path))

    assert shifted == baseline


# --------------------------------------------------------------------- R4


def test_r4_replay_completes_with_network_disabled(tmp_path, monkeypatch):
    def _blocked(*args, **kwargs):
        raise AssertionError("replay path attempted a network connection")

    monkeypatch.setattr(socket.socket, "connect", _blocked)
    monkeypatch.setattr(socket, "create_connection", _blocked)

    csv_path = tmp_path / "bars.csv"
    _write_csv(csv_path, _build_bars(220))

    results = _run_replay(csv_path)

    assert len(results) == 220


# --------------------------------------------------------------------- R5


def test_r5_different_input_produces_different_digest(tmp_path):
    csv_a = tmp_path / "bars_a.csv"
    csv_b = tmp_path / "bars_b.csv"
    _write_csv(csv_a, _build_bars(220, seed_offset=0.0))
    _write_csv(csv_b, _build_bars(220, seed_offset=3.7))

    digest_a = _digest(_run_replay(csv_a))
    digest_b = _digest(_run_replay(csv_b))

    assert digest_a != digest_b


# --------------------------------------------------------------------- R6


def test_r6_one_input_value_altered_detected_at_correct_index(tmp_path):
    bars_a = _build_bars(220)
    alter_index = 150
    bars_b = [dict(b) for b in bars_a]
    bars_b[alter_index] = dict(
        bars_b[alter_index], close=bars_b[alter_index]["close"] + 250.0
    )

    csv_a = tmp_path / "bars_a.csv"
    csv_b = tmp_path / "bars_b.csv"
    _write_csv(csv_a, bars_a)
    _write_csv(csv_b, bars_b)

    results_a = _run_replay(csv_a)
    results_b = _run_replay(csv_b)

    divergence = _first_divergence(results_a, results_b)

    assert divergence == alter_index


# --------------------------------------------------------------------- R7


def test_r7_different_input_count_detected(tmp_path):
    csv_path = tmp_path / "bars.csv"
    _write_csv(csv_path, _build_bars(220))

    results_full = _run_replay(csv_path)
    results_truncated = _run_replay(csv_path, max_events=200)

    assert len(results_full) == 220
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
