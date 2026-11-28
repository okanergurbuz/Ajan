"""Kuru mod: model çağırmadan, şemaya uyan sahte yanıtlar döndürür.

Amaç para harcamadan tüm akışı (prompt, doğrulama, kayıt, maliyet tahmini) çalıştırmak.
"""
from __future__ import annotations

import json
import re

from app.llm import LLMResult, estimate_tokens

_KURU_NOTU = "[kuru mod: bu taslak sahte bir örnektir]"


def sample_draft(fmt: str, sutun: str = "ai-araclari") -> dict:
    ortak = {
        "sutun": sutun,
        "format": fmt,
        "slaytlar": [],
        "sahneler": [],
        "gorsel_metni": None,
        "iddialar": [],
        "eksik_bilgiler": [_KURU_NOTU],
    }
    if fmt == "carousel":
        return ortak | {
            "kanca": "Ders notlarını özete çeviren 3 yapay zekâ alışkanlığı",
            "slaytlar": [
                {"no": 1, "baslik": "Not yığınından özete", "metin": "3 alışkanlık, sıfır kurulum."},
                {"no": 2, "baslik": "1. Önce soru sor",
                 "metin": "Özeti istemeden önce sor: 'Bu konuda sınavda hangi sorular çıkar?'"},
                {"no": 3, "baslik": "2. Kendi cümlenle yaz",
                 "metin": "Her maddeyi tek cümleyle kendin yaz. Yazamadığın madde, anlamadığın maddedir."},
                {"no": 4, "baslik": "3. Kaynağa dön",
                 "metin": "Emin olmadığın her bilgiyi ders notunda bul. Bulamıyorsan sil."},
                {"no": 5, "baslik": "Kaydet, sınav haftası lazım", "metin": "Hangisini deneyeceksin? Yoruma yaz."},
            ],
            "aciklama": "Yapay zekâ özet çıkarır ama öğrenmeyi senin yerine yapmaz. 📌 Kaydet, sınav haftası lazım olacak.",
            "hashtagler": ["#yapayzeka", "#öğrenci", "#dersçalışma", "#verimlilik", "#üniversite"],
        }
    if fmt == "reel":
        return ortak | {
            "kanca": "Sınavdan önceki gece yapay zekâyı böyle kullan",
            "sahneler": [
                {"sure_sn": 4, "ekranda": "Sınav yarın, not 40 sayfa", "seslendirme": "Sınav yarın ve 40 sayfa not var."},
                {"sure_sn": 14, "ekranda": "Özet değil, soru iste",
                 "seslendirme": "Yapay zekâdan özet değil, bu notlardan çıkabilecek 10 soru iste."},
                {"sure_sn": 8, "ekranda": "Cevapları kendin yaz", "seslendirme": "Cevapları önce kendin yaz, sonra kontrol et."},
            ],
            "aciklama": "Özet okumak tanıdık gelir, soru çözmek öğretir. Sen nasıl çalışıyorsun?",
            "hashtagler": ["#yapayzeka", "#sınav", "#dersçalışma", "#öğrenci", "#üniversite"],
        }
    return ortak | {
        "kanca": "Yapay zekâ hızlandırır, anlamak senin işin",
        "gorsel_metni": "Yapay zekâ cevabı hızlandırır; anlamak hâlâ senin işin.",
        "aciklama": "Araç ne kadar iyi olursa olsun, son kontrol sende. Katılıyor musun?",
        "hashtagler": ["#motivasyon", "#yapayzeka", "#öğrenci", "#üniversite", "#verimlilik"],
    }


class DryClient:
    """LLMClient yerine geçer. Ağ yok, anahtar yok, maliyet yok."""

    def complete(self, *, system: str, messages: list[dict], max_tokens: int) -> LLMResult:
        ilk = messages[0]["content"]
        fmt = _alan(ilk, "Format") or "carousel"
        sutun = _alan(ilk, "Sütun") or "ai-araclari"
        text = json.dumps(sample_draft(fmt, sutun), ensure_ascii=False)
        prompt_text = system + "".join(m["content"] for m in messages)
        return LLMResult(text, estimate_tokens(prompt_text), estimate_tokens(text), "end_turn")


def _alan(text: str, ad: str) -> str | None:
    m = re.search(rf"^{ad}:\s*(\S+)", text, re.MULTILINE)
    return m.group(1) if m else None
