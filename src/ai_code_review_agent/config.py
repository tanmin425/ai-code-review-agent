from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class OpenAIConfig:
    api_key: str
    model: str = "gpt-5.5"
    base_url: str = "https://api.openai.com/v1"
    reasoning_effort: str = "medium"
    verbosity: str = "medium"
    max_output_tokens: int = 6000
    timeout_seconds: int = 120


def load_config(
    model: str | None = None,
    reasoning_effort: str = "medium",
    verbosity: str = "medium",
    max_output_tokens: int = 6000,
    timeout_seconds: int = 120,
) -> OpenAIConfig:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")

    return OpenAIConfig(
        api_key=api_key,
        model=model or os.getenv("OPENAI_MODEL", "gpt-5.5").strip(),
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        reasoning_effort=reasoning_effort,
        verbosity=verbosity,
        max_output_tokens=max_output_tokens,
        timeout_seconds=timeout_seconds,
    )

