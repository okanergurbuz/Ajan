import json
from dataclasses import replace

import pytest

from app.budget import BudgetGuard
from app.dry import DryClient, sample_draft
from app.generate import main, run_generation
from app.llm import LLMResult


class ScriptedClient:
    """Sırayla önceden yazılmış yanıtlar döndüren sahte istemci."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def complete(self, *, system, messages, max_tokens):
        self.calls.append([dict(m) for m in messages])
        return LLMResult(self.replies.pop(0), 1000, 500, "end_turn")


def good(fmt="carousel"):
    return json.dumps(sample_draft(fmt), ensure_ascii=False)


def sessiz(_):
    pass


def test_kuru_mod_uctan_uca(settings, repo):
    rep = run_generation(settings=settings, client=DryClient(), repo=repo,
                         sutun="ai-araclari", adet=5, dry=True, log=sessiz)
    assert (rep.status, rep.produced, rep.rejected, rep.llm_calls) == ("tamam", 5, 0, 5)
    assert rep.cost_usd == 0 and rep.est_cost_usd > 0
    posts = repo.list_posts(limit=10)
    assert len(posts) == 5 and all(p["status"] == "taslak" for p in posts)
    run = repo.get_run(rep.run_id)
    assert run["mode"] == "kuru" and run["status"] == "tamam" and run["finished_at"]


def test_bozuk_json_bir_kez_duzeltilir(settings, repo):
    client = ScriptedClient(["bu json değil", good()])
    rep = run_generation(settings=settings, client=client, repo=repo, sutun="ai-araclari",
                         adet=1, formats=["carousel"], dry=False, log=sessiz)
    assert (rep.produced, rep.rejected, rep.llm_calls) == (1, 0, 2)
    ikinci = client.calls[1]
    assert [m["role"] for m in ikinci] == ["user", "assistant", "user"]
    assert "uymadı" in ikinci[2]["content"]
    assert rep.cost_usd > 0


def test_iki_kez_bozuksa_reddedilir_ve_kaydedilir(settings, repo):
    client = ScriptedClient(["bozuk", "yine bozuk"])
    rep = run_generation(settings=settings, client=client, repo=repo, sutun="ai-araclari",
                         adet=1, formats=["carousel"], dry=False, log=sessiz)
    assert (rep.status, rep.produced, rep.rejected) == ("kismi", 0, 1)
    post = repo.list_posts(limit=1)[0]
    assert post["status"] == "reddedildi" and post["reject_reason"].startswith("sema:")
    assert json.loads(post["payload_json"])["ham"] == "yine bozuk"


def test_yanlis_format_reddedilir(settings, repo):
    client = ScriptedClient([good("reel"), good("reel")])
    rep = run_generation(settings=settings, client=client, repo=repo, sutun="ai-araclari",
                         adet=1, formats=["carousel"], dry=False, log=sessiz)
    assert rep.rejected == 1


def test_kosu_tavani_cagri_yapmadan_durdurur(settings, repo):
    s = replace(settings, run_budget_usd=0.0001)
    client = ScriptedClient([])
    rep = run_generation(settings=s, client=client, repo=repo, sutun="ai-araclari",
                         adet=3, dry=False, log=sessiz)
    assert rep.status == "tavan" and rep.llm_calls == 0 and client.calls == []
    assert "Koşu tavanı" in rep.stop_reason
    assert repo.get_run(rep.run_id)["status"] == "tavan"


def test_gunluk_tavan_onceki_harcamayi_sayar(settings, repo):
    eski = repo.start_run(mode="gercek", agent="test", model="m", params={}, requested=1)
    repo.update_run(eski, cost_usd=settings.daily_budget_usd - 0.001)
    rep = run_generation(settings=settings, client=ScriptedClient([]), repo=repo,
                         sutun="ai-araclari", adet=1, dry=False, log=sessiz)
    assert rep.status == "tavan" and "Günlük" in rep.stop_reason


def test_kuru_harcama_gercek_tavana_sayilmaz(settings, repo):
    eski = repo.start_run(mode="kuru", agent="test", model="m", params={}, requested=1)
    repo.update_run(eski, cost_usd=999)
    rep = run_generation(settings=settings, client=ScriptedClient([good()]), repo=repo,
                         sutun="ai-araclari", adet=1, formats=["carousel"], dry=False, log=sessiz)
    assert rep.status == "tamam"


def test_aylik_tavan(settings):
    g = BudgetGuard(settings, spent_today=0, spent_month=settings.monthly_budget_usd - 0.01)
    assert "Aylık" in g.check(0.05)
    assert g.check(0.001) is None


def test_onceki_kancalar_istege_eklenir(settings, repo):
    client = ScriptedClient([good(), good()])
    run_generation(settings=settings, client=client, repo=repo, sutun="ai-araclari",
                   adet=2, formats=["carousel"], dry=False, log=sessiz)
    ikinci_istek = client.calls[1][0]["content"]
    assert "<onceki_kancalar>" in ikinci_istek
    assert sample_draft("carousel")["kanca"] in ikinci_istek


def test_gercek_mod_anahtarsiz_calismaz(monkeypatch, capsys, tmp_path):
    for ad in ("ANTHROPIC_API_KEY", "MODEL_NAME", "PRICE_INPUT_PER_MTOK", "PRICE_OUTPUT_PER_MTOK"):
        monkeypatch.setenv(ad, "")
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path)
    with pytest.raises(SystemExit) as e:
        main(["--adet", "1"])
    assert e.value.code == 2
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err
