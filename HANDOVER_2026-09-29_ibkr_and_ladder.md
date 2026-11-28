# Handover — 2026-09-28/29: the fee ladder, and what the open market showed

Read this, then `MILESTONE_LEDGER.md` bottom-up from **addendum 445**. The register
is `tools/register.py` over vault `05-build/open-items.md`; the ledger is the
record and the register is the list.

**Standing rules carried verbatim, per their own instruction:** R1 provenance at
the moment of proposing · R2 close when the evidence is complete · R3 build the
gap, not the check · R4 route before declaring broken. They are in `CLAUDE.md` in
full and this session was shaped by three of them.

---

## START HERE, IN THIS ORDER

1. **`python -m pytest tests/ -q`** with the 3.14 interpreter
   (`C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe`; `.venv` is
   dead and plain `python` is 3.13 with no pytest). Record collected AND passed.
2. **Expect ONE failure that is not yours:** `test_done_index.py::
   test_every_addendum_from_the_baseline_carries_rulings_and_files` reports addenda
   **442 and 443** as carrying no `RULINGS` and no `FILES` line. Both are the
   concurrent charter session's commits (`4561934`, `376c922`). Supplying those
   lines would mean asserting what their rulings and files were. **Leave it and say
   so.** If a second failure appears in `test_l_metamorphic.py`'s sequence pair,
   that is the known flake its own docstring describes — the three loops writing
   between two builds.
3. **Read addenda 444 and 445.**

---

## WHAT LANDED

### `G25 CP-TIER-LADDER` — addendum 444, commit `e992ca1`

The registry held one rung of a ladder the venue charges by volume, and nothing
kept today's figure current. `G07` measured the rung, `G08` printed it *"reported,
never applied"*, and **no code consumed either.** Hussain found it by reading the
XRP registration.

**The synthesis, and it is the thing to preserve:** the LADDER is the dated commit
and it PRE-AUTHORISES the moves. Committing one says *these are the rates this
account may be charged, and here is the rule for which applies.* A measurement
picks among them. **A measured rate off the ladder raises.** So the loop supplies a
POSITION and the commit supplies the RATES — which satisfies CLAUDE.md's *"the
registry changes only by a dated commit, never by the loop"* in substance rather
than by letter.

Two numbers that were arguments and are now the venue's own fields: `maxfee`
equals `fee`, so the registry **cannot under-charge** BTC-USD or XRP-USD, and the
over-charge is bounded at **75 bps** — which is what addendum 362's 32 false
negatives were counted against. Staleness caps at **30 days, derived** from
Kraken's own trailing window, beyond which a volume shares no days with the priced
one.

**Nothing repriced**, pinned by `test_the_build_is_numerically_silent_today`. So no
re-scoring stage is owed. It starts mattering the day the tier moves.

**Where it lives, and why not where I first put it.** Resolution is in
`CostRegistry.resolve`; the ladder's rates are in `cost_registry.py`. The first
build put resolution in `cost_surface` and the rates in the new module, and two
existing checks refused it: **`mc_cost_surface` I5** (*the surface invents no
number* — a surface that rebases a point is a second cost source, R-002's shape)
and **T1b** (cost rates outside the registry are a ratchet). Both were right.
**The split now reads: changing a RATE is a registry commit, changing the RULE is a
change to `fee_ladder`.**

Open, not blocked: the ladder's rungs above 2,500 are unknown, because the only
source that applies to this account names the current rung and the next one. A
`TradeVolume` measurement after the account crosses 2,500 would name the one after.

### The IBKR session — addendum 445, market open, gateway authenticated

**THE FINDING THAT OUTRANKS THE MEASUREMENTS: two of the three registered fx
crosses do not exist at IBKR.** CHFZAR is real (CHF.ZAR, conid 208558349,
IDEALPRO CASH). **CHFSGD and MXNZAR do not exist** — CHF quotes against 11
currencies and SGD is not one; MXN and ZAR each quote against JPY alone. Enumerated
in BOTH directions via `secdef/info`, so it is a positive search and not an
inference from an error string.

Both carry **ratified** cost schedules — `G16`'s MXNZAR v2 at 6.00 bps (addendum
441) and CHFSGD's v1 (addendum 266, ratified 267). Filed as **`G26 CP-FX-VENUE`,
Hussain-owned, tier 1.** Nothing was removed: striking a ratified universe member
is a governance act. **`X21`'s grade confirm is entangled with `G26` and should not
be answered first.**

