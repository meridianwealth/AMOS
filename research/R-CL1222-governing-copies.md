# R-CL1222 — the governing text reads differently in the vault working copy and at vault HEAD, and nothing names it (F238 / CL-1222, session A13, 2026-12-11)

Disposition already on the record: addenda 1676 and 1678 (session amos-assistant, 2026-12-10). The committed
section 3 text governs (CLAUDE.md G1; section 51 is the only amendment route), and the four ARCH-06 amendment
files untracked in vault `03-decisions` are RATIFIED (addenda 245 and 256). Nothing in this note re-asks either.
This note is the build's: the mechanism that names such a disagreement, so the next one does not stand three
months unseen.

## 1. Route (R4)

The defect claim, with file and quote. Vault `01-architecture/S03-purpose-and-scope.md` line 18 reads
"self-amendment without accountability" in the working copy and "self-amendment" at vault HEAD; four files
`03-decisions/ARCH06-Amendment-*.md` exist in the working copy and not at HEAD. Measured on this tree,
2026-12-11, by `governing_copies.compare()` against vault HEAD 14cf0ccdbf56:

    MODIFIED  01-architecture/00-ARCH-06-index.md                         +6 -1
    MODIFIED  01-architecture/S03-purpose-and-scope.md                    +1 -1
    UNTRACKED 03-decisions/ARCH06-Amendment-S10-placement-map-anchor.md   +34
    UNTRACKED 03-decisions/ARCH06-Amendment-S12-S28-graduation-ceiling-note.md +33
    UNTRACKED 03-decisions/ARCH06-Amendment-S35-R-TB-foldback.md          +49
    UNTRACKED 03-decisions/ARCH06-Amendment-derived-computation-layer.md  +49

Step that answered: step 4, who CONSUMES the value. A session and Obsidian read the working copy;
`vault_path.committed_copy` gives a gate a detached checkout of HEAD. Two readers, two texts. Clause (a): the
two owners disagree, and that is the finding. Step 6 (the ledger) answered which copy is right (addenda 1676,
1678), which is the disposition, not the gap.

## 2. Check what exists

`tools/capability_inventory.py --check` for "working copy", "committed_copy", "untracked", "governing_copies".
The one comparator of the two copies is `tools/fold_clusters.register_copies` (CL-890, the same cluster F238):
it compares the fault register's Status cells only. `vault_path.committed_copy` READS HEAD and compares nothing.
No module compares the governing directories. The build extends F238's own idea to the governing text; it does
not duplicate `register_copies` (different files, different unit: whole lines, not cells).

## 3. Differential

* G1: the two copies disagree and no reader names it (the comparison is missing). Evidence for: the S03 edit
  and the four untracked amendments stood from September to 2026-12-09, found only by a human-led audit
  (W01.01); no alert rule, health check or close leg reads vault `01-architecture` against HEAD (grep of
  `adaptive_apex/alerts/rules.py` and `adaptive_apex/health/` for `01-architecture`: no comparator).
