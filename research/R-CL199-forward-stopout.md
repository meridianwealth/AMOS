# R-CL199 — the forward stop-out could not retire a dead edge; what it reads now, and why

**Fault CL-199, cluster `F50-PASS-CANNOT-BE-REVOKED`, folded into `L40 CR-FORWARD-JUDGE`.**
Written 2026-10-09 by session -a1. The repair's FORM rides CL-172's open ruling. It is
self-resolved here as **R-F50-4, PROVISIONAL**, under the delegation in addendum 477 and
Hussain's instruction to this session to *"solve any rulings you may need to solve on your
own with proper research"*. `forward_judge.STOPOUT_BASIS` reverts it in one word. Scope was
agreed with session `verify-concern-closure-session`, which owns CL-172's break-test and
logged CL-199. This act touches neither the per-strategy ladder (`risk_switches`,
addendum 151) nor `drawdown_limit.py`.

---

## 1. Station 1 — the row's claims, re-measured against HEAD 0087b0a (leg 2, measured)

| Row claim | Measured 2026-10-09 | Verdict |
|---|---|---|
| `forward_judge.py:442` passes the forward bar path to `stopout_memo` | line 442: `stopout=stopout_memo(sid, list(path)) if path else None` | holds |
| `:239-242`: the breach is `measured` with `room < 0` only | lines 240-242 | holds |
| `stopout_distance.py:92-99` maps the calculator's exception to `refused` | lines 93-99 | holds |
| `drawdown_limit.py:184-195` refuses `mean <= 0` | lines 186-195: *"'never', not a deep limit"* | holds |
| 15 of 15 verdict rows read `unmeasured` | a dry replay of the judge on the live stores: 15 holds, every leg below the 30-informative floor (dd_now 0.000-0.077) | holds; **latent** |
| the 8 profile-less strategies have nothing that can retire them | **new:** those 8 (0238, 0239, BH-ISUS-001, 7669, 7685, 7900, 7903, 8878) also have **no creation-time R-CL-16 limit on any record**. Their doors read `PASSED` strings, and BH-ISUS-001 has no pass row at all | a frozen limit **cannot reach them** without a reconstruction the spec forbids |
| — | on 7 of 7 pass rows recording both `g1_door_values.drawdown_envelope` and the F28 dial, the binding limit EQUALS the bootstrap p95 (`bg_passes.jsonl`: 12567 0.567, 14325 0.750, 15164 0.614, 17626 0.687, 17968 0.426, 17971 0.517, 18767 0.211) | the F28 dial may be read as the limit, labelled as the half it is |
| — | passes judged after the door's retirement record it in `g1_retired_door_values` (`scripts/loop_background.py:1472`) | the reader must try that field first |

**Five questions (handover §3).** The row RECOMMENDS two remedies (freeze; read a refusal as
a breach), and both were break-tested below. It makes one ABSENCE claim, *"nothing in the
forward stage can retire a dead edge"* for the eight. That claim held after a search: the
router needs F28 (absent), T-R14 needs F28 (absent), and the stop-out refuses. It cites
stores and fields, all present. It parses (`tools/id_namespace.py --check CL-199`: one
issuance). Its own remedy, "freeze", does NOT survive its own measurement for the eight,
because there is nothing to freeze. That is the finding that shaped the build.

## 2. Leg 1 — the graded sources

| Grade | Source | Read | What it settles |
|---|---|---|---|
| A | Bailey & López de Prado 2015, *Stop-outs under serial correlation and "the triple penance rule"*, J. Risk 18(2) — **R-CL-16's own source** | read FROM SOURCE this session (eScholarship PDF, 36 pp., extracted with pypdf) | p.3: *"Multi-manager firms allocate capital to a PM based on the statistics that characterize his track record. These statistics are then used to generate MaxQL or TuW limits ... realized MaxQL and TuW exceeding certain limits are taken as sufficient evidence ... that the PM is not living up to the expectations which granted him a capital allocation."* The null is the **allocation-time** claim, so re-fitting the moments on the forward path removes it. p.8 Prop. 3 assumes *"𝜇 > 0"*, the CLAIMED mean. p.9: the implied time under water *"allows us to enforce limits at all times"* — tested below as ITUW, and refuted under continuous monitoring |
| A | Howard, Ramdas, McAuliffe & Sekhon 2021, *Time-uniform ... confidence sequences*, Ann. Statist. 49(2) | read from source by the F50 session; quoted in `research/R-F50-forward-judge.md` §2 | *"monitored continuously using inferential methods that assume a fixed sample ... inflates Type I error substantially"* — why the refusal route goes to the edge check's uniform bound, and why plant N must read RED |
| A | McLean & Pontiff 2016, J. Finance 71(1) | read from source by the F50 session; quoted there | *"returns are 26% lower out-of-sample and 58% lower post-publication"* — development means are selection-inflated; it predicted AV_CLAIM would fail size (Q4), and Q4 was REFUTED |
| A | Kaminski & Lo 2014, *When do stop-loss rules stop losses?*, J. Financial Markets 18 — **the source arguing the other way** | read from source by the RISKFIT session; quoted in `research/R-RISKFIT-per-strategy-throttles.md` | *"the Random Walk Hypothesis implies that the stop-loss policy will always reduce the portfolio's expected return"*. A stop costs on edges whose losses do not persist, and W_REGIME's recovering edges are that case (frozen: 8.7% false, reported) |
| A | Lo & Remorov 2017, *Stop-loss strategies with serial correlation, regime switching, and transaction costs*, J. Financial Markets — **opposing** | **abstract only; CITED AND NOT QUOTED**, so it shapes nothing | reported to find tight stops underperform after costs except under high serial correlation |
| B | — | — | no practitioner source was leaned on |
| E | a horizon-budgeted anytime-valid test of the allocation claim, and fresh evidence POOLED across instruments | — | worth pre-registering: the first could hold size and gain power over FROZEN_LOSS. It needs a chosen false-retirement budget per horizon, which is a ruling's number (the same class as T-R5's run length), so it is not built here |

