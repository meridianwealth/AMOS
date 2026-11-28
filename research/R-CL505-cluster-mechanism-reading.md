# R-CL505 — a cluster's mechanism, read against the rows a window is handed

*F27-FAULT-INTAKE, row CL-505. Session adaptive-apex-oneclick-prod-c5,
2026-11-04. Gate: `scripts/mc_cl505_mechanism_reading.py`.*

## §0 Pre-registration (fixed before the gate first ran)

**The gap.** `tools/fold_clusters.py` stores one `mechanism` per cluster,
written once when the cluster is formed. The door
(`adaptive_apex/governance/fault_intake.py` `add_to_cluster`) joins later rows
by appending to `rows` and leaves the text, which is the design: CL-166 rules
that a late sibling belongs in its mechanism's cluster. Nothing records which
rows the text was written for, so `--cluster` and `tools/gen_build_orders.py`
print it as the work's mechanism even where every row it describes has
folded. CL-505's case was F26: it printed CL-116's folded defect, and its one
open row, CL-465, was a different one.

**What the mechanism does that the check does not require (R3).** Every
cluster records the rows its mechanism was written for (`founded_on`). The
views name those rows and say whether they are folded, and print every open
row in its OWN words, read from the register. `--check` lists, without
failing, every cluster whose founding rows have all folded. The door writes
`founded_on` for a new cluster and proves a join never moves it. No reading
decides whether a late row shares the mechanism.

**Adoption rule.** GREEN only if every one of the following holds on both
fixed seeds (11, 505) and on the run day's fresh seed:

- **I1.** The shipped reading equals the history oracle on every planted
  world. The oracle replays the cluster's own history: formation, joins,
  folds, and any rewrite of the mechanism.
- **I2.** Every open row is printed in its own words.
- **I3.** A reading of WRITTEN_FOR_FOLDED never asserts that the mechanism
  does or does not describe the open rows.
- **I4.** The worlds are built through the real door code. `add_cluster`
  writes `founded_on`, `add_to_cluster` leaves it, and the readback matches.
- **I5.** On the live map, every cluster's `founded_on` equals the rows it
  held at its formation commit in git, or at the last rewrite of its
  mechanism text. The live count of WRITTEN_FOR_FOLDED clusters equals the
  oracle's count from git and the register.
- **I6.** The run writes nothing outside the system temp folder.

Each plant must go RED on at least one of I1 to I3:

- **P1 ROWS-AS-FOUNDING:** a reader that assumes the mechanism describes all
  of its rows. This is the pre-fold implicit reading.
- **P2 FOUNDING-ROWS-ONLY:** a view that prints only the founding rows.
- **P3 OVERCLAIM:** this fold's own first draft, which printed "it describes
  none of the open work".
- **P4 STATUS-QUO VIEW:** the pre-fold printer, which prints the mechanism
  alone.

The plants and the shipped code read the same worlds and are judged by the
same oracle.

## §1 The measurement (2026-11-04, HEAD 87d58a96)

Measured on `tools/fold_clusters.py`'s own git history: 130 clusters, with the
rows each held at its first commit.

| quantity | value |
|---|---|
| clusters with open rows | 39 |
| of those, every open row joined after the mechanism was written | 12 |
| of those, some open rows joined later (mixed) | 3 |
| open rows | 79 |
| open rows that joined after their cluster's mechanism | 44 |
| clusters whose mechanism text was rewritten after formation | **0 of 130** |

The twelve clusters: F09, F12, F14, F16, F21, F27, F45, F48, F74, F100, F109
and F131. The live `--check` line names the same twelve, so I5 is reproduced.

**A hand reading (E, one labeller, this session).** For the 15 clusters that
hold late open rows, I compared each late row's Fault cell with the founding
mechanism.

- **About 8 are a different defect.** F12's cost and return algebra against
  "the station is skipped". F14's positional resample against "exceptions
  re-asked with no memory". F16's fill stamp against an oversampled score. F21
  and F100 are related tooling but not the stated defect. F27, F109 and F117.
- **About 7 are true siblings.** F74's standing reds, F96's live-store
  writers, F118's gate-clearing rows. F48 and F45 are the same function class.
  F09 and F131 are related.

So a row that joined later is not the same as a row with a different defect,
and the map alone carries no rule that separates the two. That is why no
reading decides it: only the row text can tell. The first draft of the view
said "it describes none of the open work". That is false for F74, it was
found by printing F74, and it is plant P3.

## §2 The research

| grade | source | finding | used for |
|---|---|---|---|
| A | Fluri, Würsch, Gall, *Do Code and Comments Co-Evolve?*, WCRE 2007 (DOI 10.1109/WCRE.2007.21); extended in Software Quality Journal 17(4), 2009, eight systems | the large majority of comment edits land in the same revision as the code they describe; newly added code is rarely commented | **the opposing source.** Text written beside a thing is usually kept current *when the editor touches both*. That argues for keeping the mechanism and asking writers to update it, not deriving around it. |
| A | Wen, Nagy, Bavota, Lanza, *A Large-Scale Empirical Study on Code-Comment Inconsistencies*, ICPC 2019 (DOI 10.1109/ICPC.2019.00019), the change history of 1,500 Java projects | inconsistencies arise where the described entity changes and the comment is not touched in the same act | the door is that act: it changes the cluster's rows and never opens the text (0 of 130 rewrites) |
| A | Codd, *A Relational Model of Data for Large Shared Data Banks*, CACM 13(6), 1970 | a stored derived or redundant value invites update anomalies | why the per-row text is READ from the register at print time and never copied into the map |
| A | Aranda, Venolia, *The Secret Life of Bugs*, ICSE 2009 (DOI 10.1109/ICSE.2009.5070530) | bug records omit the social and organisational knowledge a person brings; mining the repository alone gives incomplete histories | why no rule decides sameness: the reading hands both texts to a person, as HC-39d requires |

