# R-EST-15 — the audit act, drafted

**Status:** DRAFT. Read-only grounding performed; no code, no register, no
ledger written. Awaiting acceptance.
**Base:** `9433443` + act 2 (unstaged). Suite 2096 passed, 5 skipped.

**Disposition sought:** §9's — *perform the audit, then rule*. This drafts the
audit and states what each possible outcome would imply, so the ruling has
something to rule on.

---

## 0. **MY ACT-2 FINDING WAS WRONG, AND THE AUDIT'S FIRST JOB IS TO CORRECT IT**

Act 2 reported that R-EST-15's condition is already true and declined to
register it. **That report was wrong.**

The condition, as minted in addendum 78, is a **conjunction on one object**:

> live when an H2 builder passes `signal_value` or `lookback_bars` **into an
> evaluation the `_pipeline_eval` mapping also fills**

I measured the two clauses **separately** — "H2 stamps: yes", "the mapping
fills these: yes" — and read the conjunction off them. That is the wrong
question, and it is the same error class this session has found repeatedly:
checking two conditions independently when the predicate requires both on one
object.

**Measured properly:**

```
H2's builders construct evaluations with `_ev`  (a direct Evaluation constructor)
H2's builders call `_pipeline_eval`             : False
```

`_pipeline_eval` fills only the evaluations it constructs. H2's stamps are on
`_ev`-built evaluations the mapping **never touches**. No evaluation is both
stamped and mapped.

**R-EST-15's condition is FALSE.** It is a genuine `PENDING_TRIGGER` and act 2
should have registered it.

---

## 1. What the audit found while grounding — **the real hazard is wider than H2**

The condition names H2, but the mechanism it guards against is estate-wide and
was found by looking:

```python
    kw.update(extra)          # apex_harness.py, end of _pipeline_eval
    return _ev(r, tick, **kw)
```

**A builder kwarg silently overrides a mapped field. Last write wins, no
warning.** Any builder calling `_pipeline_eval(..., <mapped_field>=value)`
replaces Apex's own computed value with its own, and nothing reports it.

`_pipeline_eval` maps **45** `Evaluation` fields. Every one is override-able.

### The measured extent — two candidates, one real

| site | field | verdict |
|---|---|---|
| `apex_harness.py:332` | `instrument` | **FALSE POSITIVE** — it is `_pipeline_eval`'s own signature (`instrument=None`), not a call |
| `apex_harness_m11.py:2272` | `source_available` | **REAL** |

### The real one, and why it matters

`_b3_2` (line 2229), the builder for **B3-2 — which is SCORED**, calls:

```python
    _pipeline_eval(r, tick, pipeline=pipeline,
                   market_event=_market_event(ts=_iso(tick)),
                   source_available=True)
```

while the mapping computes:

```python
    source_available=(result.source_state != "DOWN"),     # apex_harness.py:419
```

So the builder asserts `True` and **Apex's own source-health verdict is
discarded.**

The mapping's own comment says why that field was mapped carefully:

> It does NOT map `None` to False. "Nobody asked" and "the source is dark" are
> different claims, and B1-1/B1-2 skip every evaluation where
> `source_available` is truthy — so mapping an unobserved source to False
> would hand those two oracles a fabricated outage.

**This is the same defect in the opposite direction**: a fabricated
*availability*. Whether it changes B3-2's verdict is the audit's central
measurement, not something to assert here.

---

## 2. What the audit does

Read-only throughout. Four measurements, each producing a number or a list,
none of them a judgement.

1. **Enumerate every `_pipeline_eval` call passing a mapped field.** Across
   `apex_harness.py` and `apex_harness_m11.py`, by AST rather than regex — the
   regex pass produced one false positive out of two hits, which is a 50%
   error rate on a two-item sample and not good enough to rule on.
2. **For each, determine whether the override CHANGES the value.** A builder
   passing the same value the mapping computes is redundant, not a defect. A
   builder passing a different one is the finding. Measured by running the
   builder with and without the override.
3. **For each that changes the value, determine whether it changes a
   VERDICT.** This is the severity split: an override on a field no scored
   oracle reads is a tidiness problem; one that flips a scored verdict is a
   scenario scoring the builder.
4. **Re-measure R-EST-15's own condition** by the conjunction, and record
   whether any evaluation anywhere is both stamped and mapped.

**No repair is performed.** The audit ends at a table.

## 3. What the audit must NOT do

- **Not repair `kw.update(extra)`.** Ordering it the other way — mapped fields
  winning — would silently change every builder that relies on the override,
  including any that are legitimately compensating for an unmapped field. That
  is a build with its own predictions, not an audit.
- **Not touch B3-2's builder.** Whether that override is a defect is what the
  audit measures; changing it first would destroy the evidence.
- **Not register R-EST-15.** The correction in §0 is a finding for the ruling,
  not an act to take unilaterally.

---

## 4. The dispositions this audit makes rulable

Stated in advance so the ruling has options rather than a recommendation
dressed as a conclusion.

### On R-EST-15 itself

| if the audit confirms | then |
|---|---|
| the condition is FALSE (expected — §0) | **register R-EST-15 as PENDING_TRIGGER**, with the evaluator asserting the conjunction on one object rather than two clauses separately. Act 2's omission is corrected in the same act. |
| the condition is TRUE somewhere | register it as an owed audit, as act 2 assumed, and name the site |

### On the wider hazard

| option | what it costs |
|---|---|
| **(a) Leave `kw.update(extra)` as is; record the overrides.** | The hazard stays; a future builder can override silently. Cheapest, and honest if the audit finds one benign override. |
| **(b) Make the override EXPLICIT** — a builder must pass `override={...}` to replace a mapped field, and a bare kwarg for a mapped field raises. | Every existing override must be found and rewritten. Turns a silent act into a declared one. |
| **(c) Forbid overriding mapped fields entirely.** | Strongest. May break a builder that is compensating for something real, which the audit would surface. |

**My recommendation, offered as one:** (b). *R1 basis: the estate's own
precedent for this shape.* `_INJECTABLE`'s removal ratchet, the
decline-evidence module and `_SCORED_AT`'s pin all take the same form — an act
that was silent and is now declared, with the declaration checked. None of
them forbade the act; each made it visible.

### On B3-2 specifically

Rulable only after measurement 3. If the override changes its verdict, B3-2 is
scoring the builder and the disposition is §46.3's, prediction-first. If it
does not, it is redundant and can be deleted in a tidying act.

---

## 5. Cost

Small. One read-only pass, an AST walk over two files, and one
build-with-and-without comparison per override found — two, on today's count.
No suite risk: nothing is edited.

## 6. What I am NOT doing in this draft

- Not performing the audit. §1's grounding is what was needed to scope it
  honestly, and it already produced one correction and one real finding; the
  full enumeration is the act itself.
- Not correcting act 2's register omission. That is the ruling's to direct.
- Not amending addendum 79 or the act-2 report. **The wrong finding is on the
  record and should stay there** — struck with a dated note when the audit
  lands, per the append-only rule, so the error and its correction are both
  legible.
