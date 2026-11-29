"""İnsanın kararları: onay, ret, düzenleme, paylaşıldı işareti — ve bunlardan çıkan metrikler.

Hub (ui/hub.py) yalnız bu fonksiyonları çağırır. Hiçbir fonksiyon Instagram'a ya da başka bir
yere bir şey göndermez: 'paylaşıldı' işaretini insan, paylaşımı kendisi yaptıktan sonra koyar.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from difflib import SequenceMatcher

from app.audit import taslak_metinleri
from app.budget import period_starts
from app.config import Settings
from app.db.repo import Repo
from app.schemas import PostDraft

RET_NEDENLERI: dict[str, str] = {
    "ton": "Ton / ses bana uymuyor",
    "uzunluk": "Çok uzun ya da çok kısa",
    "ilgisiz": "Konu kitleye uygun değil",
    "bilgi": "Yanlış ya da şüpheli bilgi",
    "tekrar": "Daha önce yapılmış",
    "format": "Format uygun değil",
    "diger": "Diğer",
}

# işlem → izin verilen mevcut durumlar
_IZINLI = {
    "onay": {"taslak"},
    "ret": {"taslak", "onaylandi"},
    "duzenleme": {"taslak", "onaylandi"},
    "paylasildi": {"onaylandi"},
}


class KararHatasi(ValueError):
    pass


def _post(repo: Repo, post_id: int, islem: str):
    p = repo.get_post(post_id)
    if p is None:
        raise KararHatasi(f"taslak #{post_id} yok")
    if p["status"] not in _IZINLI[islem]:
        raise KararHatasi(f"'{p['status']}' durumundaki taslağa '{islem}' uygulanamaz")
    return p


def gorunen_metin(payload_json: str) -> str:
    """Düzenleme oranı için: okuyucunun gördüğü tüm metin, tek parça."""
    d = PostDraft.model_validate_json(payload_json)
    return "\n".join(m for _, m in taslak_metinleri(d))


def duzenleme_orani(once_json: str, sonra_json: str) -> float:
    """0 = hiç değişmedi, 1 = tamamen değişti."""
    return round(1 - SequenceMatcher(None, gorunen_metin(once_json), gorunen_metin(sonra_json)).ratio(), 4)


def onayla(repo: Repo, post_id: int, note: str | None = None) -> float:
    """Onaylar; makinenin ilk hâline göre toplam düzenleme oranını kaydeder ve döndürür."""
    p = _post(repo, post_id, "onay")
    duzenlemeler = [r for r in repo.reviews_for_post(post_id) if r["action"] == "duzenleme"]
    ilk = duzenlemeler[0]["before_json"] if duzenlemeler else p["payload_json"]
    oran = duzenleme_orani(ilk, p["payload_json"])
    repo.add_review(post_id=post_id, action="onay", note=note, edit_ratio=oran)
    repo.update_post(post_id, status="onaylandi")
    return oran


def reddet(repo: Repo, post_id: int, reason: str, note: str | None = None) -> None:
    if reason not in RET_NEDENLERI:
        raise KararHatasi(f"bilinmeyen ret nedeni: {reason}")
    _post(repo, post_id, "ret")
    repo.add_review(post_id=post_id, action="ret", reason=reason, note=(note or "").strip() or None)
    repo.update_post(post_id, status="reddedildi")


def duzenle(repo: Repo, post_id: int, yeni: dict) -> float:
    """Yeni hâli şemayla doğrular, kaydeder. İddialar değiştirilemez (kaynak bütünlüğü).
    Dönüş: bu düzenlemenin oranı."""
    p = _post(repo, post_id, "duzenleme")
    eski = json.loads(p["payload_json"])
    if yeni.get("iddialar", eski["iddialar"]) != eski["iddialar"]:
        raise KararHatasi("iddialar hub'dan düzenlenemez")
    taslak = PostDraft.model_validate({**eski, **yeni, "iddialar": eski["iddialar"]})  # şema hatası yükselir
    sonra = taslak.model_dump_json()
    oran = duzenleme_orani(p["payload_json"], sonra)
    if oran == 0:
        return 0.0
    repo.add_review(post_id=post_id, action="duzenleme", before_json=p["payload_json"], after_json=sonra,
                    edit_ratio=oran)
    repo.update_post(post_id, payload_json=sonra)
    return oran


def paylasildi_isaretle(repo: Repo, post_id: int, link: str | None = None) -> None:
    _post(repo, post_id, "paylasildi")
    link = (link or "").strip() or None
    if link and not link.startswith(("https://www.instagram.com/", "https://instagram.com/")):
        raise KararHatasi("link bir Instagram gönderi adresi olmalı (https://www.instagram.com/...)")
    repo.add_review(post_id=post_id, action="paylasildi", link=link)
    repo.update_post(post_id, status="paylasildi")


# --- metrikler ------------------------------------------------------------------------

@dataclass
class Metrikler:
    bugun_usd: float
    ay_usd: float
    gunluk_tavan: float
    aylik_tavan: float
    onaylanan: int
    reddedilen: int
    paylasilan: int
    onay_orani: float | None             # insanın karar verdiği taslaklarda
    ort_duzenleme: float | None          # onaylanan taslaklarda, makinenin ilk hâline göre
    onay_basina_usd: float | None        # tüm zamanların gerçek harcaması / tüm onaylar
    ret_nedenleri: list[tuple[str, int]] = field(default_factory=list)
    bekci_ilk_tur: dict[str, int] = field(default_factory=dict)
    asama_maliyeti: list = field(default_factory=list)


def metrikler(repo: Repo, settings: Settings, now: datetime | None = None) -> Metrikler:
    gun, ay = period_starts(now)
    sayim = repo.review_counts()
    onay = sayim.get("onay", 0) + sayim.get("paylasildi", 0)
    ret = sayim.get("ret", 0)
    oranlar = repo.approval_edit_ratios()
    ay_usd = repo.spent_since(ay)
    toplam_usd = repo.spent_since("")
    return Metrikler(
        bugun_usd=repo.spent_since(gun), ay_usd=ay_usd,
        gunluk_tavan=settings.daily_budget_usd, aylik_tavan=settings.monthly_budget_usd,
        onaylanan=onay, reddedilen=ret, paylasilan=sayim.get("paylasildi", 0),
        onay_orani=onay / (onay + ret) if onay + ret else None,
        ort_duzenleme=sum(oranlar) / len(oranlar) if oranlar else None,
        onay_basina_usd=toplam_usd / onay if onay else None,
        ret_nedenleri=[(RET_NEDENLERI.get(r or "", r or "?"), n) for r, n in repo.reject_reasons()],
        bekci_ilk_tur=repo.audit_verdicts(first_round_only=True),
        asama_maliyeti=repo.cost_by_agent(ay),
    )
