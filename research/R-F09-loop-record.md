# R-F09 — the creation loop's record: WHEN, WHICH, WHY, and what a judged window DID

*Cluster `F09-LOOP-RECORD-UNTIMED` (faults CL-49, CL-69, CL-87), session -a1,
2026-10-13. Rulings: none owed. CL-49's row says "no — recording only; if any
stored metric is ever made a gate, that is a ruling"; CL-69's says "a record
shape is engineering; the ONE field name for time is a convention to fix, not a
ruling"; CL-87's says "no". `tools/rulings_tickets.py`: no open tickets.*

## 1. Station 1 — the rows re-measured, not inherited

| Row | What the row said | Measured 2026-10-13 |
|---|---|---|
| CL-69 | progress rows `{cell, outcome, refusal}`, no time, no join key; untimed prose log | 277,963 rows; keys `cell`, `outcome` on all, `refusal` on 55,948, `tier`/`family` on 20,518 (added since the row was logged); **no time, no process, no strategy or batch id on any row**; `bg_run.log` is 7,361 lines and is NOT the whole history (4,501 "judging" lines against 5,932 registered batches) |
| CL-69 | "a cause is a class name plus 90 characters" | the FETCH path now carries HC-DQ-0's structured refusal (vendor, status, body code, `detail` cut at 200); the gap that remains is the JUDGE path: a raise or a kill mid-judge records nothing at all |
| CL-49 | judged row keys: no Sharpe, moments or duration | confirmed and wider: `CreationScore` computes Sharpe, PSR, the haircut, n, skew, kurtosis and E[max SR] and the row keeps only the DSR; `drawdown_limit.calculate` computes time under water and the exact recovery and the row keeps only `binding_loss` |
| CL-87 | 5,626 batches, 29 unresolved, 423 resolved without a row | **5,932 batches, 5,895 resolved, 37 unresolved; the 423 unchanged** — every one registered 2026-08-28..30, the failures file's first commit is 2026-09-01, and every one a FAIL by its own pool summary (0 passes among them) |
| CL-87 | (why the batches are unresolved — not stated) | `judge_survivor` registers the batch FIRST and is called with no handler, so any raise or kill after registration leaves it open. Read from the prose log by ADJACENCY: **35 of 37** have their "judging" line followed directly by a new process's startup line; one (`BG-S-BG-0042`) is followed by another cell's judging line; one (`BG-S-BG-0019`) predates the log's first line. *(A first, looser scan of mine said 36; the 36th was BG-S-BG-0042, whose successor is not a restart. Corrected before anything was written.)* |

**The mechanism behind the 35, observed live during this build:** the scheduled
`ensure` restarts the creation loop whenever its source changes
(`daemon_manager status`: "SOURCE CHANGED: `ensure` auto-restarts it"). It did
so four times in fifteen minutes while two sessions edited the file; a restart
that lands inside a judge IS an abandoned batch. By design (`HC.daemon_code`) —
what was missing was the record of it.

**The existing ask this cluster answers.** Vault
`05-build/health-checker-closure-build-order.md` §18 (register row I30) asks the
creation track for *"a timestamp the loop minted AND the data's own time, plus
a join key (the cell id) on every progress row"* (CL-69, CL-72; K14, K15).
Built here. Its items 1 and 5 were built by F10 and F06; items 2, 3 and 6 are
other clusters'.

## 2. Graded sources

