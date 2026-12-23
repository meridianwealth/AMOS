# R-CL1523: the presentation list cannot see a provisional written in the current wording

Session A12, worktree wt-A12, F35-SITTING-RULING-ROUTE, 2026-12-23. Row CL-1523 was logged by A13 (F345 / CL-1459,
door lines 7ce8ac23). Owner eng, ruling no. A13's gate already exists: `scripts/mc_cl1459_ask_carrier.py`,
pre-registered in `research/R-CL1459-1-ask-carrier-four-steps.md` section 4, result
`research/data/R-CL1459/gate_ask_carrier_e790e6dc.txt`, GREEN. This build reuses that gate's reader and its
80-character clause rule, and adds the two halves the gate recorded as out of its scope.

## Route

Claim: `adaptive_apex/health/governance_interval.py` reads
`_MADE = re.compile(r"self[- ](ruled|resolved)|provisionally applied|RESOLVED-PROVISIONAL", re.I)`. The ledger's
wording since ledger 0766b79b is "PROVISIONAL R-CLn-k ... for Hussain's review", so `ledger_provisionals` never
lists those provisionals, and `alerts/rulings.py` `provisionals` / `presentation_list` never present them.
Step 1 (our own data) answered it: A13's file `research/data/R-CL1459/provisionals_missed_2026-12-22.txt` holds
62 such RULINGS paragraphs. Step 4 (consumers): `rulings.provisionals` and `presentation_list`, and I52's count
(`assess`), read this one enumeration (CL-105).

## Differential

1. **The reader's vocabulary is short (the row's reading).** Add the PROVISIONAL-beside-an-R-id form. This is
   necessary, and A13's gate shows it reaches. On its own it is not sufficient, as 2 and 3 show.
