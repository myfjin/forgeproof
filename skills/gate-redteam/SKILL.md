---
name: gate-redteam
description: The procedure for proving that a gate, hook, linter, verification script, or automated check actually works — by having someone other than its author attack it with known-bad inputs. Use whenever you write or modify a gate/hook/check/validator, whenever you are about to trust one ("the linter will catch that", "the check passed"), whenever someone asks whether a gate is reliable, and BEFORE calling any verification routine "working". Also use before approving another agent's verification work, and whenever you BUILD OR TRUST A FIXTURE, test set, null case, control, or baseline used to prove something works — a fixture whose cases are empty, skipped, or unreachable scores as a pass no matter how broken the checker is. A gate proven only by its author is decoration — that is the measured failure this procedure exists to prevent.
---

# Proving a gate works

This procedure came out of a round in which a reviewer who had not written the gates attacked
six of them and found 12 defects, 11 confirmed by running them.

## The law

> **The person who wrote the gate must not be the person who proves it fails.**

A gate you wrote to catch yourself inherits your blind spots. If you prove it yourself, the
gate inherits your optimism. This is not a courtesy; it is the difference between a gate and a decoration.

And the hard limit, which must be stated whenever this procedure is used: **a gate cannot be
proven to catch failures its author never imagined.** A fixture only proves the gate catches
the failure modes the red team thought of. A gate is trustworthy only after it has survived
several independent red-team fixtures, not one — the same principle as mutation testing: a
test is proven only when a mutant kills it.

## Applies to
Any new gate, hook, linter, verification script, or automated check.

## Step 1 — The author opens a red-team ticket
A brief file next to the gate, `<gate-name>-redteam-brief.md`, containing:
- the gate's name and path
- the root failure it prevents
- the decision rule — when it fires, what it blocks or warns
- at least one known-bad input the author believes it catches
- **what the author suspects but did NOT test** (this is where the red team starts)

## Step 2 — Assign a non-author red-teamer
Never the author. Prefer a different machine or account. Useful angles, in order: a
builder's angle ("how do I get my code through"), an evidence angle (documentation and
proof), an honesty angle (does it ever claim more than it measured).

## Step 3 — The red-teamer designs fixtures
A fixture is a concrete input that makes the gate fail in one of two ways:
- **MISS** — a known-bad input the gate does not catch
- **MIS-FIRE** — a legitimate input the gate wrongly blocks

At least one fixture per gate. **"Looks fine to me" is not acceptable** — the report must state
what was tried and why it held.

