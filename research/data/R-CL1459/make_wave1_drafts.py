"""Door drafts for the wave-1 NEEDS-CARRIER rows (F345 / CL-1459, session A13, 2026-12-23), by R-CL1459-1 O5.
Asks go to F360 (owner amos-assistant); acts and eng rows to F345. Three adoption waits get no row: the release
route (CL-244; ARCH-06 §28.D raises the adoption ask) carries every adoption, and they are declared in batch 9."""
import csv, glob, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
D = "research/data/R-CL1459/"
basis = {}
for f in glob.glob(D + "wave1/reads*.tsv"):
    for r in csv.reader(open(f, encoding="utf-8"), delimiter="\t"):
        if len(r) >= 3 and r[1] == "NEEDS-CARRIER":
            basis[r[0]] = r[2]
OUT = D + "door_drafts/wave1/"
YES = "**YES** — Hussain's ruling, presented by amos-assistant"
NO_ACT = "no — his act, not a ruling; amos-assistant routes it"
ADOPT = ["CL-1070", "CL-1179", "CL-1415"]
ROWS = [
 ("CL-65", "ask", "the owner contradiction between §18's promotion clause and the capital framework was raised and not resolved (addendum 686)"),
 ("CL-1427", "ask", "whether a phase-bounded cold-start seed is wanted (C-D13 says seed the first phase; the build seeds every allocating tick) is a question for Hussain"),
 ("CL-352", "ask", "registering the four spot metals' IBKR conids needs an authenticated live read on his word"),
 ("CL-1222", "act", "the dated correction to vault 01-architecture/00-ARCH-06-index.md is neither committed nor restored (an amos-assistant vault act)"),
 ("CL-847", "eng", "`research/basket_lane.py` still reads the universe's screening string, not the screening register"),
 ("CL-199", "eng", "the eight strategies with no creation-time limit were ruled \"yes recreate\" and have not been re-spawned"),
 ("CL-298", "eng", "the gate-or-not decision on the recorded §E form waits on a shadow sweep nobody runs (`creation_completeness.GATES` is False)"),
 ("CL-213", "eng", "the venue route for parked CLEAN_SERIES series was never logged (draft _drafts/A3_fault_venue.json, F270)"),
 ("CL-253", "eng", "the E3 re-measurement due about 2026-11-12 (evidence-branch gap against W exposure) was never recorded"),
 ("CL-964", "eng", "R-CL964-1 was returned to step 1 (addendum 1863) for a per-trade order-type selector, in a fresh hand"),
 ("CL-1200", "eng", "the run of record of `scripts/mc_cl1200_o4_two_fetch.py` on or after 2026-12-31 is owed"),
 ("CL-1141", "eng", "the fabric index and pass_yield are to be scored once presence_deltas matures, and the index reading's selection bias simulated before adoption"),
 ("CL-403", "eng", "the first real XAUUSD or fx-cross buy is to be read against the mid, to settle spot gold's equity segment and the autoFx contradiction"),
 ("CL-696", "eng", "R-CL696-1 was sent back to step 1 for research on tail measures and per-trade stops (addenda 1845, 1863)"),
 ("CL-1438", "eng", "the `report --corrects` flag in `tools/assignments.py` is owed (the library's record_handoff corrects= exists)"),
 ("CL-774", "eng", "the weekly paired timing print in `adaptive_apex/health/plant_weekly.py` is unbuilt, and the file's release (CL-1028) is done"),
 ("CL-1457", "eng", "the nightly receipt line was left open by choice for a later row, which was never opened"),
]
assert set(basis) == set(ADOPT) | {r[0] for r in ROWS}, sorted(set(basis) ^ (set(ADOPT) | {r[0] for r in ROWS}))
os.makedirs(OUT, exist_ok=True)
for rid, kind, what in ROWS:
    d = {"fault": f"**[GOVERNANCE]** The remaining work under settled {rid} is carried by no OPEN row: {what} (CL-1459 backlog, R-CL1459-1 O5 {'(ii) act' if kind == 'act' else '(iii)'})",
         "where": f"`05-build/open-items.md` (the settled Status cell of {rid})",
         "today": "the settled first word reads finished to the dispatcher, red routing, the rulings sitting and the nightly, so this remaining work is presented, handed or watched by nothing",
         "evidence": f"read 2026-12-23, session A13 (F345 / CL-1459 wave 1, research/data/R-CL1459/wave1/; R-CL1459-1 READY): {rid}: " + basis[rid].replace("|", "/"),
         "why": "work under a settled word is counted finished; a carrier row is the form every reader already reads (R-CL1459-1)",
         "owner": {"ask": "hussain — ruling; amos-assistant presents it", "act": "governance — amos-assistant's vault act", "eng": "eng"}[kind],
         "needs_ruling": {"ask": YES, "act": NO_ACT, "eng": "no"}[kind],
         "fault_class": "K07", "class_comment": f"residual of settled {rid} carried by no row (CL-1459)",
         "owner_module": "05-build/open-items.md",
         "cluster": "F360-SETTLED-RESIDUAL-ASKS" if kind == "ask" else "F345-SETTLED-RESIDUAL-BACKLOG"}
    json.dump(d, open(OUT + rid + ".json", "w", encoding="utf-8"), ensure_ascii=False)
print("drafts", len(ROWS))
