---
name: broken-pattern-corpus
description: How to test a new feature of a code checker (a static-audit check, a verdict change, a lexer fix, a gate) against a corpus of deliberately broken code — building a cell whose arms are a real oracle, running it, triaging mismatches, and EXTENDING it. Use whenever you add or change a check; whenever a review round reports "clean" and you are about to ship it; every 10-15 rounds of any build/harden campaign; before believing any green run authored by the same party that wrote the code; and whenever you are about to write a fixture, arm, control or baseline for a checker. The measured failure this prevents: a regression survived 505 self-test probes, 147 mutants and a 48-arm null test — all by its author — and died in minutes against a corpus authored by someone else.
---

# Testing a checker feature against a broken-pattern corpus

## The law

**A review round hardens the tool against cases the reviewers IMAGINED. The corpus is the only
check that the tool still works on cases NOBODY was thinking about** — including the ones you
introduce while fixing something else.

They fail in opposite directions and neither substitutes for the other.

So this skill has two halves — **run it** (§3–§4) and **grow it** (§6). The second is the one
that gets skipped.

---

## 1. What a corpus cell is — and the one rule that makes it an oracle

A cell is a directory of fixture files plus a runnable oracle script that prints a want/got
table and exits non-zero on any mismatch.

> ### The flip rule
> **A fixture is an oracle ONLY if removing the defect flips the verdict.**

A single bad file proves nothing. It is the **pair** that measures — the pair *is* the mutation
test. If you cannot state what the twin would print, you do not have a cell, you have a sample.

### The arms that earn their keep
| arm | expects | what it proves |
|---|---|---|
| `ugly_` | **flag** | the check fires on the real defect |
| `ok_` twin | **pass** | differs ONLY in the defect, so the verdict FLIPS |
| `nearmiss_ok_` | **pass** | a name that *looks* guilty. Catches a rule firing on a substring |
| `wrongclass_` | **pass** | a REAL defect of a DIFFERENT class. Catches a check that flags *"something is wrong here"* instead of its own class |
| `unverifiable_` | **unverifiable** | the check could not run. **Never `pass`** |
| `wellformed_` / `malformed_` | flag / unverifiable | the lexer-swallow shape: byte-identical but for one unterminated construct |

**The `nearmiss_` arm pays for itself by existing.** Building a 6-language
dangerous-primitives cell, 23 of 24 fixtures landed as specified and the 24th was a **real tool
false positive** — a member function *declaration* named `system()` read as the shell
primitive. About 20 review rounds had never produced it.

---

## 2. Building a cell

1. **Name the defect in one sentence**, and the check it must bite.
2. **Write the twin first.** Author `ok_`/`wellformed_` and confirm it lands on the expected
   verdict *before* you introduce the defect. A green column you cannot produce means the
   harness cannot pass at all, and every red is then uninterpretable.
3. **Introduce the defect and nothing else.** Byte-identical but for the one thing.
4. **Measure the BASELINE and write it into the cell's `MANIFEST.md`** — with the tool's md5
   and version. The baseline is the RED arm: every row is a live defect until the fix lands.
5. **Write the oracle (§3) BEFORE the fix exists.** A test authored after seeing the fix
   inherits the fix's blind spots. Pre-registration is what makes the later green mean
   anything.
6. **Pin the kill criterion**, concretely: *"exactly these four `malformed_` cells flip `pass`
   → `unverifiable`; all four `wellformed_` stay `flag`; exit 0."*

### Trap 1 — the signal must sit BELOW / INSIDE the thing under test
**The most common way a cell is born dead; it happened twice in one night.**

A dangerous-import rule keys on the `import`/`use` line at the **top** of the file. If the
defect under test swallows code *below* that line, **both arms flag** and the pair measures
nothing. It nearly produced the report *"Go does not bite"* on a fixture that was simply
mis-aimed.

- Go: fixed by keying on `exec.Command(...)` **below** the swallow, not the `"os/exec"` import.
- Rust: fixed by fully qualifying `std::process::Command::new(...)` below it, instead of a
  `use` line at the top.

