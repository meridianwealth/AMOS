"""The registers' shape: check it, snapshot it, and repair a re-render SAFELY.

F46 (CL-146, CL-161). The module is `adaptive_apex/governance/register_shape.py`;
this is the operator's door to it.

    py -3.14 tools/register_shape.py                 # check every site register
    py -3.14 tools/register_shape.py --snapshot      # copy each SOUND register
    py -3.14 tools/register_shape.py --repair        # DRY RUN: what would change
    py -3.14 tools/register_shape.py --repair --write

THE REPAIR, AND WHY IT IS NOT A GIT CHECKOUT. A checkout loses every row
written since the last commit; a split-and-rejoin freezes the damage a writer
did around a bare pipe and leaves the file parsing. This restores ROW BY ROW
from the baselines — the kept snapshots newest first, then the vault's last
commit — with a proof per row, and refuses to write at all if any row is one
it cannot prove. Before it writes it re-reads the file and refuses if the
file changed since it was read (another writer is live), keeps the damaged
copy beside the snapshots as evidence, and proves the result reads SOUND and
parses. Exit status: 0 sound / repaired, 1 not sound, 2 refused.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import gzip
import hashlib
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import register_shape as RS          # noqa: E402
from adaptive_apex.governance.id_registry import BUILD_DIR, DEFAULT_VAULT  # noqa: E402
from adaptive_apex.runtime.durable_replace import replace          # noqa: E402


def _head(vault: Path, register: str) -> str:
    r = subprocess.run(["git", "-C", str(vault), "show", f"HEAD:{'/'.join(BUILD_DIR)}/{register}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


def check(vault: Path) -> int:
    reps, diags = RS.watch(vault)
    bad = 0
    for r in reps:
        print(f"{r.register}: {r.verdict}  ({r.chars:,} chars, {len(r.findings)} tables)")
        if r.verdict != RS.SOUND:
            bad += 1
            print(f"  CAUSE: {r.cause}")
            print(f"  ROUTE: {r.route}")
    for d in diags:
        print(f"  ! {d}")
    return 1 if bad else 0


def _at(vault: Path, spec: str) -> tuple:
    """`REV:PATH` (path relative to the vault) -> (name, text) — an older
    commit as a further baseline, e.g. the version from before a re-render
    was committed, so a row can be restored to its ORIGINAL bytes."""
    rev, _, rel = spec.partition(":")
    r = subprocess.run(["git", "-C", str(vault), "show", f"{rev}:{rel}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"--also {spec}: {r.stderr.strip()}")
    return (f"vault {rev}:{rel}", r.stdout)


def repair(vault: Path, register: str, write: bool, also: tuple = ()) -> int:
    path = vault.joinpath(*BUILD_DIR) / register
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    rep = RS.diagnose(text, register)
    print(f"{register}: {rep.verdict}")
    if rep.verdict == RS.SOUND:
        print("  nothing to repair")
        return 0
    if rep.verdict == RS.UNPARSEABLE:
        print(f"  {rep.cause}\n  no re-render fingerprint: this tool does not guess; {rep.route}")
        return 2
    if rep.verdict == RS.MISSHAPED:
        # F46 / CL-1496: a row with a cell too many has no proof of which pipe
        # was the cell's own, so this tool cannot restore it; it names the rows.
        for m in rep.misshaped:
            print(f"  MIS-SHAPED {m}")
        print(f"  NOT WRITTEN: {rep.route}")
        return 2
    baselines = RS.snapshots(str(REPO), register)
    head = _head(vault, register)
    if head:
        baselines.append(("HEAD (vault last commit)", head))
    baselines.extend(_at(vault, s) for s in also)       # oldest last: least trusted
    print(f"  baselines: {len(baselines)} ({', '.join(n for n, _ in baselines[:3])}"
          f"{' ...' if len(baselines) > 3 else ''})")
    r = RS.restore(text, baselines)
    print(f"  tables restored: {r.tables_restored}; rows: {r.counts()}; "
          f"{len(text):,} -> {len(r.text):,} chars")
    for p in r.refused:
        print(f"  REFUSED line {p.line} {p.row_id}: {p.why}")
    after = RS.diagnose(r.text, register)
    print(f"  after: {after.verdict}" + (f" — {after.cause}" if after.cause else ""))
    if r.refused or after.verdict != RS.SOUND:
        print("  NOT WRITTEN: every row must be proven and the result must read SOUND")
        return 2
    if not write:
        print("  dry run — pass --write to apply")
        return 0
    if path.read_bytes() != raw:
        print("  NOT WRITTEN: the file changed while this ran — another writer is live; "
              "close the editor tab and run again")
        return 2
    keep = REPO / RS.DEFAULT_STORE / register.replace(".md", "")
    keep.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(raw).hexdigest()[:16]
    with gzip.open(keep / f"damaged-{sha}.md.gz", "wb") as fh:
        fh.write(raw)
    tmp = str(path) + f".f46.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write(r.text)
    replace(tmp, str(path))
    print(f"  WRITTEN; the damaged copy is kept as {keep / f'damaged-{sha}.md.gz'}")
    return 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--vault", type=Path, default=DEFAULT_VAULT)
    ap.add_argument("--register", default="open-items.md")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--snapshot", action="store_true")
    g.add_argument("--repair", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--also", action="append", default=[], metavar="REV:PATH",
                    help="a further baseline from an older vault commit (repeatable)")
    a = ap.parse_args(argv)
    if a.snapshot:
        stamp = _dt.datetime.now().isoformat(timespec="seconds")
        for reg, what in RS.snapshot(str(REPO), stamp=stamp, vault=a.vault).items():
            print(f"{reg}: {what}")
        return 0
    if a.repair:
        return repair(a.vault, a.register, a.write, tuple(a.also))
    return check(a.vault)


if __name__ == "__main__":
    raise SystemExit(main())
