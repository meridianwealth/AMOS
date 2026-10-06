"""Apply the L07 fold to open-items.md — ONE new Seq row and dated notes at the
END of TWO fault rows' Evidence cells (CL-80, CL-81).

Verified as CL-100 asks: the mtime is captured before the read and re-checked
before the write, the line-survival proof is EXACT, and a PREFLIGHT asks git
what the file already carries so the commit message cannot claim a clean file it
never checked — the gap ledger addendum 589's dated note recorded, and which
fired on L06.

    py -3.14 tools/fold_pending/L07_apply_fold.py <path-to-open-items.md> <addendum N>
"""
import subprocess
import sys
from pathlib import Path

path, N = Path(sys.argv[1]), sys.argv[2]
DATE = "2026-10-06"


def _already_dirty(p: Path) -> None:
    """WHAT DOES THIS FILE ALREADY CARRY AGAINST ITS OWN HEAD?

    Requires git to ANSWER (exit 0, inside a work tree) or says UNKNOWN. Its own
    first version read empty output as clean, which is the defect it exists to
    prevent wearing the fix's clothes (R4 clause b).
    """
    def _git(*args):
        try:
            return subprocess.run(["git", *args], cwd=str(p.parent),
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:   # pragma: no cover
            print(f"  !! could not run git: {exc}")
            return None

    probe = _git("rev-parse", "--is-inside-work-tree")
    if probe is None or probe.returncode != 0 \
            or (probe.stdout or "").strip() != "true":
        print(f"  !! {p.name} is NOT inside a git work tree, so what it already "
              f"carries is UNKNOWN — not clean.")
        return
    out = _git("diff", "--numstat", "HEAD", "--", p.name)
    if out is None or out.returncode != 0:
        print(f"  !! git refused to diff {p.name}: UNKNOWN — not clean.")
        return
    line = (out.stdout or "").strip()
    if not line:
        print(f"  {p.name} is UNMODIFIED against HEAD (git answered): nothing "
              f"else travels.")
        return
    print(f"  {p.name} ALREADY DIFFERS FROM HEAD before this fold: {line}")
    print("  >> those lines are SOMEONE ELSE'S and will travel in your commit.")
    print("  >> name them in the commit message.")


print(f"pre-flight on {path}:")
_already_dirty(path)
mtime_before = path.stat().st_mtime_ns
text = path.read_text(encoding="utf-8")
lines = text.split("\n")

SEQ_HEADER = "| Seq | Order | id | Item | Owner | Status | Blocked on | Tier | Workstream | Milestone | Pinned by | Verified by | Source |"
CL_HEADER = "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | Needs a ruling | Register row | Status |"
assert lines.count(SEQ_HEADER) == 1 and lines.count(CL_HEADER) == 1

Q = '"'
EMD = "—"

item = ("The spawn freezes a literal where the record must say what produced "
        "the strategy (CL-80, CL-81)")
assert len(item) <= 120, len(item)

status = (
    f"BUILT {DATE} (addendum {N}) {EMD} the spawn call now takes its provenance "
    f"from the `ScreenRecord` the loop built moments earlier, which already "
    f"owns it: `origin` is `mechanism-cited` only where `srec.tier` says "
    f"`known_known`, else `lab-found`, and `origin_reference` carries "
    f"`srec.hypothesis` {EMD} each widened family's OWN stated mechanism {EMD} "
    f"with the inventory citation as the known-known fallback. **`R-CL-05` is "
    f"obeyed, not re-opened:** the tier stays DERIVED and unsuppliable; what "
    f"changed is the truthfulness of its INPUT. A duplicate derivation of the "
    f"tier rule beside the call is struck as a provable no-op, taking the rule "
    f"from five written-out copies to two")

blocked = (
    f"nothing blocks it. **THREE things are named and NOT done.** (a) The "
    f"**38,540 records already on disk keep their wrong `basis` prose** {EMD} "
    f"`kc4_pool.jsonl` is an append-only PRE-REGISTRATION store and rewriting a "
    f"registered trial's basis is the outcome switching a registry exists to "
    f"prevent; the correction is forward-only and the old rows stay as evidence "
    f"of what was claimed. (b) **CL-43's groupable route key is Hussain's:** "
    f"`trial_registry.RECORD_FIELDS` is a CLOSED set whose own docstring says a "
    f"further member {Q}would be a governance act, not a new member here{Q}, "
    f"and the measurement shows NONE of `origin`, `origin_reference`, `tier` or "
    f"`shape` has its own key {EMD} all four reach disk only inside one `basis` "
    f"string. (c) The four remaining owners of the tier rule live in `main()`'s "
    f"1,496 lines (CL-19), which this cluster did not re-verify")

pinned = (
    f"done when: every spawned strategy's frozen record states the tier its own "
    f"family tables state and cites that family's OWN hypothesis; the tier is "
    f"still derived and unsuppliable; and no family is ever frozen into a "
    f"LARGER research-budget share than it has earned")

verified = (
    f"`tests/test_spawn_provenance.py` (27, incl. the R-CL-05 signature pin, "
    f"the self-penalising DIRECTION over all sixteen families, and that only "
    f"`faber_sma` cites Faber); `scripts/mc_spawn_provenance.py` 7 invariants, "
    f"5 plants RED over the shipped `spawn()` "
    f"(`artifacts/mc_spawn_provenance.json`); "
    f"`scripts/measure_spawn_provenance.py` "
    f"(`artifacts/measure_spawn_provenance.json`); "
    f"`research/R-CL80-81-spawn-provenance.md` (three legs; the A-grade sources "
    f"on BOTH sides cited and not quoted, and said so)")

row = (f"| L07 |  | CR-SPAWN-PROVENANCE | {item} | engineering | {status} | "
       f"{blocked} | 2 | creation-loop | M14 | {pinned} | {verified} | {N} |")

h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(l.startswith("| L07 ") for l in lines[h:i]), "L07 already exists"
lines.insert(i, row)


def cells_of(line):
    c = line.split("|")
    assert c[0] == "" and c[-1] == "" and len(c) == 12, (len(c), line[:60])
    return c


note_80 = (
    f" *Dated note {DATE} {EMD} RE-VERIFIED (fold station 1; "
    f"`scripts/measure_spawn_provenance.py`, artifact "
    f"`artifacts/measure_spawn_provenance.json`): LIVE, SHAPE EXACTLY "
    f"CONFIRMED, figure RESTATED, and the FIX REDIRECTED by a ruling. "
    f"**(1)** Not 18,598 of 18,598 but **38,540 of 38,540** frozen records read "
    f"`tier known_known`, and `origin` is `mechanism-cited` on all 38,540. "
    f"**(2) A field grep over the store this row names finds nothing** {EMD} "
    f"164,672 rows, one key-shape, no `tier` key: the tier reaches disk only as "
    f"PROSE inside the Trial's one `basis` string, which is why it must be "
    f"parsed. **(3) The contradiction this row calls {Q}Two owners disagree{Q} "
    f"is now measured on both sides:** the loop's own progress rows read "
    f"`known_unknown` 12,928 / `known_known` 6,152, so 68% of attempts are "
    f"known-unknown while 100% of frozen records say otherwise {EMD} three "
    f"owners agree and one disagrees. **(4) THE FIX IS NOT WHERE THE ROW "
    f"POINTS.** `_derive_tier` is RULED and correct: `R-CL-05` (addendum 111) "
    f"reads {Q}the tier is DERIVED and cannot be supplied ... A caller who "
    f"could pass `tier=` would upgrade its own deflation hurdle; the parameter "
    f"does not exist, and a test pins the signature{Q}. The defect is the loop "
    f"passing `origin={Q}mechanism-cited{Q}` for families whose mechanism it "
    f"cannot cite. **(5) NOTHING CONSUMES THE FROZEN TIER:** `tier_budget` is "
    f"fed from the progress rows, which already carry the right value, so this "
    f"is a provenance defect and not a live-verdict one {EMD} smaller than the "
    f"row implies, and said so rather than dramatised. **(6) The direction is "
    f"why it is engineering's:** `known_known` carries 0.50 of the research "
    f"budget against `known_unknown`'s 0.35, so the literal claimed the MORE "
    f"favourable tier and correcting it is self-penalising, the opposite of the "
    f"gaming R-CL-05 guards against. Folded as L07 `CR-SPAWN-PROVENANCE` "
    f"(addendum {N}).*")

note_81 = (
    f" *Dated note {DATE} {EMD} RE-VERIFIED (fold station 1; same artifact): "
    f"LIVE and RESTATED, and the half this row DECLINED to derive is now "
    f"derived. Not 11,328 of 18,598 but **23,406 of 38,540** spawn "
    f"registrations carry the Faber citation; and against the row's own "
    f"{Q}a reviewer's split puts 6,672 of them on shapes other than `ma_cross` "
    f"(not re-derived by hand){Q}, the derived figure is **13,924** {EMD} "
    f"stretch 7,394, breakout 4,094, oscillator_extreme 2,436, more than twice "
    f"the estimate. **THE RIGHT VALUE WAS THREE LINES AWAY:** the loop unpacks "
    f"`ku_shape, ku_window, ku_hyp = KU_HYPS[eff_name]` to build the screen "
    f"record and then hands the spawn `FABER_HYP` instead, so ten families with "
    f"their own stated mechanisms {EMD} each with its own grade, two of them "
    f"explicitly {Q}grade B, sells books{Q} {EMD} were frozen citing a "
    f"moving-average paper. This is the ICMJE failure mode `trial_registry` "
    f"already cites for its own floor, one level up: the field is long, "
    f"specific and wrong, and a twenty-character floor cannot see that {EMD} "
    f"its own docstring says so. Folded as L07 `CR-SPAWN-PROVENANCE` (addendum "
    f"{N}); only `faber_sma` cites Faber now, pinned by test.*")

notes = {"CL-80": note_80, "CL-81": note_81}
reg_note = {k: f" to L07 `CR-SPAWN-PROVENANCE` ({DATE})" for k in notes}

changed = 0
for k, line in enumerate(lines):
    for cid, note in notes.items():
        if line.startswith(f"| **{cid}** |"):
            c = cells_of(line)
            c[5] = c[5].rstrip() + note + " "
            if c[9].strip() in ("", EMD, "-"):
                c[9] = f" L07 `CR-SPAWN-PROVENANCE` ({DATE}) "
            else:
                c[9] = c[9].rstrip() + reg_note[cid] + " "
            lines[k] = "|".join(c)
            changed += 1
assert changed == 2, changed

out = "\n".join(lines)
if path.stat().st_mtime_ns != mtime_before:
    sys.exit("ABORTED: the file changed between read and write (the concurrent "
             "session is mid-append). Nothing was written.")

orig, new = text.split("\n"), out.split("\n")
assert len(new) == len(orig) + 1, (len(orig), len(new))
assert new[i] == row, "the inserted row is not where it was put"
rest = new[:i] + new[i + 1:]
assert len(rest) == len(orig)
diffs = [(k, orig[k]) for k in range(len(orig)) if rest[k] != orig[k]]
assert len(diffs) == 2, [k for k, _ in diffs]
for k, old_line in diffs:
    cid = old_line.split("**")[1] if "**" in old_line else "?"
    assert cid in notes, f"line {k + 1} changed and is not a folded fault row"
    assert rest[k].startswith(f"| **{cid}** |")
    for cell_old, cell_new in zip(cells_of(old_line), cells_of(rest[k])):
        assert cell_new.startswith(cell_old.rstrip()) \
            or cell_old.strip() in ("", EMD, "-"), \
            f"{cid}: a cell was rewritten, not appended to: {cell_old[:60]!r}"
path.write_text(out, encoding="utf-8", newline="\n")
print(f"applied: 1 Seq row (L07) at line {i + 1}; 2 fault rows annotated "
      f"(CL-80, CL-81); {len(orig)} prior lines verified line-for-line, "
      f"2 changed and both are folded fault rows, every prior cell appended to "
      f"rather than rewritten")