## 3. Reconciling code, vault and research (not ranking them)

* **The code** re-fits R-CL-16 on the forward path. **The ruling** (R-CL-16, IN_FORCE,
  `ruling_register.py:1796`) says the limit is *"recomputed with every running-score
  update"*. **The research** (Bailey & López de Prado) generates the limit from the
  allocation-time track record and tests the forward path against it.
* **Why they disagree.** The ruling's verb is ambiguous between two readings. One is that
  the MOMENTS are re-estimated (the code's reading); the other is that the COMPARISON is
  re-evaluated. The first reading tests the forward path against a null fitted to that
  same path, and the refusal is what that circularity looks like once the edge has died.
  The second reading is the source's own design. Because R-CL-16 cites the source, the
  reconciled reading is: **the limit is frozen at creation, and the comparison is
  recomputed at every update.** This is not a §51 amendment, since it changes no ruled
  number. It is recorded as R-F50-4, PROVISIONAL, and Hussain can reverse it.
* **What the code adds that neither of the other two said.** For 8 of 15 live strategies
  there is no creation-time limit to freeze. The source assumes one exists, and the ruling
  is silent. So for those eight the build keeps the re-fit and sends its refusal to the
  estate's size-controlled edge check (R4 clause (c): a refusal is the absence of a limit,
  never safety).
* **A contradiction named, not resolved by choice (R4 clause (a)).** On a profiled strategy
  the frozen limit equals the router's bad-luck dial (7 of 7, above). The router sends a
  breach to T-R14's edge question, while the judge's existing precedence makes the
  stop-out *"the one returns-side event that retires"* (`promotion_judge.judge_promotion`).
  So under the frozen reading the R-CL-16 retirement pre-empts T-R14 at the same drawdown.
  The precedence is the one already in the code, and this note states it rather than
  choosing it again.

## 4. Leg 3 — the simulation

`scripts/mc_cl199_forward_stopout.py`. The criterion was written FIRST
(`artifacts/cl199_forward_stopout_2026-10-09/criterion.md`, sha1 `c7f1f3c6...`, asserted
before any world is built). The worlds are the peer's `build_world`, imported unchanged:
6 worlds x 2 fresh seeds (61009201/2) x 400 paths x 5 years, with 11 cells. Development
statistics come from 2004-10-08..2015-09-01 and the worlds from 2015-09-02..2026-10-08.
Six arms were run, each checked every 10 bars above the ruled floors.

