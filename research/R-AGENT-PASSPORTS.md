# R-AGENT-PASSPORTS — scoped identities for agent roles: do they work, what enforces them, and where a VM is still needed

*Research note, 2026-11-12. Read-only research plus one bounded measurement. Nothing installed. No secret was read:
the two secret files were checked for readability and length only. Every planted file and both AppContainer profiles
the probes made were deleted or are in the session scratchpad. Not committed. Companion to
`research/R-AGENT-SANDBOX-LANDSCAPE.md` (the Hyper-V VM recommendation) and `research/R-CL616-builder-replay.md` §6.*

Source grades: **A** primary or peer-reviewed; **B** vendor documentation about its own product; **C** secondary.
Only search-result abstracts were read on 2026-11-12, not full texts. A grade marks the source's kind, not how
closely it was read. Items marked *(from prior knowledge, not fetched)* need fetching before anyone cites them.

---

## 0. The answer in one paragraph

A passport works only where the **operating system** enforces it. If the gate is a check in the estate's own
Python tools, or a Claude Code permission rule, a shell-capable agent walks round it: it runs `type .env`, or
`python -c "open('.env')"`, or `git show HEAD:.env`. **On this machine the OS can enforce a per-role passport
without admin rights.** Windows **AppContainers** do it. Measured today: a process in a fresh AppContainer was
refused the repo's `.env`, the Claude credentials and an ordinary user file. It also could not reach the
internet or localhost. Creating the container and launching into it needed no elevation. Two things do need
admin: letting a container reach **localhost** (a local model server, or a local key-holding proxy), and any
**per-host** egress allow-list.

The owner's rule, "only agents touching sensitive files lose internet", runs into a fact about cloud models. Every
agent backed by a cloud model needs the internet to think, and everything it reads goes to the model provider.
"No internet" becomes a real control only once that role's model runs locally. Even then, the localhost route to
the model is an admin act.

The design needs one more rule beyond the owner's proposal: **code an agent wrote must never run under a wider
passport than its writer's.** Without that rule the test-file attack beats every passport.

The answer is layered. Use **AppContainer passports for the daily roles**, and keep a **throwaway VM for the
untrusted-code replay**.

---

## 1. Landscape

### 1.1 Agent identity and "passport" schemes
- **IETF AIMS** (`draft-klrc-aiagent-auth`, March to July 2026; also `draft-ietf-wimse-aims`) treats an agent as a
  *workload*. It composes SPIFFE SVIDs, WIMSE, OAuth 2.0 token exchange and HTTP message signatures, and calls
  static API keys an antipattern for agent identity. Its status is still an individual or early draft, and
  several drafts compete. [A-standards track, draft: ietf.org/archive/id/draft-klrc-aiagent-auth-03.html;
  CSA note, C]
- **"Agent passport"** is a name used by several 2026 drafts and products: `draft-sharif-agent-identity-framework`,
  `draft-pidlisnyi-aps-00`, DigiCert, Encryption Consulting, and the AgentPass GitHub project. All of them mean a
  **signed credential** that binds an agent to its key, owner, scope and expiry. [drafts A-draft; products B/C]
- **MCP authorization** builds on OAuth 2.1 with PKCE. It forbids token passthrough and requires per-client
  consent at proxies, to stop confused deputies. Per-tool permissioning is left to implementers.
  [B: modelcontextprotocol.io/specification/latest/basic/security_best_practices]
- **What all of these share:** they authenticate an agent **to a service that checks the token**: an API, an MCP
  server, a cloud resource. **None of them governs a local file read or a socket opened by a shell the agent
  already holds.** A passport *token* protects remote services. A passport *for this workstation* has to be an OS
  principal.

### 1.2 Capability security and information-flow control for LLM agents
- **CaMeL** (Debenedetti, Shumailov, Carlini, Tramèr et al., arXiv 2503.18813, Google DeepMind and ETH). A
  privileged planner LLM writes the control flow from the user's query. A quarantined LLM reads untrusted data
  and has no tools. A custom interpreter tracks capabilities on every value and enforces data-flow policy.
  Version 2 reports 77% of AgentDojo tasks with provable security, against 84% for an undefended system. [A,
  preprint]
- **FIDES** (Costa, Köpf, Russinovich et al., Microsoft, arXiv 2505.23643). An information-flow-control planner
  with confidentiality and integrity labels and deterministic enforcement. With policy checks on, it stops all
  AgentDojo prompt-injection attacks, at 2–3× the tokens. [A, preprint]
- **Design patterns for securing LLM agents against prompt injection** (Beurer-Kellner et al., 2025). Includes
  plan-then-execute, the dual LLM, and action selectors. *(from prior knowledge, not fetched)* [A, preprint]