## Step 4 — The author EXECUTES the fixtures
Per fixture: **CONFIRMED** (failed as predicted) · **REFUTED** (behaved correctly; explain what
the red-teamer's reasoning missed) · **PARTIAL**. A refuted finding stays in the report — it
is a real result.

> Why execution and not review: in the founding round, the red-teamer reasoned from source and
> got 11 of 12 right. The twelfth was wrong because `"STATE.md"` is a substring of
> `"PROJECT_STATE.md"` — invisible when reading, obvious when running.
> **Reasoning from source is not running it.**

## Step 5 — Fix and re-test IN FULL
Every CONFIRMED finding is fixed, then **all** fixtures re-run, including previously passing
ones. Regression tests are re-run in full, never sampled.

## Step 6 — Second independent round
A different non-author repeats the procedure from scratch, **without reading the first
report**. This catches fixes that are too narrow or that introduce new holes.

> **"WITHOUT READING IT" IS A FILESYSTEM FACT, NOT AN INSTRUCTION.**
> Two reviewer agents ran as the same OS user on the same machine. Staging round 2 in the
> directory that already holds round 1's report puts the answers one `ls` away from the agent
> you are asking to work independently — and you will never know whether it looked, because a
> report that reproduces round 1's findings is exactly what an independent round *should* look
> like. **Stage each round in its OWN directory, name only that path, and never summarise the
> previous round's findings in the brief.** Independence you did not arrange is independence
> you cannot claim. The same applies to any two reviewers sharing a home directory, a repo
> checkout, or a chat channel.

> **AND THE ONE THAT ALMOST GOT PAST ALL OF THAT: THE CODE ITSELF IS THE REPORT.**
>
> Round 1's findings had been written into the fixed code as comments — good practice on its
> own terms: `F2 — CONFIRMED by <reviewer>, <date>. Paired fixture: own summary 1,002 tokens,
> reported 9,002.` Three such blocks, naming the defect, the finder and the fixture numbers.
> **Step 6 requires staging that file for the second reviewer.** The report had been deleted
> from the staging directory and swept for across the whole machine — and was still sitting in
> the instrument, one read away.
>
> **A fix annotated with its finding turns the source file into the red-team report.** The
> better your fix comments, the worse this is. Check the artifact you are about to stage, not
> just the directory you are staging it in.
>
> **The remedy, and why it is not cheating:** stage a **comment-stripped copy**, and *prove* it
> is the same program — comments are absent from the AST entirely, so
> `ast.dump(parse(orig)) == ast.dump(parse(stripped))` (attributes excluded; line numbers are
> the one thing stripping changes and they do not affect behaviour) is an exact equivalence
> proof for comment-only removal. Pin the **stripped** md5 in the brief, keep the annotated
> file as the working source, and give the stripper itself a negative control — mutate the
> stripped source and confirm the same comparison reports a difference, or the proof is a
> checker that cannot go red.
>
> **SWEEP, AND RUN A POSITIVE CONTROL ON THE SWEEP.** Removing the report from the staging
> directory is the easy 10%. Grep the whole machine for a distinctive string from it and expect
> hits you cannot delete: the *other* agent's session transcripts, shared records, outboxes,
> relay logs. Before believing a clean result, **prove the grep finds the report where it does
> exist** — a typo'd pattern returns the same reassuring silence as a clean machine. Then check
> the reviewer's own store directly: a relay log saying "dropped, not addressed" is the relay
> reporting on itself.
> **State the residue you did not remove.** Do not delete another agent's session memory to
> manufacture a cleaner claim — record that a deliberate read remains possible and an
> accidental one does not.

## Step 7 — Honesty pass
A further reviewer — neither the author nor either red-teamer — reads the gate **and both
red-team reports** for one question only: **does the gate ever silently fail OPEN in a way that
lets a false claim reach a human?** This pass produces no fixtures; it judges whether each failure
mode is fail-open or fail-closed and whether that choice is justified.

## Step 8 — Graduation, and where the regress stops
*Added after three rounds in which **every round found defects in the previous round's
fixes**. Without this rule nothing can ever graduate, because any fix is new code and any new
code can be attacked.*

> **A gate graduates when a complete cycle of (author fix → independent red-team → NO NEW
> DEFECTS FOUND → honesty pass) completes WITHOUT PRODUCING NEW CODE. If a red-team round finds
> a defect, the cycle restarts at the fix step — for that defect only.**

Consequences, spelled out so nobody has to re-derive them:
- A round that finds **zero** defects, plus an honesty pass that finds no fail-open path,
  graduates the gate.
- A round that finds **one** defect resets the counter for that gate — but **only the changed
  code is the new target.** Previously verified behaviour does not need re-proof unless the fix
  could have regressed it.
- **Regression suites are required but NOT sufficient.** They prove old behaviour still holds;
  they say nothing about whether the new behaviour is sound. (Measured: a narrow mis-fire fix
  silenced the flagship fixture, and was caught only by re-running everything.)
- Scope the follow-up round **narrowly** to the code that changed. A broad re-attack wastes the
  red-teamer and finds the same things twice.

> **BUT NARROW SCOPING EXCLUDES THE FINDINGS WORTH HAVING — MEASURED.** A round-2 brief was
> scoped to exactly the four changed behaviours, as this step instructs. Twelve fixtures came
> back. Every finding *inside* the scope was refuted or cosmetic. **The one real defect came
> from the single place the red-teamer stepped outside it** — and it flagged that itself:
> outside the brief's four behaviours in the strict sense, but a proven twin of the same
> counting logic.
>
> Narrow scoping is still right — it stops the round re-finding round 1 — but it must carry an
> explicit licence: **"if you find something outside these areas in the same function, report
> it and say so."** Without that line the agent is entitled to stay silent about the only thing
> that mattered. Cost of omitting it: the entire round, minus one volunteered paragraph.

**Until a gate graduates it is OPERATIONAL BUT NOT TRUSTED — use it, do not rely on it.**

## The machine-vacuous fixture — it can fail on the AUTHOR's machine, never on the TARGET's

A fixture can be genuinely discriminating where it was written and **structurally incapable
of failing where the code actually runs.** It passes on both machines, so nothing looks wrong.

Measured: a reviewer on machine A wrote a path-traversal case asserting that no file appeared
at a `PWNED` sentinel under machine A's home directory, and showed a real red proof there. The hook
runs on machine B, where **that home directory does not exist** — so the probe can never be
created and the assertion can never fail. Re-running the suite on machine B with the
containment guard **and** the sanitiser both disabled still printed PASS.

The guard turned out to be fine — but the suite had not shown that. A three-arm test built on
the target machine did:

| arm | outside path leaked? |
|---|---|
| clean (installed bytes) | no |
| sanitiser OFF, guard ON | **no** — the guard alone holds |
| sanitiser OFF, guard OFF | **YES, 394 bytes** — the test can go red |

**Rules.** When someone red-teams code that runs somewhere they cannot reach:
1. **Re-run the suite on the target machine, and mutate there.** A green suite on the author's
   machine is evidence about the author's machine.
2. **Every absolute path in a fixture is a machine assumption.** Probes, sentinels and
   traversal destinations must be built under the test's own temp root, never under a fixed
   home path.
3. **Plant the thing the attack is supposed to find.** A traversal case whose destination holds
   no file passes because there was nothing to leak, not because the guard worked.
4. **Assert that your mutation applied** (`assert mutated != original`). A mutation that
   silently no-ops produces a PASS indistinguishable from a working defence — this cost two
   wrong conclusions in one session, from a regex naming `_safe_name` when the function was
   `_safe_session_id`.
5. **ASSERT THE MUTANT STILL PARSES — `ast.parse(mutant)`.** Deleting a line from inside a
   nested block leaves a dangling `if` with no body. The mutant then dies on a SyntaxError,
   prints nothing, and a harness reading "last line of stdout" sees an empty result — which
   reads as *the arms are the same* if you are not watching, i.e. as a defect in the code under
   test. **A mutant that cannot run is not a result in either direction.** Prefer replacing a
   whole block with a valid statement over deleting lines from inside one, and print rc and
   stderr on any arm that produces no output.
6. **CHECK THE CONTROL ARM FOR *CRASH*, NOT ONLY FOR FAILURES — AND RUN THE TARGET'S OWN
   INTERPRETER.** A runner scored a mutant KILLED on `hit or crashed`, and gated its control
   arm on failure lines alone. On the shipping machine the unmutated gate **already crashed** —
   the system `python3` there lacked two modules that the project's virtualenv provides — so
   `crashed` was True before any mutation. **All five mutants scored KILLED for free**, and the
   report was success-shaped: a baseline md5, five kills, a clean restore. The same five were
   genuinely killed once the venv ran them, so the conclusion survived — but nothing in the
   first run was evidence for it.
   - A control arm is a *fixture*, and every rule above applies to it. Abort the run unless the
     control is clean **on every channel the kill criterion reads.** If `crashed` can kill a
     mutant, a crashing control invalidates the whole matrix.
   - **The interpreter is part of the machine assumption.** `sys.executable` is the runner's
     python, not the target's. A gate that ships behind a venv must be mutated behind it.
   - **A `SyntaxError` PRINTS NO `Traceback` LINE.** A harness classified a mutant as crashed
     via `"Traceback" in out`. A syntax error in the target prints `File "...", line N` / a
     caret / `SyntaxError: ...` and **no `Traceback` header at all**, so a file that could not
     run scored `failures=0 crashed=False`: a clean control, and **all 31 mutants reported
     SURVIVED for free**. The inverse of the crashing-control bug, and just as silent.
   - **A FIXTURE CAN PUT THE PAYLOAD WHERE THE DEFECT CANNOT REACH IT.** Probing a raw-string
     stripper, the fixture was `r#"a "b" unwrap()"#` with an assertion that `unwrap` did not
     leak. It passed **with the fix gutted**: without the fix the first inner quote opened an
     accidental string that blanked `unwrap()` anyway. The payload has to sit exactly where the
     broken code would expose it — between the two inner quotes (`r#"a "unwrap()" b"#`) — or
     the probe measures the accident, not the fix. Three probes passed for the wrong reason in
     one session; **every one was caught by mutation and none by review.**
   - **"NO PROBE FAILED" AND "THE PROBE I NAMED DID NOT FAIL" ARE DIFFERENT FACTS.** A mutation
     harness usually decides a kill by searching the failure output for a fragment of the
     expected probe's label. When the mutant kills a DIFFERENT probe — one whose label does not
     contain that fragment — the naive harness prints **SURVIVED**, i.e. "this fix is
     undefended". Measured: a mutant dropping `#` from a JS separator class killed a real
     probe, and the harness called it decoration because the fragment said `PRIVATE FIELD`
     while the dying probe's label said `INSIDE the window`. **Acting on that would have
     deleted a working probe** — the exact inverse of the failure mutation testing exists to
     prevent, and far more dangerous than a missed kill. Distinguish three outcomes, never two:
     `KILLED` (the named probe failed) · `KILLED-BY-OTHER` (something failed, the fragment is
     wrong — fix the fragment) · `SURVIVED` (**zero** probes failed). Only the third is
     decoration. More generally: any harness that classifies results by string-matching its
     own expectations must separate "the expectation did not match" from "nothing happened."
   - **A DECLARATION YOU WROTE, ASSERTED BY PROBES YOU WROTE, IS CIRCULAR.** To stop a "no
     analyser" result being silently converted to `pass`, a coverage table (which check can run
     on which language) was declared and 56 probes written asserting it cell by cell. The
     probes cannot fail while the table and the code agree — **and the same person wrote
     both.** If a cell is declared to have an analyser when it actually measures nothing, every
     probe passes and the gate certifies its author's error. Mutation does not help: it proves
     the probes track the table, which is the circle, not a way out. **The only exit is an
     INDEPENDENT derivation.** Have another party reconstruct the table from the source without
     reading your declaration, then diff. Disagreement is the finding. Applies to any
     hand-written table of "what this tool can and cannot do" — coverage matrices, capability
     lists, known-limitation sections, supported-format tables.
   - **THE GENERAL RULE: the control must prove the suite RAN, not merely that it printed no
     failures.** Absence of failure output is also what a suite that never executed produces.
     Require the suite's OWN summary line (`"probe(s),"`, `"N passed"`, whatever it emits) as
     positive evidence of execution, and abort when it is missing. Then verify THAT by
     **injecting a syntax error and watching the harness abort** — a control check you have not
     seen fail is itself an unproven gate.

