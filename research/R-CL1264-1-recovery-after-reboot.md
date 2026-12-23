# R-CL1264-1 — does §28's recovery clause reach the boot and logon restart of the standing loops and of an armed order path? (F203 / CL-1264)

Session A6, worktree wt-A6, 2026-12-23. Dispatched from batch B-2026-12-22c (Hussain, "do"). CL-1264 is an F203
row (an ARCH-06 ratification he kept) and touches a venue-order path, so it is a KEPT kind: researched by the four
steps, READY on `tools/ask_readiness.py`, and NOT built provisionally (`adaptive_apex/governance/provisional_build.py`
`KEPT_CLUSTERS = ("F203-",)`). Engineering builds the mechanism once he rules.

**Four-step: step 1 of 4**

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