2. **The ledger repeats a provisional.** A later RULINGS line names the same R-id PROVISIONAL again ("R-CL796-1 to
   R-CL796-4 (addendum 1364) stay PROVISIONAL with Hussain"). The candidate alone lists each mention as a new
   provisional. On the live ledger, 37 of its 76 additions are such references (`research/cl1523/measure_readers.out`).
   A13's gate recorded this as "a known over-count" (its T2). Each extra one is a second presentation of a ruling
   to Hussain, which R2 forbids ("do not re-ask").
3. **The confirm reader cannot read how the ledger records his word on an R-id.** That form is "R-CL768-1 RULED by
   Hussain, ...". `_CONFIRM` reads only confirmed / ratified / "RESOLVED (Hussain", and only on "addendum N" for a
   ledger provisional. Every newly visible provisional he had already ruled would be listed as waiting, and asked
   again. Measured: 26 of the 39 newly made addenda have a later sentence naming their id beside a confirm word.

All three are the same gap, seen from three sides: the reader sees the PROVISIONAL form neither when it is made
nor when it is ruled.

## Gap

What is missing: a reader of the provisional's lifecycle in the ledger's current wording. That means made once,
at the first addendum naming the R-id PROVISIONAL, and settled when each of its R-ids reads ruled after it. What
the system does today without it: it lists none of them, so they are never presented and never confirmed. The
narrow fix alone would list every mention as a separate provisional and leave the ruled ones waiting.

## Classification

None of the stop kinds apply: no money, no venue, no universe, no compliance, no amendment, no external send. It
is a governance reader. `PROV_CHARS = 80` is A13's gated figure, kept as it was gated. It decides only whether a
provisional is listed.

## Pre-mortem

Assume this failed a month from now. Why?
(a) **A waiting ruling reads settled.** This is the dangerous direction, because the list then hides it. The
reader is guarded four ways, each a plant: a waiting word or "not ruled" in the sentence; a negator just before
the verb; a verb inside a parenthesis opened after the id (the live addendum 1182 case, R-CL652-2, fixed
mid-build); and "RULED in part" (live, addendum 1717, R-CL96-1). The newest ruling must also be strictly newer
than the newest open mention (live, addendum 1931: R-CL77-2's period ruled and W1b "still PROVISIONAL"; 1932 then
ruled it whole). Every one of the 67 settles on the live ledger is printed with its ruling sentence in
`research/cl1523/audit_settles.out`, and I read them all.
(b) **An amended provisional hides.** "R-CL897-1 AMENDED to C7" re-names an R-id already made, so it reads as a
reference, and the amendment is presented under the first addendum, not separately. This is a stated limit.
(c) **A ruling naming several ids governs only the nearest.** "R-CL1108-1, ..., and R-CL1129-1 RULED" settles only
R-CL1129-1. The rest stay waiting. That is conservative: an extra presentation, never a hidden ruling.
(d) **Time.** `assess` on the live ledger takes 2.0 s shipped and 2.8 to 3.8 s built (one more cached pass). This
is within CL-1342's emit budget; `tests/test_cl1342_emit_budget.py` passes.

## Research

| Grade | Source | What it says, scope | Used |
|---|---|---|---|
| D (our own) | A13's gate, `scripts/mc_cl1459_ask_carrier.py` (pre-reg c37e8b2d, result e790e6dc) | the candidate reader reaches 20 of 44 rows; it over-counts references (T2, recorded) | yes: the made reader and its 80-character rule, unchanged |
| D (our own) | `research/cl1523/measure_readers.out`, `measure_list.out`, `audit_settles.out` (this build) | the over-count is 37 addenda; the settles are each read by hand | yes |
| contrary | the gate's own position: "over-count costs a presentation, not a miss" | an over-count is cheap, so dedupe is not needed | weighed and rejected: a presentation of an already-ruled question is a re-ask, which R2 forbids, and 37 duplicates is not marginal |
| — | external literature | none bears on a ledger's own wording | NOT USED |
| A | Chapman, Bridewell, Hanbury, Cooper and Buchanan (2001), "A simple algorithm for identifying negated findings and diseases in discharge summaries" (NegEx), Journal of Biomedical Informatics 34(5):301-310, doi:10.1006/jbin.2001.1029 | the trigger-plus-window method of reading negation scope, which `_VERB_NEGATED`, `_NOT_RULED` and the clause window here resemble | NOT USED: not read in full this session (addendum 1833); the rules here rest on the ledger's own sentences, each planted |

**Graded leg: none read in full**. The question is how this estate's own ledger words its provisionals and its
rulings, which only the ledger can answer; no external source was read in full, and none is leaned on.

## Reconciliation

Code: `_MADE` predates the wording; `_CONFIRM` predates the "R-id RULED" form. Vault: CL-1523's row names the made
side only. Research: A13's gate proves reach and names the over-count. Where they disagree is the cause: the row
and the gate saw the made side, and the record of rulings (addendum 1923's batch, "R-CLn-k (CL-n) is RULED by
Hussain, 2026-12-23, as built PROVISIONAL under addendum N") shows the settle side carries the same wording. This
is a stale reader, not a stale document.

## Measurement

Measured on this tree against the live ledger (`research/cl1523/measure_list.py`, the shipped module loaded from
HEAD cc2fb968): shipped 282 provisionals, 140 waiting; built 327 provisionals, 118 waiting. 45 are newly listed
(29 waiting, 16 already ruled). 51 that were listed as waiting now read settled by a recorded ruling of their
R-id. None are dropped. Plants on HEAD cc2fb968: `research/cl1523/plants_on_head_cc2fb968.txt` (10 failed,
3 passed; the settle twins fail on HEAD because the made half they stand on is missing).

## Simulation

**Simulation leg (planted run):** tests/test_cl1523_provisional_wording.py

No figure in a decision path moves. The leg is the planted run over the live ledger's own failure forms (made
wording, reference, R-id ruling, parenthesis, partial, same-addendum hold), plus the live-ledger measurement above.
It checks every scenario A13's gate covered: P1, P2, T1, and T2 (now read as a reference when its id was made
earlier).

## Residual

Amended provisionals present under their first addendum, and a multi-id ruling sentence settles only its nearest
id. Both err toward presenting, never toward hiding. Residual: none.

**Agreement:** A13's gate, the live measurement and the row agree on the made side. They disagree on whether the
over-count matters: the gate says it is cheap, and R2 and the 37 measured references say it is a re-ask. The build
follows R2. The settle side came from the record of rulings, which neither the row nor the gate read.

## A13's gate on this build (a finding, not a change to the gate)

`scripts/mc_cl1459_ask_carrier.py`, unchanged, is GREEN on today's ledger with the shipped module
(`research/cl1523/gate_cl1459_shipped_today.txt`) and RED with this build (`research/cl1523/gate_cl1459_on_build.txt`):
K1 lists 8 rows "not listed" unsettled. Each one's carrying provisional now reads settled by a ruling the ledger
records, so the asks were answered after the gate ran on 2026-12-22. Read in `research/cl1523/audit_settles.out`:
CL-1262, CL-1403, CL-1198, CL-1263 and CL-1142 ("R-CLn-1 (CL-n) is RULED by Hussain, 2026-12-23", addendum 1923);
CL-1346 and CL-1184 ("RULED by Hussain, 2026-12-23: *yes to all provisionals which have been through th four step
method*", addendum 1926); CL-558, carried only by ADD-1265, whose R-CL733-1 was RULED S4 at 1294 (its own
R-CL558-1 is in ADD-1081, under addendum 1096's blanket ratification for both readers). K1 asserts "listed
unsettled", which holds only for a reader with no settle half. Per R3, the gate is not edited. This goes to
amos-assistant for A13: those seven asks of F345 read ruled.

### Break test F35-SITTING-RULING-ROUTE#1
- attack the check's own claim :: `research/cl1523/audit_settles.out` (every settle read against its ruling sentence; two false settles found and fixed, the parenthesis case at addendum 1182 and "RULED in part" at 1717, plants `tests/test_cl1523_provisional_wording.py`) and `tests/test_cl1570_1571_ruling_record_wc.py` (a writer that never settles is refused, not overwritten)
- include files I did not write :: `research/cl1523/gate_cl1459_on_build.txt` (A13's gate on this build) and `research/cl1523/measure_list.out` (the live ledger and build order, written by every session)
- vary the world size :: `research/cl1523/measure_list_ledger_df4f08ea.out` (the ledger at df4f08ea, 2026-12-05: 229 to 254 provisionals, 6 settles, against 282 to 327 and 51 settles today) and `research/cl_f35_wc/measure_wc_window.out` (the full 4.3 MB register)
- try the obvious fix and show it is wrong :: `research/cl1523/measure_readers.out` (the candidate reader alone: +76 made, 37 of them references to an earlier provisional, each a re-ask) and `research/R-CL1570-1571-ruling-record-wc-write.md` Pre-mortem (e) (commit-first refused by the route: "the blob drops 1 line(s) that HEAD AND the working tree both carry")
- run it where I did not write the tests :: `research/cl1523/focused_build.txt` and `research/cl_f35_wc/focused_build.txt` (tests/test_record_ruling.py, tests/test_governance_interval.py, tests/test_cl105_presentation_route.py and the censuses, all by other sessions)
- reproduce on the unchanged code first :: `research/cl1523/plants_on_head_cc2fb968.txt` and `research/cl_f35_wc/plants_on_head_7e397d52.txt`
- walk it on the AST, not on a string :: `research/cl_f35_wc/ast_lock_walk.out`
