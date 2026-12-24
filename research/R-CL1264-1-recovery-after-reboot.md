# R-CL1264-1 — does §28's recovery clause reach the boot and logon restart of the standing loops and of an armed order path? (F203 / CL-1264)

Session A6, worktree wt-A6, 2026-12-23. Dispatched from batch B-2026-12-22c (Hussain, "do"). CL-1264 is an F203
row (an ARCH-06 ratification he kept) and touches a venue-order path, so it is a KEPT kind: researched by the four
steps, READY on `tools/ask_readiness.py`, and NOT built provisionally (`adaptive_apex/governance/provisional_build.py`
`KEPT_CLUSTERS = ("F203-",)`). Engineering builds the mechanism once he rules.


## 1. The question

ARCH-06 §28 (vault `01-architecture/S28-infrastructure-and-deployment.md`):
*"RECOVERY operates at A0 and action level Observe irrespective of the stage from which recovery was entered."* and
*"Recovery returns to safe mode and never automatically restores any authority class or action level above A0.
[AMENDED v1.1]"*

The code: the scheduled task "AMOS Loop Manager" (triggers Boot, Logon, every 5 min) runs `scripts/daemon_manager.py`
`ensure`, which starts every registered loop not running. Nothing in it reads a boot or a RECOVERY state.
`adaptive_apex/runtime/restart_recovery.py` `RecoverySession` is the RECOVERY act (A0 until `regrant`), but it is
reached only by the scenario harness (`scenarios/apex_harness_m11.py` G1-2), never by a standing loop or the manager.

What carries authority across a reboot today:
- the probe's arm file `data/governance/probe_authorisation.json` (`runtime/money_path.py` `ARM_FILES`): present, the
  weekly probe sends a live GBP 10 round trip; a file on disk survives every reboot;
- a loop's registered argv (`bar_loop` would send with `--live`, the operator's act under addendum 1155);
- the stage and authority read from config by `governance/authority.py` `position_from_config` (paper loops at
  PAPER / A2).

The one choke point every live order passes first is `money_path.require_live_root` (called by `run_live_bot.py`,
`run_live_loop.py`, `scripts/crypto_probe_run.py`, `scripts/postonly_probe_*.py`).

**The ruling asked** (compiled ruling 30 of the breadth pass, B30; depth judge row 13): does the clause apply to
(i) the boot and logon restart of the standing PAPER loops, and (ii) an ARMED order path (the probe, a `--live` loop)?
R2 checked first: no disposition on the record (`grep` of `MILESTONE_LEDGER.md` for R-CL1264, B30, "ruling 30":
none). CL-792 (addendum 1517) closed the RECOVERY *modelling* question, not a runtime trigger.

Options:
- **O0.** It does not apply to a restart: the clause governs a recovered decision process (`RecoverySession`,
  `LiveBot.reconcile`), already built. Status quo.
- **O1.** It applies to EVERY loop: after a boot, every loop starts at A0 / Observe until a person re-grants.
- **O2.** It applies to authority that can act OUTSIDE the estate (a venue order): after a boot, every order path
  refuses at `require_live_root` until a person re-grants for that boot; paper, shadow and collection loops restart
  as today.
- **O3.** Disarm at boot: the manager removes the arm files on a boot.

## 2. Step 1 — each option broken alone on the stores

Measured 2026-12-23 on the live tree, read-only: `research/data/R-CL1264/measure_boot_restore.py` over
`research/data/R-CL1264/boots_2026-12-23.txt` (System log, Kernel-General event 12, all 27 boots it holds), output
`research/data/R-CL1264/boot_restore_2026-12-23.json`; crash restarts in
`research/data/R-CL1264/crash_restarts_2026-12-23.txt`. Windows are a priori: one hour after a boot (the manager's
5-minute trigger fits well inside it), boots within 15 minutes as one episode (update restarts land 2-3 boots in
minutes).

**What the stores show.**
- 27 boots in **16 episodes**, 2026-08-12 to 2026-12-17. In the last five weeks (11-18 to 12-23), 8 episodes, about
  1.6 a week, three of them overnight UTC (11-20 04:16Z, 12-09 23:37Z, 12-10 23:32Z).
- From 2026-11-18, when the outbox carries the record, **8 of 8** episodes: 7 to 9 loops self-healed, the first
  162 to 322 s after the boot, on the current release. No RECOVERY record exists in `data/daemon` or
  `data/governance`.
