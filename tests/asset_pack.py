"""Reads docs/asset-pack.md for the tests. No network, no Tribunal code.

The pack is Markdown converted from a document: quote lines start with "> ",
labels are wrapped in "**", and lines are wrapped. Everything here reduces the
text to whitespace-collapsed plain text so it can be compared with the copies
in case/ and prompts/.
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ASSET_PACK = REPO_ROOT / "docs" / "asset-pack.md"

LABEL = re.compile(r"^\*\*([^*]+)\*\*\s*(.*)$", re.DOTALL)


def collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def plain(text: str) -> str:
    """Remove "> " quote prefixes and "**" markers, then collapse whitespace."""
    lines = [re.sub(r"^\s*>\s?", "", line) for line in text.splitlines()]
    return collapse("\n".join(lines).replace("**", ""))


def pack_lines() -> list[str]:
    return ASSET_PACK.read_text(encoding="utf-8").splitlines()


def normalised_pack() -> str:
    return plain(ASSET_PACK.read_text(encoding="utf-8"))


def section(start_prefix: str) -> list[str]:
    """Lines from the first line starting with start_prefix up to the next
    asset, the sources heading, or a level-one or level-two heading that
    belongs to another part."""
    lines = pack_lines()
    start = next(i for i, line in enumerate(lines) if line.startswith(start_prefix))
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if lines[i].startswith(("**ASSET ", "**SOURCES**")):
            end = i
            break
    return lines[start:end]


def quoted_paragraphs(lines: list[str]) -> dict[str, str]:
    """Labelled paragraphs of the "> " quote blocks, as {label: plain text}."""
    paragraphs: list[list[str]] = []
    current: list[str] = []
    for line in lines:
        if line.startswith(">"):
            body = re.sub(r"^>\s?", "", line)
            if body.strip():
                current.append(body)
                continue
        if current:
            paragraphs.append(current)
            current = []
    if current:
        paragraphs.append(current)
    result: dict[str, str] = {}
    for para in paragraphs:
        match = LABEL.match(" ".join(para).strip())
        if match:
            result[match.group(1).strip()] = collapse(match.group(2))
    return result


def numbered_items(lines: list[str]) -> list[str]:
    items: list[list[str]] = []
    for line in lines:
        if re.match(r"^\d+\.\s+", line):
            items.append([re.sub(r"^\d+\.\s+", "", line)])
        elif items and line.startswith("    ") and line.strip():
            items[-1].append(line)
        elif not line.strip():
            continue
        elif items:
            break
    return [collapse(" ".join(item)) for item in items]


def how_to_use() -> dict[str, str]:
    lines = pack_lines()
    start = next(i for i, line in enumerate(lines) if line.startswith("**HOW TO USE THIS PACK**"))
    end = next(i for i, line in enumerate(lines) if line.startswith("## Required advocate output"))
    return quoted_paragraphs(lines[start:end])


def required_output(kind: str) -> list[str]:
    lines = pack_lines()
    start = next(i for i, line in enumerate(lines) if line.startswith(f"## Required {kind} output"))
    return numbered_items(lines[start + 1 :])


def _heading(lines: list[str]) -> tuple[str, str]:
    """The bold name line and the italic subtitle line after an asset marker."""
    body = [line for line in lines[1:] if line.strip()]
    name = body[0].strip().strip("*")
    subtitle = body[1].strip().strip("*")
    return name, subtitle


def advocate_profile(asset_number: int) -> dict:
    lines = section(f"**ASSET {asset_number:02d} ")
    name, subtitle = _heading(lines)
    return {"name": name, "subtitle": subtitle, "fields": quoted_paragraphs(lines)}


def _table_rows(lines: list[str]) -> list[tuple[str, str]]:
    """Rows of the two-column table. Columns are split at the position where
    the second run of dashes starts in the rule line under the header."""
    header_rule = next(i for i, line in enumerate(lines) if re.match(r"^\s+-{5,}\s+-{5,}", line))
    second_column = re.match(r"^(\s+-{5,}\s+)", lines[header_rule]).end()
    closing_rule = next(
        i for i in range(header_rule + 1, len(lines)) if re.match(r"^\s+-{5,}\s*$", lines[i])
    )
    body = lines[header_rule + 1 : closing_rule]
    rows: list[list[str]] = [[]]
    for line in body:
        if line.strip():
            rows[-1].append(line)
        elif rows[-1]:
            rows.append([])
    rows = [row for row in rows if row]
    result = []
    for row in rows:
        left = collapse(" ".join(line[:second_column] for line in row).replace("**", ""))
        right = collapse(" ".join(line[second_column:] for line in row))
        result.append((left, right))
    return result


def judge_profile(asset_number: int) -> dict:
    lines = section(f"**ASSET {asset_number:02d} ")
    name, subtitle = _heading(lines)
    questions_at = next(i for i, line in enumerate(lines) if line.startswith("## Questions"))
    return {
        "name": name,
        "subtitle": subtitle,
        "fields": quoted_paragraphs(lines),
        "books": _table_rows(lines),
        "questions": numbered_items(lines[questions_at + 1 :]),
    }
