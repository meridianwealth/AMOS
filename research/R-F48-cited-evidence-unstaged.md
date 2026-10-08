# R-F48 — an addendum's cited evidence travels in the same commit, or the commit is refused

*2026-10-08. Cluster `F48-CITED-EVIDENCE-UNSTAGED`: CL-148, tier 3, class K01,
logged by the F45 session (addendum 645). The remedy lives in the ledger's
commit path, `adaptive_apex/governance/ledger_stage.py` and
`tools/stage_ledger.py`. No ruling is taken; one engineering reading is
surfaced in the addendum (§3).*

Grades: **A** peer-reviewed and replicated · **B** practitioner-measured,
self-published by a seller (say what) · **C** marketing or anecdote · **E**
worth pre-registering here.

---

## 1. Station 1 — the row re-measured

Measured 2026-10-08 by `scripts/measure_f48_cited_evidence_history.py`
(output `artifacts/measure_f48_cited_evidence_history.txt`): every ledger
commit — 621 at the scratch run, 622 at the committed rerun, which added one
commit with no absent citation and changed no count below except the
citation-commit total (378 → 379) — with existence judged against **each commit's own tree**,
reading both new addenda and the lines added inside existing blocks.

| The row said | Measured | Outcome |
|---|---|---|
| "102 cited spans named a file absent from that commit; 80 landed in a later commit and 22 never did" | **229 cited spans in 55 of 378 citing commits** (379 at the rerun); 189 landed later, 40 never. The row counted the NEWEST addendum's spans only; a commit carries every new addendum and every note, and 41 of the 229 sit in notes | WIDER — same mechanism, the population the row could not see |
| "The live ledger has 0 UNTRACKED citations today, so the gap is latent" | **false.** Addenda 644 (F42), 647 (F40) and 648 (F43) were committed whole in `ca006f4` — F39's commit, carried by the whole-ledger stager — while **seven code files they cite have never been committed** (`adaptive_apex/research/sim_calibration.py`, `adaptive_apex/series/trusted_series.py`, and five gate and test files), with four research notes and artefacts beside them. No live session owns them (asked: -a1, -eb, -f2, -29) | LIVE — 12 files under 4 addenda (530 also cites one), on this machine's disk only |
| `path_states` "already reads each cited span as CODE, EVIDENCE, UNTRACKED, …" | it judges tracked-ness **only outside the code roots** (`citation_check.py`: `elif rel not in tracked and ps.state == EVIDENCE`), so an untracked file under `adaptive_apex/`, `scripts/` or `tests/` reads CODE — which is why the row read 0. And it reads `.py` spans only: of the 16 cited files on disk and outside git on the live ledger, **7 are `.json` or `.md`** | THE ROW'S OWN POINTER IS BLIND to the live instance |
| cluster note: "the 80 split-commit citations are the population it must not refuse when the code lands in the same push" | the remote-tracking reflog records **3 pushes**; 136 commits are unpushed. "The same push" is not a unit this estate has. Of the 189 later landings, 70 landed in the very next commit; 5 had a push between | RE-SHAPED — the unit is the commit (§3) |
| (not stated) mine or someone else's? | 153 of the 229 sit in addenda the commit's own message names (36 commits); **76 travelled** in someone else's commit (23 commits) — the whole-ledger stager (F21) carries peers' addenda by design, and `ca006f4` is that case | the TRAVELLING half needs its own rule |
| (not stated) a tracked file modified and not staged | over 381 new addenda whose cited files were in the commit, a quote verified only against a LATER version of a cited file in 51, and flipped the citation verdict in **2** | NOT BUILT — a refusal there would be almost all noise |

**Blast radius on the live tree, derived from data:** every backticked
repo-relative path with an extension in the live ledger that is on disk was
read through git: 1,109 tracked, 8 git-ignored, 16 untracked — **every one of the 16 belongs to the
orphaned 644/647/648 or to an addendum then being written (652, since
committed with its files)**. So widening the check from `.py` to every
cited path refuses nothing that is untracked by design.

