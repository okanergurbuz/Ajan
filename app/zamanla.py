"""Zamanlanmış koşu: pipeline → yedek. Windows Görev Zamanlayıcı bunu çağırır (scripts/zamanlayici.ps1).

Kullanım:
    python -m app.zamanla            # gerçek mod (zamanlayıcının çalıştırdığı)
    python -m app.zamanla --kuru     # para harcamadan dene (data/kuru.db)
    python -m app.zamanla --zorla    # 20 saat kuralını atla

Kurallar:
- Son pipeline koşusunun üzerinden ARALIK_SAAT saat geçmediyse çalışmaz, "atlandı" diye kaydeder. Kaçırılan
  koşu bilgisayar açılınca çalıştıktan sonra aynı günün 08:00 tetiği ikinci kez para harcamasın diye.
- Pipeline hata verse ya da tavana takılsa da yedek alınır.
- Tüm çıktı data/zamanlayici.log dosyasına eklenir (eski satırlar silinmez). Özet `schedule_runs` tablosunda;
  hub "Maliyet ve koşular" ekranında gösterir.
- Hiçbir şey paylaşılmaz: pipeline yalnız taslak üretir. Bütçe tavanları pipeline'ın kendi bekçisinde.
"""
from __future__ import annotations

import argparse
import contextlib
import sqlite3
import sys
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from app import yedek
from app.config import Settings, load_settings
from app.db.repo import Repo, now_iso

ARALIK_SAAT = 20            # iki zamanlanmış koşu arasında en az bu kadar saat
YARIDA_KALDI_DK = 40        # görev 30 dakikada durdurulur; bundan eski "çalışıyor" kaydı yarıda kalmıştır
PIPELINE_AJANI = "siniflayici"   # her pipeline koşusu sınıflamayla başlar (yalnız RSS toplama hariç)
ETIKET = {"tamam": "✅ tamam", "atlandi": "⏭ atlandı", "tavan": "⛔ tavana takıldı", "hata": "⛔ hata"}


def atlama_nedeni(repo: Repo, *, mode: str, simdi: datetime, aralik_saat: int = ARALIK_SAAT) -> str | None:
    son = repo.last_run_started(agent=PIPELINE_AJANI, mode=mode)
    if son is None:
        return None
    gecen = simdi - datetime.fromisoformat(son)
    if gecen < timedelta(hours=aralik_saat):
        return f"son pipeline koşusu {gecen.total_seconds() / 3600:.1f} saat önce (en az {aralik_saat} saat olmalı)"
    return None


def kos(*, settings: Settings, kuru: bool, zorla: bool = False,
        pipeline_main: Callable[[list[str]], int] | None = None,
        simdi: datetime | None = None, log: Callable[[str], None] = print) -> int:
    """Bir zamanlanmış koşu. Dönüş: pipeline'ın çıkış kodu (atlandıysa 0)."""
    if pipeline_main is None:
        from app import pipeline   # hub bu modülü yalnız özet için içe aktarır; pipeline'ı yüklemesin
        pipeline_main = pipeline.main
    mode = "kuru" if kuru else "gercek"
    repo = Repo(settings.db_path)
    try:
        sid = repo.start_schedule_run()
        basla = repo.get_schedule_run(sid)["started_at"]
        neden = None if zorla else atlama_nedeni(repo, mode=mode, simdi=simdi or datetime.now(timezone.utc))
        if neden:
            log(f"⏭ Atlandı: {neden}.")
            repo.update_schedule_run(sid, finished_at=now_iso(), status="atlandi", note=neden)
            return 0

        notlar: list[str] = []
        try:
            kod = pipeline_main(["--kuru"] if kuru else [])
        except SystemExit as e:              # argparse hatası, ör. .env'de eksik ayar
            kod = e.code if isinstance(e.code, int) else 2
        except Exception as e:  # noqa: BLE001 — zamanlanmış koşu sessizce ölmesin, kaydı kalsın
            log(traceback.format_exc())
            kod = 1
            notlar.append(f"{type(e).__name__}: {e}")
        durum = {0: "tamam", 3: "tavan"}.get(kod, "hata")
        if durum == "hata" and not notlar:
            notlar.append(f"pipeline çıkış kodu {kod} (ayrıntı log dosyasında)")
        maliyet, taslak = repo.totals_since(basla, mode)
        repo.update_schedule_run(sid, finished_at=now_iso(), status=durum, drafts=taslak, cost_usd=maliyet,
                                 note="; ".join(notlar) or None)

        hedef, ayri = yedek.hedef_klasor(settings)   # pipeline ne olursa olsun yedek alınır
        try:
            yol = yedek.yedekle(settings.db_path, hedef)
            log(f"✅ Yedek: {yol}")
            if not ayri:
                log("⚠ Yedek veritabanıyla aynı diskte (.env: YEDEK_KLASORU).")
            repo.update_schedule_run(sid, backup=str(yol))
        except (yedek.YedekHatasi, OSError, sqlite3.Error) as e:
            log(f"⛔ Yedek alınamadı: {e}")
            notlar.append(f"yedek alınamadı: {e}")
            repo.update_schedule_run(sid, note="; ".join(notlar))
        return kod
    finally:
        repo.close()


