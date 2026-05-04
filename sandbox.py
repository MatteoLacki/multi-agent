from dataclasses import dataclass
import subprocess
import re

@dataclass
class ApplyResult:
    success: bool
    error: str  # empty string if success

@dataclass
class SandboxTestResult:
    passed: bool
    failing_tests: list[str]   # test node ids that failed
    traceback_excerpt: str      # last 20 lines of pytest output
    git_diff_summary: str       # output of `git diff --stat`

def apply_patch(patch_text: str, cwd: str) -> ApplyResult:
    try:
        result = subprocess.run(
            ['patch', '-p1'],
            input=patch_text,
            cwd=cwd,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            py_files = [
                line[6:]
                for line in patch_text.splitlines()
                if line.startswith("+++ b/") and line.endswith(".py")
            ]
            for py_file in py_files:
                try:
                    subprocess.run(
                        ["black", py_file], cwd=cwd, capture_output=True, text=True
                    )
                except Exception:
                    pass
            return ApplyResult(success=True, error="")
        else:
            return ApplyResult(success=False, error=(result.stdout + result.stderr).strip())
    except Exception as e:
        return ApplyResult(success=False, error=str(e))

def run_tests(cwd: str, command: str = "pytest") -> TestResult:
    try:
        result = subprocess.run(
            command.split(),
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False
        )
    except Exception as e:
        return SandboxTestResult(passed=False, failing_tests=[], traceback_excerpt=str(e), git_diff_summary="")

    output = result.stdout + result.stderr
    lines = output.splitlines()

    failing_tests = [line.split()[1] for line in lines if line.startswith("FAILED ")]
    traceback_excerpt = "\n".join(lines[-20:]) if lines else ""

    try:
        git_result = subprocess.run(
            ['git', 'diff', '--stat'],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False
        )
        git_diff_summary = git_result.stdout.strip() if git_result.returncode == 0 else ""
    except Exception:
        git_diff_summary = ""

    return SandboxTestResult(
        passed=result.returncode == 0,
        failing_tests=failing_tests,
        traceback_excerpt=traceback_excerpt,
        git_diff_summary=git_diff_summary,
    )
