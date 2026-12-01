"""Zamanlanmış koşu: 20 saat kuralı, yedeğin her durumda alınması, log ve hub özeti (API çağırmaz)."""
from datetime import datetime, timedelta, timezone

import pytest

from app import yedek, zamanla
from app.db.repo import Repo
from tests.test_pipeline import calistir


@pytest.fixture(autouse=True)
def gecici_veri(monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path)        # yedek varsayılanı: tmp_path/yedek
    monkeypatch.delenv("YEDEK_KLASORU", raising=False)


class SahtePipeline:
    """pipeline.main yerine: kuru pipeline'ı test ayarlarıyla koşturur ya da verilen hatayı/kodu döndürür."""

    def __init__(self, settings, kod=0, hata=None):
        self.settings, self.kod, self.hata, self.cagri = settings, kod, hata, 0

    def __call__(self, argv):
        assert argv == ["--kuru"]
        self.cagri += 1
        if self.hata:
            raise self.hata
        r = Repo(self.settings.db_path)
        calistir(self.settings, r)
        r.close()
        return self.kod


def kos(settings, pipe, **kw):
    return zamanla.kos(settings=settings, kuru=True, pipeline_main=pipe, log=lambda _: None, **kw)


def son(settings):
    r = Repo(settings.db_path)
    row = r.last_schedule_run()
    r.close()
    return row


def test_ilk_kosu_pipeline_sonra_yedek(settings, tmp_path):
    pipe = SahtePipeline(settings)
    assert kos(settings, pipe) == 0 and pipe.cagri == 1
    s = son(settings)
    assert s["status"] == "tamam" and s["drafts"] == 2 and s["cost_usd"] > 0 and s["finished_at"]
    assert s["backup"] and (tmp_path / "yedek").exists() and s["backup"].startswith(str(tmp_path / "yedek"))
    assert not zamanla.sorunlu(s)


def test_20_saat_icinde_ikinci_kosu_atlanir(settings):
    pipe = SahtePipeline(settings)
    kos(settings, pipe)
    assert kos(settings, pipe) == 0 and pipe.cagri == 1          # pipeline yeniden çağrılmadı
    s = son(settings)
    assert s["status"] == "atlandi" and "saat önce" in s["note"] and s["backup"] is None
    assert "⏭ atlandı" in zamanla.ozet_satiri(s) and not zamanla.sorunlu(s)


def test_zorla_ya_da_20_saat_sonra_calisir(settings):
    pipe = SahtePipeline(settings)
    kos(settings, pipe)
    kos(settings, pipe, zorla=True)
    kos(settings, pipe, simdi=datetime.now(timezone.utc) + timedelta(hours=21))
    assert pipe.cagri == 3 and son(settings)["status"] == "tamam"


@pytest.mark.parametrize("pipe_kw, kod, durum, not_", [
    ({"hata": RuntimeError("ağ yok")}, 1, "hata", "RuntimeError: ağ yok"),
    ({"hata": SystemExit(2)}, 2, "hata", "pipeline çıkış kodu 2"),
    ({"kod": 1}, 1, "hata", "pipeline çıkış kodu 1"),
    ({"kod": 3}, 3, "tavan", None),
])
def test_pipeline_ne_olursa_olsun_yedek_alinir(settings, repo, pipe_kw, kod, durum, not_):
    calistir(settings, repo)        # veritabanı boş olmasın; 20 saat kuralını zorla geç
    assert kos(settings, SahtePipeline(settings, **pipe_kw), zorla=True) == kod
    s = son(settings)
    assert s["status"] == durum and s["backup"] and zamanla.sorunlu(s)
    assert (not_ in s["note"]) if not_ else s["note"] is None


def test_yedek_alinamazsa_notta_ve_uyari(settings, monkeypatch):
    def bozuk(*_a, **_k):
        raise yedek.YedekHatasi("disk dolu")
    monkeypatch.setattr(yedek, "yedekle", bozuk)
    assert kos(settings, SahtePipeline(settings)) == 0
    s = son(settings)
    assert s["status"] == "tamam" and s["backup"] is None and "yedek alınamadı: disk dolu" in s["note"]
    assert zamanla.sorunlu(s) and "yedek yok" in zamanla.ozet_satiri(s)


def test_yarida_kalan_kosu_gorunur(repo):
    sid = repo.start_schedule_run()
    s = repo.get_schedule_run(sid)
    assert "çalışıyor" in zamanla.ozet_satiri(s) and not zamanla.sorunlu(s)
    sonra = datetime.now(timezone.utc) + timedelta(hours=1)
    assert "yarıda kaldı" in zamanla.ozet_satiri(s, sonra) and zamanla.sorunlu(s, sonra)


def test_main_kuru_log_yazar_ve_gercek_pipeline_ile_calisir(tmp_path, capsys):
    # gerçek pipeline.main --kuru: örnek beslemeler, sahte modeller, tmp_path/kuru.db
    assert zamanla.main(["--kuru"]) == 0
    log = (tmp_path / "zamanlayici-kuru.log").read_text(encoding="utf-8")
    assert "· kuru =====" in log and "Pipeline bitti: 2 taslak" in log and "Özet:" in log and "✅ tamam" in log
    assert zamanla.main(["--kuru"]) == 0                       # ikinci kez: 20 saat kuralı
    log = (tmp_path / "zamanlayici-kuru.log").read_text(encoding="utf-8")
    assert log.count("=====\n") == 2 and "⏭ atlandı" in log    # eski satırlar silinmedi
    assert not (tmp_path / "zamanlayici.log").exists()          # kuru mod gerçek log'a yazmaz
    assert "⏭ atlandı" in capsys.readouterr().out               # elle çalıştırana kısa özet
