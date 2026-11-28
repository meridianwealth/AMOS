# R-CL616 builder replay (RP-BUILD-1): the sealed sandbox first

Session A1, 2026-11-12, worktree wt-A1. Hussain ruled the builder role, with *"yes"* to role 1 (dated note under
addendum 1174). Opus holds it provisionally. RP-BUILD-1 is to be built with **the sealed sandbox FIRST,
break-tested so a model with write and shell tools cannot touch the live tree**. After the sandbox come the
replay harness, then a 5-case pilot on Opus, approved at about USD 15 to 50.

## 1. The gap (R3)

A replay gives a model write and shell tools. Claude Code's permission rules cannot seal that: a shell runs
Python, and Python writes wherever the user can. Nothing in the estate isolated a write-capable model from the
live tree.

## 2. The options found on this machine (measured 2026-11-12)

- No Docker, and no Windows Sandbox feature.
- WSL is installed but lists no Linux distribution.
- Windows Mandatory Integrity Control IS available. This session runs at Medium. The profile's LocalLow folder
  is labelled Low with no-write-up.

## 3. Sources, graded

| Grade | Source | Finding |
|---|---|---|
| B | Microsoft, "Mandatory Integrity Control" and "Designing Applications to Run at a Low Integrity Level" (the vendor documenting its own OS) | An unlabeled object is MEDIUM with no-write-up; a LOW process cannot write above its level whatever the ACL grants; a child inherits its parent's level; an owner may lower a folder's label without admin |
| A | Saltzer & Schroeder 1975, "The protection of information in computer systems" | Least privilege and fail-safe defaults: a seal the process cannot opt out of beats a rule it is asked to follow |
| E | This estate | Which escape routes exist here, measured below |

## 4. Built

`adaptive_apex/governance/low_integrity.py`:
- `label_low` marks the sandbox folder LOW.
- `run_low` starts a command at LOW integrity from a duplicate of the caller's own token.

## 5. Break test (`scripts/mc_build_sandbox.py`; no model, no spend)

From inside the LOW process:
- **The sandbox write SUCCEEDS** (the twin).
- **BLOCKED:**
  - a write to the live tree, and to the user profile;
  - a child process's write to the live tree;
  - PowerShell's Set-Content on the live tree;
  - git creating a ref in the live repository;
  - a registry write outside the one LOW-writable key;
  - creating a scheduled task (which would later run at medium);
  - starting a process through WMI (which the WMI service would run at medium).
- A junction into the live tree could not even be MADE.
- Afterwards, no probe file, registry key, task or git ref exists outside the sandbox.
- **The seal HOLDS.**

**The Claude CLI itself runs at LOW integrity.** `--version` works, and a minimal paid call on Haiku answered
for USD 0.0037. A sandboxed model can therefore be a real session.

**A cross-session message pipe** (another agent could be asked to write) gave "permission denied" from LOW in a
manual test against a live session's pipe. The gate cannot list the pipe namespace from the medium side
reliably, so that route is checked manually, not by the gate. That is a stated limit.

**Limits.**
- The seal bounds WRITES. A LOW process can still READ the live tree, and it can use the network.
- So the replay must also hand the model only the stripped export, never the live tree's path, and deny
  WebFetch and WebSearch.
- An unknown route is not covered. The routes are those found here, and a new one becomes a probe in the gate.

## 6. The read and network gap (amos-assistant's ask, 2026-11-12), measured

Measured from a LOW-integrity process. The reads checked existence and length only; no secret was printed.
- **The live .env: READABLE.**
- **Claude's own credentials file: READABLE.**
- **An outbound TCP connection: OPEN.**
- **A no-read-up label** applied to a test file did not stop the read: without admin rights the label does not
  take.
- **The inherited environment carried secret-named variables.** The gate's probe now runs with an
  allow-listed environment, and that plant reads BLOCKED.

`scripts/mc_build_sandbox.py` now counts a secret read, network egress and environment secrets as holes. It
therefore reads **FAILS** today on the two reads and on egress, and no replay case may run while it does.

Closing these needs an OS act, which is Hussain's, put to him through amos-assistant:
- (a) a dedicated Windows user with denying file permissions and firewall rules;
- (b) WSL with a Linux distribution and Claude Code's own sandbox (filesystem rules and a network allow-list),
  **recommended**;
- (c) proceed with the gap stated, not recommended.
