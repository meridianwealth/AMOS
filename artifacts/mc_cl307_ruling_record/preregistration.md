# CL-307 — pre-registration (§0), written BEFORE any code or measurement

*2026-10-17, session prod-f7, assigned by amos-assistant under ledger addendum
773's dated note (2026-10-17). Its sha1 is recorded beside it in
`prereg_sha1.txt` before the gate's first run. Any later change is an ADDENDUM
file with its own hash, never an edit here.*

## The gap (R3), named before the build

A ruling lands in `MILESTONE_LEDGER.md` as an addendum whose `RULINGS:` line
reads `one ruled by Hussain <date>, verbatim above (CL-nnn, ...)`. The rulings
sitting (`adaptive_apex/alerts/rulings.py` `queue`) and the cluster board
(`tools/fold_clusters.py --status`, whose "blocked by" IS `queue`) never read
that line. They read only the vault register's hand-written Needs-a-ruling
cell. The cell is free text and its reader is structural. Today:
- a replaced lead reads UNREADABLE and stays queued (CL-279, CL-284);
- an unwritten cell reads OWED and stays queued (CL-143, CL-72);
- nothing turns a ruled row into an assignment.

Measured on vault HEAD acc3cb6 (CL-307's evidence cell). Four ruled items read
as blockers for about 18 hours.

**What the mechanism does that the acceptance check does not require:**
- It writes the cell FROM the addendum, quoting the ruling verbatim, so the
  register stops being a second, hand-kept owner of the fact.
- It proves that exactly the named cells changed.
- It recovers a replaced lead from the record and not from memory.
- It records every ruling to the assignments ledger whether or not a session
  is named, so "ruled and unassigned" is a fold and not something a person
  has to remember.

## Two acts, two gates (R3: a check change is never taken in the same act as a build)

**Act 1 — the writer.** `tools/record_ruling.py` over
`adaptive_apex/governance/ruling_record.py`. One command per ruling:
`--addendum N --rows CL-a[,CL-b] (--assign SESSION | --unassigned) --by WHO
--on DATE [--still-open TEXT] [--write]`. In order, stopping at the first
refusal:
- (a) addendum N is on disk, its `RULINGS:` line has a segment reading
  `ruled|ratified by Hussain` naming each row, and its body carries a verbatim
  quote (`*"..."*`). REFUSE otherwise.
- (b) build each cell in the sitting's convention:
  - lead `**YES** — <original clause>`, recovered from the cell's own
    `- was:` tail, or else from the newest vault commit whose row starts
    `**YES**`; REFUSE if neither exists;
  - then ` *Dated note <on> (Hussain, via <by>):* RULED (ledger addendum N):
    "<quote>"`, plus `; <still-open text>` when given. The addendum number
    comes BEFORE the quote (see L3).
  - The cell is idempotent: if it already carries a dated note citing N, it is
    left as it is.
- (c) on the CANDIDATE bytes, in a throwaway vault copy, `ruling_cell` must
  read RULED (or OWED when `--still-open` is given) and `queue` must not hold
  the row (or must hold it when `--still-open` is given). REFUSE with nothing
  written otherwise.
- (d) `--write`:
  - the working copy is replaced durably, built fully before the open;
  - the commit is a HEAD-plus-mine blob through a private index read from
    HEAD;
  - `register_shape.diagnose` reads SOUND before and after on both;
  - every line except the named rows is byte-identical, on both.
  - Then `queue` is re-read on the real vault. On failure: exit non-zero and
    no assignment row.
- (e) the assignment, through prod-18's F91 ledger (no second ledger):
  - a `ruled` event for every ruling, if F91 carries one;
  - with `--assign`: add_row when the cluster is OPEN to that session, REFUSE
    when it is OPEN to another, hand when it is unassigned;
  - with `--unassigned`: the ruled event alone.

**Act 2 — the sitting reads the ledger as the record.** In
`_fault_log_items`, a queued fault item is retired when an addendum on disk
has a `RULINGS:` segment that reads `ruled|ratified by Hussain`, names the CL
id exactly (`CL-279` does not match `CL-2790`), and its body carries a
verbatim quote. A segment that also reads still open, provisional,
self-resolved, or names a `link|part|leg <n>` of the row does NOT retire it.
A retired item whose cell is not RULED is listed by a new `hygiene_owed()`
and printed by the board as RECORD HYGIENE OWED. It is never a blocker.

## Fixed inputs, each with its basis (R1)

| Input | Value | Basis |
|---|---|---|
| the ruling's record | the addendum's `RULINGS:` line | CLAUDE.md: "the dated, git-tracked ledger entry is that record"; the line's shape is read from addenda 751, 759, 764, 765, 768 on disk, 2026-10-17 |
| the cell convention | `ruling_cell`'s, unchanged | `adaptive_apex/alerts/rulings.py` lines 134-178; the F27 door's convention |
| a verbatim quote | `*"` ... `"*` in the addendum body | chosen a priori: every ruled addendum read (751-768) quotes him that way; the RULINGS line's own word is "verbatim above" |
| the partial-ruling words | still open / provisional / self-resolved / `link|part|leg <n>` | `_STILL_OPEN` and `_PROVISIONAL_WORD` as the sitting already uses them; `link <n>` chosen a priori from CL-48, whose addendum 764 rules link 1 of four |
| the quote's length in the cell | at most 200 characters, cut on a word with an ellipsis | a priori: `ruling_cell` returns `clean(seg, 200)` and the ledger check reads the addendum number from that clause, so the number is written BEFORE the quote; see invariant L3 |

## Invariants — ASSERTED (each may read RED)

Act 1, on a clone of vault HEAD and a fixture ledger:
- **W1 (refuses unruled):** an addendum whose RULINGS line does not name the
  row → exit non-zero, vault bytes unchanged.
- **W2 (exactly the named cells):** after `--write`, the working copy and the
  committed blob each differ from their inputs on exactly the named rows'
  lines.
- **W3 (verified, not assumed):** a writer planted to keep the replaced lead
  → (c) refuses, nothing written.
- **W4 (the five, replayed):** on a clone of vault acc3cb6, the tool on
  (751, CL-279), (765, CL-284), (759, CL-143), (768, CL-72) and
  (764, CL-48 --still-open) leaves the queue without the first four and with
  CL-48. The board's "blocked by" no longer names CL-284 for F10.
- **W5 (assignment):** `--assign S` on a cluster with no assignment yields
  `open_owner(cluster) == S`, and the board prints S beside the cluster.
  `--assign S` on a cluster OPEN to T is refused.
- **L3 (the clause carries the number):** for every cell the tool writes,
  `ruling_cell`'s returned clause contains `addendum N`. Without that, the
  sitting's own ledger check re-queues the row.

Act 2, on fixture ledgers and on the real ledger:
- **S1:** a ruled-in-ledger, unreadable-cell item leaves the queue and appears
  in `hygiene_owed`.
- **S2:** a cell saying RULED but citing no addendum the ledger holds stays
  queued (unchanged behaviour).
- **S3:** CL-48 stays: addendum 764 names R-CL48-1, never CL-48.
- **S4:** a RULINGS segment naming `CL-27` does not retire CL-279, and the
  reverse holds too.
- **S5:** "none ruled" and "self-resolved" segments retire nothing.
- **S6 (real ledger, REPORTED and then adjudicated):** every item the ledger
  reader retires on today's real queue is listed. Each is read by hand against
  its addendum, and one false retirement is RED.

## Plants — each RED on exactly its invariant

| Plant | Change | RED on |
|---|---|---|
| `no_rulings_check` | (a) skipped | W1 |
| `whole_file` | the writer rewrites every row through a split-and-rejoin | W2 |
| `keep_lead` | (b) keeps a replaced lead | W3 |
| `no_requeue_check` | (c) skipped, with `keep_lead` on | W3 (written, still queued) |
| `substring_id` | the act-2 id match by substring | S4 |
| `ignore_partial` | the act-2 partial-word guard removed | S3 or S6 |

## Acceptance, as Hussain stated it (addendum 773's dated note)

"after a ruling, the board re-run shows the item gone and a session's name."
This is gated as W4 plus W5, on the clone.

## Refutation

- If W4 fails on the clone, the writer is not shipped.
- If S6 finds a false retirement that the guard cannot exclude without
  excluding a true one, act 2 ships as REPORT-ONLY (`hygiene_owed` lists, the
  queue is unchanged) and that is recorded.
- Nothing above is changed afterwards. A change is addendum 1, disclosed.
