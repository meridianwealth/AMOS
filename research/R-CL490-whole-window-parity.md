# R-CL490 — T0's parity verdict covers every recorded signal (CL-490, R-CL490-1)

*Session prod-c5, 2026-11-03. Cluster F16-PAPER-AND-FORWARD-EVIDENCE (F16#3), fault CL-490, RULED by Hussain as
R-CL490-1 (ledger addendum 1029, option b). Built as its own act AFTER CL-482 (F43, ledger addendum 1048), never in
the same commit. Module `adaptive_apex/testing/t0_parity.py`; gate `scripts/mc_cl490_whole_window.py`; tests
`tests/test_cl490_whole_window.py`.*

## §0 — Pre-registration (written 2026-11-03 by prod-c5, BEFORE the gate first ran)

**The ruling, item by item, and how each is met.**
- (i) the verdict T2's promotion gate reads covers every recorded signal; the 30-signal window retired by name, its
  basis struck, 1029 cited: `t0_parity.VERDICT_SCOPE = "every_recorded"`; `REVISION_WINDOW` kept ONLY as the
  revert (`VERDICT_SCOPE = "window"`), its R1 basis struck in place.
- (ii) adopted only after CL-482 has landed and its gate reads GREEN; the addendum names CL-482's landing commit.
- (iii) the false-alarm rate measured BEFORE adoption, pre-registered, against the F16 gate's 0.01 bar; above it
  returns as a finding, not adopted. Measured two ways, below (M1 live, M2 simulated).
- (iv) an old flip reads DEFECT_DATA_REVISION as any other, holding T2 promotion until the operator rebase; the F16
  shadow reading keeps recording beside it: no change to `holder_restatement`.
- (v) the plant is the planted old flip, read by the VERDICT (`run_parity`), not only the shadow: plant P1.

**The gap (R3).** `run_parity` compares `dates[-REVISION_WINDOW:]` — the last 30 BARS of the recomputed series —
against the recorded signals, so a flip on any older recorded date never reaches the verdict. **What the system
does today in its absence:** an old flip is filed once while it sits in the window and then ages out, the verdict
returning to PARITY_OK with the recorded history still contradicted (S-BG-7685's 2026-10-01 flip reads DEFECT today
and would age out in about a week). The F16 shadow reading records the rest and decides nothing.

**M1 — the live holders with CL-482 in (read-only).** On today's cache, through `forward_series.consumable`'s kept
bars, every recorded signal of every non-void holder leg recomputed: the false alarms the WIDER window adds are the
legs it alarms that the 30-bar window does not, whose flips are not a restatement. **Adoption requires that rate
<= 0.01.** Measured before this was written (scratch `cl490_live.py`, re-run at the build): 47 legs, 2 legs with any
flip (S-BG-7669 two, S-BG-7685 one), all three inside the old window; legs alarmed ONLY by the wider window: 0.
Cause of all three: UNDETERMINED (the vintage ledger starts 2026-10-16; the consumed record has never been written
live) — recorded, and it changes nothing: none is an alarm the wider window adds.

**M2 — simulated, the shipped verdict.** The F16 gate's worlds (`scripts/mc_f16_holder_restatement.py`
`make_world` / `view` / `truth`, reused, not copied), each driven through the shipped `t0_parity.run_parity` at
every fetch on CL-482's consumption (the trusted prefix: W6's status-quo consumption is replaced by W7's), arms
A0 = `VERDICT_SCOPE "window"`, A2 = `"every_recorded"`. An arm ALARMS in a world when any run files
DEFECT_DATA_REVISION. Truth is F16's (unrounded; a world is MATERIAL when its unrounded recorded signals flip or a
consumed return moves beyond twice the rounding bound).
- **J1 false alarms** — A2's alarm rate on IMMATERIAL worlds <= 0.01, every seed.
- **J2 the gap is real** — on MATERIAL worlds whose flip is older than the window at the last fetch, A0 misses in
  at least 0.95 and A2 misses in none; on all MATERIAL worlds A2's TPR >= A0's.
- **J3 the sequencing premise** — with the status quo's consumption (W6, CL-482 absent) A2's alarm rate on W6's
  immaterial worlds is REPORTED: the ruling's reason for sequencing is that it exceeds the bar there.