- The probe ran a cycle on **every** boot day it existed for (it runs one at every start); all 29 rows UNARMED or
  FAILED. The arm file is absent now. So nothing was ever sent at restored authority: the exposure is real but
  unrealised.
- Crash restarts, not boots: 22 of 86 self-heals (11-11 to 12-19) fall outside any boot hour; one is the probe
  (2026-12-14, down 198 s).
- `weekly_probe.cadence_decision` sends live only when no LIVE row is dated within 7 days. It stops a DOUBLE send
  on restart; it does not stop a send at restored authority once a week has passed.

**Each option alone.**
- **O0, broken.** An armed arm file survives a power cut, and the first cycle after the boot sends a live round trip
  at the authority the file gave before. That is "automatically restores" in §28's own words. The modelling closure
  (CL-792) does not cover it, because `RecoverySession` is unreached by any standing loop.
- **O1, broken.** At 1.6 boots a week, three of eight overnight, every paper, shadow and collection loop would
  observe only until a person re-grants. Every boot then costs paper evidence (the learning-loop conviction of
  addendum 1994) for the hours until he is at a terminal. It also re-opens a settled ruling: R-CL780-1 D1 (addendum
  1609 item 2) registered the regime loops under the manager *precisely* so a reboot restarts them (CL-123's
  measured 36-42 days of silence).
- **O2, survives with one cost.** It holds exactly the paths that can act outside the estate, at the one choke point
  they all pass. The cost is a person's re-grant after every boot, but only while something is armed. Today nothing
  is armed, so the cost is zero. Its open edge is the CRASH restart (one probe restart in 22 outside a boot). Keying
  the check on the order-capable PROCESS's start rather than the boot would cover crashes too. It would also demand
  a re-grant on every adopt, and an adopt is already a person's act through `adopt_authority`. Step 3 settles this.