> **Ask of every pair: what would these two arms have printed if the defect did not exist?**
> **Same answer = dead oracle.** Leave that reasoning as a comment in the fixture so nobody
> "tidies" the import back to the top and silently disarms it.

### Trap 2 — `ok` is a constant
In one audit tool, a variable named `ok` was **`True` in all nine corpus rows, including all
five failures.** So the obvious-looking guard

```python
if not ok: return "unverifiable"     # DEAD. Passes every test, changes nothing.
```

is a no-op. **Key on the field that actually carries the failure (there, `fail is not None`).**
Four checks shipped exactly that dead guard and went 27 rounds looking implemented. If a fix's
cell goes green on the first run without the verdicts moving, suspect this.

---

## 3. The oracle script — the canonical shape

```python
TOOL = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
sys.path.insert(0, str(TOOL.parent))          # sibling imports must resolve
spec = importlib.util.spec_from_file_location("_audit_under_test", TOOL)
la = importlib.util.module_from_spec(spec); spec.loader.exec_module(la)
...
print(f"{len(rows)} fixture(s) · {len(rows)-fails} matching · {fails} NOT")
print("TOOL:", TOOL)                          # NON-NEGOTIABLE
sys.exit(1 if fails else 0)
```

**Load the tool by path, from `argv[1]` — never `import <tool>` after a `sys.path.insert`.**
One oracle did the latter, so a `sed` repoint at a different tool **did nothing** and the run
silently measured the OLD tool. Without the `TOOL:` line, an older round's `4 MISS` would have
been reported as the new round's result.

> **ANY ORACLE THAT LOADS ITS SUBJECT MUST PRINT WHICH SUBJECT IT LOADED.**

### Report the split, never the failure count alone
`4 matching · 4 NOT`, partitioned **exactly by column**, is what a working oracle aimed at a
live defect looks like. A *broken* oracle fails **uniformly** — all green or all red. The green
column is the proof the harness can pass at all.

**Never report the red column without the green one beside it.**

Two failure modes that both look like success:
- **all arms `unverifiable`** = the lexer gave up. Not a pass.
- **any `wellformed_` off `flag`** = you broke a working check.

---

## 3b. Prove the oracle can go red

A green oracle is a claim about the ORACLE, not about the tool. Point it at an older tool
version via `argv[1]` and require the reds to appear:

```bash
cd <tool-repo>
git show <old-commit>:<tool>.py > ./<tool>_probe.py      # beside its siblings
<venv-python> <cell>/oracle.py ./<tool>_probe.py
rm -f <tool>_probe.py && git status --porcelain           # must be empty
```

Measured against the version before a lexer fix:

```
malformed_abspath_hidden.cpp      want unverifiable  got pass   MISS
malformed_deadassert_hidden.cpp   want unverifiable  got pass   MISS
malformed_deps_hidden.go          want unverifiable  got flag   MISS
malformed_hollow_hidden.cpp       want unverifiable  got flag   MISS
wellformed_* (all four)                              ok
8 fixture(s) · 4 matching · 4 NOT
TOOL: .../<tool>_probe.py
```

**4 red, 4 green, partitioned exactly by column** — the shape from §3. Against the live tool
the same cell is 8/8.

**Stage the old tool beside its siblings, not in a scratch dir.** A tool that resolves its root
as `Path(__file__).resolve().parent` and imports a sibling module fails to resolve them from a
scratch directory. Use a distinct probe name in the tool's own folder and delete it after.

**Do not read the exit code through a pipe.** `rc=$?` after `| tail` is *tail's* status, and it
came back **0 on this very run, with 4 MISSes on screen**. The TABLE is the evidence. (Under
zsh it is `$pipestatus[1]`, not `${PIPESTATUS[0]}`.)

---

## 4. Running it — the cadence

