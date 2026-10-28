# R-CL433 — the Kraken creation walk charge, per pair

F10 `LOOP-COST-INPUT`, fault CL-433. Session adaptive-apex-oneclick-prod-e0,
2026-10-28. **RULED by Hussain** before this build: ledger addendum 965
(option 1, "yes") and its dated note of 2026-10-28 ("yes"). The charge is
decided PER INSTRUMENT from its own clean kappa lower bound by R-CL216-3's
rule: BTC-USD P3 (pending a break world above its bound), ETH-USD P3, SOL-USD
P1 with its bound stated, every instrument without a bound P1. This note
records what was checked before building, what the build found, and what it
does not settle. It re-opens no ruling.

## 1. The three sources, reconciled

| Source | What it says | Where |
|---|---|---|
| The code (what runs) | A Kraken touch block is charged its touch round trip; the walk was never added (R-CL216-3). The creation loop asks the REGISTRY first, a venue-measured block second, the matched interim third | `adaptive_apex/research/cell_cost.py` `block_round_trip`; `scripts/loop_background.py` cost cascade |
| The vault (what was ruled) | The walk is charged per instrument at its own bound (965 dated note); majors' kappa is never carried to minors (R-CL223-1); a decision on "0 of 0" break worlds is refused (953) | `MILESTONE_LEDGER.md` addenda 953, 965 |
| The research (what is known) | Hidden size makes the true walk smaller than the visible one, quote fading larger; the sign of kappa − 1 is an empirical question per market (`research/R-F10-COST-KNOWLEDGE-AND-BOUNDS.md` §4) | below |

**Where they disagree, and why.** The ruling's premise is that the measured
majors' CHARGE stands on the walk. The code shows it does not:

- **BTC-USD is registry-priced**: `KRAKEN_BTC_USD_SPOT_TAKER@2`, 180.00 bps
  all-in at USD 5,000, the order edge's own oracle. It never reaches
  `block_round_trip`.
