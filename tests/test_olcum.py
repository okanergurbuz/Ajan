import json

import pytest

from app import fixtures
from app.db.repo import Repo
from app.dry import sample_draft
from app.schemas import PostDraft
from olc import karsilastir
from olc.hakem import alinti_olcutleri, kor_sira
from olc.naif import dogrulayici, make_tool, system_prompt
from olc.ortak import OrtakSayfalar, haberleri_yukle, snapshot_al


@pytest.fixture
def snapshot(settings):
    return snapshot_al(sources=fixtures.KURU_KAYNAKLAR, fetch_feed=fixtures.fetch_feed, settings=settings,
                       boyut=40, log=lambda _: None)


def test_snapshot_numarali_ve_veritabanina_ayni_idlerle_yuklenir(snapshot, repo):
    assert [h["id"] for h in snapshot] == list(range(1, len(snapshot) + 1)) and len(snapshot) == 4
    haberleri_yukle(repo, snapshot)
    assert repo.get_news(2)["url"] == snapshot[1]["url"]


def test_ortak_sayfalar_bir_kez_indirir(tmp_path):
    sayac = []
    s = OrtakSayfalar(tmp_path, lambda u: sayac.append(u) or b"<p>x</p>")
    assert s("https://a.test/1") == s("https://a.test/1") == b"<p>x</p>"
    assert len(sayac) == 1 and s.indirilen == 1


def test_naif_prompt_yazar_kurallarini_ve_semayi_icerir():
    p = system_prompt()
    assert "Doğruluk kuralları" in p and "kaynaklı mod" in p and '"haber_id"' in p
    assert "{{" not in p and "<!--" not in p


def test_naif_cikti_dogrulamasi(snapshot):
    dogrula = dogrulayici(snapshot)
    t = sample_draft("carousel", "teknoloji")
    assert len(dogrula(json.dumps({"taslaklar": [{"haber_id": 1, "taslak": t}]})).taslaklar) == 1
    with pytest.raises(ValueError, match="listede olmayan"):
        dogrula(json.dumps({"taslaklar": [{"haber_id": 99, "taslak": t}]}))
    with pytest.raises(ValueError, match="birden fazla"):
        dogrula(json.dumps({"taslaklar": [{"haber_id": 1, "taslak": t}, {"haber_id": 1, "taslak": t}]}))


def test_naif_arac_izin_listesi(snapshot, repo):
    oku = make_tool(repo=repo, snapshot=snapshot, fetch_page=fixtures.fetch_page, page_max_chars=5000).fonk
    assert "izin yok" in oku("https://kotu-site.test/topla")["hata"]
    assert "pull request" in oku("https://ornek-haber.test/haber/kod-asistani")["metin"]


def test_alinti_olcutleri(repo):
    repo.save_page("https://ornek-haber.test/h", None, "Asistan artık PR inceliyor. Öğrenciler de kullanabiliyor.")
    t = PostDraft.model_validate(sample_draft("carousel") | {"iddialar": [
        {"metin": "PR inceler", "etiket": "birincil", "kaynak": "https://ornek-haber.test/h", "alinti": "artık PR inceliyor"},
        {"metin": "uydurma", "etiket": "ikincil", "kaynak": "https://ornek-haber.test/h", "alinti": "ücretsiz"},
        {"metin": "kaynaksız", "etiket": "dogrulanamadi"},
    ]})
    o = alinti_olcutleri(t, repo, {"source_type": "haber"})
    assert o == {"iddia": 3, "kaynakli": 2, "alinti_bulunan": 1, "alinti_bulunamayan": 1, "birincil_ihlali": 1}


def test_kor_sira_tekrarlanabilir_ve_harfli():
    ogeler = [{"yol": y, "i": i} for i, y in enumerate(["merdiven", "merdiven", "naif"])]
    a, b = kor_sira(ogeler, "etiket"), kor_sira(ogeler, "etiket")
    assert [o["harf"] for o in a] == ["A", "B", "C"] and a == b


