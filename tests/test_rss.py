from datetime import datetime, timezone

from app import fixtures
from app.config import ROOT
from app.tools.rss import collect, is_similar, load_sources, normalize_title, normalize_url, parse_feed


def topla(repo, **kw):
    return collect(repo=repo, sources=fixtures.KURU_KAYNAKLAR, fetch=fixtures.fetch_feed,
                   max_age_days=3, dedupe_days=30, similarity=0.8, log=lambda _: None, **kw)


def test_normalize_url_izleme_parametrelerini_atar():
    u = "HTTPS://Ornek.test/Yazi/?utm_source=rss&id=5&fbclid=x#yorumlar"
    assert normalize_url(u) == "https://ornek.test/Yazi?id=5"


def test_benzer_baslik():
    a = normalize_title("Yeni kod asistanı GitHub'a entegre oldu")
    b = normalize_title("Yeni kod asistanı GitHub ile entegre oldu")
    assert is_similar(a, b, 0.8)
    assert not is_similar(a, normalize_title("Telefon kılıfında büyük indirim"), 0.8)


def test_parse_feed_tarih_ve_temizlik():
    items = parse_feed(fixtures.feeds()["https://ornek-resmi.test/rss"])
    assert items[0]["url"] == "https://ornek-resmi.test/blog/student-plan"
    assert items[0]["published"].tzinfo is not None


def test_toplama_eleme_kurallari(repo):
    rep = topla(repo)
    assert (rep.yeni, rep.benzer_baslik, rep.eski_ya_da_tarihsiz) == (4, 1, 1)
    elenen = repo.list_news(status="elendi")
    assert len(elenen) == 1 and elenen[0]["drop_reason"].startswith("benzer başlık")


def test_ikinci_toplamada_ayni_adres_eklenmez(repo):
    topla(repo)
    rep = topla(repo)
    assert rep.yeni == 0 and rep.ayni_adres == 5


def test_bozuk_kaynak_kosuyu_durdurmaz(repo):
    def fetch(url):
        if "resmi" in url:
            raise TimeoutError("zaman aşımı")
        return fixtures.fetch_feed(url)
    rep = collect(repo=repo, sources=fixtures.KURU_KAYNAKLAR, fetch=fetch, max_age_days=3,
                  dedupe_days=30, similarity=0.8, log=lambda _: None)
    assert rep.hatali_kaynaklar == ["Örnek Resmi Blog: TimeoutError"] and rep.yeni == 2


def test_eski_haber_alinmaz(repo):
    gelecek = datetime(2099, 1, 1, tzinfo=timezone.utc)
    rep = topla(repo, now=gelecek)
    assert rep.yeni == 0 and rep.eski_ya_da_tarihsiz == 6


def test_kaynaklar_dosyasi_gecerli():
    """Dosya insanın; kaynak sayısı değişebilir. Yalnız geçerliliği kontrol edilir."""
    kaynaklar = load_sources(ROOT / "kaynaklar.toml")
    assert kaynaklar, "en az bir etkin kaynak olmalı"
    assert all(k.ad and k.url.startswith("https://") and k.dil in ("tr", "en") for k in kaynaklar)
    assert len({k.ad for k in kaynaklar}) == len(kaynaklar), "kaynak adları benzersiz olmalı"
    assert len({k.url for k in kaynaklar}) == len(kaynaklar), "aynı adres iki kez eklenmemeli"


def test_kaynak_turu_gecersizse_hata(tmp_path):
    import pytest
    f = tmp_path / "k.toml"
    f.write_text('[[kaynak]]\nad = "x"\nurl = "https://x.test"\ntur = "blog"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="tur"):
        load_sources(f)


def test_pasif_kaynak_atlanir(tmp_path):
    f = tmp_path / "k.toml"
    f.write_text('[[kaynak]]\nad = "a"\nurl = "https://a.test"\n\n'
                 '[[kaynak]]\nad = "b"\nurl = "https://b.test"\naktif = false\n', encoding="utf-8")
    assert [k.ad for k in load_sources(f)] == ["a"]
