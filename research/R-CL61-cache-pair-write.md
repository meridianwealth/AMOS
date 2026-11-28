# R-CL61 — the series cache written so a concurrent reader cannot tear it

*Opened 2026-10-05 by the fault-log fold's sixth cluster (`L06`
`CR-CACHE-PAIR-WRITE`). Fault CL-61, owner module
`adaptive_apex/data_vendors/market_data.py`.*

Grades: **A** peer-reviewed and replicated (or a normative standard, said) ·
**B** practitioner-measured or vendor-documented, self-published by someone with
an interest (say what) · **C** marketing or anecdote · **E** worth
pre-registering.

---

## 1. Route (R4), run today, in order

| step | what it says | outcome |
|---|---|---|
| 1 own cached data | `data/cache/`: 3,087 CSV/sidecar pairs, 1,059 of them daily | the claim survives; the figures move (§2) |
| 2 the failing thing's own docstring | `market_data`'s *"the one door to price data"*, and `storage.py`'s *"Every write: to a `.tmp` file first, `os.replace` (atomic on POSIX and ..."* | **the second one REFUTES the row's absence claim** — the discipline exists in the same package |
| 3 provenance AND ITS SCOPE | addendum 132 (2026-08-28), Hussain in session: the cache is *"GITIGNORED and DISPOSABLE: delete the directory wholesale and everything refetches on demand"* | a RULED PREMISE that BOUNDS the fix: no durability, no fsync, no recovery is owed. What is owed is that a reader never observes an intermediate state |
| 4 who CONSUMES the value | 17 functions read a cache CSV; **none validates what it read against the pair's own sidecar** — and the loop's consequences are a bar-count floor and a staleness gate, §3 | the exposure is a MISATTRIBUTED REFUSAL plus a narrow silent window, not the row's "lost holdout" |
| 5 the store that records what happened | `bars_disagree` = **0 of 3,087**: no pair on disk is torn right now | the fault is an EXPOSURE, not an observed corruption. Said plainly |
| 6 the ledger | `scripts/check_claim.py` on the claim: no mention. Addendum 132 found at step 3; addendum 582's append-tearing break test is the PRECEDENT for distrusting an assumed-safe file primitive on this machine | no ruling exists and none is needed |
| 7 external research | §5 | reached only after 1–6 |

---

## 2. Leg 1 — MEASURED on this tree (`scripts/measure_cache_write.py`, artefact `artifacts/measure_cache_write.json`)

**The write sites, found rather than cited.** Eight whole-file writes under
`data_vendors/`, all in `market_data.py`: four cache CSVs and four
`.provenance.json` sidecars, in `get_daily` (156/170), `get_daily_ohlcv`
(221/237), `_eodhd_intraday` (330/348) and `get_bars` (461/476). **Four PAIRS,
each two separate `write_text` calls.** The row cites `:97/155/255/370` and
`:100/158/258/373` — L04 moved every one of them when it added the completeness
declaration, which is also why the pair now MATTERS more: the sidecar carries
the bar-completeness answer, so a skewed pair is a completeness verdict about a
different series.

**The row's absence claim is FALSE, and that is the sharper finding.** It says
*"No `os.replace`, no lock, anywhere in `data_vendors/`"*. There is one:
`storage.py:118`, inside `_atomic_write_rows`, whose module docstring opens
*"Every write: to a `.tmp` file first, `os.replace` (atomic on POSIX and ..."*.
**So this is a BYPASS, not an absence** — `market_data.py` sits beside a module
whose entire discipline is atomic writes and uses `write_text`. RESTATED.

**The rewrite rate.** The row says *"1,043 of 1,059 daily cache files carry an
mtime of 2026-09-30"*. Today: **646 on 2026-10-05 and 397 on 2026-10-04 =
1,043**, with the same 16 never refreshed. The figure is not stale, it is a
STABLE PROPERTY: 1,043 files refresh continuously and 16 do not. The shape is
confirmed and the date is replaced by the property.

---

## 3. WHAT A TORN READ ACTUALLY DOES — the row's mechanism, confirmed and BOUNDED

Inference could not answer whether any reader validates its read, so the
measurement does it by observation: a real pair copied to a scratch directory,
the CSV truncated, the SHIPPED reader pointed at the copy
(`market_data.CACHE` redirected and restored; `refresh=False`, so no fetch).