* G2: a reader reads the wrong copy (fix the reader, not add a comparator). Evidence against: both readers
  are right for their purpose. A session must see uncommitted work in progress; a gate must read the
  committed record (CL-890's ruling). Moving either reader trades one blind spot for the other.
* G3: the commit route lets a vault edit stand uncommitted. Partly true, but vault edits are made by Obsidian
  and by hand as well as by sessions; no commit route covers a human's editor. A route fix leaves the human
  path open; a comparator sees both.
G1 holds; G3 is the remedy's other half and stays with the session the alert asks.

## 4. Gap (R3)

MISSING: a comparison of the governing text (vault `01-architecture`, `03-decisions`) between the working copy
and HEAD, named somewhere a session will see it. TODAY, in its absence: an edit with no ratification reads as
governing to every session and Obsidian, while gates read the older committed text; a ratified record nobody
committed reads as absent to every committed-copy reader. Neither is said anywhere.

WHAT THE MECHANISM DOES THAT THE CHECK DOES NOT REQUIRE: CL-1222's check is "S03 line 18 and four files". The
mechanism compares every file under both governing directories, in three kinds (MODIFIED, UNTRACKED,
DELETED), sets aside whitespace-only and line-ending-only differences (2026-12-10: `S21-decision-architecture.md`
differed only so, and is not named), keys one alert per STATE of disagreement (vault HEAD plus a fingerprint of
the items) so a standing difference is one alert and a new one is a new alert, and names an unreadable vault as a
diagnostic, never as agreement. It does not say which copy is right: the ledger is the record of ratification
(CLAUDE.md S13 (b)).

## 5. Classification

No money, venue order, universe, compliance decision, section 51 or 46.3 amendment, append-only rewrite or
external send. No number enters a decision path: the alert is P2, routed to a session (ASK_SESSION), and
`50` is the existing component id convention for harness rows. Not a HALT class. The two clerical acts the
disposition leaves (restore S03 line 18 to HEAD's text; commit the four amendment files as they stand) are
vault acts under the recorded disposition, named in the addendum; this build does not perform them.

## 6. Pre-mortem

Assume it failed in a month. (i) It cried wolf: a session's in-progress architecture note sits uncommitted for
an afternoon and the alert fires. Answer: P2, session-routed, once per state; an in-progress edit IS a
disagreement a gate cannot see, so naming it is correct, not noise. (ii) It went silent: git unavailable in the
alert runner's environment, and `compare` returned nothing. Answer: `unread` is carried and the rule returns a
diagnostic line, pinned by `test_a_vault_git_cannot_read_is_named_never_agreement`. (iii) It flapped: the key
changed every evaluation. Answer: the key is HEAD plus a content fingerprint, pinned by
`test_one_state_is_one_key_and_a_new_state_is_a_new_key`. (iv) CRLF churn from Obsidian on Windows named every
file. Answer: `--ignore-cr-at-eol --ignore-all-space`, pinned by the twin.

## 7. Research, graded

| Grade | Source | What it says, at the break |
|---|---|---|
| B | Git project documentation, `git diff` and `git ls-files` (the Git project; sells nothing, but it is the tool's own author describing it, not an independent measurement) | `--ignore-all-space` and `--ignore-cr-at-eol` drop whitespace and CR differences from the comparison; `ls-files --others --exclude-standard` lists untracked files minus ignored ones, `--deleted` lists tracked files missing from the working tree. The mechanism uses exactly these three readings; the twin test measures the whitespace leg on our own bytes rather than trusting the description. |
| A | Aghajani et al., "Software Documentation Issues Unveiled", ICSE 2019 (peer-reviewed; a large empirical taxonomy) | Documentation that is out of date with what it describes is among the most frequent documentation issues found in practice. Supports G1: a second copy that silently diverges is the ordinary failure, not an exotic one. Grade A for the frequency of the failure class; it says nothing about a working-copy-vs-commit comparator specifically. |
| B | Infrastructure-as-code drift detection (HashiCorp Terraform `plan` / drift detection; HashiCorp sells Terraform Cloud, whose paid tier carries scheduled drift detection) | The established practice for "declared state vs actual state" is a scheduled comparison that NAMES drift and leaves reconciliation to an operator, rather than auto-reconciling. Shapes the design: name, never auto-restore. |
| C | "Just commit everything" (common advice in note-taking-with-git guides) | Argues the other way: auto-commit the vault and there is no second copy to compare. Not leaned on. It fails here because an auto-commit would have committed the unratified S03 edit as governing text, which is the exact harm. |

The source that argues the other way is the auto-commit school (C) and, more seriously, G2 in section 3: fix the
reader. Both are answered above; neither removes the need to see the disagreement.

## 8. Reconciliation

Code (what runs): nothing compares the governing copies; `register_copies` does it for register cells only.
Vault (what was ruled): CL-890 established F238's principle (the two copies disagreeing is a finding), and
addenda 1676/1678 dispose this instance. Research: drift is ordinary (A) and is named, not auto-fixed (B).
WHY they disagreed: an unbuilt intent. CL-890 built the comparison for the one register that had bitten, and
the principle was never carried to the governing text.

## 9. Own measurement

Measured on this tree, 2026-12-11, against the live vault (HEAD 14cf0ccdbf56): six disagreements (section 1),
every one already on CL-1222's row: S03 and the four amendments in the row's text, and
`01-architecture/00-ARCH-06-index.md` (+6 -1, an uncommitted dated correction) in the row's dated note of
2026-12-09 (R09 group 6, session A7), measured then as 6 added and 1 changed, the same figures as here. The
mechanism reproduces the audit's hand measurement exactly and names nothing the record does not already carry.
`S21-decision-architecture.md` differs only in whitespace/line endings and is correctly not named.

**Simulation leg (planted run):** tests/test_cl1222_governing_copies.py

No figure, threshold or policy moves, so no Monte Carlo gate is owed (drill step 13). The planted run: a
throwaway git vault with an uncommitted architecture edit and an untracked amendment (RED, both named); the
same vault with whitespace-only, CRLF-only and non-governing-directory changes (GREEN twin, nothing named);
an unreadable vault (named as unread); one state one key, a new state a new key.

## 10. Break-test before adopting

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: not applicable, no
statistical decision. A settled ruling it re-opens: none; it reads 1676/1678's disposition as settled and asks
nothing. An existing module it duplicates: `register_copies`, checked in section 2; different files and unit.

**Agreement:** the code (no comparator for the governing text), the vault record (CL-890's principle; 1676/1678's
disposition) and the research (drift is ordinary and is named, not auto-fixed) agree that the disagreement must
be NAMED and settled against the ledger. They DISAGREE on nothing about the mechanism; the one tension is the C
source's auto-commit, which the record refutes (it would have committed the unratified S03 edit).

## 11. Dated correction, 2026-12-11 (same session): the rule read the live vault; it now reads a record

The first focused run (`tools/suite_time.py focused --scanners`, test-select-4) failed three tests that passed
on HEAD: `tests/test_alerts.py` `test_green_estate_produces_no_candidate`,
`test_tripped_kill_switch_stuck_entry_and_dead_daemon_are_p0`, `test_a_recent_entry_is_not_stuck`. Each built a
clean estate under a temporary root and got a `governing_copies:` P2 from the LIVE vault, because the drafted
rule compared the vault itself whatever `root` it was given. That was a defect of the build, not of the tests:
`alerts/rules.py` declares itself "read from the source records", and `disk_space` (F182 / CL-717) is the
pattern for a rule whose input is machine state: the alerts loop samples and writes a record under `root`
before the rules run, and the rule reads only that record.

The build now follows that pattern. `governing_copies.observe(root, now=...)` compares and writes
`data/health/governing_copies.json` under the estate root, at most every 15 minutes (a priori, the disk
sample's period), keeping the state's first-seen `at` when nothing changed; `scripts/loop_alerts.cycle` calls
it before `rules.evaluate`, and a failure there is a named diagnostic of the cycle. The rule reads the record;
no record is a named absence ("none yet, the alerts loop writes it"), never agreement and never a vault read.
Two tests pin it: `test_plant_the_alerts_loop_record_is_written_then_read_by_the_rule` and
`test_twin_an_estate_with_no_record_is_never_read_against_the_vault` (the latter makes `compare` refuse and
runs `evaluate` on a recordless estate). After the change `tests/test_alerts.py` 30/30 and the CL-1222 file 6/6,
run together.

The drill step skipped (step 23): step 3, CHECK WHAT EXISTS. The inventory was run for the comparison's nouns,
not for how an alert rule takes machine state; `disk_space` was the precedent and was not read before the rule
was drafted.

### Break test F238-WC-HEAD-DISAGREE#1
- attack the check's own claim :: `tests/test_cl1222_governing_copies.py` test_twin_whitespace_line_endings_and_non_governing_files_are_not_disagreement and test_a_vault_git_cannot_read_is_named_never_agreement (re-padded table + CRLF and a non-governing file name nothing; an unreadable vault is never agreement)
- include files I did not write :: `py -3.14 -c "from adaptive_apex.governance import governing_copies as g; print(g.compare())"` on the live vault, HEAD 14cf0ccdbf56: every file under 01-architecture and 03-decisions, none written by this session; six named, S21's formatting-only difference not named (section 9)
- vary the world size :: `tests/test_cl1222_governing_copies.py` (a four-file throwaway vault) against the live vault in section 9 (both governing directories whole); same verdict shape in both
- try the obvious fix and show it is wrong :: the obvious fix, the rule comparing the vault itself, was the first draft: it failed `tests/test_alerts.py` test_green_estate_produces_no_candidate, test_tripped_kill_switch_stuck_entry_and_dead_daemon_are_p0, test_a_recent_entry_is_not_stuck (section 11); corrected to the record pattern before landing, faaf0272
- run it where I did not write the tests :: `tests/test_alerts.py` 30/30 with the build, and `tools/suite_time.py focused --scanners` 1630 collected, 1629 passed, 1 skipped (addendum 1695)
- reproduce on the unchanged code first :: `git -C "$HOME/Documents/AMOS-vault" diff HEAD -- 01-architecture/S03-purpose-and-scope.md` shows the line 18 difference with no mechanism naming it; the six tests fail on HEAD 1fbc6563 (the module is absent)
- walk it on the AST, not on a string :: NOT PERFORMED, the comparison is git's line diff of prose files; there is no code AST to walk
