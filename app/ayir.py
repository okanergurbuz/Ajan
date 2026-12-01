"""Eski deneme taslaklarını ayırır: silmez, "Eski denemeler" ekranına taşır, İncelenecek listesinden çıkarır.

Kullanım:
    python -m app.ayir --once 2026-12-01            # önizleme: neler ayrılacak (hiçbir şey değişmez)
    python -m app.ayir --once 2026-12-01 --uygula   # ayır
    python -m app.ayir --geri                       # hepsini İncelenecek'e geri al
    python -m app.ayir --geri --id 7 12             # yalnız bunları geri al

Yalnız henüz karar verilmemiş ('taslak') gönderiler ayrılır; onaylanan, reddedilen ve paylaşılanlara dokunulmaz.
Ayrılan taslağın kaydı, bekçi denetimleri ve maliyeti yerinde kalır. Metrikler zaten yalnız insan kararlarını sayar.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime

from app.config import load_settings
from app.db.repo import Repo, iso
from app.generate import _utf8_console

VARSAYILAN_NEDEN = "gerçek kullanımdan önceki deneme"


def sinir_iso(gun: date) -> str:
    """Yerel gece yarısı → UTC ISO (veritabanındaki damgalarla aynı biçim)."""
    return iso(datetime(gun.year, gun.month, gun.day).astimezone())


def satir(row) -> str:
    try:
        kanca = json.loads(row["payload_json"]).get("kanca") or "şemaya uymayan çıktı"
    except (json.JSONDecodeError, AttributeError):
        kanca = "okunamayan içerik"
    return f"#{row['id']} · {row['created_at'][:16]} · {row['format'] or '?'} · {kanca[:70]}"


def main(argv: list[str] | None = None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(prog="python -m app.ayir", description=__doc__.splitlines()[0])
    ap.add_argument("--once", type=date.fromisoformat, help="bu günden (yerel saat) önce üretilen taslaklar")
    ap.add_argument("--uygula", action="store_true", help="önizleme yerine gerçekten ayır")
    ap.add_argument("--neden", default=VARSAYILAN_NEDEN, help=f"ayırma nedeni (varsayılan: {VARSAYILAN_NEDEN})")
    ap.add_argument("--geri", action="store_true", help="ayırmayı geri al (İncelenecek'e döner)")
    ap.add_argument("--id", type=int, nargs="+", help="--geri ile: yalnız bu numaralar")
    ap.add_argument("--kuru", action="store_true", help="kuru mod veritabanı (data/kuru.db)")
    args = ap.parse_args(argv)
    if args.geri == bool(args.once):
        ap.error("ya --once TARİH ya da --geri ver")
    if args.id and not args.geri:
        ap.error("--id yalnız --geri ile kullanılır")

    settings = load_settings(dry=args.kuru)
    repo = Repo(settings.db_path)
    try:
        if args.geri:
            n = repo.restore_set_aside(args.id)
            print(f"↩ {n} taslak İncelenecek listesine geri alındı.")
            return 0
        adaylar = repo.drafts_created_before(sinir_iso(args.once))
        if not adaylar:
            print(f"{args.once} tarihinden önce üretilmiş, karar bekleyen taslak yok.")
            return 0
        print(f"{args.once} tarihinden önce üretilmiş, karar bekleyen {len(adaylar)} taslak:")
        for r in adaylar:
            print(f"  {satir(r)}")
        if not args.uygula:
            print("Önizleme: hiçbir şey değişmedi. Ayırmak için --uygula ekle.")
            return 0
        yeni = repo.set_aside([r["id"] for r in adaylar], args.neden)
        print(f"✅ {len(yeni)} taslak ayrıldı (neden: {args.neden}). Hub → Eski denemeler. "
              "Geri almak için: python -m app.ayir --geri")
        return 0
    finally:
        repo.close()


if __name__ == "__main__":
    raise SystemExit(main())
