# R-CL307 — a ruling recorded once, from the ledger (F35, CL-307, addendum 773)

*2026-10-17, session prod-f7, assigned by amos-assistant under ledger addendum
773's dated note of 2026-10-17. Two acts in two commits: the writer
(`tools/record_ruling.py` over `adaptive_apex/governance/ruling_record.py`) and
the sitting's report-only ledger reader (`rulings.ledger_contradictions`).*

## §0 Pre-registration

- `artifacts/mc_cl307_ruling_record/preregistration.md`, sha1
  `07fd6b1574edc2d82fb5123b5c50709d3ab8e921`, hashed before any code ran.
- Addendum 1, sha1 `31adc461d8a807b83f8c8b79ffbc1455ef88618f`, hashed before
  the gate's first run. It discloses the dry runs, the vacuous first `whole_file`
  plant (0 of 301 rows changed) and CL-48's ruling-id form, and it fixes W3's
  ambiguous reading.

## 1. Route (R4) — the defect claim, with its file and quote

- **Claim:** a ruling in the ledger does not leave the blocker list.
- **Read at:**
  - `adaptive_apex/alerts/rulings.py` `ruling_cell`: *"anything else
    UNREADABLE: QUEUED, saying so"*;
  - `tools/fold_clusters.py` `--blockers`: `q = RL.queue(str(REPO), vault)`,
    then `blocked by` from that queue;
  - `_fault_log_items`, which reads `c[7]`, the vault cell, and the ledger
    only to check that a RULED cell's cited addendum exists.
- **No step explains it away.** Step 5 (the store of what happened) is the
  ledger, which holds addenda 751, 759, 765 and 768. Its RULINGS lines name
  the rows, and the cells (vault acc3cb6) read UNREADABLE or OWED.
- **Clause (a):** the two owners contradict each other, and that contradiction
  is the finding.

## 2. Gap (R3)

- **Missing:** a writer from the record (the addendum) to the cell; a read of
  the record by the sitting; a hand-on from a ruled row to a session.
- **What happens today without them:** a session writes the cell by hand in
  any shape, or not at all, and the board names the ruled row as a blocker
  until someone notices. That was about 18 hours for four rows on 2026-10-16.
  On 2026-10-17, CL-310 (ruled by addendum 779) was in the same state when act
  2's section first printed.
- **What the mechanism does that the acceptance check does not require:**
  - it writes the cell from the addendum with the verbatim quote;
  - it proves that only the named cells changed, in the working copy and the
    commit;
  - it recovers a replaced lead from the record and not from memory;
  - it routes every ruling to the assignments ledger whether or not a session
    is named;
  - it names, on the board, every row the ledger says is ruled while its cell
    does not.

## 3. Classification

- **Act 1** adds a writer and changes no check.
- **Act 2** is a reader in the sitting. It was pre-registered to RETIRE queue
  items. Its refutation clause fired (§5), so it ships REPORT-ONLY and `queue`
  is unchanged. No check changed in either act.

## 4. Simulation — `scripts/mc_cl307_ruling_record.py`

Every world runs on a clone of vault HEAD and on a fixture repo that holds a
COPY of the ledger. The real vault and the real ledger are never written.

| Run | W1 | W2 | W3 | W4 | W5 | L3 |
|---|---|---|---|---|---|---|
| seed 20261017 (v1 record) | GREEN | GREEN | GREEN | GREEN | **RED** | GREEN |
| seed 20261017 (v2) | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN |
| seed 7 (v2) | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN |
| seed 1017, fresh, once (v2) | GREEN | GREEN | GREEN | GREEN | GREEN | GREEN |
| plant `no_rulings_check` (20261017, 7) | **RED** | GREEN | GREEN | GREEN | GREEN | GREEN |
| plant `whole_file` (20261017, 7) | GREEN | **RED** | GREEN | **RED** | GREEN | GREEN |
| plant `keep_lead` (20261017, 7) | GREEN | GREEN | **RED** | **RED** | **RED** | GREEN |
| plant `no_requeue_check` (20261017, 7) | GREEN | GREEN | **RED** | **RED** | **RED** | GREEN |

**Disclosed:**
- **The v1 RED:** in the first run W5 read RED. CL-284's cluster F10 had closed
  between the pre-registration and that run, and the board never lists a DONE
  cluster. That run's record is kept (`gate_seed20261017.json`).
- **A second defect, in the board:** it prints waves 1–2 only, so an owner in
  wave 3 or later was invisible. Two fixes, together making v2:
  - `--status` lists every OPEN assignment, under "ASSIGNED — who is building
    what";
  - W5 picks the first real row whose cluster is live.