Addendum 388 was right about two of the three. On 2026-09-27 I recorded its
inference as refuted for CHF.ZAR and flagged the other two as unchecked; the
scoping is the only reason this reads as a confirmation and not a contradiction.

---

## THE MISTAKE MOST WORTH CARRYING

**A stub written to the shape you assumed tests the assumption, not the venue.**

My first `resolve_conid` fix searched the base currency and matched the quote
currency out of the rows. **The quote currency is not in that response at all.**
The matcher could never have worked — and **all fifteen of its tests passed**,
because I had written the stubs to the shape I assumed. The live call caught it.

The one thing that saved it is the one thing it got right: it **REFUSED** rather
than taking the first row, which would have priced the CHF base contract as the
cross. Every stub in `tests/test_ibkr_conid_resolution.py` is now transcribed from
a real 2026-09-29 response, and the class of error is recorded in the file.

**The general form, for the next session:** where a test drives a stub of an
external system, the stub is a claim about that system and needs its own evidence.
A passing suite over invented shapes is not evidence.

---

## WHAT IS MEASURED AND WHAT IS NOT

**NOT measured: the CHF/ZAR spread.** One realtime tick was seen — 6509 `RB`, bid
19.66679, ask 19.66898, sizes 500K/1M, about **1.11 bps against a registered
20.37**. **It is one observation and it is NOT registered**, and must not be: one
reading treated as a measurement is the error corrected three times in the
preceding week. The sampling run that would have made it a measurement is the one
that died. `G17` and `Y06` stay open.

Carry it as a shape, not a figure: both tells that condemned the 2026-09-27 reading
point the other way here — the sizes DIFFER where the frozen ones were both a
placeholder `1M`, and the venue graded it realtime. If it holds under a real sample,
the registered fx figure is out by an order of magnitude, in the over-charging
direction.

**Four defects in the sampler are fixed, and they are why the next run should
work:** it now tickles on the adapter's own 60s cadence (it never did, so every run
longer than the idle timeout lost its session); a partial run **writes the samples
it took** (ten minutes of live quotes were discarded with the exception before);
field **6509** is requested and **only a realtime sample is counted** — an absent
grade is NOT read as realtime; and the snapshot shape is checked before it is
indexed.

---

## THE FIRST THINGS TO DO NEXT SESSION

**The gateway wedged at the end.** Process alive and listening on 5000, every
endpoint returning an **empty body**, `localhost` and `127.0.0.1` identical — so
**the host is not the variable; do not chase it.** It needs an operator re-login,
and a restart of `C:\Users\info\Downloads\clientportal.gw` if that does not clear
it. Confirm with `/v1/api/iserver/auth/status` returning `authenticated: true`
before anything else.

**Then, market open and session live:**

```
python scripts/ibkr_quote_spread.py --on <today> --symbol CHFZAR.FOREX \
    --symbol AMD.US --symbol CHRW.US --symbol AIQUY.US --symbol ATEYY.US \
    --samples 60 --interval-s 15
```

US equities open **13:30 UTC**. Check `grades` and `counted` on every output row
before believing a median — a row whose `grades` is not `["realtime"]` measured
nothing. That covers `Y02`, `Y04`, `Y05`, `Y06` and feeds `G17`.

**Startable without any login:** `D06 HC-DQ-6` (tier 1, the have-vs-need data
table), `G21 CP-RESCORE` (which gates `G22 CP-HALFSPREAD`), `G23 CP-RELOOK`.

**Do NOT spend effort on `G18 CP-FX-CHFSGD` or further MXNZAR cost work** until
`G26` is ruled. Measuring a spread for a pair that does not exist is not worth
doing.

---

## WAITING ON HUSSAIN

Six live decisions, and `G26` is new and outranks the rest:

* **`G26 CP-FX-VENUE`** — a dated disposition on CHFSGD and MXNZAR: struck from the
  traded universe, or retained with a stated reason why a schedule is kept for an
  instrument the venue cannot trade.
* **`X19` / `X20` / `X21`** — the three PROVISIONAL grade confirms (XRP-USD 80 bps,
  the crypto band, MXNZAR 6.00). **`X21` waits on `G26`.**
