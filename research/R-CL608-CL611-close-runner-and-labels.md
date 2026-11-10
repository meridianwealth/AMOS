# R-CL608..CL611 — the close runner's own code, the cause labels' accuracy, and the ruled re-run

F140-CLOSE-COST, re-handed to adaptive-apex-oneclick-prod-6c on 2026-11-10 (amos-assistant, on Hussain's word).
Rows CL-608, CL-609, CL-610 and CL-611, in that build order, because they share `tools/close_queue.py` and the cause
labels, and the re-run (CL-611) reads the labels the other two correct. Each section is written as its row lands.

## CL-608 — the runner picks up its own new code

### The gap, named before the build

The runner (`tools/close_queue.py run`) loaded its code once and kept it until it exited. It exits only when the
queue is empty, which with closes submitted through the day may be never. On 2026-11-10 Hussain had to kill it by
pid to put it on CL-599's code. A second gap sat beside it: the runner launched from whichever tree ran the command,
so its code was a session worktree's (mine, during F140), which can be stale, uncommitted, or removed under it.

### Sources, graded

| Source | Grade | What it says here |
|---|---|---|
| Python Language Reference and `importlib.reload` documentation | A (the language's own specification) | a reload rebinds the module's names but not references other modules or live objects already hold, so a running process cannot be put on new code in place: the old functions stay referenced. Rules out hot reload for the runner |
| Armstrong, *Making reliable distributed systems in the presence of software errors*, PhD thesis, KTH 2003 | A- (examined thesis; Erlang/OTP practice since) | **argues the other way:** code can be upgraded in a running system without stopping it. It holds only where the runtime keeps two versions of a module and processes move between them at a defined call; Python has no such mechanism, so the finding does not transfer, and its other half, that an upgrade must be prepared so in-flight work survives, is kept |
| Humble and Farley, *Continuous Delivery* (2010); Beyer et al., *Site Reliability Engineering* (2016), ch. 8 | B (practitioners' books; both authors sell consulting or a platform) | release from a revision in version control; never pick up unrelated uncommitted changes. Already the estate's rule for standing loops, in `adaptive_apex/governance/deploy_gate.py` |
| nginx documentation, "Upgrading Executable on the Fly" | B (vendor documentation) | make before break: the new master starts before the old one stops, and in-flight connections finish on the old. Shapes the hand-over: in-flight closes are separate processes and are settled by the successor |

### Reconciled

The code already owns this rule for standing loops (`deploy_gate.restart_decision`: RESTART only onto committed
code with a clean preflight, DEFER while anything watched is uncommitted, REFUSE a new preflight finding); the vault
rules it (CL-244, F22's third fold); the research agrees, with the one dissent (in-place upgrade) not available in
Python. So the build REUSES that module and adds nothing to the rule, and the runner becomes a client of it.

### The build

* The runner watches the source files it loaded, each as its bytes were when first seen loaded, so a module it
  imports lazily (`handoff_check` for the clean trees, `red_cause` for the causes) is watched from then on.
* When any differs on disk it asks `deploy_gate.restart_decision` and records the decision once per (action,
  fingerprint) in the deploy-decisions record under `close_queue_runner`, a name `HC.daemon_code` does not grade.
* RESTART (or NOT_JUDGED, the gate's own fail-open) hands over: the lock is released, the successor started, and the
  runner exits. Closes already running are separate processes; the successor settles them from the record by pid
  and start time, as it already does after a machine stop. DEFER and REFUSE keep the loaded code.
* The runner launches from the MAIN tree (`live_root`), so "its own new code" is the working line's, which every
  landing brings into the main tree (CL-598).

### Break test

| Hazard | Reading |
|---|---|
| a session's half-finished edit becomes the runner's code | refused by the gate's DEFER; tested |
| a committed syntax or unbound-name error | refused by the gate's preflight; tested (REFUSE) |
| a close is lost in the hand-over | closes are separate processes and the record holds pid and start time; tested: the close stays RUNNING on the record with the lock free for the successor |
| the successor fails to start | the lock is free and every command of the tool starts a runner, including an armed `wait`, which polls each minute |
| two runners | the lock decides; the successor is started after the lock is released |
| an existing module duplicated | none: the rule is `deploy_gate`'s, called, not copied |
| reused holdout, hindsight labels, small N, uncounted trials, cost | not applicable: no statistic is fitted or chosen |

**Self-resolved (provisional, IN FORCE, AWAITING PRESENTATION):** R-CL608-1, the runner launches from the main tree,
not from the calling session's tree. Basis: a priori, from the gap (a worktree can be stale or removed) and the
estate's own rule that loops run committed code; reverts by launching from `REPO` in `ensure_runner`.
