"""Apply the L29 fold to open-items.md — ONE new Seq row and dated notes at the
END of two fault rows' Evidence and Register-row cells. Asserts nothing else
moved.

Cluster `F24-EVIDENCE-NOT-IN-THE-TREE` (CL-60, CL-99). Research note:
`research/R-F24-evidence-in-the-tree.md`.

    py -3.14 tools/fold_pending/L29_apply_fold.py <path-to-open-items.md> <addendum N>

The git pre-flight is carried from L06/L07/L08: it says, before anything is
written, whose lines are ALREADY in the file and will travel in the commit.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
# The SHIPPED escape-aware splitter, so this script validates its own new row
# exactly as the estate will read it (CL-107's lesson: a naive `split("|")`
# counts a correct row wrong).
from adaptive_apex.governance.id_registry import _cells as _shipped_cells

path, N = Path(sys.argv[1]), sys.argv[2]
DATE = "2026-10-08"


def _already_dirty(p: Path) -> None:
    def _git(*args):
        try:
            return subprocess.run(["git", *args], cwd=str(p.parent),
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:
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

SEQ_HEADER = ("| Seq | Order | id | Item | Owner | Status | Blocked on | Tier "
              "| Workstream | Milestone | Pinned by | Verified by | Source |")
CL_HEADER = ("| ID | Fault | Where | What happens today | Evidence (measured / "
             "quoted) | Why it matters | Owner | Needs a ruling | Register row "
             "| Status |")
assert lines.count(SEQ_HEADER) == 1 and lines.count(CL_HEADER) == 1

EMD = "—"
Q = '"'


def cells_of(line):
    c = line.split("|")
    assert c[0] == "" and c[-1] == "" and len(c) == 12, (len(c), line[:60])
    return c


# ------------------------------------------------------------------ the Seq row
item = ("Four cited measurements exist only in a scratchpad and three modules "
        "are unreached (CL-60, CL-99)")
assert len(item) <= 120, len(item)

status = (
    f"PARTLY BUILT {DATE} (addendum {N}). **CL-60: the three live figures are "
    f"re-runnable.** `adaptive_apex/research/family_collinearity.py` + "
    f"`scripts/mc_family_collinearity.py` reproduce CL-18 to 0.01 on four of "
    f"its five instruments and both named pairs exactly, with a MEASURED noise "
    f"ceiling the figure never had; `adaptive_apex/research/fit_arms.py` + "
    f"`scripts/mc_fit_arms.py` reproduce CL-45's four arms and CL-51's fifth, "
    f"calling the shipped `spec_ensemble.ensemble` so the ensemble arm is the "
    f"station's own arithmetic. **The fourth was already done** (CL-57, "
    f"`scripts/mc_pit_replay.py`) {EMD} station 1's correction to the row. "
    f"**CL-99: one of three wired.** `series/provenance.py` is now REACHED "
    f"through `adaptive_apex/series/cache_provenance.py` and the nightly "
    f"receipt `HC.data.series_provenance` (shadow), and the judge now READS the "
    f"ruled family mechanism (P6.3)")

blocked = (
    f"nothing blocks it. **FOUR things are named and NOT done.** (a) "
    f"**`hypothesis_registry.py` is NOT wired** (P1.1/P1.2): `tools/fold_"
    f"clusters.py` makes it an EXCLUSIVE file of F05, not of this cluster, so "
    f"wiring it here would take another cluster's ground. (b) **R-TB-4's "
    f"exclusion is ruled and unenforced** {EMD} logged CL-142, its own cluster, "
    f"because excluding the newest bar moves what 315 instruments fit on and "
    f"needs a money-path before-and-after. (c) **Two of sixteen spawned "
    f"families have no ruled mechanism** (`stoch_rsi`, `vcp`) {EMD} logged "
    f"CL-143 into F05, needs-a-ruling YES. (d) **CL-45's and CL-51's own ruling "
    f"is untouched**: the evidence is now re-runnable and which object is "
    f"pre-registered is Hussain's, with the reconciled reading and what would "
    f"overturn it in the note's section 2")

pinned = (
    f"done when: every figure the four rows cite can be recomputed from the "
    f"tree with a seed and a dated artifact, with a planted control that goes "
    f"RED; a cited measurement that cannot be reproduced is visible rather "
    f"than discovered by reading; and each of CL-99's three modules is either "
    f"reached by something that RUNS or carries a dated record of why not")

verified = (
    f"`tests/test_family_collinearity.py` (26), `tests/test_fit_arms.py` (19), "
    f"`tests/test_cache_provenance.py` (20); "
    f"`scripts/mc_family_collinearity.py` six invariants, 3 of 3 plants RED, "
    f"GREEN on 8 of 8 seeds and identical on a repeat "
    f"(`artifacts/mc_family_collinearity.json`); `scripts/mc_fit_arms.py` five "
    f"invariants, 3 of 3 plants RED on distinct invariants "
    f"(`artifacts/mc_fit_arms.json`); `research/R-F24-evidence-in-the-tree.md` "
    f"(three legs; BOTH sides quoted from source {EMD} Genre-Kenny-Meyer-"
    f"Timmermann for AND against equal weighting)")

seq_row = (f"| L29 |  | CR-EVIDENCE-IN-TREE | {item} | engineering | {status} | "
           f"{blocked} | 3 | creation-loop | M14 | {pinned} | {verified} | {N} |")
assert len(_shipped_cells(seq_row)) == 13, len(_shipped_cells(seq_row))

# ------------------------------------------------- the two fault rows' notes
notes = {
    "CL-60": (
        f" *Dated note {DATE} {EMD} RE-VERIFIED (fold station 1): LIVE for "
        f"THREE of the four, and ONE ALREADY DONE. Searched `git ls-files`, "
        f"`git ls-files --others` and each statistic's name across "
        f"`adaptive_apex/`, `scripts/`, `tools/` and `tests/`: `collin.py`, "
        f"`break_partial_pooling.py` and `break_five_arms.py` have no "
        f"successor under any name, but `break_pit_replay.py` does {EMD} "
        f"`scripts/mc_pit_replay.py` with `artifacts/mc_pit_replay.json`, and "
        f"CL-57 is folded as `CR-PIT-REPLAY`. **AND THE ROW UNDERSTATES "
        f"ITSELF:** CL-18's unreproducible 4.4 became LOAD-BEARING in the "
        f"tree {EMD} `scripts/mc_breadth_rulings.py`'s own docstring "
        f"calibrates its synthetic book against it ({Q}must land near 4.4 or "
        f"the model is wrong{Q}), so a shipped gate validated its market model "
        f"against a number nobody could recompute. Folded as L29 "
        f"`CR-EVIDENCE-IN-TREE` (addendum {N}): CL-18 reproduces to 0.01 on "
        f"AMD, BTC, SPY and XAUUSD and both named pairs exactly, EURUSD has "
        f"drifted +0.20 as the cache grew (the row's own remedy working), and "
        f"all five read COLLINEAR at 2,355-4,140 sd below a MEASURED noise "
        f"ceiling. Three measured findings the rows did not carry: PR and "
        f"Meucci's ENB differ by about three bets on the same spectra and the "
        f"estate's two owners use different ones; rho 0.3 does NOT reproduce "
        f"four bets of sixteen (it gives 6.81; the rho that does is 0.386-0.445 "
        f"{EMD} logged CL-139); and at the REGISTERED per-instrument costs the "
        f"arms can only be compared on two of five instruments, because SPY, "
        f"EURUSD and XAUUSD raise `CostScheduleAbsent`.*"),
    "CL-99": (
        f" *Dated note {DATE} {EMD} RE-VERIFIED (fold station 1): the absence "
        f"claim HOLDS, with its SCOPE stated, and the first half of the row is "
        f"not what happens. All three modules are in `data/health/reach.json`'s "
        f"`unreached` list on the 2026-10-07 census (258 of 532), and "
        f"{Q}unreached{Q} there means outside the import closure of "
        f"`daemon_manager.LOOPS` plus the nightly {EMD} NOT that a module has "
        f"no importer: `series/provenance.py` has five first-party non-test "
        f"importers, every one of them itself unreached. **The provenance is "
        f"WRITTEN and never READ:** `data_vendors/market_data.py` line 149 is "
        f"REACHED and emits a sidecar for every cached series; the verifier is "
        f"what was dead. **And the reason it was dead was a path "
        f"disagreement** {EMD} the module resolved `foo.csv` to "
        f"`foo.csv.provenance.json` while the writer writes "
        f"`foo.provenance.json`, measured at 6 sidecars in the first spelling "
        f"against 3,367 in the second, so wiring it {Q}for reach{Q} would have "
        f"read ABSENT on every traded series. Folded as L29 "
        f"`CR-EVIDENCE-IN-TREE` (addendum {N}): `resolve_sidecar` reads both "
        f"and refuses a torn pair, `series/cache_provenance.py` gives the "
        f"module its first reader with a nightly receipt in shadow, and the "
        f"judge reads the ruled family mechanism (P6.3). Two measured findings: "
        f"315 of 1,340 series are loaded one bar PAST their declared trusted "
        f"prefix and 143 carry a record too incomplete to answer (CL-142), and "
        f"two of sixteen spawned families have no ruled mechanism at all "
        f"(CL-143). `hypothesis_registry.py` stays F05's by that cluster's own "
        f"exclusive-file list.*"),
}
reg_note = {k: f" {EMD}> L29 `CR-EVIDENCE-IN-TREE` ({DATE})" for k in notes}

# ----------------------------------------------------------------- the edits
h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(line.startswith("| L29 ") for line in lines[h:i]), \
    "L29 already exists — another session took it; pick the next free Seq"
lines.insert(i, seq_row)

changed = 0
for k, line in enumerate(lines):
    for cid, note in notes.items():
        if line.startswith(f"| **{cid}** |"):
            c = cells_of(line)
            assert "L29" not in c[9], f"{cid} is already folded as L29"
            c[5] = c[5].rstrip() + note + " "
            c[9] = c[9].rstrip() + reg_note[cid] + " "
            lines[k] = "|".join(c)
            changed += 1
assert changed == 2, changed

out = "\n".join(lines)
if path.stat().st_mtime_ns != mtime_before:
    sys.exit("ABORTED: the file changed between read and write. Nothing written.")

orig, new = text.split("\n"), out.split("\n")
assert len(new) == len(orig) + 1, (len(orig), len(new))
# EXACT proof: drop the inserted Seq row and every remaining line must be
# byte-identical except the two fault rows this script annotated.
rest = new[:i] + new[i + 1:]
assert len(rest) == len(orig)
diff = [(a, b) for a, b in zip(orig, rest) if a != b]
assert len(diff) == 2 and all(a.startswith("| **CL-") for a, _ in diff), \
    [a[:30] for a, _ in diff]
for before, after in diff:
    assert after.startswith(before.rstrip().rstrip("|").rstrip()[:60]), \
        "a fault row's existing words changed"

path.write_text(out, encoding="utf-8", newline="\n")
print(f"applied: 1 Seq row (L29) at line {i + 1}; "
      f"{changed} fault rows annotated, nothing else moved")
for a, _ in diff:
    print(f"  annotated: {a[:24]}")
