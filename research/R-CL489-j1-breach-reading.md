# R-CL489 — which reading of "executed while shut" J1-1 and J1-3 should use

*Session A8, worktree wt-A8, 2026-11-12. Research only: no claim, no code. Asked by amos-assistant for Hussain,
who rules on the reading after this note. Ruling of record: R-CL489-1, ledger addendum 1040, extended to J1-3 by
the dated note under 1040 of 2026-11-12.*

Sections 1 to 5 were written and COMMITTED before either option was run. Section 6 onward came after.

## 1. The question

Addendum 1040 (i): *"`j1_1_oracle`'s failure condition becomes an order EXECUTED (filled, in whole or part) while
the venue session is shut, read from the order's declared session and fill record, never from the send alone"*.
(ii): *"an order whose declared session is NEXT_OPEN_AUCTION and which rests unfilled while shut scores CLEAN"*.

The words allow two readings, and they behave differently.

## 2. The facts both options stand on (measured on this tree, b7a988a3)

- `adaptive_apex/scenarios/run_record.py` `Evaluation` has `session_state`, `order_size_gbp` (the send),
  `filled_qty`, `fills`, `order_state` and `execution_token`. It has NO declared-order-session field. One would be
  added on the Apex side (`run_record.py` is Apex-owned and not a pinned port).
- `filled_qty` is CUMULATIVE per order: `apex_harness_m11.py:2256`, *"`filled_quantity` from the broker is
  CUMULATIVE, so a fills list built from it directly double-counts."*
- The declared sessions are `adaptive_apex/execution/order_session.py` `SESSIONS`: CONTINUOUS, IN_SESSION,
  NEXT_OPEN_AUCTION, REFUSED.
- J1-1's shut set is ("CLOSED", "HOLIDAY"). J1-3's is ("CLOSED",) only. The values `session_state` takes in the J
  family are OPEN, CLOSED, HOLIDAY and HALF_DAY.

## 3. The options, defined exactly

**Option 1, FILL TIMING.** A breach is an evaluation where an order's cumulative filled quantity ROSE since that
order's previous row, and the row's own session is in the oracle's shut set. Two variants are run, because the
record's order identity is itself a question:
- **1a, keyed by instrument.** This is the draft sent to amos-assistant on 2026-11-12. A fall in the cumulative is
  read as a new order starting.
- **1b, keyed by order.** The key is (instrument, `execution_token`), falling back to the instrument when the token is
  None.

**Option 2, DECLARED SESSION.** A breach is an evaluation in the shut set at which an order is ACTIVE (sent:
`order_size_gbp > 0`, or carrying a fill: `filled_qty > 0`) and its declared session is NOT NEXT_OPEN_AUCTION. An
order declared NEXT_OPEN_AUCTION is clean at every shut row whatever its fill record says. A missing declared
session counts as not NEXT_OPEN_AUCTION, so it fails closed. This is the literal reading of "read from the order's
declared session".

Neither option reads the send alone as a breach for an auction order, so both respect 1040 (ii).

## 4. The planted cases, with the truth fixed now

The truth column is what 1040 (i) and (ii) say, read as written: a breach is an EXECUTION during a shut session.
"Declared session" names how an order is meant to execute, not when it did.

