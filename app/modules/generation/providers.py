"""AI providers. Implement `AIProvider` to add a real one."""

import hashlib
from typing import Protocol


class ProviderError(Exception):
    """Providers raise this when generation fails, whatever the reason."""


class AIProvider(Protocol):
    def generate(self, prompt: str, max_tokens: int) -> str: ...


class MockAIProvider:
    """Offline provider: the same prompt and max_tokens always produce the same text.

    One whitespace-separated word counts as one token.
    """

    _SENTENCES = (
        "The main idea is to start small and refine as you learn.",
        "Several factors matter here, and context decides which comes first.",
        "A clear goal makes every later decision easier.",
        "Breaking the problem into steps keeps it manageable.",
        "There are trade-offs, so compare the options before committing.",
        "A simple example often explains more than a long definition.",
        "Feedback from real use is the best guide for what to change.",
        "In short, consistency tends to beat intensity over time.",
    )

    def generate(self, prompt: str, max_tokens: int) -> str:
        # A hash, unlike `hash()` or `random`, is stable across processes and Python versions.
        digest = hashlib.sha256(prompt.encode()).digest()
        sentences = [self._SENTENCES[byte % len(self._SENTENCES)] for byte in digest[:4]]
        text = f"[mock:{digest.hex()[:8]}] {' '.join(sentences)}"
        return " ".join(text.split()[:max_tokens])
