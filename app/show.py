"""Taslakları okunur biçimde listeler (salt okuma).

Kullanım:
    python -m app.show                 # son 5 gönderi
    python -m app.show --son 10 --durum taslak
    python -m app.show --kuru          # kuru mod veritabanı
"""
from __future__ import annotations

import argparse
import json
import sys

from app.config import load_settings
from app.db.repo import Repo
from app.generate import _utf8_console
from app.schemas import ETIKET_EMOJI


def render(row) -> str:
    out = [f"── #{row['id']} · {row['status']} · {row['pillar']} · {row['format']} · {row['created_at']}"]
    data = json.loads(row["payload_json"])
    if row["status"] == "reddedildi" and "ham" in data:
        out.append(f"   Red nedeni: {row['reject_reason']}")
        out.append(f"   Ham yanıt (ilk 300 karakter): {data['ham'][:300]!r}")
        return "\n".join(out)

    out.append(f"   KANCA: {data['kanca']}")
    for s in data.get("slaytlar", []):
        out.append(f"   [{s['no']}] {s['baslik']}")
        if s.get("metin"):
            out.append(f"       {s['metin']}")
    for n, s in enumerate(data.get("sahneler", []), 1):
        out.append(f"   Sahne {n} ({s['sure_sn']} sn) · ekranda: {s['ekranda']}")
        if s.get("seslendirme"):
            out.append(f"       ses: {s['seslendirme']}")
    if data.get("gorsel_metni"):
        out.append(f"   GÖRSEL: {data['gorsel_metni']}")
    out.append(f"   AÇIKLAMA: {data['aciklama']}")
    out.append(f"   {' '.join(data['hashtagler'])}")
    for i in data.get("iddialar", []):
        out.append(f"   {ETIKET_EMOJI[i['etiket']]} {i['metin']}" + (f" — {i['kaynak']}" if i.get("kaynak") else ""))
    for e in data.get("eksik_bilgiler", []):
        out.append(f"   ⚠ eksik: {e}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    _utf8_console()
    p = argparse.ArgumentParser(prog="python -m app.show")
    p.add_argument("--son", type=int, default=5)
    p.add_argument("--durum", choices=["taslak", "onaylandi", "reddedildi", "paylasildi"])
    p.add_argument("--kuru", action="store_true")
    args = p.parse_args(argv)

    settings = load_settings(dry=args.kuru)
    if not settings.db_path.exists():
        print(f"Veritabanı yok: {settings.db_path}. Önce python -m app.generate{' --kuru' if args.kuru else ''} çalıştır.")
        return 1
    repo = Repo(settings.db_path)
    try:
        rows = repo.list_posts(limit=args.son, status=args.durum)
        if not rows:
            print("Gönderi yok.")
        for row in rows:
            print(render(row) + "\n")
    finally:
        repo.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
