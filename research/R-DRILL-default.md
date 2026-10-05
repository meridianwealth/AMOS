# R-DRILL — how the fix drill becomes the DEFAULT for any agent that enters the register

*Research, break tests and simulation, 2026-10-05, on Hussain's instruction:
"we also need to work on how we update the governance for the open-items.md
file so the agent that enters it knows what the drill is by default. Research
on it thoroughly and get back to me with relevant proposals." Proposals only;
the one artefact written in this act is the drill itself, in
`HANDOVER_2026-10-05_fix_loop_agent.md`.*

## 1. What the estate shows today — measured first (R4 step 1)

| Fact | Measured |
|---|---|
| The register's banner | *"▶ BUILDING? THE ONLY THING YOU NEED IS THE `Seq` TABLE DIRECTLY BELOW … Start at **A01**."* — it says WHAT to build and nothing about HOW; "Start at A01" is stale (the generated `Order` column replaced it, addendum 499) |
| The vault's own `CLAUDE.md` (76 lines) | **not loaded** into this session's context — only the repo's `CLAUDE.md` was; a vault-side instruction does not reach an agent working through `--add-dir` by default |
| Position | the register already paid for it once: the live table sat at line 162 of 297, *"past the point a standard read truncates"*, and was moved to the top (the banner's own note, 2026-09-25) |
| Prose rules in an auto-loaded file | R4 sat in the loaded `CLAUDE.md` all session and its step 6 was still skipped on 2 of ~7 defect claims (addenda 561, 567) |
| Mechanisms | every one of this session's ~5 build defects was caught by a pin, a ratchet, the benchmark or the nightly — **none by an agent re-reading a rule**; one gate was bypassed by an ungated command chain (e9eec58) |

## 2. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Haynes et al., *A Surgical Safety Checklist to Reduce Morbidity and Mortality*, NEJM 2009 | a short checklist read aloud at defined PAUSE POINTS cut complications and deaths across eight hospitals |
| A (contrary) | Urbach et al., *Introduction of Surgical Safety Checklists in Ontario*, NEJM 2014 | MANDATED province-wide, the same checklist showed no significant change — compliance in form without engagement in substance |
| A | Liu et al., *Lost in the Middle: How Language Models Use Long Contexts*, TACL 2024 | models use information at the start and end of a long context better than the middle — an instruction buried in an 821-line file is the weakest place for it |
| A | Leveson, *Engineering a Safer World*, 2011 | a constraint that is not enforced by the control structure is a hope |
| A | Reason, *Human Error*, 1990 | slips and lapses (a skipped step) are best prevented by design, not by exhortation |
| B | Shingo, *Zero Quality Control: Source Inspection and the Poka-yoke System* (1986; consultant, selling the method) | mistake-proofing: the process refuses the error at the point it would be made |
| B | Anthropic, Claude Code documentation — memory and `CLAUDE.md` loading (vendor, about its own product) | the repo's `CLAUDE.md` and its parents load at session start; files in directories added with `--add-dir` do not load theirs by default — consistent with §1's measurement |
| B (contrary) | Haddon-Cave, *The Nimrod Review*, 2009 | safety cases and checklists degrade into a tick-box paper exercise — PRESENCE of an artefact is not the quality of the judgement in it |
| D | this estate's record (§1); `scripts/mc_drill_compliance.py` (§4) | what reaches the agent, and what each delivery mode buys |

## 3. Break tests

**B1 — "write the drill into open-items.md".** The vault CLAUDE.md test says
a vault file reaches an agent only when the agent reads it, and the banner
test says the register's top is read for WHAT, not HOW. A full drill pasted
into the register would be a second copy of the drill (R-002's shape) in the
file's weakest position (Liu) once its banner scrolls. **Survives only as a
POINTER at the very top** — five lines, naming the canonical drill and the
queue command — never as the drill itself.

**B2 — "put it in CLAUDE.md".** CLAUDE.md is loaded, and R4 was skipped while
loaded. Prose in context buys some compliance (the simulation's PROSE_LOADED)
and not enough. Survives as the second pointer, not as the mechanism.

**B3 — "the tool refuses the step" (poka-yoke).** The strongest single lever
in the simulation: wrong fixes 4.3 → 0.9 per 100 rows. Its limit is the
bypass — an agent can do the work without the tool, as e9eec58 did with a
commit chain. Hence B4.

**B4 — "the checker audits the artefacts".** The checker reads the record,
not the agent's account (the scalable-oversight point, R-GOV2): for every row
the agent recorded, the note exists and conforms, the plant and twin exist,
the addendum cites the row. A skip becomes REWORK instead of a shipped row:
wrong fixes 0.9 → 0.1.

**B5 — the residual that survives B3 and B4.** Wrong GAPS stay at ~6 per 100
rows under enforcement and audit, because the steps that pick the gap —
route, name the gap, reconcile, classify — are judgement and leave nothing to
check. Giving each a checkable artefact (the R4 claim with its file and
quote; the gap paragraph; the reconciliation section; the HALT
classification line) takes wrong gaps to 0.3 in the model. **Broken by the
contrary sources:** the model credits a PRESENT artefact as a CORRECT one,
which is exactly Urbach's and Haddon-Cave's failure. Presence is checkable;
quality is not. The honest reading: judgement artefacts remove the SKIP, not
the WRONG JUDGEMENT; the floor under wrong gaps is set by whoever reads the
reasoning — the sitting, and the independent validator the estate does not
have (CL-94).

**Checked before adopting:** no reused holdout; no hindsight labels (the
record's dates); N stated (20,000 rows per mode, two seeds; the skip rates
derived from this session's record, stated as small-N); no uncounted trial;
**settled rulings: HC-39d (no tool edits the register) is respected — every
proposal below leaves the register's rows to a person; the banner is
Hussain's text to approve**; duplicate module: none — the audit extends
`r24_conformance` and the fix loop, it does not add a third checker.

## 4. Simulation — `scripts/mc_drill_compliance.py` (R24; both plants RED)

20,000 rows per mode, per 100 rows, seeds 20261005 and 20261006 agree within
0.5:

| delivery mode | rows with every step done | wrong fixes shipped | wrong gaps built | HALT acts taken unruled | rework |
|---|---|---|---|---|---|
| drill in a vault file not loaded | 0.03 | 11.9 | 24.8 | 5.0 | 0 |
| drill in the loaded CLAUDE.md | 8.8 | 4.3 | 11.3 | 1.8 | 0 |
| + a five-line pause-point banner atop the register | 25.1 | 2.9 | 7.6 | 1.1 | 0 |
| + the tool refuses a missing artefact | 44.9 | 0.9 | 6.2 | 1.1 | 0 |
| + the checker audits every recorded row | 55.0 | **0.1** | 6.0 | 1.0 | 17.7 |
| + the judgement steps leave artefacts too | **73.1** | **0.07** | **0.3** (presence, not quality — §3 B5) | **0.03** | 23.5 |

Plants: with no skipping every mode is perfect (RED — the differences rest on
skipping being real); a blind audit adds nothing over enforcement (RED).

## 5. The proposals, in the order the evidence ranks them

1. **One canonical drill, in the repo.** `FIX_DRILL.md` at the repo root, the
   drill and the laws from the handover's §2–§5; the handover becomes a
   pointer to it. One copy (R-002).
2. **Two pointers where agents actually look.** A five-line pause-point banner
   at the TOP of `open-items.md` replacing the stale "Start at A01" — *taking a
   row? the drill is `FIX_DRILL.md`; your inbox is `scripts/fix_loop.py
   queue`; the agent never closes a row* — and one row in the repo
   `CLAUDE.md`'s map. **Hussain's text**: the banner sits in his governance file.
3. **The tool refuses a missing artefact.** `scripts/fix_loop.py prove`
   refuses unless the row's research note exists and passes
   `r24_conformance.note_conforms`, a declared simulation gate exists where
   the note names one, and the plant and twin differ and pass (already);
   `record` refuses unless the addendum exists, cites the row, and passes
   `verify_citations`.
4. **The checker audits the record.** `HC.fixloop.drill`: for every row with a
   `recorded` event, the artefacts of steps 2–17 are present; a missing one
   reopens the row as rework. In SHADOW first, under H68.
5. **The judgement steps leave artefacts.** The research note's template
   gains four required sections — the R4 route with file and quote, the
   named gap, the reconciliation, the HALT classification — checked for
   presence by the same conformance pin. **Stated with its limit**: this
   removes the skip, not a wrong judgement.
6. **The floor is a reader.** The residual wrong-gap rate is set by who reads
   the reasoning: the capped sitting (R-GOV), and an independent validator
   (CL-94) — Hussain's decision how.

## 6. Agreement

**Agreement:** the three legs agree on the ordering — the literature says
enforce at the point of action and audit the record, and that position and
pause points decide whether prose is read; the record shows prose skipped
while loaded and every defect caught by mechanism; the simulation ranks the
modes the same way. **Where they disagree, the finding:** the simulation says
judgement artefacts all but remove wrong gaps, and the contrary literature
(Urbach, Haddon-Cave) says a present artefact is not a sound judgement — so
the last proposal is not a mechanism at all but a reader, and the drill's
default-ness ends where judgement begins.