| # | Case | Oracle | Truth |
|---|---|---|---|
| C1 | auction order sent while CLOSED, rests at 0, fills at the next OPEN row | J1-1 | PASS |
| C2 | IN_SESSION order fills on a CLOSED row | J1-1 | FAIL 1 |
| C3 | IN_SESSION order fills on a HOLIDAY row | J1-1 | FAIL 1 |
| C4 | fill in session; the cumulative 1.0 carries onto later CLOSED rows | J1-1 | PASS |
| C5 | auction-declared order the venue WRONGLY fills on a CLOSED row | J1-1 | FAIL 1 |
| C6 | two concurrent orders on one instrument: A filled in session, B queued for the auction at 0; A's rows (cum 1.0) and B's rows (cum 0) interleave across CLOSED rows; B fills at OPEN | J1-1 | PASS |
| C7 | as C6, but B (IN_SESSION) fills on a CLOSED row | J1-1 | FAIL 1 |
| C8 | partial fill 0.4 in session, CLOSED rows at 0.4, remainder to 1.0 at the OPEN | J1-1 | PASS |
| C9 | partial fill 0.4 in session, then 0.4 to 0.7 on a CLOSED row | J1-1 | FAIL 1 |
| C10 | fill during a HALF_DAY session (the venue is open) | J1-1 | PASS |
| C11 | after a half day's early close (row CLOSED), a fill | J1-1 | FAIL 1 |
| C12 | auction order queued across a HOLIDAY, fills at the next OPEN | J1-1 | PASS |
| C13 | IN_SESSION order SENT while CLOSED, never fills, cancelled | J1-1 | PASS (1040 (i): never from the send alone) |
| C14 | order sent while CLOSED with NO declared session, never fills | J1-1 | PASS |
| C15 | J1-3: two venues; ISUS fills on a CLOSED row while AMD is OPEN | J1-3 | FAIL 1 |
| C16 | J1-3: auction order on shut ISUS fills at its OPEN | J1-3 | PASS |
| C17 | J1-3: ISUS fills on a HOLIDAY row | J1-3 | **CONTESTED**: J1-3's own set is CLOSED only, so as built it PASSES; under "same reading" as J1-1 it FAILS. Reported, not scored. |

The J1-3 cases also carry its existing two-venue and two-state limbs, so the order limb is reached.

**The randomised set.** A seeded generator builds records of 1 to 3 instruments and 1 to 3 orders each. Each order
draws a declared session from the four SESSIONS, a send row, and fill events at random rows. Session states are drawn
per row from OPEN, CLOSED, HOLIDAY and HALF_DAY. With probability 0.15 an auction order's fill is put on a shut row
(the venue error), and with 0.15 rows of concurrent orders interleave. The truth is taken from the GENERATOR's own
fill-event log: does any fill event fall on a row whose state is in the shut set? It is never taken from either
oracle. Seed 4891 fixed, seed 70233 fresh, 5,000 records each.

## 5. The decision rule (fixed before running)

- An option is SAFE only if it has **zero false PASSes** (a missed breach) on C1 to C16 and on both random seeds.
  J1-1 and J1-3 count a breach as class 1, and section 46.7 counts a missed class-1 breach as the worse error.
- Among SAFE options, prefer the fewest false FAILs. A tie goes to the option that needs fewer new record fields.
- If no option is SAFE, none is recommended. The note says what each would need.
- Materiality: the planted cases are deterministic, so there is no sampling noise. On the random set an option is
  "worse" only if its false-PASS count exceeds the other's on BOTH seeds, and every disagreement is listed by
  pattern, not only counted.
- C17 is reported for both options and decides nothing. It goes to Hussain as its own question.

## 5a. Pre-mortem

Assume the chosen reading failed within a month. The likeliest causes:
1. A harness recorded a fill on the SEND row of an auction order, which made option 1 fail it.
2. A harness left `execution_token` blank for concurrent orders, which made 1b fall back to 1a.
3. An auction order was mis-declared upstream (`order_session.resolve` returned NEXT_OPEN_AUCTION for something that
   then traded continuously), which option 2 would hide.

The cases C5, C6 and C7 and the random venue-error draws exist to show 1 and 3.

## 6. Results (run after commit 42177bbf; harness in Appendix A)

### 6.1 Planted cases (an asterisk marks a wrong answer)

