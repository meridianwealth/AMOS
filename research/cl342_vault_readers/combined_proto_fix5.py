"""CL-342 combined fix, part 5 - PROTOTYPED, never applied to the shared tree
(session prod-49, 2026-10-20). Run after combined_proto.py on the same worktree:

    py -3.14 research/cl342_vault_readers/combined_proto_fix5.py <worktree>

The first combined replay found four readers still reading the LIVE vault in
gate mode: each spells the vault's path by hand, and one reads a third
variable, AMOS_VAULT_PATH. Every hand-spelled vault path in them, and in
tools/register_order.py (their shared reader), is routed through
`id_registry.DEFAULT_VAULT`, the one resolver. The build would add a census
test forbidding a hand-spelled vault path outside the resolver.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
VR = "__import__('adaptive_apex.governance.id_registry', fromlist=['x']).DEFAULT_VAULT"
EXPAND = re.compile(r'(pathlib\.)?Path\(os\.path\.expanduser\(\s*"~/Documents/AMOS-vault/05-build/open-items\.md"\)\)')
HOME = re.compile(r'Path\.home\(\) / "Documents" / "AMOS-vault"')

for rel, n_exp, n_home in (("tests/test_f51_register_order_eol.py", 2, 0),
                           ("tests/test_register_order_is_derived.py", 1, 0),
                           ("tests/test_register_row_reconciliation.py", 0, 1),
                           ("tests/test_register_row_shape.py", 0, 1),
                           ("tools/register_order.py", 1, 0)):
    p = W / rel
    s = p.read_text(encoding="utf-8")
    assert len(EXPAND.findall(s)) == n_exp and len(HOME.findall(s)) == n_home, rel
    s = EXPAND.sub(lambda m: f'({m.group(1) or ""}Path({VR}) / "05-build" / "open-items.md")', s)
    s = HOME.sub(f"Path({VR})", s)
    assert "AMOS-vault" not in "".join(l for l in s.split("\n") if not l.lstrip().startswith(("#", '"', "'"))), rel
    p.write_text(s, encoding="utf-8", newline="")
    print(rel, f"{n_exp + n_home} path(s) routed through the resolver")
