# R-CL635 — the build method as a pointer skill (F152, CL-635)

Session A6, worktree `wt-A6`, base 94fbd730, 2026-11-11. Handed by Hussain in the
assistant session ("I've launched A6 for item 8"), relayed by amos-assistant.
Hussain's word for writing under `.claude/skills/` was given at A6's terminal ("yes")
as addendum 980 requires.

## Route (R4)

The claim: *"Hussain's build method lives only in ledger addendum 411 and the
assistant's memory"* (vault `05-build/open-items.md`, row CL-635). The steps that
answer it:
- Step 1, the cached data: `research/R-CLAUDE-CODE-FEATURES-2026-11-10.md` line 15
  says "Project skills, agents and commands ... None in the repo". This was
  re-verified on 94fbd730: `.claude/` holds `settings.json` and
  `review-settings.json`, and there is no `skills` folder.
- Step 3, check what exists: `tools/capability_inventory.py --check skill` returns
  14 modules. Every one means a forecast's "skill" (`cell_prediction`,
  `regime_forecast`, and others). None is a Claude Code skill.

The claim survives.

## Differential

1. **No loadable carrier.** The method exists in one record, but nothing a session
   loads delivers it. Evidence: 1 Skill call in 26 days, and briefs of 774k
   characters that paste the method by hand (FEATURES §10, §12).
2. **Carried, but lost at compaction.** The SessionStart hook re-injects the same
   9,486 bytes at compaction. Those bytes hold the standing rules and §28, not the
   method (FEATURES, simulation X). So even a session that was told the method
   loses it at its first compaction: 49 of 151 compactions were never followed by
   a context re-read.

The two are not alternatives. (1) is the gap, and (2) is why the carrier must be
one that compaction re-attaches. A hook that printed the method at every start
would close (2) and break the token budget the hook already strains (FEATURES
§10). A skill is loaded on demand and re-attached after compaction (grade A,
below).

## Gap (R3)

**Missing:** a file a session can LOAD that delivers addendum 411 and the drill's
order at build start, and that compaction carries forward.
**What happens today without it:** the assistant pastes the method into each
brief by hand, and a restarted or compacted session works from whatever the
summary kept.

**What the mechanism does that the check does not require:** it reads the
records AT INVOCATION. When the drill or the ledger changes, the skill delivers
the new text without being edited. It also refuses to deliver anything when the
record cannot be read, rather than letting a session fall back on memory.

## Classification

This touches no money path, no venue order, no universe or compliance decision,
and no amendment. It introduces no new number in a decision path, and it appends
to no record wholesale. The only governed act is writing under `.claude/`
(addendum 980): his word was given at this terminal.

## Pre-mortem

Assume this failed a month from now. The likely reasons:
- (a) A session edits the skill and pastes in a line of the method "for
  convenience". This is caught by `test_the_skill_holds_no_copy_of_the_method_or_the_drill`
  (8-word shingles). Its twin, `test_the_copy_check_would_see_a_pasted_sentence`,
  proves the check can fire, and it already fired once during this build on a
  phrase of mine.
- (b) Addendum 411 is renumbered, or its heading changes. The tool then exits 2,
  and the invocation aborts.
- (c) The output grows past the 5,000 tokens that compaction keeps. It is about
  14,000 characters today (~3,500 tokens). The drill table is the part that grows.
  Nothing pins this yet; it is listed as a LEFTOVER.
- (d) Nobody invokes the skill. The skill's description names the moment to use
  it, but nothing forces an invocation. Whether briefs should say "/build-method"
  in place of the pasted method is the assistant's routing, not this build's.

## Research, graded

| Source | Grade | Finding |
|---|---|---|
| Claude Code docs, skills page (code.claude.com/docs/en/skills), fetched 2026-11-11 | A (the vendor's own specification of its product; the behaviour is the product's, not a claim about a market) | `!` followed by a backticked command "runs shell commands before the skill content is sent"; "A failed command aborts the entire skill invocation"; after auto-compaction the most recent invocation of each skill is re-attached, "keeping the first 5,000 tokens of each"; `shell` defaults to bash; `allowed-tools` pre-approves the command |
| Same page | A | Whether the re-attached text includes the injected output is NOT stated. UNVERIFIED |
| Claude Code docs, sub-agents page | A | `skills:` frontmatter preloads a skill's full content into a subagent; a skill with `disable-model-invocation: true` cannot be preloaded, so this skill leaves that key unset |
| The other way: FEATURES §10, "item 1 (a method skill) breaks FIX_DRILL's one copy rule unless it only points" | D (our own reading) | The strongest argument against any skill. Met by construction (the skill holds no text of the record) and pinned by test |

## Reconciliation

- **Code** (what runs): no carrier exists. `ruling_record.addendum_block` and
  `live_root.ledger_path` already exist to read the ledger, and the build reuses
  both instead of duplicating them.
- **Vault** (what was ruled): `FIX_DRILL.md` lines 3-5, "none restates it". The
  ledger's addendum 411 is itself the method's one copy.
- **Research** (what is known): skills re-attach after compaction.

They agree once the skill only points. The one tension is the vault's one-copy
rule against a skill's natural form, which is static text. Dynamic injection
resolves it.

## Measured on this tree

- `py -3.14 tools/build_method.py` on 94fbd730's records printed 140 lines,
  14,060 bytes, and exited 0. With `--root` set to a missing folder it printed the
  STOP line and exited 2.
- A headless `claude -p --model haiku` session in `wt-A6`, given `/build-method`
  and allowed only that one command, quoted addendum 411's heading and drill step
  23's Step cell back from the injected text. The injection fires in a real
  session, in auto-approval-free `default` permission mode.
- The abort on a non-zero exit was NOT observed live. Its basis is the docs (A)
  plus the unit tests of the exit code.

## Break-test before adopting (addendum 411's seven)

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost
  differences: none apply, since nothing is estimated or selected.
- A settled ruling it re-opens: none. It obeys FIX_DRILL's one-copy rule and
  addendum 980.
- An existing module it duplicates: the inventory found no skill. The ledger
  reader is reused, not rewritten.

## Agreement

**Agreement:** all three legs agree that a pointer is the right form. The legs
disagree only on what the docs leave UNVERIFIED (whether the injected output
survives in the re-attached copy). If it does not, a compacted session must
re-invoke `/build-method`, which the skill's own description tells it to do.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Claude Code docs, skills page (code.claude.com/docs/en/skills), fetched 2026-11-11 (line 81) |
| A | Same page (line 82) |
| A | Claude Code docs, sub-agents page (line 83) |
