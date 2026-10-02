"""I03 HC-STALE-INPUT — is the code reading a dated file the estate has moved on from?

THE GAP, NAMED BEFORE THE BUILD (R3). Three health monitors read the literal
`data/prospecting/universe_u-2026-09-04.json`. The fabric writes a new dated
file every day; on 2026-10-02 the family held 32 members and components 1, 6
and 12 were still grading the September one, GREEN (fault log CL-84, ledger
addendum 496). Nothing in the estate asks whether a dated input named in code
has a NEWER SIBLING on disk. What happened in the absence: the checker watched
a file the estate no longer writes and said it was fine.

WHAT THIS DOES. It reads every string constant in the code roots, keeps the
ones that are a repo path with an ISO date in the file name, and looks beside
each for members of the same family — same folder, same name either side of
the date — carrying a later date. One receipt: AMBER naming each stale literal
with its file and line and the newest sibling, GREEN with the counts it
examined otherwise.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The fix for the three monitors
is a derived path (`MonitorContext.newest`). This is the rule that would have
found them, and it covers every module under the code roots, not the health
package alone — the next hard-coded dated input is caught wherever it is
written.

WHAT IT DOES NOT DO. A date assembled at run time (an f-string) is not a
literal and is not read — that is the correct shape and needs no check. A
dated file with no later sibling is a pin, not a stale input, and is left
alone. A store that is undated and simply stopped being refreshed is a
different fault and is not this module's.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
"""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .ledger import CheckReceipt

CODE_ROOTS = ("adaptive_apex", "scripts", "tools")
QUESTION_ID = "HC.stale_input"

#: A repo path whose FILE NAME carries an ISO date and a data suffix.
_DATED_PATH = re.compile(
    r"^(?P<folder>(?:[\w.-]+/)+)(?P<pre>[\w.-]*?)(?P<date>\d{4}-\d{2}-\d{2})"
    r"(?P<post>[\w.-]*\.(?:json|jsonl|csv|yaml|yml|parquet))$")


def dated_literals(repo_root, roots: Sequence[str] = CODE_ROOTS
                   ) -> Tuple[List[Tuple[str, int, str]], int]:
    """(file, line, literal) for every dated path literal, and files read."""
    repo = Path(repo_root)
    out, n_files = [], 0
    for base in roots:
        folder = repo / base
        if not folder.is_dir():
            continue
        for path in sorted(folder.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue
            n_files += 1
            rel = path.relative_to(repo).as_posix()
            for node in ast.walk(tree):
                if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                        and _DATED_PATH.match(node.value.replace("\\", "/"))):
                    out.append((rel, node.lineno, node.value.replace("\\", "/")))
    return out, n_files


def newer_siblings(repo_root, literal: str) -> List[str]:
    """Members of the literal's family with a LATER date, oldest first."""
    m = _DATED_PATH.match(literal)
    if not m:
        return []
    folder = Path(repo_root) / m.group("folder")
    if not folder.is_dir():
        return []
    pre, post, date = m.group("pre"), m.group("post"), m.group("date")
    later = []
    for name in os.listdir(folder):
        if (name.startswith(pre) and name.endswith(post)
                and len(name) == len(pre) + 10 + len(post)):
            mid = name[len(pre):len(pre) + 10]
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", mid) and mid > date:
                later.append(name)
    return sorted(later)


def stale_input_receipt(run_on: str, repo_root=".",
                        roots: Sequence[str] = CODE_ROOTS
                        ) -> Tuple[CheckReceipt, List[Dict[str, object]]]:
    literals, n_files = dated_literals(repo_root, roots)
    stale: List[Dict[str, object]] = []
    for rel, line, lit in literals:
        later = newer_siblings(repo_root, lit)
        if later:
            stale.append({"file": rel, "line": line, "literal": lit,
                          "newer": len(later), "newest": later[-1]})
    if stale:
        shown = "; ".join(
            f"{s['file']}:{s['line']} reads {s['literal']} — {s['newer']} newer "
            f"in its family, newest {s['newest']}" for s in stale[:6])
        more = f" (+{len(stale) - 6} more)" if len(stale) > 6 else ""
        outcome, detail = "AMBER", (
            f"{len(stale)} dated input(s) named in code have a newer sibling "
            f"on disk: {shown}{more}")
    else:
        outcome, detail = "GREEN", (
            f"no dated path literal has a newer sibling ({len(literals)} "
            f"dated literal(s) in {n_files} files read)")
    return CheckReceipt(
        run_on=run_on, checker="GROUNDED", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"string constants under {'/'.join(roots)}; "
                    f"{len(literals)} dated, {n_files} files",
        detail=detail), stale
