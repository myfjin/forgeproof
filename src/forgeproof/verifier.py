"""Verdict engine: turn the harness result for the user's file into a base verdict.

Returns one of four states:
  PASS     — the pattern's harness ran the user's code and its properties held. Whether the numbers
             match the reference's is reported (canonical_match) and does not decide.
  FAIL     — a property did not hold, the code crashed, or it ended the run before the harness could
             check it.
  UNSTABLE — the reference did not run cleanly, or the user's code timed out. (lenses.evaluate turns
             this into a final FAIL today: KNOWN-DEBT.md, KD-19.)
  UNSUPPORTED — the pattern or oracle is not available / not gate-ready.

NO LLM judgment is used. The verdict is derived entirely from subprocess exit
codes and the harness's own checks.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from .runner import RunResult


@dataclass(frozen=True)
class Verdict:
    """Final gate verdict for one user file against one pattern."""

    status: str  # PASS | FAIL | UNSTABLE | UNSUPPORTED
    pattern: str
    user_file: str
    reason: str
    oracle_exit: int = -1
    user_exit: int = -1
    metrics: Dict[str, Any] = field(default_factory=dict)


RESULT_PREFIX = "FORGE_GATE_RESULT "


def harness_result(run: RunResult) -> Tuple[Optional[Dict[str, Any]], str]:
    """The test harness's own result for a run, or ``(None, why there is none to trust)``.

    The checked code shares stdout with the harness, so only a marked line counts, and there must be
    exactly one. Until 0.2.1 any printed JSON object was read as the result, the last one won, and a
    ``status`` other than FAIL was a PASS: a program logging ``{"status": "ok"}`` passed.
    """
    lines = [x.strip() for x in run.stdout.splitlines() if x.strip().startswith(RESULT_PREFIX)]
    if not lines:
        return None, "no harness result"
    if len(lines) > 1:
        return None, f"{len(lines)} harness results where there must be one"
    try:
        doc = json.loads(lines[0][len(RESULT_PREFIX):])
    except json.JSONDecodeError:
        doc = None
    if not isinstance(doc, dict) or doc.get("status") not in ("PASS", "FAIL"):
        return None, "a harness result that cannot be read"
    if doc["status"] == "PASS" and run.exit_code != 0:
        return None, f"the run ended with exit code {run.exit_code} after the harness result"
    return doc, ""


def verdict(
    pattern: str,
    user_file: Path,
    oracle_result: RunResult,
    user_result: RunResult,
) -> Verdict:
    """Render a verdict from oracle and user run results."""

    # UNSUPPORTED: oracle itself did not run successfully.
    if oracle_result.timed_out or oracle_result.exit_code != 0:
        return Verdict(
            status="UNSTABLE",
            pattern=pattern,
            user_file=str(user_file),
            reason="Oracle run failed or timed out; the pattern may not be gate-ready.",
            oracle_exit=oracle_result.exit_code,
            user_exit=user_result.exit_code,
            metrics={
                "oracle_stdout": oracle_result.stdout[-500:],
                "oracle_stderr": oracle_result.stderr[-500:],
            },
        )

    if user_result.timed_out:
        return Verdict(
            status="UNSTABLE",
            pattern=pattern,
            user_file=str(user_file),
            reason=f"User code timed out after {user_result.duration_ms} ms.",
            oracle_exit=oracle_result.exit_code,
            user_exit=user_result.exit_code,
            metrics={"duration_ms": user_result.duration_ms},
        )

    # The fixture is the authoritative judge of the user's implementation on the seed-locked fixture.
    # It applies pattern-specific correctness properties. canonical_match is an informational metric it
    # reports, not a gating condition.
    result, why = harness_result(user_result)
    if result is not None:
        return Verdict(
            status=result["status"],
            pattern=pattern,
            user_file=str(user_file),
            reason=result.get("reason", "user fixture reported failure"),
            oracle_exit=oracle_result.exit_code,
            user_exit=user_result.exit_code,
            metrics=result.get("metrics", {}),
        )

    # No harness result to trust: the exit code says what happened.
    if user_result.exit_code != 0:
        return Verdict(
            status="FAIL",
            pattern=pattern,
            user_file=str(user_file),
            reason="User process exited non-zero (assertion failed or crashed).",
            oracle_exit=oracle_result.exit_code,
            user_exit=user_result.exit_code,
            metrics={"stderr": user_result.stderr[-500:]},
        )

    # Exit code 0 but no result to trust: most often the file ended the run (sys.exit, os._exit) before the
    # harness could check it. Never a PASS. Until 0.2.1 numbers the file printed were compared with the
    # reference's here, and a matching line gave a PASS.
    return Verdict(
        status="FAIL",
        pattern=pattern,
        user_file=str(user_file),
        reason=("The file ended the run before the test harness could check it (exit code 0, no harness result)."
                if why == "no harness result" else f"No harness result to trust: {why}."),
        oracle_exit=oracle_result.exit_code,
        user_exit=user_result.exit_code,
        metrics={"stdout": user_result.stdout[-500:]},
    )
