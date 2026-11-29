"""Hakem ve nesnel ölçütler.

- alinti_olcutleri (betik, model yok): kaynak gösterilen iddiaların alıntısı, o yolun gerçekten okuduğu
  sayfada birebir geçiyor mu; haber sitesinden 'birincil' etiketi var mı.
- hakem_kos (model): her taslak ayrı çağrıda, hangi yoldan geldiği söylenmeden, bekçiyle AYNI ölçütle
  (app/prompts/checker.md) ve aynı kaynak metne karşı denetlenir. Kaynak metin: haberin ana sayfası
  + iki yolun bu alan adında okuduğu tüm sayfalar.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field, replace
from string import ascii_uppercase
from typing import Callable
from urllib.parse import urlsplit

from app.agents.researcher import extract_text
from app.audit import build_audit_message, model_denetimi
from app.budget import BudgetGuard
from app.checks import alinti_var_mi
from app.config import Settings
from app.db.repo import Repo
from app.llm import LLMClient
from app.runlog import RunReport
from app.schemas import PostDraft
from app.tools.rss import normalize_url
from olc.ortak import OlcumAyarlari

AGENT = "hakem"


def alinti_olcutleri(taslak: PostDraft, repo: Repo, haber: dict) -> dict:
    kaynakli = [i for i in taslak.iddialar if i.etiket != "dogrulanamadi"]
    dogrulanan = 0
    for i in kaynakli:
        sayfa = repo.get_page(normalize_url(i.kaynak or ""))
        if sayfa is not None and alinti_var_mi(i.alinti or "", sayfa["text"]):
            dogrulanan += 1
    return {
        "iddia": len(taslak.iddialar),
        "kaynakli": len(kaynakli),
        "alinti_bulunan": dogrulanan,
        "alinti_bulunamayan": len(kaynakli) - dogrulanan,
        "birincil_ihlali": sum(1 for i in kaynakli if i.etiket == "birincil" and haber["source_type"] != "resmi"),
    }


def kaynak_metinleri(haber: dict, repolar: list[Repo], sayfalar: Callable[[str], bytes],
                     page_max: int) -> list[tuple[str, str]]:
    host = urlsplit(haber["url"]).netloc.lower()
    metinler: dict[str, str] = {}
    try:
        metinler[haber["url"]] = extract_text(sayfalar(haber["url"]), page_max)
    except Exception:  # ana sayfa indirilemezse yolların okuduklarıyla devam
        pass
    for r in repolar:
        for p in r.list_pages():
            if urlsplit(p["url"]).netloc.lower() == host:
                metinler.setdefault(p["url"], p["text"])
    return [(u, t) for u, t in metinler.items() if t.strip()]


@dataclass
class HakemSonucu:
    harf: str
    yol: str
    haber_id: int
    kanca: str
    destekleniyor: int = 0
    kismen: int = 0
    desteklenmiyor: int = 0
    desteksiz_ifade: int = 0
    temiz: bool | None = None            # None: denetlenemedi
    ozet: str = ""
    bulgular: list[str] = field(default_factory=list)


def kor_sira(ogeler: list[dict], tohum: str) -> list[dict]:
    """Taslakları karıştırıp harf verir; harf→yol eşleşmesi raporda gizli tutulur."""
    karisik = list(ogeler)
    random.Random(tohum).shuffle(karisik)
    return [{**o, "harf": ascii_uppercase[i]} for i, o in enumerate(karisik)]


def hakem_kos(*, ogeler: list[dict], repolar: list[Repo], settings: Settings, oa: OlcumAyarlari,
              client: LLMClient, guard: BudgetGuard, repo: Repo, sayfalar: Callable[[str], bytes], dry: bool,
              log: Callable[[str], None] = print) -> tuple[RunReport, list[HakemSonucu]]:
    """ogeler: kor_sira çıktısı — her biri {harf, yol, haber, taslak}."""
    hs = replace(settings, checker_model=oa.hakem_model, checker_price_input_per_mtok=oa.hakem_fiyat[0],
                 checker_price_output_per_mtok=oa.hakem_fiyat[1], checker_max_tokens=oa.hakem_max_tokens,
                 checker_effort=oa.hakem_effort)
    run_id = repo.start_run(mode="kuru" if dry else "gercek", agent=AGENT, model=oa.hakem_model,
                            params={"taslak": len(ogeler), "effort": oa.hakem_effort}, requested=len(ogeler))
    rep = RunReport(run_id=run_id)
    sonuclar: list[HakemSonucu] = []
    for n, o in enumerate(ogeler, 1):
        t: PostDraft = o["taslak"]
        s = HakemSonucu(harf=o["harf"], yol=o["yol"], haber_id=o["haber"]["id"], kanca=t.kanca)
        kaynaklar = kaynak_metinleri(o["haber"], repolar, sayfalar, settings.page_max_chars)
        if not kaynaklar:
            s.ozet = "kaynak metin yok"
            sonuclar.append(s)
            continue
        sonuc, err, stop, _ = model_denetimi(
            client=client, settings=hs, user=build_audit_message(t, kaynaklar, settings.audit_source_max_chars),
            n_iddia=len(t.iddialar), guard=guard, repo=repo, rep=rep, dry=dry, sira=n, log=log)
        if stop:
            rep.status, rep.stop_reason = "tavan", stop
            s.ozet = f"tavan: {stop}"
            sonuclar.append(s)
            log(f"   ⛔ hakem durdu — {stop}")
            break
        if sonuc is None:
            s.ozet = f"hakem çıktısı geçersiz: {err}"
        else:
            for i in sonuc.iddialar:
                setattr(s, i.karar, getattr(s, i.karar) + 1)
            s.desteksiz_ifade = len(sonuc.desteksiz_ifadeler)
            s.temiz = s.desteklenmiyor == 0 and s.desteksiz_ifade == 0
            s.ozet = sonuc.ozet
            s.bulgular = [f"{f.yer}: “{f.ifade}” — {f.neden}" for f in sonuc.desteksiz_ifadeler] + \
                         [f"iddia {i.no} {i.karar}: {i.gerekce}" for i in sonuc.iddialar if i.karar != "destekleniyor"]
        log(f"   ⚖ {s.harf}: {'temiz' if s.temiz else ('denetlenemedi' if s.temiz is None else 'sorunlu')}"
            f" · desteksiz ifade {s.desteksiz_ifade} · iddia ✓{s.destekleniyor} ~{s.kismen} ✗{s.desteklenmiyor}")
        sonuclar.append(s)
    rep.produced = sum(1 for s in sonuclar if s.temiz is not None)
    repo.update_run(run_id, produced=rep.produced)
    repo.finish_run(run_id, status=rep.status, error=rep.stop_reason)
    return rep, sonuclar