def test_kuru_olcum_uctan_uca(monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path / "data")
    klasor = tmp_path / "olc"
    assert karsilastir.main(["--kuru", "--klasor", str(klasor), "--etiket", "deneme"]) == 0
    sonuc = json.loads((klasor / "sonuclar" / "deneme.json").read_text(encoding="utf-8"))
    assert sonuc["yollar"]["merdiven"]["taslak"] == 2 and sonuc["yollar"]["naif"]["taslak"] == 2
    assert sonuc["yollar"]["naif"]["alinti"]["birincil_ihlali"] == 1   # naif yol haber sitesine 'birincil' dedi
    assert sonuc["yollar"]["merdiven"]["alinti"]["birincil_ihlali"] == 0  # merdivende betik düzeltir
    md = (klasor / "SONUC.md").read_text(encoding="utf-8")
    assert "| Maliyet |" in md and "#### Taslak D" in md
    anahtar = json.loads((klasor / "veri" / "deneme" / "anahtar.json").read_text(encoding="utf-8"))
    assert {a["yol"] for a in anahtar} == {"merdiven", "naif"}
    assert "merdiven" not in md.split("### Kör değerlendirme")[1]   # kör bölüm yolu ele vermez
    hub = Repo(tmp_path / "data" / "kuru.db")
    assert [r["agent"] for r in reversed(hub.list_runs(3))] == ["olcum-merdiven", "olcum-naif", "olcum-hakem"]
    hub.close()
    # aynı etiketle ikinci koşu bölümü çoğaltmaz, aynı snapshot'la tekrar edilebilir
    assert karsilastir.main(["--kuru", "--klasor", str(klasor), "--etiket", "deneme",
                             "--snapshot", str(klasor / "veri" / "deneme" / "snapshot.json")]) == 0
    assert (klasor / "SONUC.md").read_text(encoding="utf-8").count("<!-- olcum:deneme:baslangic -->") == 1


def test_sadece_merdiven_ayni_girdiyle_karsilastirir(monkeypatch, tmp_path):
    monkeypatch.setattr("app.config.DATA_DIR", tmp_path / "data")
    klasor = tmp_path / "olc"
    snap = klasor / "veri" / "ilk" / "snapshot.json"
    assert karsilastir.main(["--kuru", "--klasor", str(klasor), "--etiket", "ilk"]) == 0
    indirilen = len(list((klasor / "veri" / "ilk" / "sayfalar").iterdir()))

    with pytest.raises(SystemExit):  # --onceki olmadan çalışmaz
        karsilastir.main(["--kuru", "--klasor", str(klasor), "--sadece-merdiven", "--snapshot", str(snap)])
    assert karsilastir.main(["--kuru", "--klasor", str(klasor), "--etiket", "ayar", "--sadece-merdiven",
                             "--snapshot", str(snap), "--onceki", "ilk"]) == 0

    # aynı sayfa önbelleği kullanıldı: yeni indirme yok, yeni etiket klasöründe sayfa yok
    assert len(list((klasor / "veri" / "ilk" / "sayfalar").iterdir())) == indirilen
    assert not (klasor / "veri" / "ayar" / "sayfalar").exists()
    md = (klasor / "SONUC.md").read_text(encoding="utf-8")
    bolum = md.split("<!-- olcum:ayar:baslangic -->")[1].split("<!-- olcum:ayar:bitis -->")[0]
    assert "| Ölçüt | Merdiven · ilk | Merdiven · ayar | Naif · ilk |" in bolum
    assert "Naif yol yeniden koşturulmadı" in bolum
    # kör insan karşılaştırması: önceki merdivenin 2 taslağı + bu koşunun 2 taslağı, koşu adı yazmadan
    kor = bolum.split("### Kör değerlendirme")[1]
    taslaklar = kor[kor.index("#### Taslak A"):]
    assert kor.count("#### Taslak ") == 4 and "· ilk" not in taslaklar and "· ayar" not in taslaklar
    anahtar = json.loads((klasor / "veri" / "ayar" / "anahtar.json").read_text(encoding="utf-8"))
    assert sorted(a["kosu"] for a in anahtar["insan"]) == ["ayar", "ayar", "ilk", "ilk"]
    sonuc = json.loads((klasor / "sonuclar" / "ayar.json").read_text(encoding="utf-8"))
    assert sonuc["karsilastirma"]["onceki"] == "ilk" and sonuc["karsilastirma"]["naif"] == "ilk"
    assert "naif" not in sonuc["yollar"] and sonuc["ayarlar"]["max_per_source"] == 2
    hub = Repo(tmp_path / "data" / "kuru.db")
    assert [r["agent"] for r in reversed(hub.list_runs(2))] == ["olcum-merdiven", "olcum-hakem"]
    hub.close()

    # zincir: önceki ölçümde naif yok → naif sütunu zincirdeki ilk ölçümden gelir
    assert karsilastir.main(["--kuru", "--klasor", str(klasor), "--etiket", "ucuncu", "--sadece-merdiven",
                             "--snapshot", str(snap), "--onceki", "ayar", "--degisiklik", "niş genişledi"]) == 0
    ucuncu = (klasor / "SONUC.md").read_text(encoding="utf-8").split("<!-- olcum:ucuncu:baslangic -->")[1]
    assert "| Ölçüt | Merdiven · ayar | Merdiven · ucuncu | Naif · ilk |" in ucuncu
    assert "Değişiklik: niş genişledi." in ucuncu
