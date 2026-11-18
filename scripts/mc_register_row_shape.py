r"""L08 `CR-ROW-SHAPE` — does a mis-shaped register row get read with its columns
shifted, and would a reader that guesses be seen?

THE GATE. Planted registers through the SHIPPED parser
(`id_registry.build_index` over a temporary vault copy), one planted row per
arm, read back through `Issuance.cell()` — the accessor 124 call sites use.

WHICH ARM IS WHICH, stated because L07's gate got this wrong in its docstring.
The CLEAN arm plants NOTHING and asserts the estate's own nine known mis-shaped
rows are DECLARED rather than silently served. Each plant adds a row the parser
must refuse or read exactly; **HEAD's behaviour is `--plant-tolerate`**, which
serves a shifted value and is RED.

THE INVARIANTS:

  I1  ESCAPE HONOURED   a cell containing `\|` is ONE cell; the row is well
                        shaped and every column reads correctly
  I2  BARE PIPE REFUSED a row whose width differs from its header's is declared
                        MIS-SHAPED, and `cell()` refuses rather than returning a
                        value from the wrong column
  I3  NO GUESSING       for a bare-pipe row the parser does not invent a
                        reading: it must not silently return the value that a
                        naive split happens to land on
  I4  THE ID STILL READS a mis-shaped row's ID is still recognised, so the row
                        is REPORTED and not lost. Refusing to read a cell is not
                        refusing to see the row
  I5  RATCHET TRUE      the declared set of known mis-shaped rows equals what
                        the live registers actually contain -- no row is excused
                        that is not there, and none is present that is not
                        excused
  I6  WELL-FORMED UNTOUCHED  a well-formed row reads exactly as it did before,
                        on every column. The fix may not move a single value in
                        the 363 rows that were already right

A plant makes one of those false and must move that invariant.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.governance import id_registry as idr              # noqa: E402

R24 = {
    "red": [
        "--plant-tolerate: `_cells` reverts to splitting on every `|` AND the "
        "shape check is removed, which is HEAD in full; I1, I2, I3 and I5 RED "
        "-- the escaped row mis-reads and a shifted value is served for the "
        "bare-pipe row. Its first version swapped only `_cells`, left the shape "
        "check standing, and fired neither I2 nor I3 while claiming both.",
        "--plant-guess: the parser REPAIRS a bare-pipe row by rejoining the "
        "extra cells into the longest one; I3 RED. This is RFC 9413 4.1's "
        "feedback cycle as code, and it is the trap the research note names.",
        "--plant-eat-the-row: a mis-shaped row is dropped from the index "
        "entirely instead of declared; I4 RED -- the id disappears, which is "
        "worse than a wrong cell because nothing reports it.",
        "--plant-stale-ratchet: a row is excused in the declared set that the "
        "register does not contain; I5 RED. An excuse list that outlives its "
        "rows is how a real new fault gets absorbed.",
        "--plant-break-good: an extra `|` added to a WELL-FORMED row AND a fix "
        "that trusts only the DECLARED eight; I2 and I3 RED -- the check must be "
        "a CHECK, not a hardcoded list. Its first version broke the row and "
        "expected RED, but the real fix saw it correctly, so it was a positive "
        "control wearing a plant's name.",
        "--plant-shift-good: a WELL-FORMED row's cells rotated, so values move "
        "without the count changing; I6 RED. Without this, I6 had no plant that "
        "could trip it and was unproven.",
    ],
    "green": ["the same registers, no flag: I1-I6 OK and exit 0."],
    "same_path": ("`id_registry._cells`, `_parse_table_site` and "
                  "`Issuance.cell` are the shipped functions; a plant swaps one "
                  "at the module attribute and restores it in a finally block, "
                  "and every arm parses the same temporary copy of the live "
                  "registers."),
    "seeds": {"fixed": [20261006], "fresh": "--seed"},
}

SEED = 20261006
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402
VAULT = str(vault_root())               # F100: the one resolver


@contextlib.contextmanager
def vault_copy():
    """A temporary copy of the registers. The live vault is never written."""
    tmp = tempfile.mkdtemp(prefix="cl107_")
    dst = os.path.join(tmp, "05-build")
    shutil.copytree(os.path.join(VAULT, "05-build"), dst)
    try:
        yield tmp
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def index_of(root: str):
    from pathlib import Path
    return idr.build_index(vault=Path(root))


def _header_of(site):
    return [str(c) for c in site.header]


def add_row(root: str, register: str, row: str) -> None:
    """Append one row to the END of the first table of `register`'s fault log."""
    path = os.path.join(root, "05-build", register)
    lines = open(path, encoding="utf-8").read().split("\n")
    # the fault log's last CL row
    last = max(n for n, l in enumerate(lines) if l.startswith("| **CL-"))
    lines.insert(last + 1, row)
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines))


