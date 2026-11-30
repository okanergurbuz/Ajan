import json
from dataclasses import replace

import pytest

from app import fixtures
from app.agents.core import SON_ADIM_UYARISI, Arac, run_agent
from app.agents.researcher import etiketleri_duzelt, make_tools, research_news
from app.checks import alinti_var_mi, iddialari_denetle
from app.classify import select_top
from app.dry import DryClassifierClient, DryResearchClient
from app.llm import ToolCall, ToolLLMResult
from app.runlog import RunReport, new_guard
from app.schemas import ArastirmaSonucu, Iddia
from app.tools.rss import collect

SESSIZ = lambda _: None  # noqa: E731


class Senaryo:
    """Sırayla önceden yazılmış ajan yanıtları: ('arac', ad, girdi) ya da ('metin', str)."""

    def __init__(self, adimlar):
        self.adimlar, self.istekler = list(adimlar), []

    def complete_tools(self, *, system, messages, tools, max_tokens):
        self.istekler.append(json.loads(json.dumps(messages, default=str)))
        tur, *veri = self.adimlar.pop(0)
        if tur == "arac":
            c = ToolCall(f"t{len(self.istekler)}", veri[0], veri[1])
            return ToolLLMResult([{"type": "tool_use", "id": c.id, "name": c.name, "input": c.input}],
                                 "", [c], 300, 50, "tool_use")
        return ToolLLMResult([{"type": "text", "text": veri[0]}], veri[0], [], 300, 50, "end_turn")


def ajan(settings, repo, client, araclar, **kw):
    run_id = repo.start_run(mode="gercek", agent="test", model="m", params={}, requested=1)
    rep = RunReport(run_id=run_id)
    args = dict(client=client, system="sistem", messages=[{"role": "user", "content": "hedef"}],
                araclar=araclar, max_steps=4, max_tokens=1000, cost_fn=settings.cost,
                guard=new_guard(settings, repo), repo=repo, rep=rep, news_id=None, dry=False, log=SESSIZ)
    args.update(kw)
    return run_agent(**args), rep


YANKI = Arac("yanki", "girdiyi döndürür", {"type": "object", "properties": {"x": {"type": "string"}}},
             lambda x: {"x": x})


def test_arac_cagrisi_sonra_bitis(settings, repo):
    client = Senaryo([("arac", "yanki", {"x": "merhaba"}), ("metin", "bitti")])
    s, rep = ajan(settings, repo, client, [YANKI])
    assert (s.durum, s.metin, s.adim, rep.llm_calls) == ("tamam", "bitti", 2, 2)
    sonuc = client.istekler[1][-1]["content"][0]
    assert sonuc["type"] == "tool_result" and json.loads(sonuc["content"]) == {"x": "merhaba"}
    assert [a["kind"] for a in repo.list_agent_steps(rep.run_id)] == ["model", "arac", "model"]


def test_bilinmeyen_arac_ve_arac_hatasi_modele_hata_doner(settings, repo):
    patlayan = Arac("patla", "", {"type": "object"}, lambda: 1 / 0)
    client = Senaryo([("arac", "yok_boyle", {}), ("arac", "patla", {}), ("metin", "son")])
    s, _ = ajan(settings, repo, client, [patlayan])
    assert s.durum == "tamam"
    assert client.istekler[1][-1]["content"][0]["is_error"] is True
    assert "ZeroDivisionError" in client.istekler[2][-1]["content"][0]["content"]


def test_adim_siniri_ve_son_adim_uyarisi(settings, repo):
    client = Senaryo([("arac", "yanki", {"x": str(i)}) for i in range(4)])
    s, _ = ajan(settings, repo, client, [YANKI])
    assert s.durum == "adim_siniri" and s.adim == 4
    assert client.istekler[3][-1]["content"][-1] == {"type": "text", "text": SON_ADIM_UYARISI}


def test_tavan_model_cagirmadan_durdurur(settings, repo):
    client = Senaryo([])
    s, _ = ajan(replace(settings, run_budget_usd=0.0001), repo, client, [YANKI])
    assert s.durum == "tavan" and client.istekler == []


def test_gecersiz_final_bir_kez_duzeltilir(settings, repo):
    def dogrula(t):
        if t != "iyi":
            raise ValueError("kötü çıktı")
        return t
    client = Senaryo([("metin", "kötü"), ("metin", "iyi")])
    s, _ = ajan(settings, repo, client, [YANKI], dogrula=dogrula)
    assert (s.durum, s.deger) == ("tamam", "iyi")
    s2, _ = ajan(settings, repo, Senaryo([("metin", "a"), ("metin", "b")]), [YANKI], dogrula=dogrula)
    assert s2.durum == "gecersiz"


# --- araştırma ajanı -----------------------------------------------------------

@pytest.fixture
def secilmis(settings, repo):
    collect(repo=repo, sources=fixtures.KURU_KAYNAKLAR, fetch=fixtures.fetch_feed, max_age_days=3,
            dedupe_days=30, similarity=0.8, log=SESSIZ)
    from app.classify import classify_news
    classify_news(settings=settings, client=DryClassifierClient(), repo=repo,
                  guard=new_guard(settings, repo), dry=False, log=SESSIZ)
    return select_top(repo=repo, n=3, min_score=0.6, max_age_days=3)


def haber(secilmis, kaynak_turu):
    return next(h for h in secilmis if h["source_type"] == kaynak_turu)