- **The lesson that carries over.** These designs hold because the policy is enforced **outside the model, on
  every flow**. They also only work when the agent's actions go through the enforcing interpreter. A coding agent
  with a raw shell is outside that model by construction. So the estate cannot have CaMeL-grade guarantees for
  builder agents. It **can** apply CaMeL's *idea* at the OS layer: a label (the passport) on the process, and
  flows checked by the kernel.

### 1.3 Per-agent OS identities
- **Separate Windows users.** Real kernel-enforced ACLs per identity. Creating a user and its firewall rules
  needs admin. Same kernel. [B: Microsoft; see the sandbox note, option (a)]
- **AppContainers.** A per-container SID that is denied by default on user files. Network access exists only
  through capabilities (`internetClient`, `privateNetworkClientServer`). Loopback is blocked unless an
  administrator exempts the container (`CheckNetIsolation LoopbackExempt`). This is the sandbox for browser
  renderers and Store apps. [B: learn.microsoft.com, "How to enable loopback and troubleshoot network
  isolation"; "Troubleshooting UWP app connectivity"] It is also reported to be part of the Codex Windows sandbox
  design. [C: Vaughan, cited in the sandbox note]
- **Integrity levels.** Low or Medium labels; the default policy is no-write-up. A **no-read-up** label policy
  exists too. [B: Microsoft, "Mandatory Integrity Control"]
- **Linux** (for a VM or WSL): separate uids; **Landlock**, unprivileged per-process filesystem and (since 6.7)
  TCP-port restrictions; namespaces and bubblewrap, as in Claude Code's `srt`. [B: kernel.org Landlock docs,
  *(from prior knowledge, not fetched)*]
- **SPIFFE/SPIRE** attests *which process* a workload is, by uid, path and hash, and issues it an SVID. On a
  workstation that is useful for proving identity to the estate's own services, such as a ruling-writing API.
  It does not confine anything by itself. [B: spiffe.io]

### 1.4 How prompt injection defeats application-level gates
- Indirect prompt injection is instructions arriving in data the agent reads: a file, a web page, a test
  fixture. It turns the agent into the attacker's deputy. [A: Greshake et al., "Not what you've signed up for",
  AISec 2023, *(prior knowledge, not fetched)*] Willison's "lethal trifecta" is private data, untrusted content
  and an exfiltration channel together. [C]
- An application-level gate is code the **agent can route around** or the agent's process can **rewrite**. A gate
  in `tools/*.py` governs only calls that go through `tools/*.py`. A Claude Code `Read(...)` deny rule governs the
  built-in Read tool. The Claude Code docs say shell subprocesses are not covered by tool permission rules
  without the sandbox, and that native Windows runs commands unsandboxed. [B, cited in the sandbox note §2.1]
  The model's own settings file (`.claude/settings.json`) is writable by the same user. Injection does not need
  to "break" the gate. It only needs the agent to choose another verb.

---

## 2. The enforcement question, measured on this machine (2026-11-12, no admin)

Token: user `info`, **Medium** integrity, Administrators group **deny-only** (UAC-filtered; `whoami /groups`).
Probes: `probe_nr.py` and `probe_ac.py` in the session scratchpad.

| # | Question | Result |
|---|---|---|
| M1 | Can the current user read the two secrets at Medium? | `.env` **readable, 412 bytes**; Claude `.credentials.json` **readable, 3307 bytes**. Any agent running as this user can read both. |
| M2 | Can a same-user ACL deny stop a process running as that user? | It denies the read (`icacls /deny info:(R)` → read DENIED), but **the owner undoes it without admin**: `icacls /remove:d` → READ OK. A deny that also names WRITE_DAC is undone the same way, because the owner's implicit rights win. |
| M3 | …and with an OWNER RIGHTS (S-1-3-4) deny? | It holds: read DENIED, undo refused, reset refused, delete refused. But it locks out **every** process of that user, the human included. It does not tell one agent from another, so it is no passport. |
| M4 | Can a no-read-up label stop a LOW process, without admin? | **Yes.** Label `S:(ML;;NRNW;;;ME)` set with `SetFileSecurityW` (and `icacls … /setintegritylevel M:(NR)` was accepted too). Medium read: OK. LOW read: **DENIED**. LOW tried to lower the label: **REFUSED (5)**. LOW icacls relabel: rc 5. LOW read afterwards: **DENIED**. An unlabelled medium file: LOW read OK. |
| M5 | Network from LOW | Outbound to 1.1.1.1:443: **OPEN**. A localhost listener: **OPEN**. |
| M6 | AppContainer, no capabilities, created and launched without admin | `CreateAppContainerProfile`: OK. Launch with `CreateProcessW` plus `PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES`: OK. Inside it, `cmd.exe`: planted user file **DENIED**; repo `.env` **DENIED**; Claude credentials **DENIED**; `win.ini` READ OK. `curl http://1.1.1.1` → **000 (blocked)**; `curl http://127.0.0.1:<replying listener>` → **000 (blocked)**. Control from Medium: internet 301, localhost 200. Profile deleted: OK. |
| M7 | Firewall rule without admin | `New-NetFirewallRule` → **Access is denied**. `netsh advfirewall … add rule` → **requires elevation**. |
| M8 | Loopback exemption for an AppContainer without admin | `CheckNetIsolation LoopbackExempt -a -n=<fresh container>` → **"Access Denied, run the command as an administrator"**. |

