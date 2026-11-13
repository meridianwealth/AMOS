# Adaptive Apex → AMOS — Claude Code orientation

**Sharia-screened** crypto trading system being brought up to the ARCH-06 v1.7
architecture. *Screened*, not *compliant* — see S13.

This file carries **rules, one index, and the one section of earned state** (Cost).
Each rule is one numbered line; its *why* and its dated history are in
`CLAUDE_DETAIL.md` (the core of this file as it stood before the F164
restructure, verbatim). Every pointer table and every dated note that corrects
one is in `POINTERS.md`, verbatim and append-only; ask it with
`py -3.14 tools/where.py <words or a path>`, or the `where` skill. A row is
always served with the later notes that correct it.

*Dated note, {{SPLIT_DATE}} (F164 / CL-679 step 1, RULED by Hussain, ledger note 0d3eed58: "yes. for accuracy as long as it was the same it is a win because our token usage would be 7x less per session call"):* this file was SPLIT, not rewritten. The text this file carried until then is kept WHOLE in two files: everything before its first dated pointer table is `CLAUDE_DETAIL.md`, and everything from that table on is `POINTERS.md`. Concatenated, they equal this file at commit {{SOURCE_COMMIT}} byte for byte (sha256 {{SOURCE_DIGEST}}), proven by `tools/claude_md_split.py check` and pinned by `tests/test_f164_cutover.py`. The 2026-08-05 note's "This was the last wholesale rewrite" stands in `CLAUDE_DETAIL.md`; this split is a governed exception to it, by his ruling. Every rule of the old text is carried below, checked by `tests/test_claude_md_rule_mapping.py`.

**This file is append-only.** Correct it by striking the wrong text, leaving it
struck, and appending a dated note saying what was checked and how (S6).
`tests/test_claude_md_makes_no_stale_claims.py` reads this file AND
`POINTERS.md`; `tests/test_claude_md_rule_mapping.py` proves every rule of the
old text is carried here.

---

## G — What governs

- **G1** ARCH-06 **v1.7** (§28 amended by Hussain, ledger addendum 932). Where
  the code and the architecture disagree, the code changes. Where the
  architecture is silent, existing behaviour stands. A version bump is a
  deliberate governance act, corrected only by dated note.
- **G2** Bare `§NN` always means ARCH-06. The two reconstructed standards cite
  their own sections as **ACS-§NN** and **SAS-§NN**, never bare `§NN`
  (addendum 250); legacy `v2.1 sNN` tokens resolve via the ACS concordance,
  pinned by `tests/test_standards_reconstruction.py`.
- **G3** The governing health-checker file is `amos_health_checker_v10.yaml`;
  its build MD is DERIVED via `tools/gen_health_build_md.py`, never hand-edited.
  The goal contract is RATIFIED at v5 (addendum 262).

## Standing rules

- **S1** Never regress a passing test. Breaking one stops the milestone — fix or
  revert before continuing. Never ship a known regression "to fix later."
- **S2** A pass count cannot detect a deleted test. Report tests collected
  alongside tests passed, always, and record both before and after any edit to
  a test file. Never edit a test file by range or span replacement — edit by
  function identity.
- **S3** CHECK WHAT EXISTS BEFORE YOU BUILD. Run `tools/capability_inventory.py`
  with `--check <term>` first, every time. It scans `adaptive_apex/`, `scripts/`
  and `tools/`: a library module says a capability exists; a script says how it
  is INVOKED, with what inputs, and what it writes. Why: on 2026-08-25 one
  session built four things that already existed, among them a regime
  estimator twelve days after SVC-024 had shipped one.
- **S4 Before claiming anything is MISSING or NOT RUNNING:** the inventory with
  `--check`, then Glob across `adaptive_apex/`, `scripts/` and the data dirs by
  newest mtime. An absence claim without the search on record is not ready to be
  said.
- **S5** A self-declared placeholder is a SEAM, not an absence.
  `PlaceholderEstimator` says of itself *"not fitted, not calibrated, not an
  HMM"* — that module is where the implementation goes, not something to route
  around. The inventory flags these.
- **S6** `artifacts/`, `MILESTONE_LEDGER.md`, `STRATEGY_HISTORY.md` and this file are
  append-only, and so are `CLAUDE_DETAIL.md` and `POINTERS.md`. Correct in place, never
  rewrite wholesale: strike the wrong text, leave it struck, append a dated note
  saying what was checked and how. **Mark retractions unambiguously** — strike
  them, or wrap them in a dated parenthetical; a retraction that merely quotes
  the wrong claim reads as the claim itself.
- **S7** Never touch `legend/`. Archived, verified dead, not a reference.
- **S8 Determinism:** never read the wall clock inside a decision path — thread
  it as a parameter. Never introduce unseeded randomness.
- **S9** No strategy work that outruns its own evidence.
- **S10** Governance decisions aren't yours. Where the plan flags something as an
  operator or governance call, implement the stated default, mark it provisional
  in the report, and surface it — don't resolve it and move on. **A blank ruling
  bracket means HALT.** A stated default does not override a blank bracket.
- **S11** Never log credentials.
- **S12** The vault is reference. This repo is code and evidence. Never write the
  ledger, strategy history or artifacts into the vault — duplicating a source of
  truth is the exact defect (R-002) this programme exists to fix.
