from __future__ import annotations

import argparse
import sys

from .config import load_config
from .git_utils import apply_patch, load_changeset
from .openai_client import OpenAIResponsesClient
from .prompts import REFACTOR_INSTRUCTIONS, REVIEW_INSTRUCTIONS, build_user_input
from .report import markdown_report, strip_patch_fence, write_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-code-agent",
        description="AI code review and refactoring agent for git repositories.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    def add_common_args(command: argparse.ArgumentParser) -> None:
        command.add_argument("--repo", default=".", help="Path to the git repository.")
        command.add_argument("--base", help="Compare base branch/ref, for example main or origin/main.")
        command.add_argument("--staged", action="store_true", help="Review staged changes only.")
        command.add_argument("--all", action="store_true", help="Review all changes relative to HEAD.")
        command.add_argument("--model", help="OpenAI model. Defaults to OPENAI_MODEL or gpt-5.5.")
        command.add_argument(
            "--reasoning-effort",
            default="medium",
            choices=["none", "low", "medium", "high", "xhigh"],
            help="Reasoning effort for GPT-5 family models.",
        )
        command.add_argument(
            "--verbosity",
            default="medium",
            choices=["low", "medium", "high"],
            help="Response verbosity.",
        )
        command.add_argument("--max-context-chars", type=int, default=50000)
        command.add_argument("--max-output-tokens", type=int, default=6000)
        command.add_argument("--timeout", type=int, default=120, help="OpenAI request timeout in seconds.")
        command.add_argument("--output", help="Write result to this file instead of stdout.")

    review = subparsers.add_parser("review", help="Generate a code review report.")
    add_common_args(review)

    refactor = subparsers.add_parser("refactor", help="Generate a minimal refactoring patch.")
    add_common_args(refactor)
    refactor.add_argument("--apply", action="store_true", help="Validate and apply the generated patch.")

    return parser


def run_review(args: argparse.Namespace) -> None:
    changeset = load_changeset(
        args.repo,
        base=args.base,
        staged=args.staged,
        all_changes=args.all,
        max_context_chars=args.max_context_chars,
    )
    config = load_config(
        model=args.model,
        reasoning_effort=args.reasoning_effort,
        verbosity=args.verbosity,
        max_output_tokens=args.max_output_tokens,
        timeout_seconds=args.timeout,
    )
    client = OpenAIResponsesClient(config)
    review = client.create(REVIEW_INSTRUCTIONS, build_user_input(changeset))
    report = markdown_report(changeset, review, model=config.model)
    write_text(args.output, report)


def run_refactor(args: argparse.Namespace) -> None:
    changeset = load_changeset(
        args.repo,
        base=args.base,
        staged=args.staged,
        all_changes=args.all,
        max_context_chars=args.max_context_chars,
    )
    config = load_config(
        model=args.model,
        reasoning_effort=args.reasoning_effort,
        verbosity="low",
        max_output_tokens=args.max_output_tokens,
        timeout_seconds=args.timeout,
    )
    client = OpenAIResponsesClient(config)
    patch = strip_patch_fence(client.create(REFACTOR_INSTRUCTIONS, build_user_input(changeset)))

    if not patch.strip():
        print("No safe refactoring patch was generated.")
        return

    if args.apply:
        apply_patch(changeset.repo, patch)
        print("Patch applied successfully.")
    else:
        write_text(args.output, patch)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "review":
            run_review(args)
        elif args.command == "refactor":
            run_refactor(args)
        else:
            parser.error(f"Unknown command: {args.command}")
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

