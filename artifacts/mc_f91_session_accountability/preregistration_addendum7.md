# F91 / CL-325 — pre-registration addendum 7, written before its code

Written 2026-10-19 by adaptive-apex-oneclick-prod-18, before the code below
exists. Its SHA-1 goes into `prereg_addendum7_sha1.txt` beside it.

## What was misread

amos-assistant relayed prod-07's close-only run of F21 at HEAD 1847102. F21 was
built under addendum 776 by an earlier session that held the name prod-49, and
its five-section hand-off was recorded on 2026-10-17. On 2026-10-19 the cluster
was released and re-handed to prod-07, only to close it. The verifier read:

- **A** picked addendum 610, not 776. `closing_addendum` only takes addenda
  dated on or after the hand date. 776's heading is dated 2026-10-17, which is
  before the re-hand, so it was excluded. 610's heading carries no date, so it
  was read as in range, and its body mentions the cluster key.
- **L** therefore read 610, which predates the LEFTOVERS rule of addendum 700.
- **H** asked for a report from prod-07 on or after 2026-10-19. The only report
  on record is the builder's, dated 2026-10-17.

Each check keys on the CURRENT assignment's session and date. For a hand whose
only job is the close, neither is the build's.

## The rule: a close-only hand, marked when it is handed

- `assignments.hand(..., close_only=True)`, and on the command line
  `hand --close-only`, writes `close_only: true` on the `handed` row. It also
  writes `built_by` and `built_on`: the previous assignment's session and hand
  date. If that previous assignment was itself close-only, its own `built_by`
  and `built_on` carry forward. A close-only hand with no previous assignment
  is REFUSED.
- For a close-only assignment, the verifier reads:
  - **H** from the builder's five-section record: the session is `built_by`,
    dated on or after `built_on`. The detail names it as the builder's report.
  - **A and L** from the addendum the builder's record names. That means every
    "addendum N" in its sections whose HEADING names the cluster, taking the
    highest. If the record names none, A fails and says so.
  - The tests the builder's record declares. These join T's selection as they
    would for a normal hand.
- **Guard.** If the ledger holds an addendum numbered ABOVE the builder's whose
  heading names the cluster, the cluster was built again after the record. The
  strict rule then applies in full: H from the closer, and A and L from
  `closing_addendum`. The guard compares numbers, not dates, because an
  undated heading (612 for F21) must not trip it.
- A normal hand is unchanged.

## Plants

| Plant | Must read |
|---|---|
| Q7: s1 builds (record names addendum 901, headed by the cluster), close-only hand to s2; decoys are an undated body-mention 899 and a higher addendum 902 of another cluster mentioning the key | A on 901, L on 901's LEFTOVERS, H the builder's report: all PASS |
| Q7 twin: the same history, a NORMAL re-hand to s2 | H FAILS (no report from s2) |
| Q7b: close-only, no builder record | H FAILS, naming the builder |
| Q7c: close-only, the builder's record names only another cluster's addendum | A FAILS: no addendum headed by this cluster |
| Q7d: close-only, plus a later addendum 905 headed by the cluster | strict: H FAILS (no report from s2), A on 905 |
| Q7e: close-only hand with no previous assignment | REFUSED |
| Q7f: close-only handed twice | `built_by` stays s1 |

**Live twin.** A copy of the live assignments ledger, replayed through
`AS._append`, with F21 released and re-handed close-only to prod-07. Verified
with run_tests off against the real hand-off records and the ledger at HEAD,
it must read: A addendum 776, L PASS, H "report received 2026-10-17" from the
builder. The live ledger's md5 must be unchanged.

**Refutation:** any plant or the live twin misreads, or any existing F91 test
changes its reading.

## Known gap, not closed here

Under the strict rule an undated heading is still read as in range, which is
how 610 was picked. Dating it from its neighbours would wrongly exclude the
undated NEW addenda that most headings in this ledger are. The close-only path
does not depend on dates. The strict path's behaviour is unchanged and stated.
