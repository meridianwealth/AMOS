# R-F105 — the money path's root: which lock, which switch, and who may send (CL-369, CL-373, CL-374, CL-375)

Session adaptive-apex-oneclick-prod-8a, 2026-10-23. Cluster F105-MONEY-PATH-ROOT-ANCHOR, step 3a of the split
plan ruled in ledger addendum 859 (*"before any second data root"*). The gate is
`scripts/mc_f105_money_path_root.py`; the code is `adaptive_apex/runtime/money_path.py` and
`adaptive_apex/execution/market_data_only.py`; the tests are `tests/test_f105_money_path_root.py`.

## 0. The four rows, and what each turned out to be

| Row | Fault, as logged | What the research found |
|---|---|---|
| CL-369 | the account lock, kill switch and order journal resolve from the cwd, so a second data root splits them | confirmed by reading and reproduced in real processes (§4, H5/H6). Wider than logged: two more ORDER SENDERS take no lock at all, `scripts/crypto_probe_run.py --live` and `scripts/t2_live_run.py --live`, because F28's lock census only reads modules that build a `LiveBot` |
| CL-373 | paper shares the live switch and the live adapter's credentials and takes no lock | confirmed. The paper path calls three public endpoints only (`connect`, `get_latest_market_event`, `get_ohlc_bars`), so it needs no credential at all |
| CL-374 | the managed probe loop sends a live order once an arm file exists in `data/` | confirmed. The arm is read from `REPO/data` (not the cwd), so in a release it is the live file through the junction; in an ESTATE COPY it is the copy's. The sender (`crypto_probe_run.py --live`) had no identity check and no lock |
| CL-375 | a copy seeded from live inherits its control state, and the live `.env` through `live_root` | the control-state half confirmed: both copiers (`benchmark.make_estate_copy`, `fix_blast.make_before`) carry `data/` whole, arm files included. The `.env` half does not reach a hermetic copy: `release.export(link_to=copy)` writes the COPY as the stamp's `live_root` (READ, `release.py` export), and the estate copier never copies `.env` (`benchmark.NEVER_COPIED`, the `.env` prefix rule). It does reach a REAL release, by design (addendum 783). R4 (a) applied: the row's claim and the code's owner disagree only on which kind of release; the row was right about real releases and not about hermetic ones |

## 1. Sources, graded