- **J4 determinism**, **J5 hermetic** (an audit hook: no write outside the temp root).
**Plants that MUST read RED:** P1 `VERDICT_SCOPE = "window"` on a planted world whose flip is older than 30 bars
(J2 — the ruling's item v); P2 a verdict that compares only signals recorded since the newest PARITY_OK row (J2);
P3 a verdict that never compares at all (J2).

**Found by the first (smoke) run, two defects of the GATE's world construction, not the verdict.** (1) The old-flip
worlds required only the restated bar itself to be older than the window, but a change at bar b also flips the
recorded signal of every later bar whose lookback includes b, and some of those sat inside the window: A0 "caught" 3
of 4 such worlds on seed 77. (2) The oracle recomputed on unrounded prices while the verdict reads the rounded prints,
so it could call a flip the prints never show: A2 "missed" 1. Both repaired in `make_old_flip` (every flipped date
older than the window at the first fetch that sees the change; the oracle on the same rounded prints, still never
reading `VERDICT_SCOPE` or `run_parity`). J2's criterion is unchanged.

**Predictions (before the run):** J1's rate equals the F16 gate's residual (about 0.005, prompt-dividend worlds at
2 decimals) or less; J3 well above 0.01 (a 0.4% provisional error flips a threshold rule in about a quarter of
worlds, measured in R-CL482); J2 holds.

## Route (R4, in order)

The claim, with its file and quote: **`adaptive_apex/testing/t0_parity.py` — `for d in dates[-REVISION_WINDOW:]` —
reads only the last 30 bars, on an R1 basis (*"vendor restatements land within days"*) the vendor's own
documentation contradicts.** This is a RULED row (R-CL490-1); the routing confirms what the ruling built on.

1. **Our own cached data** — station M1 below: two live legs carry flips today, all inside the old window.
2. **The docstring** — *"Each run recomputes the last K bars' signals"*: the window is stated, not hidden.
3. **Provenance and its scope** — the R1 basis is a priori and scoped to "a month of revisions"; clause (c): a
   declared basis bounds nothing about where a restatement lands.
4. **Who consumes it** — T2's promotion gate reads the parity streak (`testing/promotion_judge.py`
   `t2_promotion_gate(parity_streak_unbroken=...)`).
5. **The store** — `data/tester/t0_parity.jsonl`: S-BG-7685's 2026-10-01 flip reads DEFECT today and, under the old
   window, would age out within days.
6. **The ledger** — addendum 1029 rules option (b) with five conditions; 1048 lands CL-482, the precondition.
7. **External research** — below.

## Research, graded