## The vacuous-fixture trap — a null case that CANNOT fail proves nothing

A **null fixture** is how you answer "what would this have printed if there were nothing to
find?" — you build inputs that are provably negative and require the checker to say NEGATIVE.
It is the strongest test in this file, and it has one failure mode that looks exactly like a
pass:

**If the null inputs are EMPTY rather than merely negative, every checker passes them —
including a broken one, including one that always answers NEGATIVE.**

Measured: a null fixture of 1,138 item/window pairs for a classifier, each item deliberately
paired with an unrelated window. **281 of them (25%) had an empty window** — the builder had
drawn donors from the full set, which included rows that never matched anything. An empty
window is *vacuously* unrelated. Those 281 would have been scored correctly by any classifier
whatsoever, inflating its apparent discrimination by a quarter — and the fixture's own report
said only "1,138 cards, reproducible: YES".

**The rule: a null fixture must be NEGATIVE, NOT ABSENT.** Before trusting one, verify by
measurement, not by its report:
1. **Every null case carries real content** — count the empty ones and require **zero**.
2. **The negativity is structural and stated** — e.g. pairs 4.5–24.6 days apart, no shared
   subject key, no textual overlap above a floor. Print the distribution; don't assert it.
3. **It is byte-reproducible** — deterministic construction, no randomness, md5 stable across
   two runs.