- **O3, broken.** A session or the manager writing a HALT-class file (`weekly_probe.py`: *"this script never writes
  the arm file"*), and it loses who armed it and when. It does not reach a `--live` argv at all.

**Agreement:** O0 and O3 break on the record, and O1 breaks on the stores and on a settled ruling. O2 survives. Its
residual question is whether a crash restart, and not only a boot, counts as recovery.

## 3. Step 2 — graded sources, full text, at each break

Read in full on 2026-12-23 by a research leg. The two EUR-Lex texts came through the fetch tool's extractor, which
returned them in segments it states are verbatim. They were not viewed as pages, so quote them against the Official
Journal before citing them outside engineering.

| Grade | Source | At which break |
|---|---|---|
| A (binding statutory text) | Directive 2006/42/EC, Annex I, 1.2.3, 1.2.4.3, 1.2.6, read at https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32006L0042 | O0 and O1: restart conditioned on hazard, not on component |
| A (binding statutory text) | Commission Delegated Regulation (EU) 2017/589 (RTS 6), Art. 12(1), 14(2), 15(3), read at https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32017R0589 | O1 (arguing for resumption) and O2 (re-enable by a person) |
| A | Candea & Fox, *Crash-Only Software*, HotOS IX 2003, pp. 67-72, read at https://www.usenix.org/legacy/events/hotos03/tech/full_papers/candea/candea.pdf | **arguing the other way**: restart is the recovery path |
| A (same group as above, not an independent replication) | Candea, Kawamoto, Fujiki, Friedman, Fox, *Microreboot — A Technique for Cheap Recovery*, OSDI 2004, pp. 31-44, read at https://www.usenix.org/legacy/events/osdi04/tech/full_papers/candea/candea.pdf | O1 and O2: where automatic restart stops |
| B (FIA is a trade association representing clearing firms, exchanges, trading firms and technology vendors, p. 22; it measures nothing) | FIA, *Best Practices for Automated Trading Risk Controls and System Safeguards*, July 2024, read at https://fia.org/sites/default/files/2024-07/FIA_WP_AUTOMATED%20TRADING%20RISK%20CONTROLS_FINAL_0.pdf | O2: re-enable by an authorised person |

- **Directive 2006/42/EC, 1.2.3**: *"It must be possible to start machinery only by voluntary actuation of a
  control device provided for the purpose. The same requirement applies: when restarting the machinery after a
  stoppage, whatever the cause"*. And the carve-out: *"For machinery functioning in automatic mode, the starting of
  the machinery, restarting after a stoppage, or a change in operating conditions may be possible without
  intervention, provided this does not lead to a hazardous situation."* 1.2.6: *"The interruption, the
  re-establishment after an interruption or the fluctuation in whatever manner of the power supply to the machinery
  must not lead to dangerous situations ... the machinery must not start unexpectedly"*. Scope: physical machinery
  and physical harm. It transfers by analogy only. What transfers is its SHAPE: the rule is keyed on hazard, not on
  every component. That breaks O1's "every loop" and supports O2's split.
- **RTS 6, Art. 14(2)**, which argues for resuming: business continuity arrangements *"shall effectively deal with
  disruptive incidents and, where appropriate, ensure a timely resumption of the algorithmic trading."* **Art.
  15(3)**: *"After a pre-determined number of repeated executions, the trading system shall be automatically
  disabled until re-enabled by a designated staff member."* Scope: EU investment firms. Whether it binds us is a
  compliance question not assessed here. The leg found no general rule on restart after a crash or power loss;
  the "designated staff member" re-enable is the throttle's alone. So RTS 6 argues for *timely* resumption, and
  for a PERSON's re-enable once a safety trip has fired.
- **Candea & Fox 2003, arguing the other way**, s1: *"a crash-only system is defined by the equations stop=crash
  and start=recover."* s2: *"recovery code is exercised every time the system starts up, which should ultimately
  improve its reliability."* Its own limits, s5: *"In order for the restart/retry architecture to be highly
  available and correct, most requests it serves must be idempotent. This requirement might be inappropriate for
  some applications"*. s1: *"We restrict our attention to single installations that reside inside one data center
  and do not span administrative domains"*. This is the case FOR O0 and against O1: automatic restart is the right
  default for a component with no external side effect. A venue order is not idempotent and crosses an
  administrative domain, which the paper itself puts out of its scope.
- **Microreboot 2004**, s4: *"if none of these actions cure the failure symptoms, RM notifies a human
  administrator. In order to avoid endless cycles of rebooting, RM also notifies a human whenever it notices
  recurring failure patterns."* s7, on interaction with external resources: *"If a component circumvents JBoss and
  acquires an external resource that the application server is not aware of, then microrebooting it may leak the
  resource."* Scope: stateless components with state in a separate store. The paper restores SERVICE; it never
  hands back authority over an external act.
- **FIA 2024**, s3.2, p. 15: *"After a configurable number of repeated executions, the strategy should be disabled
  until an authorized person re-enables it."* s1.5, p. 8: *"the automated trader should not be able to override a
  kill switch invoked by the broker."* It says nothing on restart after a power loss. Grade B, so it shapes and
  does not decide.

**Not read, stated:** Regulation (EU) 2023/1230 (the machinery regulation replacing 2006/42/EC from 2027) and the
2012 and 2015 FIA papers. Nothing here leans on them.

**Agreement:** no source says to restore prior authority automatically after a restart. The sources that endorse
automatic restart (Candea & Fox; Microreboot; RTS 6 Art. 14(2)) condition it on no hazard, idempotency, or no
external side effect. Every source that requires a person (2006/42/EC 1.2.3; RTS 6 Art. 15(3); FIA s3.2) requires
one for the path that acts outside the system. Read together, they draw O2's line: restart what has no external
effect, and hold what does until a person re-grants. No source states that split in one sentence. It is the
reconciled reading.

## 4. Step 3 — refine, and the recommendation

Step 1 left O2 with one open edge, the crash restart. Step 2 draws O2's line: hold what acts outside, restart the
rest. Three refinements of O2, each broken:

- **O2a, enter RECOVERY on a BOOT only.** Broken at the edge step 1 measured. The manager's own self-heal of a dead
  order-capable loop (the probe, 2026-12-14, down 198 s) restores its authority with no person. That is a
  restart after a fault, which §28 calls recovery whatever the cause, and so does 2006/42/EC 1.2.3 (*"whatever the
  cause"*).
- **O2b, enter RECOVERY on every START of an order-capable process.** Over-reaches. An adopt restarts every loop,
  and an adopt is already a person's act on recorded authority (`governance/adopt_authority.py`). Recovery is
  entered by a fault, not by a deliberate change. It would demand a second act for one decision.
- **O2c, enter RECOVERY on a fault-caused restart.** A BOOT enters RECOVERY estate-wide. The manager's SELF-HEAL of
  a loop it found dead enters RECOVERY for that loop alone. An ADOPT's restart does not enter it. Survives. The
  manager already tells the three apart: a boot is the OS boot epoch, a self-heal is the `self_healed` path, and an
  adopt is `RESTART_RELEASE`.

**Recommendation, in two parts, matching the two the ruling asks:**

1. **(i) Standing paper, shadow and collection loops: §28's clause does NOT hold them at A0 after a boot or logon
   restart.** They restart as today (R-CL780-1 D1, addendum 1609, stands). A boot or self-heal is still RECORDED as
   a RECOVERY entry and exit, so the record shows each restart. Reason: they act on nothing outside the estate.
   Holding them is O1's cost (paper evidence lost about 1.6 times a week) with no hazard removed, and every
   source that endorses automatic restart endorses it for exactly this class. **This is a reading of the clause's
   scope.** Its words *"never automatically restores any authority class ... above A0"* cover PAPER's A2 if read
   literally. Whether he RULES the reading, or wants it written into §28 by a §51 amendment, is his.
2. **(ii) An ARMED order path, the probe or any `--live` loop or live bot: the clause DOES apply, built as O2c.**
   `money_path.require_live_root`, the one check every live send passes first, also refuses while RECOVERY is open
   for this boot, or for the calling loop after its self-heal. A person closes it with a re-grant, recorded with
   who and when (a `tools/` command, the arm file's pattern, never written by a session on its own). The arm file
   stays where it is. Nothing is deleted (O3's break), and a re-grant does not re-arm anything that was not armed.

**What the mechanism does that the check does not require.** CL-1264's check reads "the boot restart restores
authority". O2c also covers the crash self-heal the row never named. It records every restart, paper ones
included, as a RECOVERY entry, so the record shows each one. It holds the one choke point, so a future order path
is held without being enumerated.

**Pre-adoption break-test (addendum 411's seven), on O2c:**
- reused holdout, hindsight labels: none. The rates are counts from the stores, not fitted.
- small N per cell: 16 boot episodes and ONE probe crash restart. The crash edge rests on n = 1, so step 4
  simulates it over a range of rates and does not read the one figure as a rate.
- uncounted trials: four options and three refinements, all listed here.
- cost differences: none (no venue cost moves).
- a settled ruling it re-opens: O1 re-opens R-CL780-1 D1. O2c does not. CL-792 (addendum 1517) is extended to a
  runtime trigger, not reversed.
- an existing module it duplicates: `RecoverySession` is the A0 MODEL and stays so. O2c reuses
  `authority_after_recovery` for its ceiling and adds the trigger the module's docstring says is absent (*"nothing
  put the runtime into it"*). Nothing is rebuilt.

**Overturn:** revert the build commit. The arm file and the loops are untouched by it.

## 5. Step 4 — pre-registration

**Simulation leg:** scripts/mc_r_cl1264_1_recovery.py

Written and committed BEFORE its gate. The gate is committed alone after this section. It reads no store and no
clock, prints to stdout and writes nothing. It uses `random.Random(seed)` only.

**The world.** 26 weeks in hours. The probe is ARMED throughout, the case the ask is about. Events:
- **boots**: Poisson, rate LB per week in {0.8, 1.6, 3.2}. 0.84 is the 16-episode mean and 1.6 the last five
  weeks (step 1, derived from data). 3.2 is a stress chosen a priori.
- **probe crash self-heals**: Poisson, rate LC per week in {1/6, 1/2, 2}. 1/6 is the n = 1 measurement. The other
  two are a priori, because one event is not a rate.
- **adopts**: Poisson, 0.5 per week, derived from data (three releases r20261111, r20261118, r20261207 in six
  weeks).
- the probe tries a live send at each process start and at each weekly cycle. `cadence_decision` is honoured:
  no send within 7 days of the last live one.
- **a person's re-grant**, under policies that ask for one, arrives D hours after the RECOVERY entry, with D
  uniform in [1, 24]. A priori: his next sitting, with three of eight boots overnight.
- paper loops run all the time unless a policy holds them.

**Policies:** O0, O1, O2a, O2b, O2c exactly as section 4 defines them. O1 holds the probe AND the paper loops after
a boot or self-heal until re-grant.

**Metrics, per world:**
- **V**: live sends made by a process whose last start followed a FAULT (a boot or a self-heal), with no person's act
  since that fault for that process. A person's act is a re-grant, or an adopt, which is his recorded act.
- **P**: paper-loop hours held at A0.
- **G**: re-grants asked of a person.

**Cells:** 3 x 3 (LB x LC), 1000 worlds each, seed **1264** fixed and **20261224** fresh.

**Criteria. GREEN iff all hold, on both seeds:**
- **K0, plant RED.** Under O0, V > 0 in at least 95% of worlds in every cell. The metric must see the fault the row
  names.
- **K1.** Under O2c, V = 0 in every world of every cell.
- **K2.** Under O2c, P = 0 in every world.
- **K3.** In every cell, mean G under O2c is strictly below mean G under O2b (O2b double-asks adopts).
- **K4, the crash edge.** Under O2a, V > 0 in at least one world of the cell LC = 1/2, LB = 1.6. Boot-only misses a
  crash.
- **K5, green twin.** In a world with LB = LC = 0 (adopts only), V = 0 and G = 0 under O2c, and P = 0.

**Scenario coverage.** The sources cover the power interruption (boot), the crash restart (self-heal), the
deliberate start (adopt) and the repeated-execution trip (RTS 6 Art. 15(3); FIA s3.2). The last is NOT simulated.
It is the kill switch and throttle path, which exists and is untouched. Stated, not modelled.

One run per seed, no re-runs, no amendments. On any miss, O2c is not recommended as it stands.

## 6. Step 4 — results

The gate is `scripts/mc_r_cl1264_1_recovery.py` (03afcf00), committed alone after the pre-registration (48e0d3ee).
It was compiled, never run, before that commit. Run once, output kept verbatim in
`research/data/R-CL1264/gate_run.txt`: **GATE GREEN on both seeds** (1264 fixed, 20261224 fresh).

| criterion | result (both seeds) |
|---|---|
| K0, plant | True: under O0 an armed probe sends at fault-restored authority in 100% of worlds in every cell |
| K1 | True: O2c, V = 0 in every world |
| K2 | True: O2c holds no paper hour |
| K3 | True: mean re-grants O2c < O2b in every cell (e.g. 46.0 vs 58.9 at LB 1.6, LC 1/6) |
| K4 | True: O2a (boot only) sends at restored authority in 99.8% of worlds at LC 1/2, and 86% even at the measured LC 1/6 |
| K5 | True: the no-fault twin reads V = G = P = 0 under O2c |

**What the run says beyond the criteria, stated because it is his cost:**
- **O2c's price is the re-grant count while armed.** At the measured rates (LB 1.6, LC 1/6): about 46 re-grants
  in 26 weeks, roughly 1.8 a week. At the stress cell (3.2, 2) it is about 136. Nothing is armed today, so the
  price today is zero. Arming the probe would bring this burden with it.
- **O1 holds the paper loops about 540 hours in 26 weeks at the measured rates (about 12% of the time).** That is
  the evidence cost step 1 named, now measured in the model.
- **Limit, stated:** K1 and K2 hold by the policy's construction in the model (a fault always opens a hold, and
  only a re-grant closes it). They confirm the mechanism's logic, not its code. The build's own plants must show
  it on `require_live_root` itself.

Nothing was re-run or amended. **Recommendation stands as section 4, R-CL1264-1:** (i) paper, shadow and collection
loops restart as today, each restart recorded as a RECOVERY entry and exit, a scope reading of §28 or a §51
wording, his choice; (ii) an armed order path is held at `money_path.require_live_root` after a boot (estate-wide)
or its own self-heal (per loop) until a person re-grants, O2c. It waits for his word (F203, kept, and an order
path).

**Agreement:** the stores (an armed file survives a boot, and one crash self-heal of the probe), the sources (restart
what has no external effect, a person re-enables what acts outside) and the run ~~(O2c alone holds V = 0 with P = 0;~~ *(corrected 2026-12-24 by V1, verify record: O2b also holds V = 0 with
P = 0; what O2c alone does is that at fewer re-grants than O2b, K3)* O2c and O2b hold V = 0 with P = 0, O2c at fewer
re-grants; O2a misses the crash) agree. The one divergence is cost: the sources favour *timely* resumption (RTS 6 Art. 14(2)),
and O2c's re-grant burden of about 1.8 a week while armed is that tension, measured and left to him.
