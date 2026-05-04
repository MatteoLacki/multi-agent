import pytest
from sandbox import ApplyResult, SandboxTestResult, apply_patch, run_tests

def test_apply_patch_success(tmp_path):
    test_file = tmp_path / "test.txt"
    test_file.write_text("original content\n")

    patch_text = """--- a/test.txt
+++ b/test.txt
@@ -1 +1 @@
-original content
+modified content
"""
    result = apply_patch(patch_text, str(tmp_path))
    assert result.success is True
    assert result.error == ""
    assert test_file.read_text() == "modified content\n"

def test_apply_patch_failure(tmp_path):
    test_file = tmp_path / "test.txt"
    test_file.write_text("original content\n")

    patch_text = """--- a/test.txt
+++ b/test.txt
@@ -1 +1 @@
-this line does not exist in file
+replacement
"""
    result = apply_patch(patch_text, str(tmp_path))
    assert result.success is False
    assert len(result.error) > 0

def test_run_tests_passing(tmp_path):
    test_file = tmp_path / "test_pass.py"
    test_file.write_text("def test_pass():\n    assert True\n")

    result = run_tests(str(tmp_path), "pytest test_pass.py")
    assert result.passed is True
    assert len(result.failing_tests) == 0
    assert len(result.traceback_excerpt) > 0
    assert isinstance(result.git_diff_summary, str)

def test_run_tests_failing(tmp_path):
    test_file = tmp_path / "test_fail.py"
    test_file.write_text("def test_fail():\n    assert False\n")

    result = run_tests(str(tmp_path), "pytest test_fail.py")
    assert result.passed is False
    assert len(result.failing_tests) == 1
    assert result.failing_tests[0] == "test_fail.py::test_fail"
    assert len(result.traceback_excerpt) > 0

def test_apply_patch_runs_black_on_py_files(tmp_path):
    py_file = tmp_path / "foo.py"
    py_file.write_text("a=1+2\n")

    patch_text = """--- a/foo.py
+++ b/foo.py
@@ -1 +1 @@
-a=1+2
+a=1+2  # formatted
"""
    result = apply_patch(patch_text, str(tmp_path))
    assert result.success is True
    content = py_file.read_text()
    assert "a = 1 + 2" in content  # black adds spaces around operators


def test_run_tests_git_diff_summary_non_git_dir(tmp_path):
    test_file = tmp_path / "test_pass.py"
    test_file.write_text("def test_pass():\n    assert True\n")

    result = run_tests(str(tmp_path), "pytest test_pass.py")
    assert isinstance(result.git_diff_summary, str)
    assert result.git_diff_summary == ""