| Grade | Source | What it says here |
|---|---|---|
| A | Mohan, Haderle, Lindsay, Pirahesh & Schwarz 1992, *ARIES*, ACM TODS 17(1) | p.111: the analysis pass "determines the list of transactions that are to be rolled back"; the intent is logged before the act. Shapes `judge_start` (fsynced first) and recovery at `run_start`. **Diverged from deliberately:** ARIES rolls losers back; we never resolve the pool's batch (§4) |
| A | Lamport 1978, CACM 21(7) | "IR1. Each process Pi increments Ci between any two successive events"; across processes the ordering must be put in explicitly. Shapes `seq` per run across every row, and `prior_run_id` on `run_start` |
| A | Yuan, Park & Zhou 2012, ICSE | "Majority (62%) of them are adding new variables that are causally related to the log message" — context is added AFTER the failure. Shapes recording the inputs now |
| A | Yuan, Zheng, Park, Zhou & Savage 2012, *LogEnhancer*, ACM TOCS 30(1) | values live at the log point are cheap; reconstruction is what costs. Shapes `inputs` as identifiers on `judge_raised` |
| A | Chen & Jiang 2017, EMSE (replication of Yuan 2012) — **argues the other way** | "contrary to the original study, bug reports containing log messages take a longer time to resolve". The general benefit of logging did not replicate; the add-variables-later pattern did. So this build rests on OUR measurement (35 of 37 open batches explainable only by adjacency), not on a claim that logs speed diagnosis |
| A | Ding et al. 2015, *Log2*, USENIX ATC — **argues the other way** | "the overhead incurred by intensive logging is non-negligible". Barely applies at a handful of events per judge; it is why the message (4,000) and stack (12 frames, 6,000 chars) are capped |
| A | Chan et al. 2004, JAMA 291 | 62% of trials changed, introduced or omitted a primary outcome; "planned trials should be registered". Shapes keeping abandoned batches visible and unresolved |
| B | Sigelman et al. 2010, *Dapper*, Google technical report (Google sells cloud tracing) | a common trace id; an unknown timestamp bounded by causal order; a cap on annotation volume. Shapes `bounded_between` |
| B | OpenTelemetry Logs Data Model 1.61 (standard, "Status: Stable", not peer-reviewed) | Timestamp is "measured by the origin clock"; ObservedTimestamp "is equal to Timestamp" for self-generated events; exceptions use `exception.type`, `exception.message`, `exception.stacktrace`. Shapes the naming: `t` is the event's Timestamp, the data's time is a separate attribute `data_as_of` |
| A | Ornelas, Silva Júnior & Fernandes 2012, IJFE 17 — titled against, measures FOR | Spearman with Sharpe: Sortino 99.64-99.92%, Calmar 95.38-98.73%; rankings diverge only for measures with a different numerator. Shapes NOT storing Sortino/Calmar (recomputable from mean, sd and the drawdown stored) |
| A | Auer & Schuhmacher 2013, JIFMIM 24 (abstract) — **argues the other way at short T** | "In small time series sample sizes ... the rankings cannot be regarded as strictly identical". Holdouts are short. Harmless here because nothing stored selects; pre-registered as E below |
| A | Magdon-Ismail, Atiya, Pratap & Abu-Mostafa 2004, J. Appl. Prob. 41(1) | E[MDD] grows with T — log, sqrt or linear by the sign of the drift. Shapes n and bars_per_year beside every drawdown |
| A | Bailey & López de Prado 2012, J. Risk 15(2) | the paper's own code reads `(stats[3]-1)/4.` with kurtosis 5.78: RAW kurtosis. Shapes `kurtosis_convention: "raw"` |
| A | Lo 2002, FAJ 58(4) | "monthly Sharpe ratios cannot be annualized by multiplying by √12 except under very special circumstances". Shapes the per-bar Sharpe as primary, the annualised one derived with its method, lag-1 autocorrelation beside it |
| A | Simmons, Nelson & Simonsohn 2011, Psych. Sci. 22(11) | two DVs at r = .50 "nearly doubles the probability of obtaining a false-positive finding"; "The lower the correlation ... the higher the false-positive rate". Shapes `gates: False` |
| A | Harvey & Liu 2015, JPM | the tests never seen materially change the result. Shapes writing the profile on EVERY judged row, failures included |

CITED AND NOT QUOTED, shaping nothing: Eling & Schuhmacher 2007 (SSRN and the
publisher refused; quoted only second-hand through Ornelas), López de Prado
2018 *AFML* ch. 14 (no legitimate copy), Rosenthal 1979, Zakamouline (abstract
only, publisher sells consulting: B).

## 3. Our own measurements and the simulation

- **Measured on our stores** (station 1 above): 277,963 untimed progress rows;
  5,932 batches; 37 open; 35 explainable only by log adjacency; 423 rowless.
- **The live loop, on the working tree during the build:** four `run_start`
  rows in fifteen minutes, each naming the run before it; every new progress
  row stamped `t`, `run_id`, `seq`; no judge in flight at any restart, so
  recovery wrote nothing — correctly.
- **Simulation, `scripts/mc_f09_loop_record.py`** (fixed seed 20261013, fresh
  seed 7): I1 the profile's Sharpe, skew and raw kurtosis equal the judge's
  own estimators on 200 series to 0.0; I2 hand-built drawdown paths exact;
  I3 2,000 driftless paths at T = 1,000: mean fall 0.3928 against
  Broadie-Glasserman-Kou's 0.3905 (z = 0.63); I4 recovery claims only a dead
  run's unended intent, once, bounded by its last row; **I5 the REAL loop's
  `main()` on the no-op gate's seeded estate, three runs in three child
  processes — one KILLED inside the judge (exit 9), one whose judge RAISES, one
  normal: from the stores alone, 15 of 15 questions answered on the working
  tree, 0 of 15 on HEAD's loop**; I6 `final` reads nothing of the profile, and
  passing on ANY of four ratios at Spearman ~0.99, each at its own calibrated
  5% bar, passes **6.3%** of 4,000 null worlds (6.4% at T = 250 and 6.7% at
  T = 1,000 over 20,000 worlds in the exploratory run) — a ~30% inflation from
  choice alone, with a power gain of the same size (15.3% to 18.3%).