| Grade | Source | What it says | What it does here |
|---|---|---|---|
| A | Ljungqvist, Malloy & Marston 2009, *J. Finance* 64(4), "Rewriting History" — quoted from `research/R-F29-restated-caches.md`, not re-read here | historical data changes *"are nonrandom ... and affect trading signal classifications and back-tests"* | restatements reach old signals, not only recent ones: the case against a short window |
| A | Stark & Croushore 2002 / Croushore & Stark 2001 (via F16's note) | evaluation on the latest vintage alone is *"deceptively"* flattering | a record of what was decided must be checked against what is known now, over its whole span |
| B | EODHD, the vendor (selling the feed; via F16's note) | *"Every new dividend re-scales the whole history behind it"* | the R1 basis of the window is refuted by the vendor itself |
| B — ARGUES THE OTHER WAY | the same vendor's *"partial bar that is still being written"*, and F16's measurement that CHFZAR's 2026-10-01 bar was first marked 2.02% off its final value | a flip can be the estate's own consumption of a forming bar, not a restatement | the case for NOT widening: a whole-history verdict holds every such artefact forever. It is why the ruling sequenced this behind CL-482 (J3 measures it), and why the two legacy DEFECT legs are named below |

**The source that argues the other way, and what it changed.** A wider verdict turns every forming-bar artefact the
status quo recorded into a permanent DEFECT until a rebase. That is real, and it is measured: J3 (the status quo's
consumption) against J1 (CL-482's). The ruling accepted the consequence for the records already written (item iv,
naming S-BG-7685); the build adds nothing new to it, because with CL-482 in no new signal is recorded on a forming bar.

## Reconciliation — code, vault, research

- **Code**: the verdict compared 30 bars; F16's shadow reading compares every recorded signal and decides nothing.
- **Vault**: R-CL490-1 rules every recorded signal, after CL-482, measured first.
- **Research**: restatements are systematic and whole-history (A, B); a forming bar can masquerade as one (B).
- **Where they disagree, and why**: the code's window rests on an **assumption the vendor's documentation
  overturns**; the apparent conflict with the forming-bar evidence is a **sequencing** question the ruling already
  answered, and CL-482's landing removes its cause for every signal recorded from now on.

**Agreement:** the three legs agree that the verdict must see an old restatement and must not mistake a forming bar
for one; CL-482 (landed 2abd1139) and this build together give both, and M1 and M2 are the legs that measured it.

## Measurement — M1, the live holders with CL-482 in (2026-11-03, HEAD 7a619855)

The SHIPPED `run_parity`, on every non-void holder leg's CL-482 kept bars, against a TEMP COPY of the live parity and
frozen records, under each scope: **47 legs; alarmed by the wider scope only: 0 — a rate of 0.0, against the 0.01
bar.** Two legs read DEFECT under both scopes on the same dates — S-BG-7669 (CHFSGD, 2026-10-12 and 2026-10-13) and
S-BG-7685 (CHFZAR, 2026-10-01). Their cause is UNDETERMINED from the records (the vintage ledger begins
2026-10-16/17 and the consumed record has never been written live), and F16's replay found CHFZAR's 2026-10-01 bar
first marked 2.02% off its final value, which is the forming-bar signature. Under the old window both would age out
within days and read PARITY_OK on a contradicted record; under this build they hold T2 promotion until the operator
rebase (`scripts/t0_rebase.py`), exactly as R-CL490-1 item (iv) and addendum 1029's measured consequence state.

## Simulation M2 — the pre-registered gate: RED on J1, so NOT ADOPTED (R-CL490-1 item iii)

`scripts/mc_cl490_whole_window.py`, §0 as fixed (two world-construction defects repaired before the full run, above).
200 immaterial-domain draws a seed, 40 old-flip worlds a seed. Record `artifacts/mc_cl490_whole_window_2026-11-03.json`.

| seed | A2 (every recorded) FPR, immaterial | A0 (window) FPR | old-flip worlds: A0 misses / A2 misses | J1 | J2 |
|---|---|---|---|---|---|
| 5 | **0.015 (3 of 200)** | 0.010 (2) | 40 of 40 / 0 | **FAIL** | hold |
| 77 | 0.005 (1) | 0.005 (1) | 40 of 40 / 0 | hold | hold |
| fresh 20261103 | 0.005 (1) | 0.005 (1) | 40 of 40 / 0 | hold | hold |

P1-P3 RED; J4 deterministic; J5 hermetic. **Verdict RED on J1, seed 5.** J3 came back UNMEASURED: F16's truth classes
every status-quo W6 world MATERIAL, so the sequencing premise had no immaterial W6 world to count — a defect of J3's
construction, recorded, not repaired here.

**Predictions, against the run.** J1 "equals the F16 residual (about 0.005) or less": **FAILED** on seed 5 (0.015).
J2 held. J3 "well above 0.01": UNMEASURED (above).

**What the false alarms are (diagnosed after the run, seed 5, `cl490_fp.py`):** all three are W2 prompt-dividend
worlds printed at 2 decimals whose one tick is 51, 88 and 9.5 bp of price — F16's documented residual: re-rounding
after the re-scale moves a threshold, so the RECORDED signal genuinely differs on today's printed bytes while the
unrounded truth calls the world immaterial. Two of the three alarm under the retired window too; the wider scope adds
one. **The live estate's coarsest print is 1.88 bp of price** (ABBN.SW at 2 decimals; every live holder leg read,
2026-11-03) — five to fifty times finer than any false-alarm world.

**Disposition, by the ruling's own words:** *"a rate above the F16 gate's 0.01 bar returns here as a finding rather
than being adopted."* `VERDICT_SCOPE` ships at `"window"`; the mechanism, its tests and this gate land dormant; the
finding goes to Hussain through amos-assistant with the recommendation below.

## §Finding — confirmation of the recommendation, pre-registered BEFORE it ran (2026-11-03, prod-c5)

**The recommendation to be confirmed:** adopt option (b) with its domain DECLARED — the verdict's false-alarm bar holds
for prints no coarser than **5 bp of price** (chosen a priori: about 2.7x the live estate's coarsest, 1.88 bp, so the
estate sits well inside it; not tuned to the failing worlds, which sit at 9.5 bp and above).
**Confirmation rule (fixed now):** on three FRESH seeds never run before (2026110302, 2026110303, 2026110304),
`--max-tick-bp 5`: J1 (A2 FPR <= 0.01 on in-domain immaterial worlds) and J2 must hold on every seed, and the plants
must stay RED. If any fails, the recommendation is withdrawn and the finding goes up without one.

**Confirmation result (ran after the rule above was written): GREEN.** Fresh seeds 2026110302, 2026110303, 2026110304,
`--max-tick-bp 5`, record `artifacts/mc_cl490_whole_window_confirm_2026-11-03.json`: A2's false-alarm rate on
in-domain immaterial worlds **0.0 on every seed (0 of 154, 0 of 171, 0 of 164)**; old-flip worlds 40 of 40 missed by
the window and 0 of 40 by A2 on every seed; P1-P3 RED; hermetic. Worlds coarser than 5 bp (73, 47 and 56) were counted
out of domain and not driven.

**The recommendation, for Hussain (untouched until he rules):** adopt R-CL490-1 option (b) with its domain declared —
the false-alarm bar is met for prints no coarser than 5 bp of price, the live estate's coarsest is 1.88 bp, and every
measured false alarm lies at 9.5 bp or coarser. The adoption is the one word `VERDICT_SCOPE = "every_recorded"` and a
test of the declared domain on the live legs (a leg coarser than 5 bp named). Its measured consequence is unchanged
from 1029's: S-BG-7669 and S-BG-7685 hold T2 promotion until the operator rebase. Alternatives: (2) keep the window
and let F16's shadow reading record the deeper flips (today's behaviour); (3) adopt with no declared domain and accept
a false-alarm rate measured at up to 0.015 on coarse prints the estate does not hold.

