# R-AGENT-SANDBOX-LANDSCAPE — how the field isolates AI coding agents on untrusted code, and what fits one Windows workstation

*Research note, 2026-11-12. Read-only research; nothing installed or changed. Companion to
`research/R-CL616-builder-replay.md` (CL-616, RP-BUILD-1), whose section 6 records the measured holes this
note addresses: at LOW integrity the agent can still READ the live `.env` and the Claude credentials, and
outbound network is open.*

Source grades: **A** primary / peer-reviewed; **B** vendor documentation about its own product; **C**
secondary (blogs, aggregators, press). Every web fetch was made on 2026-11-12. Where a page could not be
fetched, that is said.

---

## 1. The requirement, restated

Run Claude Code headless (`claude -p`, shell + file tools) on an untrusted repository snapshot, so that:

| # | Requirement | Today, at LOW integrity (measured, CL-616 §6) |
|---|---|---|
| R1 | No read of host secrets (`.env`, `~/.claude` credentials, anything else on the host) | NOT MET — readable |
| R2 | No network except the model API | NOT MET — egress open |
| R3 | Writes confined to a scratch folder | MET — the OS refuses writes above LOW |
| R4 | A spending cap per run | not addressed by the sandbox |

The asymmetry matters: Windows integrity levels are a *write* barrier (no-write-up). They were never a read
barrier for files with default ACLs, which is why R1 fails.

---

## 2. What the field does

### 2.1 Anthropic — Claude Code

**Built-in Bash sandbox, on `@anthropic-ai/sandbox-runtime` (`srt`).** [B: code.claude.com/docs/en/sandboxing;
github.com/anthropic-experimental/sandbox-runtime]

- Platforms: macOS (Seatbelt / `sandbox-exec`), Linux and **WSL2** (bubblewrap + seccomp). WSL1 is
  unsupported. The Claude Code docs state that **native Windows runs commands unsandboxed**. The `srt`
  repository separately lists a Windows **alpha** (`srt-win.exe`: a dedicated `srt-sandbox` local user, a
  write-restricted token, a WFP egress fence; one-time elevated `windows-install`). Its own caveats: a
  restricted token cannot complete an OS-stack TLS handshake (`curl.exe`, `Invoke-WebRequest`, .NET
  `HttpClient` fail, "no workaround"), and "any sandboxed session can read a kept root".
- Filesystem: writes are deny-by-default (working dir + temp + listed paths). **Reads are allow-by-default —
  "most of the machine, including credential files such as `~/.ssh`"** — and "there is no built-in credential
  deny list". You must list `denyRead` paths yourself, or set `blockReadsOutsideWorkingDirectories`.
- Network: no direct route; all traffic goes through a host-side HTTP/SOCKS proxy that checks each host
  against `allowedDomains` (empty = no network). On Linux the network namespace is removed entirely.
- Its own stated limits: it covers **shell commands only** (file tools, MCP, hooks run outside it); the proxy
  does not inspect TLS, so **domain fronting** can reach hosts outside the allow-list; "Don't rely on any of
  the sandbox's restrictions … to stop a malicious command"; and a model-initiated unsandboxed retry
  (`dangerouslyDisableSandbox`) exists unless `allowUnsandboxedCommands: false`. The docs recommend wrapping
  **the whole Claude Code process** in `srt` or a dev container when you need a boundary around everything.
- Known bypasses, fixed: CVE-2025-66479 (`allowedDomains: []` did not enforce isolation in `srt`); a SOCKS5
  null-byte network-sandbox bypass patched in 2.1.90 without a CVE; CVE-2026-39861 (symlink escape, needs
  prompt injection, fixed 2.1.64). [C: securityweek.com; sentinelone.com CVE-2026-39861 — verify against the
  GitHub advisories before citing as A]. A sandbox implemented as an in-process policy has had several real
  holes in its first year.