4. **The builder is not the verifier.** The count of empties came from re-running the check,
   not from reading the builder's summary — which is the only reason it was caught.

More generally: **any fixture whose cases are empty, skipped, or unreachable scores as a
pass.** "0 failures" over N vacuous cases is the same signature as "0 failures" over N real
ones. Always report how many cases actually EXERCISED the thing.

### The mirror image: a fixture that cannot occur can still find a real defect

The trap above says an unrealistic fixture can produce a false PASS. The mirror case produces a
**finding you are about to throw away wrongly.**

Measured: a red-teamer proved that session-log records with **no `usage` block** were counted
as turns by a token-accounting script, corrupting a segment's growth. Checked against
production: **0 of 33,134 real records lack a usage block.** The obvious call is "vacuous
fixture, dismissed."

**That call would have been wrong.** The *mechanism* — an unguarded record entering the turn
count with zero carried context — was real; only the red-teamer's route to it was impossible.
The live route was different: **58 records carry a usage block whose fields are all zero.** Two
of 86 scored segments started on one, inflating their reported growth by **41% and 37%**.

**The rule: when a fixture's input cannot occur, do not dismiss the finding — restate it as a
mechanism and go measure whether production reaches that mechanism by ANY route.** "Your input
is unrealistic" refutes the fixture. It does not refute the defect. Ask *what state does this
fixture put the code into*, then query the real data for that **state**, not for the fixture's
input. A red-teamer working from a schema sample cannot know which inputs are real — that is
the author's half of the work, and skipping it discards true findings while feeling like
rigour.

