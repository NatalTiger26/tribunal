"""N1: no file that would enter git contains a string that looks like an API key.

OpenRouter keys look like sk-or-v1- followed by hex characters, so we match
sk- followed by 20 or more letters, digits, hyphens and underscores.
"""

import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

KEY_PATTERN = re.compile(r"sk-[A-Za-z0-9_-]{20,}")


def files_that_would_enter_git() -> list[Path]:
    """Tracked files plus untracked non-ignored files."""
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return [REPO_ROOT / line for line in out.stdout.splitlines() if line]


def test_no_tracked_file_contains_a_key_like_string() -> None:
    violations = []
    for path in files_that_would_enter_git():
        try:
            text = path.read_text()
        except (OSError, UnicodeDecodeError):
            continue
        for match in KEY_PATTERN.finditer(text):
            violations.append(f"{path}: {match.group(0)!r}")
    assert not violations, (
        "key-like strings found in files that would enter git:\n"
        + "\n".join(violations)
    )


def test_pattern_detects_a_fake_openrouter_key() -> None:
    # Built at runtime so the literal never appears in this file.
    sample = "sk" + "-" + "or-v1" + "-" + ("ef" * 16)
    assert KEY_PATTERN.search(sample), (
        "the scan must detect a fake sk-or-v1-... key"
    )
