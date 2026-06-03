"""LLM client: Anthropic-primary / OpenAI-fallback, plus a mockable protocol.

The agent depends only on the ``LLMClient`` protocol (a single ``complete``
method over a system prompt + message list), so tests inject a scripted fake and
run with NO API key.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

from .config import (
    ANTHROPIC_MODEL,
    LLM_MAX_TOKENS,
    LLM_TEMPERATURE,
    OPENAI_MODEL,
    active_provider,
)

Message = dict  # {"role": "user"|"assistant", "content": str}


class MissingAPIKey(RuntimeError):
    pass


class LLMClient(Protocol):
    def complete(self, system: str, messages: list[Message]) -> str:
        ...


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0

    def add(self, i: int, o: int) -> None:
        self.input_tokens += int(i or 0)
        self.output_tokens += int(o or 0)
        self.calls += 1


USAGE = Usage()


class AnthropicClient:
    def __init__(self, model: str = ANTHROPIC_MODEL):
        from anthropic import Anthropic

        self.model = model
        self._client = Anthropic()

    def complete(self, system: str, messages: list[Message]) -> str:
        msg = self._client.messages.create(
            model=self.model,
            max_tokens=LLM_MAX_TOKENS,
            temperature=LLM_TEMPERATURE,
            system=system,
            messages=messages,
        )
        USAGE.add(msg.usage.input_tokens, msg.usage.output_tokens)
        return "".join(b.text for b in msg.content if b.type == "text")


class OpenAIClient:
    def __init__(self, model: str = OPENAI_MODEL):
        from openai import OpenAI

        self.model = model
        self._client = OpenAI()

    def complete(self, system: str, messages: list[Message]) -> str:
        resp = self._client.chat.completions.create(
            model=self.model,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
            messages=[{"role": "system", "content": system}, *messages],
        )
        if resp.usage:
            USAGE.add(resp.usage.prompt_tokens, resp.usage.completion_tokens)
        return resp.choices[0].message.content or ""


def get_llm() -> LLMClient:
    provider = active_provider()
    if provider == "anthropic":
        return AnthropicClient()
    if provider == "openai":
        return OpenAIClient()
    raise MissingAPIKey(
        "No LLM key found. Add ANTHROPIC_API_KEY (or OPENAI_API_KEY) to your .env file."
    )
