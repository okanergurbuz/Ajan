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
RUN_BUDGET_USD = 0.20       # koşu başına tavan
MAX_DRAFTS_PER_RUN = 5      # bir koşuda en fazla taslak
MAX_OUTPUT_TOKENS = 4000    # tek çağrıda en fazla çıktı token'ı (görünmeyen düşünme token'ları dahil)
MAX_SCHEMA_RETRIES = 1      # şemaya uymayan çıktı için tekrar sayısı
EFFORT = "low"              # düşünme yoğunluğu: low | medium | high | xhigh | max
                            # Sonnet 5.5'te düşünme varsayılan açık ve effort varsayılanı high;
                            # kısa içerik yazımında bu, kesilen yanıtlara ve boşa maliyete yol açtı (bkz. docs/v0-degerlendirme.md).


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

    @property
    def prices_known(self) -> bool:
        return self.price_input_per_mtok is not None and self.price_output_per_mtok is not None

    def cost(self, input_tokens: int | float, output_tokens: int | float) -> float:
        """USD maliyet. Fiyat bilinmiyorsa 0 (yalnız kuru modda izin verilir)."""
        if not self.prices_known:
            return 0.0
        return (input_tokens * self.price_input_per_mtok
                + output_tokens * self.price_output_per_mtok) / 1_000_000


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
    )
