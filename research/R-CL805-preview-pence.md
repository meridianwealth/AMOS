# R-CL805 — the IBKR cost preview sizes an LSE order in pence against a USD notional (G38 `CP-PREVIEW-PENCE`)

Cluster `F82-NON-US-EQUITY-COST`, row CL-805, which carries register row G38.
Session A14, worktree wt-A14, 2026-11-19. Handed from batch B-7 (Hussain,
2026-11-19: "yes"). **RESEARCH ONLY, to station 3** of
`05-build/fault-build-order.md`, which is held by the build order and not by a
ruling. Nothing is built here, and no claim is taken (`tools/fold_claim.py`:
"RESEARCH claims nothing").

Base: `b2e0ec81`. The live store was read in place, read-only, at
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\health\ibkr_cost_previews.jsonl`
(20 rows, last written 2026-10-20).

## §1 Station 1 — RE-VERIFY (R4 steps 1 to 6, run today)

**The row's figure reproduces.** Run on 2026-11-19 at `b2e0ec81`:

    _num('C8308.00') -> 8308.0     _num('H8308.00') -> 8308.0
    _num('8308.00')  -> 8308.0     _num('C83.08')   -> 83.08

`scripts/ibkr_cost_preview.py` `_num` (line 59, `re.findall(r"-?\d+(?:\.\d+)?", s)`)
drops any letter prefix silently. `git log -L` shows `_num` unchanged since
`2808bec7` (2026-09-22) and `last_price` unchanged since `aec290ee`
(2026-10-01). So the code has never returned `None` on a prefixed price.

**R4 (a): the record contradicts the code, and that contradiction is the
finding.** The G38 row in `05-build/open-items.md` and
`artifacts/ibkr_tier_2026-10-05/measurement.json` (`defect_found`) both say:

> "Its last_price() reads snapshot field 31 through _num(), which returns None
> on 'C8308.00' because of the 'C' prefix, so it raises 'no last price in the
> snapshot; cannot size'."

The refusal was observed. The cause given for it is false at every commit the
function has had. The likelier cause is in §4.

**The 100x is not hypothetical. It is on the live store already.** Every
preview row's own `raw_response` states what the venue priced. From that,
`last_price x shares / venue amount` gives the quote unit, derived from data:

| run_on | symbol | requested `notional_usd` | last_price | venue priced | price units per GBP or USD |
|---|---|---|---|---|---|
| 2026-10-01 | ISUS | 100 | 8184.0 | `1.00 GBP (0.0122 Shares)` | 99.84 |
| 2026-10-01 | ISUS | 1,000 | 8184.0 | `10.03 GBP (0.1222 Shares)` | 99.71 |
| 2026-10-01 | ISUS | 100,000 | 8184.0 | `1,002.20 GBP (12.219 Shares)` | 99.78 |
| 2026-10-01 | ISUS | 820,100 | 8184.0 | `8,217.03 GBP (100.2077 Shares)` | 99.80 |
| 2026-10-01 | ISUS | 2,460,300 | 8184.0 | `24,651.10 GBP (300.6232 Shares)` | 99.80 |
| 2026-10-20 | SGLN.LSE | 1,000 | 5978.0 | `10.02 GBP (0.1673 Shares)` | 99.81 |
| 2026-10-01 and 2026-10-20 | AMD.US | 1,000 to 500,000 | 530 to 615 | `999.38 USD (1.625 Shares)` etc. | 1.00 (four rows) |

Three findings from that table:

1. **Every LSE preview the script ever sized was roughly 100x too small**, and
   it was also in the wrong currency (a USD notional divided by a price in
   pence). ISUS at "USD 100", "USD 1,000" and "USD 100,000" all returned the
   USD 1.06 commission, which is the per-order floor. The register's predicted
   trap ("at 100x too small the per-order MINIMUM dominates") has already
   happened on the record.
2. **The operator worked around it by hand.** The 2026-10-01 rows request
   "USD 820,100" and "USD 2,460,300" to obtain GBP 8,217 and GBP 24,651
   orders. So `notional_usd` on those rows is false as a field. A reader that
   takes the field at its name is misled. Y08's `ordered_amount` only exists
   on the 2026-10-20 rows; the 2026-10-01 rows carry it only inside
   `raw_response`.
3. **The snapshot's raw row is not recorded.** `run()` keeps `last_price` as
   a float and drops field 31's text. So whether any stored price was a
   `C`-prefixed previous close cannot be known from the store, which is the
   register's first ask ("a close is not a quote") shown on the record.

**What the 100x has NOT reached (checked, not assumed).**

- **The registered ISUS v3 figures are sound.** `cost_registry.ISUS_MEASURED_BPS`
  = 5.285 and `ISUS_MEASURED_MIN` = 1.00 come from
  `artifacts/ibkr_tier_2026-10-05/`. That run sized by QUANTITY (qty 1 to 54),
  and its own provenance says the share price was "DERIVED FROM THE BROKER'S
  OWN RESPONSE ... Not taken from the market-data snapshot". It did not go
  through this script's sizing.
- **The registry's unit map is correct.** `cost_registry.PRICE_UNITS_PER_LISTING_UNIT`
  (CL-277 / CL-713, F79, 2026-11-13) gives ISUS 100, SGLN 100 and AMD.US 1. It
  was derived from these same rows by the same ratio, and the table above
  reproduces it.
- **No standing loop runs the script.** `scripts/loop_background.py` names
  neither `ibkr_cost_preview` nor `ibkr_quote_spread`. It is an operator's
  measurement tool, run at a login.
- **The fee reader is unit-honest.** `execution/venue_fee_measure.py`
  `_venue_amount` reads the venue's own amount and share count, never
  `notional_usd`. A pre-Y08 row without them reads UNMEASURED, "an absence,
  never a disagreement".

**Outcome for station 1: LIVE, RESTATED.** The defect is live, but its
mechanism is not the register's:

- a prefix is not refused; it is parsed and dropped;
- the 100x has already happened on six stored rows;
- the reader side (fees, registry) is protected;
- the WRITE side (the script's sizing, its `notional_usd` field, and the
  prefix it drops) is not.

## §2 Station 2 — CLUSTER by mechanism

The owner module is `scripts/ibkr_cost_preview.py`. The gap is that the
measurement script turns a broker quote into a size without the quote's unit
or its kind. **One more site carries the same mechanism:**
`scripts/ibkr_quote_spread.py:43` imports `_num`, and line 109 reads
`last = _num(row.get("31"))` into the sample's `last` field, so a previous
close is stored as a last trade there too. Its `spread_bps` comes from bid and
ask (84 and 86), is unit-free, and needs both sides, so the spread figure
itself is unaffected. Same function, same gap: **one cluster, and CL-805 stays
in F82**, the non-US-equity cost cluster that a non-US measurement feeds. It
names one owner module, so it is not split.

## §3 Station 3 — RANK

- **Constraint:** off the money path. It is a preview tool that places no
  order, and the registered figures it might feed are, today, measured by
  another route (§1).
- **Frees:** nothing. `tools/register_order.py --freed` lists G38 with
  nothing freed; no row's Blocked-on cell names G38 or CL-805.
- **Detection:** the health estate cannot see it. No health checker or
  `adaptive_apex/health/` module reads `ibkr_cost_previews.jsonl` or compares
  a requested size with the venue's priced amount.

So it is **tier 2** under the station's own rule ("undetectable by the
health estate"). That agrees with the derived order (`register_order.py`:
**23. G38 CP-PREVIEW-PENCE t2**). It is a priori and stated, and no Order
value was written.

**Why it matters next, despite the tier:** the registry now carries more
non-pence-safe non-US names (`DPLM.LSE`, `ABBN.SW`, `009150.KO` from CL-504,
and ten non-US rows from CL-694). Measuring any of them with this script would
land on the floor the way ISUS did, unless the operator inflates the notional
by hand again.

## §4 Drill step 4 — DIFFERENTIAL (why did 2026-10-05 refuse?)

The refusal observed on 2026-10-05 ("no last price in the snapshot; cannot
size") needs a cause, and the register's cause is refuted (§1).

- **H1 — the prefix made `_num` return None.** Refuted: run today, and the
  function is unchanged since `2808bec7`.
- **H2 — the snapshot's first request returned no field 31.** IBKR's own
  documentation (as quoted in search results; the doc hosts return HTTP 403
  to this session, the same wall R-F82 hit) says *"This initial request will
  not deliver any data, but rather makes the stream available for future
  snapshot requests."* `last_price()` makes exactly ONE snapshot call and
  takes an empty field as "no price". The addendum's own three hand attempts
  saw field 31 populated, and the script's single call is the one that
  refused. This fits.
- **H3 — the session expired.** `measurement.json` records the ladder
  attempt "LOST TO SESSION EXPIRY - every body came back empty". It is
  possible for the script's run too, but the script checks `auth/status`
  first and refuses differently on a 401.

**The evidence that separates H2 from H3 is not on record**: the script
recorded no raw snapshot. H2 stands as the working cause, graded E (worth
confirming at the next login by recording the first and second snapshot
bodies). This matters for the build: a fix that only handles prefixes would
leave the refusal it was filed for.

## §5 Drill step 5 — THE GAP (R3)

**What is missing:** the preview's sizing step has no notion of what the
quote IS. It does not know:

- its **unit** (pence or pounds; the map exists in
  `cost_registry.PRICE_UNITS_PER_LISTING_UNIT`, but this script does not read
  it);
- its **currency** (the notional is named USD and divided by a GBP-pence
  price with no rate);
- its **kind** (a `C` previous close or an `H` halted price is read as a
  live last trade, and the prefix is discarded).

There is also no check of the size it produced against what the venue says it
priced.

**What the system does today in its absence:** it sizes the order ~100x (and
an FX factor) too small, the preview returns the floor commission, and the row
is written with a `notional_usd` that was never ordered. The reader side is
honest only because Y08 reads the venue's own amount back. Separately, a cold
snapshot refuses, which is the 2026-10-05 symptom.

**A note on the register's third ask.** "A sized quantity is asserted against
the broker's own returned share count": the broker echoes the quantity sent
(`(0.1222 Shares)` for qty 0.1222), so that comparison cannot catch a 100x.
The check that does is **price x shares / the venue's priced amount**, against
the declared unit. That is the same arithmetic that derived the unit map, so
the intent survives and the stated mechanism is corrected.

## §6 Sources, graded (station 5 is NOT run; this is what station 1 needed)

| Grade | # | Source | What it says | Scope |
|---|---|---|---|---|
| B | S1 | IBKR Web API v1.0, "market data fields", as quoted in search results (doc host 403) (grade: primary, read second-hand: **B**, IBKR documents its own product) | field 31 *"may contain one of the following prefixes: C – Previous day's closing price. H – Trading has halted."* The newer reference page lists only C | prefix meaning |
| B | S2 | IBKR Web API, "Top-of-Book Snapshots", as quoted in search results (grade: **B**, same seller) | *"This initial request will not deliver any data, but rather makes the stream available for future snapshot requests"*; *"This pre-flight request should include in its fields parameter all of the tags desired in the future."* | H2 |
| B | S3 | NautilusTrader `nautilus_interactive_brokers/data/convert.rs` (open source, read directly) (grade: **B**, open-source integrator (sells a hosted platform)) | *"IB reports a magnified contract's prices in a sub-unit of its currency (CBOT grains in cents, LSE stocks in pence), so these are divided by the contract's price magnifier."* | that the unit is a CONTRACT property (TWS `priceMagnifier`), not an exchange rule |
| C | S4 | Twelve Data support, "why are some securities quoted in smaller currency units" (grade: **C** (data vendor's help page)) | LSE securities are *"mostly"* quoted in GBp | **argues the other way** on a blanket rule: "mostly", not all. LSE also lists USD- and GBP-pound lines (LSEIOB1 GDRs among them), so "LSE = pence" is false as a rule |
| D | D1 | `ibkr_cost_previews.jsonl`, ten BUY rows (§1 table) (grade: **D**, own measurement) | ISUS 99.71 to 99.84, SGLN 99.81, AMD 1.00 | per listing, at those dates |

**Reading:** S3 and S4 agree that the unit is per contract or listing, not
per exchange. That supports a declared per-listing map (which exists) and,
where the Client Portal exposes it, the contract's own magnifier. Whether
`/iserver/contract/{conid}/info` or `secdef/info` returns a magnifier is
**unread** (the doc host returns 403). Graded E: read it at the next
authenticated login before designing around it.

## §6a Simulation leg — the script's own `run()`, replayed over 12 worlds

Simulated on the shipped path, not on a model of it: `scripts/ibkr_cost_preview.run()`
driven by a stub gateway, deterministic, over 12 worlds. The worlds are the
listing unit (1 or 100) x field 31's prefix (none, `C`, `H`) x a cold first
snapshot (IBKR's pre-flight, S2) or a warm one. ISUS is priced at GBP 83.08
(the G37 artifact), and the caller intends 1,000. Run on 2026-11-19 at `bacf89ae`:

| worlds | outcome |
|---|---|
| 6 cold-snapshot worlds (every unit, every prefix) | **REFUSED, "ISUS: no last price in the snapshot; cannot size"**, which is word for word the 2026-10-05 message |
| 6 warm worlds | SIZED; a `C` or `H` price is sized exactly as a live last trade |
| 3 warm worlds at unit 100 | the venue prices 10.00 against an intended 1,000: **size error 100.0x** |
| 3 warm worlds at unit 1 | size error 1.0x |
| all 12 | the prefix is recorded in **0 of 12** rows |

**What this settles.** H1 cannot produce the observed refusal: 0 of the 6
prefixed warm worlds refuse. H2 produces it in every world it touches. So the
2026-10-05 refusal is attributed to the pre-flight with a reproduction, not
by elimination alone; the confirmation at a real login (§4) stays owed,
because the stub encodes S2's description, not IBKR's bytes. The 100x is
exact and unit-driven, and the FX factor sits on top of it (the stub prices in
GBP and ignores it).

The replay, verbatim, so it can be rerun (`py -3.14 sim805.py <repo>`):

```python
"""CL-805 replay: drive scripts/ibkr_cost_preview.run() (the shipped path) with a
stub gateway over 12 deterministic worlds and report what it sizes."""
import itertools, json, os, sys, tempfile
REPO = sys.argv[1]
sys.path.insert(0, REPO)
import scripts.ibkr_cost_preview as P