**Reconciled.** The code shows that the door never touches the mechanism (0
of 130). The vault, through CL-166, rules that late siblings join by
mechanism, so the text describing only the founding rows is by design.
Fluri's result, the opposing source, does not apply, because its condition
does not hold: the act that changes the cluster never edits the text. Wen's
result names exactly this case. The fix therefore records the one historical
fact the views lacked, which is which rows the text was written for. That
fact is identity state and cannot drift unless the text is rewritten, and the
dataclass comment obliges whoever rewrites the text to update it. Everything
else is derived at read time (Codd).

**Rejected alternatives.**

- (a) **The door appends the joined row's Fault text to the mechanism.**
  Duplication (Codd). The text would grow without bound, and a later
  correction to the row would leave a stale copy.
- (b) **The door refuses a join whose mechanism differs.** That re-opens
  CL-166 and HC-39d (a tool would decide sameness). The hand reading shows no
  rule from the map alone does it.
- (c) **Derive the founding rows from git at every print.** It takes a minute
  per run, fails in a release export with no history, and would duplicate
  the record the backfill makes once.

## §3 The gate (results)

Record: `artifacts/mc_cl505_mechanism_reading_2026-11-04d.json`. **GREEN: 3
seeds and 4 planted-world plants, plus P6 on the live map.** I4 and its plant
P5 run in `tests/test_cl505_mechanism_reading.py`; see defect (5).

| arm | result |
|---|---|
| seeds 11, 505 and 20261104, 300 worlds each | I1-I3 off on 0 worlds; two 30-world runs identical. The worlds' true readings: 168/174/168 DESCRIBES_OPEN, 27/33/23 WRITTEN_FOR_FOLDED, the rest NO_OPEN_ROWS |
| P1 rows-as-founding | RED: I1 off on 27 worlds, exactly the WRITTEN_FOR_FOLDED worlds |
| P2 founding-rows-only | RED: I2 off on 149 |
| P3 overclaim (the first draft) | RED: I3 off on 27 |
| P4 status-quo view | RED: I2 off on 195 |
| I4, in the test file, seeds 11 and 505, 60 worlds each through the real door | off on 0 |
| P5 join-moves-founding, in the test file | reads off on worlds of seed 11 |
| I5 live map at 4481ef4f | 131 clusters over 212 commits; no disagreement with the history oracle; WRITTEN_FOR_FOLDED is 14 from the tool and 14 from the oracle |
| P6 founded-on-all-rows, on the live map | RED: 63 clusters disagree |
| I6 | hermetic |

The count was 12 at 87d58a96 and 14 here because rows logged that day joined
clusters whose founding rows had folded; the tool and the oracle moved together.

**Four records, kept.** `artifacts/mc_cl505_mechanism_reading_2026-11-04.json`
is a RED run: another session had removed F133's founded_on line from the shared
working copy while repairing the HEAD break below, so I5 read one disagreement.
`artifacts/mc_cl505_mechanism_reading_2026-11-04b.json` is GREEN on the gate as
it stood before the third defect below.
`artifacts/mc_cl505_mechanism_reading_2026-11-04c.json` is GREEN before the
fifth. The `d` record is the gate as landed.

**Defects found by running this, and what changed.**

- **(1) The first draft of the view printed "it describes none of the open
  work".** Printing F74 refuted it: F74's late rows are siblings of its
  mechanism. The head now says only what is known. The draft is P3, and I3 is
  the check that catches it.
- **(2) P5 was added after the first run.** Every plant then went RED, but
  none tested I4, so I4 had no plant that could fail it. P5 is a door whose
  join moves `founded_on` past its own readback.
- **(3) I5 as pre-registered was false for the door's own output.** It required
  `founded_on` to EQUAL the rows at the formation commit. The door writes one
  row at a time, so a draft that forms a cluster and joins a second row in one
  commit leaves a shorter prefix, with nothing wrong. I5 now reads a non-empty
  prefix of the commit's rows as agreement, and anything else as a
  disagreement. This changes the check after seeing a result, so it is stated
  here: it loosens exactly one case, and P6 shows the check can still fail. I5
  had no plant before P6.
- **(4) The build broke HEAD.** This fold's uncommitted `add_cluster` wrote the
  new keyword while the field existed only in this fold's uncommitted
  `tools/fold_clusters.py`. Another session's door run in the shared tree
  carried the line into 0cd79a38, a correct blob by the route's rules, and HEAD
  raised TypeError at import until 4481ef4f. No check saw it. It is logged as
  CL-533, in F21, because the mechanism is the shared tree and the commit route
  rather than this reading.

- **(5) The gate imported the door, which no script but the door's own gate
  may do.** `test_nothing_unattended_can_call_the_door` (HC-39d) read RED at
  4481ef4f, which is this fold's own regression, found by its pre-landing test
  run. The check stands. I4 and P5 moved to the test file, which may import the
  door, and the gate builds its worlds from the history. So the pre-registered
  "built through the real door" now holds for I4 on 60 worlds a seed in the test
  file, rather than for every gate world.

**What was not measured.** The hand reading in §1 has one labeller. It is
evidence that "joined later" and "different defect" are separate properties,
which is why nothing decides between them. It is not a rate to quote.

**Agreement:** the code (0 of 130 mechanism rewrites; the door appends rows
only) and the record (CL-166 rules late joins by mechanism) agree that a
cluster's mechanism describes its founding rows only. The research agrees
that text the changing act never touches goes stale (Wen 2019), and that
the person, not the repository, decides what a row means (Aranda 2009).
