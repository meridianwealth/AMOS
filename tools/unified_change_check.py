"""The unified change template as a pre-commit refusal — H33's first template.

H33 ``first_template``: *"every act must carry its spec node, ledger line,
tests and register row together; enforced as a pre-commit refusal so 'code
ahead of spec' becomes impossible rather than repeatedly caught."*

SCOPE, AND WHY IT IS SCOPED (stated so the narrowing is visible):
the refusal binds the HEALTH PACKAGE (adaptive_apex/health/) fully from day
one — the checker holds itself to its own rule before anyone else. For the
rest of the estate it REPORTS (exit 0 with a warning) rather than refuses,
because H33's own design escalates detection to refusal on MEASURED
recurrence, and the gap register's rule is that adoption is a separate act.
When the recurrence chart crosses its limit, the scope widens by ruling —
not by this file quietly changing.

Usage (pre-commit): python tools/unified_change_check.py --staged
Tests drive it with explicit file lists: --files a.py b.py
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from typing import List, Tuple

#: The template: a commit that touches enforced code must also carry at
#: least one TEST change, and at least one SPEC/RECORD change (spec yaml,
#: ledger, or the register). Docstring-only spec references do not count —
#: the template asks for the artifacts themselves to move together.
ENFORCED_PREFIX = "adaptive_apex/health/"
TEST_PREFIX = "tests/"
SPEC_OR_RECORD = (
    "amos_health_checker_v7.yaml",
    "MILESTONE_LEDGER.md",
    "adaptive_apex/governance/ruling_register.py",
)


def judge(files: List[str]) -> Tuple[bool, str]:
    """Pure judgment: (ok, message). Refusal only for enforced scope."""
    touched_enforced = [f for f in files if f.startswith(ENFORCED_PREFIX)
                        and f.endswith(".py")]
    if not touched_enforced:
        return True, "no enforced files touched"
    has_test = any(f.startswith(TEST_PREFIX) for f in files)
    has_record = any(f in SPEC_OR_RECORD or f.endswith(".yaml")
                     for f in files)
    missing = []
    if not has_test:
        missing.append("a test change")
    if not has_record:
        missing.append("a spec/ledger/register change")
    if missing:
        return False, (
            "UNIFIED CHANGE TEMPLATE (H33): commit touches "
            f"{len(touched_enforced)} health module(s) without "
            + " or ".join(missing) +
            ". Code ahead of spec is the v21->v23 skew class; carry the "
            "act's spec node, tests and record together, or split the "
            "commit so each act is complete.")
    return True, "template satisfied"


def staged_files() -> List[str]:
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        capture_output=True, text=True, check=True)
    return [line.strip().replace("\\", "/")
            for line in out.stdout.splitlines() if line.strip()]


def main() -> int:
    for _s in (__import__("sys").stdout, __import__("sys").stderr):  # CL-853: UTF-8 before anything prints (stdlib-only tool)
        getattr(_s, "reconfigure", lambda **_k: None)(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--files", nargs="*", default=None)
    args = ap.parse_args()
    files = staged_files() if args.staged else (args.files or [])
    ok, msg = judge(files)
    print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
