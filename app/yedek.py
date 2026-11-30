"""Veritabanı yedeği.

SQLite'ın kendi yedekleme API'siyle tutarlı bir kopya alır (hub açıkken de güvenli), kopyayı
bütünlük denetiminden geçirir. Eski yedekleri silmez. Hedef klasör .env'deki YEDEK_KLASORU;
boşsa data/yedek (veritabanıyla aynı disk — bilgisayar bozulursa korumaz).

Çalıştırma:  python -m app.yedek [--kuru] [--hedef KLASÖR]
"""
from __future__ import annotations

import argparse
import sqlite3
from datetime import datetime
from pathlib import Path

from app import config
from app.config import Settings, load_settings


class YedekHatasi(RuntimeError):
    pass


def hedef_klasor(settings: Settings) -> tuple[Path, bool]:
    """(klasör, ayrı mı). Ayrı değilse yedek veritabanıyla aynı diskte durur."""
    if settings.backup_dir is not None:
        return settings.backup_dir, True
    return config.DATA_DIR / "yedek", False


def yedekle(db_path: Path, hedef: Path, now: datetime | None = None) -> Path:
    if not Path(db_path).exists():
        raise YedekHatasi(f"veritabanı yok: {db_path}")
    hedef.mkdir(parents=True, exist_ok=True)
    damga = (now or datetime.now()).strftime("%Y-%m-%d-%H%M%S")
    yol = hedef / f"{Path(db_path).stem}-{damga}.db"
    if yol.exists():
        raise YedekHatasi(f"aynı adlı yedek zaten var: {yol.name}")
    kaynak, kopya = sqlite3.connect(str(db_path)), sqlite3.connect(str(yol))
    try:
        kaynak.backup(kopya)
        sonuc = kopya.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        kaynak.close()
        kopya.close()
    if sonuc != "ok":
        raise YedekHatasi(f"yedek bütünlük denetiminden geçmedi: {sonuc}")
    return yol


def son_yedek(db_path: Path, hedef: Path) -> datetime | None:
    """Bu veritabanının (hub / kuru) en yeni yedeğinin zamanı; yoksa None."""
    if not hedef.is_dir():
        return None
    zamanlar = [p.stat().st_mtime for p in hedef.glob(f"{Path(db_path).stem}-*.db")]
    return datetime.fromtimestamp(max(zamanlar)) if zamanlar else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Veritabanının tarihli bir yedeğini alır (eski yedekleri silmez).")
    ap.add_argument("--kuru", action="store_true", help="kuru mod veritabanını (kuru.db) yedekle")
    ap.add_argument("--hedef", type=Path, help="yedek klasörü (varsayılan: .env'deki YEDEK_KLASORU)")
    args = ap.parse_args(argv)
    settings = load_settings(dry=args.kuru)
    hedef, ayri = (args.hedef, True) if args.hedef else hedef_klasor(settings)
    try:
        yol = yedekle(settings.db_path, hedef)
    except (YedekHatasi, OSError, sqlite3.Error) as e:
        print(f"⛔ Yedek alınamadı: {e}")
        return 1
    print(f"✅ Yedek: {yol} ({yol.stat().st_size / 1024:.0f} KB)")
    if not ayri:
        print("⚠ Yedek veritabanıyla aynı diskte. .env'de YEDEK_KLASORU'nu bulut eşitlemeli bir klasöre ayarla.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
