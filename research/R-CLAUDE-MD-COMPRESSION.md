# R-CLAUDE-MD-COMPRESSION: cutting CLAUDE.md's size and jargon while keeping comprehension

*Research only, 2026-11-12, written by a fork of amos-assistant. Nothing in CLAUDE.md was changed.
A rewrite of CLAUDE.md is Hussain's governance act: the file says it was "the last wholesale
rewrite". Request: "before we move the pointers out, let's take the unnecessary jargon out. look
into cave man language and how well an LLM can read and understand it and how much efficiency it
gives us". Widened by his scope correction: "caveman is just an example. the research has to be
open ended with this just as a lead".*

## 1. Question

What is the best combination of methods to shrink what every session loads from CLAUDE.md
(about 186 KB, ~45k tokens), and strip its jargon, without losing how reliably a model obeys its
rules?

## 2. Families surveyed, graded

The grades follow this estate's scale. A source marked "from memory" was not re-read for this
note; a build that relies on it should fetch it first.

| # | Family | Source (grade) | What it predicts for CLAUDE.md |
|---|---|---|---|
| F1 | Plain-language trimming | Anthropic, Claude Code memory docs, "be specific", use structure, keep it concise (B, from memory); plain-language practice | Moderate saving and low risk, because negations and scope words stay. |
| F2 | Structured format: rule IDs, one-line statements, an expandable detail section, key-value tables | Anthropic prompt-engineering guidance on clear structure and XML/section tags (B, from memory) | Large saving. Rules become addressable (cite "R4.4"), and detail and history move below the rule. Risk: a cut rule line can lose a scope word if written carelessly. |
| F3 | Deduplication: one canonical definition, referenced elsewhere | Estate evidence: CLAUDE.md's own restructure note ("every restatement is a copy that drifts") (D) | Saves where text is restated, such as the pointer tables repeating "read the note before trusting", and reduces drift. |
| F4 | Glossary-backed abbreviations | General documentation practice (C) | Small saving. A reader without the glossary in view misreads, and a different vendor's model has no key. |
| F5 | Learned or automatic compression (LLMLingua, LongLLMLingua, LLMLingua-2, Selective Context) | Jiang et al. 2023 EMNLP; Jiang et al. 2024 ACL; Pan et al. 2024; Li et al. 2023 EMNLP (B, from memory) | Up to ~20x on reasoning and in-context-learning benchmarks when the question is known. CLAUDE.md is read before any question is known, the unfavourable case, and losses concentrate in exact detail. The output is not human-readable and is regenerated per version, so unfit for a governed, append-only document. |
| F6 | Telegraphic ("caveman") | Blog and social posts (C); no controlled comprehension study found | Large byte saving. The negation weakness of language models (Kassner & Schütze 2020 ACL; Truong et al. 2023, "not naysayers") (B, from memory) predicts loss exactly on short negations. |
| F7 | Move rarely-needed text behind on-demand lookup (progressive disclosure): skills, tools, `@`-imports, hooks | Anthropic Claude Code: skills load their body only when invoked; tools return text on demand; hooks inject context at events (A, the mechanisms in use in this estate today). `@`-imports are loaded at start, so they **save nothing** (B, from memory). | The largest saving. The cost is that a session must know to look, which is covered by a lookup tool, the start hook and a pointer row. |
| F8 | Split rules from explanation and history | Anthropic context-engineering guidance on keeping context lean and high-signal (B, from memory); the estate's own "four-way split" of state | Rules stay in context; history and "why" move to an on-demand file. Pairs naturally with F2 and F7. |
| F9 | Example-driven rules | Few-shot practice (B) | Improves compliance on ambiguous rules but adds bytes. Use sparingly, for the 2-3 rules most often misread. |

## 3. Measurement

