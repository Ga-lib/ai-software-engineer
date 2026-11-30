"""
Runs the generated tests against the generated code, in a separate Python process.

The code and tests are written to a fresh temporary folder as `solution.py` and
`test_solution.py`, then run with pytest under limits:
  - a wall-clock timeout (the whole process group is killed when it runs out)
  - CPU time, memory and file-size limits (on Linux/macOS)
  - an environment with no secrets: only PATH, a throwaway HOME and a few Python flags

These limits stop runaway or accidental damage, but they are NOT a full security
sandbox: the code can still use the network and read files the server user can read.
That is why running generated code is off by default (RUN_GENERATED_TESTS=false).
Only turn it on where you trust who can submit requests, or inside an isolated container.
"""

import asyncio
import logging
import os
import re
import shutil
import signal
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

MAX_OUTPUT_CHARS = 4000
_CODE_BLOCK = re.compile(r"```(?:python|py)?[ \t]*\n(.*?)```", re.DOTALL)
_SUMMARY = re.compile(r"=*\s*((?:\d+ \w+(?:, )?)+ in [\d.]+s)\s*=*")


@dataclass(frozen=True)
class TestRunReport:
    outcome: str  # passed | failed | error | timeout | no_tests
    summary: str
    output: str

    def as_markdown(self) -> str:
        return f"**{self.outcome.upper()}**: {self.summary}\n\n```text\n{self.output}\n```"


def extract_code(text: str) -> str:
    """Returns the first fenced Python block in `text`, or the text itself if it has none."""
    match = _CODE_BLOCK.search(text)
    return (match.group(1) if match else text).strip() + "\n"


# Applies the limits, then replaces itself with pytest. Doing this in the child
# (instead of preexec_fn) is safe in a threaded server.
_LAUNCHER = """
import os, sys
try:
    import resource
    cpu = int(sys.argv[1])
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
    resource.setrlimit(resource.RLIMIT_AS, (1024 ** 3, 1024 ** 3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (10 * 1024 ** 2, 10 * 1024 ** 2))
except ImportError:
    pass  # Windows: no resource module, only the timeout applies
args = [sys.executable, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider",
        "--rootdir", os.getcwd(), "test_solution.py"]
os.execv(sys.executable, args)
"""


def _summarize(returncode: int, output: str) -> tuple[str, str]:
    match = None
    for match in _SUMMARY.finditer(output):
        pass  # keep the last summary line pytest printed
    summary = match.group(1) if match else ""
    if returncode == 0:
        return "passed", summary or "all tests passed"
    if returncode == 1:
        return "failed", summary or "some tests failed"
    if returncode == 5:
        return "no_tests", "pytest found no tests"
    return "error", summary or f"pytest exited with code {returncode} (import or collection error)"


async def run_generated_tests(generated_code: str, test_code: str, timeout: float = 30.0) -> TestRunReport:
    """Runs `test_code` against `generated_code` and returns what happened."""
    workdir = Path(tempfile.mkdtemp(prefix="ase-tests-"))
    try:
        (workdir / "solution.py").write_text(extract_code(generated_code), encoding="utf-8")
        (workdir / "test_solution.py").write_text(extract_code(test_code), encoding="utf-8")

        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(workdir),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONHASHSEED": "0",
            # Plain pytest only: don't load the server's installed pytest plugins.
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        }
        posix = os.name == "posix"
        process = await asyncio.create_subprocess_exec(
            sys.executable, "-I", "-c", _LAUNCHER, str(int(timeout) + 1),
            cwd=workdir,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            start_new_session=posix,
        )
        try:
            raw, _ = await asyncio.wait_for(process.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            if posix:
                os.killpg(process.pid, signal.SIGKILL)
            else:  # pragma: no cover
                process.kill()
            await process.wait()
            logger.warning("Generated tests timed out after %.0fs", timeout)
            return TestRunReport("timeout", f"stopped after {timeout:.0f} seconds", "")

        output = raw.decode("utf-8", errors="replace").strip()
        if len(output) > MAX_OUTPUT_CHARS:
            output = "...\n" + output[-MAX_OUTPUT_CHARS:]
        outcome, summary = _summarize(process.returncode, output)
        logger.info("Generated tests finished: %s (%s)", outcome, summary)
        return TestRunReport(outcome, summary, output)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
