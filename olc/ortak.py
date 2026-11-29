"""Ölçüm için ortak parçalar: ayarlar, dondurulmuş haber kümesi (snapshot), paylaşılan sayfa önbelleği,
hub.db'ye harcama özeti.

Adil karşılaştırma için iki yol AYNI haberleri alır ve AYNI sayfa baytlarını görür (önbellek).
Snapshot ve sayfalar olc/veri/ altında kalır, git'e girmez (kaynak metinler telifli).
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from app.config import Settings
from app.db.repo import Repo
from app.runlog import RunReport
from app.tools.rss import collect


def _env_float(ad: str) -> float | None:
    v = os.environ.get(ad, "").strip()
    return float(v.replace(",", ".")) if v else None


@dataclass(frozen=True)
class OlcumAyarlari:
    naif_model: str | None
    naif_fiyat: tuple[float | None, float | None]
    naif_effort: str | None          # None: modelin varsayılanı ("naif" kullanım)
    hakem_model: str | None
    hakem_fiyat: tuple[float | None, float | None]
    hakem_effort: str = "medium"
    naif_max_steps: int = 12
    naif_max_tokens: int = 16_000
    hakem_max_tokens: int = 8_000
    snapshot_boyut: int = 40

    def naif_cost(self, i: int | float, o: int | float) -> float:
        return Settings._cost(*self.naif_fiyat, i, o)

    def hakem_cost(self, i: int | float, o: int | float) -> float:
        return Settings._cost(*self.hakem_fiyat, i, o)

    @staticmethod
    def yukle(settings: Settings) -> "OlcumAyarlari":
        """Ortam değişkenleri load_settings() ile .env'den zaten yüklenmiş olmalı."""
        naif = os.environ.get("NAIVE_MODEL", "").strip() or settings.model_name
        ayni = naif == settings.model_name
        return OlcumAyarlari(
            naif_model=naif,
            naif_fiyat=(_env_float("NAIVE_PRICE_INPUT_PER_MTOK") or (settings.price_input_per_mtok if ayni else None),
                        _env_float("NAIVE_PRICE_OUTPUT_PER_MTOK") or (settings.price_output_per_mtok if ayni else None)),
            naif_effort=os.environ.get("NAIVE_EFFORT", "").strip() or None,
            hakem_model=os.environ.get("JUDGE_MODEL", "").strip() or None,
            hakem_fiyat=(_env_float("JUDGE_PRICE_INPUT_PER_MTOK"), _env_float("JUDGE_PRICE_OUTPUT_PER_MTOK")),
        )

    def eksikler(self) -> list[str]:
        e = []
        if not self.naif_model or None in self.naif_fiyat:
            e.append("NAIVE_MODEL/NAIVE_PRICE_* (ya da MODEL_NAME ve fiyatı)")
        if not self.hakem_model or None in self.hakem_fiyat:
            e.append("JUDGE_MODEL/JUDGE_PRICE_*")
        return e


class OrtakSayfalar:
    """fetch_page yerine geçer: her adres bir kez indirilir, iki yol da aynı baytları görür."""

    def __init__(self, klasor: Path, fetch: Callable[[str], bytes]):
        self.klasor = klasor
        self.klasor.mkdir(parents=True, exist_ok=True)
        self.fetch = fetch
        self.indirilen = 0

    def __call__(self, url: str) -> bytes:
        p = self.klasor / (hashlib.sha1(url.encode()).hexdigest() + ".html")
        if p.exists():
            return p.read_bytes()
        raw = self.fetch(url)
        p.write_bytes(raw)
        self.indirilen += 1
        return raw


HABER_ALANLARI = ("url", "source", "source_type", "lang", "title", "summary", "published_at")


def snapshot_al(*, sources, fetch_feed: Callable[[str], bytes], settings: Settings, boyut: int,
                log: Callable[[str], None] = print) -> list[dict]:
    """RSS'ten taze toplar (hub.db'den bağımsız), en yeni `boyut` haberi 1'den numaralar."""
    r = Repo(":memory:")
    collect(repo=r, sources=sources, fetch=fetch_feed, max_age_days=settings.news_max_age_days,
            dedupe_days=settings.dedupe_days, similarity=settings.title_similarity, log=log)
    rows = r.news_by_status("yeni", limit=boyut)
    r.close()
    return [{"id": n, **{k: row[k] for k in HABER_ALANLARI}} for n, row in enumerate(rows, 1)]


def snapshot_kaydet(snapshot: list[dict], yol: Path) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")


def snapshot_yukle(yol: Path) -> list[dict]:
    return json.loads(yol.read_text(encoding="utf-8"))


def taze_repo(yol: Path) -> Repo:
    if yol.exists():
        yol.unlink()
    return Repo(yol)


def haberleri_yukle(repo: Repo, snapshot: list[dict]) -> None:
    """Snapshot'ı boş bir veritabanına 'yeni' olarak yükler; id'ler snapshot ile aynı olur."""
    for h in snapshot:
        nid = repo.add_news(**{k: h[k] for k in ("url", "source", "source_type", "lang", "title", "summary")},
                            published_at=h["published_at"])
        assert nid == h["id"], "snapshot id'leri veritabanı id'leriyle eşleşmeli"


@dataclass
class YolOzeti:
    """Bir yolun (merdiven / naif / hakem) toplam harcaması."""
    cagri: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    maliyet: float = 0.0
    sure_sn: float = 0.0

    def ekle(self, rep: RunReport, dry: bool) -> None:
        self.cagri += rep.llm_calls
        self.input_tokens += rep.input_tokens
        self.output_tokens += rep.output_tokens
        self.maliyet += rep.est_cost_usd if dry else rep.cost_usd


def hub_ozet_kaydet(hub: Repo, *, agent: str, model: str | None, ozet: YolOzeti, dry: bool, params: dict,
                    status: str = "tamam", error: str | None = None) -> int:
    """Ölçümün harcamasını hub.db'ye tek satır olarak işler; günlük/aylık tavan bunu görür."""
    run_id = hub.start_run(mode="kuru" if dry else "gercek", agent=agent, model=model, params=params, requested=0)
    hub.update_run(run_id, llm_calls=ozet.cagri, input_tokens=ozet.input_tokens, output_tokens=ozet.output_tokens,
                   **({"est_cost_usd": ozet.maliyet} if dry else {"cost_usd": ozet.maliyet}))
    hub.finish_run(run_id, status=status, error=error)
    return run_id