**Pieces taken from CLAUDE.md** (texts and versions in the fork's scratchpad folder `cmp/`): s1 is
R4, a standing rule with exceptions; s2 is the Cost section; s3 is three pointer-table rows; s4 is
one dated correction.

**Versions:** ORIGINAL; PLAIN-TRIMMED (F1); CAVEMAN (F6); STRUCTURED (F2 + F8: rule IDs and one-line
rules, with the "why" and history in a detail line, paths and negations kept in full). The
glossary-backed abbreviation (F4) was not written out separately. Its saving is a few percent over
plain-trim, and it inherits caveman's key problem.

**Size.** Characters were counted exactly. Tokens are estimated at about 4 characters each,
because no Claude tokenizer is installed. That flatters CAVEMAN, whose symbols and abbreviations
cost more tokens per character.

| Piece | Original | Plain-trimmed | Caveman | Structured |
|---|---|---|---|---|
| s1 R4 | 2,642 | 1,600 | 894 | ~1,350 |
| s2 Cost | 3,056 | 2,405 | 1,296 | ~1,750 |
| s3 pointers | 2,632 | 2,074 | 1,298 | ~1,000 |
| s4 correction | 692 | 591 | 360 | 591 |
| **Total** | **9,022** | **6,670 (−26%)** | **3,848 (−57%)** | **4,355 (−52%)** |

**Comprehension.** 30 questions were written with known answers from the originals, weighted to
the hard cases: 12 negations, 4 exceptions, 6 numbers, 3 paths, 3 rules and 2 orderings. The
question set is in `cmp/qs.py`.

- **Pre-registered criterion:** a version is acceptable only if its hard-case accuracy (25
  questions) is no more than 1 below ORIGINAL's, with separate readers each shown only one version.
- **Not run:** this fork may not start sub-agents, and a `claude -p` reader launch was refused by
  the permission classifier earlier this week. **The criterion is UNMEASURED for every version.**
- **The proxy that was run:** does each version still contain the fact that answers each
  question? Results: ORIGINAL 27/30, PLAIN 30/30, CAVEMAN 29/30, STRUCTURED 26/30. Every miss,
  ORIGINAL's included, was the proxy's own matching (different case, a line break, a paraphrase
  such as "bounds no error"), not lost meaning. That shows the proxy is unfit to rank the styles,
  which is itself a finding: **only a reader test can decide this**.

## 4. Break test (a line-by-line read)

1. **CAVEMAN loses meaning where the rules live.**
   - Full paths became bare names (`rules.py`, `fault_intake.py`). They are ambiguous in this
     estate, and they break `tests/test_claude_md_makes_no_stale_claims.py` and any lookup.
   - Abbreviations have no key (SH, add, transcr, strats, comm).
   - Arrows stand in for verbs: "→" could mean raises, returns or becomes, and "June decision →
     80bps" hides a real inconsistency (point 5).
   - Connectives that carry scope are dropped ("rather than reverting", "only correct at one
     notional", "deliberately").
   - The "why" behind each rule is cut.
2. **STRUCTURED keeps every negation, number and path**, and makes rules citable ("R4.4").
   Its risk is in authoring: the one-line rule must carry the scope word, or the meaning moves into
   a detail line a reader may skip.
   - In s3 the STRUCTURED rows deliberately drop secondary detail (the P0 alarm name,
     `HC.daemon_code`). Whether a row should keep it is a per-row judgement, and the reader test is
     the check.
3. **PLAIN-TRIMMED keeps everything and reads best for a person.** Hussain reads this file. It
   saves the least.
4. **Learned compression (F5) is unfit here.** The output is not human-readable or reviewable, it
   cannot be append-only or dated-corrected, and it is weakest on exact detail before a question
   is known.
5. **Found while trimming, out of scope:** the Cost section contradicts itself. It says the
   undated-scalar test asserts "a June-dated decision resolves to the 80bps that applied then",
   but its own table gives BTC-USD/kraken v1 at **40 bps** for 2026-05-31 → 2026-07-31. Read the
   test before correcting CLAUDE.md by dated note. This is worth a fault-door row.

## 5. Whole-file effect

The file is about 23 KB of core (~6k tokens) and about 163 KB of dated pointer tables (~39k
tokens). The table applies the measured ratios.

| Plan | Loaded per session (est. tokens) |
|---|---|
| As is | ~45k |
| Plain-trim everything | ~34k |
| Caveman everything (an upper bound, with section 4's risks) | ~19k |
| Structured everything | ~22k |
| F7: pointers to on-demand lookup, core as is | ~6k |
| **F7 + F8 + F2 core: pointers on demand; core = structured rules; why and history in an on-demand file** | **~3k** |
| F7 + caveman core | ~2.5k |

**Moving text behind on-demand lookup dominates every wording change.** Once it is done, the
difference between the best wording and caveman on the core is about 500 tokens. That is not worth
caveman's risk on the negations.

## 6. Recommended combination

1. **F7, progressive disclosure, first.** Move the 128 pointer tables, word for word and still
   append-only, to a pointer file. Answer "where does X live?" with a lookup tool (a `tools/`
   script, or a skill whose body loads on demand). CLAUDE.md keeps one pointer row and the start
   hook names the tool. Do not use `@`-imports for this: they load at start and save nothing.
2. **F8 + F2 for the core.** Rules become IDs with one-line statements that carry every negation,
   scope word, number, path and ruling citation (for example "R4.4 A declared gap explains the
   ABSENCE of a measurement, NEVER its VALUE"). Each rule's "why", paid-for story and dated history
   moves to an explanations file read on demand, linked by the rule ID. Rules quoted from Hussain
   stay verbatim; the "Carry verbatim into every handover" rules must not be paraphrased.
3. **F3 deduplication** across both files: one canonical definition, referenced elsewhere.
4. **F1 plain-trim** wherever text stays in prose.
5. **F9** only for the 2-3 rules most often misread, as one short example each.
6. **Do not use:** caveman (F6) or glossary abbreviations (F4) on any rule; learned compression
   (F5) anywhere in this governed file.
7. **Never compress:** text quoted from Hussain, negations and scope words, numbers with units and
   dates, full backticked paths, test names, ruling and addendum ids.
8. **Before any rewrite:**
   - run the 30-question reader test, with separate readers on ORIGINAL vs STRUCTURED vs
     PLAIN-TRIMMED, against the pre-registered criterion;
   - add a check that every rule ID and every quoted ruling in the old file maps to the new one;
   - re-run `tests/test_claude_md_makes_no_stale_claims.py`, extended to the pointer and
     explanations files;
   - do it as a dated restructure under Hussain's ruling, not a silent rewrite (the file's own
     rule).

## 7. Limits

- The comprehension leg was not run; every criterion reads UNMEASURED.
- Tokens are estimated from characters.
- Four sample pieces only.
- The literature is cited from memory (grade B) and was not re-fetched.
- The structured sizes for s1-s3 are from this fork's drafts; another author's structuring will
  differ.


*Dated correction, 2026-11-12 (session amos-assistant):* the "Cost section contradicts itself" finding above is WITHDRAWN. The limitation paragraph's "80bps that applied then" for a June-dated decision is the ROUND TRIP (v1: 40 bps a side, twice), the same unit as the 160.0 round-trip scalar it is compared with; the table gives per-side figures. Checked against CLAUDE.md lines 300-309 and the schedule table. No fault was logged.