## 2. Research

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Tufano, Palomba, Bavota, Di Penta, Oliveto, De Lucia & Poshyvanyk 2017, *There and back again: Can you compile that snapshot?*, J. Softw. Evol. Process 29(4) (read from the authors' PDF, cs.wm.edu) | quoted: *"A broken snapshot represents a snapshot from a project's change history that cannot be compiled."*; *"broken snapshots occur in most (96%) of the projects we studied and … they are mainly due to problems related to the resolution of dependencies. On average, only 38% of the change history of project systems is currently successfully compilable."* | a commit is read later on its own, by people who were not there; a snapshot that cannot stand alone is the common case, not the exception. **And its cause is mostly EXTERNAL** — which says the check must not refuse what the committer cannot fix (§3: a missing third-party path; an orphan HEAD already owes) |
| A | Maes-Bermejo, Gallego, Gortázar, Robles & González-Barahona 2022, *Revisiting the building of past snapshots — a replication and reproduction study*, Empirical Software Engineering 27:65 — **CITED AND NOT QUOTED** (the Springer page redirected to a login; the repository page refused the connection) | — | named because it replicates Tufano; it shapes nothing here |
| A | Klein et al. 2014 (PLOS ONE) and Zittrain, Albert & Lessig 2014 (Harv. L. Rev. F.) — quoted from source in research/R-F45-citation-artifacts-path.md §2, not re-read here | *"to integrate the preservation of cited material with the act of citation"* (Zittrain et al.) | the act of citation, for this ledger, is the commit that carries the addendum. F45 pre-registered exactly this step |
| B | Fowler, *Continuous Integration* (martinfowler.com; the author sells consulting through ThoughtWorks) | quoted: *"anyone should be able to bring in a clean machine, check the sources out of the repository, issue a single command, and have a running system"* | the commit is the unit a clean checkout reads. Shapes the reading of "in the commit" as the INDEX, not the disk |
| B | the same source — **argues the other way** | quoted: *"every developer should commit to the mainline every day"*; *"Frequent commits encourage developers to break down their work into small chunks of a few hours each."* | splitting work across commits is good practice; a refusal that stops a session committing in pieces is a cost. Reconciled in §3: split the WORK freely, never the claim from its basis — code first, then the ledger, passes untouched |
| B | Sadowski, Aftandilian, Eagle, Miller-Cushon & Jaspan 2018, *Lessons from Building Static Analysis Tools at Google*, CACM 61(4) — quoted from source in R-F45 §2; re-fetch refused (403) here | *"the analysis should never stop the build for correct code"* | the travelling case: refusing F39's commit for 644/647/648's missing files blocks correct work that is not the committer's. Shapes the NAMED override and the orphan exemption (§3) |
| — | Herzig & Zeller 2013 (MSR) and Johnson, Song, Murphy-Hill & Bowdidge 2013 (ICSE) — CITED AND NOT QUOTED (both servers refused the connection) | — | shapes nothing |

## 3. Reconciling code, vault and research

- **Code:** the citation test (F45) runs before the commit and must let an
  untracked file resolve; `path_states` judges tracked-ness only for
  evidence outside the code roots; the stager (F21/F36/F44) proves the
  ledger's lines and stages the WHOLE file, carrying peers' addenda by
  design. **Vault:** CL-148's row names the gap and the cluster note names
  the population not to refuse. **Research:** preserve at the act of
  citation (A); a snapshot must stand alone, and mostly fails for reasons
  outside the committer's hands (A); a blocking check must not stop correct
  work (B, opposing); commit in small pieces (B, opposing).
- **Why they disagreed:** the row was measured with a reader blind to the
  instance (§1), so "latent" was true of the reader and false of the tree;
  and the note's "same push" assumed a cadence this repository does not
  have.
- **The reconciled rule — `evidence_not_in_commit`:** a carried citation
  (new addendum or note) of a file **on disk, inside the repo, not ignored,
  neither in the index nor among the paths being staged** is refused —
  - **the caller's own:** refused outright; the refusal prints the paths to
    pass. Splitting the work stays free: commit the code first and the ledger
    second, and nothing is refused (Fowler, both quotes);
  - **another session's:** refused unless the caller NAMES the addendum
    (`--allow-unstaged-evidence`), which prints a line for the commit
    message — the travelling claim is then visible in the record rather than
    silent (Sadowski: the committer's own work is correct, so the block is
    the default, not the only door);
  - **a file HEAD already owes** (cited by HEAD's ledger, on disk, in no
    commit): named, never refused — this commit does not create that
    absence (Tufano: do not refuse what the committer cannot fix). Found by
    the live tree on the day: addendum 653 cited F43's orphan by name and the
    first version of this rule held it hostage;
  - **not this check's:** a MISSING file (the citation test's), an IGNORED
    file (no commit can carry it), a tracked file with unstaged edits (2
    verdict flips in 381 addenda).