**Every 10–15 rounds**, not only at the end. Before trusting the run, ask someone who did not
build the corpus whether it can discriminate at all: *a corpus covering 10 of 43 check × language cells licenses far less
than a green run suggests.*

```bash
<venv-python> <cell>/oracle.py /path/to/<tool>.py
```

### A null arm is a result
One round made the lexer *record* its failure without acting on it — deliberately inert. The
corpus verdicts **did not move, and that was correct.** That run is the null arm: the
measurement showing the round changed no verdicts, taken on the files most likely to move if
it had. **Record "unchanged" in the manifest as a finding**, not as a non-event.

### Triage every mismatch before "fixing" it
A mismatch is either a **fixture defect (yours)** or a **tool defect (a finding)**. **Assume
neither.** Reaching for the tool first is how a real finding gets papered over; reaching for
the fixture first is how a false positive gets enshrined as expected behaviour.

---

## 5. Two corpora are not one corpus

**Measured:** a design reviewer's 25 fixtures caught **none** of a code reviewer's five
defects; the code reviewer's five fixtures caught **none** of the design reviewer's.

| seat | its corpus asks | blind to |
|---|---|---|
| design | *"is a known defect CAUGHT?"* — false **negatives** | wrongful accusation |
| code | *"is correct code WRONGLY ACCUSED?"* — false **positives** | silent misses |

**Coverage of one is not coverage of the other.** A campaign running one seat is blind in a
whole direction without ever showing a red result.

---

## 6. How to grow it — the half that gets skipped

- **Every confirmed defect gets a CELL, not just a fix.** The fix goes stale the next time
  someone edits the function; the cell keeps measuring forever.
- **A cell whose arms all pass on the first run has probably not been aimed at anything.**
  Re-read Trap 1 before believing it.
- **Extend along the axis the last surprise came from.** The `nearmiss_` arm was added because a
  substring match fooled a rule; the `wrongclass_` arm because a check flagged "something is
  wrong" rather than its own class. Each real defect suggests a new arm shape.
- **Cover new languages as they appear.** Some languages have **no oracle for a given shape**,
  and that is a finding, not a gap: R (only `#` line comments) and Python (`tokenize` handles
  an unterminated string) cannot host a lexer-swallow cell at all. Write that down so nobody
  hunts for it twice.
- **Re-baselining the whole cell in one command is AMNESTY.** If you must accept a new baseline,
  accept rows individually and say why each moved.

### Beyond hand-authoring: generating more broken patterns

Hand-authoring one cell per confirmed defect does not scale, and it can only cover defects
somebody already found. The corpus's value is catching what nobody imagined, so the
*generation method* is worth designing. Candidate strategies:
- **Coverage-driven** — enumerate the full check × language × failure-mode grid and generate
  into the EMPTY cells.
- **Mutation as generator** — apply mutation operators to *known-good* patterns to mint `ugly_`
  arms automatically, with the original as the `ok_` twin for free (see `mutation-testing`).
- **Harvest the audit history** — every confirmed finding from past review rounds becomes a
  cell. Retrospective, cheap, and it re-tests fixes that have since gone stale.
- **Cross-language transplant** — a shape that bites in C++, ported to Rust, Go, JS. Cheap
  breadth, and it exposes languages whose comment/string stripper differs.
- **Adversarial design seat** — ask a reviewer who did not build the tool for defect shapes the
  tool's *architecture* cannot see. That is the only source for the unimagined class.

---

## 7. Keep a manifest per cell

Each cell carries a `MANIFEST.md` with the baseline, the tool md5 at build time, the kill
criterion, and the fixture traps hit while building it. **Read the manifest before touching
the cell.**

## Related
`gate-redteam` (proving a check works at all) · `mutation-testing` (killing mutants in the tool
itself) · `stop-condition-method` (planted-bug mixes and how to publish the rate).

---

Origin: public rewrite of the maintainers' private skill `broken-pattern-corpus` (private SKILL.md md5 `7aafd29745a8a8af07130a96bd3e70c0` at copy, 2026-12-24).