- **S13** Sharia eligibility status — read the ledger first. AMOS is
  **Sharia-screened**, not Sharia-compliant; asserting "compliant" to anyone
  outside engineering is what G1-CERT gates
  (`adaptive_apex/compliance/g1_cert.py`). Before consulting or asserting
  anything about Sharia status: (a) read the `MILESTONE_LEDGER.md` governance
  addendum for the screened/compliant claim split; (b) treat vault notes as
  narrative and sourcing detail, **not** as the record of whether a decision is
  ratified — the dated, git-tracked ledger entry is that record; (c) never treat
  an unsigned draft as governing, in the vault or in chat, however complete it
  reads. "ARCH-06 amendment §8, ratified 2026-07-30" means **§8 of the
  screened/compliant AMENDMENT DOCUMENT**
  (`03-decisions/ARCH06-Amendment-Sharia-Screened-Compliant-Split.md`), never
  ARCH-06's own §8. Compliance is governed by §6, §11, §12, §29, §43-G1 +
  G1-CERT and §46.8.
- **S14** Never edit `meridian-reference/` in place, and never import from it.
  Porting adapts code into `adaptive_apex/`.
- **S15** Before treating a document claim as fact about the code, check the
  code. Several pack documents describe a *target* state, not the current one.
{{CL167}}
{{S28FIV}}
- **S16-S17** are the two standing-rule extensions above, carried as ruled. A
  worktree of this repository is made, synced, moved and removed ONLY with
  `tools/worktree.py`.
- **S18 ONE SESSION, ONE TREE (ARCH-06 §28.F):** commit and claim only from the
  tree your hand records; `tools/safe_commit.py` and `tools/fold_claim.py`
  refuse any other.
{{CL244}}
- **S20** Any question of the form "what references X", "what cites §N", "is §N
  used", "what depends on X", or "is X an orphan" MUST be answered by
  `python tools/sectiongraph.py "$HOME/Documents/AMOS-vault" backlinks <N>`
  (Git Bash, forward slashes) — never from Grep, Read, or the Obsidian link
  graph. If the tool errors, say so and stop; do not fall back to Grep silently.
  The wikilink graph is not the dependency graph. §43 resolves to
  S43-governance-gates (canonical).

{{R1}}
{{R2}}
{{R3}}
{{R4}}
{{COST}}
**Every correction to the Cost section after its 2026-08-05 rewrite is a dated note in `POINTERS.md`** (the fx crosses' v2 and v3, ISUS v2 and v3, the US equities, XRP-USD, the F12 and CL-504 registrations, the restated-past rule). Read `adaptive_apex/execution/cost_registry.py`, never this file's figures: a break-test once copied superseded figures from here and raised a false alarm.

## W — How work proceeds

- **W1** One milestone at a time. Stop and report after each. The full protocol
  and the verification report template are in vault `05-build/milestone-plan.md`
  under "How this plan is executed".
- **W2** A build, a handed cluster or a register row starts by invoking the
  `/build-method` skill, and again after a compaction or restart mid-build; the
  drill is `FIX_DRILL.md`, its step 18 governs what a build owes.
- **W3** Re-read the milestone's spec from the plan — don't work from memory.
  Run `python -m pytest tests/ -q` and record collected and passed. For a build
  under `FIX_DRILL.md` what is owed is the closure set
  (`tools/suite_time.py select --base <your base> --run`), not the full suite;
  the nightly promotion is the one full-suite proof (F139 / CL-554, addendum
  1079). Reporting collected alongside passed is unchanged.
- **W4** Commit ONLY through `tools/safe_commit.py` with `--session`, having
  claimed at build start with `tools/fold_claim.py`; never a plain `git commit`.
- **W5** Log a fault ONLY through the door, `tools/log_fault.py` (`--draft`,
  then `--write`); never pick a fault id by hand.
- **W6** Every build hands off to the assistant (addendum 733): one report to
  amos-assistant with LANDED, FOR HUSSAIN — RULINGS, FOR HUSSAIN —
  PROVISIONALS, STILL OPEN IN THIS CLUSTER and SUITE, each `none` when empty. A
  build is not done until that report is sent and the cluster board shows it
  done. Every ask of Hussain goes to amos-assistant, never to his terminal
  (addendum 1134); by addendum 718 a self-resolved provisional goes to it with its
  recommendation and its break-test.
- **W7** To close a cluster, last, `py -3.14 tools/close_queue.py submit
  <cluster> --session <name>`; it returns at once, and the assistant relays the
  result.
- **W8** Resuming a session: run the suite, report collected and passed, read
  any open rulings tickets (`tools/rulings_tickets.py`), then read
  `MILESTONE_LEDGER.md` bottom-up for the last `READY FOR NEXT MILESTONE` entry.
  If the last entry is `BLOCKED`, resolve it with me before writing code.

## M — Model selection

- **M1** Sonnet 5: M0, M1, M2, M3, M5, M7, M8, M10, M12 — mechanical, fully
  specified. Opus 5: M4, M6, M9, M11, M13, M14 — architectural judgment or gate
  scoring. Switch at milestone boundaries only.

## I — Index: where things live

The map below is carried verbatim. Every other pointer is in `POINTERS.md`;
`tools/where.py` returns the row with its corrections. The lines after the map
are the pointers sessions use most (measured, `research/R-F164-pointer-use.md`
section 8), one line each; the full row is one lookup away.

{{MAP}}

Rows a test pins in this file (kept whole in `POINTERS.md`):

- Would the health checker catch the NEXT fault of each kind the fault log names? → `scripts/run_health_benchmark.py` over `adaptive_apex/health/benchmark.py`
- Is anything FROZEN right now, and why? → `adaptive_apex/health/freeze_board.py`

The pointers sessions use most (measured):

{{INDEX}}