| Arm | Real falsely retired by 5 y (W_ORIG_F / 6M / GRAD / FAT) | Bleeding dead edges caught (W_ORIG_F) | Median delay after death | Verdict |
|---|---|---|---|---|
| as built (peer's `mc_cl172_retire_option.py`) | — | 0.000-0.003 | — | the defect |
| REFUSE_EDGE | 0.0002 / 0.000 / 0.0002 / 0.000 | 0.034 | 812 d | size-safe, weak |
| **FROZEN_LOSS** | **0.036 / 0.035 / 0.034 / 0.044** | **0.398** | 622 d | **size-safe, highest catch** |
| FROZEN_TIME (4 t*) | 0.061 / 0.063 / 0.057 / 0.052 | 0.182 | 647 d | fails size |
| FROZEN_PAIR (R-CL-16's two legs) | 0.079 / 0.080 / 0.073 / 0.076 | 0.420 | 607 d | fails size |
| ITUW (Bailey & López de Prado, "at all times") | 0.757 / 0.752 / 0.757 / 0.759 | 0.326 | 167 d | **refuted**: a pointwise 5% re-asked every check |
| AV_CLAIM (candidate) | 0.038 / 0.036 / 0.032 / 0.042 | 0.245 | 527 d | size-safe, dominated by FROZEN_LOSS |

Reported, not gated (pre-registered): in W_WEAK, FROZEN_LOSS falsely retires 11.7% of
real legs; in W_REGIME, 8.7%. Plants: **3 of 3 ran and read RED** (H: the refusal read as a
hold catches 0.000; N: the fixed-n claim test falsely retires 0.17-0.18 of real legs against
AV_CLAIM's 0.03-0.04; L: source-half limits differ from development limits). Invariant T
held: the explicit-claim block test equals the imported `tr14_days` at claim 0 on every
part. Invariant D held: two 40-path runs are byte-identical.

**No arm both holds size and reaches the 0.40 power bar.** FROZEN_LOSS misses it by 0.002,
and the bar is not moved. By the pre-registered decision rule 2 the default is
FROZEN_LOSS, and the finding is that closing K01 fully costs a false-retirement rate above
the ruled 5%. Accepting that rate is CL-172's ruling.

**Predictions:** Q1 held. Q2 was REFUTED: per leg, FROZEN_LOSS reads 3.6%, not the peer's
book-level 10.9% for its option C. ~~The difference is unexplained here, and the peer's
verdict will carry its own number.~~ *(struck 2026-10-09, same act: explained by UNITS,
§5a.)* Q3 was REFUTED: ITUW fires before death, so it catches
less after it. Q4 was REFUTED: AV_CLAIM held size.

## 5. Break-test of the adoption (handover §6's list)

* **Reused holdout.** None. Development and world halves are disjoint, and the forward
  stage never reads a cell's holdout (the frozen limit is the creation record itself).
* **Hindsight labels.** FROZEN_LOSS was found by the first CL-172 run after looking at
  eight options. It was re-tested here on fresh seeds against a criterion written first,
  and the peer is testing it independently on eight worlds.
* **Small N per cell.** 11 cells and 4,400 legs per world per seed. BROKEN n is about 800
  per world pooled.
* **Uncounted trials.** Six arms and three plants are counted. The decision was
  pre-registered.
* **Cost differences.** The worlds are net of each cell's all-in registered cost. DEAD0 is
  the cost-only death.
* **A settled ruling re-opened.** R-CL-16's NUMBERS (95%, 3x) are unchanged, and only its
  verb's reading is chosen, provisionally. T-R14's precedence is unchanged.
* **An existing module duplicated.** None. The creation-time limit is READ from the pass
  row, which the creation judge wrote. Nothing is recomputed, and the edge check is the
  existing `forward_edge_check`.
* **What broke and what was dropped.** The time leg (both alone and paired) and ITUW failed
  size and are not adopted, even though R-CL-16 names a time leg. That is recorded as a
  measured reason the ruled time leg is NOT read at the forward stage, and it is raised.
  Reconstructing the eight's limits was dropped as not honest: a replay of the hub's
  development window (`scripts/loop_background.py:1306-1310`) needs the candidate, labels
  and series as they stood on the day, and no record pins them.

**Agreement:** the three legs agree that the re-fit cannot test anything once the edge has
died. The source (the null is the allocation claim), our stores (a creation limit exists
for 7 of 15, and on all 7 it equals the router's dial) and the simulation (FROZEN_LOSS is
size-safe and catches about 40% against about 0%) point the same way for strategies with a
record. They disagree on the source's own practitioner advice: ITuW "at all times" is
refuted under continuous monitoring. They also part on the eight with no record, where the
only size-safe instrument catches 3%. For those eight the defect is narrowed and NOT closed.

## 5a. The peer's verdict, and a units contradiction RAISED, not settled

The CL-172 option (c) break-test (session `verify-concern-closure-session`, evidence committed
in 36c6c63: `scripts/mc_cl172_frozen_stop.py`, `artifacts/cl172_frozen_stop_2026-10-09/`)
landed while this note was written. Its book-level frozen stop with no rungs FAILS its
pre-registered test: it falsely retires 0.22-0.27 of real edges in its weak, regime and
swapped worlds against a 0.15 bar. That is a different object from this fold's per-leg
forward stop-out. The peer's arm that evaluates the frozen limit the way `forward_judge`
does (its C_FJ, pre-registered for an identity question only, so a candidate and not a
passed option) reads caught 0.25-0.45 and false 0.035-0.043, rising to 0.098 (regime) and
0.123 (weak). **That agrees with FROZEN_LOSS here.**

**Why the first run's 0.109 differed from 3.6%: units, which this session confirmed by
reading both owners.** `testing/stopout_distance.current_drawdown` (lines 49-60) is a
COMPOUNDED loss fraction, `(peak - cur) / peak`. `research/drawdown_limit.quantile_loss_path`
(lines 203-217) builds MaxQL from a SUM of per-period returns (`cum_mean += expected_step`;
`q = cum_mean + z * sqrt(cum_var)`). So the judge compares a compounded drawdown with an
additive limit. For the same path, a compounded loss fraction is smaller than the additive
loss, which makes the comparison looser than either owner alone states. This fold's
simulation uses the judge's own units (`underwater`: `1 - exp(since)` against `binding`),
so its figures measure what the judge will DO. **Which units R-CL-16 means is its owner's
call, and the default here rests on it (R4 clause (a): two owners reading one limit in
different units IS the finding).** It is raised, not repaired in this act.

A further limit the peer measured: at an honest development Sharpe of 0.08, R-CL-16 refuses
a limit on all 11 cells. So for weak edges FROZEN_LOSS reduces to the refusal route, and
AMD.US|ma_cross and ATEYY.US|macd have no development limit at all.

## 6. What remains open, named

* **Units (raised):** compounded drawdown against a sum-of-returns limit, as in §5a.

* **The eight with no creation-time limit** are covered only by the refusal route (0.034
  catch). Closing that needs either a ruling that a replayed limit may stand in for a
  missing record, or their re-spawn under the current writer (R-CL-20).
* **The time leg** of R-CL-16 is not read at the forward stage, because of the size
  measurement above. Whether the ruled time leg should be dropped, re-scaled or kept as a
  shadow is Hussain's call.
* **The power bar**: about 40% caught, with a median of about 2.5 years after death. More
  needs a higher false-retirement appetite, which is CL-172.

---

## 7. Dated note, 2026-10-09, same act — RULED, and the units ALIGNED

**The ruling.** Hussain ruled CL-172 together with CL-199, verbatim *"yes"*, in the dated note
"CL-172 with CL-199, per-strategy risk (RULED)" under ledger addendum 665 (read there by this
session, not taken from the relay). The forward stop-out reads each strategy's R-CL-16 limit
FROZEN at creation, so `STOPOUT_BASIS = "frozen"` (R-F50-4) is **ruled, no longer
provisional**. Strategies with no creation-time limit keep the re-fit, with a non-positive-mean
refusal routed to the edge check, as built. Addendum 151's per-strategy rungs are retired by the
same ruling; that is CL-172's fold (cluster F02), not this one. The note owed engineering one
thing before the stop-out is relied on: *"the units contradiction ... is aligned and recorded."*
In §1, §3, §5a and §6 above, "PROVISIONAL", "raised" and "owner's call" are superseded by this
section and are left as they stood when written.

**The choice: a COMPOUNDED FRACTION OF EQUITY.** The reasons:
1. it is the unit `dd_now` is in (`stopout_distance.current_drawdown`);
2. it is the unit the BINDING half already reports (`monte_carlo._max_drawdown`: *"Log returns
   in, fraction out"*);
3. it is the unit of the book's L = 30% and of the door record's own scale label (*"fraction of
   equity"*).
The closed-form half is a SUM of the same inputs, which under `path_risk`'s own reading is a
LOG loss. So it is converted by 1 - exp(-x) BEFORE the worse-of: `forward_judge.compounded_limit`,
applied to a creation record whose door threshold exceeds its p95 value (the closed form bound)
and to a re-fit whose `binding_source` is `closed_form`. To make that possible,
`stopout_distance` now reports both halves it chose between (`closed_form_loss`,
`bootstrap_loss`).

**Measured, so the alignment is not asserted.** The bootstrap half binds on every development
and full-history cell (11 cells) and on 7 of 7 live pass rows. The conversion therefore moves
**no limit in force today**, and §4's figures, taken on bootstrap-bound limits, stand unchanged.

**A further unit defect found by measuring, LOGGED, not fixed here: CL-202** (class K05, new
cluster `F64-RCL16-RETURN-UNITS`). The creation judge feeds SIMPLE returns to `path_risk`, which
compounds them as LOG returns. Feeding `log1p(r)` raises every limit: development half by 0.003
(CHFZAR) to 0.044 (DPLM), and ATEYY's full history by 0.07. So today's recorded limits are tighter
than their own definition. FROZEN_LOSS's measured size (3.4-4.4% false) was taken on those
understated limits, and once CL-202 is fixed it should be re-measured with
`scripts/mc_cl199_forward_stopout.py`. The fix changes the creation hub and is a separate act.
