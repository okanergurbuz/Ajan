"""Taslakları okunur biçimde listeler (salt okuma).

Kullanım:
    python -m app.show                 # son 5 gönderi
    python -m app.show --son 10 --durum taslak
    python -m app.show --kuru          # kuru mod veritabanı
    python -m app.show --cagrilar      # son koşunun model çağrıları ve hata nedenleri
    python -m app.show --cagrilar 3    # 3 numaralı koşu (ajan koşularında araç adımları da)
    python -m app.show --haberler      # toplanan haberler ve pipeline durumları
"""
from __future__ import annotations

import argparse
import json
import sys

from app.config import load_settings
from app.db.repo import Repo
from app.generate import _utf8_console
from app.schemas import ETIKET_EMOJI


def render(row, audits=()) -> str:
    out = [f"── #{row['id']} · {row['status']} · {row['pillar']} · {row['format']} · {row['created_at']}"]
    data = json.loads(row["payload_json"])
    if row["status"] == "reddedildi" and "ham" in data:
        out.append(f"   Red nedeni: {row['reject_reason']}")
        out.append(f"   Ham yanıt (ilk 300 karakter): {data['ham'][:300]!r}")
        return "\n".join(out)
    if row["reject_reason"]:
        out.append(f"   RED: {row['reject_reason']}")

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
        if i.get("alinti"):
            out.append(f"       alıntı: \"{i['alinti']}\"")
    for e in data.get("eksik_bilgiler", []):
        out.append(f"   ⚠ eksik: {e}")
    if row["note"]:
        out.append(f"   NOT: {row['note']}")
    if audits:
        etiket = lambda a: ("son kontrol" if a["layer"] == 3 else  # noqa: E731
                            "sonradan" if a["round"] == 0 else f"tur {a['round']}")
        turlar = " → ".join(f"{etiket(a)}: {a['verdict']}" for a in audits)
        aile = " · ⚠ aynı aile" if any(a["same_family"] for a in audits) else ""
        out.append(f"   BEKÇİ: {turlar} · {sum(a['cost_usd'] for a in audits):.4f} ${aile}")
    return "\n".join(out)


def render_news(rows) -> str:
    out = []
    for r in rows:
        puan = f"{r['score']:.2f}" if r["score"] is not None else "  - "
        out.append(f"#{r['id']:<4} {r['status']:<11} {puan} · {r['source'][:18]:<18} · {r['title'][:70]}")
        if r["drop_reason"]:
            out.append(f"      neden: {r['drop_reason'][:110]}")
        if r["post_id"]:
            out.append(f"      taslak: #{r['post_id']}")
    return "\n".join(out) or "Haber yok."


def render_calls(repo: Repo, run_id: int) -> str:
    run = repo.get_run(run_id)
    if run is None:
        return f"Koşu #{run_id} yok."
    calls = list(reversed(repo.list_llm_calls(run_id=run_id, limit=1000)))
    adimlar = repo.list_agent_steps(run_id)
    maliyet = (f"tahmini {run['est_cost_usd']:.4f} $ (kuru)" if run["mode"] == "kuru"
               else f"{run['cost_usd']:.4f} $")
    out = [f"── Koşu #{run_id} · {run['agent']} · {run['mode']} · {run['status']} · {run['started_at']} · "
           f"{run['llm_calls']} çağrı · {maliyet}"]
    if run["error"]:
        out.append(f"   neden: {run['error']}")
    for s in adimlar:  # ajan koşuları: model ve araç adımları
        durum = "✅" if s["ok"] else "❌"
        if s["kind"] == "model":
            out.append(f"   {durum} haber #{s['news_id']} adım {s['step']} · model · "
                       f"{s['input_tokens']}+{s['output_tokens']} token · {s['cost_usd']:.4f} $ · {s['stop_reason']}")
        else:
            out.append(f"   {durum} haber #{s['news_id']} adım {s['step']} · 🔧 {s['tool']}({s['tool_input'][:80]})")
            out.append(f"       → {s['result_excerpt'][:150]}")
    if not calls and not adimlar:
        out.append("   Bu koşu için çağrı kaydı yok (kayıt bu özellikten önce yapılmış olabilir).")
    for c in calls:
        durum = "✅" if c["ok"] else "❌"
        out.append(f"   {durum} taslak {c['draft_index']}, deneme {c['attempt']} [{c['format']}] · "
                   f"{c['input_tokens']}+{c['output_tokens']} token · {c['cost_usd']:.4f} $ · {c['stop_reason']}")
        if not c["ok"]:
            out.append(f"       hata: {c['error']}")
            raw = c["raw"] or ""
            out.append(f"       ham yanıt ({len(raw)} karakter), son 200: {raw[-200:]!r}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    _utf8_console()
    p = argparse.ArgumentParser(prog="python -m app.show")
    p.add_argument("--son", type=int, default=5)
    p.add_argument("--durum", choices=["taslak", "onaylandi", "reddedildi", "paylasildi"])
    p.add_argument("--kuru", action="store_true")
    p.add_argument("--cagrilar", nargs="?", const=-1, type=int, metavar="KOSU",
                   help="Bir koşunun model çağrılarını/ajan adımlarını göster (varsayılan: son koşu)")
    p.add_argument("--haberler", nargs="?", const="hepsi", metavar="DURUM",
                   help="Toplanan haberleri ve pipeline durumlarını listele (ör. --haberler elendi)")
    args = p.parse_args(argv)

    settings = load_settings(dry=args.kuru)
    if not settings.db_path.exists():
        print(f"Veritabanı yok: {settings.db_path}. Önce python -m app.generate{' --kuru' if args.kuru else ''} çalıştır.")
        return 1
    repo = Repo(settings.db_path)
    try:
        if args.cagrilar is not None:
            run_id = repo.last_run_id() if args.cagrilar == -1 else args.cagrilar
            print(render_calls(repo, run_id) if run_id else "Koşu yok.")
            return 0
        if args.haberler is not None:
            durum = None if args.haberler == "hepsi" else args.haberler
            print(render_news(repo.list_news(limit=max(args.son, 30), status=durum)))
            return 0
        rows = repo.list_posts(limit=args.son, status=args.durum)
        if not rows:
            print("Gönderi yok.")
        for row in rows:
            print(render(row, repo.audits_for_post(row["id"])) + "\n")
    finally:
        repo.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
