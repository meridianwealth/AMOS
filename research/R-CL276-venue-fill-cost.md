# R-CL276 — a venue fill's realised cost, in the paper sample's unit

Fault CL-276 (cluster F68-FORWARD-COST-BASIS, register row L54
`CR-FORWARD-COST-BASIS`). Session prod-7a, 2026-10-15. It was logged by the
CL-258 fold (`research/R-CL258-fidelity-readers.md` §1).

## 0. Pre-registration (fixed before `scripts/mc_cl276_venue_fill_cost.py` has run)

**The gap, named (R3).**
- `exchange_rate_wire.live_shortfalls` reads a top-level `strategy_id` and
  `shortfall_bps` on each live order row. The only writer, `_live_order` in
  `scripts/t2_live_run.py`, writes `{as_of, order, result}`, so it writes
  neither.
- Kraken's `submit_order` returns SUBMITTED with no fill. IBKR's polls to a
  fill price and reports no commission.
- T-R2's `shortfall_vs_twin` has no caller, and it measures live minus the
  TWIN's fill, not a cost.
- What the system does today: every live row would be counted "without a
  shortfall". T-R8's exchange rate would stay at its provisional 0.5, and T2's
  venue fidelity reading (CL-258) would stay UNMEASURED once fills exist.

**The definition.** It is in the unit the paper sample, condition (c) and the
registry share: one-way, bps of the fill's value.

    cost_bps = fee_bps + sgn * (fill_px - reference_px) / reference_px * 1e4
    fee_bps  = fee / (fill_px * filled_qty) * 1e4       (fee in the quote currency)
    sgn      = +1 buy, -1 sell
    reference_px = the venue's quote MIDPOINT at order submission; the last
                   price only where the venue gave no bid and ask, and the
                   basis rides on the row

- Delay (the decision price to arrival) and opportunity (an unfilled
  remainder) are recorded beside the cost and never in it. That is Perold's
  decomposition as T2 already applies it to paper (`_paper_fills_bps` counts
  explicit plus implicit only).

**What is built.**
1. `exchange_rate_wire.realised_fill_cost(...)`: the definition as a pure
   function, which refuses a malformed input rather than guess.
2. `exchange_rate_wire.live_shortfalls`: it reads the strategy from the row or
   the order's intent, and computes the cost from the row's `fill` and
   `reference_px` when it carries no `shortfall_bps`. A row with no fill, no
   fee or no reference is COUNTED with its reason, never read as zero.
   `live_costs` returns the reasons.
3. `_live_order` writes the context the cost needs: `strategy_id`, `side`,
   `reference_px` with `reference_basis`, and `notional_gbp`. It waits a
   bounded time for the fill through the adapter's own status read
   (`_await_fill`), and writes the fill block it found, or says none was found.
4. T2's venue reading: a priced row whose strategy has live costs carries
   `fidelity_block(costs, d_fill = pilot all-in / 2, flat = pilot flat / 2,
   source "venue")`, at the PILOT size where the live order is placed.
   Otherwise it carries the declared absence, with the count of live rows that
   carry no cost and why.

**The gate's legs.** These are fixed now; GREEN only if every leg holds on
every seed.
- **J1, recovery.** On planted fills with a known true cost (half-spread, fee
  and impact) for buys and sells, `realised_fill_cost` returns the truth to
  1e-9 bps on every fill.
- **J2, T-R2 is not the cost.** A reader that takes T-R2's explicit plus
  implicit as the cost is wrong by the twin's charge on every fill. Plant RED.
- **J3, the reference.**
  - The twin, the midpoint when bid and ask are present, is exact.
  - A plant that uses the last price while bid and ask exist is off by up to
    the half-spread. RED on every world where last differs from mid.
  - The last-price fallback's bias is measured and reported, not hidden.
- **J4, no silence.** An unfilled order, a fill with no fee or a fill with no
  reference is counted with its reason. A plant that reads it as zero goes RED.
- **J5, end to end.** Planted live rows go through `live_shortfalls` and
  `fidelity_block` into the CL-258 alert.
  - At a venue truth of 3x the registry's uncertain part, at n >= 30, the
    reading is UNDERSTATED and pages.
  - At 1x it is never decisive and never pages (the twin).
- **J6, one input.** T-R8's `measure` receives exactly the costs the venue
  reading reads.
- **Seeds:** fixed 2761017 and 2761018 (not dates), plus the run day. A fresh
  seed equal to a fixed one is refused.

## 1. Station 1 — measured 2026-10-15 at HEAD 1c3d57c

- **The writer.** `_live_order` appends `json.dumps({"as_of", "order",
  "result"})`. The strategy id exists only inside `order["intent"]`.
- **Kraken.** `submit_order` returns `{order_id, status: SUBMITTED,
  submitted_ts, client_order_id, raw}`. The fill (`avg_fill_price`,
  `filled_quantity`, `fee`, `notional_cost`) comes only from
  `get_order_status` / `_normalize_order`. The market event carries `bid`,
  `ask` and `price` (last).
- **IBKR.** `submit_order` polls to `{filled, avg_fill_price, status,
  fill_ts}` and carries no commission. So an IBKR fill's explicit cost is NOT
  reported by the venue here, and the fill is counted without a cost. It is
  never priced from the registry, which would make the venue reading model
  against model again.