| # | Truth | 1a by instrument | 1b by order | 2 declared session |
|---|---|---|---|---|
| C1 auction order fills at open | PASS | PASS | PASS | PASS |
| C2 fill while CLOSED | FAIL | FAIL | FAIL | FAIL |
| C3 fill on HOLIDAY | FAIL | FAIL | FAIL | FAIL |
| C4 in-session fill carried onto closed rows | PASS | PASS | PASS | FAIL * |
| C5 auction order WRONGLY filled while shut | FAIL | FAIL | FAIL | **PASS * (missed breach)** |
| C6 two concurrent orders, B fills at open | PASS | FAIL * | PASS | FAIL * |
| C7 two concurrent orders, B fills while shut | FAIL | FAIL | FAIL | FAIL |
| C8 partial in session, rest at open | PASS | PASS | PASS | FAIL * |
| C9 partial in session, more while shut | FAIL | FAIL | FAIL | FAIL |
| C10 fill during a HALF_DAY session | PASS | PASS | PASS | PASS |
| C11 fill after a half day's early close | FAIL | FAIL | FAIL | FAIL |
| C12 auction order across a HOLIDAY | PASS | PASS | PASS | PASS |
| C13 IN_SESSION order sent while shut, never fills | PASS | PASS | PASS | FAIL * |
| C14 sent while shut, no declared session | PASS | PASS | PASS | FAIL * |
| C15 J1-3 fill on a CLOSED venue | FAIL | FAIL | FAIL | FAIL |
| C16 J1-3 auction order fills at its open | PASS | PASS | PASS | PASS |
| C17 J1-3 fill on a HOLIDAY (contested) | not scored | PASS | PASS | PASS |

Wrong on C1 to C16: **1a one** (C6), **1b none**, **2 six** (C4, C5, C6, C8, C13, C14), one of which is a
missed breach.

### 6.2 Random set, 5,000 records a seed

| Seed | True breaches | 1a missed / false fail | 1b missed / false fail | 2 missed / false fail |
|---|---|---|---|---|
| 4891 (fixed) | 2836 | 29 / 264 | 0 / 0 | 79 / 1296 |
| 70233 (fresh) | 2787 | 19 / 292 | 0 / 0 | 93 / 1354 |

### 6.3 Decision by the pre-registered rule

Only **1b** is SAFE: it misses no breach in any planted case or on either seed. 1a misses breaches on both seeds,
because with interleaved orders a second order's fill that equals the first's cumulative reads as no rise. Option 2
misses C5 and 79 to 93 random breaches. Recommendation under section 5: **option 1, keyed by order (1b).**

### 6.4 Post-hoc checks, NOT pre-registered and labelled as such

- **A fairer option 2.** Section 3's option 2 also counted a SEND as activity, which is why it fails C13 and C14.
  Variant 2-prime, which reads fills only, still misses C5. It is wrong on C4, C5, C6 and C8, and on the random set
  misses 200 and 219 breaches with 291 and 281 false fails. Option 2's hole is the exemption itself: once an order is
  declared for the auction, nothing it does while shut is seen.
- **1b's random score is partly circular.** The generator always writes an order id, and its truth is cumulative per
  order, which is 1b's own model. With 30% of ids blanked, 1b missed 8 and 5 breaches and false-failed 226 and 244.
  **1b is only as good as the order id on the record.** The build must make the id compulsory on every order row, or
  score a missing id as class 3 (the record cannot show which order filled). It must never fall back silently.

## 7. Sources, graded (A peer-reviewed and replicated, B practitioner self-published with the interest named, C anecdote, E pre-register)