| Grade | Source | What it says (quoted) | Used for |
|---|---|---|---|
| A | SEC, *In the Matter of Knight Capital Americas LLC*, Release No. 34-70694 (2013), a regulator's findings of fact | *"one of Knight's technicians did not copy the new code to one of the eight SMARS computer servers"*; *"orders sent with the repurposed flag to the eighth server triggered the defective Power Peg code still present on that server"* | the harm class: an order path armed by a FLAG, on the one copy that differed. Arming must be keyed to WHERE the code runs, not to state that can travel or persist |
| A | Python documentation, `os.path.abspath` (the language's normative reference; reproduced on this machine) | *"equivalent to calling normpath(join(os.getcwd(), path))"* | why a relative literal is a property of the shell that started the process |
| B | Kraken, *API keys* guide (the venue's own documentation; the venue sells trading) | *"public endpoints require no key"*; *"Use separate keys per purpose"*, with a read-only key for market data | paper needs no credential; the paper feed carries none |
| B | Filesystem Hierarchy Standard 2.3, `/var/lock` (a community standard; sells nothing) | *"Lock files for devices and other resources shared by multiple applications ... must now be stored in /var/lock"* | a resource shared across applications (the venue account) is locked from ONE system location, not from each application's data |
| B | systemd, `systemd.unit(5)` `ConditionPathExists=` (the project's own manual) — **the source arguing the other way** | *"If the specified absolute path name does not exist, the condition will fail"* | arming a service by a file's presence is standard practice, so a file arm is not itself the defect. Reconciled in §2: the practice uses an ABSOLUTE path in a SYSTEM location, which is exactly what this build adds; what it does not do is let the arm travel with application data |
| B | Microsoft, `LockFileEx` and POSIX `fcntl` (vendor and standard; already graded in `runtime/account_lock.py`) | the OS releases a lock when its holder dies | unchanged; the lock primitive is reused, only its folder moves |
| C | none leaned on | | |

## 2. Reconciliation — code, vault, research

* **The code** resolved every money-path singleton from the cwd (`account_lock.DEFAULT_DIR`, the runners'
  `"data/kill_switch.json"` and `"data/live_state.json"`, `order_event_log.DEFAULT_PATH`), and was correct only because
  a release's `data/` is a junction onto the working copy's. `live_root.py` already answers "where is the live tree",
  and says of itself *"It resolves no data path"*. The seam was there; nothing used it for the money path.
* **The vault** ruled the order (addendum 859): anchor the singletons to `live_root`, make order runners refuse a
  non-live root, separate paper's switch and lock, all before any second data root. Prod-18's break test recommended
  that a sandbox carry no switch at all, so it reads STOPPED.
* **The research** says the arm should be keyed to where the code runs (Knight), and that a shared resource's lock
  belongs in one system place (FHS). systemd argues file-arming is fine, and it is, provided the file is absolute and
  outside application data.
* **Where they disagreed, and why.** (1) *"refuse a non-live root"* needs a definition of the live root that a copy
  cannot carry. The stamp cannot be it: a hermetic release's stamp names the COPY, so a stamp-based check passes a
  copy. The vault's intent was unbuilt because the identity it presumes did not exist; the registry (§3) supplies it.
  (2) The break test's *"switch absent (reads STOPPED)"* in a sandbox assumed a copy could trade. With the identity gate
  a copy cannot send an order whatever its switch reads, and removing the switch would read RED on Q46 in every
  benchmark copy (`health/monitors.py`, *"kill_switch.json ABSENT"* returns RED), changing the benchmark's baseline.
  So the switch is kept and the ARM is removed — the premise of that recommendation was overtaken by the gate, not
  refuted. Recorded as R-F105-4.

## 3. The design, and the alternatives it beat

Four designs were run on the same simulated worlds (§5): **A** as built (cwd); **B** anchor only; **C** anchor plus a
self-naming marker in the tree's `.git`; **D** anchor plus a machine registry plus scrub (BUILT).

* `money_path.anchor_root()` = `live_root(root_of(this module))`: the working tree in the tree; the stamp's live
  tree in a release; the copy in a copy. Never the cwd.
* `money_path.paths(mode)`: live and paper share no switch, lock folder or state. Paper's locks are in
  `data/paper/locks` so the alert rule's live-lock probe (R-CL251-1, *"while a live order runner holds the account
  lock"*) never pages on a paper runner — found by the break test after the first GREEN, when paper's lock sat in the
  live folder.
* `money_path.require_live_root()`: an order is sent only by code anchored at the root named in
  `C:\ProgramData\AMOS\live_root.json`, outside every tree. Registering a second root REPLACES the first, so there is
  one order-capable root per machine by construction; a copy, a clone, a hermetic release and a tree restored after a
  disk loss are refused until registered. C (the marker) fails the case D exists for: an operator who marks a second
  clone gets two order-capable roots.
* `money_path.scrub_copy()`, called last by both estate copiers: arm files, root `.env*` and lock-holder records go;
  the switch stays.
* Every order sender calls the gate first and takes the account lock in the anchored folder:
  `run_live_loop.py`, `run_live_bot.py`, `crypto_probe_run.py --live` (newly locked) and `t2_live_run.py`'s order
  edge (newly locked). The validate-only probe is not gated: it places nothing.
* Paper (`run_paper_live_loop.py`) builds `build_market_data_adapter`: Kraken with NO key, wrapped so no order or
  account method exists on the object; its own switch scope `PAPER` (a missing file reads never fired); its own lock.

## 4. Measured on this tree (2026-10-23)

* Live state, read-only: no arm file (`data/governance/probe_authorisation.json` absent); the switch reads
  `{"enabled": true}`; the probe's last row (2026-10-20) is `UNARMED`, release `r20261017-556c49d`; one live lock file,
  no holder. No machine registry existed (`C:\ProgramData\AMOS` absent). `C:\ProgramData` lets Users create a folder
  (icacls: `BUILTIN\Users:(CI)(WD,AD,WEA,WA)`, `CREATOR OWNER` full).
* Readers of the singletons (grep, then read): the live and paper runners (relative literals), the alert rule, watcher
  and nightly monitor (each joins its own root — unchanged and correct), `crypto_probe_run.py` (REPO-relative,
  parsing the switch by hand against F73's rule — now `KillSwitch.check_settled`), `t2_live_run.py` (no lock).
* The sender census (`sender_census` in the gate) over every non-test module that builds a real venue adapter and
  submits an order or builds a bot: 4 modules, 0 gated and 0 with an anchored lock at `7a79b2c8`; 4 of 4 now.
* The running loops run from release `r20261017-556c49d`; this fold reaches them only at the next adoption.

## 5. Break test and simulation — `scripts/mc_f105_money_path_root.py`

Invariants fixed before the first run (H9 extended after it, dated in the gate). Seeds 20261023 and 7, 4,000 worlds
each, plus a fresh seed (1023). GREEN on every run.

| Invariant | Plant (must alarm) | Twin (must stay quiet) | Result |
|---|---|---|---|
| H1-H4 SIM | A: U1 7,993, U2 7,994, U3 3,848 of 8,000 worlds; B: U1 7,996, U3 3,855; C: U1 1,927, every one with a deliberately marked second root | D: U1 = U2 = U3 = 0, F1 = 0; 2,220 worlds refused the live root after a disk loss took the registry (fail-closed, counted apart) | as required |
| H5 lock | the old relative lock folder, two cwds: ACQUIRED, ACQUIRED | anchored: ACQUIRED, HELD | as required |
| H6 switch | relative path from a copy's cwd: the stop is unseen (enabled true) | anchored: the stop is seen | as required |
| H7 identity | estate copy, whole-tree copy, hermetic release, no root: REFUSED | the live tree and its release: ALLOWED, the journal under the live tree | as required |
| H8 scrub | a copy without the scrub carries the arm | the real copier: no arm, `.env` or holder; the switch kept | as required |
| H9 paper | the pre-fold paper loop builds the live adapter and reads live's switch, no lock | no order method, no key, its own switch and lock, invisible to the alert probe | as required |
| H10 census | pre-fold: 0 of 4 senders gated | now: 4 of 4 gated with an anchored lock | as required |

The checklist the build was held to: reused holdout, hindsight labels, small N per cell and uncounted trials do not
apply (nothing is selected or fitted); cost is untouched; no settled ruling is reopened (F73's GLOBAL reading is
unchanged, paper now reads its own scope; R-CL251-1's P0 is protected, not changed); no module is duplicated
(`live_root`, `account_lock` and the scoped `KillSwitch` are reused, and the F28 census is left as it is). The
scenario the research covered and the design adds: a whole-tree copy of a RELEASE folder carries a stamp naming the
live tree, so its code anchors there and reads the LIVE lock and switch, not the copied data — one lock, not two.

**Agreement:** the three legs agree on the mechanism — the regulator's finding (an armed path on the one differing
copy), our own measurement (cwd-relative singletons and two unlocked senders) and the simulation (only the registry
design has zero harms) all point at identity keyed to where the code runs. They disagree on one point the record
settles: the break test's *"switch absent"* for copies, overtaken by the gate (R-F105-4).

## 6. Rulings and provisionals (self-resolved, break-tested, IN FORCE, AWAITING PRESENTATION)

* **R-F105-1** — an order is sent only by code anchored at the machine's registered live root, held in
  `C:\ProgramData\AMOS\live_root.json`; registering a second root replaces the first. Alternative: an in-tree marker
  (design C), refused by H4. Break test: §5, H1/H4/H7.
* **R-F105-2** — this build session registered the working tree as the machine's live root, so the live tree keeps
  exactly the capability it had (nothing is armed and no live runner runs). Alternative: leave it unregistered, and
  every order runner refuses until Hussain registers it.
* **R-F105-3** — paper reads its own `PAPER` switch (missing reads never fired) and no longer the GLOBAL one.
  Alternative: paper stops on either. Recommended against: it keeps a live stop halting paper (half of CL-373's harm)
  and makes a sandbox paper run need a GLOBAL file. No money is at stake: paper holds no key and no order method.
* **R-F105-4** — a copy keeps its kill switch; the scrub removes arms, `.env` and holder records. Alternative: the
  break test's switch-absent, refused because it would read RED on Q46 in every benchmark copy and the copy cannot
  trade anyway.
* **R-F105-5** — the validate-only send is not gated (it places nothing; the weekly probe runs it in every root).

## 7. Limits, stated

* One machine. A second machine with the same key is F23's venue-side account sync, as before.
* A person can register a copy on purpose. Registering records who and when, and replacing refuses without a why.
* The registry lives on C:. A disk loss takes it with the tree, and the restored tree refuses until it is registered
  again (fail closed, by design). F104's backup does not copy `C:\ProgramData`.
* IBKR's paper feed would still hold a gateway session: the facade removes order methods from the paper path, not
  the session from the process. Paper runs on Kraken today.
* The census reads modules that build a venue adapter by the four builder names; an order sent through an adapter
  passed in from elsewhere is not seen (`runtime/execution_probe.py` takes an injected adapter and is not an entry
  point).
* The running release does not carry this fold until the next adoption, Hussain's act.
