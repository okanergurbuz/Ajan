"""Eski deneme taslaklarını ayırma: silmeden listeden çıkarma, önizleme, geri alma (API çağırmaz)."""
from dataclasses import replace
from datetime import date, timedelta

import pytest

from app import ayir, review
from app.db.repo import Repo
from tests.test_pipeline import calistir


def taslak_idleri(repo):
    return sorted(p["id"] for p in repo.list_posts(limit=50, status="taslak"))


def test_ayrilan_taslak_listede_yok_ama_silinmedi(settings, repo):
    calistir(settings, repo)
    a, b = taslak_idleri(repo)
    assert repo.set_aside([a], "deneme") == [a]
    assert taslak_idleri(repo) == [b]
    assert [p["id"] for p in repo.list_posts(limit=50, include_set_aside=True)] == [b, a]
    assert repo.get_post(a)["status"] == "taslak"                       # durumu değişmedi, kayıt yerinde
    s = repo.list_set_aside()
    assert [r["id"] for r in s] == [a] and s[0]["set_aside_reason"] == "deneme" and repo.count_set_aside() == 1


def test_yalniz_karar_bekleyen_taslak_ayrilir_ve_iki_kez_ayrilmaz(settings, repo):
    calistir(settings, repo)
    a, b = taslak_idleri(repo)
    review.onayla(repo, b)
    assert repo.set_aside([a, b, 999], "deneme") == [a]                # onaylanan ve olmayan atlanır
    assert repo.set_aside([a], "yine") == []                           # ikinci kez: değişiklik yok
    assert repo.list_set_aside()[0]["set_aside_reason"] == "deneme"


def test_geri_alma_tek_tek_ya_da_hepsi(settings, repo):
    calistir(settings, repo)
    a, b = taslak_idleri(repo)
    repo.set_aside([a, b], "deneme")
    assert repo.restore_set_aside([a]) == 1 and taslak_idleri(repo) == [a]
    assert repo.restore_set_aside() == 1 and taslak_idleri(repo) == [a, b]


@pytest.fixture
def kuru(settings, monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path)               # komut data/kuru.db yerine buraya bakar
    r = Repo(tmp_path / "kuru.db")
    calistir(replace(settings, db_path=tmp_path / "kuru.db"), r)
    yield r
    r.close()


YARIN = (date.today() + timedelta(days=1)).isoformat()


def test_komut_once_onizleme_gosterir_degistirmez(kuru, capsys):
    assert ayir.main(["--kuru", "--once", YARIN]) == 0
    cikti = capsys.readouterr().out
    assert "karar bekleyen 2 taslak" in cikti and "Önizleme: hiçbir şey değişmedi" in cikti
    assert kuru.count_set_aside() == 0


def test_komut_uygula_ve_geri(kuru, capsys):
    assert ayir.main(["--kuru", "--once", YARIN, "--uygula"]) == 0
    assert "✅ 2 taslak ayrıldı" in capsys.readouterr().out and kuru.count_set_aside() == 2
    assert ayir.main(["--kuru", "--once", YARIN, "--uygula"]) == 0       # ayrılmış olanlar yeniden listelenmez
    assert "karar bekleyen taslak yok" in capsys.readouterr().out
    assert ayir.main(["--kuru", "--geri"]) == 0 and kuru.count_set_aside() == 0


def test_komut_bugunden_once_derse_bugunku_taslaklar_kalir(kuru, capsys):
    assert ayir.main(["--kuru", "--once", date.today().isoformat(), "--uygula"]) == 0
    assert "karar bekleyen taslak yok" in capsys.readouterr().out and kuru.count_set_aside() == 0


@pytest.mark.parametrize("argv", [[], ["--once", YARIN, "--geri"], ["--once", YARIN, "--id", "3"]])
def test_komut_yanlis_kullanim(kuru, argv):
    with pytest.raises(SystemExit):
        ayir.main(["--kuru", *argv])
