from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import asdict

from .config import OpenAIConfig


class OpenAIResponsesClient:
    def __init__(self, config: OpenAIConfig):
        self.config = config

    def create(self, instructions: str, user_input: str) -> str:
        payload = {
            "model": self.config.model,
            "instructions": instructions,
            "input": user_input,
            "reasoning": {"effort": self.config.reasoning_effort},
            "text": {"verbosity": self.config.verbosity},
            "max_output_tokens": self.config.max_output_tokens,
        }

        request = urllib.request.Request(
            url=f"{self.config.base_url}/responses",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"OpenAI API error {exc.code}: {error_body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"OpenAI API request failed: {exc}") from exc

        data = json.loads(body)
        text = extract_output_text(data)
        if not text.strip():
            raise RuntimeError(f"OpenAI response did not contain output text:\n{json.dumps(data, indent=2)}")
        return text

    def debug_config(self) -> dict[str, object]:
        safe = asdict(self.config)
        safe["api_key"] = "***"
        return safe


def extract_output_text(data: dict[str, object]) -> str:
    if isinstance(data.get("output_text"), str):
        return str(data["output_text"])

    parts: list[str] = []
    output = data.get("output", [])
    if isinstance(output, list):
        for item in output:
            if not isinstance(item, dict):
                continue
            content = item.get("content", [])
            if not isinstance(content, list):
                continue
            for content_item in content:
                if not isinstance(content_item, dict):
                    continue
                if content_item.get("type") == "output_text" and isinstance(content_item.get("text"), str):
                    parts.append(str(content_item["text"]))
    return "\n".join(parts)

