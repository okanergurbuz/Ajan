"""Ayarlar ve tavanlar.

Tavan değerleri bu dosyada, kodda sabittir ve yalnız insan değiştirir.
Model adı ve fiyatlar .env'den okunur (koda gömülmez).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

# --- Tavanlar (insanın) ---------------------------------------------------
MONTHLY_BUDGET_USD = 10.0   # aylık sert tavan
DAILY_BUDGET_USD = 1.0      # günlük tavan
RUN_BUDGET_USD = 0.50       # koşu başına tavan (pipeline'ın tamamı tek koşu sayılır)
MAX_DRAFTS_PER_RUN = 5      # bir koşuda en fazla taslak
MAX_OUTPUT_TOKENS = 4000    # tek çağrıda en fazla çıktı token'ı (görünmeyen düşünme token'ları dahil)
MAX_SCHEMA_RETRIES = 1      # şemaya uymayan çıktı için tekrar sayısı
EFFORT = "low"              # düşünme yoğunluğu: low | medium | high | xhigh | max
                            # Sonnet 5.5'te düşünme varsayılan açık ve effort varsayılanı high;
                            # kısa içerik yazımında bu, kesilen yanıtlara ve boşa maliyete yol açtı (bkz. docs/v0-degerlendirme.md).

# --- v1 pipeline (insanın) ------------------------------------------------
SOURCES_FILE = ROOT / "kaynaklar.toml"
NEWS_MAX_AGE_DAYS = 3        # bundan eski haberler toplanmaz
DEDUPE_DAYS = 30             # benzer başlık kontrolünün geriye bakma süresi
TITLE_SIMILARITY = 0.8       # 0–1; bu oranın üstündeki başlıklar "aynı haber" sayılır
MAX_NEWS_TO_CLASSIFY = 60    # bir koşuda sınıflanacak en fazla haber
CLASSIFY_BATCH = 10          # tek çağrıda sınıflanan haber sayısı
CLASSIFY_MAX_TOKENS = 2000
MIN_SCORE = 0.6              # sınıflayıcı puanı bunun altındaysa seçilmez
SELECT_TOP_N = 3             # araştırmaya gönderilecek en fazla haber
MAX_PER_SOURCE = 2           # seçimde aynı kaynaktan en fazla haber (v2c: 1 → 2; 1 iyi adayları eliyordu)
RESEARCH_MAX_STEPS = 6       # araştırma ajanının en fazla model adımı
RESEARCH_MAX_PAGES = 2       # bir araştırmada okunabilecek en fazla farklı sayfa (aynı sayfa ikinci kez metin döndürmez)
PAGE_MAX_CHARS = 12_000      # bir sayfadan ajana verilen en fazla metin

# --- v2a bekçi (insanın) --------------------------------------------------
MAX_AUDIT_ROUNDS = 2         # bekçi red verirse yazarın en fazla düzeltme turu
CHECKER_MAX_TOKENS = 4000    # denetçi çıktısı (görünmeyen düşünme dahil)
CHECKER_EFFORT = "medium"
AUDIT_SOURCE_MAX_CHARS = 24_000  # denetçiye verilen kaynak metnin toplam üst sınırı

# --- Formatlar (insanın) -----------------------------------------------------
# Otomatik üretilen taslakların formatları, sırayla dönerek. Seçenekler: carousel, reel, tek-gorsel.
# Okan (2026-12-01): ilk etapta seslendirme yok → yalnız carousel. Reel ve tek görsel hazır bekliyor
# (şema, yazar prompt'u, bekçi, hub); aktif etmek için listeye ekle, ör. ("carousel", "reel").
AKTIF_FORMATLAR = ("carousel",)

# --- v2f son kontrol ve hacim (insanın) -------------------------------------
FINAL_CHECKER_EFFORT = "medium"  # son kontrol modeli (.env: FINAL_CHECKER_MODEL, ör. claude-opus-5-5)
WRITE_TOP_N = 2              # araştırmanın 'değer' dediklerinden koşu başına en fazla yazılan taslak
                             # (haftada 3–4 gönderi için; araştırma yine SELECT_TOP_N haberle yapılır)

# --- Arşiv ve yedek (insanın) ----------------------------------------------
BACKUP_WARN_DAYS = 7         # son yedek bundan eskiyse hub uyarır
# Yedek klasörü .env'deki YEDEK_KLASORU'ndan okunur (ör. OneDrive klasörü); boşsa data/yedek (aynı disk).


@dataclass(frozen=True)
class Settings:
    model_name: str | None
    price_input_per_mtok: float | None
    price_output_per_mtok: float | None
    db_path: Path
    monthly_budget_usd: float = MONTHLY_BUDGET_USD
    daily_budget_usd: float = DAILY_BUDGET_USD
    run_budget_usd: float = RUN_BUDGET_USD
    max_drafts_per_run: int = MAX_DRAFTS_PER_RUN
    max_output_tokens: int = MAX_OUTPUT_TOKENS
    max_schema_retries: int = MAX_SCHEMA_RETRIES
    effort: str = EFFORT
    # Sınıflayıcı (ucuz model)
    classifier_model: str | None = None
    classifier_price_input_per_mtok: float | None = None
    classifier_price_output_per_mtok: float | None = None
    classifier_effort: str = "low"
    # v1 pipeline
    sources_file: Path = SOURCES_FILE
    news_max_age_days: int = NEWS_MAX_AGE_DAYS
    dedupe_days: int = DEDUPE_DAYS
    title_similarity: float = TITLE_SIMILARITY
    max_news_to_classify: int = MAX_NEWS_TO_CLASSIFY
    classify_batch: int = CLASSIFY_BATCH
    classify_max_tokens: int = CLASSIFY_MAX_TOKENS
    min_score: float = MIN_SCORE
    select_top_n: int = SELECT_TOP_N
    max_per_source: int = MAX_PER_SOURCE
    research_max_steps: int = RESEARCH_MAX_STEPS
    research_max_pages: int = RESEARCH_MAX_PAGES
    page_max_chars: int = PAGE_MAX_CHARS
    # Bekçi (denetçi)
    checker_model: str | None = None
    checker_price_input_per_mtok: float | None = None
    checker_price_output_per_mtok: float | None = None
    checker_effort: str = CHECKER_EFFORT
    checker_max_tokens: int = CHECKER_MAX_TOKENS
    max_audit_rounds: int = MAX_AUDIT_ROUNDS
    audit_source_max_chars: int = AUDIT_SOURCE_MAX_CHARS
    # Son kontrol (bekçiden geçen son taslağa bir kez, daha güçlü model)
    final_checker_model: str | None = None
    final_checker_price_input_per_mtok: float | None = None
    final_checker_price_output_per_mtok: float | None = None
    final_checker_effort: str = FINAL_CHECKER_EFFORT
    write_top_n: int = WRITE_TOP_N
    formats: tuple[str, ...] = AKTIF_FORMATLAR
    # Arşiv ve yedek
    backup_dir: Path | None = None      # None → data/yedek (veritabanıyla aynı disk)
    backup_warn_days: int = BACKUP_WARN_DAYS

    @property
    def prices_known(self) -> bool:
        return self.price_input_per_mtok is not None and self.price_output_per_mtok is not None

    @property
    def classifier_prices_known(self) -> bool:
        return (self.classifier_price_input_per_mtok is not None
                and self.classifier_price_output_per_mtok is not None)

    @property
    def checker_prices_known(self) -> bool:
        return (self.checker_price_input_per_mtok is not None
                and self.checker_price_output_per_mtok is not None)

    @property
    def checker_same_family(self) -> bool:
        """Üreten ve denetleyen model aynı aileden mi (ör. ikisi de 'claude-...')."""
        aile = lambda m: (m or "").split("-")[0].casefold()  # noqa: E731
        return aile(self.checker_model) == aile(self.model_name)

    @staticmethod
    def _cost(pin: float | None, pout: float | None, i: int | float, o: int | float) -> float:
        if pin is None or pout is None:  # fiyat bilinmiyorsa 0 (yalnız kuru modda izin verilir)
            return 0.0
        return (i * pin + o * pout) / 1_000_000

    def cost(self, input_tokens: int | float, output_tokens: int | float) -> float:
        """Yazar/araştırma modelinin USD maliyeti."""
        return self._cost(self.price_input_per_mtok, self.price_output_per_mtok, input_tokens, output_tokens)

    def classifier_cost(self, input_tokens: int | float, output_tokens: int | float) -> float:
        return self._cost(self.classifier_price_input_per_mtok, self.classifier_price_output_per_mtok,
                          input_tokens, output_tokens)

    def checker_cost(self, input_tokens: int | float, output_tokens: int | float) -> float:
        return self._cost(self.checker_price_input_per_mtok, self.checker_price_output_per_mtok,
                          input_tokens, output_tokens)

    def final_checker_cost(self, input_tokens: int | float, output_tokens: int | float) -> float:
        return self._cost(self.final_checker_price_input_per_mtok, self.final_checker_price_output_per_mtok,
                          input_tokens, output_tokens)

    @property
    def final_checker_same_family(self) -> bool:
        aile = lambda m: (m or "").split("-")[0].casefold()  # noqa: E731
        return aile(self.final_checker_model) == aile(self.model_name)


def _float_env(name: str) -> float | None:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    return float(raw.replace(",", "."))


def load_settings(dry: bool) -> Settings:
    """Kuru mod ayrı veritabanı kullanır; gerçek taslaklar kirlenmez."""
    load_dotenv(ROOT / ".env")
    return Settings(
        model_name=os.environ.get("MODEL_NAME", "").strip() or None,
        price_input_per_mtok=_float_env("PRICE_INPUT_PER_MTOK"),
        price_output_per_mtok=_float_env("PRICE_OUTPUT_PER_MTOK"),
        db_path=DATA_DIR / ("kuru.db" if dry else "hub.db"),
        classifier_model=os.environ.get("CLASSIFIER_MODEL", "").strip() or None,
        classifier_price_input_per_mtok=_float_env("CLASSIFIER_PRICE_INPUT_PER_MTOK"),
        classifier_price_output_per_mtok=_float_env("CLASSIFIER_PRICE_OUTPUT_PER_MTOK"),
        checker_model=os.environ.get("CHECKER_MODEL", "").strip() or None,
        checker_price_input_per_mtok=_float_env("CHECKER_PRICE_INPUT_PER_MTOK"),
        checker_price_output_per_mtok=_float_env("CHECKER_PRICE_OUTPUT_PER_MTOK"),
        final_checker_model=os.environ.get("FINAL_CHECKER_MODEL", "").strip() or None,
        final_checker_price_input_per_mtok=_float_env("FINAL_CHECKER_PRICE_INPUT_PER_MTOK"),
        final_checker_price_output_per_mtok=_float_env("FINAL_CHECKER_PRICE_OUTPUT_PER_MTOK"),
        backup_dir=Path(os.environ["YEDEK_KLASORU"].strip()) if os.environ.get("YEDEK_KLASORU", "").strip() else None,
    )
