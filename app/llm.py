"""Model istemcisi. v0'da araç (tool use) yok: tek çağrı, metin girer metin çıkar."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int
    stop_reason: str | None = None


class LLMClient(Protocol):
    def complete(self, *, system: str, messages: list[dict], max_tokens: int) -> LLMResult: ...


def estimate_tokens(text: str) -> int:
    """Kaba tahmin (Türkçe için ~3 karakter/token). Yalnız bütçe ön kontrolü için."""
    return max(1, len(text) // 3)


class AnthropicClient:
    def __init__(self, model: str, effort: str):
        import anthropic  # kuru mod ve testler bu paketi yüklemeden çalışsın diye burada

        self._client = anthropic.Anthropic()  # ANTHROPIC_API_KEY ortamdan okunur
        self.model = model
        self.effort = effort

    def complete(self, *, system: str, messages: list[dict], max_tokens: int) -> LLMResult:
        # Düşünme token'ları görünmez ama output_tokens'a sayılır ve max_tokens'tan düşer;
        # effort, ne kadar düşüneceğini sınırlar.
        resp = self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            output_config={"effort": self.effort},
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        return LLMResult(
            text=text,
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
            stop_reason=resp.stop_reason,
        )
