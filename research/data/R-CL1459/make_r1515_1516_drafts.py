"""Compose the door drafts for the 43 NEEDS-CARRIER rows of slices CL-1515 / CL-1516 by R-CL1459-1 O5 (F345,
session A13, 2026-12-23). Asks go to F360-SETTLED-RESIDUAL-ASKS (split out so a ruling never blocks F345's build,
Hussain 2026-12-23); acts and eng rows to F345. Provisionals (O5 (i)) get NO draft: they stay undeclared until
CL-1523 lets the presentation list see them (refinement 1). Writes one JSON per row into OUT; prints the plan."""
import csv, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
D = "research/data/R-CL1459/"
basis = {}
for f in ("slice_cl1515_reads.tsv", "slice_cl1516_reads.tsv"):
    for r in csv.reader(open(D + f, encoding="utf-8"), delimiter="\t"):
        if len(r) >= 3 and r[1] == "NEEDS-CARRIER":
            basis[r[0]] = r[2]
OUT = D + "door_drafts/r1515_1516/"
YES = "**YES** — Hussain's ruling, presented by amos-assistant"
NO_ACT = "no — his act, not a ruling; amos-assistant routes it"
PROVISIONAL_I = "CL-1162 CL-1366 CL-620 CL-975 CL-687 CL-1104 CL-1423 CL-932 CL-937 CL-952 CL-614 CL-1433 CL-114 CL-859 CL-22 CL-76".split()
ROWS = [
 ("CL-100", "ask", "R-CL100-1 reads READY (recommendation: keep O1) and no confirm is recorded; `append_census.py` still declares three OWED sites", "`tools/append_census.py`"),
 ("CL-742,CL-855", "ask", "R-CL742-1 and R-CL742-2 are HELD by Hussain and unruled; `disk_watch.py` stays OFF and mc_cl742's red waits on that ruling", ""),
 ("CL-760", "ask", "whether the screen should exclude hotels and music as MSCI does went to Hussain via amos-assistant and has no answer (a Sharia screening question)", ""),
 ("CL-1194", "ask", "ruling Q8 (whether the clause self-agreement stands in for accuracy) is asked of Hussain and unanswered, so that part is not built", ""),
 ("CL-1072", "ask", "the off-machine bundle backup is tagged his to re-open (addendum 863) and no row carries the question; `evidence_export.py` still reads PROVISIONAL", ""),
 ("CL-844", "act", "the Sharia quarantine of AMGN, DE, HON, TTE and SHEL is prepared and not applied, pending his act (DR02 item 5)", ""),
 ("CL-1290", "eng", "the contract owed after the next release adoption (CHFZAR's vintage ledger shows no field alternation over 48 h) is not scored; fd4d02ba is not in the adopted release", ""),
 ("CL-559", "eng", "the RATIFIED re-read when the registry prices at least 8 instruments in a family has no watcher on its trigger (0 of 22 families on 2026-12-22)", ""),
 ("CL-845,CL-802", "eng", "R6's band still needs a WIDTH: the live per_instrument_cost rows carry quoted_spread_width_bps None, so CL-802's relook stays dormant", "`adaptive_apex/execution/per_instrument_cost.py`"),
 ("CL-1413", "eng", "whether the P-R33 cut should exclude creation-refused members is left for the 2027-Q1 boundary with no row to raise it then", ""),
 ("CL-835", "eng", "`scripts/mc_f168_falling_rule.py`'s R24 is still a string, and the dict R24 owed is unbuilt", "`scripts/mc_f168_falling_rule.py`"),
 ("CL-931", "eng", "`HC.arch.artifact_records` has no planter in benchmark.py's PLANTERS; a planter is a separate build nobody holds", "`adaptive_apex/health/benchmark.py`"),
 ("CL-1045", "eng", "`tools/handoff_check.py` does not refuse a close while `tools/ruled_acts.py --cluster` exits 1; the row amos-assistant was to route was never logged", "`tools/handoff_check.py`"),
 ("CL-1076", "eng", "the K1 band test needs its own pre-registration and a read on about 60 unseen ADMISSIBLE replays; none exists", ""),
 ("CL-1282", "eng", "no caller passes `now` to DataIntegrityGate.evaluate: threading the clock through RuntimePipeline.process_market_event is unbuilt", "`adaptive_apex/runtime/pipeline.py`"),
 ("CL-917", "eng", "a symbol reused inside one file (NFX, NVLS, WIN) is not seen by the date rule; cutting a file at a hole was not broken alone", ""),
 ("CL-984", "eng", "the (r2) re-check of S-BG-8878/10385/12567 owed after adoption has not run (convention_recheck.jsonl last written 2026-11-20)", ""),
 ("CL-1026", "eng", "ARB-USD.CC 2015-16 carries 9 zero-volume bars, left as an identity question with no row", ""),
 ("CL-514", "eng", "R-CL514-1 (ii)'s strategy figures (content rule 3) are a separate build raised as its own row, and that row was never opened", ""),
 ("CL-764", "eng", "whether a dead importer (NO_READING) should refuse a landing owes its four steps before it can go to Hussain", ""),
 ("CL-813", "eng", "the off-path T1 readers (pending_carry, monitors T1 counts, holder_restatement, forward_lane, watcher) read both series and none uses series_seam", ""),
 ("CL-48", "eng", "link 3 reads PENDING AN ADOPTION ENVIRONMENT, owed by a fenced creation-loop arm or a switchback, and no row holds it", ""),
 ("CL-967", "eng", "the fx candle store has no scheduled refresh (newest row 2026-10-16); its first reader CL-962 built a reader only", "`scripts/build_fx_candles.py`"),
 ("CL-815", "eng", "R-CL815-1 owes its four steps before it can be presented; no four-step note exists", ""),
 ("CL-946", "eng", "R-CL946-5 (the batched close) is asked only after its shadow trial (10 nights, then H1-H3 read); no row runs or reads the trial", ""),
]
seen = set()
for ids, *_ in ROWS:
    seen |= set(ids.split(","))
