"""Pipeline: haber topla → sınıfla → seç → araştır → yaz → alıntı denetle → bekçi → son kontrol.

Kullanım:
    python -m app.pipeline --kuru            # ağ ve model yok: örnek beslemeler ve sahte yanıtlar
    python -m app.pipeline                   # gerçek mod (.env gerekli)
    python -m app.pipeline --sadece-topla    # yalnız RSS toplama (0 token)
    python -m app.pipeline --secim 1         # araştırmaya en fazla 1 haber gönder

Hiçbir şey paylaşılmaz: çıktı her zaman 'taslak' durumunda veritabanına yazılır.
Bütün aşamalar tek bir bütçe bekçisini paylaşır: koşu tavanı pipeline'ın tamamı içindir.
"""
from __future__ import annotations

import argparse
import os
import sys
from typing import Callable

from app import fixtures
from app.agents.researcher import research_news
from app.classify import classify_news, select_top
from app.config import Settings, load_settings
from app.db.repo import Repo
from app.dry import DryCheckerClient, DryClassifierClient, DryClient, DryResearchClient
from app.generate import _utf8_console, write_from_research
from app.llm import AnthropicClient
from app.runlog import new_guard
from app.tools.rss import collect, http_get, load_sources


def run_pipeline(*, settings: Settings, repo: Repo, sources, fetch_feed: Callable[[str], bytes],
                 fetch_page: Callable[[str], bytes], classifier_client, agent_client, writer_client,
                 checker_client, dry: bool, secim: int, sadece_topla: bool = False,
                 final_checker_client=None, log: Callable[[str], None] = print) -> dict:
    guard = new_guard(settings, repo)
    ozet: dict = {}

    log("1) Haber toplama (betik, 0 token)")
    t = collect(repo=repo, sources=sources, fetch=fetch_feed, max_age_days=settings.news_max_age_days,
                dedupe_days=settings.dedupe_days, similarity=settings.title_similarity, log=log)
    log(f"   {t.kaynak} kaynak · {t.okunan} öğe · {t.yeni} yeni · {t.ayni_adres} aynı adres · "
        f"{t.benzer_baslik} benzer başlık · {t.eski_ya_da_tarihsiz} eski/tarihsiz"
        + (f" · okunamayan: {', '.join(t.hatali_kaynaklar)}" if t.hatali_kaynaklar else ""))
    ozet["toplama"] = t
    if sadece_topla:
        return ozet

    log("2) Sınıflama (ucuz model)")
    s = classify_news(settings=settings, client=classifier_client, repo=repo, guard=guard, dry=dry, log=log)
    log(f"   {s.siniflanan} aday · {s.elenen} elendi · {s.run.llm_calls} çağrı")
    ozet["siniflama"] = s
    if s.run.status == "tavan":
        return ozet

    log("3) Seçim (betik)")
    secilen = select_top(repo=repo, n=secim, min_score=settings.min_score, max_per_source=settings.max_per_source,
                         max_age_days=settings.news_max_age_days)
    for h in secilen:
        log(f"   • #{h['id']} {h['score']:.2f} · {h['source']} · {h['title'][:80]}")
    if not secilen:
        log("   Eşiği geçen haber yok.")
        return ozet

    log("4) Araştırma (ajan)")
    a_rep, degerli = research_news(settings=settings, client=agent_client, repo=repo, guard=guard,
                                   haberler=secilen, fetch_page=fetch_page, dry=dry, log=log)
    ozet["arastirma"] = a_rep
    if not degerli:
        log("   Yazmaya değer haber çıkmadı.")
        return ozet

    log("5) Yazım + alıntı denetimi + bekçi + son kontrol")
    ozet["yazim"], ozet["bekci"] = write_from_research(
        settings=settings, client=writer_client, repo=repo, guard=guard, items=degerli, dry=dry,
        checker_client=checker_client, final_checker_client=final_checker_client, log=log)
    return ozet


