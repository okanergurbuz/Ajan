import json

import pytest
from pydantic import ValidationError

from app.dry import sample_draft
from app.prompts import load_prompt
from app.schemas import Iddia, PostDraft, extract_json, parse_draft


@pytest.mark.parametrize("fmt", ["carousel", "reel", "tek-gorsel"])
def test_ornek_taslaklar_gecerli(fmt):
    PostDraft.model_validate(sample_draft(fmt))


def test_carousel_tek_slayt_reddedilir():
    d = sample_draft("carousel")
    d["slaytlar"] = d["slaytlar"][:1]
    with pytest.raises(ValidationError, match="3–10 slayt"):
        PostDraft.model_validate(d)


def test_slayt_numaralari_sirali_olmali():
    d = sample_draft("carousel")
    d["slaytlar"][1]["no"] = 7
    with pytest.raises(ValidationError, match="sırayla"):
        PostDraft.model_validate(d)


def test_reel_sahnesiz_reddedilir():
    d = sample_draft("reel")
    d["sahneler"] = []
    with pytest.raises(ValidationError):
        PostDraft.model_validate(d)


def test_reel_90_saniyeyi_asamaz():
    d = sample_draft("reel")
    d["sahneler"] = [{"sure_sn": 30, "ekranda": "x", "seslendirme": ""}] * 4
    with pytest.raises(ValidationError, match="90"):
        PostDraft.model_validate(d)


@pytest.mark.parametrize("etiket", ["yapayzeka", "#yapay zeka", "#ai!"])
def test_gecersiz_hashtag(etiket):
    d = sample_draft("carousel")
    d["hashtagler"][0] = etiket
    with pytest.raises(ValidationError, match="hashtag"):
        PostDraft.model_validate(d)


def test_uzun_hashtag_reddedilir():
    d = sample_draft("carousel")
    d["hashtagler"][0] = "#" + "a" * 20
    with pytest.raises(ValidationError, match="çok uzun"):
        PostDraft.model_validate(d)


def test_en_fazla_8_hashtag():
    d = sample_draft("carousel")
    d["hashtagler"] = [f"#etiket{i}" for i in range(9)]
    with pytest.raises(ValidationError):
        PostDraft.model_validate(d)


def test_uzun_gorsel_metni_reddedilir():
    d = sample_draft("tek-gorsel")
    d["gorsel_metni"] = "x" * 101
    with pytest.raises(ValidationError):
        PostDraft.model_validate(d)


def test_uzun_aciklama_reddedilir():
    d = sample_draft("carousel")
    d["aciklama"] = "x" * 1001
    with pytest.raises(ValidationError):
        PostDraft.model_validate(d)


def test_prompt_yeni_kurallari_icerir():
    p = load_prompt("writer")
    assert "2,5 kelime" in p and "en fazla 90 karakter" in p and "iddia DEĞİLDİR" in p


def test_hashtag_tekrari_reddedilir():
    d = sample_draft("carousel")
    d["hashtagler"][1] = d["hashtagler"][0].upper()
    with pytest.raises(ValidationError, match="tekrar"):
        PostDraft.model_validate(d)


def test_kaynaksiz_iddia_birincil_olamaz():
    with pytest.raises(ValidationError, match="dogrulanamadi"):
        Iddia(metin="Bir iddia", etiket="birincil", kaynak=None)
    Iddia(metin="Bir iddia", etiket="dogrulanamadi", kaynak=None)
    with pytest.raises(ValidationError, match="alıntısı"):
        Iddia(metin="Bir iddia", etiket="birincil", kaynak="https://ornek.com")
    Iddia(metin="Bir iddia", etiket="birincil", kaynak="https://ornek.com", alinti="Kaynaktaki cümle.")


def test_fazladan_alan_reddedilir():
    d = sample_draft("carousel") | {"paylas": True}
    with pytest.raises(ValidationError):
        PostDraft.model_validate(d)


def test_extract_json_kod_blogunu_soyar():
    metin = 'İşte:\n```json\n{"a": 1}\n```\n'
    assert json.loads(extract_json(metin)) == {"a": 1}
    with pytest.raises(ValueError):
        extract_json("JSON yok")


def test_parse_draft_format_uyusmazligi():
    raw = json.dumps(sample_draft("reel"), ensure_ascii=False)
    with pytest.raises(ValueError, match="format"):
        parse_draft(raw, expected_format="carousel")


def test_prompt_semayi_icerir_insan_notlarini_icermez():
    p = load_prompt("writer")
    assert "{{SEMA}}" not in p
    assert "<!--" not in p
    assert '"hashtagler"' in p