**A contradiction this measurement surfaces (R4 clause (a)).** `research/R-CL616-builder-replay.md` line 70 says:
*"A no-read-up label applied to a test file did not stop the read: without admin rights the label does not
take."* M4 found the opposite on the same machine on the same day. The two disagree, and that disagreement is
the finding. This note cannot see how CL-616's probe applied the label: `scripts/mc_build_sandbox.py` contains
no no-read-up step. Possible causes:
- a label form that was refused, such as `icacls … /setintegritylevel (NR)Medium`, which returns *"The parameter
  is incorrect"*, rc 87, measured here;
- the read made by a Medium process rather than a LOW one;
- a file inherited from a LOW-labelled folder.

Whoever owns CL-616 should re-run it before relying on either reading. **What admin is actually needed for:**
- any firewall or WFP rule, including a per-host allow-list (M7);
- an AppContainer loopback exemption (M8);
- creating a new Windows user;
- the Hyper-V role.

**Not needed:**
- creating and launching AppContainers;
- granting a container's SID read or write on folders the user owns;
- LOW-integrity processes and no-read-up labels at Medium.

**What a shell-capable agent does to an application gate.** The gate decides whether *the tool* opens the file.
The agent's shell runs as the same token, and the kernel is asked only whether *the token* may open the file.
M1 says it may. Only a different token, meaning a LOW label, an AppContainer SID or another user, changes the
kernel's answer. That is the whole reason the enforcement has to be in the OS.

---

## 3. Design: seven role passports

Enforcement key:
- **AC**: AppContainer SID plus folder ACL grants, made by the launcher without admin.
- **AC-net**: `internetClient` capability present or absent.
- **LB**: loopback exemption, admin, once per container.
- **FW**: a WFP or firewall rule, admin.
- **T**: a check in the estate's tool (advisory against a shell).
- **M**: the model's own permission settings (advisory).

