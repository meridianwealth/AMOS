"""A FAULT ROW'S CLASS MAY NOT LAND BEFORE ITS VAULT ROW (F140 / CL-678; pre-registration E5 in
`research/R-F140-rerun-pin-and-env-label.md`).

The fault door (`tools/log_fault.py`) writes a vault row and its `FAULT_CLASS` line in one act, but the vault and the
code are two repositories, so they land as two commits. The class census
(`tests/test_health_benchmark.py` `test_every_logged_fault_has_a_class_and_no_class_is_invented`) reads rows at the
ratchet pin and classes against the vault it is given:
  * the VAULT row first: the row is not at the pin and owes no class yet, so the census stays green;
  * the CODE class first: a close reading the committed vault sees a class for a row not in the log, so it reads RED
    (F155 -49, A3's CL-663 slip).
The order is the whole defect, and it is decidable at the code commit: this module names every class that commit
ADDS whose row the vault has not COMMITTED, and `tools/safe_commit.py` refuses it.

Fails OPEN: a vault it cannot read refuses nothing and says so; the census stays the backstop.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Callable, List, Optional, Set

BENCHMARK = "adaptive_apex/health/benchmark.py"
REGISTER = "05-build/open-items.md"
_KEY = re.compile(r'^\s*"(CL-\d+)"\s*:', re.M)
_ROW = re.compile(r"(?m)^\| \*{0,2}(CL-\d+)\*{0,2} \|")


def class_keys(text: Optional[str]) -> Set[str]:
    """The keys of the `FAULT_CLASS` dict literal in a benchmark source, read by its AST (a line regex
    under-counted: 613 of 675 on 2026-11-12, because some entries share a line). An unparseable source reads
    as the line regex, the conservative direction for a NEW key."""
    import ast
    if not text:
        return set()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set(_KEY.findall(text))
    for st in tree.body:
        target = st.targets[0] if isinstance(st, ast.Assign) and len(st.targets) == 1 else \
            st.target if isinstance(st, ast.AnnAssign) else None
        if isinstance(target, ast.Name) and target.id == "FAULT_CLASS" and isinstance(st.value, ast.Dict):
            return {k.value for k in st.value.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)}
    return set(_KEY.findall(text))


def missing_rows(head_text: Optional[str], new_text: Optional[str], vault_rows: Set[str]) -> List[str]:
    """Pure: the classes the new text ADDS against HEAD whose row the committed vault lacks."""
    return sorted(class_keys(new_text) - class_keys(head_text) - vault_rows, key=lambda k: int(k.split("-")[1]))


def committed_vault_rows(vault: Optional[Path] = None) -> Set[str]:
    """The fault ids the vault's HEAD holds as rows. Raises when the vault cannot be read."""
    from adaptive_apex.governance import vault_path as VP
    root = Path(vault) if vault is not None else VP.vault_root()
    r = subprocess.run(["git", "-C", str(root), "show", f"HEAD:{REGISTER}"], capture_output=True)
    if r.returncode != 0:
        raise OSError(r.stderr.decode("utf-8", errors="replace").strip() or "git show failed")
    return set(_ROW.findall(r.stdout.decode("utf-8", errors="replace")))


def class_order_reasons(texts: dict, head_text: Optional[str],
                        rows: Optional[Callable[[], Set[str]]] = None) -> List[str]:
    """The refusals for one estate commit: `texts` is {path: the text it lands}; `head_text` is HEAD's benchmark."""
    if BENCHMARK not in texts:
        return []
    new = texts[BENCHMARK]
    if not class_keys(new) - class_keys(head_text):
        return []
    try:
        have = (rows or committed_vault_rows)()
    except Exception as exc:                          # noqa: BLE001 - fail open, said
        print(f"  fault class order (CL-678): the vault could not be read ({type(exc).__name__}: {exc}); "
              "not checked")
        return []
    gone = missing_rows(head_text, new, have)
    if not gone:
        return []
    return [f"{BENCHMARK} adds FAULT_CLASS for {', '.join(gone)}, whose vault row is not committed yet: a close "
            f"reading the committed vault would read the class census red (CL-678). Commit the vault row first "
            f"(tools/safe_commit.py --repo <vault> ... {REGISTER}), then this."]