## A fix that removes a false positive must re-run the true positive

A red team proves a check fires when it should not. You tighten the predicate, re-run the red
team's fixture, and it now reports clean. **That result is worth almost nothing on its own** —
because the cheapest possible wrong fix, disabling the check entirely, produces the identical
clean result.

Measured: a counter advertised a record as a "lost scorable turn" when the scorer would have
discarded it anyway. Tightening the predicate took that fixture from `1` to `0`. So would
deleting the counter. The only arm that discriminated was **re-running the earlier fixture
where the counter is supposed to fire** — a genuine lost record, which still reported `1`. One
row proves the fix; the other proves it did not overshoot.

**The rule: every false-positive fix needs BOTH arms in the same run — the case that must now
be silent, and the case that must still shout.** Keep the fixture that originally justified the
check and re-run it as part of the fix; a check that no longer fires on its founding case has
been deleted, not repaired. Applies to any tightened predicate: a lint rule, a filter, an alert
threshold, a validator.

> **AND CHECK THE REACHABILITY OF *EVERY* ARM, NOT JUST THE ONE THE LAST ROUND WAS ABOUT.**
>
> The staging note said: the false-positive arm does not occur in production, so **it** must be
> injected — and said nothing about the true-positive arm, which read as "that one is natural".
> Measured before dispatch: **0 of 90,844 production records satisfy the predicate's outer
> condition at all**, so the true-positive case is synthetic too.
>
> Had the brief gone out that way, the red-teamer would have been entitled to skip the only arm
> that distinguishes a correct fix from a deleted counter — *"no such record exists in the
> sample"* — and reported a clean round. **When the thing under test is a CONJUNCTION, query
> the real data for each term separately and state, per arm, whether it must be injected.** The
> arm you assume is free is the arm that quietly leaves the round.

## "Make them consistent" is not a direction — decide which rule is right

A red team proves that two rules which are supposed to agree do not: an alarm counted records
matching `ctx > 0`, while the scorer it claims to mirror skipped only `ctx == 0` — so the scorer
**scored** a negative value the alarm ignored. The finding was real, verified in both
directions, and came with a recommended fix: relax the alarm to `!= 0`.

**Taking that fix would have made the alarm consistent with the scorer's DEFECT.** The scorer's
rule exists because a real turn cannot carry zero (a known floor); by that same reasoning a
negative is not a real turn either — so on that class the *scorer* is the wrong side, and the
alarm was right. Aligning to the reported direction would have propagated the flaw into the one
component that did not have it.

**The rule: a divergence tells you the two rules disagree, never which one is correct.** Before
making them agree, go back to *why each rule exists* and decide which one the reason supports —
then say out loud which side you judged defective. A red-teamer working from the code alone can
see the mismatch and cannot see the intent; **its fix direction is a hypothesis, not a
finding.** Uphold the finding, overrule the remedy, and record the decision where the next
editor will hit it — otherwise someone later "fixes the inconsistency" in the wrong direction
and it looks like tidying.