| what the reader lands on | what `get_daily` returns |
|---|---|
| truncated mid-line | **RAISES** `TypeError: float() argument must be a string or a real number` |
| truncated AT A LINE BOUNDARY, mid-file | 2,964 bars of 5,929 — **2,965 lost, silently** |
| truncated AT A LINE BOUNDARY, 25 short | 5,904 bars — **25 lost, silently** |
| header only / zero bytes | 0 bars — 5,929 lost, silently |

So the row's *"a truncated read loses the TAIL"* is **real but conditional**: it
requires the prefix to end at a line boundary, because anything else fails
`float()`. At this file's ~20-character lines, roughly one torn prefix in twenty
qualifies.

**And the row's consequence claim is REFUTED.** It says *"The data gate's
504-bar floor cannot see a truncated tail on a 3,000-bar series."* True — but a
gate the row does not name does see it. The hunt applies the sentinel's
staleness check (`STALE_MAX_AGE_DAYS = 30`, addendum 226) to the series' LAST
BAR, so a deep truncation is caught as a stale series. Measured, the deepest
drop that evades **both** gates:

| series | bars | floor | deepest SILENT drop | as % |
|---|---|---|---|---|
| BTC-USD.CC daily | 5,929 | 504 | **30** | 0.5% |
| BTC-USD.CC 1h | 79,938 | 12,096 | **725** | 0.9% |
| BTC-USD.CC 15m | 319,699 | 48,384 | **2,903** | 0.9% |
| ISUS.LSE daily | 3,707 | 504 | **9** | 0.2% |

The exposure is 0.2%–0.9% of a series, not the reserved last 25%. **But it is
bounded in CALENDAR DAYS, so it scales with the bar interval: an intraday cell
can silently lose 2,903 bars — more history than the daily floor requires a cell
to have at all.** That is the honest reason this still matters, and it is a
reason neither the row nor the gates state.

Everything else surfaces as a MISATTRIBUTED REFUSAL rather than a wrong verdict:
a mid-line tear reaches the loop's catch-all and is recorded as
`no data: TypeError: ...`; a zero-byte read is recorded as `gate: 0 bars < 504`.
A write race recorded as a data absence, and re-asked next sweep with no memory
(CL-66's shape).

---

## 4. Leg 3 — THE BREAK TEST THAT DECIDED THE DESIGN, run before anything was written

`scripts/mc_cache_pair_write.py`. Six arms, one writer and three reader
processes per arm on a scratch directory, 4 seconds each, this machine:

| arm | writes | write FAILS | clean reads | short | zero | parse errors |
|---|---|---|---|---|---|---|
| **A** `write_text` — today | 2,477 | 0 | 277 | **2,873** | 58 | **2,590** |
| **B** tmp + `os.replace` | 13 | **2,217** | 2,838 | 0 | 0 | 0 |
| **C** B, reader holds the handle | 11 | **2,258** | 2,221 | 0 | 0 | 0 |
| **D** pair lock on BOTH read and write | 210 | 0 | 913 | **0** | **0** | **0** |
| **E** pair lock + tmp/`os.replace` | 230 | 0 | 896 | 0 | 0 | 0 |
| **F** pair lock on the WRITE ONLY | 2,102 | 0 | 234 | **2,832** | 23 | **2,348** |

Four things this settles, none of which reading would have:

1. **A is not a latent exposure under contention — it is the common case.** 277
   clean reads of 5,798. The shortest short read was 395 of 6,000 rows.
2. **B AND C REFUTE THE FIX THE FAULT ROW ITSELF RECOMMENDS.** The row says
   *"The estate's own atomic-write pattern exists (`runtime/live_state_store.py`:
   tmp + `os.replace`) and is not used here."* Adopted here it fails **99.4% of
   writes** with `PermissionError: [WinError 5] Access is denied`, and readers
   additionally get `PermissionError: [Errno 13]`. It trades a torn read for a
   failed write and a new read-side error. **Had this not been run first, the
   obvious fix would have shipped.**
3. **F is the one that matters for the design.** Locking the WRITER alone leaves
   the reader exactly as exposed (2,832 short reads). The lock has to be on both
   sides, and "lock the writer" is precisely what a careless reading of CL-61
   produces.
4. **E buys nothing.** Under the lock, `os.replace` adds a failure mode for any
   reader outside the lock and no benefit to those inside it. D is the smaller
   change and the one adopted.