missing = set(basis) - seen - set(PROVISIONAL_I)
extra = (seen | set(PROVISIONAL_I)) - set(basis)
assert not missing and not extra, (sorted(missing), sorted(extra))
os.makedirs(OUT, exist_ok=True)
for ids, kind, what, where in ROWS:
    src = ids.split(",")
    ev = "; ".join(f"{s}: {basis[s]}" for s in src)
    d = {"fault": f"**[GOVERNANCE]** The remaining work under settled {', '.join(src)} is carried by no OPEN row: {what} (CL-1459 backlog, R-CL1459-1 O5 {'(ii) act' if kind == 'act' else '(iii)'})",
         "where": f"`05-build/open-items.md` (the settled Status cell of {', '.join(src)})" + (f" {where}" if where else ""),
         "today": "the settled first word reads finished to the dispatcher, red routing, the rulings sitting and the nightly, so this remaining work is presented, handed or watched by nothing",
         "evidence": f"read 2026-12-22, session A13 (F345 / CL-1515 and CL-1516 slices, research/data/R-CL1459/slice_cl1515_reads.tsv and slice_cl1516_reads.tsv; R-CL1459-1 READY, research/R-CL1459-1-ask-carrier-four-steps.md): {ev}",
         "why": "work under a settled word is counted finished; a carrier row is the form every reader already reads (R-CL1459-1)",
         "owner": {"ask": "hussain — ruling; amos-assistant presents it", "act": "hussain — his act; amos-assistant routes it", "eng": "eng"}[kind],
         "needs_ruling": {"ask": YES, "act": NO_ACT, "eng": "no"}[kind],
         "fault_class": "K07", "class_comment": f"residual of settled {src[0]} carried by no row (CL-1459)",
         "owner_module": "05-build/open-items.md",
         "cluster": "F360-SETTLED-RESIDUAL-ASKS" if kind == "ask" else "F345-SETTLED-RESIDUAL-BACKLOG"}
    json.dump(d, open(OUT + src[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False)
    print(kind, ids)
print("drafts", len(ROWS), "provisionals left undeclared (O5 (i))", len(PROVISIONAL_I))
