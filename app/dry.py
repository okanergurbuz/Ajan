"""Kuru mod: model çağırmadan, şemaya uyan sahte yanıtlar döndürür.

Amaç para harcamadan tüm akışı (prompt, doğrulama, kayıt, maliyet tahmini) çalıştırmak.
"""
from __future__ import annotations

import json
import re

from app.llm import LLMResult, ToolCall, ToolLLMResult, estimate_tokens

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
        prompt_text = system + "".join(m["content"] for m in messages)
        metinler = _blok(ilk, "taslak_metinleri")
        if metinler:  # nokta düzeltme isteği: kancaya işaret koyan tek bir düzeltme döndür
            kanca = re.match(r"\[kanca\] (.*)", metinler).group(1)
            text = json.dumps({"duzeltmeler": [{"yer": "kanca", "eski": kanca, "yeni": kanca + " (düzeltildi)"}],
                               "cikarilacak_iddialar": []}, ensure_ascii=False)
            return LLMResult(text, estimate_tokens(prompt_text), estimate_tokens(text), "end_turn")
        fmt = _alan(ilk, "Format") or "carousel"
        sutun = _alan(ilk, "Sütun") or "ai-araclari"
        taslak = sample_draft(fmt, sutun)
        arastirma = _blok(ilk, "arastirma")
        if arastirma:  # kaynaklı mod: araştırmanın iddialarını aynen taşı (alıntı denetimi çalışsın)
            taslak["iddialar"] = json.loads(arastirma)["iddialar"]
        text = json.dumps(taslak, ensure_ascii=False)
        return LLMResult(text, estimate_tokens(prompt_text), estimate_tokens(text), "end_turn")


class DryClassifierClient:
    """Başlığa bakarak sabit sınıflama yapar: indirim/rapor ilgisiz, gerisi değerli."""

    def complete(self, *, system: str, messages: list[dict], max_tokens: int) -> LLMResult:
        haberler = json.loads(_blok(messages[0]["content"], "haberler") or "[]")
        sonuclar = []
        for h in haberler:
            b = h["baslik"].casefold()
            ilgisiz = any(k in b for k in ("indirim", "report", "rapor"))
            sonuclar.append({"id": h["id"], "sutun": "ilgisiz" if ilgisiz else "ai-araclari",
                             "puan": 0.2 if ilgisiz else 0.85, "supheli": False,
                             "gerekce": "kuru mod sınıflaması"})
        text = json.dumps({"sonuclar": sonuclar}, ensure_ascii=False)
        prompt_text = system + "".join(m["content"] for m in messages)
        return LLMResult(text, estimate_tokens(prompt_text), estimate_tokens(text), "end_turn")


class DryResearchClient:
    """Önce haberin sayfasını okur, sonra sayfadan birebir alıntıyla final JSON döndürür."""

    def complete_tools(self, *, system: str, messages: list[dict], tools: list[dict],
                       max_tokens: int) -> ToolLLMResult:
        haber = json.loads(_blok(messages[0]["content"], "haber"))
        sayfa = None
        for m in messages:
            if m["role"] == "user" and isinstance(m["content"], list):
                for b in m["content"]:
                    if b.get("type") == "tool_result" and not b.get("is_error"):
                        sayfa = json.loads(b["content"])
        prompt_tokens = estimate_tokens(system + json.dumps(messages, ensure_ascii=False, default=str))
        if sayfa is None:
            call = ToolCall(f"kuru_{len(messages)}", "sayfa_oku", {"url": haber["url"]})
            content = [{"type": "tool_use", "id": call.id, "name": call.name, "input": call.input}]
            return ToolLLMResult(content, "", [call], prompt_tokens, 40, "tool_use")
        metin = sayfa["metin"]
        alinti = metin.split(". ")[0][:200]
        etiket = "birincil" if haber["kaynak_turu"] == "resmi" else "ikincil"
        sonuc = {
            "ozet": f"[kuru mod] {haber['baslik']} — sayfadaki ilk bilgiye dayanan örnek özet.",
            "iddialar": [{"metin": "Sayfadaki ilk bilgi (kuru mod örneği).", "etiket": etiket,
                          "kaynak": sayfa["url"], "alinti": alinti}],
            "deger": True, "gerekce": "kuru mod: her haber değerli sayılır",
            "onerilen_aci": "öğrenci bunu nasıl kullanır", "tekrar_mi": False,
            "supheli_icerik": "sayfada talimat benzeri metin var" if "talimat" in metin.casefold() else None,
        }
        text = json.dumps(sonuc, ensure_ascii=False)
        return ToolLLMResult([{"type": "text", "text": text}], text, [], prompt_tokens,
                             estimate_tokens(text), "end_turn")


class DryCheckerClient:
    """Her iddiayı 'destekleniyor' sayar, gövdede sorun bulmaz (kuru modda kabul yolu)."""

    def complete(self, *, system: str, messages: list[dict], max_tokens: int) -> LLMResult:
        taslak = json.loads(_blok(messages[0]["content"], "taslak") or "{}")
        sonuc = {"iddialar": [{"no": i["no"], "karar": "destekleniyor", "gerekce": "kuru mod"}
                              for i in taslak.get("iddialar", [])],
                 "desteksiz_ifadeler": [], "ozet": "Kuru mod denetimi: sorun bulunmadı."}
        text = json.dumps(sonuc, ensure_ascii=False)
        prompt_text = system + "".join(m["content"] for m in messages)
        return LLMResult(text, estimate_tokens(prompt_text), estimate_tokens(text), "end_turn")


def _alan(text: str, ad: str) -> str | None:
    m = re.search(rf"^{ad}:\s*(\S+)", text, re.MULTILINE)
    return m.group(1) if m else None


def _blok(text: str, ad: str) -> str | None:
    """Etiketli veri bloğunu bul. Blok etiketleri kendi satırındadır; cümle içindeki
    '<ad> bloğu ...' gibi anmalar eşleşmez."""
    m = re.search(rf"^<{ad}>\n(.*?)\n</{ad}>$", text, re.DOTALL | re.MULTILINE)
    return m.group(1) if m else None
