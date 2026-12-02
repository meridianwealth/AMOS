# R-CL785 — the decision store's key: write it, refuse a count without it, declare the old rows

Session A4, worktree wt-A4, 2026-12-02. Cluster F23-TESTING-ENGINE-LOG, row CL-785 (register row D10,
`HC-DQ-DECISION-KEY`; "Needs a ruling": no). CL-809, the cluster's other row, is on the live order path
and is not built here (see section 9).

**Simulation leg (planted run):** tests/test_cl785_decision_key.py

## 1. Route (R4)

**The claim** (vault `05-build/open-items.md`, row CL-785): *"Runtime decision records carry no identifier
and no data time, so no reader can key, deduplicate or date a decision, and counts over them are still
returned."* FILE `adaptive_apex/runtime/trade_recorder.py`, QUOTE (HEAD 065d11ec):
`def record_decision(self, payload: dict) -> None: self._append(self.decisions_path, payload)`.

- Step 1, our own data: measured below (section 4). Every row of the three stores lacks the key.
- Step 2, the failing thing's own docstring: `record_decision` had none. `order_event_log.py`'s header
  names the defect: *"`artifacts/live/decisions.jsonl` carries no id and no timestamp (12,513 rows ...)"*.
- Step 3, the provenance and its scope: CL-70 (F23, addendum 615) keyed the LIVE bot's row (`live_bot.py`:
  *"CL-70: the decision row gets an id and its ORIGIN time (the market event's own clock)"*). Its scope was
  the live path only. The PAPER path (`paper_bot.py`, written by `run_paper_live_loop.py` into
  `artifacts/paper/`) was never keyed, and the recorder enforces nothing.
- Step 4, who consumes it: grep of `decisions.jsonl` / `decisions_path` across `adaptive_apex/`, `scripts/`
  and `tools/`: no production reader. `reconciler.py` says *"decisions.jsonl has no stable id ... reports
  honestly when ids are absent (UNIDENTIFIABLE)"*; `scripts/mc_diagnosability.py` scores the store
  `"id": False, "ts": False`. DR03 defers the counterparty-act pointer until *"a real per-record key exists"*
  (register row D10).
- Step 6, the ledger: D10 done-when, verbatim: *"every record carries a stable per-record key and the
  DATA's own timestamp, never the wall clock; the 12,513 existing records are either back-filled from
  their own content or declared unkeyable by name; and a count read from these files is refused rather
  than returned while the key is absent"*.

Step 3 answered. The claim SURVIVES as a defect: the live writer was keyed, the paper writer and the
recorder's contract were not, and the old rows and any count over them were never dealt with.

## 2. Differential

- **G1, a writer gap.** A caller omits the key. Evidence for: `paper_bot.py`'s payload at HEAD has no
  `decision_id` or `ts_origin`. Evidence against it being the WHOLE gap: the live bot is already keyed, yet
  the store still holds 12,513 unkeyed rows and nothing reads them safely.
- **G2, a contract gap at the recorder.** `TradeRecorder.record_decision` accepts any payload, so every
  new caller can re-create G1. It separates from G1 because fixing `paper_bot` alone leaves the next
  caller free to write an unkeyed row. The harness drives (`apex_harness_m11.py`) and
  `run_paper_live_loop.py` both build their own `TradeRecorder`.
- **G3, a reader and residue gap.** Nothing declares the old rows, and no reader refuses a count. It
  separates from G1 and G2 because, even with every future row keyed, the files would still open with
  1.54 million id-less rows that any count would mix in.

The evidence (sections 1 and 4) shows all three, and D10's done-when names all three. The gap is G1, G2
and G3 together, at `trade_recorder.py`.

## 3. Gap (R3)

**Missing:** a decision-row contract (key plus data time, enforced at write), a keyed reader that refuses
a count over unkeyed rows, and a named declaration of the rows that can never be keyed.
**What the system does today in its absence:** the paper path appends id-less rows; any caller can; the
three stores hold 1,542,105 id-less rows (section 4); a count over them would be returned.

**What the mechanism does that the check does not require:** the WRITER refuses an unkeyed row, and a key
that disagrees with the row's own fields, so the defect cannot be re-created by a new caller. A store
shorter than its declared boundary is refused as rewritten (S6). Unreadable lines are counted apart.

## 4. Own measurement (leg 2) — measured on this tree's live stores, 2026-12-02, read only

Measured with a Python line scan of the live tree `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`:

| Store | Rows (lines) | Bytes | With `decision_id` | With `ts_origin` | Not JSON | Last write |
|---|---|---|---|---|---|---|
| `artifacts/live/decisions.jsonl` | 12,513 | 11,704,868 | 0 | 0 | 0 | 2026-05-01 |
| `artifacts/paper/decisions.jsonl` | 129 | 131,145 | 0 | 0 | 0 | 2026-08-05 |
| `artifacts/paper_test/decisions.jsonl` | 1,529,463 | 4,405,447,413 | 0 | 0 | 48 | 2026-11-13 |

Read from the first rows: no field of any kind carries a time (`symbol, venue, status, stage, decision,
intent, compliance_allowed, alpha_model, ...`). **Back-fill from the row's own content is therefore
impossible**, so D10's other branch applies: declared unkeyable by name. The live bot's keyed row (CL-70)
has never reached the live store: its last write predates CL-70. `paper_test` is F177's planted residue
(F165 / CL-386 moved the harness writer to a temp folder). It is declared here and not judged here.

## 5. Classification

