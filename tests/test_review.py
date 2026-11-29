import json

import pytest

from app import review
from tests.test_pipeline import calistir


@pytest.fixture
def taslaklar(settings, repo):
    calistir(settings, repo)
    return [p["id"] for p in repo.list_posts(status="taslak")]


def test_onay_duzenlemesiz(repo, taslaklar):
    pid = taslaklar[0]
    assert review.onayla(repo, pid) == 0.0
    assert repo.get_post(pid)["status"] == "onaylandi"
    assert repo.reviews_for_post(pid)[-1]["action"] == "onay"


def test_gecersiz_gecisler(repo, taslaklar):
    pid = taslaklar[0]
    with pytest.raises(review.KararHatasi):
        review.paylasildi_isaretle(repo, pid)          # önce onay gerekir
    review.onayla(repo, pid)
    with pytest.raises(review.KararHatasi):
        review.onayla(repo, pid)                       # iki kez onaylanmaz
    with pytest.raises(review.KararHatasi):
        review.reddet(repo, pid, "boyle-neden-yok")


def test_duzenleme_sema_ile_dogrulanir_ve_olculur(repo, taslaklar):
    pid = taslaklar[0]
    eski = json.loads(repo.get_post(pid)["payload_json"])
    with pytest.raises(ValueError):
        review.duzenle(repo, pid, {"hashtagler": ["#tek"]})            # en az 5 hashtag
    with pytest.raises(review.KararHatasi):
        review.duzenle(repo, pid, {"iddialar": []})                    # iddialar dokunulmaz
    assert review.duzenle(repo, pid, {"kanca": eski["kanca"]}) == 0.0  # değişiklik yok → kayıt yok
    oran = review.duzenle(repo, pid, {"kanca": "Tamamen yeni bir kanca cümlesi"})
    assert 0 < oran < 1
    assert json.loads(repo.get_post(pid)["payload_json"])["kanca"] == "Tamamen yeni bir kanca cümlesi"
    assert json.loads(repo.get_post(pid)["payload_json"])["iddialar"] == eski["iddialar"]
    duz = [r for r in repo.reviews_for_post(pid) if r["action"] == "duzenleme"]
    assert len(duz) == 1 and json.loads(duz[0]["before_json"])["kanca"] == eski["kanca"]


def test_onay_ilk_hale_gore_toplam_duzenlemeyi_olcer(repo, taslaklar):
    pid = taslaklar[0]
    review.duzenle(repo, pid, {"kanca": "Birinci düzenleme kancası"})
    review.duzenle(repo, pid, {"aciklama": "İkinci düzenlemede açıklama tamamen değişti, kısa ve yeni."})
    oran = review.onayla(repo, pid)
    tek = review.duzenleme_orani(json.dumps(json.loads(repo.reviews_for_post(pid)[1]["before_json"])),
                                 repo.get_post(pid)["payload_json"])
    assert oran > 0 and oran >= tek * 0.99


def test_paylasildi_link_dogrulamasi(repo, taslaklar):
    pid = taslaklar[0]
    review.onayla(repo, pid)
    with pytest.raises(review.KararHatasi):
        review.paylasildi_isaretle(repo, pid, "https://kotu-site.test/x")
    review.paylasildi_isaretle(repo, pid, "https://www.instagram.com/p/ABC123/")
    assert repo.get_post(pid)["status"] == "paylasildi"


def test_metrikler(settings, repo, taslaklar):
    a, b = taslaklar
    review.duzenle(repo, a, {"kanca": "Değişmiş bir kanca cümlesi burada"})
    review.onayla(repo, a)
    review.reddet(repo, b, "ton", "fazla resmi")
    m = review.metrikler(repo, settings)
    assert (m.onaylanan, m.reddedilen) == (1, 1) and m.onay_orani == 0.5
    assert m.ort_duzenleme and m.ort_duzenleme > 0
    assert m.ret_nedenleri == [("Ton / ses bana uymuyor", 1)]
    assert m.bekci_ilk_tur == {"kabul": 2}


def test_onaylanan_sonra_reddedilirse_sayim_son_karara_gore(settings, repo, taslaklar):
    pid = taslaklar[0]
    review.onayla(repo, pid)
    review.reddet(repo, pid, "tekrar")
    assert repo.review_counts() == {"ret": 1}