- **ETH-USD and SOL-USD have no book read** in
  `data/health/per_instrument_cost.jsonl` (264 rows, run days 2026-10-01 and
  2026-10-03, only the prospecting targeting table's instruments). Each is
  charged the MATCHED interim: the median of 105 minors' touch round trips,
  193.66 bps. That figure describes other instruments.
- **Every instrument with a touch block is a minor**, which has no kappa bound,
  so it is P1.

So the ruled per-pair decision, built faithfully, moves **0 of 133** live
creation charges today (measured: `mc_cl216_cost_notional_basis` I8, 126 live
blocks unchanged). The disagreement is an **unbuilt measurement**, not a stale
ruling. The kappa collector watches majors; the cost measurer watches minors.
That is logged as its own fault through the door, Needs a ruling: measuring
the majors' books would move ETH and SOL off the matched interim, in the
PERMISSIVE direction (their own touch is about fee plus 1 bp, against 193.66).

## 2. Graded findings

| Grade | Source | Finding | Used how |
|---|---|---|---|
| A | Efron & Morris (1975), *JASA* 70(350):311–319, "Data analysis using Stein's estimator and its generalizations" | Per-group estimates from small samples are beaten in total squared error by estimates shrunk toward the pool (partial pooling) | **The source that argues the other way.** It favours a shrunk per-pair kappa over each pair's raw bound. Not adopted: the ruled statistic is each pair's own bound, and shrinkage would carry BTC's book onto SOL, the transfer R-CL223-1 forbids. Stated as a limit (§4) |
| A | Hall & Martin (1988), *Biometrika* 75:661; the discrete-median inconsistency results that cite it | The bootstrap of a sample median converges slowly (variance error of order n^-1/4); where mass piles at two points the sample median has a two-point limit and the Efron bootstrap is inconsistent | Explains SOL's lower bound of ~0. 46.3% of SOL's clean runs read kappa < 0.05, so the median sits on a mode boundary. The bound is a property of the statistic, not of SOL's cost |
| A | Obizhaeva & Wang (2013), *Journal of Financial Markets*, optimal trading with resilience | Book resilience means the visible walk overstates a patient order's cost | The 0.25 and 0.5 break worlds (already registered under R-CL216-3) |
| B | Frey & Sandås (2017), iceberg orders and the visible book (practitioner-measured exchange data; academic, not selling) | Hidden size lowers price impact, and an iceberg's impact depends on the fraction executed | kappa < 1 is expected wherever icebergs rest. Consistent with ETH 0.78 and SOL 0.32 medians |
| C | Kraken's own level-3 documentation, which excludes the hidden quantity of iceberg orders | Hidden size exists on this venue | Context only; nothing decided on it |
| E | A per-pair floor for the rule's re-run | Worth pre-registering: which statistic (own bound, shrunk bound, share at zero) decides a bimodal pair | Not run: raised, not adopted (§4) |

## 3. Measured on this tree, and simulated

**Measured on our own stores** (`data/health/kraken_kappa_samples.jsonl`,
36,351 rows, 712 clean by `kappa_estimate.clean_subset`, run day 2026-10-28,
seed 20261015; reproduced to the digit of prod-07's hand-over):

| Pair | Clean n | Median | Lower 95% | Share kappa < 0.05 | Share in 0.9–1.1 | Mean |
|---|---|---|---|---|---|---|
| BTC-USD | 290 | 1.0884 | 1.01417 | 33.8% | 10.3% | 16.7 |
| ETH-USD | 272 | 0.7778 | 0.66185 | 35.3% | 29.0% | 0.876 |
| SOL-USD | 147 | 0.3189 | ~0 (8.9e-12) | 46.3% | 32.0% | 0.58 |
| pooled | 712 | 0.9454 | 0.8319 | — | — | — |

`kappa_estimate.kappa_floor` handed the RAW store read **0.0** against the
clean 0.832. Fixed in this build: it takes the clean subset itself, and the
fix is idempotent for callers that already pass the clean subset.

**Simulated** (`scripts/mc_cl216_cost_notional_basis.py` `monte_carlo`, 104
instruments, 100,000 cells a world, seeds 20261013 / 1 / 7):

| Floor | Decision | P2 break worlds | P3 worlds | Worst P2 keep |
|---|---|---|---|---|
| 0.0 (SOL) | P1 | 64 of 108 | 41 of 45 | 0.803 |
| 0.26 | P3 | 37 of 54 | 27 of 27 | 0.909 |
| 0.319 (SOL's median) | P3 | 37 of 54 | 27 of 27 | 0.909 |
| 0.662 (ETH) | P3 | 52 of 54 | 27 of 27 | 0.950 |
| 0.832 (pooled) | P3 | 52 of 54 | 27 of 27 | 0.950 |
| 1.0142 (BTC, registered world) | **P2** | 27 of 27 | 9 of 9 | 0.956 |

The sweep at 0.26 and 0.319 ran before the 1.0142 world was registered
(4861bd09). The re-runs at 0, 0.662, 0.832 and 1.0142 ran after it. Each
decision at the lower floors is unchanged, as predicted in
`artifacts/cl433_btc_break_world_registration_2026-10-28.md`.

**Agreement:** the three legs agree on the mechanism and disagree on one
pair. The literature (A: hidden size) predicts kappa below one where icebergs
rest. The store measures ETH and SOL below one and BTC just above it. The
simulation's decision follows each pair's floor monotonically: P1 only below
0.25, P3 between, P2 above about 1.01. They disagree on **SOL**, where the A
statistics source says the ruled statistic is unreliable. SOL's P1 rests on a
bound the bimodal median cannot support, and any floor above 0.25 decides P3.
That disagreement is recorded, not resolved: the ruling fixes the statistic.

## 4. Break test of the ruled build

| Threat | Finding | Disposition |
|---|---|---|
| Reused holdout | The worlds are the ones R-CL216-3 pre-registered; two break worlds were added, each in its own commit before any run read it (a5ab605f, 4861bd09) | holds |
| Hindsight labels | The per-pair split came AFTER the pooled reading. Its justification is R-CL223-1 (no transfer between instruments), which predates it | holds, stated |
| Small N per cell | SOL n 147 with a bimodal ratio; its bound is a statistic artefact (§2, A) | LIMIT, stated on `WALK_CHARGE` |
| Uncounted trials | Floors tried: 0, 0.26, 0.319, 0.662, 0.832, 1.0142, plus prod-07's 0.8814. All are recorded here; none was chosen on its outcome | counted |
| Cost differences | Moves 0 of 133 live charges (I8). A P3 charge would add half the walk on a future ETH or BTC touch block | holds |
| A settled ruling it re-opens | None. BTC's P2 reading is PRESENTED; the charge stays P3 as ruled | holds |
| An existing module it duplicates | `kappa_estimate.summarise` is reused; `pair_floors` is its per-pair view, not a second estimator | holds |
| A vacuous re-run | A live bound above every world would decide on "0 of 0" and still match BTC's declared P2 reading | **fixed**: `per_pair` reads VACUOUS and I6 goes RED; plant `floor-above-worlds` |
| The live store moving | The bound moved 0.8814 to 0.832 in a day; the bootstrap moves BTC's bound by ±0.0004 across seeds (1.0138 to 1.0142) | the decision is DECLARED with its run day; the gate re-runs it daily and is RED when a reading moves |

## 5. What this does not settle

- BTC's rule now reads **P2** on its registered world (54 of 54, 27 of 27,
  worst keep 0.9563). That is for Hussain. BTC is registry-priced, so no
  creation charge moves either way until a BTC touch block exists.
- The majors carry no book read, so no ruled P3 can reach a live charge
  (logged through the fault door).
- Which statistic should decide a bimodal pair (§2 E) is a question, raised
  and not adopted.