- **The engineering reading surfaced, not a ruling:** the commit, not the
  push, is the unit, so a ledger-first split of the caller's own work is
  refused at the stager with a one-step remedy. Measured cost on history: 36
  of 378 citing commits would have needed their files passed as paths.
  Revert: drop the `mine` branch of the refusal, keeping the travelling one.

## 4. Break test and simulation — `scripts/mc_f48_cited_evidence.py`

200 worlds per run, each a fresh git repository: a HEAD whose ledger may
already owe an orphan, and a working tree adding 1–4 addenda (mine or a
peer's, named or not) and sometimes a note inside an old block, citing files
of twelve kinds (committed, staged, passed with the ledger, untracked under a
code root, untracked bare basename, untracked `.md`, untracked `.json`,
untracked `.py` outside the code roots, ignored, missing, `../` escape, HEAD's
orphan). Offending kinds are weighted rare, chosen a priori so that every
rule's failure mode has worlds to appear in — the first run used uniform
kinds, 52 of 60 worlds had to refuse, and two plants that err only on a PASS
world scored 1 and 0: **a defect in the harness, found by running it**.

| rule | seed 20261008 (200 worlds, 120 must refuse) | seed 20261009 |
|---|---|---|
| F48 `evidence_not_in_commit` | **0 errors** (GREEN) | 0 errors |
| plant: the stager before F48 | 120 false passes (RED) | 115 |
| plant: the row's pointer, `path_states` UNTRACKED | 99 false passes (RED) — it catches only the `.py` outside the code roots | 92 |
| plant: "in HEAD's tree or refused" | 57 false refusals (RED) — files staged with the ledger | 56 |
| plant: no orphan exemption | 14 false refusals (RED) — the 653 deadlock | 12 |
| plant: judge only the caller's own text | 29 false passes (RED) — the `ca006f4` shape | 35 |

Two runs on the fixed seed are byte-identical. The real leg (`artifacts/mc_f48_cited_evidence.json`)
reads the live tree: HEAD owes 12 files under addenda 530, 644, 647 and 648.
The unit tests are `tests/test_f48_cited_evidence_unstaged.py` (19 collected), against
real temporary repositories.

## 5. What this does NOT close

- **The 12 orphaned files themselves.** Committing another session's work
  unread is not this act's to do; the stager now names them on every stage,
  and the report to Hussain names them.
- **The 40 never-landed citations on history** are mostly third-party paths,
  moved files and scratchpad scripts (the CL-60 shape F24 folded); they are
  the citation test's, and the record stands as written.
- **A tracked file with unstaged edits** is not judged (§1, 2 of 381).

**Agreement:** the legs agree on the mechanism and disagree on one scope,
which the build follows the measurement on. The A sources say the commit is
the act of citation and the snapshot must stand alone; the B opposing
sources say a block must not stop correct work and work should be committed
in pieces; the measurement says the gap is live (12 files), twice as wide as
the row (229 spans, 76 travelling) and invisible to the row's own pointer;
the simulation shows each one-sided rule failing in its own direction while
the reconciled rule makes 0 errors on two seeds. Where the cluster note
asked not to refuse a split landing "in the same push", the measurement
(3 pushes ever) overrules it, and the reading is surfaced rather than taken
silently.
