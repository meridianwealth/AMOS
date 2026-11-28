"""Apply the L08 fold to open-items.md — LOG a new fault (CL-107) and fold it in
the same act, with ONE new Seq row.

Different from L01–L07: this cluster's fault was found BY THIS SESSION rather
than read off the log, so the row is written here for the first time. It
therefore carries no "re-verified" dated note — there is no earlier claim to
restate — and its Register-row cell names its own Seq row from birth.

Verified as CL-100 asks, with the git preflight carried from L06/L07.

    py -3.14 tools/fold_pending/L08_apply_fold.py <path-to-open-items.md> <addendum N>
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
# The SHIPPED escape-aware splitter, so this script validates its own new row
# exactly as the estate will read it. Asserting with a naive `split("|")` was
# this script's first mistake and it is the very fault being folded: the row is
# correct and the naive count says 15.
from adaptive_apex.governance.id_registry import _cells as _shipped_cells

path, N = Path(sys.argv[1]), sys.argv[2]
DATE = "2026-10-06"


def _already_dirty(p: Path) -> None:
    def _git(*args):
        try:
            return subprocess.run(["git", *args], cwd=str(p.parent),
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:   # pragma: no cover
            print(f"  !! could not run git: {exc}")
            return None

    probe = _git("rev-parse", "--is-inside-work-tree")
    if probe is None or probe.returncode != 0 \
            or (probe.stdout or "").strip() != "true":
        print(f"  !! {p.name} is NOT inside a git work tree: UNKNOWN, not clean.")
        return
    out = _git("diff", "--numstat", "HEAD", "--", p.name)
    if out is None or out.returncode != 0:
        print(f"  !! git refused to diff {p.name}: UNKNOWN, not clean.")
        return
    line = (out.stdout or "").strip()
    if not line:
        print(f"  {p.name} is UNMODIFIED against HEAD (git answered).")
        return
    print(f"  {p.name} ALREADY DIFFERS FROM HEAD: {line}")
    print("  >> those lines are SOMEONE ELSE'S and will travel in your commit.")


print(f"pre-flight on {path}:")
_already_dirty(path)
mtime_before = path.stat().st_mtime_ns
text = path.read_text(encoding="utf-8")
lines = text.split("\n")

SEQ_HEADER = "| Seq | Order | id | Item | Owner | Status | Blocked on | Tier | Workstream | Milestone | Pinned by | Verified by | Source |"
CL_HEADER = "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | Needs a ruling | Register row | Status |"
assert lines.count(SEQ_HEADER) == 1 and lines.count(CL_HEADER) == 1

EMD = "—"
Q = '"'
#: a literal pipe, written the way this very row insists on
ESC = "\\|"

# ---------------------------------------------------------------- the new fault
fault = "A register row with an extra delimiter is read with its columns SHIFTED"
where = ("`adaptive_apex/governance/id_registry.py` `_cells` "
         f"(split on every `{ESC}`-unaware pipe), `_parse_table_site` (admits a "
         f"row on `len(cells) > site.id_column`, a LOWER BOUND), "
         f"`Issuance.cell` (indexes by header position)")
today = (f"A row carrying a literal pipe inside a cell is torn into too many "
         f"cells, and every column after the break is read from the wrong "
         f"place. Nothing compares a row's width with its header's, so the "
         f"shift is silent")
evidence = (
    f"**9 of 372 issuances mis-shaped** (`scripts/measure_register_row_shape.py`, "
    f"{DATE}): 4 in the fault log (CL-15, CL-28, CL-76, CL-77) and 5 in "
    f"`retired-items.md`. **8 carry a BARE pipe** {EMD} absolute-value notation "
    f"like `{ESC}ρ₁{ESC}` {EMD} whose correct parse is NOT mechanically "
    f"recoverable; **1 (CL-28) was correctly escaped and still mis-parsed**, "
    f"with 5 of its 10 columns wrong and its `Status` reading `{EMD}` where the "
    f"row says `OPEN`. **CL-76 and CL-77 each read `**YES**` in "
    f"Needs-a-ruling and this session's own clustering listing showed them as "
    f"needing none.** 28 call sites read an issuance's cell by name")
why = (f"**It defeats the fold's own station 4**, whose rule is that no cluster "
       f"is researched around an un-ruled premise {EMD} in the direction of "
       f"treating a required ruling as NOT required. Found by this session "
       f"being misled by it at station 2, not by reading the code")

cl_row = (f"| **CL-107** | {fault} | {where} | {today} | {evidence} | {why} | "
          f"eng | no | L08 `CR-ROW-SHAPE` ({DATE}) | OPEN |")
assert len(_shipped_cells(cl_row)) == 10, _shipped_cells(cl_row)

# ------------------------------------------------------------------ the Seq row
item = ("A register row with an extra delimiter is read with its columns "
        "shifted (CL-107)")
assert len(item) <= 120, len(item)

status = (
    f"BUILT {DATE} (addendum {N}) {EMD} `_cells` now splits on UNESCAPED pipes "
    f"only, which repairs CL-28 outright; `Issuance` carries `shape_ok`; and "
    f"`cell()` RAISES `RowShapeUnknown` on a mis-shaped row rather than "
    f"returning whatever a shifted index lands on {EMD} it does not return `{Q}{Q}`, "
    f"because an empty string is a value a caller cannot tell from a blank "
    f"cell. The row stays IN the index with its id, so the fault is visible "
    f"rather than silently served or silently dropped. The eight bare-pipe rows "
    f"are DECLARED in `MISSHAPED_ROWS`, a set that may only shrink, and "
    f"`tools/id_namespace.py` now prints the warning at the surface where a "
    f"human would be misled")

blocked = (
    f"nothing blocks it. **TWO things are named and NOT done.** (a) **The eight "
    f"bare-pipe rows are not repaired.** The repair is one escaped character per "
    f"pipe, in cells whose words are not engineering's {EMD} the fold's own line "
    f"is *{Q}You never write: a fault row's existing words{Q}*. They are listed "
    f"by name with their real trailing values in addendum {N} §2, where a human "
    f"can read them, and the ratchet falls as each is fixed. (b) **Repairing "
    f"them mechanically is refused on principle**, not on effort: a parser that "
    f"guesses which pipes are separators is RFC 9413 §4.1's *{Q}pathological "
    f"feedback cycle{Q}* with this register as the protocol, and "
    f"`--plant-guess` goes RED for exactly that")

pinned = (
    f"done when: no reader can be handed a value from a row whose columns "
    f"cannot be located; a correctly escaped pipe reads as one cell; a "
    f"mis-shaped row is still SEEN and reported with its id; and the declared "
    f"set of mis-shaped rows equals what the registers actually contain, in "
    f"both directions")

verified = (
    f"`tests/test_register_row_shape.py` (10, incl. both ratchet directions and "
    f"that CL-76/CL-77's `{Q}**YES**{Q}` is read from the FILE where the parser "
    f"cannot); `scripts/mc_register_row_shape.py` 6 invariants, 6 plants RED "
    f"over the shipped parser, three plants and one invariant rewritten after "
    f"the attack pass (`artifacts/mc_register_row_shape.json`); "
    f"`scripts/measure_register_row_shape.py` "
    f"(`artifacts/measure_register_row_shape.json`); "
    f"`research/R-CL107-register-row-shape.md` (three legs; BOTH sides quoted "
    f"from source {EMD} RFC 1122 against, RFC 9413 for)")

seq_row = (f"| L08 |  | CR-ROW-SHAPE | {item} | engineering | {status} | "
           f"{blocked} | 2 | creation-loop | M14 | {pinned} | {verified} | {N} |")
assert len(_shipped_cells(seq_row)) == 13, len(_shipped_cells(seq_row))

# ----------------------------------------------------------------- the two edits
h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(l.startswith("| L08 ") for l in lines[h:i]), "L08 already exists"
lines.insert(i, seq_row)

assert not any(l.startswith("| **CL-107** ") for l in lines), "CL-107 already exists"
last_cl = max(n for n, l in enumerate(lines) if l.startswith("| **CL-"))
lines.insert(last_cl + 1, cl_row)

out = "\n".join(lines)
if path.stat().st_mtime_ns != mtime_before:
    sys.exit("ABORTED: the file changed between read and write. Nothing written.")

orig, new = text.split("\n"), out.split("\n")
assert len(new) == len(orig) + 2, (len(orig), len(new))
# EXACT proof: remove the two inserted lines and the rest must be byte-identical
rest = [l for k, l in enumerate(new) if k not in (i, last_cl + 1)]
assert len(rest) == len(orig)
assert rest == orig, "a line other than the two inserted ones changed"
path.write_text(out, encoding="utf-8", newline="\n")
print(f"applied: 1 Seq row (L08) at line {i + 1}; 1 NEW fault row (CL-107) at "
      f"line {last_cl + 2}; {len(orig)} prior lines byte-identical")
