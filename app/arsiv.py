"""Arşiv: onaylanan ve paylaşılan gönderiler, insanın elle girdiği istatistikler, CSV dışa aktarma.

Hub (ui/hub.py) yalnız bu fonksiyonları çağırır. Model çağrısı yok, Instagram'a bağlantı yok:
istatistikleri insan Instagram'da görür ve buraya kendisi girer.
"""
from __future__ import annotations

import csv
import io
import json
from dataclasses import asdict, dataclass
from datetime import date, datetime

from app.db.repo import Repo

DURUMLAR: dict[str, tuple[str, ...]] = {
    "Hepsi": ("onaylandi", "paylasildi"),
    "Paylaşılan": ("paylasildi",),
    "Onaylanan (henüz paylaşılmadı)": ("onaylandi",),
}
DURUM_ADI = {"onaylandi": "onaylandı", "paylasildi": "paylaşıldı"}


class IstatistikHatasi(ValueError):
    pass


@dataclass
class ArsivSatiri:
    id: int
    durum: str                 # onaylandi | paylasildi
    paylasim: str | None       # yerel tarih YYYY-MM-DD
    onay: str | None
    kanca: str
    sutun: str | None
    format: str | None
    link: str | None
    kaynak: str | None
    kaynak_url: str | None
    begeni: int | None
    kaydetme: int | None
    erisim: int | None
    olcum_gunu: str | None
    kacinci_gun: int | None    # ölçüm, paylaşımdan kaç gün sonra
    metin: str                 # arama için: kanca + açıklama + slayt/sahne metinleri


def yerel_tarih(iso_utc: str | None) -> str | None:
    return datetime.fromisoformat(iso_utc).astimezone().date().isoformat() if iso_utc else None


def _arama_metni(payload_json: str) -> str:
    d = json.loads(payload_json)
    parcalar = [d.get("kanca", ""), d.get("aciklama", ""), d.get("gorsel_metni") or "", " ".join(d.get("hashtagler", []))]
    parcalar += [f"{s.get('baslik', '')} {s.get('metin', '')}" for s in d.get("slaytlar", [])]
    parcalar += [f"{s.get('ekranda', '')} {s.get('seslendirme', '')}" for s in d.get("sahneler", [])]
    return " ".join(parcalar)


def _kucuk(s: str) -> str:
    """Aramada büyük/küçük harf ve noktalı/noktasız i farkı gözetilmez (Türkçe ve İngilizce kelimeler karışık)."""
    return s.replace("İ", "i").replace("I", "i").replace("ı", "i").casefold()


def satirlar(repo: Repo, durum: str = "Hepsi", arama: str = "", sutun: str | None = None) -> list[ArsivSatiri]:
    sonuc = []
    for r in repo.archive_rows(DURUMLAR[durum]):
        paylasim = yerel_tarih(r["shared_at"])
        gun = ((date.fromisoformat(r["measured_on"]) - date.fromisoformat(paylasim)).days
               if r["measured_on"] and paylasim else None)
        sonuc.append(ArsivSatiri(
            id=r["id"], durum=r["status"], paylasim=paylasim, onay=yerel_tarih(r["approved_at"]),
            kanca=r["hook"] or "", sutun=r["pillar"], format=r["format"], link=r["link"],
            kaynak=r["news_source"], kaynak_url=r["news_url"], begeni=r["likes"], kaydetme=r["saves"],
            erisim=r["reach"], olcum_gunu=r["measured_on"], kacinci_gun=gun,
            metin=_arama_metni(r["payload_json"])))
    if sutun:
        sonuc = [s for s in sonuc if s.sutun == sutun]
    if arama.strip():
        aranan = _kucuk(arama.strip())
        sonuc = [s for s in sonuc if aranan in _kucuk(s.metin)]
    return sonuc


@dataclass
class ArsivOzeti:
    paylasilan: int
    bu_ay_paylasilan: int
    istatistikli: int
    ort_kaydetme: float | None