PRICE_GBP = 83.08          # ISUS, artifacts/ibkr_tier_2026-10-05/measurement.json
NOTIONAL = 1000.0          # the caller's intended notional


class R:
    def __init__(s, body, code=200): s.b, s.status_code = body, code
    def json(s): return s.b
    def raise_for_status(s): pass


class Gw:
    def __init__(s, unit, prefix, cold):
        s.unit, s.prefix, s.cold, s.snaps = unit, prefix, cold, 0
    def post(s, url, json=None, timeout=None, **k):
        if url.endswith("auth/status"): return R({"authenticated": True})
        q = json["orders"][0]["quantity"]
        amt = q * PRICE_GBP
        return R({"amount": {"amount": f"{amt:,.2f} GBP ({q} Shares)",
                             "commission": f"{max(1.0, 5.285e-4*amt):.2f} GBP"}})
    def get(s, url, params=None, timeout=None):
        if url.endswith("accounts"): return R({"accounts": ["U0"]})
        s.snaps += 1
        if s.cold and s.snaps == 1:      # IBKR pre-flight: first call carries no fields
            return R([{"conid": 1}])
        return R([{"31": f"{s.prefix}{PRICE_GBP*s.unit:.2f}"}])


out = []
for unit, prefix, cold in itertools.product((1, 100), ("", "C", "H"), (False, True)):
    gw = Gw(unit, prefix, cold)
    P.resolve_conid = lambda *a, **k: ("1", "stub")
    path = os.path.join(tempfile.mkdtemp(), "x.jsonl")
    try:
        rows = P.run(on="2026-11-19", specs=[("ISUS", NOTIONAL)], session=gw,
                     base="http://stub", timeout=1, configured={}, out_path=path)
        b = rows[0]
        out.append(dict(unit=unit, prefix=prefix or "-", cold=cold,
                        outcome="SIZED", price_read=b["last_price"],
                        venue_amount=b["ordered_amount"],
                        size_error=round(NOTIONAL / b["ordered_amount"], 2),
                        prefix_recorded=any(prefix and prefix in str(v) for k, v in b.items()
                                            if k in ("last_price", "price_kind"))))
    except P.PreviewRefused as e:
        out.append(dict(unit=unit, prefix=prefix or "-", cold=cold,
                        outcome="REFUSED", why=str(e)))