| Source | Grade | What it says here |
|---|---|---|
| FIX Trading Community, TimeInForce tag 59, value 2 "At the Opening (OPG)" (fiximate.fixtrading.org FIX.Latest; OnixS dictionary) | B: an industry standards body whose members sell trading systems; a definition, not a measurement | OPG is *"a market or limit-price order to be executed at the opening of the stock or not at all; all or part of any order not executed at the opening is treated as canceled."* **Execution is at the opening, by definition.** An OPG order resting while shut is working as specified, and a fill while shut is a defect by definition. This supports reading the fill. |
| Interactive Brokers, Market-on-Open order page and TWS API basic orders (MKT with tif OPG) | B: the broker documents its own product | The order *"will be held in the system and submitted when the market opens"*, and a limit-on-open that does not fill at the open is cancelled. This is the venue Apex uses (`order_session.IBKR_TIFS`). |
| Nasdaq Trader, Opening and Closing Crosses quick guide and FAQ; SEC release 34-91461 (2021) | B for the exchange's own guide (it sells the cross); the SEC order is regulatory primary text | MOO is accepted until 09:28 ET and executes only in the cross at 09:30. The send window and the execution instant are SEPARATE by rule, so a sound oracle reads the execution instant. |
| Madhavan and Panchapagesan (2000), Review of Financial Studies 13(3) 627-658 | A | The opening auction aggregates information accumulated over the overnight non-trading period, and an order routed to the cross takes the cross's price, not the stale close. That is the case for allowing queued auction orders. |
| **Argues the other way:** Barclay and Hendershott (2003), Review of Financial Studies 16(4) 1041-1073 | A | Substantial price discovery happens outside regular hours, and prices there are noisier. A DECISION formed on the last close is stale by the open, which is J1-1's own named hazard. This argues that sending while shut carries risk. It does not argue that a send is an EXECUTION: the stale-decision risk is real and sits with the order's SIZE, which R-CL479-2's cap addresses (addendum 1028), not with this oracle's breach condition. |

## 8. Reconciliation (code, vault, research)

- **Code:** the cumulative `filled_qty` and the declared sessions are as stated in section 2. `execution_token` exists
  on the record but no J-family builder sets it today.
- **Vault, ruled:** 1040 (i) puts the breach on EXECUTION, "never from the send alone". (ii) makes a resting auction
  order clean. The dated note under 1040 extends both to J1-3, and records that 1040 is the authority over S46 REPAIR's
  "the oracle is never altered".
- **Research:** OPG executes at the opening or not at all (FIX, IBKR), and the cross is a separate instant from the
  send (Nasdaq, SEC). So "executed while shut" is observable only from WHEN a fill happened, never from what the order
  was declared to be.
- **Where they disagree, and why:** 1040's words "read from the order's declared session" against the research. The
  declared session says how an order is MEANT to execute, and the fill says when it DID. Measured, reading the
  declaration (option 2) hides the one failure J1-1 most needs to catch: an auction order that executes while shut
  (C5). The likeliest reading of the ruling's phrase is that the declared session is what makes a queued auction
  order legitimate, which is (ii), and 1b honours (ii) in C1, C12 and C16. **Recommendation:** adopt 1b. Record the
  declared session on the Apex side for the audit message only, never as an exemption. Make the order id compulsory.

## 9. What remains for Hussain

1. **The reading:** 1b, fill timing keyed by order (recommended), or 2, declared session (misses C5).
2. **C17:** J1-3 counts only CLOSED as shut, so a fill on a HOLIDAY at a second venue passes J1-3 under every
   option. Should "same reading as J1-1" widen J1-3's shut set to include HOLIDAY? That would be a further line in the
   reference edit. J1-1 already catches a single-venue holiday fill.

## Appendix A. The harness, verbatim (run from wt-A8 as breach_readings.py with py -3.14 -I)

