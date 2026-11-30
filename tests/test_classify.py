import json

import pytest

from app import fixtures
from app.classify import classify_news, select_top
from app.dry import DryClassifierClient
from app.llm import LLMResult
from app.runlog import new_guard
from app.tools.rss import collect


@pytest.fixture
def toplanmis(repo):
    collect(repo=repo, sources=fixtures.KURU_KAYNAKLAR, fetch=fixtures.fetch_feed, max_age_days=3,
            dedupe_days=30, similarity=0.8, log=lambda _: None)
    return repo


class Sirali:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def complete(self, *, system, messages, max_tokens):
        self.calls.append(messages)
        r = self.replies.pop(0)
        return LLMResult(r(messages) if callable(r) else r, 500, 200, "end_turn")


def siniflat(settings, repo, client):
    return classify_news(settings=settings, client=client, repo=repo, guard=new_guard(settings, repo),
                         dry=False, log=lambda _: None)


def test_siniflama_ilgisizi_eler(settings, toplanmis):
    r = siniflat(settings, toplanmis, DryClassifierClient())
    assert (r.siniflanan, r.elenen) == (2, 2)
    assert {n["title"] for n in toplanmis.list_news(status="siniflandi")} == {
        "Student plan: free access to our coding assistant", "Yeni kod asistanı GitHub'a entegre oldu"}


def test_eksik_id_bir_kez_duzeltilir(settings, toplanmis):
    dogru = DryClassifierClient()

    def eksik(messages):
        tam = json.loads(dogru.complete(system="", messages=messages, max_tokens=1).text)
        return json.dumps({"sonuclar": tam["sonuclar"][1:]})

    client = Sirali([eksik, lambda m: dogru.complete(system="", messages=[m[0]], max_tokens=1).text])
    r = siniflat(settings, toplanmis, client)
    assert r.run.llm_calls == 2 and r.siniflanan + r.elenen == 4
    assert "eşleşmiyor" in client.calls[1][-1]["content"]


def test_iki_kez_bozuksa_haberler_yeni_kalir(settings, toplanmis):
    r = siniflat(settings, toplanmis, Sirali(["bozuk", "yine bozuk"]))
    assert r.hatali_grup == 1 and r.run.status == "kismi"
    assert len(toplanmis.list_news(status="yeni")) == 4


def test_supheli_elenir(settings, toplanmis):
    def hepsi_supheli(messages):
        ids = [int(x) for x in __import__("re").findall(r'"id": (\d+)', messages[0]["content"])]
        return json.dumps({"sonuclar": [{"id": i, "sutun": "teknoloji", "puan": 0.9, "supheli": True,
                                         "gerekce": "tık tuzağı"} for i in ids]})
    r = siniflat(settings, toplanmis, Sirali([hepsi_supheli]))
    assert r.elenen == 4 and all(n["drop_reason"].startswith("şüpheli") for n in toplanmis.list_news(status="elendi")
                                 if n["suspicious"])


def test_secim_esik_ve_kaynak_basina_bir(settings, toplanmis):
    siniflat(settings, toplanmis, DryClassifierClient())
    secilen = select_top(repo=toplanmis, n=3, min_score=0.6, max_age_days=3)
    assert len(secilen) == 2 and len({h["source"] for h in secilen}) == 2
    assert all(h["status"] == "secildi" for h in secilen)
    assert select_top(repo=toplanmis, n=3, min_score=0.6, max_age_days=3) == []  # ikinci kez seçilmez


def test_kaynak_basina_sinir(settings, repo):
    for i, (kaynak, puan) in enumerate([("A", 0.9), ("A", 0.8), ("A", 0.7), ("B", 0.65)], 1):
        nid = repo.add_news(url=f"https://x.test/{i}", source=kaynak, source_type="haber", lang="tr",
                            title=f"haber {i}", summary="", published_at="2999-01-01T00:00:00+00:00")
        repo.update_news(nid, status="siniflandi", score=puan)
    bir = select_top(repo=repo, n=3, min_score=0.6, max_age_days=3, max_per_source=1)
    assert [h["id"] for h in bir] == [1, 4]
    for h in bir:
        repo.update_news(h["id"], status="siniflandi")
    iki = select_top(repo=repo, n=3, min_score=0.6, max_age_days=3, max_per_source=2)
    assert [h["id"] for h in iki] == [1, 2, 4]


def test_siniflama_tavani(settings, toplanmis):
    from dataclasses import replace
    s = replace(settings, classifier_model="haiku", classifier_price_input_per_mtok=1000.0,
                classifier_price_output_per_mtok=1000.0)
    client = Sirali([])
    r = siniflat(s, toplanmis, client)
    assert r.run.status == "tavan" and client.calls == []