* **`X18 CP-R7`** — when to raise the evidence bar. The paper book produced six
  trades in twenty-two days, so raising it now guarantees zero passes and nobody
  could tell a raised bar from a broken pipeline.
* **`X02 CP-G5LAPSE`** — a deliberate dated lapse and a forgotten one look
  identical in the record unless one is written down.
* **`G09 CP-FABRIC-COST`'s route** — 120 instruments targeted, 10 registered,
  intersection ZERO. Declare the fallback, grow the registry, or both.

---

## OPERATING NOTES THAT COST SOMETHING TO LEARN

* **Check the CONVERSATION window, not the per-turn budget.** The harness shows
  ~15M `total_tokens left`; the thing that fills is the 1m window. A figure that
  does not move while hundreds of thousands of tokens are spent is not measuring
  consumption. Ask the operator to run `/context` at row boundaries. Budget roughly
  50k per register row.
* **Bash output is the biggest consumer.** Pipe through `head`/`tail`/`grep`
  always.
* **Append the addendum BEFORE the suite, then commit.** The checks read the NEWEST
  addendum; a post-suite append ships unchecked, which is how 431 went in red.
* **A piped test run returns the pipe's exit code**, so never chain `&& git commit`
  behind `pytest ... | tail`.
* **Write patch scripts with the Write tool**, not heredocs — long heredocs
  truncate and mangle backslashes inside triple-quoted strings.
* **Two sessions share this tree.** Commit by explicit path list; never commit the
  charter session's files.
* **A test keyed to "today" against a ledger a daemon appends to will flake.** Two
  of mine did, mid-build. Derive dates from the ledger.
* **`tools/register.py` and `tools/id_namespace.py` needed a stdout reconfigure**
  to survive a cp1252 console — `register.py` was truncating its listing
  mid-output, so an operator read a partial register as the whole one.

---

## ADDED AT SESSION END — CHF/ZAR IS MEASURED, AND THE REGISTRY IS 17.7x TOO WIDE

The section above says the CHF/ZAR spread is "NOT measured" and that one tick must
not be registered. **That was true when written and is now superseded:** after the
re-login the run was repeated and COMPLETED. The dated note under addendum 445
carries it in full.

      60 samples, 15s apart, 11:36:49-11:51:42 UTC, ALL graded realtime, complete
      median 1.152 bps · p90 1.303 · mean 1.104 · sd 0.193 · min 0.529 · max 1.541
      60 distinct mids across 60 samples — a demonstrably live book

**Registered CHFZAR v1 is 20.37 bps, and it is REFUTED.** Addendum 326 measured
Corwin-Schultz's noise floor at around 20 bps on volatile names, so 20.37 is
indistinguishable from the estimator's own noise — not a badly measured spread but
an artefact. Roll-15m's 3.58 is 3.1x the measured median and also too wide.

**The direction is the costly one:** ~19 bps a side of over-charge, which is the
false-negative shape addendum 362 counted 32 of.

**IT IS DELIBERATELY NOT REGISTERED YET, and the reason is R1 and not caution.** A
registration carries its provenance, and today's honest provenance is *one
liquid-hours window on one day*. Three limits, none of which argues for keeping
20.37:

  1. 60 samples 15 seconds apart inside one window are **not 60 independent
     observations** — quoted spreads are strongly autocorrelated, so the dispersion
     describes the window, not the sampling error of the median.
  2. 11:36-11:51 UTC is the European session, when a CHF cross is tightest, so this
     is a **LOWER BOUND** on the day's typical spread rather than an average.
  3. Top-of-book at 500K-2M size — suits this estate's notional, says nothing about
     depth.

**SO THE NEXT SESSION'S HIGHEST-VALUE MEASUREMENT IS CHEAP AND OBVIOUS:** run the
same sampler in **two or three more windows across the trading day** — Asian hours
and late-US especially — and then register a dated CHFZAR v2 with a band that means
something, on the footing `G16` used for MXNZAR. `G17`'s register row carries the
figure and this reasoning.

Everything else in `G17`'s neighbourhood is unchanged, and **none of this touches
`G26`**: CHF.ZAR is the one cross of the three that genuinely exists at IBKR, so
measuring it is worth doing; the other two cannot be traded at this venue whatever
is sampled.
