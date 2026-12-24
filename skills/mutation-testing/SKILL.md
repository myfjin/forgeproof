---
name: mutation-testing
description: Prove a test suite actually tests something by killing mutants — gut a function, re-run the test, and see whether it notices. Use BEFORE trusting any test, suite, gate, hook, linter or verification script; whenever you are about to say "the tests pass", "it's covered", "the check is green", or "verified"; whenever you write or modify a test; and whenever you accept a green report from another agent or reviewer. A suite that passes against gutted code is decoration, and a green run is a claim about the SUITE, not about the code.
---

# Mutation testing — killing the mutant is the proof

## The law

> **A passing test is a claim about the test until a mutant kills it.**

Green means "nothing in this suite objected." It does not mean "this code is right." The only
evidence that a test tests anything is that it goes RED when the thing it covers is destroyed.

The method is one sentence: **gut a function body, re-run the test, and see whether it notices.**
- Test now fails → **KILLED**. The test was really testing that function.
- Test still passes → **SURVIVOR**. The test is HOLLOW for that function.

## Tools

**Whole-body mutation** replaces each function body with a type default (`return 0`,
`return None`, …) and runs a test command. The interface worth copying: a `--test` argument
that is any shell command exiting 0 when healthy and non-zero when broken (pytest, a bash
verify script, `make check`), and three exit codes: `0` all mutants killed · `1` survivors
exist · `2` could not measure.

If the tool writes mutants into your source file in place, it must not silently start over
state an earlier run left behind — refuse to start, or heal from a parked pristine copy (see
law 5 of the surgical section) — and must check the file's md5 is restored at the end. If it ever reports that the md5 did not match, restore from the backup before doing
anything else.

**Text-exact mutants against named tests** — in this repository, `tools/fg_mutrun.py` (see
`docs/shared-tools.md`). Use it rather than writing a new runner per task:
- Spec = JSON list of `{id, file, old, new, tests, what}`; `old` must occur exactly once.
- It runs CONTROL-BEFORE and CONTROL-AFTER on the union of the tests (a red control-before
  runs no mutant; a red control-after makes every verdict VOID), proves each mutant applied
  (md5 + `git diff` names exactly its file), restores in `finally` and checks the restore.
