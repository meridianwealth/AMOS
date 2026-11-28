"""Apply the L04 fold to open-items.md — ONE new Seq row and dated notes at the
END of two fault rows' Evidence cells.

Verified like CL-100 asks: the mtime is captured before the read and re-checked
before the write, and every prior line must survive verbatim and in order,
because the concurrent session appends to this same file.

    py -3.14 tools/fold_pending/L04_apply_fold.py <path-to-open-items.md> <addendum N>
"""
import sys
from pathlib import Path

path, N = Path(sys.argv[1]), sys.argv[2]
DATE = "2026-10-05"
mtime_before = path.stat().st_mtime_ns
text = path.read_text(encoding="utf-8")
lines = text.split("\n")

SEQ_HEADER = "| Seq | Order | id | Item | Owner | Status | Blocked on | Tier | Workstream | Milestone | Pinned by | Verified by | Source |"
CL_HEADER = "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | Needs a ruling | Register row | Status |"
assert lines.count(SEQ_HEADER) == 1 and lines.count(CL_HEADER) == 1

item = ("The cache holds bars that had not closed when fetched, and no sidecar "
        "can say so (CL-62, CL-83)")
assert len(item) <= 120, len(item)
row = (
    f"| L04 |  | CR-BARCLOSE-OWNER | {item} | engineering | "
    f"BUILT {DATE} (addendum {N}) — "
    f"`adaptive_apex/data_vendors/bar_completeness.py` answers *had the newest "
    f"bar closed when we fetched it?* on four bases, strongest first "
    f"(the vendor's own stated close, the venue's session calendar, the UTC "
    f"grid, else UNDETERMINED and the final bar withheld); all four write "
    f"sites in `market_data.py` now emit the whole "
    f"`series/provenance.py` `_REQUIRED` schema, so `load_provenance`, "
    f"`trusted_prefix` and `load_trusted_bars` work on a cache file for the "
    f"first time | "
    f"nothing blocks it — the DECLARATION is done. **Three things are named "
    f"and NOT done, each because it MOVES a verdict, which a declaration gap's "
    f"build may not do (R3):** (a) no consumer is switched to the trusted "
    f"prefix — doing so re-judges every result computed on the 234 daily and "
    f"456 intraday series measured today, and is Hussain's; (b) `.FOREX`, "
    f"`.HK`, `.AU` and `.KO` have NO registered session calendar, so 151 of "
    f"the 234 read UNDETERMINED and lose their final bar to the conservative "
    f"default — registering those venues is engineering, but it MOVES which "
    f"bars are trusted; (c) the 3,087 legacy sidecars read UNDECLARED until "
    f"their next fetch rewrites them, which the disposable-cache ruling "
    f"(addendum 132) makes a matter of time rather than a migration | "
    f"1 | creation-loop | M14 | "
    f"plants RED in `scripts/mc_barclose.py` (5 of 5 on {DATE}); "
    f"`scripts/measure_barclose.py` reads 0 cache sidecars UNDECLARED where it "
    f"read 3,087 of 3,087 today; a consumer reads the trusted prefix and the "
    f"size of the verdict change is recorded whichever way it goes; the "
    f"unregistered venues are registered or the conservative default is "
    f"accepted on the record; the re-score of every scenario bearing on the "
    f"bar-completeness path recorded | "
    f"`tests/test_bar_completeness.py` (23, incl. the AST determinism check "
    f"and the round trip through `trusted_prefix`); `scripts/mc_barclose.py` "
    f"7 invariants, 5 plants RED, 4 break tests run FIRST "
    f"(`artifacts/mc_barclose.json`); `scripts/measure_barclose.py` "
    f"(`artifacts/measure_barclose.json`); "
    f"`research/R-CL62-83-barclose.md` (three legs, one contrary A source) | "
    f"{N} |"
)

h = lines.index(SEQ_HEADER)
i = h + 1
while i < len(lines) and lines[i].startswith("|"):
    i += 1
assert not any(l.startswith("| L04 ") for l in lines[h:i]), "L04 already exists"
lines.insert(i, row)


def cells_of(line):
    c = line.split("|")
    assert c[0] == "" and c[-1] == "" and len(c) == 12, (len(c), line[:60])
    return c


