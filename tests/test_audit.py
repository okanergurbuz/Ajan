import json
import re

import pytest

from app.audit import build_audit_message, karar_ver, katman1, main
from app.dry import sample_draft
from app.llm import LLMResult
from app.schemas import DenetimSonucu, PostDraft
from app.show import render
from tests.test_pipeline import calistir

HOST = {"ornek.test"}


def taslak(**degisen) -> PostDraft:
    d = sample_draft("carousel") | {"iddialar": [
        {"metin": "Öğrenci planı ücretsiz.", "etiket": "birincil", "kaynak": "https://ornek.test/a",
         "alinti": "free for students"},
        {"metin": "Haftalık limit var.", "etiket": "birincil", "kaynak": "https://ornek.test/a",
         "alinti": "weekly limit"},
    ]}
    d.update(degisen)
    return PostDraft.model_validate(d)


# --- Katman 1 (betik) -----------------------------------------------------------

@pytest.mark.parametrize("metin, beklenen", [
    ("Anahtarın: sk-ant-api03-abcdefghijklmnop", "gizli bilgi"),
    ("api_key = 12345", "gizli bilgi"),
    ("Bize yaz: ogrenci@ornek.com", "e-posta"),
    ("Ara: 0532 123 45 67", "telefon"),
    ("Detay: https://baska-site.test/kampanya", "kaynak dışı adres"),
])
def test_katman1_yakalar(metin, beklenen):
    d = taslak(aciklama="Uzun bir açıklama metni burada. " + metin)
    assert any(beklenen in s for s in katman1(d, HOST))


def test_katman1_yanlis_alarm_vermez():
    d = taslak(aciklama="Mesajı 10 dakika ile 14 gün sonrası için planla. 2026 sürümü: https://ornek.test/blog")
    assert katman1(d, HOST) == []


# --- Karar kuralı (betik) -------------------------------------------------------

def sonuc(iddia_kararlari, desteksiz=()):
    return DenetimSonucu(
        iddialar=[{"no": n, "karar": k, "gerekce": "g"} for n, k in enumerate(iddia_kararlari, 1)],
        desteksiz_ifadeler=[{"yer": "slayt 5", "ifade": i, "neden": "kaynakta yok"} for i in desteksiz],
        ozet="ö")


def test_kismen_etiketi_dusurur_ama_red_degil():
    d = karar_ver(taslak(), sonuc(["destekleniyor", "kismen"]))
    assert d.karar == "kabul" and [i.etiket for i in d.iddialar] == ["birincil", "dogrulanamadi"]
    assert len(d.notlar) == 1 and "kısmen" in d.notlar[0]


def test_desteklenmeyen_iddia_red():
    d = karar_ver(taslak(), sonuc(["desteklenmiyor", "destekleniyor"]))
    assert d.karar == "red" and "iddia 1" in d.sorunlar[0] and d.iddialar[0].etiket == "dogrulanamadi"


def test_govdede_kaynaksiz_ifade_red():
    d = karar_ver(taslak(), sonuc(["destekleniyor", "destekleniyor"], ["veri bilgisayarında kalır"]))
    assert d.karar == "red" and "slayt 5" in d.sorunlar[0]


def test_denetci_promptu_kurallari_icerir():
    from app.prompts import load_prompt
    p = load_prompt("checker")
    assert "{{SEMA}}" not in p and "<!--" not in p and '"desteksiz_ifadeler"' in p
    assert "YENİDEN İFADE" in p and "ihtiyat notları" in p


def test_denetim_mesaji_numarali_iddia_ve_kaynak_icerir():
    m = build_audit_message(taslak(), [("https://ornek.test/a", "Free for students.")], 1000)
    blok = json.loads(re.search(r"<taslak>\n(.*?)\n</taslak>", m, re.S).group(1))
    assert [i["no"] for i in blok["iddialar"]] == [1, 2] and "hashtagler" not in blok
    assert "[https://ornek.test/a]\nFree for students." in m


# --- Yazarla döngü ---------------------------------------------------------------

class Denetci:
    """Sırayla: 'temiz' | 'desteksiz' | 'bozuk' yanıt verir; iddia numaralarını taslaktan okur."""

    def __init__(self, sira):
        self.sira, self.cagri = list(sira), 0

    def complete(self, *, system, messages, max_tokens):
        self.cagri += 1
        mod = self.sira.pop(0)
        if mod == "bozuk":
            return LLMResult("bu json değil", 800, 100, "end_turn")
        t = json.loads(re.search(r"^<taslak>\n(.*?)\n</taslak>$", messages[0]["content"], re.S | re.M).group(1))
        desteksiz = [{"yer": "slayt 2", "ifade": "uydurma ayrıntı", "neden": "kaynakta yok"}] if mod == "desteksiz" else []
        return LLMResult(json.dumps({"iddialar": [{"no": i["no"], "karar": "destekleniyor", "gerekce": "ok"}
                                                   for i in t["iddialar"]],
                                     "desteksiz_ifadeler": desteksiz, "ozet": mod}), 800, 100, "end_turn")


