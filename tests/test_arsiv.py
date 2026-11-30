import csv
import io
from dataclasses import replace
from datetime import date, datetime, timedelta

import pytest

from app import arsiv, review, yedek
from app.config import Settings
from app.db.repo import Repo
from tests.test_pipeline import calistir

LINK = "https://www.instagram.com/p/deneme/"


@pytest.fixture
def iki_gonderi(settings, repo):
    """a: onaylandı ve paylaşıldı · b: yalnız onaylandı."""
    calistir(settings, repo)
    a, b = [p["id"] for p in repo.list_posts(status="taslak")]
    review.onayla(repo, a)
    review.onayla(repo, b)
    review.paylasildi_isaretle(repo, a, LINK)
    return a, b


def test_taslak_ve_reddedilen_arsive_girmez(settings, repo):
    calistir(settings, repo)
    ids = [p["id"] for p in repo.list_posts(status="taslak")]
    review.reddet(repo, ids[0], "ton")
    assert arsiv.satirlar(repo) == []


def test_arsiv_satirlari_ve_filtreler(repo, iki_gonderi):
    a, b = iki_gonderi
    rows = {s.id: s for s in arsiv.satirlar(repo)}
    assert set(rows) == {a, b}
    assert (rows[a].durum, rows[a].link, rows[a].paylasim) == ("paylasildi", LINK, date.today().isoformat())
    assert rows[b].paylasim is None and rows[b].onay == date.today().isoformat()
    assert rows[a].kaynak and rows[a].kaynak_url.startswith("https://")
    assert [s.id for s in arsiv.satirlar(repo, "Paylaşılan")] == [a]
    assert [s.id for s in arsiv.satirlar(repo, "Onaylanan (henüz paylaşılmadı)")] == [b]
    # arama büyük/küçük harf ve noktalı/noktasız i farkını gözetmez
    assert a in [s.id for s in arsiv.satirlar(repo, arama=rows[a].kanca.upper())]
    assert arsiv.satirlar(repo, arama="hiçbir-taslakta-olmayan") == []
    assert all(s.sutun == rows[a].sutun for s in arsiv.satirlar(repo, sutun=rows[a].sutun))


def test_istatistik_en_son_olcum_ve_ozet(repo, iki_gonderi):
    a, _ = iki_gonderi
    bugun = date.today()
    arsiv.istatistik_ekle(repo, a, olcum_gunu=bugun, begeni=10, kaydetme=2, erisim=300)
    arsiv.istatistik_ekle(repo, a, olcum_gunu=bugun, begeni=25, kaydetme="5", erisim=900, not_="  ")
    s = next(s for s in arsiv.satirlar(repo) if s.id == a)
    assert (s.begeni, s.kaydetme, s.erisim, s.kacinci_gun) == (25, 5, 900, 0)
    assert len(repo.stats_for_post(a)) == 2 and repo.stats_for_post(a)[-1]["note"] is None
    o = arsiv.ozet(arsiv.satirlar(repo), bugun)
    assert (o.paylasilan, o.bu_ay_paylasilan, o.istatistikli, o.ort_kaydetme) == (1, 1, 1, 5.0)


@pytest.mark.parametrize("kw, hata", [
    ({"begeni": -1}, "negatif"),
    ({"kaydetme": 2.5}, "tam sayı"),
    ({"erisim": "çok"}, "sayı olmalı"),
    ({}, "en az bir"),
])
def test_istatistik_degerleri_dogrulanir(repo, iki_gonderi, kw, hata):
    a, _ = iki_gonderi
    with pytest.raises(arsiv.IstatistikHatasi, match=hata):
        arsiv.istatistik_ekle(repo, a, olcum_gunu=date.today(), **kw)


def test_istatistik_yalniz_paylasilana_ve_gecerli_gune(repo, iki_gonderi):
    a, b = iki_gonderi
    bugun = date.today()
    with pytest.raises(arsiv.IstatistikHatasi, match="paylaşıldı"):
        arsiv.istatistik_ekle(repo, b, olcum_gunu=bugun, begeni=1)
    with pytest.raises(arsiv.IstatistikHatasi, match="gelecekte"):
        arsiv.istatistik_ekle(repo, a, olcum_gunu=bugun + timedelta(days=1), begeni=1)
    with pytest.raises(arsiv.IstatistikHatasi, match="paylaşımdan"):
        arsiv.istatistik_ekle(repo, a, olcum_gunu=bugun - timedelta(days=1), begeni=1)
    assert repo.stats_for_post(a) == []


def test_csv_turkce_excel_bicimi_ve_formul_korumasi(repo, iki_gonderi):
    rows = arsiv.satirlar(repo)
    rows[0] = replace(rows[0], kanca='=HYPERLINK("https://kotu.test","tıkla")')
    ham = arsiv.csv_metni(rows)
    assert ham.startswith(b"\xef\xbb\xbf")                      # UTF-8 BOM: Excel Türkçe karakteri bozmaz
    tablo = list(csv.reader(io.StringIO(ham.decode("utf-8-sig")), delimiter=";"))
    assert tablo[0][:6] == ["#", "durum", "paylaşım", "onay", "kanca", "sütun"]
    assert tablo[0][10:13] == ["beğeni", "kaydetme", "erişim"]
    assert tablo[1][4].startswith("'=HYPERLINK(")                  # formül olarak çalışmaz
    assert "paylaşıldı" in [t[1] for t in tablo[1:]]


def test_yedek_tutarli_kopya_ve_son_yedek(settings, repo, iki_gonderi, tmp_path):
    hedef = tmp_path / "yedekler"
    assert yedek.son_yedek(settings.db_path, hedef) is None
    yol = yedek.yedekle(settings.db_path, hedef, now=datetime(2026, 12, 1, 9, 30))
    assert yol.name == "test-2026-12-01-093000.db"
    kopya = Repo(yol)
    assert len(kopya.list_posts(limit=100)) == len(repo.list_posts(limit=100))
    kopya.close()
    assert yedek.son_yedek(settings.db_path, hedef) is not None
    with pytest.raises(yedek.YedekHatasi, match="zaten var"):     # eski yedeğin üstüne yazılmaz
        yedek.yedekle(settings.db_path, hedef, now=datetime(2026, 12, 1, 9, 30))
    with pytest.raises(yedek.YedekHatasi, match="veritabanı yok"):
        yedek.yedekle(tmp_path / "olmayan.db", hedef)


def test_yedek_klasoru_ve_komut(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path)
    ayri = Settings(model_name=None, price_input_per_mtok=None, price_output_per_mtok=None,
                    db_path=tmp_path / "hub.db", backup_dir=tmp_path / "bulut")
    assert yedek.hedef_klasor(ayri) == (tmp_path / "bulut", True)
    assert yedek.hedef_klasor(replace(ayri, backup_dir=None)) == (tmp_path / "yedek", False)

    assert yedek.main(["--kuru", "--hedef", str(tmp_path / "y")]) == 1    # veritabanı yok
    Repo(tmp_path / "kuru.db").close()
    assert yedek.main(["--kuru", "--hedef", str(tmp_path / "y")]) == 0
    assert len(list((tmp_path / "y").glob("kuru-*.db"))) == 1
    assert "Yedek:" in capsys.readouterr().out
