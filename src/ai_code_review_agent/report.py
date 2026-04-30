from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .git_utils import ChangeSet


def markdown_report(changeset: ChangeSet, review: str, model: str) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    files = "\n".join(f"- `{file}`" for file in changeset.files) or "- No files detected"
    return f"""# AI Code Review

Generated: {timestamp}
Repository: `{changeset.repo}`
Model: `{model}`

## Changed Files

{files}

## Review

{review.strip()}
"""


def write_text(path: str | None, content: str) -> None:
    if not path:
        print(content)
        return
    output = Path(path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(content, encoding="utf-8")
    print(f"Wrote {output}")


def strip_patch_fence(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        return "\n".join(lines).strip() + "\n"
    return text.strip() + ("\n" if text.strip() else "")

