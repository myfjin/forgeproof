# Changelog

## 0.2.2 (2026-12-25): what a file prints can no longer pass it by accident

**If you use 0.2.1 or older in CI, please upgrade.** There, exit code 0 plus a `PASS:` line is not proof
that a check ran, or that it passed.

- **Fixed: printed JSON was read as the result.** Any line of JSON the checked file printed was taken for
  the test harness's result, and any `status` other than `FAIL` in it was a `PASS`. A wrong file that logged
  `{"status": "ok"}` when it ended passed. Now only the harness's own marked line counts. There must be
  exactly one, it must say `PASS`, and the run must end with exit code 0.
- **Fixed: printed numbers could pass.** A file that printed a number matching the reference's and called
  `sys.exit(0)` while loading was passed without a check. It now gets `FAIL`, "The file ended the run before
  the test harness could check it".
- **Fixed: a file could end ForgeProof itself.** The metamorphic and invariant lenses loaded the checked file
  inside ForgeProof's own process, so a `sys.exit(0)` there ended `verify` with exit code 0, no verdict, and
  any `PASS:` line the file had printed. They now load it in a child process, and what it prints does not
  reach ForgeProof's output. A file that passes the main check and then ends that child early gets
  `UNSTABLE`, exit code 1.
- **Fixed: printing switched off the guard lens.** That lens read the checked file's own output as its
  answer. A file that mishandles NaN got `FAIL`, and the same file with one `print` in it got `PASS`. The
  guard and determinism lenses now answer on a channel of their own.
- **Changed:** the metamorphic and invariant lenses now follow `--timeout` (60 s by default),
  `--memory-mb` and `--allow-network`. Before, they had no limits. A correct but slow file can now get
  `UNSTABLE` from them; raise `--timeout`.
- **Fixed:** a file that printed something and then hung, or printed bytes that are not text, crashed
  `verify` without a verdict. And a correct file that left its last printed line open got `FAIL`.
- **`--tolerance` has no effect on the verdict any more.** It was used only for the printed numbers above. The
  option is still accepted, so old commands keep working.
- **Documentation:** the README and this package's page on PyPI now say what `verify` really decides on:
  properties of the result plus the lenses. The match with the reference is reported, not required.
- **Known debt written down** (`KNOWN-DEBT.md`): a reference that does not run gives `FAIL` where
  `UNSTABLE` would be right, and a correct file with other function names gives `FAIL` (KD-19). The guard
  lens can run out of its 60 s on a slow or busy machine, and two lenses keep the network (KD-20). A
  decorator that hides a function's parameters hides them from the guard lens too (KD-21).
- **Still true:** this is not a sandbox. Code written to imitate the harness from inside can fool it.

## 0.2.1 (2026-11-26): settings are `FORGEPROOF_*`

- **Settings renamed** (rename slice B): every setting is now `FORGEPROOF_<NAME>`, for example
  `FORGEPROOF_HOME`, `FORGEPROOF_LIBRARY_DIR`, `FORGEPROOF_CONFIG`, `FORGEPROOF_SCRATCH`,
  `FORGEPROOF_NODE`. This holds in the environment and in `config.toml` alike.
- **The old names still work:** when `FORGEPROOF_<NAME>` is unset, `FORGE_GATE_<NAME>` is read
  instead, so an existing environment or `config.toml` needs no change. When both are set and
  differ, `FORGEPROOF_<NAME>` wins, and one notice on stderr says so.
- **`forgeproof --version`** prints `forgeproof <version>` and exits 0 (before, it printed the usage
  and exited 2). `forge-gate --version` prints the same, after its notice.
- **Removal date for the old names: 0.3.0.** The `forge-gate` command, `import forge_gate`, and the
  `FORGE_GATE_*` fallback for settings all go in 0.3.0. Their notices now say so: a setting read
  under its old name prints one line on stderr (once per process, never on stdout). Before
  upgrading to 0.3.0, rename `FORGE_GATE_<NAME>` to `FORGEPROOF_<NAME>` in your environment and
  `config.toml`.
- **Unchanged on purpose:** the `FORGE_GATE_RESULT` fixture protocol line, the `forge-gate-ratify`
  signature namespace and the `# forge-gate-result:` marker. They are data formats, not settings.

## 0.2.0 (2026-11-26): Forge Gate is now ForgeProof

- **Renamed** (2026-11-25): the project, the Python package and the command are now `forgeproof`.
  The name `forgegate` was already taken on PyPI and npm by another tool for AI agents, so we
  changed ours before the first release.
- **For one release** the old names still work and say they were renamed:
  - `import forge_gate` and `import forge_gate.<module>` give the same modules as `forgeproof`,
    with a `DeprecationWarning`;
  - the `forge-gate` command prints a notice and runs `forgeproof`.
- **An install runs every lens** (KD-2): the lens tools (metamorphic, invariant, twin-consensus,
  guard) moved from `tools/` into the package, `forgeproof/lens_tools/`. `pip install` alone now
  gives a correct file `PASS`; before, without `FORGE_GATE_HOME` pointing at a checkout, five
  lenses went ERROR and the verdict was `UNSTABLE`. `FORGE_GATE_HOME` is no longer read for any
  lens. On PyPI the distribution is `forgeproof-cli`.
- **Unchanged on purpose:** the `FORGE_GATE_*` environment variables (a later release reads
  `FORGEPROOF_*` first and keeps accepting the old ones), the `forge-gate-ratify` signature
  namespace, the `# forge-gate-result:` marker in handed-out code, and the fixture protocol line.
  Existing signatures, ledgers and handed-out code stay valid.

## 0.1.0

- First public alpha as Forge Gate.
