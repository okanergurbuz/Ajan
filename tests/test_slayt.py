"""Slayt basıcı: PNG boyutu, tasarımın çıktıya yansıması, sığdırma uyarısı, ZIP, açıklama, kayıtlar (0 token)."""
import io
import json
import zipfile

import pytest
from PIL import Image

from app import slayt
from app.dry import sample_draft

T = slayt.Tasarim


def taslak(**degisen) -> dict:
    return sample_draft("carousel") | degisen


def resim(s: slayt.Slayt) -> Image.Image:
    return Image.open(io.BytesIO(s.png)).convert("RGB")


def icerik_kutusu(img: Image.Image, arka: str) -> tuple[int, int, int, int]:
    """Arka plandan farklı piksellerin sınırı (yazının kapladığı alan)."""
    zemin = Image.new("RGB", img.size, slayt._renk(arka))
    from PIL import ImageChops
    return ImageChops.difference(img, zemin).getbbox()


def test_her_slayt_icin_1080x1350_png():
    d = taslak()
    sonuc = slayt.uret(d, T())
    assert [s.no for s in sonuc] == [s["no"] for s in d["slaytlar"]]
    for s in sonuc:
        img = Image.open(io.BytesIO(s.png))
        assert img.format == "PNG" and img.size == (1080, 1350) and s.uyari is None


def test_arka_plan_ve_yazi_renkleri_cikiya_yansir():
    t = T(arka_renk="#FF0000", yazi_renk="#00FF00", vurgu_renk="#0000FF", numara=False)
    img = resim(slayt.uret(taslak(), t)[1])
    assert img.getpixel((5, 5)) == (255, 0, 0)
    renkler = {r for _, r in img.getcolors(1080 * 1350)}
    assert (0, 0, 255) in renkler and (0, 255, 0) in renkler      # başlık vurgu, metin yazı rengiyle


def test_hizalama_sol_ve_orta():
    tek = taslak(slaytlar=[{"no": 1, "baslik": "Kısa", "metin": "Kısa metin."},
                           {"no": 2, "baslik": "Kısa", "metin": "Kısa metin."}])
    sol = icerik_kutusu(resim(slayt.uret(tek, T(hizalama="sol", numara=False))[1]), T().arka_renk)
    orta = icerik_kutusu(resim(slayt.uret(tek, T(hizalama="orta", numara=False))[1]), T().arka_renk)
    assert sol[0] == pytest.approx(slayt.KENAR, abs=8) and orta[0] > sol[0] + 200


def test_dikey_yerlesim_orta_ve_ust():
    d = taslak()
    ust = icerik_kutusu(resim(slayt.uret(d, T(dikey="üst", numara=False))[1]), T().arka_renk)
    orta = icerik_kutusu(resim(slayt.uret(d, T(dikey="orta", numara=False))[1]), T().arka_renk)
    assert orta[1] > ust[1] + 100                       # ortada başlayan içerik daha aşağıda
    assert abs((orta[1] + orta[3]) / 2 - 1350 / 2) < 120  # ve kabaca ortalanmış


def test_kose_yazisi_ve_numara_altta_gorunur():
    d = taslak()
    yok = resim(slayt.uret(d, T(kose_yazi="", numara=False))[0])
    var = resim(slayt.uret(d, T(kose_yazi="@sayfam", numara=True))[0])
    alt = (0, 1350 - slayt.KENAR, 1080, 1350)
    assert icerik_kutusu(yok.crop(alt), T().arka_renk) is None
    assert icerik_kutusu(var.crop(alt), T().arka_renk) is not None


def test_turkce_karakterler_yazi_tipinde_var():
    for ad in slayt.mevcut_fontlar():
        f = slayt._font(ad, False, 60)
        assert f.getmask("ğ").getbbox() != f.getmask("g").getbbox(), ad
        assert f.getmask("İ").getbbox() != f.getmask("I").getbbox(), ad


