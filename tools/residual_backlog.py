"""RESIDUAL BACKLOG — count the settled fault-log rows that declare no residual, and append, after a row is
read, the declaration its reading supports (F345 / CL-1459, session A13, 2026-12-22).

    py -3.14 tools/residual_backlog.py census  [--vault DIR] [--ids] [--rev HEAD]
    py -3.14 tools/residual_backlog.py declare --on YYYY-MM-DD [--by SESSION] [--vault DIR]
                                               (--row CL-n --residual none|CL-a[,CL-b] --basis TEXT
                                                | --batch FILE.tsv)
                                               [--write --blob-out FILE]

THE GAP (`research/R-CL1459-settled-residual-backlog.md`, Gap). CL-1223's guard
(`adaptive_apex/governance/register_schema.py` `settling_breaches`) asks a row for its residual at the commit
that SETTLES it, and "reads transitions only, so no inherited row can refuse". The rows settled before the
guard landed are never asked again: on 2026-12-22, 1,216 of the fault log's 1,328 settled rows carried no
declaration (811 of the 811 settled since 2026-11-01), and about 15% of settlings state remaining work. Their
remaining work reads finished to every first-word reader, and nothing records which of them were read.

THE MECHANISM. `census` prints `register_schema.undeclared_settled`, the backlog, so a reading's progress is
counted and a regrowth is visible. `declare` APPENDS to a settled row's Status cell one dated, signed note:

    *Dated note 2026-12-22 (A13, backlog read, F345 / CL-1459):* Residual: none. Basis: <evidence>.

in the guard's own grammar (`Residual: none` or `Residual: CL-n[, CL-m]`), read back through the guard's own
reader before anything is written. A residual not yet logged goes through the door (`tools/log_fault.py`)
FIRST; the carrier must then read OPEN in the text that lands. The cell is appended to, never rewritten (S6).

What it does that a check need not (R3): it refuses a declaration the guard's reader would not read (a stray
non-grammar `Residual:` in the cell, a settled or absent carrier, a row carrying itself), it refuses a basis
that names no evidence (R1: a file, a commit, an addendum or a row), and it writes the HEAD-plus-mine blob the
commit route lands, so a peer's uncommitted lines in the same file are never carried into this commit.

THE WRITE. Under the fault door's lock (`fault_intake.door_lock`, the one lock the door's row inserts take),
the working copy and `git show HEAD:` are each read once; the declaration is built on each; the blob goes to
`--blob-out` for `tools/safe_commit.py --repo <vault> --blob 05-build/open-items.md=<blob> --base <head>`,
and the working copy is replaced durably (bytes built before the open; `runtime/durable_replace.py`). A
working copy that moved while the lock was held is refused, never merged. Line endings are kept as found.

STATED LIMITS. The declaration is the reader's judgement and is forced, not proven (the guard's own limit,
Herzig 2013 in R-CL946 section 44, NOT USED here pending full text): the census says which rows were READ, not
that each reading is right. The tool does not read the row; a session does, against the code and the record.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

_REPO = Path(__file__).resolve().parents[1]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from adaptive_apex.governance import register_schema as RS  # noqa: E402

#: Who wrote the note and why, inside the note's lead (the row and cluster this tool is the build of).
NOTE_TAG = "backlog read, F345 / CL-1459"

#: A basis names its evidence (R1): a backticked path or name, a commit, an addendum, a row or ruling id,
#: or a path. "it is fine" names nothing.
_EVIDENCE = re.compile(r"`[^`]+`|\b[0-9a-f]{7,40}\b|\baddendum\s+\d+|\b(?:R-)?CL-?\d+\b|[\w.-]+/[\w./-]+")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_ID = re.compile(r"CL-\d+")


class DeclareRefused(ValueError):
    """Nothing is written: the declaration would not read, or would not land, as declared."""


@dataclass(frozen=True)
class Decl:
    row: str
    residual: Tuple[str, ...]           #: () is `Residual: none`
    basis: str


def parse_residual(s: str) -> Tuple[str, ...]:
    s = (s or "").strip()
    if s.lower() == "none":
        return ()
    ids = tuple(t.strip().upper() for t in s.split(","))
    if not ids or not all(_ID.fullmatch(i) for i in ids):
        raise DeclareRefused(f"residual {s!r} is not `none` or `CL-n[, CL-m ...]`")
    return ids


def read_batch(path) -> List[Decl]:
    """`row<TAB>residual<TAB>basis` per line; `#` lines and blank lines are skipped."""
    out: List[Decl] = []
    for n, line in enumerate(Path(path).read_bytes().decode("utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 3:
            raise DeclareRefused(f"{path}:{n}: {len(parts)} fields, expected row, residual, basis")
        out.append(Decl(parts[0].strip().upper(), parse_residual(parts[1]), parts[2].strip()))
    return out


def _decl_text(ids: Sequence[str]) -> str:
    return ", ".join(ids) if ids else "none"


def note(d: Decl, *, on: str, by: str) -> str:
    return (f" *Dated note {on} ({by}, {NOTE_TAG}):* Residual: {_decl_text(d.residual)}."
            f" Basis: {d.basis.strip().rstrip('.')}.")


def _check_basis(b: str) -> None:
    if not b.strip():
        raise DeclareRefused("a declaration names its basis (R1: never blank)")
    if "|" in b:
        raise DeclareRefused("the basis carries a pipe, which would break the row")
    if "\n" in b or "\r" in b:
        raise DeclareRefused("the basis carries a newline, which would break the row")
    if "~~" in b:
        raise DeclareRefused("the basis carries a strike (~~), which every reader removes")
    if "Residual:" in b:
        raise DeclareRefused("the basis carries `Residual:`; one declaration per note")
    if not _EVIDENCE.search(b):
        raise DeclareRefused(f"the basis {b!r} names no evidence (a backticked file, a commit, an "
                             f"addendum or a row id)")


def declare_text(text: str, decls: Sequence[Decl], *, on: str, by: str) -> str:
    """`text` with each row's note appended to its Status cell, or `DeclareRefused`. Pure: reads no clock and
    no file. Every check reads `text` as it would land."""
    from adaptive_apex.governance.id_registry import FAULT_LOG_SITE
    from adaptive_apex.governance.red_routing import _STRUCK_SPAN, row_reads_open
    if not _DATE.fullmatch(on or ""):
        raise DeclareRefused(f"the note's date {on!r} is not YYYY-MM-DD")
    try:
        _dt.date.fromisoformat(on)
    except ValueError as e:
        raise DeclareRefused(f"the note's date {on!r} is not a date ({e})") from e
    if not (by or "").strip() or "|" in by or "~~" in by:
        raise DeclareRefused("the note is signed by a session (no pipe, no strike)")
    if FAULT_LOG_SITE.header[-1] != "Status":
        raise DeclareRefused("the fault log's last column is not Status; an append would land elsewhere")
    seen = [d.row for d in decls]
    twice = sorted({r for r in seen if seen.count(r) > 1})
    if twice:
        raise DeclareRefused(f"{', '.join(twice)} named twice in one batch")
    rows = RS._fault_rows(text)
    lines = text.split("\n")
    for d in decls:
        prefix = f"| **{d.row}** |"
        hits = [i for i, l in enumerate(lines) if l.startswith(prefix)]
        if len(hits) != 1 or d.row not in rows:
            raise DeclareRefused(f"{d.row}: {len(hits)} lines open {prefix!r}, expected exactly one "
                                 f"fault-log row")
        row = rows[d.row]
        if row_reads_open(row):
            raise DeclareRefused(f"{d.row} reads OPEN; the backlog is settled rows (a settling is the "
                                 f"guard's to read at its commit)")
        status = row.cell("Status")
        if RS.residual_declaration(status) is not None:
            raise DeclareRefused(f"{d.row} already declares its residual; append a correction by hand "
                                 f"(strike and date it, S6) if that reading is wrong")
        if "Residual:" in _STRUCK_SPAN.sub("", status):
            raise DeclareRefused(f"{d.row} carries `Residual:` outside the grammar in its live text, so "
                                 f"the guard's reader refuses the whole cell and an appended declaration "
                                 f"would still read undeclared; strike that text by hand (S6) first")
        for c in d.residual:
            if c == d.row:
                raise DeclareRefused(f"{d.row} names itself as its own carrier")
            if c not in rows or not row_reads_open(rows[c]):
                raise DeclareRefused(f"{d.row}: carrier {c} does not read OPEN in the text that lands; "
                                     f"log the residual through tools/log_fault.py first")
        _check_basis(d.basis)
        i = hits[0]
        line = lines[i]
        if not line.rstrip("\r").endswith(" |"):
            raise DeclareRefused(f"{d.row}: the row does not end with ' |'; nothing to append to")
        cr = "\r" if line.endswith("\r") else ""
        body = line[: len(line) - len(cr)]
        lines[i] = body[:-2].rstrip() + note(d, on=on, by=by) + " |" + cr
    new = "\n".join(lines)
    after = RS._fault_rows(new)
    for d in decls:
        cell = after[d.row].cell("Status")
        if RS.residual_declaration(cell) != d.residual:
            raise DeclareRefused(f"{d.row}: the guard's reader reads {RS.residual_declaration(cell)!r} "
                                 f"after the append, not {d.residual!r}")
        if row_reads_open(after[d.row]):
            raise DeclareRefused(f"{d.row} would read OPEN after the append")
    a, b = text.split("\n"), new.split("\n")
    named = {f"| **{d.row}** |" for d in decls}
    if len(a) != len(b) or any(x != y and not x.startswith(tuple(named)) for x, y in zip(a, b)):
        raise DeclareRefused("a line other than the named rows would change")
    breaks = RS.regressions(text, new)
    if breaks:
        raise DeclareRefused("the commit route's register checks would refuse: " + "; ".join(breaks))
    return new


# ------------------------------------------------------------------ the vault
def _git(vault: Path, *args) -> bytes:
    from adaptive_apex.governance import git_env as GE
    r = subprocess.run(["git", "-C", str(vault), *args], capture_output=True, env=GE.scrubbed())
    if r.returncode != 0:
        raise DeclareRefused(f"git {' '.join(args[:2])}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout


def _vault(v: Optional[str]) -> Path:
    if v:
        return Path(v)
    from adaptive_apex.governance.vault_path import vault_root
    return vault_root()


def apply(vault, decls: Sequence[Decl], *, on: str, by: str, write: bool,
          blob_out=None, lock=None) -> Dict[str, object]:
    """Build the declaration on the working copy and on HEAD under the door's lock; with `write`, the blob to
    `blob_out` and the working copy durably. The two are built from what each holds; both must pass."""
    from adaptive_apex.governance import fault_intake as FI
    from adaptive_apex.runtime.durable_replace import write_bytes
    vault = Path(vault)
    if write and blob_out is None:
        raise DeclareRefused("--write needs --blob-out: the commit lands the HEAD-plus-mine blob")
    path = vault / RS.REGISTER_PATH
    with FI.door_lock(Path(lock) if lock else FI.DOOR_LOCK):
        stamp = path.stat().st_mtime_ns
        wc = path.read_bytes()
        head = _git(vault, "rev-parse", "HEAD").decode().strip()
        htext = _git(vault, "show", f"{head}:{RS.REGISTER_PATH}").decode("utf-8")
        wc_after = declare_text(wc.decode("utf-8"), decls, on=on, by=by)
        head_after = declare_text(htext, decls, on=on, by=by)
        if write:
            if path.stat().st_mtime_ns != stamp:
                raise DeclareRefused(f"{path.name} changed while the door's lock was held (a writer that "
                                     f"skips the door); nothing written")
            write_bytes(Path(blob_out), head_after.encode("utf-8"))
            write_bytes(path, wc_after.encode("utf-8"))
    return {"rows": [d.row for d in decls], "head": head, "blob": str(blob_out) if write else None,
            "notes": {d.row: note(d, on=on, by=by) for d in decls}}


# ------------------------------------------------------------------ CLI
def _census(args) -> int:
    from adaptive_apex.governance.red_routing import row_reads_open
    vault = _vault(args.vault)
    if args.rev:
        text = _git(vault, "show", f"{args.rev}:{RS.REGISTER_PATH}").decode("utf-8")
    else:
        text = (vault / RS.REGISTER_PATH).read_bytes().decode("utf-8")
    rows = RS._fault_rows(text)
    settled = [r for r in rows.values() if not row_reads_open(r)]
    und = RS.undeclared_settled(text)
    print(f"fault log: {len(rows)} CL rows; settled {len(settled)}, declared {len(settled) - len(und)}, "
          f"undeclared {len(und)} ({args.rev or 'working copy'})")
    if args.ids:
        print(" ".join(und))
    return 0


def _declare(args) -> int:
    if args.batch:
        if args.row or args.residual or args.basis:
            raise DeclareRefused("--batch or --row/--residual/--basis, not both")
        decls = read_batch(args.batch)
    else:
        if not (args.row and args.residual is not None and args.basis is not None):
            raise DeclareRefused("--row, --residual and --basis are each required without --batch")
        decls = [Decl(args.row.strip().upper(), parse_residual(args.residual), args.basis)]
    by = args.by or os.environ.get("AMOS_SESSION", "")
    out = apply(_vault(args.vault), decls, on=args.on, by=by, write=args.write, blob_out=args.blob_out)
    for r, n in out["notes"].items():
        print(f"{r}:{n}")
    if args.write:
        print(f"WRITTEN {len(decls)} row(s) to the working copy; blob {out['blob']} on HEAD {out['head']}. "
              f"Land it: tools/safe_commit.py --repo <vault> --blob {RS.REGISTER_PATH}={out['blob']} "
              f"--base {out['head']}")
    else:
        print(f"DRY RUN: {len(decls)} row(s) conform on the working copy and on HEAD {out['head']}. "
              f"Re-run with --write --blob-out FILE.")
    return 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("census")
    c.add_argument("--vault")
    c.add_argument("--ids", action="store_true")
    c.add_argument("--rev", help="read the register at this vault revision, not the working copy")
    d = sub.add_parser("declare")
    d.add_argument("--vault")
    d.add_argument("--on", required=True, help="the note's date, YYYY-MM-DD (no clock is read)")
    d.add_argument("--by", help="the session signing the note (default AMOS_SESSION)")
    d.add_argument("--row")
    d.add_argument("--residual")
    d.add_argument("--basis")
    d.add_argument("--batch", type=Path)
    d.add_argument("--write", action="store_true")
    d.add_argument("--blob-out", type=Path)
    args = ap.parse_args(argv)
    try:
        return _census(args) if args.cmd == "census" else _declare(args)
    except DeclareRefused as e:
        print(f"REFUSED: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
