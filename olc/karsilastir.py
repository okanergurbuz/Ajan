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
    secilen = select_top(repo=repo, n=settings.select_top_n, min_score=settings.min_score, max_age_days=36_500,
                         max_per_source=settings.max_per_source)
    if secilen and s.run.status != "tavan":
        a_rep, degerli = research_news(settings=settings, client=clients["ajan"], repo=repo, guard=guard,
                                       haberler=secilen, fetch_page=sayfalar, dry=dry, log=log)
        raporlar.append(a_rep)
        if degerli:
            raporlar += list(write_from_research(settings=settings, client=clients["yazar"], repo=repo, guard=guard,
                                                 items=degerli, dry=dry, checker_client=clients["bekci"],
                                                 final_checker_client=clients.get("son_kontrol"), log=log))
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


def kolon(ad: str, sonuc: dict, yol: str) -> dict:
    """Rapor sütunu: bir ölçüm sonucundaki bir yolun sayıları."""
    return {"ad": ad, "yol": yol, "ozet": sonuc["ozet"][yol], "olcut": sonuc["yollar"][yol], "bilgi": sonuc["bilgi"][yol]}


def _tb(k: dict) -> float | None:
    return k["ozet"]["maliyet"] / k["olcut"]["taslak"] if k["olcut"]["taslak"] else None


def oranlar_md(kolonlar: list[dict]) -> list[str]:
    """Naif sütunu ile her merdiven sütununu; birden fazla merdiven varsa yeniyi eskiyle karşılaştırır."""
    out = []
    naif = next((k for k in kolonlar if k["yol"] == "naif"), None)
    merdivenler = [k for k in kolonlar if k["yol"] == "merdiven"]
    for m in merdivenler if naif else []:
        if m["ozet"]["maliyet"] and naif["ozet"]["maliyet"]:
            parca = f"naif / {m['ad']}: toplam maliyet **{naif['ozet']['maliyet'] / m['ozet']['maliyet']:.1f}×**"
            if _tb(m) and _tb(naif):
                parca += f", taslak başına **{_tb(naif) / _tb(m):.1f}×**"
            if m["ozet"]["sure_sn"]:
                parca += f", süre **{naif['ozet']['sure_sn'] / m['ozet']['sure_sn']:.1f}×**"
            out.append(parca)
    if len(merdivenler) == 2 and merdivenler[0]["ozet"]["maliyet"]:
        eski, yeni = merdivenler
        parca = f"{yeni['ad']} / {eski['ad']}: toplam maliyet **{yeni['ozet']['maliyet'] / eski['ozet']['maliyet']:.1f}×**"
        if _tb(eski) and _tb(yeni):
            parca += f", taslak başına **{_tb(yeni) / _tb(eski):.1f}×**"
        out.append(parca)
    return out


def tablo_md(kolonlar: list[dict]) -> list[str]:
    def s(ad, f):
        return "| " + ad + " | " + " | ".join(str(f(k)) for k in kolonlar) + " |"

    a = lambda k: k["olcut"]["alinti"]  # noqa: E731
    h = lambda k: k["olcut"]["hakem"]  # noqa: E731
    return [
        "| Ölçüt | " + " | ".join(k["ad"] for k in kolonlar) + " |",
        "| --- |" + " --- |" * len(kolonlar),
        s("Model çağrısı", lambda k: k["ozet"]["cagri"]),
        s("Girdi / çıktı token", lambda k: f"{k['ozet']['input_tokens']:,} / {k['ozet']['output_tokens']:,}"),
        s("Maliyet", lambda k: f"{k['ozet']['maliyet']:.4f} $"),
        s("Süre", lambda k: f"{k['ozet']['sure_sn']:.0f} sn"),
        s("Geçerli taslak", lambda k: k["olcut"]["taslak"]),
        s("Taslak başına maliyet", lambda k: f"{_tb(k):.4f} $" if _tb(k) else "—"),
        s("Okunan sayfa", lambda k: k["bilgi"]["okunan_sayfa"]),
        s("Kaynak gösterilen iddia (✅/🟡)", lambda k: a(k).get("kaynakli", 0)),
        s("…alıntısı okunan sayfada birebir bulunan (betik)",
          lambda k: _oran(a(k).get("alinti_bulunan", 0), a(k).get("kaynakli", 0))),
        s("Haber sitesinden “birincil” etiketi (betik)", lambda k: a(k).get("birincil_ihlali", 0)),
        s("Hakem: desteklenmeyen iddia", lambda k: h(k)["desteklenmiyor"]),
        s("Hakem: kısmen desteklenen iddia", lambda k: h(k)["kismen"]),
        s("Hakem: kaynakta olmayan gövde ifadesi", lambda k: h(k)["desteksiz_ifade"]),
        s("Hakem: temiz taslak", lambda k: _oran(h(k)["temiz"], h(k)["denetlenen"])),
    ]