Cost, stated: D does 210 writes in 4s against A's 2,477 — about 12x slower under
PATHOLOGICAL contention (a writer looping as fast as it can). Real cost is a
lock acquisition per cache read, measured at §7, against a 4ms cache hit
(addendum 132's own figure).

---

## 5. Leg 2 — the literature, graded, quotes read from source

| Grade | Source | Read | What it says |
|---|---|---|---|
| A | **POSIX.1-2008 / SUSv4**, XSI 2.9.7, on `rename()` | quoted via the specification's own wording as reported | **ARGUES THE OTHER WAY**: rename IS atomic, so on POSIX the row's recommended fix is correct and sufficient |
| B | **Microsoft**, `CreateFileW` reference (vendor documentation for the platform this estate runs on; Microsoft sells the platform) | quoted | why it fails here: a sharing violation |
| B | **Microsoft**, `MoveFileExW` reference | quoted | what `os.replace` actually maps to |
| B | Loncaric, *How to Durably Write a File on POSIX Systems* (a practitioner's own article, self-published) | quoted | prescribes the pattern, and scopes itself to POSIX in its title |
| C | LWN, *Replacing an existing file* | read, NOT quoted as prescriptive — it DEMONSTRATES the pattern in code and makes no prose claim for it. Said so rather than dressing a code sample as an argument | — |
| — | CPython's own shipped docstring for `os.replace` on this interpreter | quoted | promises NOTHING |

**The contrary position, which is the A-grade one.** POSIX requires that
`rename()` be atomic — the functions in XSI 2.9.7 *"shall be atomic with respect
to each other in their effects"*, and *"If two threads each call one of these
functions, each call shall either see all of the specified effects of the other
call, or none of them."* The atomicity holds whether or not the destination
exists. **On POSIX the fault row is right and this note's design would be
over-engineering.**

**Why it does not hold here.** Microsoft's `CreateFileW` reference, on
`dwShareMode`:

> "You cannot request a sharing mode that conflicts with the access mode that is
> specified in an existing request that has an open handle. **CreateFile** would
> fail and the GetLastError function would return **ERROR_SHARING_VIOLATION**."

> "If this parameter is zero and **CreateFile** succeeds, the file or device
> cannot be shared and cannot be opened again until the handle to the file or
> device is closed."

and `MoveFileExW`, on the flag `os.replace` uses:

> "If a file named *lpNewFileName* exists, the function replaces its contents
> with the contents of the *lpExistingFileName* file, provided that security
> requirements regarding access control lists (ACLs) are met."

Replacing requires delete access on the destination; a reader holding a handle
opened without `FILE_SHARE_DELETE` — which CPython's `open()` does not request —
denies it. §4 arms B and C are that sentence, measured.

Loncaric prescribes the pattern — *"By using a temporary file, we can leverage
the atomic `rename` operation to achieve atomicity"* — and his article's own
title scopes it to POSIX systems, which is the reconciliation rather than a
contradiction.

And the primitive carries no promise at all where this estate would have read
one. `os.replace.__doc__` on the interpreter this repo runs:

> "Rename a file or directory, overwriting the destination."

No atomicity, no word about an open destination. **The belief is widespread, the
API this machine ships does not support it, and the measurement refutes it.**

### 5.1 Honest limits of leg 2

- The POSIX atomicity requirement is reported from the specification's text as
  summarised by secondary sources; I did not read the SUSv4 page itself, and the
  decision does not rest on it — it rests on §4, measured here.
- Microsoft's references are vendor documentation, graded B. They are
  authoritative for this platform and they are not independent.
- No A-grade peer-reviewed source addresses Windows sharing semantics for
  atomic file replacement. Stated rather than papered over; the decision rests
  on leg 3.

---

## 6. Reconcile — code, vault, research, and WHY they differ

| | says | why it differs |
|---|---|---|
| **code** | `market_data.py` uses `write_text`; `storage.py`, same package, uses tmp + `os.replace` | not staleness and not carelessness: `storage.py` is the CANONICAL bar store, written for one writer; `market_data`'s cache was ruled DISPOSABLE three weeks later (addendum 132) and written as a throwaway. The disposability is true and the CONCURRENCY was never considered — the three-daemon estate arrived after the cache did |
| **vault / ledger** | addendum 132 rules the cache disposable; addendum 582 refuses shared appends on this machine after measuring them; addendum 226 added the staleness gate that silently bounds this fault | consistent, and together they give the design: no durability owed, distrust the assumed-safe primitive, and the blast radius is already partly contained by a gate written for a different purpose |
| **research** | POSIX: rename is atomic and sufficient. Windows: replacing an open file is a sharing violation | the literature is RIGHT and SCOPED. The estate runs Windows 11, so the platform-neutral answer is a lock, not a rename |

Where all three agree: a reader must never observe an intermediate state. Where
the research corrects the code: `write_text` is not a safe publish. **Where the
MEASUREMENT corrects the research and the fault row together: on this platform
the prescribed remedy is worse than the disease.**

---

## 7. Before adopting — the standing checklist

| check | verdict |
|---|---|
| reused holdout | not applicable: no holdout is read, no strategy is re-judged |
| hindsight labels | none |
| small N per cell | thousands of reads per arm, 6 arms; the cache figures are censuses of 3,087 and 1,059 files |
| uncounted trials | none: nothing is selected |
| cost differences | **a lock acquisition per cache read.** Stated and measured in §4 and pinned by a test; the cache hit is 4ms (addendum 132) and the lock is a sub-millisecond uncontended file lock. Under pathological contention throughput falls ~12x, which is the price of not tearing |
| **a settled ruling it re-opens** | **NONE, and it OBEYS one.** Addendum 132's disposable-cache ruling is the design's premise: no fsync, no durability, no recovery — the lock file lives in `data/cache/`, which `.gitignore:45` ignores wholesale, so *"delete the directory"* still works unchanged |
| **an existing module it duplicates** | **it MUST NOT duplicate `adaptive_apex/governance/locked_append.py`**, which already owns this platform's lock primitive (`msvcrt.locking` / `fcntl.flock`) for the append case. The context manager is added THERE and imported, so there is one definition of the lock on this estate. `tools/capability_inventory.py --check "atomic write"` returns nothing, which is why `storage.py` had to be found by reading |

---

## 8. The design, and the one thing it must get right

Per-pair **re-entrant** exclusive advisory lock, taken by READERS AND WRITERS,
inside the four leaf functions of the one door. `write_text` is kept.

**Re-entrancy is not a nicety.** `get_bars` DELEGATES: at `market_data.py:407`
the `1d` branch returns `get_daily(...)`, and at `:412` the intraday branch
returns `_eodhd_intraday(...)`. A lock taken in both the caller and the callee
would acquire the same region on a second handle and **self-deadlock** until the
timeout. A per-thread held-set makes nesting safe by construction rather than by
a comment nobody reads, and that is what the mechanism does that the check does
not require.

The fetch stays OUTSIDE the lock — a lock held across an HTTP call would be held
for seconds — and the lock covers the CSV and its sidecar together, so the pair
publishes as a unit.

---

## 9. Verdict-moving parts, named and NOT taken

**Taken:** the four door functions serialise reads against writes per cache
pair. No figure changes; no verdict changes; a torn read stops being possible
through the door.

**NOT taken — `storage.py`'s own exposure.** `_atomic_write_rows` does tmp +
`os.replace`, which §4 shows fails under concurrent readers on this platform.
Its callers are the canonical bar store, not the hunt's cache, and whether they
are ever concurrent is unmeasured. Naming it; not touching it in this act, and
not asserting it is safe either.

**NOT taken — the 17 readers outside the door.** `prospecting/emission.py`,
`research/held_book.py` and ten scripts read `data/cache` directly, so they stay
exposed. Measured and listed on the row. Routing them through the door changes
behaviour in modules this cluster did not re-verify, which is a second act.

**NOT taken — the staleness gate's 30 calendar days** as a bound on the silent
window. It bounds this fault by accident, and tightening it would re-judge which
cells are admitted at all. It is Hussain's, and §3's table is the basis.

---

**Agreement:** all three legs agree that a reader must never see an
intermediate state, and leg 1 shows ours can — 0.2%–0.9% of a series silently,
the rest as a refusal misattributed to the vendor. The legs DISAGREE on the
remedy, and the disagreement decided the build: the A-grade standard and the
B-grade practitioner source both prescribe tmp-plus-rename, the fault row
prescribes it too, and **the measurement on this machine refutes all three for
this platform** — 99.4% of writes fail, because a Windows reader's handle denies
the delete the replace needs. They disagree a second time on WHERE the fix goes:
the row points at an atomic writer in `runtime/`, the code already has one in
`data_vendors/storage.py`, and the ruled premise (a disposable cache) says the
obligation is not durability but non-observability of an intermediate state —
which a lock gives and a rename does not, here. Leg 3 is also the only leg that
could have told us locking the WRITER alone fixes nothing; no amount of reading
would have.
