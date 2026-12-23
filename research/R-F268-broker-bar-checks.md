# R-F268 — the broker bar reader refuses, by name, a read it cannot vouch for: a non-finite value, an inconsistent bar, a duplicated start, a series for another pair (F268 / CL-1344)

Session A3, worktree wt-A3, 2026-12-23. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). The row reads `Needs a ruling: no`, owner eng. Base 0d523c3c.

## 1. Route (R4)

**The claim, with file and quote.** `adaptive_apex/runtime/broker_bars.py` on 0d523c3c:
* `_num` is `return float(x)`, so `'NaN'` and `'inf'` are accepted.
* `kraken_bars` takes `series = [v for k, v in result.items() if k != "last"]` and never
  compares the key with the pair asked for.
* Both readers do `bars.sort(key=lambda b: b.start)`, with no OHLC, finiteness or unique-start
  check.

**The steps that answered.**
* Step 2, the module's own docstring, under clause (a). It says *"A read that cannot be honest
  is REFUSED by name (`BrokerBarsUnavailable`), never an empty list: ... a malformed answer"*,
  and the parse admits malformed answers. The docstring and the code are two owners that
  disagree, and that disagreement is the finding.
* Step 4, who consumes. `scripts/loop_bars.run_firing` sends every closed bar to `decide`, which
  runs the registered rule on the closes. A `BrokerBarsUnavailable` is already recorded there as
  a `MISSING:` tick, and nothing is decided.
* Step 5, the store of what happened. `data/loop_state/bar_ticks.jsonl` has holders 0 (the row's
  own measurement), so the fault is LATENT. Under clause (b), silence explains nothing.

## 2. Differential

* **G1: drop the bad bars and keep the rest.** Rejected. It changes the series the rule reads (a
  gap, or a shifted window) with nothing recorded. That is a silent repair, which the daily
  path does only under its own outlier policy.
* **G2: refuse the whole read by name.** **Chosen.** The rule reads every close, so a read with
  one bar it cannot stand on is a read it cannot stand on. The refusal route already exists end
  to end (MISSING tick, no decision).
* **Pair key: two ways to know it.**
  * K1: ask Kraken with `assetVersion=1` and expect the display key (`BTC/USD`).
  * K2: keep the request and expect the declared internal code where one exists, else the
    name asked by.
  * K1 changes the request, which `tests/test_f153_broker_bars.py` pins as a criterion. Editing
    that check to admit the build is what R3 forbids, so **K2 is chosen**. It reuses the
    estate's one declaration of Kraken's legacy codes, `kraken_depth_adapter.PAIR_CODES`.

## 3. Gap (R3)

**Missing:** any check between the venue's rows and the rule: finiteness, OHLC consistency,
unique starts and the series key.

**Today:** a NaN or infinite price, a high below the low, two bars with one start, or another
pair's series all come back as closed bars, and the rule decides on them.

**What the mechanism does that the check does not require:**
* Volume is held finite too.
* A zero or negative price is refused.
* The open is held inside the range, not only the close.
* The refusal names the bar's start and its four prices.
* The IBKR reader gets the same `_vouched` checks, not only Kraken.
* A legacy Kraken pair not yet declared is refused by name, never guessed.

## 4. Classification

No new number in a decision path. The checks are identities: price > 0, and low <= open, close
<= high. No venue, instrument, universe, compliance, §51/§46.3 or append-only change. A read is
refused that was wrongly admitted, and the refusal takes the existing MISSING route.

## 5. Pre-mortem

*Assume this failed in a month: why?*
* A future sub-day holder on a legacy Kraken pair not in `PAIR_CODES` (LTC, XLM, ...) reads
  MISSING on every tick. The refusal names the key it got, and the fix is one line in
  `PAIR_CODES`, which is the depth adapter's own rule (*"add it to PAIR_CODES deliberately"*).
* A single bad venue row stays inside Kraken's 720-bar window. Every read is then refused until
  that row ages out, up to 720 bars: 30 days at 1h. That is a long stall, but a named one. The
  alternative is deciding on a bar known to be wrong.
* Real rows breaking the identity: measured 0 in 2,880 real rows (§8).

## 6. Research, graded

| Grade | Source | Bears on |
|---|---|---|
| B | Kraken, REST API "Get OHLC Data" (https://docs.kraken.com/api/docs/rest-api/get-ohlc-data.md, read whole 2026-12-23, sha256 8d6d5b6c4f6b); the venue documents its own product, which it sells (spot trading) | *"Pair keys use the internal format (`XXBTZUSD`)"* by default; `assetVersion=1` makes them *"the slash-separated display format (`BTC/USD`)"*; *"An interval with no trades is returned as an entry with a `count` of 0: its open, high, low and close equal the previous close, and its `vwap` and `volume` are 0"*: the no-trade bar the twin keeps |
| — | the source that argues the other way | none found that says an exchange's own OHLC row may lie outside its range. The daily path's outlier policy (the estate's own) is the counter-position on DROPPING vs REFUSING, taken up in §2 G1 |

Decision rests on the B source and on our own measurement (§8); no A source bears on a venue's
key format.

## 7. Reconciliation

* **Code:** the module docstring promised refusal of a malformed answer; the parse did not
  deliver it.
* **Vault:** the row and the dossier's FP27 name the same lines.
* **Research:** Kraken documents the internal key and the flat no-trade bar. Both are honoured.

The disagreement was code with its own docstring: an unbuilt intent.

## 8. Own measurement

Derived from data, 2026-12-23, `research/data/R-F268-broker-bar-checks/kraken_replay_2026-12-23.txt`:
* The public Kraken OHLC answers for XBTUSD, ETHUSD, XRPUSD and SOLUSD at 60 minutes were
  fetched read-only, with no key: 721 rows each, keyed XXBTZUSD, XETHZUSD, XXRPZUSD and SOLUSD.
* Replayed through the new reader: 720 closed bars kept each, 1 forming bar dropped, 0 refused.
* Checked by hand, the same 2,884 rows: 0 non-finite, 0 inconsistent, 0 duplicate starts.
* The same pairs asked with `assetVersion=1` answered BTC/USD, ETH/USD, XRP/USD and SOL/USD,
  with identical rows. That route was measured but not built (§2).

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1344_broker_bar_checks.py, 25 nodes.
* On HEAD's reader, 21 plants RED and 4 twins GREEN
  (`research/data/R-F268-broker-bar-checks/plants_on_head_0d523c3c.txt`).
* After the build, 25 passed.
* No figure, threshold or policy moves, so no `mc_` gate is owed.

Two worlds were amended by dated note, each a world and not a criterion, with collected counts
unchanged (S2): `tests/test_f153_broker_bars.py::_kraken_body` (16) and
`tests/test_f153_bar_loop.py::_kraken` (10). Their fake bars closed outside their own high and
low. The closes, the keys and the timing are unchanged.

## 10. Break-test

* No fitted figure, holdout, label, trial or cost difference.
* No ruling re-opened: R-CL629-1 is untouched (the broker's own bars, the forming bar dropped,
  DELAYED refused).
* No module duplicated: the legacy codes are read from `kraken_depth_adapter.PAIR_CODES`, not
  copied. `runtime/data_integrity.DataIntegrityGate` is a stateful gate over one market event at a time
  (required fields, staleness, outliers, timestamps). It holds no OHLC identity and takes no
  `Bar` batch. `capability_inventory --check "bar integrity"` and `--check ohlc` found no bar
  checker.

**Agreement:** the module's docstring, the vault row and Kraken's page agree on what a read must
be. The code now agrees with all three, and 2,880 real bars pass while every planted fault is
refused.
