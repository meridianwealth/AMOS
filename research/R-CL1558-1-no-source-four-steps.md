# R-CL1558-1 — is a session registry entry that records no nameSource a declared name? The four steps

Session A15, worktree wt-A15, F252-HANDSOFF-LAUNCHER #3, row CL-1558 (logged this hand from R-CL643-1 section 5). amos-assistant, 2026-12-22: four-step it and build the step-3 recommendation PROVISIONAL; a ruling never parks a build.

The question. `adaptive_apex/governance/session_identity.py` `Entry.generated`: *"An entry recording no source at all is an older registry shape and reads as declared"*. CL-1558 claims this lets a generated name with no recorded source pass the identity reading.

## 1. Step 1 — each option broken alone, on our stores

**Measured 2026-12-22 about 23:00Z, live registry (`~/.claude/sessions`), read-only.** 19 live entries, 17 of them recording a `nameSource`. The two that record none:

| file | name | kind | spare | cwd | what it is |
|---|---|---|---|---|---|
| 49112.json | 1e267e6a | bg | **true** | shared tree | a daemon spare (job-id name; it runs no conversation) |
| 81736.json | **amos-assistant** | bg | false | shared tree | **amos-assistant itself, moved to the background.** Its daemon job record (`~/.claude/jobs/53c69fa0/state.json`) reads `name` amos-assistant, `nameSource` **user**, created 21:58:58Z, timeline *"Checking background session name sources"* |

At 22:05Z a second spare, `76164.json` `ab7af9ff`, was in wt-A14 (R-CL643-1 section 6). **So every source-less live entry on record is either a spare or a NAMED session that was backgrounded.** No source-less entry carries a generated title or a default name, and the claim's exposure (a generated name with no source equal to a board name) has **0** instances on our store. The first gate's Q2 counts (R-CL643-1 section 5) came from a generator that DRAWS source-less titles. That was a modelling choice, not a measurement.

**The options, each broken alone:**
- **N0 — keep it: no recorded source reads as declared, named "source unrecorded".** Tried against the store: the spares never act, and the backgrounded assistant is genuinely declared. Breaks only on an UNMEASURED case: a generated name written with no source. Its residual is bounded by C3 and the tree check, because a generated name is bound to no worktree and holds no hand at `session_binding.check`.
- **N1 — no recorded source reads as generated.** BROKEN by 81736: amos-assistant, backgrounded, would be refused at every claim, commit and close it makes. The defect would move from a hypothetical hole to a measured false refusal of the governance session.
- **N2 — shape rule: source-less is generated unless NO live non-spare entry records a source** (the older registry shape, everywhere at once). BROKEN by the same entry: 17 of 19 record a source, so 81736 would be refused.
- **N3 — source-less is declared only when the board binds that name to the entry's cwd** (O2's vouching, widened to the roles' shared-tree bindings). Tried: 81736 (amos-assistant, shared tree, bound there by role) passes; the spares do not, and they never act. BROKEN on reach: the start hooks read `Entry.declared` without the board (`declared()`, `shell_law`), so a backgrounded, source-less named session would lose its name at its next start, unless every hook reader also read the board. That widens the change to five hooks for no measured case.

Left for step 3: N0 (keep, with the meaning corrected) and N3. N1 and N2 are broken by a measured false refusal.

## 2. Step 2 — sources, raw, quoted verbatim, graded