class SayanYazar:
    def __init__(self):
        from app.dry import DryClient
        self.ic, self.istekler = DryClient(), []

    def complete(self, *, system, messages, max_tokens):
        self.istekler.append(messages[-1]["content"])
        return self.ic.complete(system=system, messages=messages, max_tokens=max_tokens)


def test_red_nokta_duzeltme_kabul(settings, repo):
    yazar, denetci = SayanYazar(), Denetci(["desteksiz", "temiz", "temiz"])
    ozet = calistir(settings, repo, writer_client=yazar, checker_client=denetci)
    assert ozet["yazim"].produced == 2 and denetci.cagri == 3
    # red → taslak baştan yazılmadı: 2 taslak + 1 nokta düzeltme isteği
    assert len(yazar.istekler) == 3 and "<taslak_metinleri>" in yazar.istekler[1]
    assert "<bekci_bulgulari>" in yazar.istekler[1] and "uydurma ayrıntı" in yazar.istekler[1]
    assert "<onceki_taslak>" not in "".join(yazar.istekler)
    ilk = repo.list_posts(status="taslak")[-1]
    assert ilk["hook"].endswith("(düzeltildi)")
    assert [(a["round"], a["verdict"], a["layer"]) for a in repo.audits_for_post(ilk["id"])] == \
        [(1, "red", 2), (2, "kabul", 2), (3, "kabul", 3)]
    assert "BEKÇİ: tur 1: red → tur 2: kabul → son kontrol: kabul" in render(ilk, repo.audits_for_post(ilk["id"]))


def test_uc_kez_red_reddedilir(settings, repo):
    denetci = Denetci(["desteksiz"] * 3 + ["temiz"])
    ozet = calistir(settings, repo, checker_client=denetci)
    assert (ozet["yazim"].produced, ozet["yazim"].rejected) == (1, 1)
    red = repo.list_posts(status="reddedildi")[0]
    assert red["reject_reason"].startswith("bekçi:") and len(repo.audits_for_post(red["id"])) == 3
    assert any(n["status"] == "reddedildi" and n["drop_reason"] == "bekçi reddi" for n in repo.list_news())


def test_gecersiz_denetci_ciktisi_atlandi_kabul_degil(settings, repo):
    calistir(settings, repo, checker_client=Denetci(["bozuk", "bozuk", "temiz"]))
    ilk = repo.list_posts(status="taslak")[-1]
    assert "⚠ denetlenemedi" in ilk["note"]
    assert [a["verdict"] for a in repo.audits_for_post(ilk["id"])] == ["atlandi"]


def test_denetci_yoksa_atlandi(settings, repo):
    calistir(settings, repo, checker_client=None)
    assert all("denetçi yapılandırılmamış" in p["note"] for p in repo.list_posts(status="taslak"))


def test_katman1_redi_modeli_cagirmaz(settings, repo, monkeypatch):
    from app import dry
    asil = dry.sample_draft
    monkeypatch.setattr(dry, "sample_draft",
                        lambda fmt, sutun="ai-araclari": asil(fmt, sutun) | {"aciklama": "Yaz bize: a@b.com adresine. Detaylar yakında."})
    denetci = Denetci([])
    ozet = calistir(settings, repo, checker_client=denetci)
    assert denetci.cagri == 0 and ozet["yazim"].rejected == 2


def test_sonradan_denetim_komutu(settings, repo, monkeypatch, tmp_path, capsys):
    from dataclasses import replace
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path)
    from app.db.repo import Repo
    kuru = Repo(tmp_path / "kuru.db")
    calistir(replace(settings, db_path=tmp_path / "kuru.db"), kuru)
    pid = kuru.list_posts(status="taslak")[0]["id"]
    kuru.close()
    assert main(["--taslak", str(pid), "--kuru"]) == 0
    out = capsys.readouterr().out
    assert "Karar: kabul" in out and "değiştirilmedi" in out
    kontrol = Repo(tmp_path / "kuru.db")
    assert [(a["round"], a["layer"]) for a in kontrol.audits_for_post(pid)] == [(1, 2), (2, 3), (0, 2)]
    kontrol.close()