notes = {
    "CL-62": (
        f" *Dated note {DATE} — RE-VERIFIED (fold station 1; "
        f"`scripts/measure_barclose.py`, artifact "
        f"`artifacts/measure_barclose.json`): LIVE, and RESTATED three ways. "
        f"**(1) The row's strongest number cannot be reproduced.** It says "
        f"*\"149 of the 154 are open candles at the time of measurement\"*, "
        f"which reads as 97% established; tested against each venue's own "
        f"session close, only **83 are PROVABLE** and **151 are UNDETERMINED "
        f"because the estate registers no session calendar for `.FOREX`, "
        f"`.HK` or `.AU`** — `runtime/session_calendar.py` holds exactly "
        f"`ibkr`, `kraken` and `lse`. The risk was real; the claim was not "
        f"checkable with what the estate owns. **(2) Today's count is 234 of "
        f"1,193** (127 `.FOREX`, 83 `.CC`, 21 `.HK`, 3 `.AU` — `.KO` gone, "
        f"`.HK` new). **(3) The Where cell is one site short:** "
        f"`get_daily_ohlcv` (134 series) writes the same tail. **And the "
        f"RULING this row asks for is already given, twice on 2026-08-14:** "
        f"R-TB-3 clause 1 makes the clock *\"a property of the source\"* and "
        f"refuses to guess it, R-TB-4 rules *\"Completeness is declared, not "
        f"inferred\"*, and the undetermined case was settled in the ledger "
        f"the same day — *\"declining to consume a bar whose completeness "
        f"cannot be established\"*. Nothing was newly ruled here. **THE GAP "
        f"the row did not name: 0 of 3,087 cache sidecars carry the fields "
        f"those two rules read**, so both were INAPPLICABLE to the cache "
        f"rather than merely unenforced. A fourth grain neither row names: "
        f"`to_weekly` emits the partial final week on 139 of 1,059 series, "
        f"latent because it has no caller. Folded as L04 `CR-BARCLOSE-OWNER` "
        f"(addendum {N}); the declaration is built and wired at all four "
        f"write sites, and the consumption change is left on the row.*"),
    "CL-83": (
        f" *Dated note {DATE} — RE-VERIFIED (fold station 1; the row's own "
        f"Evidence cell says *\"not re-measured by hand\"*, so it was): LIVE "
        f"and RESTATED. Not 226 of 269 one-hour files but **452 of 538 "
        f"Binance files across 1h and 15m**, by the row's own test — the last "
        f"stamp plus one interval against the file's write time. **And the "
        f"Where cell is one branch short:** it names the Binance branch only, "
        f"and the EODHD intraday branch has the same defect (**4 of 1,356** "
        f"today, small because that vendor's own publication lag usually "
        f"hides it, which is luck rather than a mechanism). The row is right "
        f"that CL-62's ruling covers it — and that ruling turns out to have "
        f"been given on 2026-08-14 (R-TB-3, R-TB-4). **Binance states the "
        f"answer and the estate discarded it:** the klines response documents "
        f"index 0 as \"Open time\" and index 6 as \"Close time\", and the "
        f"fetch loop read 0 and 4 only. Folded as L04 `CR-BARCLOSE-OWNER` "
        f"(addendum {N}): index 6 is now captured and decides, over the grid, "
        f"on the basis `VENDOR_CLOSE_TIME`.*"),
}
reg_note = {k: f" → L04 `CR-BARCLOSE-OWNER` ({DATE})" for k in notes}

changed = 0
for k, line in enumerate(lines):
    for cid, note in notes.items():
        if line.startswith(f"| **{cid}** |"):
            c = cells_of(line)
            c[5] = c[5].rstrip() + note + " "
            c[9] = c[9].rstrip() + reg_note[cid] + " "
            lines[k] = "|".join(c)
            changed += 1
assert changed == 2, changed

out = "\n".join(lines)
if path.stat().st_mtime_ns != mtime_before:
    sys.exit("ABORTED: the file changed between read and write (the concurrent "
             "session is mid-append). Nothing was written.")
orig = text.split("\n")
new = out.split("\n")
assert len(new) == len(orig) + 1
j = 0
for original in orig:
    while new[j] != original and not new[j].startswith("| **CL-62** |") \
            and not new[j].startswith("| **CL-83** |"):
        j += 1
        assert j < len(new), f"a prior line was LOST: {original[:70]!r}"
    j += 1
path.write_text(out, encoding="utf-8", newline="\n")
print(f"applied: 1 Seq row (L04) at line {i + 1}; 2 fault rows annotated; "
      f"{len(orig)} prior lines verified")