def yarida_kaldi(row, simdi: datetime | None = None) -> bool:
    if row["status"] != "calisiyor":
        return False
    simdi = simdi or datetime.now(timezone.utc)
    return simdi - datetime.fromisoformat(row["started_at"]) > timedelta(minutes=YARIDA_KALDI_DK)


def sorunlu(row, simdi: datetime | None = None) -> bool:
    """Hub'da sarı uyarı mı? Hata, tavan, yarıda kalma ya da alınamayan yedek."""
    if row["status"] in ("hata", "tavan") or yarida_kaldi(row, simdi):
        return True
    return row["status"] == "tamam" and not row["backup"]


def ozet_satiri(row, simdi: datetime | None = None) -> str:
    parca = [datetime.fromisoformat(row["started_at"]).astimezone().strftime("%d.%m.%Y %H:%M")]
    if row["status"] == "calisiyor":
        parca.append("⛔ yarıda kaldı (30 dk sınırı ya da bilgisayar kapandı)" if yarida_kaldi(row, simdi)
                     else "… çalışıyor")
    else:
        parca.append(ETIKET[row["status"]])
        if row["status"] != "atlandi":
            parca += [f"{row['drafts']} taslak", f"{row['cost_usd']:.3f} $", "yedek ✓" if row["backup"] else "yedek yok"]
    if row["note"]:
        parca.append(row["note"])
    return " · ".join(parca)


def log_yolu(settings: Settings, kuru: bool) -> Path:
    return Path(settings.db_path).parent / ("zamanlayici-kuru.log" if kuru else "zamanlayici.log")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m app.zamanla", description=__doc__.splitlines()[0])
    ap.add_argument("--kuru", action="store_true", help="Ağ ve model yok; data/kuru.db")
    ap.add_argument("--zorla", action="store_true", help=f"{ARALIK_SAAT} saat kuralını atla")
    args = ap.parse_args(argv)
    settings = load_settings(dry=args.kuru)
    yol = log_yolu(settings, args.kuru)
    yol.parent.mkdir(parents=True, exist_ok=True)
    # pythonw ile konsol yok (sys.stdout None); bütün çıktı log dosyasına gider. Satır satır yazılır:
    # görev 30 dakikada durdurulursa o ana kadarki çıktı kaybolmasın, koşu sürerken de izlenebilsin.
    with open(yol, "a", encoding="utf-8", buffering=1) as f, contextlib.redirect_stdout(f), contextlib.redirect_stderr(f):
        print(f"\n===== {datetime.now():%Y-%m-%d %H:%M:%S} · {'kuru' if args.kuru else 'gerçek'}"
              f"{' · zorla' if args.zorla else ''} =====", flush=True)
        try:
            kod = kos(settings=settings, kuru=args.kuru, zorla=args.zorla)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            kod = 1
        repo = Repo(settings.db_path)
        son = repo.last_schedule_run()
        repo.close()
        satir = ozet_satiri(son) if son else "kayıt yok"
        print(f"Özet: {satir}", flush=True)
    if sys.stdout is not None:   # elle çalıştırıldıysa terminale de kısa özet (pythonw'de konsol yok)
        with contextlib.suppress(Exception):
            sys.stdout.reconfigure(encoding="utf-8")
        print(f"{satir}\nAyrıntı: {yol}")
    return kod


if __name__ == "__main__":
    raise SystemExit(main())