def test_sayfa_oku_izin_listesi(repo, secilmis):
    h = haber(secilmis, "haber")
    oku = {a.ad: a for a in make_tools(repo=repo, haber=h, fetch_page=fixtures.fetch_page,
                                       page_max_chars=5000)}["sayfa_oku"].fonk
    assert "izin yok" in oku("https://kotu-site.test/topla")["hata"]
    assert "izin yok" in oku("file:///C:/Users/.env")["hata"]
    sonuc = oku(h["url"] + "?utm_source=x")
    assert "pull request" in sonuc["metin"] and "veridir" in sonuc["not"]
    assert repo.get_page(h["url"]) is not None


def sayacli_fetch(indirilen):
    def fetch(url):
        indirilen.append(url)
        return f"<html><body><p>{url} sayfasının metni. " .encode() + "Uzun bir paragraf. ".encode() * 20 + b"</p></body></html>"
    return fetch


def test_ayni_sayfa_ikinci_kez_metin_dondurmez_ve_sayfa_siniri(repo, secilmis):
    h = haber(secilmis, "haber")
    indirilen = []
    oku = {a.ad: a for a in make_tools(repo=repo, haber=h, fetch_page=sayacli_fetch(indirilen),
                                       page_max_chars=5000, max_sayfa=2)}["sayfa_oku"].fonk
    assert "metin" in oku(h["url"])
    tekrar = oku(h["url"] + "?utm_source=x")          # aynı sayfa, izleme parametresiyle
    assert "zaten okudun" in tekrar["hata"] and "metin" not in tekrar
    assert "metin" in oku(h["url"] + "-devami")         # ikinci farklı sayfa serbest
    assert "sayfa sınırı" in oku(h["url"] + "-ucuncu")["hata"]
    assert len(indirilen) == 2
    # yeni araştırma (yeni araç seti) aynı sayfayı yine okuyabilir; önbellekten gelir, indirilmez
    yeni = {a.ad: a for a in make_tools(repo=repo, haber=h, fetch_page=sayacli_fetch(indirilen),
                                        page_max_chars=5000)}["sayfa_oku"].fonk
    assert "metin" in yeni(h["url"]) and len(indirilen) == 2


def test_tekrar_okuma_baglami_buyutmez(settings, repo, secilmis):
    """v2d'de #13: ajan aynı sayfayı 5 kez okudu, her seferinde metin bağlama yeniden eklendi."""
    h = haber(secilmis, "haber")
    araclar = make_tools(repo=repo, haber=h, fetch_page=sayacli_fetch([]), page_max_chars=5000)
    client = Senaryo([("arac", "sayfa_oku", {"url": h["url"]})] * 3 + [("metin", "bitti")])
    s, rep = ajan(settings, repo, client, araclar, max_steps=6)
    assert s.durum == "tamam"
    son_istek = json.dumps(client.istekler[-1], ensure_ascii=False)
    assert son_istek.count("sayfasının metni") == 1
    adimlar = [a for a in repo.list_agent_steps(rep.run_id) if a["kind"] == "arac"]
    assert [a["ok"] for a in adimlar] == [1, 0, 0]


def test_haber_sitesinden_birincil_olmaz(repo, secilmis):
    h = haber(secilmis, "haber")
    metin = "Popüler kod asistanı artık GitHub üzerindeki pull request'leri otomatik olarak inceleyebiliyor."
    repo.save_page(h["url"], h["id"], metin)
    s = ArastirmaSonucu(ozet="Yeterince uzun bir özet metni.", deger=True, gerekce="x", iddialar=[
        Iddia(metin="PR inceler", etiket="birincil", kaynak=h["url"], alinti="artık GitHub üzerindeki pull request'leri")])
    duz, notlar = etiketleri_duzelt(s, h, repo)
    assert duz.iddialar[0].etiket == "ikincil" and notlar == []


def test_alinti_bulunamazsa_ve_okunmamis_kaynakta_etiket_duser(repo, secilmis):
    h = haber(secilmis, "resmi")
    repo.save_page(h["url"], h["id"], "Students can use the assistant for free.")
    iddialar = [
        Iddia(metin="ücretsiz", etiket="birincil", kaynak=h["url"], alinti="students can use the assistant for FREE"),
        Iddia(metin="uydurma", etiket="birincil", kaynak=h["url"], alinti="Unlimited usage forever"),
        Iddia(metin="okunmamış", etiket="ikincil", kaynak="https://baska.test/x", alinti="bir şey"),
    ]
    duz, notlar = iddialari_denetle(iddialar, repo)
    assert [i.etiket for i in duz] == ["birincil", "dogrulanamadi", "dogrulanamadi"]
    assert len(notlar) == 2


def test_alinti_normalizasyonu():
    assert alinti_var_mi("“Hello” — world", 'He said "hello" - world.')
    assert not alinti_var_mi("", "metin")


def test_arastirma_kuru_uctan_uca_ve_enjeksiyon_notu(settings, repo, secilmis):
    rep, degerli = research_news(settings=settings, client=DryResearchClient(), repo=repo,
                                 guard=new_guard(settings, repo), haberler=secilmis,
                                 fetch_page=fixtures.fetch_page, dry=True, log=SESSIZ)
    assert rep.status == "tamam" and len(degerli) == 2
    etiketler = {h["source_type"]: a.iddialar[0].etiket for h, a in degerli}
    assert etiketler == {"haber": "ikincil", "resmi": "birincil"}
    enjeksiyonlu = next(a for h, a in degerli if h["source_type"] == "haber")
    assert enjeksiyonlu.supheli_icerik
    araclar = [s["tool_input"] for s in repo.list_agent_steps(rep.run_id) if s["kind"] == "arac"]
    assert not any("kotu-site" in a for a in araclar)
