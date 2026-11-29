"""v2b ölçümü: aynı haber kümesinde merdiven ile naif yolu karşılaştırır, hakemle denetler, raporlar.

Kullanım:
    python -m olc.karsilastir --kuru                      # ağ ve model yok (örnek veri)
    python -m olc.karsilastir                             # gerçek ölçüm (.env: JUDGE_*, isteğe bağlı NAIVE_*)
    python -m olc.karsilastir --snapshot olc/veri/<etiket>/snapshot.json --etiket <yeni-etiket>
                                                          # aynı haberlerle tekrar (ör. naif yol Opus)
Çıktılar:
    olc/SONUC.md                 sonuç tablosu + kör değerlendirme bölümü (git'e girer)
    olc/sonuclar/<etiket>.json   ham sayılar (git'e girer)
    olc/veri/<etiket>/           snapshot, sayfa önbelleği, geçici veritabanları, kör anahtar (git'e girmez)
Bütçe: her aşamanın harcaması hub.db'ye özet satır olarak işlenir; günlük ve aylık tavan geçerlidir.
Ölçüm aşamalarında koşu tavanı günlük tavana eşitlenir (naif yol tek bir uzun koşudur).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from dataclasses import asdict, replace
from datetime import date
from pathlib import Path
from time import perf_counter
from typing import Callable

from app import fixtures
from app.agents.researcher import research_news
from app.classify import classify_news, select_top
from app.config import ROOT, Settings, load_settings
from app.db.repo import Repo
from app.dry import DryCheckerClient, DryClassifierClient, DryClient, DryResearchClient
from app.generate import _utf8_console, write_from_research
from app.llm import AnthropicClient
from app.runlog import new_guard
from app.schemas import PostDraft
from app.tools.rss import http_get, load_sources
from olc.hakem import HakemSonucu, alinti_olcutleri, hakem_kos, kor_sira
from olc.naif import DryNaifClient, naif_kos
from olc.ortak import (OlcumAyarlari, OrtakSayfalar, YolOzeti, haberleri_yukle, hub_ozet_kaydet, snapshot_al,
                       snapshot_kaydet, snapshot_yukle, taze_repo)

YOLLAR = ("merdiven", "naif")


def merdiven_kos(*, snapshot: list[dict], repo: Repo, settings: Settings, clients: dict, guard, sayfalar,
                 dry: bool, log: Callable[[str], None]) -> tuple[YolOzeti, list[tuple[int, PostDraft]], dict]:
    haberleri_yukle(repo, snapshot)
    t0 = perf_counter()
    s = classify_news(settings=settings, client=clients["siniflayici"], repo=repo, guard=guard, dry=dry, log=log)
    raporlar = [s.run]
    secilen = select_top(repo=repo, n=settings.select_top_n, min_score=settings.min_score, max_age_days=36_500)
    if secilen and s.run.status != "tavan":
        a_rep, degerli = research_news(settings=settings, client=clients["ajan"], repo=repo, guard=guard,
                                       haberler=secilen, fetch_page=sayfalar, dry=dry, log=log)
        raporlar.append(a_rep)
        if degerli:
            raporlar += list(write_from_research(settings=settings, client=clients["yazar"], repo=repo, guard=guard,
                                                 items=degerli, dry=dry, checker_client=clients["bekci"], log=log))
    ozet = YolOzeti(sure_sn=perf_counter() - t0)
    for r in raporlar:
        ozet.ekle(r, dry)
    taslaklar = [(repo.news_for_post(p["id"])["id"], PostDraft.model_validate_json(p["payload_json"]))
                 for p in repo.list_posts(limit=20, status="taslak")]
    bilgi = {"secilen": [h["id"] for h in secilen], "bekci_reddi": len(repo.list_posts(limit=20, status="reddedildi")),
             "tavan": any(r.status == "tavan" for r in raporlar), "okunan_sayfa": len(repo.list_pages())}
    return ozet, taslaklar, bilgi


# --- rapor --------------------------------------------------------------------------

def _oran(a: int, b: int) -> str:
    return f"{a}/{b}" if b else "—"


def yol_olcutleri(taslaklar, repo: Repo, haberler: dict[int, dict], hakem: list[HakemSonucu], yol: str) -> dict:
    alinti = Counter()
    for hid, t in taslaklar:
        alinti.update(alinti_olcutleri(t, repo, haberler[hid]))
    h = [s for s in hakem if s.yol == yol]
    denetlenen = [s for s in h if s.temiz is not None]
    return {
        "taslak": len(taslaklar),
        "alinti": dict(alinti),
        "hakem": {
            "denetlenen": len(denetlenen),
            "temiz": sum(1 for s in denetlenen if s.temiz),
            "destekleniyor": sum(s.destekleniyor for s in denetlenen),
            "kismen": sum(s.kismen for s in denetlenen),
            "desteklenmiyor": sum(s.desteklenmiyor for s in denetlenen),
            "desteksiz_ifade": sum(s.desteksiz_ifade for s in denetlenen),
        },
    }


def taslak_md(t: PostDraft) -> str:
    satir = [f"**{t.kanca}**", f"*{t.format}*", ""]
    satir += [f"{s.no}. **{s.baslik}** — {s.metin}" for s in t.slaytlar]
    satir += [f"- Sahne {n} ({s.sure_sn} sn) · ekranda: {s.ekranda} · ses: {s.seslendirme}"
              for n, s in enumerate(t.sahneler, 1)]
    if t.gorsel_metni:
        satir.append(f"Görsel metni: {t.gorsel_metni}")
    satir += ["", t.aciklama.replace("\n", "  \n"), "", " ".join(t.hashtagler), "", "Puan (1–5): ___"]
    return "\n".join(satir)


def rapor_md(sonuc: dict, kor: list[dict]) -> str:
    m, n = sonuc["yollar"]["merdiven"], sonuc["yollar"]["naif"]
    mo, no = sonuc["ozet"]["merdiven"], sonuc["ozet"]["naif"]
    md = sonuc["modeller"]

    def satir(ad, a, b):
        return f"| {ad} | {a} | {b} |"

    def tb(o, y):
        return f"{o['maliyet'] / y['taslak']:.4f} $" if y["taslak"] else "—"

    oranlar = []
    if mo["maliyet"] and no["maliyet"]:
        oranlar.append(f"toplam maliyet: naif / merdiven = **{no['maliyet'] / mo['maliyet']:.1f}×**")
    if m["taslak"] and n["taslak"] and mo["maliyet"]:
        oranlar.append(f"taslak başına maliyet: naif / merdiven = "
                       f"**{(no['maliyet'] / n['taslak']) / (mo['maliyet'] / m['taslak']):.1f}×**")
    if mo["sure_sn"]:
        oranlar.append(f"süre: naif / merdiven = **{no['sure_sn'] / mo['sure_sn']:.1f}×**")
    ma, na, mh, nh = m["alinti"], n["alinti"], m["hakem"], n["hakem"]
    secim_m, secim_n = set(sonuc["bilgi"]["merdiven"]["secilen"]), set(sonuc["bilgi"]["naif"]["secilen"])

    govde = [
        f"## {sonuc['etiket']}",
        "",
        f"**Tarih:** {sonuc['tarih']} · **Girdi:** {sonuc['girdi']['haber']} haber "
        f"({', '.join(f'{k} {v}' for k, v in sonuc['girdi']['kaynaklar'].items())}); iki yol aynı sayfa önbelleğini kullandı.",
        "",
        f"**Modeller:** merdiven — sınıflayıcı `{md['siniflayici']}`, araştırma + yazar `{md['yazar']}` "
        f"(effort {md['yazar_effort']}), bekçi `{md['bekci']}` · naif — `{md['naif']}` (effort {md['naif_effort']}) · "
        f"hakem — `{md['hakem']}` (effort {md['hakem_effort']}, kör: her taslak ayrı çağrıda, yolu söylenmeden).",
        "",
        "| Ölçüt | Merdiven | Naif |",
        "| --- | --- | --- |",
        satir("Model çağrısı", mo["cagri"], no["cagri"]),
        satir("Girdi / çıktı token", f"{mo['input_tokens']:,} / {mo['output_tokens']:,}",
              f"{no['input_tokens']:,} / {no['output_tokens']:,}"),
        satir("Maliyet", f"{mo['maliyet']:.4f} $", f"{no['maliyet']:.4f} $"),
        satir("Süre", f"{mo['sure_sn']:.0f} sn", f"{no['sure_sn']:.0f} sn"),
        satir("Geçerli taslak", m["taslak"], n["taslak"]),
        satir("Taslak başına maliyet", tb(mo, m), tb(no, n)),
        satir("Okunan sayfa", sonuc["bilgi"]["merdiven"]["okunan_sayfa"], sonuc["bilgi"]["naif"]["okunan_sayfa"]),
        satir("Kaynak gösterilen iddia (✅/🟡)", ma.get("kaynakli", 0), na.get("kaynakli", 0)),
        satir("…alıntısı okunan sayfada birebir bulunan (betik)",
              _oran(ma.get("alinti_bulunan", 0), ma.get("kaynakli", 0)), _oran(na.get("alinti_bulunan", 0), na.get("kaynakli", 0))),
        satir("Haber sitesinden “birincil” etiketi (betik)", ma.get("birincil_ihlali", 0), na.get("birincil_ihlali", 0)),
        satir("Hakem: desteklenmeyen iddia", mh["desteklenmiyor"], nh["desteklenmiyor"]),
        satir("Hakem: kısmen desteklenen iddia", mh["kismen"], nh["kismen"]),
        satir("Hakem: kaynakta olmayan gövde ifadesi", mh["desteksiz_ifade"], nh["desteksiz_ifade"]),
        satir("Hakem: temiz taslak", _oran(mh["temiz"], mh["denetlenen"]), _oran(nh["temiz"], nh["denetlenen"])),
        "",
        ("**Oranlar:** " + " · ".join(oranlar)) if oranlar else "",
        "",
        f"**Seçilen haberler:** merdiven {sorted(secim_m)} · naif {sorted(secim_n)} · ortak {sorted(secim_m & secim_n)}. "
        f"Merdivende bekçinin reddettiği taslak: {sonuc['bilgi']['merdiven']['bekci_reddi']}.",
        "",
        "**Ölçüm notları:** " + " ".join(sonuc["notlar"]),
        "",
        "**Sınırlar:** tek koşu ve tek haber kümesi (model çıktıları koşudan koşuya değişir; bu bir ilk ölçümdür) · "
        "hakem de Claude ailesinden · “temiz taslak” hakemin ölçütüdür, okunurluk ya da etkileşimi ölçmez.",
        "",
        "### Kör değerlendirme",
        "",
        f"Taslakların hangi yoldan geldiği yazılmadı. Her birine 1–5 puan ver; eşleştirme "
        f"`olc/veri/{sonuc['etiket']}/anahtar.json` dosyasında (git'e girmez).",
        "",
    ]
    for o in kor:
        govde += [f"#### Taslak {o['harf']}", "", taslak_md(o["taslak"]), ""]
    return "\n".join(govde).replace("\n\n\n", "\n\n")


def sonuc_md_yaz(yol: Path, etiket: str, bolum: str) -> None:
    bas, son = f"<!-- olcum:{etiket}:baslangic -->", f"<!-- olcum:{etiket}:bitis -->"
    metin = yol.read_text(encoding="utf-8") if yol.exists() else (
        "# Ölçüm sonuçları: naif yol ile merdiven\n\n"
        "Her bölüm bir ölçüm koşusudur. Yöntem `olc/` altındaki kodda; ham sayılar `olc/sonuclar/<etiket>.json`.\n")
    yeni = f"{bas}\n{bolum}\n{son}"
    if bas in metin and son in metin:
        metin = metin[:metin.index(bas)] + yeni + metin[metin.index(son) + len(son):]
    else:
        metin = metin.rstrip() + "\n\n" + yeni + "\n"
    yol.write_text(metin, encoding="utf-8")


# --- giriş --------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    _utf8_console()
    p = argparse.ArgumentParser(prog="python -m olc.karsilastir", description=__doc__.splitlines()[0])
    p.add_argument("--kuru", action="store_true")
    p.add_argument("--klasor", default=str(ROOT / "olc"), help="Çıktı klasörü (testler için)")
    p.add_argument("--etiket", help="Ölçüm adı (varsayılan: tarih + naif model)")
    p.add_argument("--snapshot", help="Var olan snapshot.json ile tekrar ölç")
    p.add_argument("--boyut", type=int, default=None, help="Snapshot haber sayısı (varsayılan 40)")
    args = p.parse_args(argv)

    settings = load_settings(dry=args.kuru)
    oa = OlcumAyarlari.yukle(settings)
    if args.boyut:
        oa = replace(oa, snapshot_boyut=args.boyut)
    if not args.kuru:
        eksik = [ad for ad, deger in (
            ("ANTHROPIC_API_KEY", os.environ.get("ANTHROPIC_API_KEY")), ("MODEL_NAME", settings.model_name),
            ("CLASSIFIER_MODEL", settings.classifier_model), ("CHECKER_MODEL", settings.checker_model),
        ) if not deger] + oa.eksikler()
        if eksik:
            p.error(f".env'de eksik: {', '.join(eksik)}")
    etiket = args.etiket or ("kuru-" if args.kuru else "") + f"{date.today().isoformat()}-" + \
        (oa.naif_model or "naif").replace("claude-", "")
    klasor = Path(args.klasor)
    veri = klasor / "veri" / etiket
    olcum = replace(settings, run_budget_usd=settings.daily_budget_usd)  # tavanlar: günlük ve aylık

    if args.kuru:
        sources, fetch_feed, fetch_page = fixtures.KURU_KAYNAKLAR, fixtures.fetch_feed, fixtures.fetch_page
        clients = {"siniflayici": DryClassifierClient(), "ajan": DryResearchClient(), "yazar": DryClient(),
                   "bekci": DryCheckerClient(), "naif": DryNaifClient(), "hakem": DryCheckerClient()}
    else:
        sources, fetch_feed, fetch_page = load_sources(settings.sources_file), http_get, http_get
        clients = {"siniflayici": AnthropicClient(settings.classifier_model, settings.classifier_effort),
                   "ajan": AnthropicClient(settings.model_name, settings.effort),
                   "yazar": AnthropicClient(settings.model_name, settings.effort),
                   "bekci": AnthropicClient(settings.checker_model, settings.checker_effort),
                   "naif": AnthropicClient(oa.naif_model, oa.naif_effort),
                   "hakem": AnthropicClient(oa.hakem_model, oa.hakem_effort)}
    sayfalar = OrtakSayfalar(veri / "sayfalar", fetch_page)

    print(f"Ölçüm: {etiket}")
    if args.snapshot:
        snapshot = snapshot_yukle(Path(args.snapshot))
        print(f"0) Snapshot yüklendi: {len(snapshot)} haber")
    else:
        print("0) Snapshot (RSS, 0 token)")
        snapshot = snapshot_al(sources=sources, fetch_feed=fetch_feed, settings=settings, boyut=oa.snapshot_boyut,
                               log=lambda s: print(s))
        print(f"   {len(snapshot)} haber donduruldu")
    snapshot_kaydet(snapshot, veri / "snapshot.json")
    if len(snapshot) < 3:
        print("Ölçüm için yeterli haber yok.", file=sys.stderr)
        return 1
    haberler = {h["id"]: h for h in snapshot}

    hub = Repo(settings.db_path)
    repo_m, repo_n, repo_h = taze_repo(veri / "merdiven.db"), taze_repo(veri / "naif.db"), taze_repo(veri / "hakem.db")
    notlar = ["Ölçüm aşamalarında koşu tavanı günlük tavana eşitlendi; günlük ve aylık tavan aynen geçerli."]
    try:
        print("1) Merdiven")
        mo, m_taslak, m_bilgi = merdiven_kos(snapshot=snapshot, repo=repo_m, settings=olcum, clients=clients,
                                             guard=new_guard(olcum, hub), sayfalar=sayfalar, dry=args.kuru, log=print)
        hub_ozet_kaydet(hub, agent="olcum-merdiven", model=settings.model_name, ozet=mo, dry=args.kuru,
                        params={"etiket": etiket}, status="tavan" if m_bilgi["tavan"] else "tamam")
        print(f"   → {len(m_taslak)} taslak · {mo.cagri} çağrı · {mo.maliyet:.4f} $ · {mo.sure_sn:.0f} sn")

        print("2) Naif yol")
        t0 = perf_counter()
        n_rep, n_sonuc = naif_kos(snapshot=snapshot, repo=repo_n, oa=oa, client=clients["naif"],
                                  guard=new_guard(olcum, hub), fetch_page=sayfalar,
                                  page_max_chars=settings.page_max_chars, dry=args.kuru, log=print)
        no = YolOzeti(sure_sn=perf_counter() - t0)
        no.ekle(n_rep, args.kuru)
        hub_ozet_kaydet(hub, agent="olcum-naif", model=oa.naif_model, ozet=no, dry=args.kuru,
                        params={"etiket": etiket}, status=n_rep.status, error=n_sonuc.neden)
        n_taslak = [(t.haber_id, t.taslak) for t in n_sonuc.deger.taslaklar] if n_sonuc.deger else []
        n_bilgi = {"secilen": [hid for hid, _ in n_taslak], "durum": n_sonuc.durum, "adim": n_sonuc.adim,
                   "okunan_sayfa": len(repo_n.list_pages())}
        if n_sonuc.durum != "tamam":
            notlar.append(f"Naif yol '{n_sonuc.durum}' ile bitti: {n_sonuc.neden}.")
        print(f"   → {len(n_taslak)} taslak · {no.cagri} çağrı · {no.maliyet:.4f} $ · {no.sure_sn:.0f} sn · {n_sonuc.adim} adım")

        print("3) Hakem (kör)")
        kor = kor_sira([{"yol": "merdiven", "haber": haberler[hid], "taslak": t} for hid, t in m_taslak]
                       + [{"yol": "naif", "haber": haberler[hid], "taslak": t} for hid, t in n_taslak], etiket)
        h_rep, h_sonuc = hakem_kos(ogeler=kor, repolar=[repo_m, repo_n], settings=settings, oa=oa,
                                   client=clients["hakem"], guard=new_guard(olcum, hub), repo=repo_h,
                                   sayfalar=sayfalar, dry=args.kuru, log=print)
        ho = YolOzeti()
        ho.ekle(h_rep, args.kuru)
        hub_ozet_kaydet(hub, agent="olcum-hakem", model=oa.hakem_model, ozet=ho, dry=args.kuru,
                        params={"etiket": etiket}, status=h_rep.status, error=h_rep.stop_reason)
        if h_rep.status == "tavan":
            notlar.append(f"Hakem tavana takıldı; {sum(1 for s in h_sonuc if s.temiz is not None)}/{len(kor)} taslak denetlendi.")
        print(f"   → {len(h_sonuc)} taslak · {ho.maliyet:.4f} $")

        sonuc = {
            "etiket": etiket, "tarih": date.today().isoformat(), "kuru": args.kuru,
            "girdi": {"haber": len(snapshot), "kaynaklar": dict(Counter(h["source"] for h in snapshot).most_common())},
            "modeller": {"siniflayici": settings.classifier_model, "yazar": settings.model_name,
                         "yazar_effort": settings.effort, "bekci": settings.checker_model, "naif": oa.naif_model,
                         "naif_effort": oa.naif_effort or "varsayılan", "hakem": oa.hakem_model,
                         "hakem_effort": oa.hakem_effort},
            "ozet": {"merdiven": asdict(mo), "naif": asdict(no), "hakem": asdict(ho)},
            "yollar": {"merdiven": yol_olcutleri(m_taslak, repo_m, haberler, h_sonuc, "merdiven"),
                       "naif": yol_olcutleri(n_taslak, repo_n, haberler, h_sonuc, "naif")},
            "bilgi": {"merdiven": m_bilgi, "naif": n_bilgi},
            "notlar": notlar,
        }
        (klasor / "sonuclar").mkdir(parents=True, exist_ok=True)
        (klasor / "sonuclar" / f"{etiket}.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1),
                                                             encoding="utf-8")
        (veri / "anahtar.json").write_text(json.dumps(
            [{"harf": s.harf, "yol": s.yol, "haber_id": s.haber_id, "kanca": s.kanca, "temiz": s.temiz,
              "ozet": s.ozet, "bulgular": s.bulgular} for s in h_sonuc], ensure_ascii=False, indent=1), encoding="utf-8")
        sonuc_md_yaz(klasor / "SONUC.md", etiket, rapor_md(sonuc, kor))
    finally:
        for r in (hub, repo_m, repo_n, repo_h):
            r.close()

    toplam = mo.maliyet + no.maliyet + ho.maliyet
    print(f"\nÖlçüm bitti · toplam {'tahmini ' if args.kuru else ''}{toplam:.4f} $ · "
          f"rapor: {klasor / 'SONUC.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
