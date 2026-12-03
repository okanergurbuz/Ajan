"""Slayt basıcı: onaylı carousel metnini insanın seçtiği tasarımla 1080×1350 PNG'lere basar (0 token).

Model çağırmaz, Instagram'a bağlanmaz: çıktı yalnız indirilecek dosyalardır; paylaşımı insan yapar.
Tasarım (renk, yazı tipi, boyut, hizalama, köşe yazısı, arka plan görselleri) her seferinde insandan gelir;
denemeler `slide_designs` tablosunda adla, gönderide kullanılan tasarım `post_designs` tablosunda saklanır.
Metin sığmazsa önce yazı küçülür; en küçük boyutta da sığmazsa slayt uyarıyla döner (metin sessizce kesilmez).
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import zipfile
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

GENISLIK, YUKSEKLIK = 1080, 1350          # Instagram 4:5 dikey
KENAR = 96
ROLLER = ("kapak", "ic", "son")
BOYUTLAR = {"küçük": 0.85, "orta": 1.0, "büyük": 1.15}
HIZALAMALAR = ("sol", "orta")
DIKEYLER = ("orta", "üst")
# (başlık, metin) piksel boyutu; rol → taban boyut. En küçük sınır: başlık 40, metin 28.
TABAN = {"kapak": (92, 44), "ic": (68, 42), "son": (68, 42)}
EN_KUCUK = (40, 28)
FONT_KLASORU = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
# Türkçe karakter destekleyen, Windows'ta yüklü gelen yazı tipleri: ad → (normal, kalın; None = aynı dosya)
FONTLAR = {
    "Segoe UI": ("segoeui.ttf", "segoeuib.ttf"),
    "Bahnschrift": ("bahnschrift.ttf", None),
    "Georgia": ("georgia.ttf", "georgiab.ttf"),
    "Calibri": ("calibri.ttf", "calibrib.ttf"),
    "Arial": ("arial.ttf", "arialbd.ttf"),
    "Verdana": ("verdana.ttf", "verdanab.ttf"),
    "Trebuchet MS": ("trebuc.ttf", "trebucbd.ttf"),
}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_SABLON_ADI = re.compile(r"^[0-9a-f]{16}\.(png|jpg)$")
SABLON_EN_BUYUK = 15 * 1024 * 1024


@dataclass
class Tasarim:
    arka_renk: str = "#111827"
    yazi_renk: str = "#F9FAFB"
    vurgu_renk: str = "#60A5FA"
    yazi_tipi: str = "Segoe UI"
    boyut: str = "orta"
    hizalama: str = "sol"
    dikey: str = "orta"
    kose_yazi: str = ""
    numara: bool = True
    gorseller: dict[str, str] = field(default_factory=dict)   # rol → data/sablon içindeki dosya adı

    def dogrula(self) -> "Tasarim":
        for ad in ("arka_renk", "yazi_renk", "vurgu_renk"):
            if not _HEX.match(getattr(self, ad) or ""):
                raise ValueError(f"{ad} #RRGGBB biçiminde olmalı")
        if self.yazi_tipi not in FONTLAR:
            raise ValueError(f"bilinmeyen yazı tipi: {self.yazi_tipi}")
        if self.boyut not in BOYUTLAR:
            raise ValueError(f"boyut {', '.join(BOYUTLAR)} olmalı")
        if self.hizalama not in HIZALAMALAR:
            raise ValueError("hizalama 'sol' ya da 'orta' olmalı")
        if self.dikey not in DIKEYLER:
            raise ValueError("dikey yerleşim 'orta' ya da 'üst' olmalı")
        if len(self.kose_yazi) > 40:
            raise ValueError("köşe yazısı en fazla 40 karakter")
        for rol, ad in self.gorseller.items():
            if rol not in ROLLER or not _SABLON_ADI.match(ad):
                raise ValueError(f"geçersiz arka plan görseli: {rol}={ad}")
        return self

    def json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, sort_keys=True)

    @classmethod
    def from_json(cls, metin: str | None) -> "Tasarim":
        if not metin:
            return cls()
        veri = json.loads(metin)
        bilinen = {k: v for k, v in veri.items() if k in cls.__dataclass_fields__}
        return cls(**bilinen).dogrula()


@dataclass
class Slayt:
    no: int
    png: bytes
    uyari: str | None = None


def mevcut_fontlar() -> list[str]:
    return [ad for ad, (normal, _) in FONTLAR.items() if (FONT_KLASORU / normal).exists()]


@lru_cache(maxsize=256)
def _font(ad: str, kalin: bool, boyut: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    normal, kalin_dosya = FONTLAR.get(ad, FONTLAR["Segoe UI"])
    dosya = FONT_KLASORU / (kalin_dosya if kalin and kalin_dosya else normal)
    if not dosya.exists():
        return ImageFont.load_default(boyut)
    f = ImageFont.truetype(str(dosya), boyut)
    if kalin and kalin_dosya is None:      # değişken yazı tipi (Bahnschrift): kalın kesimi seç
        try:
            f.set_variation_by_name("Bold")
        except (OSError, ValueError, AttributeError):
            pass
    return f


def _satirlara_bol(metin: str, font, genislik: int) -> list[str]:
    satirlar: list[str] = []
    for paragraf in (metin or "").split("\n"):
        satir = ""
        for kelime in paragraf.split():
            aday = f"{satir} {kelime}".strip()
            if font.getlength(aday) <= genislik:
                satir = aday
                continue
            if satir:
                satirlar.append(satir)
            while font.getlength(kelime) > genislik:     # tek başına sığmayan çok uzun kelime
                kes = len(kelime)
                while kes > 1 and font.getlength(kelime[:kes]) > genislik:
                    kes -= 1
                satirlar.append(kelime[:kes])
                kelime = kelime[kes:]
            satir = kelime
        satirlar.append(satir)
    return satirlar


def _yerlesim(baslik: str, metin: str, t: Tasarim, rol: str, alan_y: int):
    """Sığan en büyük yazı boyutunu bulur. Dönüş: (başlık fontu, satırları, metin fontu, satırları, yükseklik, sığdı mı)."""
    olcek = BOYUTLAR[t.boyut]
    b_boy, m_boy = (round(x * olcek) for x in TABAN[rol])
    genislik = GENISLIK - 2 * KENAR
    while True:
        bf, mf = _font(t.yazi_tipi, True, b_boy), _font(t.yazi_tipi, False, m_boy)
        bs = _satirlara_bol(baslik, bf, genislik) if baslik else []
        ms = _satirlara_bol(metin, mf, genislik) if metin else []
        yukseklik = (len(bs) * round(b_boy * 1.2) + (round(b_boy * 0.6) if bs and ms else 0)
                     + len(ms) * round(m_boy * 1.35))
        if yukseklik <= alan_y:
            return bf, bs, mf, ms, yukseklik, True
        if b_boy <= EN_KUCUK[0] and m_boy <= EN_KUCUK[1]:
            return bf, bs, mf, ms, yukseklik, False
        b_boy, m_boy = max(EN_KUCUK[0], int(b_boy * 0.92)), max(EN_KUCUK[1], int(m_boy * 0.92))


def _renk(hex_: str) -> tuple[int, int, int]:
    return tuple(int(hex_[i:i + 2], 16) for i in (1, 3, 5))


def _arka_plan(t: Tasarim, rol: str, sablon_klasoru: Path | None) -> Image.Image:
    ad = t.gorseller.get(rol) or t.gorseller.get("ic")       # rolün görseli yoksa iç slaytınki
    if ad and sablon_klasoru and (sablon_klasoru / ad).exists():
        g = Image.open(sablon_klasoru / ad).convert("RGB")
        oran = max(GENISLIK / g.width, YUKSEKLIK / g.height)          # kapla, taşanı ortadan kırp
        g = g.resize((max(GENISLIK, round(g.width * oran)), max(YUKSEKLIK, round(g.height * oran))), Image.LANCZOS)
        sol, ust = (g.width - GENISLIK) // 2, (g.height - YUKSEKLIK) // 2
        return g.crop((sol, ust, sol + GENISLIK, ust + YUKSEKLIK))
    return Image.new("RGB", (GENISLIK, YUKSEKLIK), _renk(t.arka_renk))


def _ciz(no: int, toplam: int, baslik: str, metin: str, t: Tasarim, sablon_klasoru: Path | None) -> Slayt:
    rol = "kapak" if no == 1 else ("son" if no == toplam and toplam > 1 else "ic")
    img = _arka_plan(t, rol, sablon_klasoru)
    d = ImageDraw.Draw(img)
    ust, alt = KENAR + 40, YUKSEKLIK - KENAR - 70                     # altta köşe yazısı ve numara payı
    bf, bs, mf, ms, yukseklik, sigdi = _yerlesim(baslik, metin, t, rol, alt - ust)
    y = ust + max(0, (alt - ust - yukseklik) // 2) if t.dikey == "orta" else ust + 40

    def satir_yaz(satirlar, font, renk, adim):
        nonlocal y
        for s in satirlar:
            x = KENAR if t.hizalama == "sol" else (GENISLIK - font.getlength(s)) / 2
            d.text((x, y), s, font=font, fill=_renk(renk))
            y += adim

    satir_yaz(bs, bf, t.vurgu_renk, round(bf.size * 1.2) if hasattr(bf, "size") else 48)
    if bs and ms:
        y += round(bf.size * 0.6) if hasattr(bf, "size") else 24
    satir_yaz(ms, mf, t.yazi_renk, round(mf.size * 1.35) if hasattr(mf, "size") else 40)

    kucuk = _font(t.yazi_tipi, False, 30)
    taban = YUKSEKLIK - KENAR + 8
    if t.kose_yazi:
        d.text((KENAR, taban), t.kose_yazi, font=kucuk, fill=_renk(t.yazi_renk))
    if t.numara and toplam > 1:
        etiket = f"{no}/{toplam}"
        d.text((GENISLIK - KENAR - kucuk.getlength(etiket), taban), etiket, font=kucuk, fill=_renk(t.yazi_renk))

    tampon = io.BytesIO()
    img.save(tampon, format="PNG", optimize=True)
    uyari = None if sigdi else f"slayt {no} en küçük yazı boyutunda da sığmıyor: metni kısalt"
    return Slayt(no=no, png=tampon.getvalue(), uyari=uyari)


def uret(draft: dict, tasarim: Tasarim, sablon_klasoru: Path | None = None) -> list[Slayt]:
    """Carousel taslağının (PostDraft sözlüğü) her slaytı için bir PNG."""
    tasarim.dogrula()
    slaytlar = sorted(draft.get("slaytlar") or [], key=lambda s: s["no"])
    if not slaytlar:
        raise ValueError("bu taslakta slayt yok (yalnız carousel basılır)")
    return [_ciz(i, len(slaytlar), s.get("baslik", ""), s.get("metin", ""), tasarim, sablon_klasoru)
            for i, s in enumerate(slaytlar, 1)]


def zip_uret(slaytlar: list[Slayt]) -> bytes:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for s in slaytlar:
            z.writestr(f"slayt_{s.no:02d}.png", s.png)
    return tampon.getvalue()


def aciklama_metni(draft: dict, kaynak: str | None) -> str:
    """Instagram açıklaması: metin, kaynak satırı (yoksa eklenir), hashtag'ler."""
    parca = [(draft.get("aciklama") or "").strip()]
    if kaynak and "kaynak:" not in parca[0].casefold():
        parca.append(f"Kaynak: {kaynak}")
    etiketler = " ".join(draft.get("hashtagler") or [])
    if etiketler:
        parca.append(etiketler)
    return "\n\n".join(p for p in parca if p)


def sablon_kaydet(veri: bytes, klasor: Path) -> str:
    """Yüklenen arka plan görselini doğrular ve içerik özetiyle adlandırıp saklar (üzerine yazmaz, silmez)."""
    if len(veri) > SABLON_EN_BUYUK:
        raise ValueError("görsel en fazla 15 MB olabilir")
    try:
        with Image.open(io.BytesIO(veri)) as g:
            g.verify()
            bicim = g.format
    except Exception as e:  # noqa: BLE001 — bozuk ya da görsel olmayan dosya
        raise ValueError("geçerli bir PNG ya da JPEG değil") from e
    uzanti = {"PNG": "png", "JPEG": "jpg"}.get(bicim)
    if uzanti is None:
        raise ValueError("yalnız PNG ya da JPEG yüklenebilir")
    ad = f"{hashlib.sha1(veri).hexdigest()[:16]}.{uzanti}"
    klasor.mkdir(parents=True, exist_ok=True)
    if not (klasor / ad).exists():
        (klasor / ad).write_bytes(veri)
    return ad
