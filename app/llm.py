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


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass
class ToolLLMResult:
    content: list            # asistan mesajına AYNEN geri eklenecek bloklar (düşünme blokları dahil)
    text: str
    tool_calls: list[ToolCall]
    input_tokens: int
    output_tokens: int
    stop_reason: str | None = None


class LLMClient(Protocol):
    def complete(self, *, system: str, messages: list[dict], max_tokens: int) -> LLMResult: ...


class ToolLLMClient(Protocol):
    def complete_tools(self, *, system: str, messages: list[dict], tools: list[dict],
                       max_tokens: int) -> ToolLLMResult: ...


def estimate_tokens(text: str) -> int:
    """Kaba tahmin (Türkçe için ~3 karakter/token). Yalnız bütçe ön kontrolü için."""
    return max(1, len(text) // 3)


class AnthropicClient:
    def __init__(self, model: str, effort: str | None):
        """effort=None: modelin varsayılan düşünme yoğunluğu (output_config gönderilmez)."""
        import anthropic  # kuru mod ve testler bu paketi yüklemeden çalışsın diye burada

        self._client = anthropic.Anthropic()  # ANTHROPIC_API_KEY ortamdan okunur
        self.model = model
        self.effort = effort

    def _ek(self) -> dict:
        return {"output_config": {"effort": self.effort}} if self.effort else {}

    def complete(self, *, system: str, messages: list[dict], max_tokens: int) -> LLMResult:
        # Düşünme token'ları görünmez ama output_tokens'a sayılır ve max_tokens'tan düşer;
        # effort, ne kadar düşüneceğini sınırlar.
        resp = self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            **self._ek(),
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        return LLMResult(
            text=text,
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
            stop_reason=resp.stop_reason,
        )

    def complete_tools(self, *, system: str, messages: list[dict], tools: list[dict],
                       max_tokens: int) -> ToolLLMResult:
        resp = self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            tools=tools,
            **self._ek(),
        )
        return ToolLLMResult(
            content=resp.content,  # SDK blokları: düşünme blokları değiştirilmeden geri gönderilmeli
            text="".join(b.text for b in resp.content if b.type == "text"),
            tool_calls=[ToolCall(b.id, b.name, dict(b.input)) for b in resp.content if b.type == "tool_use"],
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
            stop_reason=resp.stop_reason,
        )
