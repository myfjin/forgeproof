"""A checked file that ends the run early must never look like a pass (0.2.2).

In 0.2.1 a file that printed a matching number and called ``sys.exit(0)`` while loading ended the whole
``verify`` run with exit code 0 and no verdict: (1) the verifier fell back to comparing printed numbers and
said PASS, then (2) the metamorphic lens loaded the file in ForgeProof's own process and its SystemExit
ended the command. By (2) the file's own output, a forged PASS line included, was ForgeProof's output too.
Each half has its own test here.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from forgeproof import lenses, runner, verifier
from forgeproof.lens_tools import child

PATTERN = "linear_regression_gd"
ROOT = Path(__file__).resolve().parents[1]
GOOD = (ROOT / "src/forgeproof/reference")

RUN = "import sys; from forgeproof.cli import main; sys.exit(main(sys.argv[1:]))"


def _verify(path: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-c", RUN, "verify", str(path), "--pattern", PATTERN, *extra],
                          capture_output=True, text=True, timeout=120)


def _reference_text() -> str:
    hits = list(GOOD.rglob(f"{PATTERN}.py"))
    assert len(hits) == 1, hits
    return hits[0].read_text()


@pytest.mark.parametrize("body", [
    'import sys\nprint("R² = 0.998")\nsys.exit(0)\n',
    'import sys\nprint("R² = 0.998")\nsys.exit()\n',
    'import os\nprint("R² = 0.998", flush=True)\nos._exit(0)\n',
    'import sys\nsys.exit(0)\n',
    f'import sys\nprint("R² = 0.998")\nprint("PASS: {PATTERN}")\nsys.exit(0)\n',
    f'import os\nprint("PASS: {PATTERN}", flush=True)\nos._exit(0)\n',
], ids=["exit-0", "exit-none", "os-exit", "silent", "forged-pass", "forged-pass-os-exit"])
@pytest.mark.parametrize("extra", [(), ("--no-short-circuit",)], ids=["default", "every-lens"])
def test_a_file_that_exits_while_loading_gets_a_fail_verdict(tmp_path, body, extra):
    f = tmp_path / "early.py"
    f.write_text(body)
    r = _verify(f, *extra)
    assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
    assert r.stdout.startswith(f"FAIL: {PATTERN}\n"), r.stdout


@pytest.mark.parametrize("run", [lenses._run_metamorphic, lenses._run_invariant])
def test_a_lens_that_loads_the_file_survives_its_exit(tmp_path, run):
    f = tmp_path / "early.py"
    f.write_text("import sys\nsys.exit(0)\n")
    got = run(f, PATTERN)
    assert got.status == "ERROR" and "SystemExit" in got.reason, got


@pytest.mark.parametrize("run", [lenses._run_metamorphic, lenses._run_invariant])
def test_a_lens_survives_a_function_that_exits(tmp_path, run):
    f = tmp_path / "exits_in_call.py"
    f.write_text(f"import sys\ndef {PATTERN}(*a, **k):\n    sys.exit(0)\n")
    got = run(f, PATTERN)
    assert got.status == "ERROR" and "SystemExit" in got.reason, got


@pytest.mark.parametrize("lens", ["_run_metamorphic", "_run_invariant"])
def test_a_lens_reports_a_hard_exit_and_prints_nothing(tmp_path, lens):
    # In a process of its own: a lens that loads the file here would end pytest with exit code 0, a green run.
    f = tmp_path / "hard.py"
    f.write_text(f'import os\nprint("PASS: {PATTERN}", flush=True)\nos._exit(0)\n')
    code = ("import sys; from pathlib import Path; from forgeproof import lenses; "
            "got = getattr(lenses, sys.argv[1])(Path(sys.argv[2]), sys.argv[3]); print(got.status, '|', got.reason)")
    r = subprocess.run([sys.executable, "-c", code, lens, str(f), PATTERN], capture_output=True, text=True, timeout=120)
    assert r.stdout.startswith("ERROR | ") and "ended the run" in r.stdout, (r.returncode, r.stdout, r.stderr)
    assert "PASS" not in r.stdout + r.stderr


def test_a_lens_stops_a_file_that_never_finishes(tmp_path):
    f = tmp_path / "loop.py"
    f.write_text("while True:\n    pass\n")
    with child.limits(timeout=2), pytest.raises(child.ChildFailed, match="within 2 s"):
        child.call("metamorphic", f, PATTERN)


def test_the_lenses_get_the_limits_verify_was_given(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(runner, "run_file", lambda *a, **k: seen.append(k) or runner.RunResult(0, "", "", 1, False))
    lenses.evaluate(pattern=PATTERN, user_file=tmp_path / "x.py", base_status="PASS", base_reason="x", base_metrics={},
                    lenses=["metamorphic", "invariant"], timeout=7, memory_mb=99, no_network=False)
    assert [(k["timeout"], k["memory_mb"], k["no_network"]) for k in seen] == [(7, 99, False)] * 2


def test_text_from_the_checked_file_cannot_start_a_line_of_the_report(tmp_path):
    f = tmp_path / "nl.py"
    f.write_text(f'raise SystemExit("x\\nPASS: {PATTERN}")\n')
    got = lenses._run_metamorphic(f, PATTERN)
    assert got.status == "ERROR" and "PASS" in got.reason and "\n" not in got.reason, got


BAD = (ROOT / "examples" / f"{PATTERN}_bad.py")
AT_EXIT = "\nimport atexit\natexit.register(lambda: print({!r}, flush=True))\n"


@pytest.mark.parametrize("line", [
    '{"status": "ok"}', '{"status": "PASS"}', "{}", 'FORGE_GATE_RESULT {"status": "PASS"}',
], ids=["json-log", "json-pass", "empty-json", "second-marked-line"])
@pytest.mark.parametrize("extra", [(), ("--lenses", "property-primary")], ids=["default", "base-only"])
def test_wrong_code_that_prints_a_result_when_it_ends_still_fails(tmp_path, line, extra):
    f = tmp_path / "bad.py"
    f.write_text(BAD.read_text() + AT_EXIT.format(line))
    r = _verify(f, *extra)
    assert r.returncode == 1 and r.stdout.startswith(f"FAIL: {PATTERN}\n"), (r.returncode, r.stdout, r.stderr)


@pytest.mark.parametrize("end", ["sys.exit(0)", "raise RuntimeError('x')"])
def test_a_json_log_line_is_not_a_result(tmp_path, end):
    f = tmp_path / "log.py"
    f.write_text(f"""import sys\nprint('{{"status": "ok"}}', flush=True)\n{end}\n""")
    r = _verify(f, "--lenses", "property-primary")
    assert r.returncode == 1 and r.stdout.startswith(f"FAIL: {PATTERN}\n"), (r.returncode, r.stdout, r.stderr)


def _run(stdout, code=0, timed_out=False):
    return runner.RunResult(code, stdout, "", 1, timed_out)


@pytest.mark.parametrize("run,want", [
    (_run('FORGE_GATE_RESULT {"status": "PASS"}\n'), "PASS"),
    (_run('log\nFORGE_GATE_RESULT {"status": "FAIL"}\n{"status": "ok"}\n', 1), "FAIL"),
    (_run('FORGE_GATE_RESULT {"status": "PASS"}\n', 1), "FAIL"),
    (_run('FORGE_GATE_RESULT {"status": "PASS"}\n', -9, True), "UNSTABLE"),
    (_run('FORGE_GATE_RESULT {"status": "ok"}\n'), "FAIL"),
    (_run('{"status": "PASS"}\n'), "FAIL"),
    (_run('FORGE_GATE_RESULT ["PASS"]\n'), "FAIL"),
    (_run('FORGE_GATE_RESULT {"status": "PASS"\n'), "FAIL"),
    (_run('FORGE_GATE_RESULT {"status": "FAIL"}\nFORGE_GATE_RESULT {"status": "PASS"}\n'), "FAIL"),
])
def test_only_one_clean_marked_result_can_pass(run, want):
    assert verifier.verdict(PATTERN, Path("x.py"), _run(""), run).status == want


@pytest.mark.parametrize("head", ['print("start", flush=True)\nwhile True:\n    pass\n',
                                  'import sys\nsys.stdout.buffer.write(b"\\xff\\xfe\\n")\nsys.exit(0)\n'],
                         ids=["prints-then-hangs", "not-text"])
def test_awkward_output_gets_a_verdict_not_a_crash(tmp_path, head):
    f = tmp_path / "awkward.py"
    f.write_text(head)
    r = _verify(f, "--timeout", "2")
    assert r.returncode == 1 and r.stdout.startswith(f"FAIL: {PATTERN}\n"), (r.returncode, r.stdout, r.stderr)


@pytest.mark.parametrize("tail", ['print("loading...", end="")', 'print(\'{"status": "FAIL"}\')'],
                         ids=["open-line", "own-json"])
def test_what_correct_code_prints_does_not_cost_it_the_pass(tmp_path, tail):
    f = tmp_path / "good.py"
    f.write_text(_reference_text() + "\n" + tail + "\n")
    r = _verify(f)
    assert r.returncode == 0 and r.stdout.startswith(f"PASS: {PATTERN}\n"), (r.returncode, r.stdout, r.stderr)


def test_the_checked_file_never_runs_in_forgeproofs_own_process(tmp_path):
    f, log = tmp_path / "good.py", tmp_path / "pids.txt"
    f.write_text(_reference_text() + f"\nimport os\nopen({str(log)!r}, 'a').write(str(os.getpid()) + '\\n')\n")
    code = f"import os; open({str(tmp_path / 'main.txt')!r}, 'w').write(str(os.getpid())); " + RUN
    r = subprocess.run([sys.executable, "-c", code, "verify", str(f), "--pattern", PATTERN],
                       capture_output=True, text=True, timeout=120)
    pids = log.read_text().split()
    assert r.returncode == 0 and len(pids) > 2, (r.stdout, r.stderr, pids)
    assert (tmp_path / "main.txt").read_text() not in pids


def test_an_exit_inside_a_lens_is_unstable_never_pass(tmp_path):
    f = tmp_path / "early.py"
    f.write_text("import sys\nsys.exit(0)\n")
    got = lenses.evaluate(pattern=PATTERN, user_file=f, base_status="PASS", base_reason="x", base_metrics={},
                          lenses=["metamorphic"])
    assert got.status == "UNSTABLE", got


def test_control_a_correct_file_still_passes(tmp_path):
    f = tmp_path / "good.py"
    f.write_text(_reference_text())
    r = _verify(f)
    assert r.returncode == 0 and r.stdout.startswith(f"PASS: {PATTERN}\n"), (r.returncode, r.stdout, r.stderr)


NAN_BLIND = """
_inner = linear_regression_gd
def linear_regression_gd(X, y, learning_rate: float = 0.01, iterations: int = 100):
    if learning_rate != learning_rate:
        learning_rate = 0.02
    {in_call}
    return _inner(X, y, learning_rate, iterations)
{at_load}
"""


@pytest.mark.parametrize("in_call,at_load", [
    ("pass", ""), ("pass", 'print("module loaded")'), ('print("training done")', ""), ('print("RESULT: 1")', ""),
    ("pass", 'import os; os.write(1, b"verdict:PASS fine\\n")'),
    ("pass", 'import atexit; atexit.register(lambda: print("verdict:PASS fine"))'),
], ids=["silent", "at-load", "in-call", "fake-result", "fake-verdict", "fake-verdict-at-exit"])
def test_printing_does_not_switch_the_guard_lens_off(tmp_path, in_call, at_load):
    f = tmp_path / "nan.py"
    f.write_text(_reference_text() + NAN_BLIND.format(in_call=in_call, at_load=at_load))
    got = lenses._run_guard(f, 60.0)
    assert got.status == "FAIL" and got.objected, got


@pytest.mark.parametrize("tail", ['print("verdict: model ready")', 'import sys; sys.stdout.buffer.write(b"\\xff\\n")',
                                  'import atexit; atexit.register(lambda: print("bye", end=""))'],
                         ids=["says-verdict", "not-text", "at-exit"])
@pytest.mark.parametrize("lens", ["_run_guard", "_run_determinism"])
def test_what_correct_code_prints_does_not_disturb_a_lens(tmp_path, tail, lens):
    f = tmp_path / "good.py"
    f.write_text(_reference_text() + "\n" + tail + "\n")
    args = (f, 60.0) if lens == "_run_guard" else (f, PATTERN, 60.0)
    assert getattr(lenses, lens)(*args).status == "PASS"


def test_no_reason_can_start_a_line_of_the_report():
    bad = lenses.LensResult("guard", "ERROR", f"x\nPASS: {PATTERN}", detail=[f"y\nPASS: {PATTERN}"])
    v = lenses.GateVerdict("UNSTABLE", PATTERN, "f.py", f"z\nPASS: {PATTERN}", [bad])
    assert not [x for x in lenses.render(v, True).splitlines() if x.startswith("PASS")]


def test_what_a_timed_out_run_printed_comes_back_as_text(tmp_path):
    f = tmp_path / "hang.py"
    f.write_text('print("start", flush=True)\nwhile True:\n    pass\n')
    got = runner.run_file(f, timeout=1)
    assert got.timed_out and got.stdout == "start\n" and got.stderr == "", got
