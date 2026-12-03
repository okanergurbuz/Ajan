"""Hub'ın uçtan uca davranışı (Streamlit AppTest, tarayıcısız). Kuru veritabanı geçici klasörde kurulur."""
import json
from dataclasses import replace

import pytest
from streamlit.testing.v1 import AppTest

from app import review
from app.config import ROOT
from app.db.repo import Repo
from tests.test_pipeline import calistir

HUB = str(ROOT / "ui" / "hub.py")


@pytest.fixture
def kuru_db(settings, monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path)
    r = Repo(tmp_path / "kuru.db")
    calistir(replace(settings, db_path=tmp_path / "kuru.db"), r)
    ids = [p["id"] for p in r.list_posts(status="taslak")]
    r.close()
    return tmp_path / "kuru.db", ids


def ac(kuru: bool = True) -> AppTest:
    at = AppTest.from_file(HUB, default_timeout=30)
    at.run()
    if kuru:
        at.sidebar.radio(key="db").set_value("Kuru (deneme)").run()
    return at


def metinler(at) -> str:
    return "\n".join(m.value for m in at.markdown) + "\n".join(c.value for c in at.caption)


def test_veritabani_yoksa_yol_gosterir(monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path)
    at = ac(kuru=False)
    assert not at.exception and "python -m app.pipeline" in at.info[0].value


def test_taslaklar_gorunur_ve_paylasim_dugmesi_yok(kuru_db):
    at = ac()
    assert not at.exception
    assert "Ders notlarını özete çeviren 3 yapay zekâ alışkanlığı" in metinler(at)
    assert "Bekçi: tur 1: kabul" in metinler(at)
    etiketler = [b.label for b in at.button]
    assert any("Onayla" in e for e in etiketler)
    assert not any("Instagram'a" in e or "Yayınla" in e for e in etiketler)


def test_onayla_dugmesi(kuru_db):
    db, ids = kuru_db
    at = ac()
    at.button(key=f"onay_{ids[0]}").click().run()
    assert not at.exception
    r = Repo(db)
    assert r.get_post(ids[0])["status"] == "onaylandi"
    r.close()


def test_reddet_neden_ile(kuru_db):
    db, ids = kuru_db
    at = ac()
    at.selectbox(key=f"neden_{ids[1]}").set_value("uzunluk")
    at.text_input(key=f"retnot_{ids[1]}").input("açıklama çok uzun")
    at.button(key=f"ret_{ids[1]}").click().run()
    r = Repo(db)
    son = r.reviews_for_post(ids[1])[-1]
    assert (son["action"], son["reason"], son["note"]) == ("ret", "uzunluk", "açıklama çok uzun")
    r.close()


def test_duzenle_ve_kaydet(kuru_db):
    db, ids = kuru_db
    pid = ids[0]
    at = ac()
    at.button(key=f"duz_{pid}").click().run()
    at.text_input(key=f"{pid}_kanca").input("Elle yazılmış yeni kanca")
    at.button[[b.label for b in at.button].index("💾 Kaydet")].click().run()
    assert not at.exception and not at.error
    r = Repo(db)
    assert "Elle yazılmış yeni kanca" in r.get_post(pid)["payload_json"]
    r.close()


def test_arsiv_ekrani_istatistik_ve_yedek(kuru_db, monkeypatch, tmp_path):
    monkeypatch.setenv("YEDEK_KLASORU", str(tmp_path / "yedek-test"))  # gerçek yedek klasörüne yazma
    db, ids = kuru_db
    r = Repo(db)
    for pid in ids:
        review.onayla(r, pid)
    review.paylasildi_isaretle(r, ids[0], "https://www.instagram.com/p/deneme/")
    r.close()

    at = ac()
    at.sidebar.radio(key="sayfa").set_value("Arşiv").run()
    assert not at.exception
    assert len(at.dataframe[0].value) == 2 and len(at.expander) == 2
    assert next(m for m in at.metric if m.label == "Paylaşılan").value == "1"
    assert "Henüz hiç yedek yok" in at.warning[0].value
    assert not any("Instagram'a" in b.label or "Yayınla" in b.label for b in at.button)

    at.number_input(key=f"stat_kaydetme_{ids[0]}").set_value(7)
    at.number_input(key=f"stat_begeni_{ids[0]}").set_value(40)
    at.button(key=f"stat_kaydet_{ids[0]}").click().run()
    assert not at.exception and not at.error
    r = Repo(db)
    assert [(s["likes"], s["saves"], s["reach"]) for s in r.stats_for_post(ids[0])] == [(40, 7, None)]
    r.close()
    assert next(m for m in at.metric if m.label == "Ort. kaydetme").value == "7.0"

    at.button(key="yedekle").click().run()
    assert not at.exception and len(list((tmp_path / "yedek-test").glob("kuru-*.db"))) == 1

    at.text_input(key="arsiv_ara").input("hiçbir-taslakta-olmayan").run()
    assert "Bu filtreyle gönderi yok." in at.info[0].value