**Dev container.** [B: code.claude.com/docs/en/devcontainer] Reference container with `init-firewall.sh`
(default-deny egress, allow-list of required domains). The doc's own warning is the key sentence for us:
*"When executed with `--dangerously-skip-permissions`, dev containers do not prevent a malicious project from
exfiltrating anything accessible inside the container, including the Claude Code credentials"* and *"Avoid
mounting host secrets … prefer repository-scoped or short-lived tokens."* Requires Docker, which we do not
have.

**Headless controls.** [B: code.claude.com/docs/en/cli-reference] `--bare` (no hooks, skills, plugins, MCP,
CLAUDE.md discovery), `--settings` (inject a sandbox/permission policy per run), `--max-turns`,
`--max-budget-usd` ("checks the cap against its client-side cost estimate … Spend can pass the cap"), and
`--strict-mcp-config`. Server-side: Console **workspace spend limits** (daily/weekly/monthly; API keys are
bound to the workspace they were created in) [B: platform.claude.com spend_limits API, early-access;
support.anthropic.com "creating and managing workspaces"]. No per-key cap was found.

### 2.2 OpenAI — Codex

- CLI: macOS Seatbelt; Linux/WSL2 bubblewrap (+ Landlock/seccomp historically); modes `read-only`,
  `workspace-write`, `danger-full-access`. [B: learn.chatgpt.com/docs/sandboxing]
- Native Windows: restricted tokens + ACLs. **Elevated** mode provisions dedicated local sandbox users and
  OS firewall deny rules for the offline user; **unelevated** mode has no firewall rules and weaker network
  blocking. Writes confined to workspace + `writable_roots`. Whether profile *reads* are blocked is not
  stated. [OpenAI's engineering post "Building the Codex Windows sandbox" (B) returned HTTP 403 to fetch;
  details via C: codex.danielvaughan.com, 2026-07-18, which cites it]. This is the same design family as
  `srt-win` and as our option (a).
- Codex cloud / ChatGPT Work: managed isolated containers; with network access off, "commands can reach only
  required hostnames from a managed allowlist". [B]

### 2.3 Hosted sandboxes built for agents

| Service | Isolation | Egress control | Notes |
|---|---|---|---|
| **E2B** | Firecracker microVM per sandbox (widely reported; not stated on the egress page fetched — C) | `allowInternetAccess=false`, or `allowOut`/`denyOut` by CIDR and by domain (HTTP Host / TLS SNI only, ports 80/443); allow beats deny; `updateNetwork` at runtime [B: docs.e2b.dev/sandbox/internet-access] | $0.000014/vCPU-s + $0.0000045/GiB-s; 2 vCPU / 4 GiB ≈ $0.17/h; Pro plan $150/month [B: e2b docs pricing; C for plan details] |
| **Vercel Sandbox** | Firecracker microVM per sandbox | Firewall **on the host, outside the microVM**, by hostname and CIDR; default allow-all [B: vercel.com sandbox firewall docs + blog "A sandbox without a network boundary is only half a sandbox"] | |
| **Modal Sandboxes** | gVisor (user-space kernel) | `block_network=True`, `outbound_cidr_allowlist`, domain allow-list [B: modal.com/docs/guide/sandbox-networking] | |
| **Daytona** | per-sandbox isolation (doc page "Isolation") | block-all, CIDR or domain allow-list; internet restricted on lower tiers [B: daytona.io docs] | |
| **Cloudflare Sandbox SDK** | Cloudflare Containers (full Linux, not V8 isolates) | not established in this research | [C] |
| Northflank, Runloop | microVM / Kata-class offerings (vendor claims, not verified here) | — | not researched in depth |

The common pattern: **a hardware-virtualisation boundary per run, an egress policy enforced outside the
guest, nothing of the host present inside, and the box thrown away after the run.**

### 2.4 Isolation technology