def main(argv: list[str] | None = None) -> int:
    _utf8_console()
    p = argparse.ArgumentParser(prog="python -m app.pipeline", description=__doc__.splitlines()[0])
    p.add_argument("--kuru", action="store_true", help="Ağ ve model yok; data/kuru.db")
    p.add_argument("--secim", type=int, default=None, help="Araştırmaya gidecek en fazla haber")
    p.add_argument("--sadece-topla", action="store_true", help="Yalnız RSS toplama (0 token)")
    args = p.parse_args(argv)

    settings = load_settings(dry=args.kuru)
    secim = args.secim if args.secim is not None else settings.select_top_n
    if not 1 <= secim <= settings.select_top_n:
        p.error(f"--secim 1 ile {settings.select_top_n} arasında olmalı")

    if args.kuru:
        sources, fetch_feed, fetch_page = fixtures.KURU_KAYNAKLAR, fixtures.fetch_feed, fixtures.fetch_page
        classifier, agent, writer = DryClassifierClient(), DryResearchClient(), DryClient()
        checker = final = DryCheckerClient()
    else:
        sources, fetch_feed, fetch_page = load_sources(settings.sources_file), http_get, http_get
        if not args.sadece_topla:
            eksik = [ad for ad, deger in (
                ("ANTHROPIC_API_KEY", os.environ.get("ANTHROPIC_API_KEY")),
                ("MODEL_NAME", settings.model_name),
                ("PRICE_INPUT_PER_MTOK", settings.price_input_per_mtok),
                ("PRICE_OUTPUT_PER_MTOK", settings.price_output_per_mtok),
                ("CLASSIFIER_MODEL", settings.classifier_model),
                ("CLASSIFIER_PRICE_INPUT_PER_MTOK", settings.classifier_price_input_per_mtok),
                ("CLASSIFIER_PRICE_OUTPUT_PER_MTOK", settings.classifier_price_output_per_mtok),
                ("CHECKER_MODEL", settings.checker_model),
                ("CHECKER_PRICE_INPUT_PER_MTOK", settings.checker_price_input_per_mtok),
                ("CHECKER_PRICE_OUTPUT_PER_MTOK", settings.checker_price_output_per_mtok),
                ("FINAL_CHECKER_MODEL", settings.final_checker_model),
                ("FINAL_CHECKER_PRICE_INPUT_PER_MTOK", settings.final_checker_price_input_per_mtok),
                ("FINAL_CHECKER_PRICE_OUTPUT_PER_MTOK", settings.final_checker_price_output_per_mtok),
            ) if deger in (None, "")]
            if eksik:
                p.error(f".env'de eksik: {', '.join(eksik)} (ya da --kuru ile çalıştır)")
        classifier = agent = writer = checker = final = None
        if not args.sadece_topla:
            classifier = AnthropicClient(settings.classifier_model, settings.classifier_effort)
            agent = writer = AnthropicClient(settings.model_name, settings.effort)
            checker = AnthropicClient(settings.checker_model, settings.checker_effort)
            final = AnthropicClient(settings.final_checker_model, settings.final_checker_effort)

    repo = Repo(settings.db_path)
    try:
        ozet = run_pipeline(settings=settings, repo=repo, sources=sources, fetch_feed=fetch_feed,
                            fetch_page=fetch_page, classifier_client=classifier, agent_client=agent,
                            writer_client=writer, checker_client=checker, final_checker_client=final,
                            dry=args.kuru, secim=secim, sadece_topla=args.sadece_topla)
    except Exception as e:
        print(f"Pipeline hata ile bitti: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    finally:
        repo.close()

    raporlar = [ozet[k].run if k == "siniflama" else ozet[k]
                for k in ("siniflama", "arastirma", "yazim", "bekci") if k in ozet]
    toplam = sum(r.est_cost_usd if args.kuru else r.cost_usd for r in raporlar)
    cagri = sum(r.llm_calls for r in raporlar)
    taslak = ozet["yazim"].produced if "yazim" in ozet else 0
    tavan = any(r.status == "tavan" for r in raporlar)
    print(f"\nPipeline bitti: {taslak} taslak · {cagri} model çağrısı · "
          f"{'tahmini ' if args.kuru else ''}{toplam:.4f} $" + (" · ⛔ tavana takıldı" if tavan else ""))
    if taslak:
        print(f"Taslakları görmek için: python -m app.show{' --kuru' if args.kuru else ''}")
    return 3 if tavan else 0


if __name__ == "__main__":
    sys.exit(main())