- **The store.** `data/tester/live_orders.jsonl` does not exist. The live path
  is closed behind R-CL-21, so nothing here can be exercised against a real
  fill until the authority signs. Everything is built and proven on plants
  and a fake adapter.

## 2. Graded sources

| grade | source | quoted | what it decides here |
|---|---|---|---|
| A | Peterson & Sirri 2003, Journal of Financial Markets 6, 259–280, "Evaluation of the biases in execution cost estimation using trade and quote data" | "estimates of the effective spread overstate actual execution costs by up to 17%. The biases result from errors in the inference of the trade direction and errors in the assignment of the benchmark quote"; they "use OTIME [order arrival] as the time to assign the benchmark quotes" | the benchmark is the quote at ORDER ARRIVAL, and both named biases are removed by construction here: the side is our own order's, and the quote is the one the adapter read at submission |
| A | the same paper — **AGAINST the arrival benchmark** | "Ideally, execution costs would be based on market conditions observed at the time the trading decision is made" | the decision-time benchmark is Perold's full shortfall. T2 already separates delay from cost on paper (`_paper_fills_bps`); the venue reading must compare like with like, so delay is RECORDED beside the cost and never folded in |
| A | Perold 1988, Journal of Portfolio Management 14(3) — CITED AND NOT QUOTED (paywalled; read through secondary summaries only) | — | the decomposition T2 already uses; shapes nothing new here |

## 3. Measured and simulated

**The gate.** `scripts/mc_cl276_venue_fill_cost.py` is GREEN, its record
under `artifacts/cl276_venue_fill_cost_2026-10-15/`.
- 15 of 15 twins hold and 4 of 4 plants go RED.
- Seeds: 2761017, 2761018 and the run day 20261015. Each seed runs 2,000 fills
  and 200 end-to-end worlds.
- Two runs gave one digest, `96d86a7c6227a356`.

**The legs:**
- **J1:** the cost is recovered to within 1.1e-12 bps of the planted truth
  (half-spread, impact and fee) on every buy and sell.
- **J2:** a reader taking T-R2's live-minus-twin as the cost is wrong on 6,000
  of 6,000 fills, by the twin's own charge.
- **J3:** the shipped reference, the midpoint, is exact. A last-price plant is
  wrong on 6,000 of 6,000 fills where last differs from mid. The fallback's
  bias was MEASURED on planted books with half-spreads of 0.2–40 bps: a median
  |bias| of 7.72–7.82 bps and a maximum of 37.6–39.0 bps. That is why the row
  names its basis, and why the midpoint is the reference wherever the venue
  gives a quote.
- **J4:** an unfilled order, a fill with no fee, a missing fill and a row with
  no strategy are each counted with their reason. A zero-filling reader goes
  RED on 3 of 3.
- **J5, end to end:**
  - At a venue truth of 3x the registry's uncertain part, the planted rows go
    through `live_shortfalls`, `_venue_fidelity` (the pilot's all-in) and the
    CL-258 alert, read UNDERSTATED at the uncertain level and page.
  - At 1x they are never decisive and never page.
  - Read against a DEPLOYED all-in instead of the pilot's, a correct venue
    reads decisive on 195 of 195 worlds (the plant).
- **J6:** T-R8's `live_shortfalls` and the venue reading's `live_costs` return
  the same costs on every world.

**Live re-score (R3 gates the stage, measured).** The real T2 station was
re-run on today's stores (as of 2026-10-15) into the scratchpad. The live
status was byte-identical before and after (md5 `be7fc5a1…`).
- 0 of 15 states moved.
- `data/tester/live_orders.jsonl` does not exist, so all 10 venue readings
  read "no venue fill with a realised cost yet (0 live row(s) without one)".
- T-R8 is unchanged (live n = 0, provisional 0.5).
- The CL-258 readers read GREEN with 0 alerts.

## 4. Known gaps

- **IBKR commissions are not reported by the adapter**, so IBKR fills are
  counted without a cost until the adapter reads the execution's commission.
  That is a separate seam, named in the addendum's LEFTOVERS.
- **Delay is not measured.** `_live_order` holds no decision price. The
  strategy's signal close is upstream of the T2 station.

**Agreement:** the legs agree.
- **The arrival midpoint.** Peterson & Sirri's benchmark quote at order
  arrival is the reference that compares like with like with the registry's
  half-spread and with paper's explicit-only sample. J5 reads a correct venue
  correctly against it, and a size mismatch alone falsely, 195 of 195.
- **The two biases they measure** (inferred direction, mis-timed quote) are
  absent by construction: the side is the order's own, and the quote is the
  one read at submission.
- **Where the source DISAGREES:** its own ideal, the decision-time benchmark,
  is the full implementation shortfall. Here it is recorded as delay beside
  the cost and never folded in. It is UNMEASURED today, because `_live_order`
  holds no decision price (§4).

**What re-opens it:**
- the first real venue fill (re-run J5 on its measured dispersion);
- an IBKR commission read (the IBKR fills move from "without a cost" to
  costed);
- a venue whose quote is stale at submission (the last-price bias above then
  applies).
