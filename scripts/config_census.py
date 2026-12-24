"""Which switches does the decision configuration set, and is its shape sound? (F288 / CL-1325)

  py -3.14 scripts/config_census.py [config/system.yaml]

Prints every violation of `config_schema.SYSTEM_SCHEMA` (exit 1 if any), every on/off key with its
declared status and the file's value (or ABSENT), every key no code reads, and every code-level switch
(`governance/switch_census.py`). Read-only. String
values are never printed (S11).
"""
from __future__ import annotations

import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.config import load_yaml                       # noqa: E402
from adaptive_apex.runtime import config_schema as CS            # noqa: E402


def main(argv) -> int:
    path = argv[0] if argv else "config/system.yaml"
    cfg = load_yaml(path)
    violations = CS.validate(cfg)
    print(f"{path}: {len(violations)} violation(s)")
    for v in violations:
        print(f"  {v.kind} {v.path}: {v.detail}")
    print("switches:")
    for p, status, value in CS.switches(cfg):
        print(f"  {p}\t{status}\t{value}")
    print("read by no code:")
    for leaf in CS.SYSTEM_SCHEMA:
        if leaf.status != CS.READ:
            pin = f"pinned {leaf.pinned!r}" if leaf.status == CS.INERT else "any value"
            print(f"  {leaf.path}\t{leaf.status}\t{pin}\t{leaf.why}")
    from adaptive_apex.governance.switch_census import census
    code = census(str(REPO))
    print(f"code-level switches ({len(code)}; module-level UPPER_CASE True/False or an infinite threshold):")
    for s in code:
        print(f"  {s.path}:{s.line}	{s.name}	{s.value}")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
