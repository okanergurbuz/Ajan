"""v2f: nokta düzeltme, son kontrol ve koşu başına taslak sınırı (API çağırmaz)."""
import json
import re
from dataclasses import replace

import pytest

from app.dry import DryCheckerClient, DryClient, sample_draft
from app.duzelt import build_patch_message, nokta_duzelt, uygula
from app.llm import LLMResult
from app.runlog import RunReport, new_guard
from app.schemas import ArastirmaSonucu, DuzeltmeCiktisi, PostDraft
from tests.test_audit import Denetci
from tests.test_pipeline import calistir

SESSIZ = lambda _: None  # noqa: E731
ISARETLI = "3 alışkanlık, sıfır kurulum."  # örnek carousel'in 1. slayt metni


def taslak(fmt="carousel", **degisen) -> PostDraft:
    d = sample_draft(fmt) | {"iddialar": [
        {"metin": "Öğrenci planı ücretsiz.", "etiket": "ikincil", "kaynak": "https://ornek.test/a", "alinti": "free"},
        {"metin": "Haftalık limit var.", "etiket": "ikincil", "kaynak": "https://ornek.test/a", "alinti": "weekly"},
    ]}
    return PostDraft.model_validate(d | degisen)


def cikti(*duzeltmeler, cikar=()) -> DuzeltmeCiktisi:
    return DuzeltmeCiktisi(duzeltmeler=[{"yer": y, "eski": e, "yeni": n} for y, e, n in duzeltmeler],
                           cikarilacak_iddialar=list(cikar))


# --- yerleştirme (betik) -----------------------------------------------------------

def test_uygula_yalniz_isaretli_parcayi_degistirir():
    t = taslak()
    yeni, sorun = uygula(t, cikti(("slayt 1 metin", ISARETLI, "Üç alışkanlık, kurulum yok.")))
    assert sorun == [] and yeni.slaytlar[0].metin == "Üç alışkanlık, kurulum yok."
    assert yeni.model_dump(exclude={"slaytlar"}) == t.model_dump(exclude={"slaytlar"})
    assert yeni.slaytlar[1:] == t.slaytlar[1:]


def test_uygula_silme_ve_iddia_cikarma():
    t = taslak(aciklama="Birinci cümle burada duruyor. Uydurma cümle. Son cümle de burada.")
    yeni, sorun = uygula(t, cikti(("açıklama", "Uydurma cümle.", ""), cikar=[2]))
    assert sorun == [] and yeni.aciklama == "Birinci cümle burada duruyor. Son cümle de burada."
    assert [i.metin for i in yeni.iddialar] == ["Öğrenci planı ücretsiz."]


def test_uygula_ayni_metin_iki_yerde_ise_yer_etiketiyle_secer():
    t = taslak(aciklama="Tekrarlanan ifade burada geçiyor ve açıklamada da var.",
               kanca="Tekrarlanan ifade burada geçiyor")
    yeni, sorun = uygula(t, cikti(("açıklama", "Tekrarlanan ifade burada geçiyor", "Yumuşatılmış ifade")))
    assert sorun == [] and yeni.kanca == "Tekrarlanan ifade burada geçiyor"
    assert yeni.aciklama.startswith("Yumuşatılmış ifade")
    _, sorun = uygula(t, cikti(("slayt 2", "Tekrarlanan ifade burada geçiyor", "x y z")))
    assert "birden fazla yerde" in sorun[0]


@pytest.mark.parametrize("c, beklenen", [
    (cikti(("kanca", "taslakta olmayan bir cümle", "x")), "birebir bulunamadı"),
    (cikti(cikar=[9]), "geçersiz iddia numarası"),
    (cikti(), "boş"),
    (cikti(("kanca", "Ders notlarını özete çeviren 3 yapay zekâ alışkanlığı", "")), "şemaya uymuyor"),
    (cikti(("kanca", "Ders notlarını", "Ders notlarını")), "değiştirmedi"),
])
def test_uygula_hicbir_seyi_yarim_birakmaz(c, beklenen):
    yeni, sorun = uygula(taslak(), c)
    assert yeni is None and beklenen in sorun[0]


def test_duzeltme_mesaji_yer_etiketli_metin_ve_bulgu_icerir():
    a = ArastirmaSonucu(ozet="Yeterince uzun bir özet metni.", deger=True, gerekce="g", iddialar=[])
    m = build_patch_message({"url": "https://ornek.test/a"}, a, taslak("reel"), ["sahne 2 ekranda: kaynakta yok — “x”"])
    assert "[sahne 2 ekranda] Özet değil, soru iste" in m and "[sahne 2 seslendirme]" in m
    assert "<bekci_bulgulari>\n- sahne 2 ekranda" in m and "#yapayzeka" not in m
    assert "1. (ikincil) Öğrenci planı ücretsiz." in m


class SiraliYazar:
    """Nokta düzeltme isteklerine sırayla verilen yanıtları döndürür; taslak isteklerini DryClient'a bırakır."""

    def __init__(self, yanitlar=()):
        self.yanitlar, self.ic, self.istekler = list(yanitlar), DryClient(), []

    def complete(self, *, system, messages, max_tokens):
        self.istekler.append(messages[-1]["content"])
        if "<taslak_metinleri>" in messages[0]["content"] and self.yanitlar:
            return LLMResult(self.yanitlar.pop(0), 900, 80, "end_turn")
        return self.ic.complete(system=system, messages=messages, max_tokens=max_tokens)