def ozet(rows: list[ArsivSatiri], bugun: date | None = None) -> ArsivOzeti:
    bugun = bugun or date.today()
    paylasilan = [s for s in rows if s.durum == "paylasildi"]
    bu_ay = [s for s in paylasilan if s.paylasim and s.paylasim[:7] == bugun.isoformat()[:7]]
    kaydetmeler = [s.kaydetme for s in paylasilan if s.kaydetme is not None]
    return ArsivOzeti(paylasilan=len(paylasilan), bu_ay_paylasilan=len(bu_ay),
                      istatistikli=len([s for s in paylasilan if s.olcum_gunu]),
                      ort_kaydetme=sum(kaydetmeler) / len(kaydetmeler) if kaydetmeler else None)


def _sayi(ad: str, deger) -> int | None:
    if deger is None or deger == "":
        return None
    if isinstance(deger, float) and not deger.is_integer():
        raise IstatistikHatasi(f"{ad} tam sayı olmalı")
    try:
        n = int(deger)
    except (TypeError, ValueError):
        raise IstatistikHatasi(f"{ad} bir sayı olmalı") from None
    if n < 0:
        raise IstatistikHatasi(f"{ad} negatif olamaz")
    return n


def istatistik_ekle(repo: Repo, post_id: int, *, olcum_gunu: date, begeni=None, kaydetme=None, erisim=None,
                    not_: str | None = None, bugun: date | None = None) -> int:
    """Paylaşılmış bir gönderiye bir ölçüm ekler. Eski ölçümler silinmez; arşiv en sonuncusunu gösterir."""
    p = repo.get_post(post_id)
    if p is None:
        raise IstatistikHatasi(f"gönderi #{post_id} yok")
    if p["status"] != "paylasildi":
        raise IstatistikHatasi("istatistik yalnız 'paylaşıldı' işaretli gönderiye girilir")
    degerler = {"beğeni": _sayi("beğeni", begeni), "kaydetme": _sayi("kaydetme", kaydetme),
                "erişim": _sayi("erişim", erisim)}
    if all(v is None for v in degerler.values()):
        raise IstatistikHatasi("en az bir sayı gir")
    if olcum_gunu > (bugun or date.today()):
        raise IstatistikHatasi("ölçüm günü gelecekte olamaz")
    paylasim = next((yerel_tarih(r["created_at"]) for r in reversed(repo.reviews_for_post(post_id))
                     if r["action"] == "paylasildi"), None)
    if paylasim and olcum_gunu < date.fromisoformat(paylasim):
        raise IstatistikHatasi(f"ölçüm günü paylaşımdan ({paylasim}) önce olamaz")
    return repo.add_post_stat(post_id=post_id, measured_on=olcum_gunu.isoformat(), likes=degerler["beğeni"],
                              saves=degerler["kaydetme"], reach=degerler["erişim"],
                              note=(not_ or "").strip() or None)


# --- CSV (Türkçe Excel: ';' ayırıcı, UTF-8 BOM) ------------------------------------

CSV_SUTUNLARI = [("id", "#"), ("durum", "durum"), ("paylasim", "paylaşım"), ("onay", "onay"), ("kanca", "kanca"),
                 ("sutun", "sütun"), ("format", "format"), ("link", "instagram"), ("kaynak", "kaynak"),
                 ("kaynak_url", "kaynak adresi"), ("begeni", "beğeni"), ("kaydetme", "kaydetme"),
                 ("erisim", "erişim"), ("olcum_gunu", "ölçüm günü"), ("kacinci_gun", "kaçıncı gün")]


def _hucre(v) -> str:
    if v is None:
        return ""
    s = str(v)
    # Excel '=', '+', '-', '@' ile başlayan hücreyi formül sayar; model/kaynak metni formül olarak çalışmasın
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def csv_metni(rows: list[ArsivSatiri]) -> bytes:
    tampon = io.StringIO()
    w = csv.writer(tampon, delimiter=";", lineterminator="\r\n")
    w.writerow([baslik for _, baslik in CSV_SUTUNLARI])
    for s in rows:
        d = asdict(s) | {"durum": DURUM_ADI.get(s.durum, s.durum)}
        w.writerow([_hucre(d[alan]) for alan, _ in CSV_SUTUNLARI])
    return tampon.getvalue().encode("utf-8-sig")