All re-fetched raw with curl on 2026-12-22. HTML was stripped and each quote checked as a verbatim substring (method and hashes as in R-CL643-1's dated note of 22:25Z). No abstract is used.

| Grade | # | Source | Verbatim, as used |
|---|---|---|---|
| B | S1 | Claude Code Sessions, https://code.claude.com/docs/en/sessions, raw sha256 061131efb02dc854 (grade B: the vendor documenting its own product; it sells Claude Code). **Argues the other way:** generated names are ordinary and documented, so a source-less entry COULD carry one | *"Generated title: if you don't name a session, Claude Code generates a session title for it."* |
| B | S2 | Claude Code Agent view, https://code.claude.com/docs/en/agent-view, raw sha256 61f38512669b7cb2 (grade B, same interest) | *"When you background a named session, Claude Code lists it once."* (version history, v2.1.246). On the job record: *"are not a stable interface."* |
| — | S3 | any document of `nameSource` | **none found**: not on S1, S2 or the CLI reference (R-CL643-1 step 2). The registry field and the reason it is sometimes absent are undocumented. |

**What they settle.** S2 confirms the measured case: a named session moved to the background keeps its name, and the registry entry 81736 shows that entry recording no source. S1 keeps the opposite open: a generated title is a normal thing, and nothing documented says it always carries a source. Neither settles whether the registry ever writes a GENERATED name with no source. That stays UNMEASURED. The job record would settle it for background sessions (it says `user` for 81736), but S2 says it is *"not a stable interface"*.

## 3. Step 3 — refined, and the recommendation

~~**RECOMMENDATION: N0+.** Keep a source-less entry declared, as today, and add one guard on the claim, commit and close routes: **a source-less entry whose name is a BOARD name (an engineering binding) is declared there only when its cwd is that name's bound worktree.** It is the same vouching rule as R-CL643-1's O2, applied to the no-source case.~~ **RECOMMENDATION, corrected 2026-12-22 about 23:45Z: N0.** A source-less entry stays declared, and no guard is added. The guard struck here was built at 31c7713f and WITHDRAWN at 1a16000f (see the dated correction at the end). Correct the docstring's reason: the measured source-less entries are daemon spares and NAMED sessions moved to the background (S2; 81736), not "an older registry shape".

**Why:**
- N1 and N2 refuse amos-assistant in the background (measured), so the cure would be worse than a hole that has never been seen.
- The guard closes the claim's exposure where a hand exists. A board name can hold a hand only in its bound tree, and a generated name equal to a board name would also have to start in that worktree, where C3 refuses it beside the real builder.
- It does not touch the hooks (N3's breakage): the start hooks keep reading the registry as they do today.
- The shared tree's roles are not board names in the engineering map, so the backgrounded assistant is unaffected.

**What could make it wrong (step 4):**
- (a) a declared, backgrounded, source-less session (a board name in its bound tree, or a role in the shared tree) is REFUSED;
- (b) a source-less generated name equal to a board name, outside that name's bound tree, is ALLOWED.

Bars, a priori: **0** on both for N0+, on seeds 1558 and 20261222 and one fresh seed. N1 must be RED on (a) and N0 RED on (b).

**Residual, stated:** a source-less generated name equal to a board name that starts INSIDE that name's bound tree while no other session is there passes. That needs a generated name to equal `A<k>` exactly, and the documented generators (S1: a summary title or `<dir>-<2 chars>`) do not produce one.

## 4. Step 4 — pre-registration (committed before its gate exists)

**Gate:** `scripts/mc_cl1558_no_source.py`, committed ALONE after this section. It has an R24 literal (`same_path`, `seeds`) and imports no estate module. Its arms are pure functions over one route outcome (declared, then CL-656):
- `n0`: today's rule; source-less is declared;
- `n1`: source-less is generated;
- `n0p`: n0, but a source-less entry bearing a board name is declared only when its cwd is that name's bound tree.

**Worlds.** 400 per seed. Board names `A1..A15`, each bound to `wt-A<k>`; the roles `amos-assistant` and `live-review` are in the shared tree. Generators, each a priori:
- J1, a backgrounded named session with no source: a board name in its bound tree, or a role in the shared tree;
- J2, a source-less generated name equal to a board name, in the shared tree or another worktree;
- J3, a source-less generated title or default name in any tree;
- J4, `"user"`-named builders, one per occupied worktree;
- J5, spares, which never act.

**Questions and bars:**
- **Q1 (a)** J1 acts REFUSED: n0p **0**, n1 **> 0**.
- **Q2 (b)** J2 acts ALLOWED: n0p **0**, n0 **> 0**.
- **Q3** J3 acts ALLOWED: reported only. Such a name holds no hand, and the tree check refuses it.

**Seeds:** 1558 and 20261222 fixed, plus one fresh seed from `secrets.randbits(32)`, printed. **GREEN** means n0p meets Q1 and Q2 on all three seeds and both contrasts are RED on every seed; otherwise VOID. **Material:** any n0p bar missed means the recommendation falls.

## 5. Results (gate 9ac331e8, as pre-registered at 12fdd9ff)

**Simulation leg:** scripts/mc_cl1558_no_source.py (R24 literal; record `artifacts/mc_cl1558/run_9ac331e8.json`, sha256 9bce17de4da04fc4; console `artifacts/mc_cl1558/run_9ac331e8.out`). Seeds 1558, 20261222 and the fresh seed 2723573670, 400 worlds each.

| seed | arm | Q1 refused / backgrounded declared | Q2 allowed / out-of-tree source-less board names | Q3 allowed / source-less titles |
|---|---|---|---|---|
| 1558 | n0 | 0 / 1562 | **279 / 417** | 431 / 612 |
| 1558 | n1 | **1562 / 1562** | 0 / 417 | 0 / 612 |
| 1558 | n0p | **0** / 1562 | **0** / 417 | 431 / 612 |
| 20261222 | n0 | 0 / 1636 | **245 / 395** | 418 / 594 |
| 20261222 | n1 | **1636 / 1636** | 0 / 395 | 0 / 594 |
| 20261222 | n0p | **0** / 1636 | **0** / 395 | 418 / 594 |
| 2723573670 | n0 | 0 / 1593 | **256 / 431** | 438 / 592 |
| 2723573670 | n1 | **1593 / 1593** | 0 / 431 | 0 / 592 |
| 2723573670 | n0p | **0** / 1593 | **0** / 431 | 438 / 592 |

**Verdict: GREEN, read against section 4.**
- N0+ refuses no backgrounded declared session and allows no out-of-tree source-less board name, on every seed.
- n1 refuses every backgrounded declared session. That is the measured amos-assistant case, at scale.
- n0 allows 245 to 279 out-of-tree board-name acts. The n0 J2 acts not counted there were refused by CL-656, because a live namesake held the name.

Q3 (source-less titles, which no binding holds) is allowed identically under n0 and n0p. Such a name holds no hand, and the tree check refuses its acts.

**Agreement:** the three legs agree on refusing neither the spares (they never act) nor the backgrounded named sessions:
- the store: 81736 is amos-assistant, and its job record reads `user`;
- the vendor: a named session moved to the background keeps its name (S2);
- the simulation: n1 refuses 100% of them.

The legs DISAGREE on whether a source-less generated name exists at all. The store has none, the vendor is silent, and the simulation assumes it does. N0+ is chosen because it costs nothing on the measured cases and closes the assumed case where a hand exists.

*Dated correction, 2026-12-22 about 23:45Z (session A15): **N0+ is WITHDRAWN; the recommendation is now N0.** Step 3's claim "the shared tree's roles are not board names in the engineering map" was FALSE. The board binds `amos-assistant` to `wt-amos-assistant` as an engineering binding. Its backgrounded session (81736) started in the shared tree, so N0+ (built at 31c7713f) refused amos-assistant at `close_queue.py submit` and `assignments.py report`, about 23:05-23:15Z, with the text *"has no name set (registry nameSource None)"*. The simulation's J1 placed every backgrounded session in its bound tree or the shared tree with no binding, so it could not see this case. That is a generator that missed the measured world, which step 1 had in hand (81736 in the shared tree), but whose BINDING was never read (R4 step 4, the consumer, skipped). Withdrawn at 1a16000f, with the regression plant `tests/test_cl1558_no_source.py::test_plant_a_source_less_board_name_outside_its_bound_tree_holds_nothing`, now asserting that the 81736 shape ACTS. The question for Hussain stays CL-1558, now with N0 recommended and the hypothetical exposure unguarded.*
