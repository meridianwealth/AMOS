"""CL-1223 D3 step 4 measurement (session A9, F257, 2026-12-14): how often a fault-log row is SETTLED in a vault commit.

Read-only. For every vault commit that touched `05-build/open-items.md` since --since (first parent only), reads the
register at the commit and at its first parent with `git show`, parses the fault-log table
(`id_registry.FAULT_LOG_SITE`, the register's own parser), and lists each TRANSITION: a row whose Status reads OPEN at
the parent (`red_routing.row_reads_open`, the readers' reading) and settled at the commit. A row new in the commit is
not a transition. For each it prints the date, the commit, the row and the first 200 characters of the new Status, with
struck text removed, so the transitions can be labelled by hand (residual or none) BEFORE any guard is scored on them.

Git runs with `git_env.scrubbed()` in the vault root (`vault_path.vault_root()`), reading committed objects only.

Usage: py -3.14 research/measure_cl1223_settlings.py [--since 2026-11-01] > research/cl946/cl1223_settlings.txt
"""
from __future__ import annotations

import argparse
import collections
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance.id_registry import FAULT_LOG_SITE, _parse_table_site  # noqa: E402
from adaptive_apex.governance.red_routing import _STRUCK_SPAN, row_reads_open  # noqa: E402
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402

REG = "05-build/open-items.md"


def _git(vault: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(vault), env=git_env.scrubbed(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def _rows(text: str) -> dict:
    out = {}
    for i in _parse_table_site(text, FAULT_LOG_SITE):
        if i.qualified.startswith("CL-") and i.qualified not in out:
            out[i.qualified] = i
    return out


def _show(vault: Path, rev: str):
    try:
        return _git(vault, "show", f"{rev}:{REG}")
    except RuntimeError:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--since", default="2026-11-01")
    a = ap.parse_args()
    vault = Path(vault_root())
    log = _git(vault, "log", "--first-parent", "--reverse", f"--since={a.since}", "--format=%H %P %cI", "--", REG)
    commits = [ln.split() for ln in log.splitlines() if ln.strip()]
    per_day, lines, n = collections.Counter(), [], 0
    cache = {}
    for parts in commits:
        sha, parent, when = parts[0], (parts[1] if len(parts) > 2 else None), parts[-1]
        if parent is None:
            continue
        before = cache.pop(parent, None)
        if before is None:
            t = _show(vault, parent)
            before = _rows(t) if t else {}
        t = _show(vault, sha)
        after = _rows(t) if t else {}
        cache[sha] = after
        for q, row in after.items():
            old = before.get(q)
            if old is None or not row_reads_open(old) or row_reads_open(row):
                continue
            n += 1
            per_day[when[:10]] += 1
            try:
                status = " ".join(_STRUCK_SPAN.sub("", row.cell("Status") or "").split())
            except Exception as e:                       # noqa: BLE001 - printed, not hidden
                status = f"<unreadable: {e!r}>"
            lines.append(f"{when[:16]}\t{sha[:8]}\t{q}\t{status[:200]}")
    print(f"vault commits touching {REG} since {a.since} (first parent): {len(commits)}")
    print(f"settling transitions (OPEN at parent, settled at commit): {n}")
    days = sorted(per_day)
    if days:
        vals = [per_day[d] for d in days]
        print(f"days with a settling: {len(days)}; per such day max {max(vals)}, median {sorted(vals)[len(vals) // 2]}")
    print()
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