for o in out: print(json.dumps(o))
```

## §9 Triangulation

**Agreement:** all three legs agree that the size is wrong by the listing's
unit: the store's ten rows give 99.71 to 99.84 for ISUS and SGLN (D1, derived
from data), the replay gives exactly 100x at unit 100, and S3 and S4 put the
unit on the contract or listing. They also agree that a prefixed price is
sized as a live one and never recorded. **They DISAGREE with the register
(G38) on the cause of the 2026-10-05 refusal**: the register blames the
prefix, while the code's history, the replay and S2 all point to the cold
first snapshot. That disagreement is the finding of station 1 (R4 (a)), and
it changes the build: a prefix-only fix would leave the refusal G38 was filed
for. The open edge is S2's second-hand reading; the next authenticated login
settles it by recording both snapshot bodies.

## §7 Drill step 9 — RECONCILE code, vault and research

- **Vault (G38) vs code:** the vault says a prefix is refused; the code
  parses and drops it. The cause is a stale **diagnosis**, never measured:
  the refusal was real and was attributed to the wrong line.
- **Vault vs code (unit):** the vault asks for the unit "resolved from the
  contract". The code has a DECLARED per-listing map, derived from data
  (CL-713). This is an unbuilt intent with a working stand-in. The build should
  read the map (an existing module; a second map would duplicate it) and treat
  a contract field as a cross-check where one exists.
- **Research vs the obvious fix:** stripping the prefix is wrong twice. It
  gives the 100x (the register's point), and it would still refuse on a cold
  snapshot (H2).

## §8 For the build (station 4 onward, NOT done here)

There is no ruling premise: Needs-a-ruling reads `no` on CL-805, and no
disposition was found for G38 in the ledger beyond addendum 573's filing.

The open design points the build must settle on evidence:

- the prefix kept with the figure, and a `C` or `H` price refused or
  labelled for sizing;
- a pre-flight snapshot (S2);
- the unit read from `PRICE_UNITS_PER_LISTING_UNIT`, refusing an undeclared
  listing;
- the notional's currency made explicit, or the size taken by quantity as
  G37's run did;
- the post-preview `price x shares / venue amount` check;
- `ibkr_quote_spread.py`'s `last` field labelled by its prefix.

Plants: the six stored LSE rows are the RED shape; the AMD rows are the GREEN
twin.