## The mutation arm that lies — two guards, one column

When two guards defend overlapping ground, the ordinary mutation test — remove one, see if the
numbers move — **reports the wrong one as redundant.** Measured, on de-duplication in a
token-accounting script over session logs:

| arm | turns | tool results |
|---|---|---|
| both guards on | 13,888 | 12,736 |
| `uuid` guard removed | 13,888 | **14,705** |
| `message.id` guard removed | **32,659** | 12,736 |
| both removed | 38,333 | 14,705 |

Look at the first mutant alone and the `uuid` guard is decoration: turns do not move, because
`message.id` still covers that column. Delete it on that evidence and tool-result counts
silently inflate by 15% — the one column `message.id` structurally **cannot** see, because tool
results are records of another type with no `message.id` at all.

**The rule: mutate against the column only that guard can see.**
1. **Name what each guard uniquely defends** before mutating — the mechanism, not the metric.
   Two guards that overlap on a metric usually differ on the *record type* they can reach.
2. **Vary one guard at a time AND read every output column**, not just the headline number. A
   guard is redundant only if it moves nothing across all of them.
3. **Include the all-off arm.** It gives the true pre-fix baseline and shows the effects are not
   additive — here 2.35× and 1.15× land on different columns entirely.
4. **`assert mutant != source`** on every arm, and assert the anchor string was found. A
   substitution that silently misses produces a green run identical to a working defence.

## A count checked by re-running its own rule is not checked

Any de-dupe, filter or grouping rule is a **definition**. A second script applying the same
definition agrees with itself perfectly however wrong the definition is — the same shape as a
null fixture that cannot fail. Corroborate with an **identifier stamped by a different layer of
the stack**, then state which number that covers and which it does not. Worked instance: a
per-message id gave 13,908, a per-request id assigned by a different layer gave 13,897, 0.08%
apart. Applies to any tally: item counts, rates, totals.

## A check must not take its scope from the thing it checks

The vacuous-fixture trap is about a fixture whose CASES cannot fail. This is its production
sibling: a check whose **coverage** is read out of the artifact under validation.

A library verifier printed GREEN for seven weeks while eleven census numbers were wrong. The new
gate recomputed them from disk — but the per-language comparison iterated
`manifest["languages"].keys()`. Deleting the `javascript` entry gave **0 mismatches**: the
manifest decides how much of itself gets validated, so removing an entry silently removes its
own coverage. **The gate reproduced, inside the fix, the exact defect it was built to catch** —
a missing `javascript`. The author's 8 probes all passed; a non-author fixture found it in one
try.

**The rule: derive the iteration set from GROUND TRUTH, never from the subject.** Disk, the
schema, or a hardcoded list — then report anything present in ground truth and ABSENT from the
subject as a failure. "For every key in the dict" is not a scope; it is a blind spot.

**It entered through the brief.** The commission's table said *"per-language count, for every
language in the dict"* and the builder implemented exactly that — a brief that is clear and
wrong gets implemented perfectly. When specifying a check, state what its scope is DERIVED
FROM, not what it iterates over.

## Three traps from one round

*Round 1 on a token-accounting script, a non-author reviewer. Four defects; one of them was in
the brief.*

**1. A FIX IS SCOPED TO WHAT YOU MEASURED, NOT TO THE FILE YOU EDITED.** A de-dupe bug was found
and fixed in one mode of a tool, verified **against that mode's output columns**, and declared
done. The *sibling mode in the same file* duplicated the logic and kept the bug — turns
inflated **2.35×** for hours afterwards. Before calling a fix complete, grep the file for the
same shape and re-run **every** entry point, not the one you were looking at.

**2. UNDEFINED IS NOT ZERO — and it averages like a lie.** A one-turn segment has no growth
rate: `(x − x) / 1 = 0` is *undefined* wearing the costume of *flat*. Eleven such segments
dragged a genuine 1,000/turn climb to a reported **0/turn**, while the top-N table hid them so
no reader could see why. **Exclude undefined cases from any median/mean and print the count you
excluded.** Applies to any per-item rate with n < 2 — pass rates over empty batches, latency per
request with one sample, slope with one point.