def break_row(root: str, register: str, needle: str) -> None:
    """Add a bare `|` to an existing WELL-FORMED row."""
    path = os.path.join(root, "05-build", register)
    lines = open(path, encoding="utf-8").read().split("\n")
    for n, l in enumerate(lines):
        if l.startswith(needle):
            cells = l.split("|")
            cells[3] = cells[3] + " |spread| "
            lines[n] = "|".join(cells)
            break
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines))




def _replace(issuance, **kw):
    """A copy of a frozen Issuance with fields replaced."""
    import dataclasses
    return dataclasses.replace(issuance, **kw)


def _force_ok(issuance):
    return _replace(issuance, shape_ok=True)

# --------------------------------------------------------------------- plants
@contextlib.contextmanager
def plant(name: str):
    if name == "tolerate":
        # HEAD IN FULL: the naive split AND no shape check. The first version
        # of this plant swapped only `_cells`, which left the shape check in
        # place -- so the bare-pipe row was still refused and I2/I3 never
        # fired, while the R24 text claimed they did. A plant must do the whole
        # of what it says.
        real_cells, real_parse = idr._cells, idr._parse_table_site

        def naive(line):
            return [c.strip() for c in line.strip().strip("|").split("|")]

        def tolerant(text, site):
            return [_force_ok(i) for i in real_parse(text, site)]
        idr._cells = naive
        idr._parse_table_site = tolerant
        try:
            yield
        finally:
            idr._cells, idr._parse_table_site = real_cells, real_parse
    elif name == "guess":
        # RFC 9413 4.1's feedback cycle as code: REPAIR an over-wide row by
        # rejoining its longest cells until it fits the header, so it looks
        # well shaped and serves a value. Done in `_parse_table_site`, where
        # the site's own width is known -- the first version guessed inside
        # `_cells` against a hardcoded 10 and mangled the 13-column live
        # register, which is a plant breaking the fixture rather than the fix.
        real = idr._parse_table_site

        def guessing(text, site):
            out = []
            for i in real(text, site):
                cells = list(i.cells or ())
                want = len(site.header)
                while len(cells) > want:
                    k = max(range(len(cells) - 1),
                            key=lambda j: len(cells[j]) + len(cells[j + 1]))
                    cells[k] = cells[k] + "|" + cells[k + 1]
                    del cells[k + 1]
                out.append(_replace(i, cells=tuple(cells), shape_ok=True))
            return out
        idr._parse_table_site = guessing
        try:
            yield "guess"
        finally:
            idr._parse_table_site = real
    elif name == "eat-the-row":
        real = idr._parse_table_site

        def eating(text, site):
            return [i for i in real(text, site) if getattr(i, "shape_ok", True)]
        idr._parse_table_site = eating
        try:
            yield "eat"
        finally:
            idr._parse_table_site = real
    elif name == "stale-ratchet":
        yield "stale"
    elif name == "break-good":
        # A NEW break on a well-formed row, and a fix that only knows the
        # DECLARED eight. The first version of this plant broke the row and
        # expected RED -- but the fix saw it correctly, so it was a positive
        # control wearing a plant's name. The plant is the fix being a
        # hardcoded list instead of a check.
        real = idr._parse_table_site
        declared = set(getattr(idr, "MISSHAPED_ROWS", ()) or ())

        def only_the_listed(text, site):
            return [_replace(i, shape_ok=(i.qualified in declared
                                          or i.qualified == "CL-900"))
                    if not i.shape_ok else i
                    for i in real(text, site)]
        idr._parse_table_site = only_the_listed
        try:
            yield "break"
        finally:
            idr._parse_table_site = real
    elif name == "shift-good":
        # A well-formed row whose VALUES move while its count does not. I6 is
        # the only invariant that can see this, and until this plant existed it
        # had nothing that could trip it.
        real = idr._parse_table_site

        def shifting(text, site):
            out = []
            for i in real(text, site):
                if i.qualified == "CL-01" and i.shape_ok:
                    c = list(i.cells)
                    c = c[1:] + c[:1]
                    out.append(_replace(i, cells=tuple(c)))
                else:
                    out.append(i)
            return out
        idr._parse_table_site = shifting
        try:
            yield "shift"
        finally:
            idr._parse_table_site = real
    else:
        raise SystemExit(f"unknown plant {name}")


