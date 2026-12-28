"""N1: the pre-commit hook refuses a staged key. No network.

Only the refusal is tested. A passing commit would run the whole test suite from
inside the test suite.
"""

import os
import subprocess
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parent.parent / "scripts" / "pre-commit"


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "user.name", "Test")
    return tmp_path


def run_hook(repo: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["sh", str(HOOK)], cwd=repo, capture_output=True, text=True, env=os.environ.copy())


def fake_key() -> str:
    # Built at runtime so the literal never appears in this file.
    return "sk" + "-" + "or-v1" + "-" + ("ab" * 16)


def test_n1_the_hook_refuses_a_staged_key_and_does_not_print_it(repo: Path) -> None:
    (repo / "notes.txt").write_text(f"token = {fake_key()}\n", encoding="utf-8")
    git(repo, "add", "notes.txt")
    result = run_hook(repo)
    assert result.returncode != 0
    assert "notes.txt" in result.stdout
    assert fake_key() not in result.stdout + result.stderr
    assert "uv" not in result.stderr, "the hook must stop before it runs the tests"