def test_nokta_duzeltme_bir_kez_yeniden_dener(settings, repo):
    kotu = json.dumps({"duzeltmeler": [{"yer": "kanca", "eski": "yok böyle bir metin", "yeni": "x"}]})
    iyi = cikti(("slayt 1 metin", ISARETLI, "Üç alışkanlık.")).model_dump_json()
    yazar = SiraliYazar([kotu, iyi])
    run = repo.start_run(mode="gercek", agent="test", model="m", params={}, requested=1)
    a = ArastirmaSonucu(ozet="Yeterince uzun bir özet metni.", deger=True, gerekce="g", iddialar=[])
    yeni, neden, stop = nokta_duzelt(client=yazar, system="s", haber={"url": "https://ornek.test/a"}, arastirma=a,
                                     draft=taslak(), sorunlar=["slayt 1: kaynakta yok"], settings=settings,
                                     guard=new_guard(settings, repo), repo=repo, rep=RunReport(run_id=run),
                                     dry=False, draft_index=1, log=SESSIZ)
    assert yeni.slaytlar[0].metin == "Üç alışkanlık." and neden is None and stop is None
    assert "birebir bulunamadı" in yazar.istekler[1]
    cagrilar = repo.conn.execute("SELECT format, ok FROM llm_calls WHERE run_id = ? ORDER BY id", (run,)).fetchall()
    assert [tuple(c) for c in cagrilar] == [("duzeltme", 0), ("duzeltme", 1)]


def test_nokta_duzeltme_olmazsa_bastan_yazima_duser(settings, repo):
    kotu = json.dumps({"duzeltmeler": [{"yer": "kanca", "eski": "yok böyle bir metin", "yeni": "x"}]})
    yazar = SiraliYazar([kotu, kotu])
    ozet = calistir(settings, repo, writer_client=yazar, checker_client=Denetci(["desteksiz", "temiz", "temiz"]))
    assert ozet["yazim"].produced == 2
    assert "<onceki_taslak>" in yazar.istekler[3] and "<bekci_bulgulari>" in yazar.istekler[3]


# --- son kontrol (katman 3) ------------------------------------------------------------

class SonDenetci:
    """Taslakta ISARETLI geçiyorsa onu 'kaynakta yok' diye işaretler; yoksa temiz der."""

    def __init__(self):
        self.cagri = 0

    def complete(self, *, system, messages, max_tokens):
        self.cagri += 1
        t = json.loads(re.search(r"^<taslak>\n(.*?)\n</taslak>$", messages[0]["content"], re.S | re.M).group(1))
        bulgu = ([{"yer": "slayt 1 metin", "ifade": ISARETLI, "neden": "kaynakta yok"}]
                 if ISARETLI in json.dumps(t, ensure_ascii=False) else [])
        return LLMResult(json.dumps({"iddialar": [{"no": i["no"], "karar": "destekleniyor", "gerekce": "ok"}
                                                  for i in t["iddialar"]],
                                     "desteksiz_ifadeler": bulgu, "ozet": "son"}), 900, 120, "end_turn")


def ilk_post(repo):
    return repo.list_posts(status="taslak")[-1]   # liste yeniden eskiye sıralı


def test_son_kontrol_bulgusu_nokta_duzeltmeyle_giderilir(settings, repo):
    # yalnız ilk taslağın son kontrol düzeltmesine doğru yanıt var; ikincisi DryClient'a düşer
    yazar = SiraliYazar([cikti(("slayt 1 metin", ISARETLI, "Üç alışkanlık.")).model_dump_json()])
    son = SonDenetci()
    ozet = calistir(settings, repo, writer_client=yazar, final_checker_client=son)
    assert ozet["yazim"].produced == 2 and son.cagri == 2          # her kabul edilen taslağa bir kez
    p = ilk_post(repo)
    assert ISARETLI not in p["payload_json"] and "bulgular nokta düzeltmeyle giderildi" in p["note"]
    assert not any(n.startswith("⚠") for n in p["note"].split("; "))
    assert [(a["layer"], a["verdict"]) for a in repo.audits_for_post(p["id"])] == [(2, "kabul"), (3, "red"), (2, "kabul")]


def test_son_kontrol_cozulemezse_reddetmez_insana_uyari_birakir(settings, repo):
    son = SonDenetci()  # DryClient yalnız kancayı düzeltir: işaretli ifade yerinde kalır
    calistir(settings, repo, final_checker_client=son)
    p = ilk_post(repo)
    assert p["status"] == "taslak" and ISARETLI in p["payload_json"]
    assert "⚠ son kontrol bulgusu (düzeltmeden sonra hâlâ duruyor)" in p["note"]


def test_son_kontrol_yoksa_atlandi_notu(settings, repo):
    calistir(settings, repo, final_checker_client=None)
    assert all("⚠ son kontrol yapılmadı" in p["note"] for p in repo.list_posts(status="taslak"))


def test_varsayilan_yalniz_carousel_reel_insan_acinca(settings, repo):
    from app.config import AKTIF_FORMATLAR
    from app.generate import aktif_formatlar
    assert AKTIF_FORMATLAR == ("carousel",)
    calistir(settings, repo)
    assert {p["format"] for p in repo.list_posts(limit=10)} == {"carousel"}
    with pytest.raises(ValueError, match="AKTIF_FORMATLAR"):
        aktif_formatlar(replace(settings, formats=("video",)))


def test_reel_acilinca_sirayla_doner(settings, repo):
    calistir(replace(settings, formats=("carousel", "reel")), repo)
    assert [p["format"] for p in reversed(repo.list_posts(limit=10))] == ["carousel", "reel"]


def test_kosu_basina_taslak_siniri(settings, repo):
    ozet = calistir(replace(settings, write_top_n=1), repo)
    assert ozet["yazim"].produced == 1
    yazilmadi = [n for n in repo.list_news() if (n["drop_reason"] or "").startswith("yazılmadı")]
    assert len(yazilmadi) == 1 and yazilmadi[0]["status"] == "elendi"