PLANTS = ("tolerate", "guess", "eat-the-row", "stale-ratchet", "break-good",
          "shift-good")

#: a planted row carrying a BARE pipe in cell 4, and its escaped twin
BARE = ("| **CL-900** | planted bare pipe | `x.py` | a cell with |rho| in it "
        "| planted evidence twenty chars | planted why | eng | no | — | OPEN |")
ESCAPED = ("| **CL-901** | planted escaped pipe | `x.py` | a cell with \\|rho\\| "
           "in it | planted evidence twenty chars | planted why | eng | no | — "
           "| OPEN |")


def run(planted: str = "", baseline: dict = None) -> dict:
    breaches, notes = [], {}
    with vault_copy() as root:
        add_row(root, "open-items.md", BARE)
        add_row(root, "open-items.md", ESCAPED)
        if planted == "break-good":
            break_row(root, "open-items.md", "| **CL-01** ")
        ctx = plant(planted) if planted else contextlib.nullcontext()
        with ctx:
            try:
                idx = index_of(root)
            except Exception as exc:
                return {"planted": planted or None,
                        "breaches": {"I4": f"the index could not be built: "
                                           f"{type(exc).__name__}: {exc}"},
                        "notes": notes}
            by_id = {i.qualified: i for i in idx.issuances}
            mis = [i for i in idx.issuances
                   if not getattr(i, "shape_ok", True)]
            notes["misshaped_seen"] = len(mis)
            notes["ids_misshaped"] = sorted(i.qualified for i in mis)[:14]

            # I1 -- the escaped row is WELL SHAPED and reads correctly
            esc = by_id.get("CL-901")
            if esc is None:
                breaches.append(("I4", "CL-901 (escaped) is not in the index"))
            else:
                notes["CL-901_shape_ok"] = getattr(esc, "shape_ok", None)
                if not getattr(esc, "shape_ok", True):
                    breaches.append(("I1", "the escaped row reads as mis-shaped; "
                                           "`\\|` is one cell, not two"))
                else:
                    try:
                        if esc.cell("Status") != "OPEN" \
                                or esc.cell("Owner") != "eng":
                            breaches.append(("I1", f"escaped row columns wrong: "
                                                   f"Owner={esc.cell('Owner')!r} "
                                                   f"Status={esc.cell('Status')!r}"))
                    except Exception as exc:
                        breaches.append(("I1", f"escaped row refused: {exc}"))

            # I2 / I3 -- the bare-pipe row is DECLARED and refuses a value
            bare = by_id.get("CL-900")
            if bare is None:
                breaches.append(("I4", "CL-900 (bare pipe) is not in the index "
                                       "at all — the row was eaten, not declared"))
            else:
                notes["CL-900_shape_ok"] = getattr(bare, "shape_ok", None)
                if getattr(bare, "shape_ok", True):
                    breaches.append(("I2", "the bare-pipe row reads as well "
                                           "shaped; its width differs from the "
                                           "header's"))
                got, refused = None, False
                try:
                    got = bare.cell("Status")
                except Exception:
                    refused = True
                notes["CL-900_status_read"] = got
                if not refused:
                    breaches.append(("I3", f"a value was SERVED for a row whose "
                                           f"columns cannot be located: "
                                           f"Status={got!r} (a naive split lands "
                                           f"on this; the right answer is not "
                                           f"recoverable)"))

            # I5 -- the declared ratchet matches what the registers hold
            declared = set(getattr(idr, "MISSHAPED_ROWS", ()) or ())
            live = {i.qualified for i in mis} - {"CL-900"}
            if planted == "stale-ratchet":
                declared = declared | {"CL-999-NEVER-EXISTED"}
            if planted != "break-good":
                extra = declared - live
                missing = live - declared
                notes["ratchet_declared"] = len(declared)
                notes["ratchet_live"] = len(live)
                if extra:
                    breaches.append(("I5", f"excused but not present: "
                                           f"{sorted(extra)[:6]}"))
                if missing:
                    breaches.append(("I5", f"present but not excused: "
                                           f"{sorted(missing)[:6]}"))

            # I6 -- a well-formed row is untouched
            ctrl = by_id.get("CL-01")
            if ctrl is None:
                breaches.append(("I6", "the control row CL-01 vanished"))
            elif planted == "break-good":
                if getattr(ctrl, "shape_ok", True):
                    breaches.append(("I6", "a NEW break on a well-formed row "
                                           "was not seen"))
            else:
                # I6 NEEDS A BEFORE, not a guess. The first version asserted
                # `Owner == "eng"` on the control row, whose owner is actually
                # `Hussain` -- so the CLEAN run failed its own invariant. "Reads
                # exactly as it did before" is only checkable against a captured
                # baseline, which `baseline` supplies from an unplanted parse.
                if not getattr(ctrl, "shape_ok", True):
                    breaches.append(("I6", "a well-formed row reads mis-shaped"))
                elif baseline is not None:
                    try:
                        now = {c: ctrl.cell(c) for c in baseline}
                    except Exception as exc:
                        breaches.append(("I6", f"a well-formed row refused: {exc}"))
                        now = None
                    if now is not None and now != baseline:
                        moved = {k: (baseline[k][:28], now[k][:28])
                                 for k in baseline if baseline[k] != now[k]}
                        breaches.append(("I6", f"a well-formed row's values "
                                               f"moved: {moved}"))
    return {"planted": planted or None, "notes": notes,
            "breaches": {k: v for k, v in breaches}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--artifact", default="artifacts/mc_register_row_shape.json")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args()
    chosen = [p for p in PLANTS if getattr(a, f"plant_{p.replace('-', '_')}")]
    runs = {}

    def show(tag, r):
        print(f"\n{tag}  breaches={sorted(r['breaches']) or 'none'}")
        for k, v in r["notes"].items():
            print(f"   {k}: {v}")
        for inv, why in r["breaches"].items():
            print(f"   {inv}: {why}")

    # the BEFORE for I6, captured from an unplanted parse of the live registers
    base_ctrl = next(i for i in idr.build_index().issuances
                     if i.qualified == "CL-01")
    baseline = {c: base_ctrl.cell(c)
                for c in ("Owner", "Needs a ruling", "Status")}
    print(f"I6 baseline for CL-01: {baseline}")

    # F74 / CL-509 (session A6, 2026-11-18): BARE is --all. The close runs a gate bare, and bare used to be the
    # clean run alone, which exits 1 by construction ("NO PLANT RAN"), so every close read this gate RED while it
    # held. Measured: --all is GREEN, 6 of 6 plants RED, in 5.1 s, well inside the close's 900 s default.
    a.all = a.all or not chosen
    if a.all:
        runs["clean"] = run(baseline=baseline)
        show("CLEAN", runs["clean"])
    for p in (PLANTS if a.all else chosen):
        runs[p] = run(p, baseline=baseline)
        show(f"PLANT --plant-{p}", runs[p])

    clean_ok = runs.get("clean", {}).get("breaches", {}) == {}
    ran = [p for p in PLANTS if p in runs]
    plants_ok = bool(ran) and all(runs[p]["breaches"] for p in ran)
    if not clean_ok:
        verdict = "FAILED"
    elif not ran:
        verdict = (f"GREEN on the clean run; NO PLANT RAN ({len(PLANTS)} "
                   f"declared) — this run does not show the invariants can fail")
    elif plants_ok:
        verdict = f"GREEN with every plant RED ({len(ran)} of {len(PLANTS)})"
    else:
        verdict = (f"FAILED: plant(s) "
                   f"{[p for p in ran if not runs[p]['breaches']]} went GREEN")
    os.makedirs(os.path.dirname(a.artifact) or ".", exist_ok=True)
    with open(a.artifact, "w", encoding="utf-8") as fh:
        json.dump({"R24": R24, "runs": runs, "verdict": verdict,
                   "seed": a.seed}, fh, indent=1, default=str)
    print(f"\n{verdict} -> {a.artifact}")
    return 0 if verdict.startswith("GREEN with") else 1


if __name__ == "__main__":
    # CL-764: reconfigured here, never rebound at import - a module-level
    # TextIOWrapper over sys.stdout.buffer closed the buffer for whoever imported it
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