## Break-test before recommending

| check | result |
|---|---|
| reused holdout | none: no held-out performance is read; the verdict re-reads recorded signals only |
| hindsight labels | the 5 bp domain was chosen AFTER the failure, so it is confirmed only on three FRESH seeds under a rule written first; the fixed seeds are not re-used for it |
| small N per cell | 200 immaterial draws a seed (the gate), 489 in-domain over three seeds (the confirmation); 0 events in 489 bounds the rate at about 0.6% one-sided at 95% (rule of three), inside the 1% bar |
| uncounted trials | one design, one failed pre-registered run, one confirmation: all three recorded |
| cost differences | none |
| a settled ruling it re-opens | none: R-CL490-1 is applied as ruled — item (iii)'s "returns here as a finding" is followed, not argued with |
| an existing module it duplicates | none: the verdict is `run_parity`'s own; F16's `recorded_flips` stays the shadow reading |

## Limits, stated

- J3 (the sequencing premise) is UNMEASURED: F16's truth classes every status-quo W6 world MATERIAL — LIMIT — a defect of J3's construction, recorded
- the two live DEFECT legs' cause is UNDETERMINED from the records — LIMIT — the vintage ledger starts 2026-10-16 and the consumed record has never been written live (CL-482 reaches the loops only with a release)
- the declared-domain recommendation is post-hoc and confirmed on fresh seeds only — LIMIT — it is Hussain's to accept

## Adopted — R-CL490-2 (RULED by Hussain, "yes", ledger addendum 1052, option 1; built under addendum 1053)

`VERDICT_SCOPE = "every_recorded"`. `VERDICT_DOMAIN_MAX_TICK_BP = 5.0` declared beside it with 1052 as its basis;
`verdict_domain` reads the print's tick (the restatement reader's own `series_decimals`) against the lowest close of
the trailing `DOMAIN_WINDOW` (250, a priori) and every parity row and return carries `domain`; the T0 runner prints a
leg OUTSIDE the domain by name. On the 47 live legs today every one is in domain (coarsest ABBN.SW, 1.876 bp).
S-BG-7669 and S-BG-7685 read DEFECT_DATA_REVISION and hold T2 promotion until the operator rebase (item iii, as 1029
directs). `REVISION_WINDOW` stays 30, in force as the revert's (item iv).
