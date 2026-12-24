---
name: stop-condition-method
description: How to set a threshold, a stop condition or a target, plant bugs to measure a rate, or publish any measured rate (coverage, false PASS, false FAIL, slip-through). Use BEFORE writing a stop condition, a "success if X%" line, a project metric, a mutation or planted-bug measurement plan, or a public number with a percentage; and whenever someone proposes a threshold from the middle number of a small sample. The method is permanent; the numbers are versioned.
---

# Stop conditions and published rates

The **method** below is permanent. The **numbers** are not: each bar is versioned and dated,
and tightens as data grows.

## The five rules

1. **Judge by the edge of the interval, never the middle number.** Use the Wilson 95%
   interval. A bar that sits inside the interval cannot decide anything. Example: 10 of 100 →
   5.5–17.4%; "below 12%" is undecidable from it.
   - Safety claims (false PASS, wrong results slipping through a check): the **upper** bound
     must clear the bar. Doubt counts against you.
   - Progress claims (coverage): the **lower** bound must clear the bar.
2. **Fix the sample size and the mix before measuring.** Size the sample for the bound rule 1
   judges by. With 0 failures in n cases, the Wilson 95% upper bound is 3.84 / (n + 3.84),
   about 3.84/n: 0 of 100 → 3.7%; 0 of 300 → 1.3%; "under 1%" needs ~385 cases; "under 1 in
   1,000" needs ~3,850. (The familiar rule of three, ~3/n, is a one-sided estimate and gives
   smaller numbers — 300 for 1%, 3,000 for 0.1% — that do not clear a Wilson upper-bound bar.
   Use it for a first guess, never to size a run judged by rule 1.)
3. **Write the condition before the measurement.** A bar set after seeing the result moves
   without anyone noticing.
4. **Publish the result either way**, with n, the interval and the date.
5. **Every change to a bar is versioned and dated.** Never overwrite the old bar; add the new
   one below it.

## Planted bugs: the mix decides the honesty

- Write the categories down before planting. Minimum: edge cases (empty, NaN, zero),
  off-by-one, wrong constant, **plausible formula variant** (e.g. sample vs population
  variance).
- Mechanical bugs (`+`→`-`) are almost always caught by self-tests. A set made only of them
  gives a beautiful rate that means nothing. The bugs that slip through are the ones that
  **look right**, and those are the ones an AI rewriter shares with the AI that wrote the
  reference it is checked against.
- Every real bug you meet goes into the set: the known-bad corpus, bugs reviewers caught,
  user reports.
- Report **by category** as well as overall. Small categories have wide intervals (0 of 20
  still allows ~16%), so the overall number decides and the categories are shown, never
  hidden.
- Every published number says "for this mix of mistakes", never "for all mistakes".

## Keeping the bars (versioned)

Keep one table of live bars. The row below shows the shape only; it is an example, not a
bar this project has set.

| bar | value | since | sample |
|---|---|---|---|
| *(example)* wrong results slipping through a check | upper bound < X% overall; per-category reported | v1, YYYY-MM-DD | ≥100 planted bugs, categories written first; grow to 300+ |

When a bar trips: say so publicly and narrow the claim to what still holds.

## Before you claim

- Compute the interval; don't eyeball it. Check your calculator against a known result
  (10 of 100 must give 5.5–17.4%).
- Research claims backing a method (the coupling effect, mutants vs real faults) are
  UNCHECKED until read at the source and filed with a link, a short quote and the date.

---

Origin: public rewrite of the maintainers' private skill `stop-condition-method` (private SKILL.md md5 `bfb916b04ad86f420b3a1c7bdc833dd8` at copy, 2026-12-24).
