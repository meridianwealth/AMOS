# Effective instruments with a non-crypto input — measured 2026-08-21

**Why this was measured.** C3-3's unblocker in `runtime/parameter_store.py` is a
conjunction: *(1) a non-crypto instrument among the estimator's inputs, AND
(2) effective instruments of at least 2, §46.9's ratified minimum.* Act 7 of the
Stage 1 build order proposed closing it. Before building anything, condition (2)
was measured, because it is a measurement and not a build.

**Method.** Daily log returns from the estate's own recorded series —
`artifacts/section8_crypto_prices_raw.csv` and
`artifacts/islamic_etf_prices_raw.csv` — aligned **by date, never by position**,
and passed to `compliance.shortlist.mean_pairwise_correlation` and
`effective_count`. The estate's own functions, called rather than
re-implemented. A row is dropped when any member of the candidate set has no
price that day, and the return chain restarts after a gap so no return spans one.

The dated-alignment requirement is not incidental: `shortlist` **refuses** a bare
sequence, and that refusal fired during this measurement. The ledger records why
— a positional alignment measured rho-bar 0.449 where the truth was 0.619, an
error in the direction that flatters breadth.

## Result

| Candidate estimator inputs | n | ρ̄ | Effective instruments | vs minimum 2 |
|---|---:|---:|---:|---|
| BTC + ETH | 2810 | 0.5885 | 1.259 | short |
| BTC + ETH + ISUS.LSE | 2742 | 0.2657 | **1.959** | **short by 0.041** |
| BTC + ETH + ISUS.LSE + ISWD.LSE | 2740 | 0.3360 | 1.992 | short |
| BTC + ETH + ISUS.LSE + ISDE.LSE | 2738 | 0.2630 | 2.236 | clears |
| BTC + ETH + ISUS.LSE + ISWD.LSE + ISDE.LSE | 2738 | 0.3405 | 2.117 | clears |
| BTC + ETH + XRP + ISUS.LSE | 2742 | 0.2949 | 2.123 | clears |

## The finding

**Adding *a* non-crypto instrument does not close §46.9.** The minimal reading of
the unblocker — take the non-crypto instrument the estate already holds a cost
schedule for, ISUS.LSE — lands at **1.959 against a ratified minimum of 2**. It
fails, narrowly, and narrowly is still failing.

**What closes it is a DIVERSIFYING instrument, not merely a non-crypto one.**
ISWD.LSE (developed world) barely moves the figure — 1.959 → 1.992 — because it
is a near-duplicate of ISUS.LSE's exposure. ISDE.LSE (emerging markets) clears
it outright at 2.236. This is the same failure mode the unblocker's own note
warns about from the other direction: *"a listed miner or a crypto-treasury
equity is a non-crypto instrument by any register and moves with crypto anyway."*
Membership in the non-crypto set is the coarse test; **the correlation is the
real one, in both directions.**

**A discrepancy worth recording, not resolving here.**
`BTC_ETH_EFFECTIVE_INSTRUMENTS_GAP` records BTC/ETH ρ̄ = 0.814 → ~1.1 effective.
This measurement gives ρ̄ = 0.5885 → 1.259 over the same estate data. The window
differs — this one is the ISUS-aligned intersection, 2015-01-02 to 2026-08-03 —
and the return convention may differ too. **Neither figure is asserted here to
be the wrong one.** It is flagged because two measurements of one quantity
disagree and only one of them is written into a gap that governance reads.

## What was NOT done, and why

**No emitter was built.** `parameter_store.py` states the trap by name: *"An
emitter could be written today; it would observe nothing, and a scenario that
passes because its detector saw nothing is a vacuous pass."* With condition (2)
measured at 1.959, building the emitter would have produced exactly that.

**No parameter set was registered.** Which series the estimator reads is a
registration act; a fourth instrument also touches the eligibility surface, and
AMOS is **Sharia-screened, not Sharia-compliant**. Both are governance calls.

**C3-3 remains BLOCKED**, and its unblocker is now measured rather than
asserted. R3: where a build does not move the verdict, that is the finding.

---

*Provenance (R1) — derived from data. Series: the two named CSVs at the working
tree, 2026-08-21. Correlation and effective count:
`adaptive_apex/compliance/shortlist.py`, called. Minimum of 2:
`parameter_store.EFFECTIVE_INSTRUMENTS_MINIMUM`, §46.9 as ratified. No figure in
this document is transcribed from another document.*