**3. A HEADLINE THAT REPORTS THE DERIVATIVE CAN READ ZERO WHILE THE LEVEL IS RUINOUS.**
`MEDIAN SLOPE 0/turn` is what a session paying 10k tokens *every turn* prints, because it is not
growing. Growth and level are different quantities, not two estimates of one. **When a metric
names a rate of change, print the level beside it** — or the headline will be read as cost by
everyone including its author.

## Before comparing two numbers, check which instrument each came from

*Same round, and this one was the brief's fault — it cost the red team a turn.*

The ticket asserted two figures "should be the same quantity" and named the **1.46× gap between
them** as the top target. They came from different instruments measuring different things: one
was a per-step *delta* from a benchmark, the other a per-turn *level*. The gap was manufactured
by attributing a number to the wrong tool. The red team dutifully hunted it.

**A number inherits the definition of the instrument that produced it, not the label you
remember it by.** Before quoting two figures in one sentence: open the source that produced
each, confirm the units and the denominator, and if they differ say so instead of computing a
ratio. **A confident wrong comparison in a brief is worse than an open question** — an agent
will spend a full turn resolving a discrepancy that does not exist. Log which returned defects
traced to the brief versus the code; that ratio is the only evidence your briefs are improving.

## Staging an independent round — ways the setup voids the result

*All of these were found in pre-flight, before dispatch. Each would have produced a confident,
wrong round.*

**1. SWEEP FOR OTHER COPIES OF THE FILE UNDER TEST.** A stale **pre-fix** copy of the target sat
in a directory the red-team agent could read. An independent agent that opens the wrong copy
finds the defect you already fixed and reports it **CONFIRMED** — and it looks exactly like a
real finding, because it is a real defect, in a file nobody is running. Before any scoped
round: locate *every* copy the agent can reach, diff them against the pinned md5, and remove or
pin-name the strays. The agent verifying one md5 does not help if a second file with the same
name is one `find` away.

> **THIS RECURRED THE VERY NEXT ROUND — treat it as the default state, not an accident.** The
> next pre-flight found a stale pre-fix copy again, and it was **the previous round's own
> staging directory** — the thing the last pre-flight created. Each round you stage leaves
> behind a copy that is stale the moment you fix anything. **Delete the staging directory as
> the last step of every round, not the first step of the next one.**
>
> **Sweep by CONTENT, not by filename** — `grep -rl "<a distinctive output string>"` finds a
> copy saved under any name, which `find -name` cannot. **And give the sweep a positive
> control**: require it to find a copy you know exists, or a typo'd pattern returns the same
> reassuring silence as a clean machine.
>
> **Prove the archive before deleting the original:** extract the file back out and match its
> md5. `tar` exiting 0 is not evidence the contents are recoverable.

**2. A MESSAGE THE RELAY *DROPPED* STILL LEAKS INTO THE NON-ADDRESSEE'S OWN LOG.** Every earlier
hazard here was about files **you** staged. This one is about the routing layer you rely on for
independence. A chat relay that refuses a message not addressed to its agent **logs why it
refused, with a ~60-character preview of the message**, into a log inside that agent's own home
— which the agent can read and you cannot delete without editing another agent's store.

Measured: the agent about to run round 6 held, in its own relay log, previews naming the
previous round's goal and the fact that a fix had landed. **The mechanism that enforces
addressing is the mechanism that discloses the previous round's target.**

**Rules.** Before dispatching a scoped round, `grep` the *reviewer's own* relay log for the
target's distinctive terms and read what it would learn. Then judge on the right question,
which is **not** "did anything leak" — something always did — but **"is there a defect in the
changed code anywhere to leak?"** If nothing has attacked the new code yet, the answer is no,
and the real risk is a **rubber-stamp round**: frame the brief as an attack, require both arms
in one report, and make the mutation an imperative. **State the residue; do not edit another
agent's memory to make the claim cleaner.**

