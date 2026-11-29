"""Hub'ın uçtan uca davranışı (Streamlit AppTest, tarayıcısız). Kuru veritabanı geçici klasörde kurulur."""
from dataclasses import replace

import pytest
from streamlit.testing.v1 import AppTest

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


def test_diger_ekranlar_acilir(kuru_db):
    at = ac()
    at.sidebar.radio(key="sayfa").set_value("Haberler").run()
    assert not at.exception and len(at.dataframe) == 1
    at.sidebar.radio(key="sayfa").set_value("Maliyet ve koşular").run()
    assert not at.exception and any(m.label == "Onay oranı" for m in at.metric)
