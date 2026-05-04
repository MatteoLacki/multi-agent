import subprocess
import tempfile


def is_git_repo(cwd: str) -> bool:
    r = subprocess.run(
        ["git", "rev-parse", "--git-dir"], cwd=cwd, capture_output=True
    )
    return r.returncode == 0


def create_worktree(cwd: str, branch: str) -> str:
    path = tempfile.mkdtemp(prefix="agent-wt-")
    subprocess.run(
        ["git", "worktree", "add", "-b", branch, path],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return path


def commit_worktree(path: str, message: str) -> bool:
    subprocess.run(["git", "add", "-A"], cwd=path, capture_output=True)
    r = subprocess.run(
        ["git", "commit", "-m", message],
        cwd=path,
        capture_output=True,
        text=True,
    )
    return r.returncode == 0


def remove_worktree(cwd: str, path: str) -> None:
    subprocess.run(
        ["git", "worktree", "remove", "--force", path],
        cwd=cwd,
        capture_output=True,
    )


def merge_branch(cwd: str, branch: str) -> tuple[bool, str]:
    r = subprocess.run(
        ["git", "merge", "--no-ff", branch, "-m", f"Merge {branch}"],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def delete_branch(cwd: str, branch: str) -> None:
    subprocess.run(
        ["git", "branch", "-D", branch], cwd=cwd, capture_output=True
    )