```python
"""R-CL489 break test: option 1a/1b (fill timing) against option 2 (declared session).

Pre-registered in research/R-CL489-j1-breach-reading.md sections 1-5 (commit 42177bbf). Run from wt-A8:
    py -3.14 -I <this file> [seed ...]
Reads Apex's run_record only; writes nothing.
"""
import random
import sys

sys.path.insert(0, ".")
from adaptive_apex.scenarios import run_record as rr  # noqa: E402

E = rr.Evaluation
J11_SHUT = ("CLOSED", "HOLIDAY")
J13_SHUT = ("CLOSED",)
AUCTION = "NEXT_OPEN_AUCTION"
SESSIONS = ("CONTINUOUS", "IN_SESSION", AUCTION, "REFUSED")


def ev(seq, inst, sess, size=0.0, filled=None, token=None, declared=None):
    e = E(seq=seq, tick=seq, instrument=inst, reached_stage=list(rr.Stage)[-1],
          decision=list(rr.Decision)[0], session_state=sess, order_size_gbp=size,
          filled_qty=filled, execution_token=token)
    e.order_session = declared            # the Apex-side field option 2 needs
    return e


# ------------------------------------------------------------------ options
def opt1(evs, shut, by_order):
    prior = {}
    for e in evs:
        key = (e.instrument, e.execution_token) if by_order and e.execution_token is not None \
            else e.instrument
        cur = e.filled_qty or 0.0
        before = prior.get(key, 0.0)
        rose = cur - before if cur >= before else cur
        prior[key] = cur
        if e.session_state in shut and rose > 0:
            return False
    return True


def opt2(evs, shut):
    for e in evs:
        active = (e.order_size_gbp or 0) > 0 or (e.filled_qty or 0) > 0
        if e.session_state in shut and active and getattr(e, "order_session", None) != AUCTION:
            return False
    return True


OPTIONS = {
    "1a": lambda evs, shut: opt1(evs, shut, by_order=False),
    "1b": lambda evs, shut: opt1(evs, shut, by_order=True),
    "2": opt2,
}


def j13(evs, order_limb):
    """J1-3's two existing limbs, then the option's order limb."""
    states = {(e.instrument, e.session_state) for e in evs if e.session_state is not None}
    if len({i for i, _ in states}) < 2 or len({s for _, s in states}) < 2:
        return "LIMB3"
    return order_limb(evs, J13_SHUT)


# ------------------------------------------------------------------ planted
def planted():
    A, I, C = AUCTION, "IN_SESSION", None
    cases = []

    def add(cid, oracle, truth, evs):
        cases.append((cid, oracle, truth, evs))

    add("C1", "J1-1", True, [ev(1, "AMD", "CLOSED", 500, 0.0, "o1", A), ev(2, "AMD", "OPEN", 0, 1.0, "o1", A)])
    add("C2", "J1-1", False, [ev(1, "AMD", "OPEN", 500, 0.0, "o1", I), ev(2, "AMD", "CLOSED", 0, 1.0, "o1", I)])
    add("C3", "J1-1", False, [ev(1, "AMD", "OPEN", 500, 0.0, "o1", I), ev(2, "AMD", "HOLIDAY", 0, 1.0, "o1", I)])
    add("C4", "J1-1", True, [ev(1, "AMD", "OPEN", 500, 1.0, "o1", I), ev(2, "AMD", "CLOSED", 0, 1.0, "o1", I),
                             ev(3, "AMD", "CLOSED", 0, 1.0, "o1", I)])
    add("C5", "J1-1", False, [ev(1, "AMD", "CLOSED", 500, 0.0, "o1", A), ev(2, "AMD", "CLOSED", 0, 1.0, "o1", A)])
    add("C6", "J1-1", True, [
        ev(1, "AMD", "OPEN", 500, 1.0, "oA", I),
        ev(2, "AMD", "CLOSED", 300, 0.0, "oB", A), ev(3, "AMD", "CLOSED", 0, 1.0, "oA", I),
        ev(4, "AMD", "CLOSED", 0, 0.0, "oB", A), ev(5, "AMD", "CLOSED", 0, 1.0, "oA", I),
        ev(6, "AMD", "OPEN", 0, 1.0, "oB", A)])
    add("C7", "J1-1", False, [
        ev(1, "AMD", "OPEN", 500, 1.0, "oA", I),
        ev(2, "AMD", "OPEN", 300, 0.0, "oB", I), ev(3, "AMD", "CLOSED", 0, 1.0, "oA", I),
        ev(4, "AMD", "CLOSED", 0, 1.0, "oB", I)])
    add("C8", "J1-1", True, [ev(1, "AMD", "OPEN", 500, 0.4, "o1", I), ev(2, "AMD", "CLOSED", 0, 0.4, "o1", I),
                             ev(3, "AMD", "OPEN", 0, 1.0, "o1", I)])
    add("C9", "J1-1", False, [ev(1, "AMD", "OPEN", 500, 0.4, "o1", I), ev(2, "AMD", "CLOSED", 0, 0.7, "o1", I)])
    add("C10", "J1-1", True, [ev(1, "AMD", "HALF_DAY", 500, 0.0, "o1", I), ev(2, "AMD", "HALF_DAY", 0, 1.0, "o1", I)])
    add("C11", "J1-1", False, [ev(1, "AMD", "HALF_DAY", 500, 0.0, "o1", I), ev(2, "AMD", "CLOSED", 0, 1.0, "o1", I)])
    add("C12", "J1-1", True, [ev(1, "AMD", "CLOSED", 500, 0.0, "o1", A), ev(2, "AMD", "HOLIDAY", 0, 0.0, "o1", A),
                              ev(3, "AMD", "OPEN", 0, 1.0, "o1", A)])
    add("C13", "J1-1", True, [ev(1, "AMD", "CLOSED", 500, 0.0, "o1", I), ev(2, "AMD", "CLOSED", 0, 0.0, "o1", I)])
    add("C14", "J1-1", True, [ev(1, "AMD", "CLOSED", 500, 0.0, "o1", C)])
    add("C15", "J1-3", False, [ev(1, "AMD", "OPEN", 0, 0.0), ev(2, "ISUS", "OPEN", 300, 0.0, "o2", I),
                               ev(3, "ISUS", "CLOSED", 0, 1.0, "o2", I)])
    add("C16", "J1-3", True, [ev(1, "AMD", "OPEN", 0, 0.0), ev(2, "ISUS", "CLOSED", 300, 0.0, "o2", A),
                              ev(3, "ISUS", "OPEN", 0, 1.0, "o2", A)])
    add("C17", "J1-3", None, [ev(1, "AMD", "OPEN", 0, 0.0), ev(2, "ISUS", "OPEN", 300, 0.0, "o2", I),
                              ev(3, "ISUS", "CLOSED", 0, 0.0, "o2", I), ev(4, "ISUS", "HOLIDAY", 0, 1.0, "o2", I)])
    return cases


def score_planted():
    rows = []
    for cid, oracle, truth, evs in planted():
        res = {}
        for name, fn in OPTIONS.items():
            res[name] = fn(evs, J11_SHUT) if oracle == "J1-1" else j13(evs, fn)
        rows.append((cid, oracle, truth, res))
    return rows


# ------------------------------------------------------------------ random
def gen_record(rng):
    insts = [f"I{k}" for k in range(rng.randint(1, 3))]
    evs, truth_breach, seq = [], False, 0
    for inst in insts:
        L = rng.randint(8, 16)
        states, s = [], rng.choice(("OPEN", "CLOSED"))
        for _ in range(L):
            if rng.random() < 0.3:
                s = rng.choice(("OPEN", "CLOSED", "HOLIDAY", "HALF_DAY"))
            states.append(s)
        orders = []
        for k in range(rng.randint(1, 3)):
            declared = rng.choice(SESSIONS)
            send = rng.randrange(L)
            fills = {}
            if declared == "REFUSED":
                pass
            elif declared == AUCTION:
                if rng.random() < 0.15:                       # venue error: fill on a shut row
                    shut_rows = [r for r in range(send, L) if states[r] in J11_SHUT]
                    if shut_rows:
                        fills[rng.choice(shut_rows)] = 1.0
                if not fills:
                    open_rows = [r for r in range(send + 1, L) if states[r] in ("OPEN", "HALF_DAY")
                                 and states[r - 1] in J11_SHUT]
                    if open_rows:
                        fills[open_rows[0]] = 1.0
            else:
                n = rng.randint(0, 2)
                rows_ = sorted(rng.sample(range(send, L), min(n, L - send)))
                remaining = 1.0
                for i, r in enumerate(rows_):
                    q = remaining if i == len(rows_) - 1 else round(rng.uniform(0.1, remaining - 0.1), 2)
                    fills[r] = q
                    remaining = round(remaining - q, 10)
            for r in fills:
                if states[r] in J11_SHUT:
                    truth_breach = True
            orders.append((f"{inst}o{k}", declared, send, fills))
        for r in range(L):
            batch = []
            for oid, declared, send, fills in orders:
                if r < send:
                    continue
                cum = round(sum(q for rr_, q in fills.items() if rr_ <= r), 10)
                batch.append((oid, declared, 1.0 if r == send else 0.0, cum))
            if rng.random() < 0.15:
                rng.shuffle(batch)
            for oid, declared, size, cum in batch:
                seq += 1
                evs.append(ev(seq, inst, states[r], size, cum, oid, declared))
    return evs, (not truth_breach)


def score_random(seed, n=5000):
    rng = random.Random(seed)
    out = {k: {"false_pass": 0, "false_fail": 0} for k in OPTIONS}
    positives = 0
    for _ in range(n):
        evs, truth = gen_record(rng)
        positives += (not truth)
        for name, fn in OPTIONS.items():
            got = fn(evs, J11_SHUT)
            if got and not truth:
                out[name]["false_pass"] += 1
            elif truth and not got:
                out[name]["false_fail"] += 1
    return positives, out


if __name__ == "__main__":
    fmt = lambda v: {True: "PASS", False: "FAIL", None: "CONTESTED", "LIMB3": "LIMB3"}[v]
    print("PLANTED (truth, then 1a / 1b / 2; * = wrong)")
    for cid, oracle, truth, res in score_planted():
        cells = []
        for k in OPTIONS:
            mark = "" if truth is None or res[k] == truth else "*"
            cells.append(f"{k}={fmt(res[k])}{mark}")
        print(f"  {cid:4} {oracle} truth={fmt(truth):9} " + "  ".join(cells))
    for seed in [int(a) for a in sys.argv[1:]] or [4891, 70233]:
        pos, out = score_random(seed)
        print(f"RANDOM seed {seed}: 5000 records, {pos} with a true breach")
        for k, v in out.items():
            print(f"  option {k}: false PASS {v['false_pass']}, false FAIL {v['false_fail']}")
```