- **Five plants, each RED on the one invariant it re-breaks:** excess
  kurtosis (I1), a drawdown that does not count the start as a peak (I2),
  recovery that ignores liveness (I4), recovery that is not idempotent (I4),
  HEAD's loop (I5).

**Agreement:** the three legs agree on the mechanism — write the intent before
the act and recover the dead run's open intents from the log (ARIES, A), order
by a per-run counter (Lamport, A), and record the inputs at the failure
(Yuan / LogEnhancer, A) — and our own record shows why: 35 of 37 open batches
were explainable only by prose adjacency, and the real loop, killed and
raising, answers 15 of 15 questions after the build and 0 before. They
DISAGREE in two places, each resolved rather than ranked: (1) the literature's
recovery resolves losers and the registry's own rule keeps abandoned searches
open — the registry wins, because ARIES restores a database's consistency and
this record exists to keep a selection count honest (Chan, A); (2) the claim
that logging speeds diagnosis did not replicate (Chen & Jiang, A), so nothing
here leans on it. On the profile, the A sources agree that Sortino and Calmar
add nothing at long T and Auer & Schuhmacher say so less firmly at short T;
the simulation shows that even at ρ ≈ 0.99 letting any of them select inflates
false passes, so the disagreement is made harmless by recording without
selecting rather than settled.

## 4. Decisions (engineering readings — no ruling owed)

1. **ONE time field `t`**: ISO-8601 UTC with milliseconds and an explicit `Z`.
   The estate's good stores disagree with each other (`runs.jsonl` epoch
   floats, `chain.jsonl` zone-less ISO, the outbox epoch floats); the ISO form
   sorts lexically and names its zone. **The data's own time is `data_as_of`**,
   never folded into `t` (CL-72's distinction).
2. **`run_id` one per process, `seq` one per run across every row**; order by
   `(run_id, seq)`, never by `t`; `run_start` names `prior_run_id`.
3. **The pool's abandoned batches are NOT resolved.**
   `trial_registry.unresolved`: *"Kept answerable rather than swept up: a
   growing unresolved list is evidence of abandoned searches"*; `count` counts
   registrations, so resolving would hide evidence and move no count.
4. **Arming.** The journal is written only after the loop's own `main()` arms
   the run; a direct caller of the judge (a re-judge tool, a harness under the
   CL-85 write fence) writes nothing new. Progress rows are stamped either way.
5. **Recovery claims nothing it cannot verify:** an intent whose run's
   liveness cannot be read (no psutil, no pid) is left as an intent.
6. **The profile** carries n, mean, sd, per-bar Sharpe, the annualised Sharpe
   with its method, lag-1 autocorrelation, skewness and RAW kurtosis,
   drawdown (with its bars and T), time under water, hit ratio, average win
   and loss, average holding bars, for BOTH windows, plus the judge's own
   `CreationScore` and `DrawdownLimit` fields; **no Sortino, Calmar or Omega**.
   `gates: False`. Making any field a gate is a ruling (CL-49).
7. **No backfill of a profile onto past judged rows.** Computing a holdout
   profile for an already-judged cell is a re-read of the holdout (CL-140's
   domain); the 5,472 historical rows stay as they were.
8. **The 35 log readings are recorded as RETROSPECTIVE**, a status of their
   own (`OPEN_RECONSTRUCTED`), each quoting its two log lines — weaker
   evidence, named as weaker; the two the log cannot explain stay
   `OPEN_UNEXPLAINED` (R4 clause (b)).
9. **The tester's metrics file is not touched.** Its `metrics` block is fixed
   by `l.schema.json`, which forbids additional properties; publishing a
   Sharpe there is a signed-contract act (the CR route, as CR-046), not this
   fold's.

## 5. Pre-registered (E)

**Short-T agreement on our own data.** Once 200 judged rows carry a profile,
the Spearman correlation of holdout Sharpe with a holdout Calmar recomputed
from `mean` and `max_drawdown`, as a function of holdout n, tested against
Auer & Schuhmacher's short-T caveat. Nothing selects on the result either way.

## 6. Limits, stated

1. The journal covers the judge only. A kill inside the fetch, the screen or
   the pilot leaves no intent; those stations' outcomes are progress rows,
   written after the act, and a kill before one is still silent (the cell is
   simply re-asked).
2. `judge_end` is written before the caller appends the judged row, so a kill
   in that gap reads `SUMMARY_ONLY` (the pool was resolved inside the judge),
   never a false open.
3. A stamp is this process's wall clock. A clock step backwards reorders `t`
   and not `seq`; order by `seq` within a run.
4. `prepare_instrument`'s own refusals carry no `data_as_of`: the trusted-
   prefix rule (R-TB-4) can drop the newest bars after the fetch, so the data's
   honest time is known only at the cell context's return.
5. The 423 SUMMARY_ONLY judgements carry only state, SPA p, g2 and the final
   verdict; their doors, KC ratios and everything else were never written and
   cannot be recovered without re-judging the holdout.
