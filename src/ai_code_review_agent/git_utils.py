from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


TEXT_EXTENSIONS = {
    ".c",
    ".cc",
    ".cpp",
    ".cs",
    ".css",
    ".go",
    ".h",
    ".hpp",
    ".html",
    ".java",
    ".js",
    ".jsx",
    ".json",
    ".kt",
    ".md",
    ".php",
    ".py",
    ".rb",
    ".rs",
    ".sh",
    ".sql",
    ".swift",
    ".toml",
    ".tsx",
    ".ts",
    ".txt",
    ".vue",
    ".xml",
    ".yaml",
    ".yml",
}


@dataclass(frozen=True)
class ChangeSet:
    repo: Path
    diff: str
    files: list[str]
    context: str


def run_git(repo: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    )
    if check and result.returncode != 0:
        command = "git " + " ".join(args)
        raise RuntimeError(f"{command} failed:\n{result.stderr.strip()}")
    return result.stdout


def ensure_git_repo(repo: Path) -> Path:
    repo = repo.resolve()
    if not repo.exists():
        raise RuntimeError(f"Repository path does not exist: {repo}")
    root = run_git(repo, "rev-parse", "--show-toplevel").strip()
    return Path(root)


def changed_files(repo: Path, base: str | None, staged: bool, all_changes: bool) -> list[str]:
    if base:
        output = run_git(repo, "diff", "--name-only", f"{base}...HEAD")
    elif staged:
        output = run_git(repo, "diff", "--cached", "--name-only")
    elif all_changes:
        output = run_git(repo, "diff", "HEAD", "--name-only")
    else:
        output = run_git(repo, "diff", "--name-only")

    return [line.strip() for line in output.splitlines() if line.strip()]


def read_diff(repo: Path, base: str | None, staged: bool, all_changes: bool) -> str:
    if base:
        return run_git(repo, "diff", "--find-renames", f"{base}...HEAD")
    if staged:
        return run_git(repo, "diff", "--cached", "--find-renames")
    if all_changes:
        return run_git(repo, "diff", "HEAD", "--find-renames")
    diff = run_git(repo, "diff", "--find-renames")
    if diff.strip():
        return diff
    return run_git(repo, "diff", "--cached", "--find-renames")


def collect_context(repo: Path, files: list[str], max_chars: int) -> str:
    chunks: list[str] = []
    remaining = max_chars

    for file_name in files:
        if remaining <= 0:
            break
        path = repo / file_name
        if not path.exists() or not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue

        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        header = f"\n--- FILE: {file_name} ---\n"
        budget = remaining - len(header)
        if budget <= 0:
            break
        if len(text) > budget:
            text = text[:budget] + "\n...[truncated]\n"
        chunks.append(header + text)
        remaining -= len(header) + len(text)

    return "".join(chunks)


def load_changeset(
    repo_path: str,
    base: str | None = None,
    staged: bool = False,
    all_changes: bool = False,
    max_context_chars: int = 50000,
) -> ChangeSet:
    repo = ensure_git_repo(Path(repo_path))
    diff = read_diff(repo, base=base, staged=staged, all_changes=all_changes)
    if not diff.strip():
        raise RuntimeError("No git diff found. Commit, stage, or edit files before running the agent.")

    files = changed_files(repo, base=base, staged=staged, all_changes=all_changes)
    context = collect_context(repo, files, max_chars=max_context_chars)
    return ChangeSet(repo=repo, diff=diff, files=files, context=context)


def apply_patch(repo: Path, patch_text: str) -> None:
    check = subprocess.run(
        ["git", "apply", "--check", "-"],
        cwd=repo,
        input=patch_text,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    )
    if check.returncode != 0:
        raise RuntimeError(f"Patch validation failed:\n{check.stderr.strip()}")

    apply = subprocess.run(
        ["git", "apply", "-"],
        cwd=repo,
        input=patch_text,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    )
    if apply.returncode != 0:
        raise RuntimeError(f"Patch apply failed:\n{apply.stderr.strip()}")

