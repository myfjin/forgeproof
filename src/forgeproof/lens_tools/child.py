"""Run a lens that loads the checked file in its own process (0.2.2).

Until 0.2.1 the metamorphic and invariant lenses loaded the checked file inside ForgeProof's process. A
file that called ``sys.exit(0)`` there ended ``verify`` with exit code 0 and no verdict, and anything it
printed, a line reading ``PASS: <pattern>`` included, came out as ForgeProof's own output.

The child is run by ``runner.run_file`` like the main run, with the limits ``evaluate`` sets here through
``limits()`` (time, memory, and no network where ``unshare`` works). Its answer comes back in a file, never on stdout, which belongs to the checked code.
A child that ends without an answer raises ``ChildFailed``, and the lens reports that as its own ERROR.

This keeps accidents and simple tricks out of the verdict. It is not a sandbox: the checked code runs in
the same process as the lens, with your user's rights.
"""
from __future__ import annotations

import contextlib
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterator

_limits: Dict[str, Any] = {"timeout": 60.0, "memory_mb": 512, "no_network": True}


class ChildFailed(RuntimeError):
    """The child ended without giving an answer."""


@contextlib.contextmanager
def limits(**new: Any) -> Iterator[None]:
    """Run the children inside this block with these limits; keys as in ``_limits``."""
    old = dict(_limits)
    assert set(new) <= set(old), new
    _limits.update(new)
    try:
        yield
    finally:
        _limits.update(old)


def one_line(text: Any) -> str:
    """Text from the checked code, kept from starting a line of ForgeProof's output."""
    return " ".join(str(text).split())


def call(lens: str, user_file: Path, pattern: str) -> Any:
    """The answer of ``lens`` ("metamorphic" or "invariant") for the file, computed in a child process."""
    from forgeproof.runner import run_file

    with tempfile.TemporaryDirectory(prefix="forgeproof-lens-") as d:
        out = Path(d) / "answer.json"
        res = run_file(Path(__file__).resolve(), extra_args=[lens, str(user_file), pattern, str(out)], **_limits)
        if res.timed_out:
            raise ChildFailed(f"the checked file did not finish within {_limits['timeout']:g} s in this lens")
        try:
            doc = json.loads(out.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise ChildFailed("the checked file ended the run before this lens could finish "
                              f"(exit code {res.exit_code})") from None
    if "error" in doc:
        raise ChildFailed(doc["error"])
    return doc["answer"]


def _main() -> None:
    lens, user_file, pattern, out = sys.argv[1:5]
    sys.argv[1:] = []
    # Run by path, so sys.path[0] is this folder; the package is found two levels up.
    sys.path[0] = str(Path(__file__).resolve().parents[2])
    try:
        if lens == "metamorphic":
            from forgeproof.lens_tools.metamorphic.runner import check_here
            verdict, results, summary = check_here(Path(user_file), pattern)
            doc = {"answer": [verdict, [[r.name, bool(r.passed), one_line(r.reason)] for r in results], one_line(summary)]}
        else:
            from forgeproof.lens_tools.invariant_gate import verify_here
            doc = {"answer": [one_line(x) for x in verify_here(user_file, pattern)]}
    except BaseException as exc:  # noqa: BLE001 - SystemExit and KeyboardInterrupt from the checked file too
        doc = {"error": one_line(f"{type(exc).__name__}: {exc}")}
    Path(out).write_text(json.dumps(doc), encoding="utf-8")


if __name__ == "__main__":
    _main()
