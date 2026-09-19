# R-B036 — "Sign this plan": a bounded, structured plan the estate reads back

Filed 2026-09-19, charter UI track, fourth session (after C1). Method as
ruled. Grades: **[A]** ruled record · **[S1]** read/run in-repo this session.

## The gap, named (R3)

**Missing.** `signDial` files a free-text sentence (*"Adjusted plan: £1200/mo ·
Standard appetite"*) [S1: `ui:2378`]; `DEP` and `APP` are page-local
(`let DEP=1200, APP='standard'`, `ui:2294`); nothing writes them anywhere
readable, nothing reads them back, a reload restores the defaults, and the
caption promises *"repriced by the Mirror tonight"* — no such repricing exists
in any key [S1: register B-036]. Inventory `--check appetite|"standing
authorisation"|deposit`: no module; nothing in `testing/`, `runtime/` or
`research/` reads a use-fraction [S1: grep].

**What the system does in its absence.** The owner's two dials — the certain
engine (monthly deposit) and the appetite (how much of each EARNED cap the
machine may use) — exist only on one screen for one session. The road
arithmetic and the earned-cap table read the page's locals. Since B-074 the
sentence never even reached the ledger.

**What the mechanism does that no check requires.** A plan is a BOUNDED
standing authorisation (law 9): it carries an expiry and fails closed after
it; it is revocable by a reversal record citing its id (law 6); an
out-of-bounds or unbounded plan is REFUSED in words and the previous valid
plan stays in force; the effective plan is a fact in `L` the whole estate can
read, and the per-class "may use" arithmetic is done once, server-side
(CR-019's own rule for the envelope), not by the page.

## What governs [A]

- Law 9: *"Standing authority is bounded or refused… signed once against a
  cap, a count and an expiry… pause/resume/stop are themselves signed
  events."* Law 6: corrections are reversal records citing the original id.
  Law 1 / law 4: facts flow through `L`; a word the page derives must be
  computable from emitted fields.
- CR-019: *"`headroom` is EMITTED, never computed UI-side (law 1). The server
  owns the arithmetic it enforces."* The appetite's share of an earned cap
  is the same kind of figure.
- C7 (ruled 2026-09-19): earned = the class envelope's ceiling where the T2
  gate says VIABLE, else £0; appetite is a fraction of it; the use% is a
  priori, stated.
- `inputs.schema.json` [S1]: `object` admits `appetite/envelope`; `payload`
  is a string — the plan travels as a JSON string in it. No contract edit.
- `l.schema.json` [S1]: `money` is closed (`additionalProperties: false`);
  `envelopes[]` items are closed. A plan needs its own key — **CR-033**.

## The design

**Record (payload JSON, v1)**, written by the page, read by the emitter:
```
{"kind":"plan","v":1,"deposit_gbp_month":1200,"appetite":"standard",
 "use_frac":0.75,"stop_dd":0.08,"slots":3,"valid_until":"<ISO>",
 "basis":"chosen a priori — the page's appetite table","supersedes":"inp-0003"|null}
```
Revocation: `{"kind":"plan_revoke","v":1,"revokes":"inp-NNNN"}` on a record
with `rev:true`. Bounds, enforced by the READER (never by the page alone):
deposit 0–10,000 (the page's own cap), `use_frac` in (0, 1], `stop_dd` in
(0, 0.5], `slots` 1–8, `valid_until` REQUIRED and parseable — a plan without
an expiry is refused as unbounded (law 9). Every refusal is a sentence on the
emit; the previous valid plan stays in force.

**Effective plan** = the newest record that parses, passes the bounds, is
not revoked by a later record, and has not expired at the threaded `now`.
Expired → state `expired` with the id; revoked → `revoked`; none → `none`.

**Emit** (`plan`, CR-033 PROPOSED; additive top-level; fixture untouched):
```
plan: {state: signed|expired|revoked|none, id, signed_at, valid_until,
       deposit_gbp_month, appetite, use_frac, stop_dd, slots, basis, note,
       refused: [{id, why}],                       // records that failed the bounds, newest 5
       caps: [{cls, st, ceiling, may_use}],        // ceiling × use_frac where st == open, else 0
       road_months_certain: int|null}              // ceil((goal − total) / deposit), the page's formula, server-side
```

**Page.** `signDial` files the structured record (object `appetite/envelope`,
explicit); the dial reads the SIGNED plan back from `L.plan` — signed values
highlighted, unsigned edits labelled *proposed, not signed*; a Revoke button
files the reversal; the caption stops promising a repricing and says what
happens: receipted, read back from the ledger on the next emit. The earned-
cap table reads `plan.caps`; the certain road reads `plan.road_months_certain`
when a plan is signed, else the local dial with the label.

**Latency.** The emit is hourly (tester) plus alarms. The executor already
polls the ledger every 5 s (C1); it now emits whenever the ledger's row count
changed — the design's `receipt.filed` bus event, honestly approximated. A
signed plan is in `L` within seconds.

**Consumers beyond the emit, stated.** None allocates (A4: nothing is
allocated until the T2 gate opens a class). `plan.caps` is what an allocator
would read; that it is read by nothing yet is stated on the row.

## Break-test (lie / die / drift)

- Lie: the page shows "SIGNED" for a plan the ledger refused — the state
  comes from `L.plan`, never from the click; PR13 plants a page that ignores
  `L.plan` and must go RED.
- Lie: a plan without expiry becomes standing authority — refused by the
  reader (pinned; MC plant `--plant-unbounded`).
- Die: a malformed payload / a non-plan `appetite/envelope` record (the old
  sentence) — skipped with a reason, never a throw (the old sentence rows in
  any ledger are exactly this case).
- Drift: a later page edit changes a bound — the reader's bounds are the
  law; the page's are ergonomics.

## Monte Carlo — a distribution exists

Adversarial ledgers: random sequences of plan / supersede / revoke / expired /
malformed / out-of-bounds / non-plan records. Invariants: (1) the effective
plan is the newest valid, unrevoked, unexpired one; (2) a revoke citing a plan
always defeats it; (3) an out-of-bounds or unbounded plan is never effective
and is reported; (4) expiry uses the threaded now; (5) fold is deterministic.
Plant: `--plant-unbounded` (bounds skip `valid_until`) → RED on 3.
**Prediction:** GREEN; RED on the plant naming invariant 3.

## Rulings

Self-resolved: the record shape and bounds (from the page's own table and
cap, a priori, stated); the reader as the bounds' owner; the executor as the
ledger watcher. Surfaced with CR-033: the key itself; whether the plan's
`stop_dd` and `slots` should bind anything before an allocator exists
(default: carried, read by nothing, said so).
