"""Basamak 3'ün betik katmanı: iddia–alıntı eşleştirme. Model kullanmaz.

Bir iddia ✅ birincil ya da 🟡 ikincil etiketliyse, alıntısı ajanın gerçekten okuduğu
sayfanın metninde birebir geçmelidir. Geçmiyorsa etiket ⛔ doğrulanamadı'ya düşürülür.
Anlam kontrolü (alıntı iddiayı gerçekten destekliyor mu) v2'de modelle yapılacak.
"""
from __future__ import annotations

import re

from app.db.repo import Repo
from app.schemas import Iddia
from app.tools.rss import normalize_url

_ESDEGER = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " "})


def _norm(s: str) -> str:
    s = s.translate(_ESDEGER).casefold()
    s = re.sub(r"\s+", " ", s)
    return s.strip(" .,;:!?\"'")


def alinti_var_mi(alinti: str, metin: str) -> bool:
    a = _norm(alinti)
    return bool(a) and a in _norm(metin)


def iddialari_denetle(iddialar: list[Iddia], repo: Repo) -> tuple[list[Iddia], list[str]]:
    """Dönüş: (düzeltilmiş iddialar, insan için notlar)."""
    sonuc, notlar = [], []
    for i in iddialar:
        if i.etiket == "dogrulanamadi":
            sonuc.append(i)
            continue
        sayfa = repo.get_page(normalize_url(i.kaynak or ""))
        if sayfa is None:
            notlar.append(f"⛔ okunmamış kaynak, etiket düşürüldü: {i.metin[:80]}")
        elif not alinti_var_mi(i.alinti or "", sayfa["text"]):
            notlar.append(f"⛔ alıntı kaynakta bulunamadı, etiket düşürüldü: {i.metin[:80]}")
        else:
            sonuc.append(i)
            continue
        sonuc.append(Iddia(metin=i.metin, etiket="dogrulanamadi", kaynak=i.kaynak, alinti=i.alinti))
    return sonuc, notlar