**3. MODE BITS LIE WHEN AN ACL IS PRESENT — READ IT AS THE AGENT.** The previous round's report
was mode `rw-rw----`, which reads as private. The directory ACL granted the other agent read
anyway. The only check that discriminates is `sudo -n -u <agent> head -c 40 <file>` — run *as
the agent*, not reasoned from `ls -l`. The trailing `+` on a mode string means the mode string
is not the answer. Verify the same way in both directions: that the agent can read what you
staged, **and** that you can read back what it writes. Prefer an output directory with a
**default** ACL, so the readability of its report does not depend on the agent remembering a
`chmod`.

**4. ONE CONTAINER CANNOT EXERCISE A PER-CONTAINER FAILURE.** The fixture was going to be a
single `.jsonl`, as every previous round's had been. But the code under test counts **files**
it fails to read — and with only one file in the corpus, making it unreadable yields an empty
degenerate run, not a measurable loss. The counter would have read `1` against a headline of
nothing, and neither arm could show what was lost. Split into two files, the same damage moves
the headline from `2 sessions` to `3` and the loss is visible. **Whenever the target handles a
failure of one CONTAINER — a file, a shard, a partition, a batch, a connection — the fixture
needs at least two, plus a third arm where the damaged container is HEALTHY**, so "what did
dropping it actually cost" is measured rather than asserted.

**5. PICK THE FIXTURE CORPUS FOR THE CODE UNDER TEST, NOT THE LAST ROUND'S TARGET.** The sample
inherited from the previous round was selected for a *different* feature and contained only 3
records of the class the new target handles. A round scoped to a guard whose triggering class is
nearly absent from its fixture cannot fail honestly — it is the null fixture in disguise. Query
the real corpus for where the class actually concentrates and select on that: doing so took the
count from 3 to 27. **Then state the count in the brief**, so the agent knows the class is
present and a "cannot reproduce" is a finding, not a shrug.

**6. TWO ARMS THAT AGREE MAY HAVE READ THE SAME WRONG INPUT.** Comparing a stripped build against
the original, both printed identical output — apparent proof the strip was faithful. It proved
nothing: the scoping flag was **invented**, silently ignored, and both arms had read the tool's
default corpus instead of the fixture. Unknown arguments do not error; they are dropped.
**Before trusting any pair of agreeing arms, prove the input scoping works by pointing it at an
EMPTY input and requiring a visibly degenerate result.** If the empty arm prints real data, every
comparison in the round is void. Put that control in the brief as a first step, not as advice.

## A fail-closed default hides the removal of everything beneath it

When you fix a "routed to nobody" class with a universal backstop, every outcome probe over the
specific rules keeps passing even after you delete them — measured: a mutation harness reported
SURVIVED for "delete one specific routing rule" the same hour the backstop landed. The backstop
is still the right fix. The probes must change with it: assert **which** rule claimed the record
(not the fallback), not merely that the record was claimed. Ask of any new default: *what does
this now make impossible to observe?*

## A probe that reads a second file inherits that file's failure modes

Widening a probe from one module to two made the whole self-test crash on the machine where it
is actually run — a construct legal on the author's interpreter (3.12) and a SyntaxError on
theirs (3.10). Two rules follow:

- a file the probe cannot **parse** is UNCLEAN, with the reason, never an exception out of the
  suite and never a silent skip — a check that could not run is not a pass;
- **the only oracle for a target grammar is the target interpreter.**
  `ast.parse(..., feature_version=(3,10))` does not reproduce 3.10's tokenizer on 3.12. Run the
  suite where it will run, after every sync, before you dispatch.

## Records — durable files, never inline

`<gate>.py` · `<gate>-redteam-brief.md` · `<gate>-redteam-1.md` · `<gate>-redteam-2.md` ·
`<gate>-honesty-pass.md`

Inline chat replies are write-only: an agent's in-channel answer may survive only as a short
preview in a relay log. File first; the message carries `path + md5`.

## Cadence

Applies to every new gate. Existing gates are grandfathered only if they already have two
independent attack records; otherwise re-test them under this procedure as time allows.

Related: `mutation-testing` (killing mutants; the structural limits of a KILLED verdict) ·
`broken-pattern-corpus` (a corpus authored by someone else as the standing red team).

---

Origin: public rewrite of the maintainers' private skill `gate-redteam` (private SKILL.md md5 `6804987692f997cf1ff2f17d4435fb5f` at copy, 2026-12-24).