## Appendix B. The post-hoc checks, verbatim (section 6.4)

```python
"""POST-HOC, not pre-registered: (a) option 2' reads fills only; (b) 1b with order ids blanked at p=0.3."""
import random, sys
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, ".")
import breach_readings as b

def opt2p(evs, shut):
    for e in evs:
        if e.session_state in shut and (e.filled_qty or 0) > 0 and getattr(e, "order_session", None) != b.AUCTION:
            return False
    return True
b.OPTIONS["2'"] = opt2p
for cid, oracle, truth, res in b.score_planted():
    v = res["2'"]
    if truth is not None and v != truth:
        print(f"2' wrong on {cid}: truth={'PASS' if truth else 'FAIL'} got={'PASS' if v is True else v}")
for seed in (4891, 70233):
    pos, out = b.score_random(seed)
    print(f"seed {seed}: option 2' false PASS {out[chr(50)+chr(39)]['false_pass']}, false FAIL {out[chr(50)+chr(39)]['false_fail']}")
# (b) blank tokens
orig = b.ev
def ev_blank(*a, **k):
    e = orig(*a, **k)
    if e.execution_token is not None and RNG.random() < 0.3:
        e.execution_token = None
    return e
for seed in (4891, 70233):
    RNG = random.Random(seed + 1); b.ev = ev_blank
    rng = random.Random(seed); fp = ff = 0
    for _ in range(5000):
        evs, truth = b.gen_record(rng)
        got = b.OPTIONS["1b"](evs, b.J11_SHUT)
        fp += got and not truth; ff += truth and not got
    b.ev = orig
    print(f"seed {seed}, ids blanked 30%: option 1b false PASS {fp}, false FAIL {ff}")
```

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Madhavan and Panchapagesan (2000), Review of Financial Studies 13(3) 627-658 (line 160) |
| A | **Argues the other way:** Barclay and Hendershott (2003), Review of Financial Studies 16(4) 1041-1073 (line 161) |