def test_son_kontrol_uyarisi_taslakta_gorunur(settings, monkeypatch, tmp_path):
    from tests.test_duzelt import SonDenetci
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path)
    r = Repo(tmp_path / "kuru.db")
    calistir(replace(settings, db_path=tmp_path / "kuru.db"), r, final_checker_client=SonDenetci())
    r.close()
    at = ac()
    assert not at.exception
    assert any("son kontrol bulgusu" in w.value for w in at.warning)
    assert "son kontrol: red" in metinler(at)


def test_diger_ekranlar_acilir(kuru_db):
    at = ac()
    at.sidebar.radio(key="sayfa").set_value("Haberler").run()
    assert not at.exception and len(at.dataframe) == 1
    at.sidebar.radio(key="sayfa").set_value("Maliyet ve koşular").run()
    assert not at.exception and any(m.label == "Onay oranı" for m in at.metric)
    assert "Zamanlayıcı henüz çalışmadı" in metinler(at)


def test_kaynaksiz_iddia_karti_cokertmez(kuru_db):
    # ⛔ doğrulanamadı iddiasında kaynak null olabilir (v0 taslakları); kart yine açılmalı
    import json
    r = Repo(kuru_db[0])
    p = r.get_post(kuru_db[1][0])
    d = json.loads(p["payload_json"])
    d["iddialar"].append({"metin": "Kaynağı olmayan iddia.", "etiket": "dogrulanamadi", "kaynak": None, "alinti": None})
    r.update_post(p["id"], payload_json=json.dumps(d, ensure_ascii=False))
    r.close()
    at = ac()
    assert not at.exception and "Kaynağı olmayan iddia." in metinler(at)


def test_eski_denemeler_ekrani_ve_geri_alma(kuru_db):
    yol, (a, b) = kuru_db
    r = Repo(yol)
    r.set_aside([a], "gerçek kullanımdan önceki deneme")
    r.close()
    at = ac()
    assert not at.exception and "1 eski deneme taslağı" in metinler(at)
    assert not any(b_.key == f"onay_{a}" for b_ in at.button) and any(b_.key == f"onay_{b}" for b_ in at.button)
    at.sidebar.radio(key="sayfa").set_value("Eski denemeler").run()
    assert not at.exception and len(at.expander) == 1 and f"#{a}" in at.expander[0].label
    assert "gerçek kullanımdan önceki deneme" in metinler(at)
    assert not any(b_.key.startswith(("onay_", "ret_")) for b_ in at.button if b_.key)   # burada karar yok
    at.button(key=f"geri_{a}").click().run()
    assert not at.exception and "Ayrılan taslak yok" in "\n".join(i.value for i in at.info)
    at.sidebar.radio(key="sayfa").set_value("Taslaklar").run()
    assert any(b_.key == f"onay_{a}" for b_ in at.button)


def test_slaytlar_yalniz_onaylananda_ve_tasarim_paneli(kuru_db):
    yol, (a, b) = kuru_db
    at = ac()
    assert not any(e.label == "🖼 Slaytlar" for e in at.expander)          # taslakta yok
    at.button(key=f"onay_{a}").click().run()
    at.radio(key="durum").set_value("Onaylanan").run()
    assert not at.exception and any(e.label == "🖼 Slaytlar" for e in at.expander)
    assert len(at.get("image")) == len(json.loads(Repo(yol).get_post(a)["payload_json"])["slaytlar"])  # önizleme
    assert any("Kaynak:" in c.value for c in at.code)                       # kopyalanacak açıklama
    at.color_picker(key=f"tas_{a}_arka_renk").pick("#ff0000").run()
    at.text_input(key=f"tas_{a}_kose_yazi").input("@sayfam").run()
    at.text_input(key=f"tas_{a}_ad").input("kirmizi").run()
    at.button(key=f"tas_{a}_kaydet").click().run()
    assert not at.exception
    r = Repo(yol)
    kayit = r.get_design("kirmizi")
    r.close()
    assert kayit and '"arka_renk": "#ff0000"' in kayit["design_json"] and "@sayfam" in kayit["design_json"]


def test_son_zamanlanmis_kosu_ozeti(kuru_db):
    r = Repo(kuru_db[0])
    sid = r.start_schedule_run()
    r.update_schedule_run(sid, status="hata", note="pipeline çıkış kodu 1 (ayrıntı log dosyasında)")
    r.close()
    at = ac()
    at.sidebar.radio(key="sayfa").set_value("Maliyet ve koşular").run()
    assert not at.exception
    assert any("Son zamanlanmış koşu" in w.value and "⛔ hata" in w.value for w in at.warning)
