"""The nightly's attribute calls on its own objects must resolve. Added
2026-10-03 after the benchmark's control run crashed at step 1 on
``ledger.receipts()`` — HarnessLedger has ``receipts()``; no test executes the
nightly's main, so the typo shipped (I10, addendum 523) and the benchmark,
not the suite, found it. This pins the cheap half: every ``ledger.X(``,
``ladder.X(`` and ``board.X(`` in the runner names a real attribute.
"""

from __future__ import annotations

import re
from pathlib import Path

from adaptive_apex.health.authority import AuthorityLadder
from adaptive_apex.health.checkers.grounded import HaltBoard
from adaptive_apex.health.ledger import HarnessLedger

REPO = Path(__file__).resolve().parents[1]
OBJECTS = {"ledger": HarnessLedger, "ladder": AuthorityLadder, "board": HaltBoard}


def test_every_attribute_the_nightly_calls_on_its_objects_exists():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    missing = []
    for name, cls in OBJECTS.items():
        for attr in set(re.findall(rf"\b{name}\.([A-Za-z_]\w*)\s*\(", src)):
            if not hasattr(cls, attr):
                missing.append(f"{name}.{attr}")
    assert missing == [], f"the nightly calls attributes that do not exist: {missing}"
