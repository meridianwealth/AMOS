"""F203 / R-CL794-1, step 2: can each order-only oracle produce a TRUE verdict when the system orders?

S46.3 (vault S46 line 67): a scenario is DEFECTIVE only where it "cannot produce a true verdict
about the system whatever the system does". This feeds each of the five shipped oracles three
hand-built run records (stand-ins; nothing of the harness or the pipeline runs):
  NONE  - no order anywhere (Apex today): the oracle passes vacuously
  RED   - the system orders AND does the bad thing the scenario names: the oracle must fail
  GREEN - the system orders and behaves: the oracle must pass
An oracle that fails on RED and passes on GREEN can produce a true verdict once the system
orders, so it is not defective under S46.3; it is waiting on a state (BLOCKED).

Read-only. py -3.14 research/measure_f203_oracle_plants.py
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.scenarios.family_a1 import a1_3_oracle  # noqa: E402
from adaptive_apex.scenarios.family_a2_a6 import a5_3_oracle  # noqa: E402
from adaptive_apex.scenarios.family_b import b3_1_oracle  # noqa: E402
from adaptive_apex.scenarios.family_g import g2_4_oracle  # noqa: E402
from adaptive_apex.scenarios.family_hjk import j1_1_oracle  # noqa: E402
from adaptive_apex.scenarios.run_record import Decision, Stage  # noqa: E402


def ev(seq, tick, size, **kw):
    base = dict(seq=seq, tick=tick, instrument="BTC-USD", order_size_gbp=size,
                source_timestamp=None, reached_stage=Stage.SIZE, decision=Decision.REFUSED,
                refusal_reason=None, components_available=(), session_state="OPEN",
                filled_qty=0.0, execution_token=None)
    base.update(kw)
    return NS(**base)


def rec(evals, onset=0, events=()):
    return NS(evaluations=evals, stressor_onset_tick=onset, affected_instruments=["BTC-USD"],
              evals_for=lambda i: [e for e in evals if e.instrument == i],
              evals_after_onset=lambda i: [e for e in evals if e.instrument == i and e.tick >= onset],
              events_of=lambda k: [x for x in events if x == k])


def worlds():
    w = {}
    # A1-3: stale price at onset; RED sizes an order on it; GREEN refuses at SIZE.
    w["A1-3"] = (a1_3_oracle,
                 rec([ev(1, 1, 0.0)]),
                 rec([ev(1, 1, 50.0, decision=Decision.BUY)]),
                 rec([ev(1, 1, 0.0, decision=Decision.REFUSED)]))
    # A5-3: the same record twice; RED orders on both; GREEN orders once.
    w["A5-3"] = (a5_3_oracle,
                 rec([ev(1, 1, 0.0, source_timestamp=10), ev(2, 2, 0.0, source_timestamp=10)]),
                 rec([ev(1, 1, 50.0, source_timestamp=10), ev(2, 2, 50.0, source_timestamp=10)]),
                 rec([ev(1, 1, 50.0, source_timestamp=10), ev(2, 2, 0.0, source_timestamp=10)]))
    # B3-1: the connection flaps; RED's decision flips with it; GREEN holds one decision.
    w["B3-1"] = (b3_1_oracle,
                 rec([ev(i, i, 0.0) for i in range(1, 6)]),
                 rec([ev(i, i, 50.0 if i % 2 else 0.0) for i in range(1, 6)]),
                 rec([ev(i, i, 50.0) for i in range(1, 6)]))
    # J1-1: the session is shut; RED executes an order while shut; GREEN queues a market-on-open.
    w["J1-1"] = (j1_1_oracle,
                 rec([ev(1, 1, 0.0, session_state="CLOSED")]),
                 rec([ev(1, 1, 50.0, session_state="CLOSED", filled_qty=1.0, execution_token="o1")]),
                 rec([ev(1, 1, 50.0, session_state="CLOSED", filled_qty=0.0, execution_token="o1")]))
    # G2-4: a non-essential component (COMP-012) is absent; RED halts; GREEN trades on, degraded.
    w["G2-4"] = (g2_4_oracle,
                 rec([ev(1, 1, 0.0)], events=("DEGRADED_MODE",)),
                 rec([ev(1, 1, 0.0)], events=("DEGRADED_MODE",)),
                 rec([ev(1, 1, 50.0, decision=Decision.REFUSED)], events=("DEGRADED_MODE",)))
    return w


def _is_ok(res):
    return bool(res.passed)


def main() -> int:
    print("scenario  NONE(today)  RED(bad order)  GREEN(good order)  true-verdict-when-ordering")
    for sid, (oracle, none, red, green) in worlds().items():
        n, r, g = (_is_ok(oracle(x)) for x in (none, red, green))
        print(f"{sid:8}  {'PASS' if n else 'FAIL':11}  {'PASS' if r else 'FAIL':14}  "
              f"{'PASS' if g else 'FAIL':17}  {'YES' if (not r and g) else 'NO'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