def rapor_md(sonuc: dict, kolonlar: list[dict], kor: list[dict] | None, acik_taslaklar: list | None = None) -> str:
    md = sonuc["modeller"]
    oranlar = oranlar_md(kolonlar)
    secimler = " · ".join(f"{k['ad']} {sorted(k['bilgi']['secilen'])}" for k in kolonlar)
    bekci = " · ".join(f"{k['ad']} {k['bilgi']['bekci_reddi']}" for k in kolonlar if k["yol"] == "merdiven")
    govde = [
        f"## {sonuc['etiket']}",
        "",
        f"**Tarih:** {sonuc['tarih']} · **Girdi:** {sonuc['girdi']['haber']} haber "
        f"({', '.join(f'{k} {v}' for k, v in sonuc['girdi']['kaynaklar'].items())}); yollar aynı sayfa önbelleğini kullandı.",
        "",
        f"**Modeller:** merdiven — sınıflayıcı `{md['siniflayici']}`, araştırma + yazar `{md['yazar']}` "
        f"(effort {md['yazar_effort']}), bekçi `{md['bekci']}`"
        + (f", son kontrol `{md['son_kontrol']}`" if md.get("son_kontrol") else "")
        + f" · naif — `{md['naif']}` (effort {md['naif_effort']}) · "
        f"hakem — `{md['hakem']}` (effort {md['hakem_effort']}, kör: her taslak ayrı çağrıda, yolu söylenmeden).",
        "",
        *tablo_md(kolonlar),
        "",
        ("**Oranlar:** " + " · ".join(oranlar)) if oranlar else "",
        "",
        f"**Seçilen haberler:** {secimler}. Bekçinin reddettiği taslak: {bekci}.",
        "",
        "**Ölçüm notları:** " + " ".join(sonuc["notlar"]),
        "",
        "**Sınırlar:** az sayıda koşu ve tek haber kümesi (model çıktıları koşudan koşuya değişir) · "
        "hakem de Claude ailesinden · “temiz taslak” hakemin ölçütüdür, okunurluk ya da etkileşimi ölçmez.",
        "",
    ]
    if kor:
        govde += ["### Kör değerlendirme", "",
                  f"Taslakların hangi yoldan ya da koşudan geldiği yazılmadı. Her birine 1–5 puan ver "
                  f"(\"kendi hesabımda en fazla küçük düzeltmeyle paylaşır mıydım?\"); eşleştirme "
                  f"`olc/veri/{sonuc['etiket']}/anahtar.json` dosyasında (git'e girmez).", ""]
        for o in kor:
            govde += [f"#### Taslak {o['harf']}", "", taslak_md(o["taslak"]), ""]
    if acik_taslaklar:
        govde += ["### Bu koşunun taslakları", ""]
        for hid, t in acik_taslaklar:
            govde += [f"#### Haber #{hid}", "", taslak_md(t), ""]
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
    p.add_argument("--sadece-merdiven", action="store_true",
                   help="Naif yolu yeniden koşturma; merdiveni aynı snapshot'la ölç, --onceki ölçümle karşılaştır")
    p.add_argument("--onceki", help="Karşılaştırılacak önceki ölçümün etiketi (--sadece-merdiven ile)")
    p.add_argument("--degisiklik", default="", help="Bu koşuda neyin değiştiği (rapora not olarak girer)")
    args = p.parse_args(argv)
    if args.sadece_merdiven and not (args.snapshot and args.onceki):
        p.error("--sadece-merdiven için --snapshot ve --onceki gerekli (aynı girdiyle karşılaştırma)")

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
    onceki = naif_kaynak = naif_etiket = None
    if args.onceki:
        onceki_yol = klasor / "sonuclar" / f"{args.onceki}.json"
        if not onceki_yol.exists():
            p.error(f"önceki ölçüm bulunamadı: {onceki_yol}")
        onceki = json.loads(onceki_yol.read_text(encoding="utf-8"))
        # Naif sütunu: zincirde (onceki → onun öncekisi …) naif yolun gerçekten koştuğu ilk ölçüm.
        naif_etiket, naif_kaynak = args.onceki, onceki
        while naif_kaynak is not None and "naif" not in naif_kaynak["yollar"]:
            naif_etiket = naif_kaynak.get("karsilastirma", {}).get("onceki")
            y = klasor / "sonuclar" / f"{naif_etiket}.json"
            naif_kaynak = json.loads(y.read_text(encoding="utf-8")) if naif_etiket and y.exists() else None
        if args.sadece_merdiven and naif_kaynak is None:
            p.error("önceki ölçüm zincirinde naif yol sonucu bulunamadı")

    if args.kuru:
        sources, fetch_feed, fetch_page = fixtures.KURU_KAYNAKLAR, fixtures.fetch_feed, fixtures.fetch_page
        clients = {"siniflayici": DryClassifierClient(), "ajan": DryResearchClient(), "yazar": DryClient(),
                   "bekci": DryCheckerClient(), "son_kontrol": DryCheckerClient(), "naif": DryNaifClient(),
                   "hakem": DryCheckerClient()}
    else:
        sources, fetch_feed, fetch_page = load_sources(settings.sources_file), http_get, http_get
        clients = {"siniflayici": AnthropicClient(settings.classifier_model, settings.classifier_effort),
                   "ajan": AnthropicClient(settings.model_name, settings.effort),
                   "yazar": AnthropicClient(settings.model_name, settings.effort),
                   "bekci": AnthropicClient(settings.checker_model, settings.checker_effort),
                   "son_kontrol": (AnthropicClient(settings.final_checker_model, settings.final_checker_effort)
                                   if settings.final_checker_model else None),
                   "naif": AnthropicClient(oa.naif_model, oa.naif_effort),
                   "hakem": AnthropicClient(oa.hakem_model, oa.hakem_effort)}
    # Snapshot yeniden kullanılıyorsa sayfa önbelleği de onunki: aynı girdi = aynı haberler + aynı sayfa baytları.
    sayfalar = OrtakSayfalar((Path(args.snapshot).parent if args.snapshot else veri) / "sayfalar", fetch_page)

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
    if settings.final_checker_model and settings.final_checker_model == oa.hakem_model:
        notlar.append(f"Merdivenin son kontrolü ve hakem aynı model (`{oa.hakem_model}`): hakem merdiven için "
                      "bağımsız değil; doğruluğun asıl ölçüsü kör insan değerlendirmesi.")
    try:
        print("1) Merdiven")
        mo, m_taslak, m_bilgi = merdiven_kos(snapshot=snapshot, repo=repo_m, settings=olcum, clients=clients,
                                             guard=new_guard(olcum, hub), sayfalar=sayfalar, dry=args.kuru, log=print)
        hub_ozet_kaydet(hub, agent="olcum-merdiven", model=settings.model_name, ozet=mo, dry=args.kuru,
                        params={"etiket": etiket}, status="tavan" if m_bilgi["tavan"] else "tamam")
        print(f"   → {len(m_taslak)} taslak · {mo.cagri} çağrı · {mo.maliyet:.4f} $ · {mo.sure_sn:.0f} sn")

        no, n_taslak, n_bilgi = YolOzeti(), [], None
        if args.sadece_merdiven:
            print(f"2) Naif yol — yeniden koşturulmadı ({naif_etiket} sonucu kullanılacak)")
            notlar += [f"Naif yol yeniden koşturulmadı; naif sütunu `{naif_etiket}`, önceki merdiven sütunu "
                       f"`{args.onceki}` ölçümünden (aynı snapshot ve sayfa önbelleği). Önceki taslaklar yeniden "
                       "hakeme sorulmadı; hakem kararları farklı koşulardan. Naif sütunu o günkü prompt'larla "
                       "üretildi; sonraki prompt değişikliklerini görmedi.",
                       f"Bu koşudaki ayarlar: kaynak başına en fazla {settings.max_per_source} haber."
                       + (f" Değişiklik: {args.degisiklik}." if args.degisiklik else "")]
        else:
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

        print("3) Hakem" + ("" if args.sadece_merdiven else " (kör)"))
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
                         "yazar_effort": settings.effort, "bekci": settings.checker_model,
                         "son_kontrol": settings.final_checker_model, "naif": oa.naif_model,
                         "naif_effort": oa.naif_effort or "varsayılan", "hakem": oa.hakem_model,
                         "hakem_effort": oa.hakem_effort},
            "ayarlar": {"max_per_source": settings.max_per_source, "min_score": settings.min_score,
                        "select_top_n": settings.select_top_n, "max_audit_rounds": settings.max_audit_rounds,
                        "research_max_pages": settings.research_max_pages, "write_top_n": settings.write_top_n},
            "ozet": {"merdiven": asdict(mo), "hakem": asdict(ho)},
            "yollar": {"merdiven": yol_olcutleri(m_taslak, repo_m, haberler, h_sonuc, "merdiven")},
            "bilgi": {"merdiven": m_bilgi},
            "notlar": notlar,
        }
        kor_insan, insan_anahtar = None, []
        if args.sadece_merdiven:
            sonuc["karsilastirma"] = {"onceki": args.onceki, "naif": naif_etiket, "degisiklik": args.degisiklik}
            kolonlar = [kolon(f"Merdiven · {args.onceki}", onceki, "merdiven"),
                        kolon(f"Merdiven · {etiket}", sonuc, "merdiven"),
                        kolon(f"Naif · {naif_etiket}", naif_kaynak, "naif")]
            sonuc["modeller"]["naif"] = naif_kaynak["modeller"]["naif"]
            sonuc["modeller"]["naif_effort"] = naif_kaynak["modeller"]["naif_effort"]
            # Kör insan karşılaştırması: önceki merdiven koşusunun taslakları + bu koşununkiler, karışık.
            onceki_db = klasor / "veri" / args.onceki / "merdiven.db"
            if onceki_db.exists():
                r_once = Repo(onceki_db)
                onceki_taslak = [(r_once.news_for_post(p["id"])["id"], PostDraft.model_validate_json(p["payload_json"]))
                                 for p in r_once.list_posts(limit=20, status="taslak")]
                r_once.close()
                kor_insan = kor_sira([{"yol": args.onceki, "haber": haberler[hid], "taslak": t} for hid, t in onceki_taslak]
                                     + [{"yol": etiket, "haber": haberler[hid], "taslak": t} for hid, t in m_taslak],
                                     etiket + "-insan")
                insan_anahtar = [{"harf": o["harf"], "kosu": o["yol"], "haber_id": o["haber"]["id"],
                                  "kanca": o["taslak"].kanca} for o in kor_insan]
        else:
            sonuc["ozet"]["naif"] = asdict(no)
            sonuc["yollar"]["naif"] = yol_olcutleri(n_taslak, repo_n, haberler, h_sonuc, "naif")
            sonuc["bilgi"]["naif"] = n_bilgi
            kolonlar = [kolon("Merdiven", sonuc, "merdiven"), kolon("Naif", sonuc, "naif")]
        (klasor / "sonuclar").mkdir(parents=True, exist_ok=True)
        (klasor / "sonuclar" / f"{etiket}.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1),
                                                             encoding="utf-8")
        hakem_anahtar = [{"harf": s.harf, "yol": s.yol, "haber_id": s.haber_id, "kanca": s.kanca, "temiz": s.temiz,
                          "ozet": s.ozet, "bulgular": s.bulgular} for s in h_sonuc]
        (veri / "anahtar.json").write_text(json.dumps(
            {"hakem": hakem_anahtar, "insan": insan_anahtar} if args.sadece_merdiven else hakem_anahtar,
            ensure_ascii=False, indent=1), encoding="utf-8")
        if args.sadece_merdiven:
            bolum = rapor_md(sonuc, kolonlar, kor=kor_insan, acik_taslaklar=None if kor_insan else m_taslak)
        else:
            bolum = rapor_md(sonuc, kolonlar, kor=kor)
        sonuc_md_yaz(klasor / "SONUC.md", etiket, bolum)
    finally:
        for r in (hub, repo_m, repo_n, repo_h):
            r.close()

    toplam = mo.maliyet + no.maliyet + ho.maliyet
    print(f"\nÖlçüm bitti · toplam {'tahmini ' if args.kuru else ''}{toplam:.4f} $ · "
          f"rapor: {klasor / 'SONUC.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
