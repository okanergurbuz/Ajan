import json

from app import fixtures
from app.dry import DryCheckerClient, DryClassifierClient, DryClient, DryResearchClient
from app.pipeline import main, run_pipeline


def calistir(settings, repo, **kw):
    args = dict(settings=settings, repo=repo, sources=fixtures.KURU_KAYNAKLAR, fetch_feed=fixtures.fetch_feed,
                fetch_page=fixtures.fetch_page, classifier_client=DryClassifierClient(),
                agent_client=DryResearchClient(), writer_client=DryClient(),
                checker_client=DryCheckerClient(), final_checker_client=DryCheckerClient(), dry=True, secim=3,
                log=lambda _: None)
    args.update(kw)
    return run_pipeline(**args)


def test_pipeline_kuru_uctan_uca(settings, repo):
    ozet = calistir(settings, repo)
    assert ozet["yazim"].produced == 2
    taslaklar = repo.list_posts(status="taslak")
    assert len(taslaklar) == 2
    for p in taslaklar:
        iddia = json.loads(p["payload_json"])["iddialar"][0]
        assert iddia["etiket"] in ("birincil", "ikincil") and iddia["alinti"]
        assert p["note"].startswith("haber #")
    assert {n["status"] for n in repo.list_news()} == {"yazildi", "elendi"}
    assert all(n["post_id"] for n in repo.list_news(status="yazildi"))


def test_sadece_topla_model_cagirmaz(settings, repo):
    ozet = calistir(settings, repo, sadece_topla=True, classifier_client=None, agent_client=None,
                    writer_client=None, checker_client=None)
    assert ozet["toplama"].yeni == 4 and "siniflama" not in ozet


def test_ikinci_kosu_ayni_haberi_tekrar_yazmaz(settings, repo):
    calistir(settings, repo)
    ozet = calistir(settings, repo)
    assert ozet["toplama"].yeni == 0 and "yazim" not in ozet


def test_gercek_mod_eksik_ayarla_calismaz(monkeypatch, capsys, tmp_path):
    import pytest
    for ad in ("ANTHROPIC_API_KEY", "MODEL_NAME", "CLASSIFIER_MODEL", "CHECKER_MODEL"):
        monkeypatch.setenv(ad, "")
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path)
    with pytest.raises(SystemExit) as e:
        main([])
    err = capsys.readouterr().err
    assert e.value.code == 2 and "CLASSIFIER_MODEL" in err and "CHECKER_MODEL" in err