- KILLED only on pytest rc 1 with a failure in that run's own fresh junit; rc 2/3/4/5 are
  errors (a typo'd node id is rc 4 = `CONTROL-BEFORE RED rc=4 tests=0`, exit 2, never a kill).
- Exit 0 all killed, 1 survivors, 2 could not measure. Read the per-mutant lines and
  `SURVIVORS:`, not the exit code alone. An interrupted run prints what the tree IS; run
  `git status` before anything else.

## When — the "often" half, and the part that gets dropped

Use it, not as a ritual, but at these five moments:

1. **Before saying "verified" about anything with a test behind it.** Including relaying an
   agent's green report — *especially* then.
2. **When you write or change a gate, hook, linter, or check.** The gate that guards you is
   the one nobody attacks.
3. **When a check has never failed.** A check that has been green for weeks is either good or
   vacuous, and those two look identical. (See `gate-redteam`: a quarantine check passed
   trivially for weeks by globbing an empty directory.)
4. **After loosening a filter or a threshold.** The removed set is the evidence, and mutation
   tells you whether the suite could still see it.
5. **Before deleting a "redundant" guard.** See the two-guards trap below.

## The five traps — each one measured, not borrowed

**1. INCONCLUSIVE IS NOT KILLED.** A test that timed out, crashed on its own, or could not
collect is not evidence the test works. Report it as INCONCLUSIVE and never count it. If you
are mutating by hand, hold the same line. A harness that could not measure must never accuse
the code.

**2. ASSERT THE MUTATION APPLIED.** `assert mutant != original`. A substitution that silently
no-ops produces a PASS indistinguishable from a working test. Measured cost: two wrong
conclusions in one session, from a regex naming `_safe_name` when the function was
`_safe_session_id`.

**3. ASSERT THE MUTANT STILL PARSES.** Deleting a line from inside a nested block leaves a
dangling `if` with no body. The mutant dies on SyntaxError, the test fails, and it scores as
KILLED — **a false green in the direction that flatters you.** A mutant that cannot run is not
a result in either direction.

**4. BASELINE FIRST.** Run the test unmutated and require exit 0 before mutating anything.
Every verdict from a run whose baseline was already red is meaningless.

**5. TWO GUARDS, ONE COLUMN — the mutation arm that lies.** When two guards defend overlapping
ground, removing one moves no number, and it reads as redundant. Measured on a
token-accounting script: dropping one de-duplication guard changed the turn count not at all
and silently inflated the tool-result count by 15% — the one column the other guard
structurally cannot see. **Mutate against the column only that guard can see, and read every
output column, not the headline.**

## What a KILLED verdict does NOT license

Five structural limits of whole-body mutation. **These are not bugs and no fix will close
them.** Quote the relevant one whenever you report a mutation result.

**1. It cannot see BRANCH coverage. (Demonstrated.)** A two-branch function with only one
branch tested reports **KILLED** — certifying a half-tested function as covered. Gutting the
whole body removes every path at once, so partial coverage is invisible. Only statement-level
mutation sees it.

**2. The mutant imitates ONE failure mode. (Argued.)** It resembles "the function vanished /
returns the type default". It does **not** resemble wrong arithmetic, an off-by-one, a wrong
constant, swapped branches, wrong argument order, an infinite loop, or a race. So KILLED means
*the test would notice if this function disappeared* — never *the body computes correctly*.

**3. KILLED does not attribute. (Argued.)** It means "some assertion in that process changed".
Any test that fails on function A also marks everything A transitively calls as KILLED,
inflating apparent coverage. A shared setup failure during a mutant run marks unrelated
functions KILLED too.

**4. It observes only the EXIT CODE. (Argued.)** A harness that swallows exceptions, runs
under `-O` (asserts stripped), or exits 0 for unrelated reasons drives every verdict toward
SURVIVOR — that direction at least looks wrong. The inverse is invisible: one non-zero from a
loosely coupled test command marks **every** function KILLED. **Per-function verdicts are only
meaningful when the test command is genuinely scoped to the target.**

**5. The dumb default can COLLIDE with the real body. (Demonstrated.)** `def zero() -> int:
return 0`, genuinely covered by `assert zero() == 0`, reports **SURVIVOR** — the mutant is
semantically identical to the body, so the test passes. Any annotated function whose correct
value on the tested inputs equals its type's default (`0 / 0.0 / False / "" / [] / () / {}`)
is permanently under-reported. The honest verdict is GENERATION-FAILED, not SURVIVOR.

## A guard with no fixture that turns it red is decoration — including one you mandated

Trap 2 above ("assert the mutation applied") was written into a build brief as **mandatory**.
It was implemented as:

```python
if mutant_source == original_bytes.decode("utf-8"):   # ast.unparse output vs RAW file text
```

**Structurally dead.** `ast.unparse` never emits a trailing newline; every real Python file
ends with one — so that condition is `False` for every file, forever. The protective branch
never ran once.

`GENERATION-FAILED: 0` appeared in every run for a whole day, and was read as *"nothing went
wrong"*. It meant *"this counter has never moved."*

**The rule** (the same one `gate-redteam` states about other people's gates): when you require
a guard, require the fixture that turns it RED in the same breath. **A counter reading zero is
a claim that must be earned** — a check that has never fired is either sound or dead, and the
two are indistinguishable from the number alone. Ask of every zero: *has this ever been
non-zero?*

## The tool's inventory is itself a claim

*Found by READING, after two independent red-team rounds and three fix rounds had all failed
to find it.*

A whole-body mutation tool's function lister walked `ast.iter_child_nodes` and recursed only
into `FunctionDef`, `AsyncFunctionDef` and `ClassDef`. **A function defined inside `if` /
`try` / `with` / `for` / `while` was never listed, never mutated, and never appeared in the
table** — not SKIPPED, *absent* — and the run exited **0**.

```
visible                        KILLED                1
KILLED: 1, SURVIVORS: 0, INCONCLUSIVE: 0, GENERATION-FAILED: 0, SKIPPED: 0
exit=0          <- two of three functions silently unmeasured
```

Not hypothetical: across seven safety-hook files, one had 5 functions where the tool saw 4.
The invisible one was the `except ImportError` fallback definition — the safety net that runs
precisely when the normal code path is unavailable. The tool would have certified that file
measured and exited 0.

**Why nobody caught it.** Every round attacked *verdicts* — is this KILLED right, is that
SURVIVOR honest. A missing row has no verdict to be wrong about. **You cannot attack a
function that never appears in the output**, so a fixture-driven round is structurally blind
here, and eight defects across three rounds all came back from the same blind spot. An
end-to-end read found it in one pass.

**The rule, and it reaches past mutation testing:** for any tool that reports per-item
results, **the item list is a claim and must be checked against an independent enumeration.**
Count what the tool reports; count what is actually there by a different method; require the
two to match. Here it is one line —
`[n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]` —
against the tool's own walk.

Ask it of every coverage-shaped instrument you rely on: *how many things does it think exist,
and who counted?* A linter with a file glob, a test runner with a collection rule, a scanner
with a path filter — each has an inventory step nobody attacks, and **an item that is absent
from the report looks exactly like an item that passed.**

**And: behavioural rounds do not substitute for reading the code.** Three fix rounds of
measured, reproduced, genuinely good defect-finding gave a real sense of thoroughness — and
the fail-open hole sat in the twelve lines that decide what gets tested at all. Schedule the
read; it is not the same work as the attack, and neither finds the other's defects.

## The instrument can fake its own strongest pass — the reformat confound

*Five rounds and two independent red-teamers missed it, because every round asked "is this
verdict WRONG" and none asked "was anything MEASURED".*

A tool that builds each mutant with `ast.unparse` over the **whole file** strips comments,
normalises whitespace and restyles quotes in *every* function, not just the target. So any
test that touches the source text — a build-ID check, a lint step, a self-hash,
`inspect.getsource`, a docstring assertion — **fails on every mutant for a reason that has
nothing to do with the gutted function.**

Measured. Three functions, a test that never calls any of them:

```
alpha    KILLED   1
beta     KILLED   1
gamma    KILLED   1
KILLED: 3, SURVIVORS: 0, INCONCLUSIVE: 0, GENERATION-FAILED: 0, SKIPPED: 0
exit=0
```

**Exit 0 with every mutant killed — the strongest pass the tool can emit — and not one
function was measured.** The baseline check does not catch it: the baseline runs against the
*original* file, which still has its comments, so it is green.

This is worse than an ordinary loose-test confound because **the instrument creates it.** A
user who writes a perfectly well-scoped test still gets a fabricated pass, and nothing in the
output hints at it.

**The control, and it is two lines: before mutating, write the file UNMUTATED BUT UNPARSED —
`ast.unparse(ast.parse(original))` — and run the test.** If that fails, reformatting alone
breaks the suite and every verdict in the run is void. Measured, both arms:

| file | tool reports | reformat control | truth |
|---|---|---|---|
| comment-dependent | `KILLED: 3, SURVIVORS: 0, exit=0` | **rc=1 → VOID** | nothing measured |
| ordinary file | `KILLED: 2, SURVIVORS: 0, exit=0` | rc=0 → sound | genuinely all killed |

The two runs are indistinguishable from their tables. Only the control separates them.

**The general rule — for any instrument that MODIFIES its subject to measure it:** the
modification is itself a variable, and it needs a null arm. Ask *what does my tool change
besides the thing I meant to change, and can that alone produce my result?* An all-green run
from a rewriting instrument is the case that most needs a control, not the least — **a
suspiciously total pass is evidence about the instrument before it is evidence about the
code.**

## Mutation testing cannot find a defect in the thing it mutates

*The audit was the author's; the defect was found by a second reader, and no amount of
further mutation would have surfaced it.*

A mutant asks exactly one question: **"does the suite notice if I change this?"** It never
asks **"is the unmutated behaviour correct?"** Those are different questions, and the second
is invisible to the method by construction.

Worked case. A 15-mutant surgical audit of a ForgeProof lens proved the suite was blind in one
region — the "honesty path", the code that reports *could not measure* rather than *your code
is clean*. Eight defences there had no fixture. Seven gates were written, all 15 mutants then
died, every gate right-reason. **The region was now covered and still wrong.**

A design reviewer, deriving expected behaviour from the module's own stated contract *before*
running anything, found that the lens put a parameter whose probes all **aborted with nothing
observed** into the bucket defined as *"every OBSERVED probe matched the clean baseline"*. Two
states — "I measured, this doesn't matter" and "I measured nothing" — emitted
**byte-identical** bucket counts.

The new gates could not have caught it: **they pinned the values that were measured**, and the
wrong behaviour had been measured faithfully. A mutant that re-bins the aborted case changes
only the uncovered combination and survives. Green stayed green.

**The rule:** a mutation result licenses *"this suite is not hollow here"* and nothing more.
Pair it with a reader who derives the expected value **from the contract, before running the
code** — the one check the author of the fixtures structurally cannot perform on themselves,
because their expected values came out of the implementation.

**The tell, so you can catch this without a reviewer:** ask of every expected value you assert
— *did I DERIVE this, or did I RUN it and write down what came out?* Values you ran are
self-consistent by construction. **Marking them measured is honest; treating them as verified
is not.** Say which each one is, in the commit.

## The ceiling — state it every time you report a mutation result

**A green mutant-tested suite still hid four real losses** (measured on a filter change in a
safety hook). Mutation proves a test is not HOLLOW. It says nothing about whether the test
asks the RIGHT QUESTION. The suite killed every mutant and was still blind to what the filter
change actually removed.

So: *"all mutants killed"* is a floor, never a verdict. Pair it with what mutation cannot give
you — for a filter change, **read the removed set**; for a gate, an independent red-team round
(`gate-redteam`); for a count, an identifier stamped by a different layer of the stack.

## When you delegate — put this in the brief, as an imperative

A proof obligation phrased as a conditional does not happen. Measured: *"IF you mutate the
script, assert the mutation applied"* → the agent simply did not mutate, and said so in its
limits section.

Write it as a named imperative with a required result:

> **Run the mutation tool against `<file>` with `<test command>` and paste the table. Report
> the SURVIVOR count. A survivor is a finding, not a failure — report it, do not change the
> test to hide it.**

And the standing line that catches what the brief did not anticipate:

> *If two rules in this brief conflict, follow the one you judge safer and NAME the conflict
> in your report.*

**Roles:** one party builds, a different party verifies, and whoever approves re-runs the
check rather than reading a report. The builder never runs the mutation test on its own build
as the proof of record — that is the `gate-redteam` law: the author must not be the one who
proves it fails.

## Surgical defence-removal — the granularity whole-body mutation cannot reach

*Measured against ForgeProof's guard lens. Result: 7 killed, **8 defences undefended**, 1
killed by the wrong gate.*

Whole-body mutation asks *"would the suite notice if this FUNCTION vanished?"*. For a checker
— a lens, gate, linter, validator — the question that finds real holes is one level finer:
**"would the suite notice if I deleted THIS ONE GUARD?"** A 1,200-line lens has ~15 named
defences inside three functions; whole-body mutation collapses them into three verdicts and
reports KILLED for all of them.

Tool: in this repository, `tools/mutate_guard.py` (a table of
`(id, defence, old_string, new_string, expect, killer)` plus a runner; it generalises). It
implements laws 1, 2, 3 and 5 below; for law 4 it checks its own md5 only, so the `git status`
second witness is yours to run.

**The laws, each of which caught something real:**

1. **`n = src.count(old)`; `n != 1` → SKIPPED → DARK → exit 1.** Not a pass — a defence that
   stopped being reachable. *It caught two bad anchors before a 45-minute run, including a
   comment copied from the wrong file.*
2. **`ast.parse` the mutant.** A mutant that cannot run is not a result in either direction.
3. **A comment-only NULL ARM that MUST SURVIVE.** If it is killed, the suite responds to source
   text and every verdict is VOID. This is the surgical equivalent of the reformat control —
   and surgical editing has **no reformat confound at all**, because it does not restyle the
   untouched file the way `ast.unparse` does.
4. **Verify the restore with your OWN md5, and with a SECOND witness.** `git status` on the
   target is independent of your own hash and of the harness's self-report.
5. **CRASH SAFETY IS NOT OPTIONAL.** An in-place mutation tool that is SIGKILLed leaves the
   target MUTATED. Park a pristine copy and a lock BEFORE the first edit and heal from it on
   the next start. *Measured twice in one session: a tool without that guard stranded a mutant
   in a live tree.* And arm the lock only for runs that actually mutate — a `--dry-run` that
   leaves a lock makes the guard cry wolf, and a guard that cries wolf gets ignored.

## The exit code is a summary line that hides the verdicts

An rc-only runner scores **KILLED** whenever the suite exits non-zero — for *any* reason. So a
mutant can be "killed" by a gate that has nothing to do with the defence it removed, and you
come away reassured that the defence is covered.

**Record the EXPECTED killer per mutant, parse WHICH per-item checks went red, and compare.**
Measured: removing a reachability guard left the gate written for exactly that defence GREEN,
while an unrelated scope check failed. rc alone called it a clean kill.

Three verdict qualities, not one: **RIGHT-REASON · WRONG-REASON · UNSPECIFIED**. Leave the
expectation empty where you do not yet know it and let the run RECORD what actually failed —
storing the observation rather than a guessed verdict is how the mapping gets earned.

**PROVE AT LEAST ONE SURVIVOR BEHAVIOURALLY.** A SURVIVED verdict could be a semantically no-op
mutation. Run the mutated checker against one real fixture and show its OUTPUT change while
the suite stays green. Measured: deleting the guard that records infinite values dropped
`2 Inf observation(s) recorded` to none, and the gate literally named *"lens accepts correct
Inf saturation"* still passed — **because it only asserted the lens does NOT object, and a
lens that never looks never objects.** That is the vacuous-gate shape, and only the
behavioural arm exposes it.

## Where the holes actually were — expect this shape

Every one of the 7 kills sat in the **defect-detection** path. Every one of the 8 survivors sat
in the **honesty** path: scope bookkeeping, degenerate-baseline rejection, the `INCONCLUSIVE`
verdict, and whether a probe that got killed counts as a measurement.

**A suite written by the tool's author tests "does it catch bad input" and does not test "does
it admit when it could not tell."** Aim there first.

## Running the harness is itself an experiment that can go wrong

*Three defects in one run, none in the mutants, the lens, or the suite — all three in HOW the
run was operated and read.*

### 1. An empty log is not a dead run
A run redirected to a file showed **0 bytes** after many minutes. It was read as "it died" and
relaunched — which put **two mutators on the same source file at once.** Both runs void, a
mutant left sitting in the live tree.

**`python3` BLOCK-BUFFERS stdout when it is not a tty.** A run killed before flush writes
nothing at all, however long it worked. An empty log is indistinguishable between: **still
working · dead · alive but buffering.** Three states, one appearance.

- **Fix: `python3 -u`** on any long run whose output you will read while it runs.
- **The discriminating instrument is the process tree, not the log.**
  `ps -eo pid,ppid,etime,args --forest`, sampled 2–3 times. Progress looks like *children
  turning over* — different temp modules, different fixture arguments between samples.
  Not `ps %cpu`: that is a LIFETIME AVERAGE, plausible either way. Sample cumulative `cputime`
  twice and diff. And a parent blocked on a subprocess correctly burns ZERO cpu — no CPU in
  the parent is not absence of work.
- **Before ANY relaunch, prove the old run is gone.** The relaunch, not the misreading, is
  what destroyed the work.

### 2. Your "is one already running?" guard will match itself
After the double run, a guard was added. **It fired with nothing running:**

```bash
pgrep -f mutate_guard.py     # matches the bash -c string that CONTAINS this literal
pgrep -f "[m]utate_guard"    # ALSO fails -- the bracket text is in that same cmdline
```

`pgrep -f` matches the whole command line, and your guard's command line contains the pattern
it is searching for. The `[m]` trick defeats *a grep in a pipeline*, not *a pattern that is a
substring of the searching command itself*.

**Fix — anchor on the EXECUTABLE, never a cmdline substring:**
```bash
pgrep -af "^python3 .*mutate_guard\.py"   # a `bash -c ...` cmdline does not start with python3
```
Prove BOTH arms: silent with no run, matching the real pid while one runs.

The same defect appears as a watchdog that kills the wrong process by cmdline substring. A
process guard asks *which PROGRAM is this*; a cmdline substring answers *which TEXT appears
somewhere*. Different questions that agree most of the time.

### 3. The counter, not the thing counted
`grep -cE "^(PASS|FAIL|INCONCLUSIVE)"` over the suite output returned **0** — for a suite whose
mutation baseline had run GREEN minutes earlier. The emitter prefixes every line with an emoji
(`✅ PASS`), so the anchor could never match. **A zero from a counting instrument is a claim
about the INSTRUMENT until you have seen it non-zero.** Read the emitter; don't re-run a
five-minute suite to interrogate your own regex.

### The common shape
All three: **the instrument reported on itself, or reported nothing, and the silence was read
as a fact about the subject.** Before acting on a quiet result from a long run, ask *what would
this look like if the run were perfectly healthy?* If the answer is "exactly this", find an
instrument that can tell the two apart.

## A watchdog can eat your run — check before launching a long one

A host watchdog that `kill -9`s any python3 process older than 300 s whose **cmdline contains
a given name** destroyed a real mutation run: 0-byte log, mutant stranded. Before any long
mutation run, ask **what on this machine reaps long-lived processes, and does my command line
match it?** Keep the target name out of the cmdline (pass a config file) rather than editing
someone's production safety net.

## A deleted branch can be a no-op because the next line already does it

Trap 5 of the structural limits is about a mutant's REPLACEMENT matching the body. This is the
mirror: the mutant's REMOVAL is invisible because a later line covers the same case.

```python
if isinstance(obj, (list, tuple)):
    if len(obj) == 0:      # <- mutant deleted this branch
        return True
    return all(_is_degenerate(x) for x in obj)   # all([]) is True. Same answer.
```

The mutant SURVIVED and nearly got reported as "a defence the suite cannot see". It was
neither — the branch is **behaviourally dead code**, so no test anywhere could ever kill that
mutant. The honest verdict is GENERATION-FAILED, not SURVIVOR.

**The check, and it costs one run:** before reporting any survivor, apply the mutant and run
the subject against one real fixture. If the OUTPUT is byte-identical, you mutated nothing and
the survival is not evidence. Do this for every survivor you intend to report — a survivor is
the finding, so it is exactly the verdict that must be earned.

**The by-product is worth having too:** a mutant that provably cannot change behaviour has
located dead code. That is a real (small) finding about the subject, just not the one you were
hunting.

## A collection error is not a kill — and a stopped run leaves its mutant behind

- **pytest rc 2 ("N errors" during collection) means the mutant broke IMPORT, not that a test
  caught it.** One mutant was "killed" twice that way: the first version added a dict entry
  that tripped a module-level `assert len(PINNED) == 19`; the second emptied a set that another
  import-time assert rebuilt from a sibling table. Neither tested the guard it was meant to
  remove. **Count only rc 1 (a test FAILED) as a kill; on rc 2, read the error and rewrite the
  mutant to hit the guard's USE site**, not the constant. (The final mutant:
  `if probe in chaos.RACE:` → `if False and …` in the consumer.)
- **A mutation run that is stopped mid-way leaves its last mutant applied in the scratch
  clone.** The next launch then measures a mutant on top of a mutant. Before every launch:
  `git status --short` in the clone must be empty; if it is not, show the diff, then restore.
- **A parity or integration tier cannot see a gate mutant on a machine where the gate never
  fires.** The unit tier killed all 14 there; the live parity tier on a machine where the gate
  did not trip killed 7. Gate mutants need the unit tier or a machine where the gate actually
  trips. Report which tier killed each mutant.

## Pick the target by reading the suite, not its file name

Map each suite to what it actually exercises by reading its source — imports, a subprocess
call, the path it feeds on stdin — never by guessing from file names. A first mapping of
safety-hook suites guessed `tests_x_intent.py → x_intent.py` from the names and was wrong: the
suite drove a different hook through a subprocess. And when one suite covers **two** modules,
mutate each one separately (see the two-guards trap). A name-guessed target is the fastest way
to mutation-test the wrong file and come away reassured.

Related: `gate-redteam` (a gate proven only by its author is decoration; the vacuous-fixture
trap) · `broken-pattern-corpus` (fixture pairs as mutation tests for a checker).

---

Origin: public rewrite of the maintainers' private skill `mutation-testing` (private SKILL.md md5 `30c5b98ff2ee5bd93e61ba85083e0ba0` at copy, 2026-12-24).
