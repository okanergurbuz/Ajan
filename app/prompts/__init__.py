"""Prompt dosyalarını yükler. Prompt'lar insanındır; ajan değiştiremez."""
from __future__ import annotations

import json
import re
from pathlib import Path

_DIR = Path(__file__).parent
_HTML_COMMENT = re.compile(r"<!--.*?-->\s*", re.DOTALL)


def _schema_for(name: str):
    from app import schemas
    return {
        "writer": schemas.PostDraft,
        "classifier": schemas.SiniflamaCiktisi,
        "researcher": schemas.ArastirmaSonucu,
        "checker": schemas.DenetimSonucu,
    }[name]


def load_prompt(name: str) -> str:
    text = (_DIR / f"{name}.md").read_text(encoding="utf-8")
    text = _HTML_COMMENT.sub("", text)  # insan notları modele gitmez
    if "{{SEMA}}" in text:
        sema = json.dumps(_schema_for(name).model_json_schema(), ensure_ascii=False, indent=1)
        text = text.replace("{{SEMA}}", sema)
    return text.strip()