- **`whole_file` is RED on W4 as well as W2.** The rewrite it plants also runs
  in the real-five replay. The plant is not RED on exactly its invariant, as
  the pre-registration asked. That is reported here and not re-cut.
- **`keep_lead` and `no_requeue_check` are RED on W4 and W5 as well as W3.**
  Two of the real five (CL-279, CL-284) carry replaced leads, so the real
  replay needs the same recovery step that W3 plants out. That is the same
  defect reaching the real rows, not a second one.
- **W4 weakens as the world moves.** Re-run on vault 98ec63d after the gate's
  fixture writes were routed through `gate_report.write_record` (the census,
  CL-275): seed 7 is GREEN, and `keep_lead` is RED on W3 only. CL-279 (F47) and
  CL-284 (F10) were FOLDED in between, and a closed row never queues, so W4
  reads those two trivially. W3 is the invariant that carries the
  replaced-lead case, and it is a fixture that does not move. The committed v2
  records name the vault HEAD they ran on.

**Act 2's plants**, run against `tests/test_rulings_ledger_record.py`:
- `substring_id` (the id read as a 1–2-digit prefix) reads RED on S4, and on
  S1 and the report-only test.
- `ignore_partial` reads RED on S5 only.

## 5. Measured on our stores (S6, read-only, 2026-10-17)

The ledger reader, run on the real queue (104 items), names three to retire:

| Row | Addendum | Adjudication |
|---|---|---|
| CL-105 | 718 | ruled whole: the route through the assistant answers "whether and how provisionals enter the sitting" (amos-assistant) |
| CL-45 | 767, option (D) | **NOT whole**: (D) is a step, and the choice of object (A ensemble vs B pooled) is still Hussain's (amos-assistant) |
| CL-51 | 767, option (D) | **NOT whole**: the merge line is still his |

- The RULINGS segment for 767 carries none of the partial words, so no wording
  guard could exclude it without guessing.
- **The refutation clause therefore fires:** act 2 ships REPORT-ONLY. The board
  section "LEDGER SAYS RULED, CELL DOES NOT" lists the rows to resolve, and a
  blocker clears only through `tools/record_ruling.py`, the one writer.
- On its first live print the section listed CL-45, CL-51, CL-105 and CL-310.

## 6. Research (graded; both ways)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Kleppmann 2017, *Designing Data-Intensive Applications* (O'Reilly), ch. 11 and 12, "derived data" | a value kept in two systems needs one system of record, with the other derived from it, or the two drift | **for** the writer: the cell is derived from the addendum and never hand-kept |
| A | Fowler 2005, "Event Sourcing" (martinfowler.com/eaaDev/EventSourcing.html) | state is a fold of an append-only event log | for recording every ruling as an assignments event, so that UNASSIGNED is a fold |
| A | Parasuraman & Manzey 2010, "Complacency and bias in human use of automation", *Human Factors* 52(3) | automation that silently decides for the operator is trusted past its accuracy | **against** silent retirement: for act 2 being report-only |
| B | the estate's own register_shape (F46, addendum 669) and CL-103 (ledger staging) | hand edits to shared registers lose rows; a proof per row is the defence | for the only-named-cells proof |
| D | this note's §4–§5 | the writer clears the four ruled rows on a clone; the ledger reader would have retired two rows that are still his | for act 1 as built, and for act 2 report-only |

**Agreement:** the legs agree.
- The register cell must be derived from the ledger by one writer that proves
  its write (Kleppmann; the estate's own register history).
- A reader that silently retires items on a line it cannot fully interpret
  would hide a choice still owed (Parasuraman & Manzey). §5 measured exactly
  that case in 767.

## 7. What remains — the honest limits

- **Not yet:** the writer has not run live on the real register. Its first
  live run waits on Hussain's permission in the session that runs it, after a
  vault write was refused in this session on 2026-10-17.
- **Unbuilt here:** the assignments ledger has no `ruled` event yet (prod-18,
  F91). Until it exists, `--unassigned` records nothing, and the nightly
  condition, a ruled row with no open assignment for more than 1 run day, has
  nothing to fold. Both are handed to prod-18.
- **Out of scope:** dated notes that record a ruling UNDER an older addendum
  (the "four answers" note under 665) carry no RULINGS line, and the reader
  does not see them. The writer takes them only by `--addendum` of the note's
  own addendum, which is a stated gap.
