"""Prompt dosyalarını yükler. Prompt'lar insanındır; ajan değiştiremez."""
from __future__ import annotations

import json
import re
from pathlib import Path

_DIR = Path(__file__).parent
_HTML_COMMENT = re.compile(r"<!--.*?-->\s*", re.DOTALL)


def load_prompt(name: str) -> str:
    text = (_DIR / f"{name}.md").read_text(encoding="utf-8")
    text = _HTML_COMMENT.sub("", text)  # insan notları modele gitmez
    if "{{SEMA}}" in text:
        from app.schemas import PostDraft
        sema = json.dumps(PostDraft.model_json_schema(), ensure_ascii=False, indent=1)
        text = text.replace("{{SEMA}}", sema)
    return text.strip()
