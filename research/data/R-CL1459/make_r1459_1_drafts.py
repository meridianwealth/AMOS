"""Compose the R-CL1459-1 (ii)/(iii) door drafts from the CL-1514 reads (F345, session A13, 2026-12-22).
Prints one JSON per row to stdout with a header line; the drafts are written by the caller's redirect, never here."""
import csv, json, sys
sys.stdout.reconfigure(encoding="utf-8")
R = "research/data/R-CL1459/slice_cl1514_reads.tsv"
basis = {r[0]: r[2] for r in csv.reader(open(R, encoding="utf-8"), delimiter="\t")}
YES = "**YES** — Hussain's ruling, presented by amos-assistant"
NO_ACT = "no — his act, not a ruling; amos-assistant routes it"
ROWS = [
 # (id(s), kind, what remains, extra where)
 ("CL-878", "ask", "a wall-time budget on a close's localisation (a new number) was proposed to Hussain and never asked", ""),
 ("CL-970", "ask", "whether the data gate should refuse a not-ready cell at all (F03's founding question) was never asked; addendum 690 may bear on it and is read first", ""),
 ("CL-1004", "ask", "whether a gate run carrying `fresh_collapsed` should FAIL (how R-24 is read) was left a question for Hussain and never asked", ""),
 ("CL-361", "ask", "the provisional S10 reading that a cell the registry cannot price is charged as a rate waits on his confirm or reversal", "`adaptive_apex/execution/cost_registry.py`"),
 ("CL-728", "ask", "whether the ask tier's run cap (USD 1.00) and day cap (USD 10) become true ceilings is a money ruling never asked", "`adaptive_apex/alerts/ask.py`"),
 ("CL-762", "ask", "the provisionals R-CL762-1, -2 and -3 and whether the delay dial becomes a T2 gate wait on his word", ""),
 ("CL-911", "ask", "the self-resolved provisionals R-CL911-1 and R-CL911-2 (READY) wait on his confirm", ""),
 ("CL-722", "ask", "moving the forward stop-out basis onto EB_HC (`WALK_FORWARD_READMITTED`) is his ruling once the prior holds 30 cells", "`adaptive_apex/research/forward_expectation.py`"),
 ("CL-880", "ask", "R-CL880-1 (the forward-separation reading and starting its nightly writes) reads READY and waits on his ruling", "`adaptive_apex/health/forward_separation.py`"),
 ("CL-1339", "ask", "whether to arm the executor and the bar loop for runtime reach (order path) was asked PROVISIONALLY and never answered", "`adaptive_apex/health/runtime_reach.py`"),
 ("CL-1080", "ask", "R-CL1080-1 on the toll multiple (keep 1.0, then route a or b) was raised for Hussain and is UNRULED", ""),
 ("CL-1367", "ask", "whether a name its venue stopped listing (today 21 crypto nodes) leaves the hunt is a universe act asked and never answered", ""),
 ("CL-856", "eng", "the ruled switch `AUX_AVAILABILITY` is taken up again once the pre-registered run 2 reads (about 2026-12-31); no row carries the act", "`scripts/run_specifications.py`"),
 ("CL-679", "eng", "the step-4 experiments R-CL691-1 left owed (S1b index-only folder files, G2 act-time shell pointers) are not built and no row carries them", ""),
 ("CL-801", "eng", "the two questions addendum 1538 left (re-opening 737 for a declared class fallback; restarting the forward window for the 68 recorded fills) have no recommendation: the four steps are owed before any ask", ""),
 ("CL-767", "eng", "the parked-viewer reading needs the detach-without-exit measurement first (step 4 NOT CONFIRMED, recommendation withdrawn), then one ask", ""),
 ("CL-910", "eng", "whether the judge should read the registration record, and to do what, is a design question nobody owns; P1.1's judgement clause cannot pass meanwhile", ""),
 ("CL-979", "eng", "a 17:00 NY benchmark beside the decision price is unruled with no recommendation: the four steps are owed before it can be asked", ""),
 ("CL-881", "eng", "the switch refusing a cluster with no registered break test had no recommendation and is not ruled: the four steps are owed", "`adaptive_apex/governance/handoff_check.py`"),
 ("CL-1265", "act", "`HC.deadman.ping` reads UNCONFIGURED until Hussain puts `DEADMAN_PING_URL` in the live `.env`", "`adaptive_apex/health/deadman.py`"),
 ("CL-664,CL-1041,CL-1049", "act", "the existing temp backlog (13,519 privileged folders; 155,123 entries) stays until Hussain runs `tools/scratch_sweep.py --apply` from an elevated shell", "`tools/scratch_sweep.py`"),
 ("CL-935", "act", "the launcher is built and NOT WIRED: its scheduled tick and the move to background sessions are Hussain's acts under R-CL935-1", "`adaptive_apex/governance/launcher.py`"),
 ("CL-1387", "act", "rotating the Alpha Vantage key stays Hussain's act (addenda 1664, 1689) and is not recorded done", ""),
 ("CL-679b", "act", "R-LAW-3's managed settings file is Hussain's elevated act (step 7 of R-CL691-1) and does not exist yet", ""),
]
for ids, kind, what, extra in ROWS:
    src = [i for i in ids.replace("CL-679b", "CL-679").split(",")]
    ev = "; ".join(f"{s}: {basis[s]}" for s in src if s in basis)
    first = src[0]
    d = {"fault": f"**[GOVERNANCE]** The remaining work under settled {', '.join(src)} is carried by no OPEN row: {what} (CL-1459 backlog, R-CL1459-1 O5 {'(ii) act' if kind == 'act' else '(iii)'})",
         "where": f"`05-build/open-items.md` (the settled Status cell of {', '.join(src)})" + (f" {extra}" if extra else ""),
         "today": "the settled first word reads finished to the dispatcher, red routing, the rulings sitting and the nightly, so this remaining work is presented, handed or watched by nothing",
         "evidence": f"read 2026-12-22, session A13 (F345 / CL-1514 slice, research/data/R-CL1459/slice_cl1514_reads.tsv; R-CL1459-1 READY, research/R-CL1459-1-ask-carrier-four-steps.md): {ev}",
         "why": "work under a settled word is counted finished; a carrier row is the form every reader already reads (R-CL1459-1)",
         "owner": {"ask": "hussain — ruling; amos-assistant presents it", "act": "hussain — his act; amos-assistant routes it", "eng": "eng"}[kind],
         "needs_ruling": {"ask": YES, "act": NO_ACT, "eng": "no"}[kind],
         "fault_class": "K07", "class_comment": f"residual of settled {first} carried by no row (CL-1459)",
         "owner_module": "05-build/open-items.md", "cluster": "F345-SETTLED-RESIDUAL-BACKLOG"}
    print("###", ids.split(",")[0])
    print(json.dumps(d, ensure_ascii=False))
