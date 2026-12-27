# ForgeProof

> **Renamed.** Forge Gate is now **ForgeProof** (2026-11-25). The name `forgegate` was already
> taken on PyPI and npm by another tool for AI agents, so we changed ours before the first release.
> For one release the old `forge-gate` command and `forge_gate` import still work and print a notice
> (see [`CHANGELOG.md`](CHANGELOG.md)). Links to the old repository address redirect here.
>
> **What the name means.** Read it like *waterproof* or *foolproof*: that is the aim, not a
> guarantee. "Forge" keeps the project's history. "Proof" comes from the gunsmiths' proof house,
> where every barrel is test-fired with an extra-strong charge before it may be sold. ForgeProof
> does the same with code: it runs it, plants known faults as controls, and stamps a receipt.
> Other projects also use the name ForgeProof; this one checks AI-written code **by running it**.

ForgeProof checks code written by AI by **running it**. The released version covers 10 Python
patterns. For each one it runs your file on fixed test data, checks properties we expect of a right
answer, and tries it through several independent lenses. Every pattern ships with a reference
implementation from the signed AURA pattern library. No language model takes part in any verdict.

A `PASS` means your code met those checks. It does not prove the code is correct: see
[What PASS means](#what-pass-means).

**New here? Start with [`docs/getting-started.md`](docs/getting-started.md):** from a clean clone
to a real PASS and a real FAIL in a few minutes.

## Why it exists

An AI agent can write code, write the tests for it, and report that the tests are green. All three
come from the same author, so a green run proves less than it seems. A test that cannot fail
passes, and a suite that never looks at the broken line passes too.

ForgeProof asks two questions that do not depend on trusting the author:

1. **Does this code behave the way a correct implementation must?** It runs your file on
   seed-locked input, checks properties of the result, and judges it through several independent
   lenses (below).
2. **Would the tests notice if the code were wrong?** The shared tools in `tools/` plant small
   deliberate bugs ("mutants"), re-run the tests, and report which bugs the suite missed.

## Status

Alpha (0.2.2), on PyPI as [`forgeproof-cli`](https://pypi.org/project/forgeproof-cli/)
(`forgeproof` is too close to an existing project there); the command and the import are
`forgeproof`. It has no outside users that we know of yet.

- **Released:** the `verify` gate, for 10 Python patterns. Several commands (`scout`, `learn`,
  `ledger`, `chaos-calibrate`) are advisory or plumbing today.
- **In development, not released:** a generator that makes checks for more of the pattern library.
  On a fresh random sample of 100 Python patterns, **10 got a check we would ship** (95% interval
  5.5 to 17.4%, measured 2026-12-05). The other 90 got none. 21 such checks are public, with their
  known blind spots, in the pattern library's
  [`checks/`](https://github.com/myfjin/aura-pattern-library/tree/master/checks).

**`KNOWN-DEBT.md` lists the known gaps**: what each one is, where, what "fixed" will look like, and
who owns it.

## Install

```bash
uv tool install forgeproof-cli    # or: pipx install forgeproof-cli
```

This puts the `forgeproof` command on your PATH, in an environment of its own. Inside a virtualenv,
`pip install forgeproof-cli` works too. A global `pip install` into Homebrew's or a recent Ubuntu's
system Python is refused (`externally-managed-environment`, PEP 668), which is why a tool installer
is the way to get the command. Upgrade with `uv tool upgrade forgeproof-cli`.

It needs Python 3.10 or newer. macOS's built-in `/usr/bin/python3` is 3.9, and there pip says
"No matching distribution found for forgeproof-cli": use a newer Python (for example from Homebrew).

To run the tests or work on ForgeProof, install from a checkout:

```bash
git clone https://github.com/myfjin/forgeproof.git && cd forgeproof
python3 -m venv .venv && .venv/bin/pip install . pytest pytest-timeout "setuptools>=61"
PYTHONPATH=src .venv/bin/python -m pytest -q   # default tier: fixtures only, no network, no library
npm ci                                          # only for the JS oracle (TypeScript type gate)
```

An install runs every lens on its own: the lens tools ship inside the package (`KNOWN-DEBT.md`,
KD-2, fixed 2026-11-25), so no `FORGEPROOF_HOME` is needed for a verdict. The clone is needed for
the tests, the shared tools in `tools/` and the JS oracle.

Python 3.10 or newer. Without `npm ci` the JS oracle's type gate reports `unavailable`. The JS
oracle is a checkout gate (`pytest -m js`), not a `verify` lens, so a pip install does not have it.

## Configuration

ForgeProof reads no other project unless you tell it where. Each setting is an
environment variable, or a key in `config.toml` `[paths]` (per host, not tracked; copy
`config.example.toml`). The environment wins.

Until 0.2.0 every setting was `FORGE_GATE_<NAME>`. Those old names still work (since 0.2.1 it reads
`FORGEPROOF_<NAME>` first, then the old name, and prints one line on stderr when the old name is
used) and stop working in 0.3.0.

| key | needed for | default |
|---|---|---|
| `FORGEPROOF_LIBRARY_DIR` | the twin-consensus lens, `pytest -m live`, library tools | none: unset, those fail naming the key |
| `FORGEPROOF_HOME` | where `config.toml` is read, and `github-facts`' test runner (a checkout tool); no lens needs it | the checkout |
| `FORGEPROOF_PYTHON` | child runs (oracles, fixtures, lenses) | the interpreter running ForgeProof |
| `FORGEPROOF_NODE`, `_BUN`, `_QJS` | the JS oracle's three engines | `PATH` |
| `FORGEPROOF_SCRATCH` | short-lived lens scripts | `<checkout>/tmp` |

`deps.lock` pins what each outside route was checked against.

## Usage

```bash
# List gate-ready patterns
forgeproof list

# Check your file against one pattern
forgeproof verify myfile.py --pattern linear_regression_gd
```

A verdict is `PASS`, `FAIL`, `UNSTABLE` or `UNSUPPORTED`, with one line per lens. `UNSUPPORTED`
means a lens could not measure here and says why; it is never a pass in disguise. `UNSTABLE`
means a lens errored, so no verdict could be trusted. If the versions in other languages disagree
with each other, the verdict is `FAIL` and the twin-consensus line says why.

Your file must define the same function names as the matching file in `examples/`.

**In CI, require exit code 0 and a line that starts with `PASS: <pattern name>`.** **Use 0.2.2
or later:** in 0.2.1 and older, a file that exits while it is being loaded could end the run with exit
code 0 and no verdict, or with a `PASS` line it printed itself. 0.2.2 closes that. It guards against
accidents and simple tricks, not against code written to fool the test harness from inside.

## What PASS means

**PASS is conformance, not correctness.** Your code met the checks ForgeProof ran, on the inputs it
ran them on. It says nothing about other inputs, and it does not mean the code is safe.

- **`verify` (released, 0.2.2).** The pattern's test harness runs your code on fixed test data and
  checks properties we expect of a right answer. For linear regression: the fit explains the data, and
  the weights land near the true values. Some of these are broad: for four of the 10 patterns it
  checks only that accuracy is at least 0.75. Whether your numbers match the reference's is reported
  (`canonical_match`) but never decides the verdict. If the reference itself does not run cleanly,
  0.2.2 prints `FAIL` with the reason "Oracle run failed or timed out": that is about the reference,
  not your code (`KNOWN-DEBT.md`, KD-19). The other lenses
  can lower a `PASS`, never raise a `FAIL`. `verify` can also reject correct code: a correct
  k-means that starts from different random points can fail.
  Other correct code that draws random numbers without a fixed seed can fail too: the guard lens takes
  the difference between two runs for a swallowed NaN. Found 2026-12-27; fixed in our working version,
  not released yet.
- **Generated checks (in development).** Here `PASS` means your file gave the same results as the
  signed reference on the calls that were run. If the reference is wrong, code with the same
  mistake passes. These checks also still reject some correct code.
- **The signature** on a reference proves who published it and that it has not changed. It does not
  prove that it is right.
- **Read the lens lines too.** A `PASS` can carry lenses that said `UNSUPPORTED`.
  The guard lens can also say `PASS`, "all NaN inputs handled", about a result it cannot look into, such as
  an object of your own class.

*Definition as of 2026-12-27, for 0.2.2 (since that version, matching numbers can no longer give a `PASS`). When it changes,
this section will say so.*

## The lenses

| lens | the question it asks |
|---|---|
| property-primary | do the results have the properties a correct implementation must have? |
| metamorphic | if the input changes in a known way, does the output change the way it must? |
| invariant | do the rules that must always hold, hold? |
| twin-consensus | do implementations of the same pattern in other languages agree? |
| determinism | do repeated runs with a fixed seed give the same answer? |
| guard | given NaN (not-a-number) as input, does the code pass it on honestly, or quietly return a plausible number? Infinity is tried too, but only recorded. Needs no reference at all (`docs/GUARD_LENS.md`) |

## Examples

The `examples/` directory contains self-contained reference implementations for
gate-ready patterns. Run them standalone, or pass them to the gate to see a live
`PASS`/`FAIL` verdict:

```bash
python examples/linear_regression_gd_good.py
forgeproof verify examples/linear_regression_gd_good.py --pattern linear_regression_gd
forgeproof verify examples/linear_regression_gd_bad.py  --pattern linear_regression_gd
```

Every one of the 10 catalog patterns has a pair: `<pattern>_good.py` and `<pattern>_bad.py`.
The `_good` files implement the algorithm correctly and print `PASS` via the gate. The `_bad`
files each contain one deliberate bug and print `FAIL`.

Known oddity: `kmeans_clustering_good.py` shows `determinism FAIL` inside a `PASS`. k-means can
settle on different valid answers from run to run, so that lens is advisory for this one pattern;
the line does not say so yet (`KNOWN-DEBT.md`, KD-6).

## What `verify` does

1. Resolves the pattern name in the shipped catalog (`forgeproof/data/gate_catalog.json`).
2. Loads the shipped reference implementation (`forgeproof/reference/`, byte copies of
   AURA library patterns; commit and sha256 in `reference/ORIGIN.md`).
3. Runs your file in a separate process: fixed seed, 60 s timeout. Where the system supports it
   (Linux `unshare`, not macOS) this run has no network; the determinism and guard lenses, which run
   your file again, do not have that cut yet. **This is not a sandbox:** the code runs with your user's
   rights and can read and change your files. Only check code you would be willing to run yourself.
4. Runs the reference file itself. If that fails or times out, 0.2.2 reports `FAIL` and says so.
5. Checks the pattern's properties on your results, then runs the lenses. The match with the
   reference's numbers is reported, not required.
6. Returns PASS / FAIL / UNSTABLE / UNSUPPORTED.

No LLM judgment is used in the verdict path. The gate is execution-backed.

## Catalog

Python-only v1 ships with 10 curated patterns, each with seed-locked test data:

- `kmeans_clustering`
- `linear_regression_gd`
- `knn_classifier`
- `logistic_regression`
- `naive_bayes_text`
- `polynomial_regression`
- `decision_tree_id3`
- `perceptron`
- `ridge_regression_normal_eq`
- `gradient_descent_momentum`

## Shared tools: does your test suite test anything?

Two tools in `tools/` work on any Python project kept in git and tested with pytest, not only
ForgeProof (`docs/shared-tools.md`):

- **`tools/fg_gate.py`** runs the tests and calls a run green only when it can prove what ran:
  counts from the run's own fresh result file, the tree unchanged by the tests, and any tests you
  name actually run. Stopping it with Ctrl-C stops the tests too.
- **`tools/fg_mutrun.py`** plants the small bugs you describe, one at a time, runs the tests,
  restores the code, and reports which bugs the tests caught and which survived.

ForgeProof's own recent changes were gated this way: each step was reviewed by a separate AI
agent session, not the one that built it, before it was merged.

The methods behind these tools are written up in [`skills/`](skills/): planting bugs to test a test
suite, attacking a gate before trusting it, keeping a set of known-bad examples, and setting a stop
condition before measuring.

## Where the code to check comes from

ForgeProof doesn't care who wrote a file. It runs it and measures what comes out. In practice,
code reaches it from four kinds of source, and each one is trusted differently.

- **Your own file, or what your AI assistant just wrote.** This is the main case: a script from
  Claude Code, Copilot, Cursor or any other agent, or one you wrote yourself. If it implements one
  of the 10 catalog patterns, `forgeproof verify yourfile.py --pattern <name>` runs it through
  that pattern's checks and gives a verdict. Code that matches no catalog pattern gets no verdict; the
  shared tools above can still tell you whether its own tests would notice a bug.
- **The examples in `examples/`.** A known-good and a known-bad file for every pattern. Use them
  to see what a real `PASS` and a real `FAIL` look like before trusting a verdict on your own code.
- **The signed reference implementations** in `src/forgeproof/reference/`. These are byte copies
  from the AURA pattern library, a signed collection of self-testing code patterns. `verify`
  runs them and reports whether your numbers match theirs. It does not judge them.
- **Pools that `scout` and `learn` read** (advisory today, see Status). A pool is a body of
  existing code that scout searches to answer "what is this code related to?". There are two so
  far. One is a **GitHub pool**: public repositories on a list signed with two keys, each pinned
  to one commit and read from a private cache (KD-13). Today only python/cpython at v3.14.10 is
  on it. The other is the **crew corpus**, described next. Scout reads pool code as
  text and never runs it while searching.

### Crew code collector: how we gather the code our own agents write

AURA is built by a small crew of AI agents working with one person. Over months they have written
thousands of scripts: backups, monitors, test harnesses, data tools. Most were written once,
worked, and were forgotten, and the next agent wrote the same thing again. The **code collector**
gathers that code so that it can be found, measured, and in the end proven or thrown away.

How it works:

1. **It harvests after the fact.** Agents don't change how they work. The collector reads the
   session records they already leave behind, and takes out every piece of code they produced:
   files written or edited, scripts passed inline to a shell, and longer shell commands.
2. **Exclude, scrub, then store, always in that order.** Work done for outside clients is dropped
   first. Secrets, keys, host names, addresses, user names and e-mail addresses are then removed in
   memory, and a second pass checks the scrubbing. Only then is anything written to disk. The store
   refuses any write a secret detector still matches. A separate scanner, sharing no code with the
   scrubber, sweeps the result.
3. **Every run proves it can fail.** Each run starts by planting fake secrets, fake client files
   and a corrupt record. If they don't land exactly as expected, the run is marked invalid.
4. **Each item keeps its evidence.** Who wrote it, when, and in which session. Did it **run**, and
   with what exit code? Was it ever **proven red**, meaning run with a deliberately planted bug and
   seen to fail? Is it still **scheduled**, still on disk, or gone? Every answer keeps the evidence
   string it came from. "Not seen running" is recorded as *unknown*, never as *no*, and words alone
   never upgrade an item to proven.
5. **Near-copies are grouped.** Items with the same shape fall into one cluster. A cluster that
   turns up in two or more projects is a sign the code is worth keeping. A cluster whose members
   drifted apart is kept as a before/after pair. When an agent is about to write a new script, a
   hook can show it the closest existing shapes first: *this already exists, here*.
6. **Collected is not verified.** The corpus is raw input with the lowest trust. Scout reads it
   only from an export whose manifest and checksums all match; anything else counts as blind, never
   as clean. `forgeproof learn` can test a corpus item, but today only the chaos engine can give it
   a `PASS` (KD-11, KD-12). Code reaches the signed pattern library only through that battery and a
   reviewed harvest, never straight from the corpus.

The corpus itself is **private**. It is built from private working conversations, so it is not
published, and neither is the collector. What this repository ships is the reading side: scout's
intake checks, and the ledgers that record whether reused code later held up (`KNOWN-DEBT.md`,
KD-7, KD-11, KD-14).

## Where ForgeProof is going

The goal is a checker that also studies. Today ForgeProof can check code only when it knows the
pattern. We want it to work with code it has never seen: run it, work out what always holds, test
those rules with planted bugs, remember the ones that survive, and recognise similar code next time.

**It does not do this today.** Some parts exist (scout, the GitHub facts, the first `learn`),
others are missing, and they are not connected. ForgeProof is alpha. These are the steps we plan.
Their order can still change, and each one lands only with its tests and its known-debt entry.

1. **Let scout see more.** Scout looks for code related to yours and never gives a verdict. Today it
   takes only Python files, and it cannot search our own pattern library yet. Its meaning lens failed our
   own test cases, so it stays off (`KNOWN-DEBT.md`, KD-15 (a)).
2. **Connect the parts into one run:** test new code in a closed box, look for something similar,
   suggest rules, plant bugs, keep only the rules that notice them, and use them next time. Scout
   already records facts: how well a GitHub project's own tests catch planted bugs
   (`forgeproof github-facts`), and whether code from the crew corpus was ever seen running. `learn`
   does not read the GitHub facts yet. First everything runs by hand on a copy, and only then on a
   schedule (KD-17 (a)).
3. **Test whether it really recognises code.** Functions it has studied come back rewritten, some of
   them broken, together with functions it has never seen. We set the pass mark before the test and
   publish the result either way.
4. **Use people's corrections.** For code that has no reference, ForgeProof will suggest what looks
   true, for example "this output is always sorted". A suggestion is labelled unverified and never
   counts toward `PASS`. It becomes a check only after it is turned into a test that can fail and
   is shown to catch a planted bug. When a person marks a suggestion wrong, that changes which
   suggestions come first, and we will publish how often suggestions get corrected. Designed, not
   built. Prior art: Daikon infers likely invariants from program runs; CodeRabbit keeps
   "learnings" from review comments.
5. **Measure where ForgeProof is wrong, and publish the result either way:** how often a wrong
   reference gets through, how often correct code is rejected, and what happens on AI-written code
   that is not ours, counting the tries that find nothing.
6. **Checks for more patterns.** The generator described under Status, starting with the reasons
   the other 90 patterns got no check. A generated check ships only if it catches bugs we plant and
   accepts two rewrites made from the pattern's description alone. New library patterns should come
   with a check from the first day, and whoever makes a pattern never approves it.
7. **All six languages.** The pattern library holds Python, R, Rust, Go, C++ and JavaScript. Checks
   are generated for Python only today. The scores scout reads exist for Python, R and Rust; Go,
   C++ and JavaScript need their own extractors first. JavaScript with TypeScript comes next.
8. **A free web service.** Paste code and have it checked in an isolated sandbox, with no account.
   You choose whether we may keep your code to improve the checks, and we never show one person's
   code to anyone else. Prefer to keep everything private? Run this repository on your own
   machine. This is a direction, not yet a design, and it needs a legal review first.

All along, we will add more reviewed GitHub projects for it to study, chosen for a long history
and real tests rather than for stars. Each one is pinned to one commit, licence-checked file by
file, and signed before scout reads it.

ForgeProof is directed by one person and largely written with AI agents.
[`CREW.md`](CREW.md) says who does what.

## How this repository is made

Most of this tree is published from a private working repository by a script that
scrubs it and refuses to publish when any of its checks fails. `CONTRIBUTING.md` says
which files are edited here directly, and how a pull request to published code is
carried back.

## Licence

Apache-2.0. Copyright 2026 Illia Hladkyi. See `LICENSE` and `NOTICE`.