- **Firecracker** — KVM microVMs with a minimal device model, built because containers' shared kernel was
  not an acceptable multi-tenant boundary for Lambda. [A: Agache et al., "Firecracker: Lightweight
  Virtualization for Serverless Applications", NSDI 2020]
- **gVisor** — intercepts syscalls in a user-space kernel, so the guest never talks to the host kernel
  directly. [B: gvisor.dev]
- **Kata Containers** — OCI containers each in a lightweight VM. [B: katacontainers.io]
- **Plain Docker** — namespaces + cgroups on one shared host kernel: one kernel bug is a host escape, and
  common configs (mounted docker socket, `--privileged`, mounted home) make it trivial. Adequate for
  *reproducibility*, weaker as a *security* boundary. (Basis: the Firecracker paper's motivation, A; the
  Claude Code sandbox doc's own Docker-socket warning, B.)
- **Windows Sandbox** — a disposable Hyper-V-based Windows guest. `.wsb`: `<Networking>Disable</Networking>`,
  `<MappedFolder>` with `<ReadOnly>true</ReadOnly>`, `<ClipboardRedirection>Disable</…>`, `<ProtectedClient>`
  (AppContainer). **Networking is on or off — there is no allow-list.** The 24H2 `wsb` CLI can `start`,
  `exec`, `share`, `stop`, but "there is no way to retrieve the output of a command run in Sandbox" and `exec`
  as the user needs an active RDP session. The default user (`WDAGUtilityAccount`) is an administrator in the
  guest, so any in-guest firewall can be undone by the agent. [B: learn.microsoft.com, Windows Sandbox wsb
  and CLI pages]
- **Hyper-V VM** — full hardware virtualisation; a VM on an **Internal** or **Private** virtual switch has no
  route to the internet unless the host gives it one.
- **WSL2** — distros run in one shared lightweight Hyper-V utility VM. By default it **automounts the
  Windows drives at `/mnt/c` with the Windows user's rights** and allows **interop** (launching Windows
  `.exe`s from Linux), both of which defeat R1/R2 unless turned off in `/etc/wsl.conf`. (B: Microsoft WSL
  docs, from prior knowledge; not re-fetched today.)

### 2.5 Egress-control patterns

1. **Allow-list forward proxy outside the guest** (what `srt`, the Claude dev-container firewall, Vercel and
   E2B all do in some form). Weakness without TLS termination: decisions are made on SNI/Host, so domain
   fronting is possible (Claude Code docs, B).
2. **Credential-injecting proxy** — the guest holds *no* API key; the proxy on the host adds the
   `x-api-key` header and forwards only to the model API. Claude Code's sandbox has an experimental `mask`
   credential substitution with `network.tlsTerminate` for exactly this (B). The same idea is a ~100-line
   host process if built by hand, with `ANTHROPIC_BASE_URL` pointed at it.
3. **No route at all** — internal-only virtual switch; the only reachable address is the proxy.
4. DNS filtering alone is weak (direct-IP connections bypass it). Windows Firewall per-program rules are
   per-executable, so any interpreter the agent can run (python, node) needs its own rule; per-*user* filtering
   needs WFP (as `srt-win` and Codex elevated do).

### 2.6 Evaluation harnesses

- **SWE-bench**: per-instance Docker images; ~120 GB disk, 16 GB RAM; cloud option via Modal. Isolation is for
  reproducibility; network disabling inside the containers was not confirmed. [B: swebench.com harness docs]
- **OpenHands**: Docker sandbox is the default; a "Process sandbox (unsafe, but fast)" exists; hardened
  Docker networking recommended for public deployment. [B: docs.openhands.dev]
- **SWE-agent**: SWE-ReX runtime over Docker or Modal (B, from prior knowledge).
- **METR Vivaria**: agents in Docker containers; the Task Standard supports no-internet tasks; METR is moving
  to **Inspect**, which builds sandboxes "isolated from the internet". [B: vivaria.metr.org,
  hawk.metr.org sandbox-network-isolation]

The eval harnesses mostly use Docker because their threat is *a benchmark's code*, not an adversary. Where
the agent is treated as potentially hostile (METR's no-internet tasks, hosted agent sandboxes), the boundary
is a VM or gVisor with egress cut outside the guest.

### 2.7 How real is the risk

- **Nx "s1ngularity" (26 Aug 2025)**: malicious npm versions of Nx invoked locally installed AI CLIs (Claude
  Code, Gemini CLI, Amazon Q) with `--dangerously-skip-permissions` / `--trust-all-tools` to hunt for
  secrets, then exfiltrated them to public GitHub repos; ~2,300+ secrets reported. [C: socket.dev, wiz.io,
  thehackernews.com — consistent across sources]. This is exactly the shape of our risk: code in a repo
  turning the agent itself into a secret-finder.
- **Prompt injection via repository content** is the general mechanism; the "lethal trifecta" (private data
  + untrusted content + an exfiltration channel) is the widely used framing [C: Willison, 2025-06-16]. Cut
  any one leg and exfiltration fails; R1 removes the data, R2 removes the channel.
- **Sandbox escapes in agent sandboxes themselves** (§2.1) — several, all prompt-injection-triggerable, all
  in policy-level sandboxes rather than VM boundaries.

Our snapshots are our own repository's history, so a deliberately hostile repo is unlikely; but the replay
corpus contains vendor data, fetched text and third-party package installs, and the agent runs unattended.
The risk to weigh is low-probability, high-cost (the `.env` holds broker and exchange keys).

---

## 3. Options for this machine

Machine facts (read 2026-11-12, `systeminfo`): Windows 11 Pro for Workstations, 128 GB RAM, 64 logical
processors, a hypervisor already running (HVCI). No Docker, no Windows Sandbox, no WSL distro installed.

| | (a) Dedicated Windows user + firewall | (b) WSL2 distro + `srt` | (c) Windows Sandbox + proxy | (d) Hosted microVM (E2B-class) | (e) Hyper-V Linux VM, internal switch, host proxy |
|---|---|---|---|---|---|
| **R1 read of host secrets** | Partial. Other users' profiles are private by default, but `C:\dev` inherits ACLs from `C:\` (Authenticated Users typically get modify) — every secret outside a profile must be re-ACL'd, and stays so only by discipline. Same kernel. | Good *if* automount and interop are off; otherwise none (the distro reads `/mnt/c` as the Windows user). Shared WSL utility VM. | Strong (no host FS unless mapped; map the snapshot read-only). | **Strongest** — the host is not there. | Strong — VM sees only what is copied in; no shared folders. |
| **R2 network except API** | WFP/firewall rule per user (as Codex elevated / `srt-win`); per-program rules leak via any interpreter. `srt-win` alpha breaks Windows-stack TLS. | `srt` proxy, namespace removed; plus Hyper-V firewall for WSL. Policy-level sandbox with a CVE history. | **Poor**: networking is all-or-nothing; on means NAT to the internet, and the guest user is admin so in-guest rules can be undone. | Strong: domain/CIDR allow-list enforced outside the guest. | Strong: no route at all; the only reachable host is the proxy, which forwards to the API only. |
| **R3 writes** | Already met (LOW + user). | Met inside the distro. | Met (disposable). | Met (disposable). | Met; checkpoint revert per run. |
| **Setup / who** | Admin: create user, re-ACL secrets, WFP rules. Hours; fiddly. | Admin: `wsl --install` (+reboot), distro, `wsl.conf`, bubblewrap/socat, `srt`. ~1–2 h. | Admin: enable feature (+reboot). Then a full Windows toolchain (Node, Git, Python) installed **every boot**. | Account + billing (third-party), API key for the vendor, client script. ~1 h. No admin on the host. | Admin: enable Hyper-V role (+reboot), internal switch, Ubuntu cloud image, host firewall rules, proxy as a service. ~half a day once. |
| **Running cost** | £0 | £0 | £0 | ≈ $0.17/h at 2 vCPU/4 GiB → cents per replay; Pro plan $150/month if past the free tier | £0 (host resources are ample) |
| **Latency per run** | ~0 | seconds | minutes (cold Windows guest + toolchain install); `wsb exec` returns no output | sub-second to seconds boot + upload of the snapshot + network round-trips | seconds to restore a checkpoint |
| **Maintenance** | High: every new secret file, every new interpreter | Medium: WSL/kernel updates, `srt` is beta | High and awkward; one-at-a-time, GUI-bound | Low (vendor) — but a new vendor, and repo code leaves the machine | Medium: patch the image monthly; proxy is ours |
| **Residual** | Same kernel; ACL drift silently re-opens R1 | Policy sandbox bypasses (§2.1); misconfigured `wsl.conf` re-opens R1 | Needs a separate egress solution that does not exist natively | Data leaves the machine; vendor trust; API key inside the guest unless proxied | Host services listening on all interfaces are reachable from the VM unless firewalled; the model API itself is the one open channel |

---

## 4. Recommendation: (e) a Hyper-V Linux VM on an internal-only switch, with a host-side credential-injecting allow-list proxy

**Why this one.** It is what the field does for hostile agents (§2.3–2.6: a VM boundary, egress enforced
outside the guest, no host secrets inside, disposable state), done locally, for no running cost, on a machine
that already runs a hypervisor and has spare cores and memory. It meets R1 by construction (nothing of the
host is mounted, so there is nothing to deny-list and nothing to drift), R2 by construction (no route, not a
policy), and R3 by checkpoint revert. It avoids (d)'s cost of sending the codebase to a third party and adding
a vendor, (c)'s missing allow-list and output-less automation, (b)'s mount/interop defaults and policy-level
sandbox, and (a)'s same-kernel, ACL-discipline model — which is the CL-616 LOW-integrity design with more
work and the same failure mode.

**Design.**
1. VM: Ubuntu LTS cloud image, 4–8 vCPU, 8–16 GB, Claude Code + Python toolchain installed once, then a
   **clean checkpoint**. Agent runs as a non-root user. No integration services file share, no enhanced
   session, no clipboard.
2. Network: one **Internal** vSwitch, no NAT, no external switch. Host has a static IP on it.
3. Host proxy (our code, a small Windows service): listens **only** on the internal-switch IP; accepts only
   `POST /v1/messages` (and what Claude Code needs to run headless — confirm the list from
   code.claude.com network-config); adds the API key; forwards only to `api.anthropic.com`; **meters tokens
   per run and refuses past the run's cap**. The guest gets `ANTHROPIC_BASE_URL=http://<host-ip>:<port>` and
   **no key**. Set `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` in the guest.
4. Host firewall: inbound from the VM subnet **allow only the proxy port, block everything else** (the host
   runs live bridges and daemons that listen broadly).
5. Per run: restore checkpoint → copy the stripped snapshot in (SSH/SCP over the internal switch, or attach a
   per-run VHDX) → `claude --bare -p … --max-turns N --max-budget-usd X --settings run.json` → copy the diff
   and transcript out → discard.
6. Belt and braces: run Claude Code inside `srt` in the guest too (`allowedDomains` = the proxy only), so a
   compromised tool process is fenced twice.

**Spending caps, three layers.** `--max-budget-usd` (client estimate, can overshoot — B); the proxy's own
per-run token meter (hard, ours); a dedicated Console **workspace** with its own key and a daily spend limit
(server-side backstop; the spend-limit API is early-access, the Console UI setting is not).

**Admin steps (Hussain's acts — each is an OS or account change).**
1. Enable the Hyper-V role (`Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All`), reboot.
2. Create the internal vSwitch and assign the host a static IP on it.
3. Create the VM from the Ubuntu cloud image; build the clean checkpoint.
4. Add the two host firewall rules (proxy port allowed from the VM subnet; all else from it blocked).
5. Create a dedicated Console workspace + key with a spend limit; store the key only where the host proxy
   service account can read it.
6. Install the proxy as a service. (Steps 3 and 6 can be scripted by engineering; 1, 2, 4 and 5 need his
   elevation or his account.)

**Cost.** £0 running; ~half a day to set up; model tokens as now, capped per run.

**Residual risks, stated.**
- The model API is an open channel: an injected agent can put snapshot content into its own prompts. That
  data goes to Anthropic, under our key; with a stripped snapshot and no secrets in the VM, there is nothing
  of value to send. The proxy can refuse any request carrying a different key or endpoint.
- A Hyper-V escape is a hypervisor bug — the same class of risk the hosted vendors accept, far rarer than
  policy-sandbox bypasses.
- Host services reachable from the internal switch if the firewall rule is missing or later widened — test it
  with a probe in the gate (CL-616's `mc_build_sandbox.py` pattern: plant a host listener, assert the VM
  cannot reach it).
- Image drift: patch the checkpoint monthly and record the image digest on each run's record.
- What this does **not** cover: whether the agent's *output* (the patch) is safe to apply — that remains the
  replay harness's job.

**If the Hyper-V role cannot be enabled** (policy, or conflict with something running), the fallback is (d)
E2B or Vercel Sandbox with a domain allow-list of `api.anthropic.com` only, a workspace key with a spend
limit, and only the stripped snapshot uploaded — strongest isolation of all, at the price of the code leaving
the machine and a new vendor relationship, which is Hussain's call.

---

## 5. Sources

- Anthropic, Claude Code sandboxing — https://code.claude.com/docs/en/sandboxing (B)
- Anthropic, sandbox-runtime — https://github.com/anthropic-experimental/sandbox-runtime (B)
- Anthropic, dev containers — https://code.claude.com/docs/en/devcontainer (B)
- Anthropic, CLI reference — https://code.claude.com/docs/en/cli-reference (B)
- Anthropic, spend limits API — https://platform.claude.com/docs/en/api/beta/organization/spend_limits (B, early access)
- Anthropic support, workspaces — https://support.anthropic.com/en/articles/9796807-creating-and-managing-workspaces (B)
- OpenAI, Codex sandboxing — https://learn.chatgpt.com/docs/sandboxing.md (B)
- OpenAI, Building the Codex Windows sandbox — https://openai.com/index/building-codex-windows-sandbox/ (B; 403 on fetch)
- D. Vaughan, Codex Windows sandbox architecture — https://codex.danielvaughan.com/2026/07/18/codex-cli-windows-sandbox-architecture-powershell-ast-safety-elevated-unelevated-appcontainer-restricted-tokens/ (C)
- E2B internet access — https://docs.e2b.dev/sandbox/internet-access (B); pricing — https://e2b.dev/docs/pricing (B)
- Vercel Sandbox firewall — https://vercel.com/docs/vercel-sandbox/concepts/firewall ; blog https://vercel.com/blog/a-sandbox-without-a-network-boundary-is-only-half-a-sandbox (B)
- Modal sandbox networking — https://modal.com/docs/guide/sandbox-networking (B)
- Daytona isolation — https://www.daytona.io/docs/en/isolation.md (B)
- Agache et al., Firecracker, NSDI 2020 — https://www.usenix.org/conference/nsdi20/presentation/agache (A)
- gVisor — https://gvisor.dev/docs/ (B)
- Microsoft, Windows Sandbox .wsb — https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file (B)
- Microsoft, Windows Sandbox CLI — https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-cli (B)
- SWE-bench harness — https://www.swebench.com/SWE-bench/reference/harness/ (B)
- OpenHands sandboxes — https://docs.openhands.dev/openhands/usage/sandboxes/overview.md (B)
- METR Vivaria — https://vivaria.metr.org/ ; Hawk network isolation https://hawk.metr.org/user-guide/sandbox-network-isolation/ (B)
- Nx s1ngularity — https://socket.dev/blog/nx-packages-compromised ; https://wiz.io/blog/s1ngularity-supply-chain-attack (C)
- Claude Code sandbox bypasses — https://securityweek.com/anthropic-silently-patches-claude-code-sandbox-bypass ; https://www.sentinelone.com/vulnerability-database/cve-2026-39861/ (C)
- S. Willison, The lethal trifecta — https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/ (C)

## 6. What this note did not establish

- Northflank, Runloop and Cloudflare Sandbox isolation and egress details (not fetched in depth).
- Whether the SWE-bench harness disables network in its containers.
- The exact host list Claude Code needs headless (read code.claude.com network-config before writing the proxy's allow-list).
- Whether Windows Sandbox on 24H2 allows more than one concurrent instance (not re-checked; irrelevant to the recommendation).
- The CVE details in §2.1 are from secondary sources; verify on Anthropic's GitHub security advisories before citing them as fact.
