# R-F16 — shadowed definitions, and the premise the build order gave me that was false

**Basis: MEASURED** against `ui/apex_v107.html` at commit 65dacd5, with a lexical scanner written for this
and verified two ways: every span it proposes is parsed standalone by `node --check` before anything is
written, and the walker's census is compared cell by cell before and after. Ruled method: research,
break-test the research, then build.

---

## 1. What the row said, and why it could not be taken at face value

Addendum 24 named *"overridden definitions that render nowhere: `function vParts` (line ~3382) and the
first `crew67=function` (~3229) are shadowed by later redefinitions; `adParts()` / `APARTS` are read by
nothing since C2 — a deletion with a source check, one small slot"*.

Two line numbers and a premise. The line numbers had already drifted. The premise — **a later definition
of the same name means the earlier body is dead** — is the part that mattered, and it is **false in this
page**.

## 2. The scan: eleven names, fourteen shadowed definitions

A top-level definition is either `function NAME(` or `NAME=function(` at column 0. Scanning for both:

| Name | definitions | Name | definitions |
|---|---|---|---|
| `buildDrawer` | 2 | `home67` | 3 |
| `chSeries` | 2 | `rules67` | 2 |
| `chartDraw` | 2 | `vParts` | 2 |
| `crew67` | 3 | `vSettings` | 2 |
| `feed67` | 2 | `vStrat` | 3 |
| `gaps67` | 2 | | |

Fourteen definitions are shadowed by a later one. **30,191 characters.** On the row's premise, all
fourteen were dead.

## 3. Break-testing the premise: the sweep refused to parse the file

Deleting all fourteen produced, immediately:

```
ReferenceError: vStrat is not defined
vStrat=(f=>function(){return f()+aisle(['exambar','scheduler']);})(vStrat);
```

That line is a **decorator**. There are twenty-odd of them, in two families — one adding aisle links, one
adding a module header. A decorator **reads** the current value and wraps it, so the earlier definition is
load-bearing even when a still-later plain assignment discards the whole chain: remove it and the wrapper
dereferences a name that no longer exists.

**The corrected criterion:** a definition is dead only if the name is **never read between the end of its
body and the next plain replacement of the same name**. Nothing can have captured it in that window, so
removing it cannot change behaviour.

One refinement on top of that: a mention inside a **comment is not a read**. `vParts` was held alive by a
fix note describing what it renders — prose *about* the function, not a use of it.

**The answer is five, not fourteen:**

| Removable | | Kept — read before its next replacement |
|---|---|---|
| `buildDrawer` declaration | 2,334 | `chSeries`, `chartDraw`, `crew67` decl, `feed67`, `gaps67`, |
| `crew67` assignment | 3,883 | `home67` decl, `rules67`, `vSettings`, `vStrat` decl |
| `home67` assignment | 1,686 | — nine in all, every one of them decorated |
| `vParts` declaration | 1,552 | |
| `vStrat` assignment | 3,133 | |

12,588 characters removed; 17,603 kept because the page decorates on purpose.

## 4. The write-only half

`APARTS` appears three times in the whole file: a B-031 fix note, `let APARTS={}`, and `APARTS=adParts()`
inside the tick. **It is read nowhere.** `adParts` appears twice: its own definition and that one call. So
every tick built a map of every part and discarded it. Both are gone, and the measurement is re-asserted
inside the edit script so a reader that crept in since would abort it.

## 5. What is built beyond the deletion

`verify/dead_code.js` — a gate that carries the corrected criterion, so the class cannot return:

- it lexes the page properly (one function per lexical form, calling each other) because counting braces
  alone gets template placeholders wrong — `${f({a:1})}` closes one brace early, which is what broke the
  first attempt and cut a body short;
- it separates **decorated** from **replaced**, and reports both, so a reader can see that nine shadowed
  definitions are deliberate;
- it ignores comment mentions;
- `--plant` re-introduces the defect and the run **must** go RED. Verified: RED on the plant, GREEN clean.

*What it does that the check does not require:* the row asked for two deletions with a source check. This
finds every one, states why each survivor survives, and fails a future one on sight.

## 6. The proof that nothing observable changed

The walker's census, 20 pages × 5 lenses × 8 finding kinds, run cleanly against the pre-F16 page and
against the post-F16 page with the same served ledger:

```
before: unsourced 507 · staticNums 1078 · toast 19 · nothing 0 · claims 0 · contradictions 0 · headings 174 · overflow 0
after : unsourced 507 · staticNums 1078 · toast 19 · nothing 0 · claims 0 · contradictions 0 · headings 174 · overflow 0
identical: True    cells differing: 0
```

Plus sweep 427/0, audit GREEN, dead_code GREEN, check_contract GREEN at 1.12.0, mc_render GREEN PR1–PR25,
walk GREEN at both widths.

## 7. A defect in my own gate, found while assembling that proof

The first before/after comparison showed differences, and they were not real. **The walker wrote its
census during a `--plant` run**, so the census committed with F13 carried the heading plant's finding, and
any later comparison against it read a planted row as a change. Fixed: a plant run no longer writes the
census. The census is the page's state; a plant is not the page. Filed as **B-091**.

## 8. Limitations, stated

- The criterion is **textual**, not a control-flow analysis. It is sound for this page because every
  definition and every decorator is at top level and evaluated in source order. A name read through a
  computed property, `eval`, or a string would not be seen; none exists here, and the census comparison is
  the backstop.
- `--list` is the honest output. Nine shadowed definitions remain and always will while the page
  decorates; the gate's job is to tell them apart, not to forbid the pattern.