def test_uzun_metin_kuculur_sigmazsa_uyarir():
    orta = "Bu cümle biraz uzun ama sığmalı. " * 8
    asiri = "Bu metin hiçbir yazı boyutunda tek slayta sığmayacak kadar uzun. " * 60
    d = taslak(slaytlar=[{"no": 1, "baslik": "Kapak", "metin": "x"}, {"no": 2, "baslik": "Uzun", "metin": orta},
                         {"no": 3, "baslik": "Aşırı", "metin": asiri}])
    sonuc = slayt.uret(d, T())
    assert sonuc[1].uyari is None
    assert sonuc[2].uyari and "slayt 3" in sonuc[2].uyari and "kısalt" in sonuc[2].uyari


def test_yuklenen_arka_plan_kullanilir_ve_icerikle_adlandirilir(tmp_path):
    g = Image.new("RGB", (540, 675), (12, 200, 34))
    tampon = io.BytesIO()
    g.save(tampon, format="PNG")
    ad = slayt.sablon_kaydet(tampon.getvalue(), tmp_path)
    assert ad.endswith(".png") and slayt.sablon_kaydet(tampon.getvalue(), tmp_path) == ad   # aynı içerik, aynı ad
    sonuc = slayt.uret(taslak(), T(gorseller={"ic": ad}), tmp_path)
    for s in sonuc:                                     # iç görseli kapak ve son slayta da uygulanır
        img = resim(s)
        assert img.size == (1080, 1350) and img.getpixel((5, 5)) == (12, 200, 34)


@pytest.mark.parametrize("veri, mesaj", [(b"duz metin", "geçerli"), (b"x" * (16 * 1024 * 1024), "15 MB")])
def test_gecersiz_arka_plan_reddedilir(tmp_path, veri, mesaj):
    with pytest.raises(ValueError, match=mesaj):
        slayt.sablon_kaydet(veri, tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("degisen", [{"arka_renk": "kirmizi"}, {"yazi_tipi": "Comic"}, {"hizalama": "sag"},
                                     {"boyut": "dev"}, {"dikey": "alt"}, {"gorseller": {"ic": "../../.env"}},
                                     {"kose_yazi": "x" * 41}])
def test_gecersiz_tasarim_reddedilir(degisen):
    with pytest.raises(ValueError):
        T(**degisen).dogrula()


def test_tasarim_json_gidis_donus():
    t = T(arka_renk="#000000", kose_yazi="@sayfam", hizalama="orta", gorseller={"kapak": "0123456789abcdef.png"})
    assert T.from_json(t.json()) == t and T.from_json(None) == T()


def test_zip_ve_aciklama():
    d = taslak()
    z = zipfile.ZipFile(io.BytesIO(slayt.zip_uret(slayt.uret(d, T()))))
    assert z.namelist() == [f"slayt_{i:02d}.png" for i in range(1, len(d["slaytlar"]) + 1)]
    metin = slayt.aciklama_metni(d, "Hugging Face Blog — DR Tulu 2")
    assert metin.startswith(d["aciklama"].strip()) and "Kaynak: Hugging Face Blog — DR Tulu 2" in metin
    assert metin.endswith(" ".join(d["hashtagler"]))
    zaten = d | {"aciklama": "Metin.\n\nKaynak: Webrazzi"}
    assert slayt.aciklama_metni(zaten, "Webrazzi").count("Kaynak:") == 1


def test_carousel_olmayan_taslak_basilmaz():
    with pytest.raises(ValueError, match="slayt yok"):
        slayt.uret(sample_draft("reel"), T())


def test_tasarim_kayitlari(repo):
    assert repo.last_used_design() is None
    repo.save_design("koyu", T(arka_renk="#000000").json())
    repo.save_design("koyu", T(arka_renk="#111111").json())               # aynı ad: güncellenir
    assert [r["name"] for r in repo.list_designs()] == ["koyu"]
    assert json.loads(repo.last_used_design())["arka_renk"] == "#111111"
    pid =repo.add_post(run_id=repo.start_run(mode="kuru", agent="t", model=None, params={}, requested=1),
                        status="taslak", pillar="teknoloji", fmt="carousel", hook="k", payload_json="{}")
    repo.add_post_design(pid, T(arka_renk="#222222").json())
    assert json.loads(repo.last_used_design())["arka_renk"] == "#222222"   # son indirilen öne geçer
    assert len(repo.designs_for_post(pid)) == 1