Against the delegation interval: no money, no venue order, no universe or compliance change, no §51 or
§46.3 amendment, no external send, no new number in a decision path. The declared figures are
measurements of stores, read by no decision. **Not an append-only rewrite:** the stores are not touched.
The declaration lives in code (`UNKEYABLE_DECLARED`), and S6 is enforced by refusing a store that shrank.
Buildable without a ruling (the row's "Needs a ruling" cell reads no).

## 6. Pre-mortem — assume this failed in a month: why?

1. **A caller passes an event with no `ts`, and the paper loop crashes.** `pipeline.py` reads
   `market_event.get("ts")` defensively, so some caller may omit it. Mitigation: the refusal is loud and
   names the cause. A decision on a bar with no time is the defect D10 names, and is not to be papered over
   with the wall clock (S8). Every in-tree test driving `PaperBot` supplies `ts` (focused set, section 10).
2. **The key collides.** Two venues, the same symbol, the same bar. The estate's convention
   (`pipeline._open_decision`, `LiveBot`) is `symbol@ts` and is not changed here, because a second
   convention would be R-002's shape. A same-key repeat is counted once and REPORTED (`duplicates`), not
   hidden. Recorded as a limit (LEFTOVERS).
3. **The declaration goes stale.** The `paper_test` store grows again. Rows after the boundary are held to
   the key, so a re-growing planted writer makes `count_decisions` refuse rather than return. That is the
   intended alarm.
4. **A reader bypasses `count_decisions`** with its own `json.loads` loop. No such reader exists today
   (section 1, step 4). The next one is the residual risk.

## 7. Research, graded

Read by a research leg on 2026-12-02 (primary texts fetched). Helland CIDR 2015 and ACM Queue 2012 could
NOT be fetched (403s, undecodable PDFs) and are **not cited**.

| Grade | Source | Quote | What it decided |
|---|---|---|---|
| A | Overeem, Spoor, Jansen & Brinkkemper, JSS 178 (2021) 110970, §7 | "In-place transformation should only be used by those systems that do not require immutability or an audit log." | the old rows are not rewritten; declared, kept whole (S6) |
| A | same, §7 | upcasting "retains the immutability of the event store" | the reader handles the old prefix; the store is not touched |
| A | Delegated Reg. (EU) 2017/589 (RTS 6) Art. 28 | firm "shall immediately after order submission record the details of each submitted order" | key and time at the moment of writing, enforced at the writer (BY ANALOGY: spot crypto is not a MiFID instrument) |
| A | RTS 6 Annex II, Table 3 field 5 | "Internal code ... provided that the code is unique per trading day and per financial instrument" | a per-instrument key: `symbol@ts` is unique per instrument per bar |
| A | same, Table 2 field 27 | "The exact date and time ... when the decision to deal was made" | `ts_origin` is the decision's data time |

**Counter-sources read.** Overeem et al. §4.2 (A): *"8 out of the 19 ESSs never change an event"*, so 11
of the 19 systems change events in some degree. In-place change is common practice, but the same paper
limits it to systems needing no audit log, which ours is. Johndrow, Lum & Dunson, arXiv 1703.04955
(**E**: a preprint, not shown replicated): *"relatively accurate estimation of the total population size
is possible even when entity resolution is inaccurate"*. This argues that refusing every count is broader
than needed. It is not adopted: its scope is population-size estimation, and D10's ruled done-when is
refusal. It is recorded as worth pre-registering if a reader ever needs an estimated count over the
residue.

## 8. Reconciliation — code, vault, research

- **Code against vault:** the vault's D10 *"12,513 records"* is right for the live store and silent on
  `paper/` (129) and `paper_test/` (1,529,463). That is a stale document and an incomplete one: the
  register row names only the live store. The code at HEAD had keyed the live writer (CL-70) while the
  register still read OPEN, so the intent was half-built.
- **Vault against research:** D10 allows "back-filled from their own content". Overeem limits in-place
  change to systems with no audit log. Both are satisfied by declaring, since nothing can be back-filled
  (section 4).
- **Code against research:** RTS 6 asks for an ascending event sequence (Annex II field 25). That belongs
  to `order_event_log.py` (CL-70 built a per-file `seq` there). The decision store's key is per decision,
  not per event, and gets no sequence here.

## 9. CL-809 — not built here

CL-809 (L19 (b)-(e): cash ledger leg, venue-held stop, outage classifier, neutral probe, IBKR cOID echo) is
the live order path. Its ruling cell reads *"CL-174's exit design; R-F23-1; hand-trading a quarantined
book"*. The F247 rule keeps live-order rows from a provisional build. The claim refused F23 on it
(2026-12-02). The split under the standing rule (ledger 2e335c1a) was proposed to amos-assistant.

## 10. Break test before adopting

- **Reused holdout, hindsight labels, small N per cell:** no fitted figure, so none applies.
- **Uncounted trials:** one design built and tested. The plants were written before the build and ran RED
  on HEAD: 11 of 11.
- **Cost differences:** none. Reading `paper_test` skips 4.4 GB by seek and does not scan it.
- **A settled ruling it re-opens:** none. CL-70's live key is kept byte-identical (`symbol@ts`). The
  recorder only stamps `v`.
- **An existing module it duplicates:** `order_event_log.OrderEventLog` is the ORDER-EVENT journal (per
  event, seq, checksum). This is the DECISION store's contract. `restart_recovery.DecisionJournal` is in
  memory. `capability_inventory --check "decision key"` found only `series/cache_provenance.py`, which is
  unrelated.

**Agreement:** the measurement (no row has a key or any clock), the research (do not rewrite an
audit-bearing store; record identity and time at the decision) and the planted run (11 plants RED on HEAD,
11 green after) agree on declare-not-backfill and refuse-at-write. They DISAGREE on refusing every count:
Johndrow et al. say some counts can be estimated without identity. The ruled done-when governs, and the
disagreement is recorded as an E-grade experiment, not adopted.