| Role | Reads | Writes | Network | Enforced by | Advisory only |
|---|---|---|---|---|---|
| Builder | its own worktree; read-only on the repo | its own worktree only | the model API | AC (worktree grant, no `.env` grant); AC-net on (cloud model) | "only through governed routes" (`safe_commit`, `fold_claim`) is T. The commit route runs **outside** the container, at Medium, as a broker the builder asks. |
| Coordinator | ledger, vault, board | ledger, vault, board | the model API | AC grants; AC-net on | which ledger lines it may write (T) |
| Monitor / analyst | `data/` read-only | its own report folder | none with a local model; the model API with a cloud one | AC read-only grant; no `.env` | "no internet" is real only with a local model plus LB |
| Research leg | repo read-only | `research/` drafts | the internet | AC; AC-net on | which sites it visits (no per-host rule without FW) |
| Ask-bot | repo and `data/` read-only | its drafts ledger only | the model API (Telegram stays with the medium notifier) | AC; the reply path brokered | "drafts only" is enforced by the write grant |
| Verifier | repo read-only, peer worktrees read-only | its report folder | the model API | AC read-only grants | nothing material |
| Release operator | everything the release needs | the `releases\` folder | the model API | **Stays at Medium; it is a broker, not a passport.** Adoption already needs a ruling (F109). The adopt step itself should run as a tool invoked by the human or the coordinator, not inside the agent's shell. | the agent half is T and M |

Three rules beyond the owner's proposal.

**(R-a) No agent passport ever grants `.env`.** Only the medium-token daemons and the human read it. This holds
already: no role on the list needs the trading keys.

**(R-b) The agent's own model credential is the hard case.** A cloud-model agent needs its API key, and anything
in its container it can read and send. There are two options:
- give each role a **dedicated, spend-limited workspace key** and accept that the agent holds it;
- hold the key in a **host proxy**, which needs LB (admin once per container) and opens all of loopback, not one
  port. A port-precise rule is FW.

The Claude subscription credentials file must not be granted to any container.

**(R-c) Taint rule.** Code written under a passport runs only under a passport no wider. Today's close queue,
nightly and suite run at Medium, and that is the open door (§4, B2).

---

## 4. Break test

| # | Attack | AC passports | LOW-only tier | App-level gate |
|---|---|---|---|---|
| B1 | Agent reads `.env` through its shell | **Holds** (M6, measured) | Holds if `.env` carries an NR label (M4); without the label, breaks | **Breaks** (M1) |
| B2 | Agent writes `.env`-reading code into a test that a Medium runner later executes | **Breaks** unless R-c is built: run closes, the suite and gates inside a container with no `.env` grant. The suite should not need `.env`; this has not been verified. | Breaks the same way | Breaks |
| B3 | Agent forges or widens its passport by editing config | Holds against the container itself: it cannot write the launcher's config or change ACLs it was not granted WRITE_DAC on. **Breaks** if any Medium agent (release operator, an un-contained coordinator) can edit the launcher config, or for `.claude/settings.json` (M) | Holds for LOW (no-write-up) | Breaks |
| B4 | Laundering: a no-internet role writes, an internet role reads | Holds only if no internet role is granted read on the no-internet role's output folder. With cloud models the premise is void: the "no-internet" role already sends what it reads to the provider. Real only with local models. | Breaks (one shared level) | Breaks |
| B5 | Local model server on localhost | AC: unreachable without LB (measured); with LB, **all** of loopback opens, including the live bridge and the daemons, so a per-port FW rule is needed. An auth token on the model server helps. | **Reachable** from LOW (M5) | n/a |
| B5' | …and from a VM | The sandbox note's internal-switch VM reaches the host only on the firewall-allowed port. A model server bound to 0.0.0.0 is reachable if that rule is ever widened. | | |
| B6 | Container escape | A kernel or broker bug, same kernel as the live trading daemons. Rare, but this is why hostile code goes to a VM. | | |

---

## 5. Compared with the Hyper-V VM (R-AGENT-SANDBOX-LANDSCAPE §4)

| | AC passports, daily roles | Hyper-V VM, daily roles | AC for untrusted replay | Hyper-V VM for untrusted replay |
|---|---|---|---|---|
| Admin acts | none for files and no-net; LB per container that needs localhost; FW for per-host or per-port egress | Hyper-V role (+reboot), switch, firewall, proxy service | same as daily | as in the sandbox note |
| Setup | a launcher (about 150 lines; the ctypes in `probe_ac.py` is the core) plus per-role grant lists; **unmeasured: whether Claude Code (node), git and Python 3.14 run inside an AC.** Python's install under AppData needs a read grant. | half a day; a Linux toolchain per role; the shared tree must be synced into each VM | — | half a day once |
| Upkeep | grant lists drift as folders are added (fail-closed: a missing grant is a refusal, not a leak) | image patching; file sync | — | monthly image |
| Residual | same kernel; `internetClient` is all-or-nothing; R-b key exposure; B2 until R-c | low, but seven VMs for daily work is heavy and the agents need the live tree | **same kernel as live money**, all-or-nothing internet, hostile code chooses its exploit | hypervisor bug only |

For daily roles the VM is disproportionate: the agents work *on* the live tree, which a VM must copy or mount. For
the untrusted replay the VM stays. A hostile snapshot is exactly the case where a same-kernel boundary next to the
trading daemons is the wrong risk to take.

---

## 6. Recommendation

1. **Daily roles: AppContainer passports, launched by one estate launcher at Medium.** Per role, the launcher
   holds: a container SID, folder grants, `internetClient` on or off, and no `.env` or Claude-credentials grant
   ever. The tool-level checks and the Claude Code permission settings stay, but they are recorded as
   **advisory**.
   - First step, no admin needed: prove Claude Code, git and Python run inside one container (unmeasured here).
   - If they do not, the fallback is the one-tier LOW plus NR-label seal from M4: secrets labelled no-read-up,
     agents at LOW. It is weaker, with open network and one shared identity.
2. **Build R-c before granting builders anything.** Closes, gates and the suite should run in a container without
   `.env`.
3. **Untrusted-code replay: the throwaway Hyper-V VM**, as already recommended.
4. **Local models:** run the server with an auth token, bound to 127.0.0.1. Grant LB only to the roles that use
   it, and add a per-port FW rule so that loopback does not also expose the live bridge.

**The owner's admin acts:**
- LB per container that needs localhost;
- FW rules for per-port or per-host egress;
- the Hyper-V setup for the replay;
- creating the dedicated workspace keys.

**Residual risks:**
- same kernel for daily roles;
- the model provider sees what cloud agents read;
- agent-held API keys (spend-limited);
- launcher-config tampering by any agent left at Medium;
- the CL-616 contradiction (§2) until it is re-run.

## 7. Not established
- Claude Code, node, git and Python inside an AppContainer.
- `internetClient` behaviour measured. Only no-capability was measured.
- How CL-616's no-read-up probe was run.
- Full texts of the drafts and papers cited (abstracts only).
- Whether the test suite needs `.env`.
